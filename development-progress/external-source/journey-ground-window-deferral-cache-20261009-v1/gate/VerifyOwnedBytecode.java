import java.nio.file.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.*;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;
import com.jpexs.decompiler.flash.abc.avm2.instructions.*;

/** Structural depth gate, not AVM2 type verification or native runtime proof.
 * Counts come from FFDec instruction definitions, including runtime multinames.
 * Handler edges reset operands to the exception value and local scopes to
 * empty, retaining captured outer scopes (Adobe avmplus/core/Verifier.cpp).
 * Handler value/trait types and general AVM2 typing remain outside this gate.
 */
public final class VerifyOwnedBytecode {
 static final int MAX_INSTRUCTIONS=100000,MAX_FAILURES=64;
 static class State {final int stack,scope;State(int s,int c){stack=s;scope=c;}}
 static class Failure {final String method,reason;final long offset;Failure(String m,long o,String r){method=m;offset=o;reason=r;}}
 public static class Report {
  public int methods,instructions,reachable,exceptionMethods,failureCount;
  public final List<Failure> failures=new ArrayList<>();
  public final Set<String> found=new TreeSet<>();
  void fail(String method,long offset,String reason){failureCount++;if(failures.size()<MAX_FAILURES)failures.add(new Failure(method,offset,reason));}
 }
 static String quote(String s){StringBuilder b=new StringBuilder("\"");for(char c:s.toCharArray()){switch(c){case '"':b.append("\\\"");break;case '\\':b.append("\\\\");break;case '\n':b.append("\\n");break;case '\r':b.append("\\r");break;case '\t':b.append("\\t");break;default:if(c<32)b.append(String.format("\\u%04x",(int)c));else b.append(c);}}return b.append('"').toString();}
 static void edge(long target,State next,Map<Long,Integer> addresses,Map<Long,State> states,Deque<Long> queue,Report report,String method,long origin){
  if(!addresses.containsKey(target)){report.fail(method,origin,"branch_or_fallthrough_not_instruction_boundary:"+target);return;}
  State old=states.get(target);
  if(old==null){states.put(target,next);queue.add(target);}
  else if(old.stack!=next.stack||old.scope!=next.scope)report.fail(method,target,"incompatible_merge:stack="+old.stack+"/"+next.stack+",scope="+old.scope+"/"+next.scope);
 }
 static void local(int index,MethodBody body,Report report,String name,long address){if(index<0||index>=body.max_regs)report.fail(name,address,"local_register_out_of_bounds:"+index);}
 static void requireTraits(Traits traits,Set<Integer> methods){
  for(Trait trait:traits.traits){
   if(trait instanceof TraitMethodGetterSetter)methods.add(((TraitMethodGetterSetter)trait).method_info);
   else if(trait instanceof TraitFunction)methods.add(((TraitFunction)trait).method_info);
  }
 }
 public static void verifyBody(ABC abc,MethodBody body,Report report,String name){
  report.methods++;
  if(body.method_info<0||body.method_info>=abc.method_info.size()){report.fail(name,-1,"method_info_out_of_bounds");return;}
  MethodInfo method=abc.method_info.get(body.method_info);
  int reserved=method.param_types.length+1+((method.flagNeed_arguments()||method.flagNeed_rest())?1:0);
  if(body.max_stack<0||body.max_regs<reserved||body.init_scope_depth<0||body.max_scope_depth<body.init_scope_depth){report.fail(name,-1,"invalid_declared_stack_scope_or_local_bounds");return;}
  List<AVM2Instruction> code=body.getCode().code;
  if(code.isEmpty()||code.size()>MAX_INSTRUCTIONS||report.instructions+code.size()>MAX_INSTRUCTIONS){report.fail(name,-1,"empty_or_excessive_instruction_count");return;}
  report.instructions+=code.size();Map<Long,Integer> addresses=new HashMap<>();long expected=0;
  for(int n=0;n<code.size();n++){
   AVM2Instruction ins=code.get(n);long a=ins.getAddress();
   if(a!=expected||addresses.put(a,n)!=null){report.fail(name,a,"non_contiguous_or_duplicate_instruction_address");return;}
   expected+=ins.getBytesLength();
   if(ins.definition.instructionName.toLowerCase(Locale.ROOT).contains("unknown")||ins.definition.instructionName.toLowerCase(Locale.ROOT).contains("invalid")){report.fail(name,a,"unsupported_instruction");return;}
  }
  if(expected!=body.getCodeBytes().length){report.fail(name,-1,"decoded_instruction_length_mismatch");return;}
  // Validate all branch destinations, including dead code, before traversing.
  for(AVM2Instruction ins:code)for(long target:ins.getOffsets())if(!addresses.containsKey(target))report.fail(name,ins.getAddress(),"branch_not_instruction_boundary:"+target);
  if(body.exceptions!=null&&body.exceptions.length>0){
   report.exceptionMethods++;
   for(ABCException ex:body.exceptions)if(ex.start<0||ex.end<=ex.start||ex.end>expected||!addresses.containsKey((long)ex.start)||(ex.end!=expected&&!addresses.containsKey((long)ex.end))||!addresses.containsKey((long)ex.target)){report.fail(name,ex.target,"invalid_exception_table_boundary");return;}
  }
  Map<Long,State> states=new HashMap<>();Deque<Long> queue=new ArrayDeque<>();states.put(0L,new State(0,body.init_scope_depth));queue.add(0L);
  while(!queue.isEmpty()){
   long address=queue.remove();AVM2Instruction ins=code.get(addresses.get(address));State before=states.get(address);report.reachable++;
   int op=ins.definition.instructionCode;
   if(op==0x62||op==0x63||op==0x08||op==0x92||op==0x94||op==0xc2||op==0xc3)local(ins.operands[0],body,report,name,address);
   if(op>=0xd0&&op<=0xd7)local((op-0xd0)%4,body,report,name,address);
   if(op==0x32){local(ins.operands[0],body,report,name,address);local(ins.operands[1],body,report,name,address);}
   if(op==0x65&&(ins.operands[0]<0||ins.operands[0]>=before.scope-body.init_scope_depth))report.fail(name,address,"scope_object_index_out_of_bounds");
   if(op==0x67&&(ins.operands[0]<0||ins.operands[0]>=body.init_scope_depth))report.fail(name,address,"outer_scope_index_out_of_bounds");
   // Conservative exceptional edges from every reachable protected opcode.
   // Adobe verifier receives exactly one thrown operand and zero local scopes;
   // captured outer scopes remain available. This also covers loop interrupts.
   if(body.exceptions!=null)for(ABCException ex:body.exceptions)if(address>=ex.start&&address<ex.end){
    if(body.max_stack<1)report.fail(name,address,"handler_exception_operand_exceeds_maxstack");
    else edge(ex.target,new State(1,body.init_scope_depth),addresses,states,queue,report,name,address);
   }
   int pop=ins.definition.getStackPopCount(ins,abc),push=ins.definition.getStackPushCount(ins,abc),scopeDelta=ins.definition.getScopeStackDelta(ins,abc);
   if(pop<0||push<0){report.fail(name,address,"unknown_instruction_stack_effect");continue;}
   if(before.stack<pop){report.fail(name,address,"operand_stack_underflow:have="+before.stack+",need="+pop+",opcode="+ins.definition.instructionName);continue;}
   int stack=before.stack-pop+push,scope=before.scope+scopeDelta;
   if(stack>body.max_stack){report.fail(name,address,"operand_stack_exceeds_maxstack:actual="+stack+",declared="+body.max_stack);continue;}
   if(scope<body.init_scope_depth||scope>body.max_scope_depth){report.fail(name,address,"scope_stack_out_of_declared_bounds:actual="+scope);continue;}
   State after=new State(stack,scope);
   if(ins.isExit())continue;
   if(op==0x10||op==0x1b){for(long target:ins.getOffsets())edge(target,after,addresses,states,queue,report,name,address);}
   else if((op>=0x0c&&op<=0x0f)||(op>=0x11&&op<=0x1a)){
    for(long target:ins.getOffsets())edge(target,after,addresses,states,queue,report,name,address);
    edge(address+ins.getBytesLength(),after,addresses,states,queue,report,name,address);
   }else if(ins.isJump()||ins.isBranch())report.fail(name,address,"unsupported_control_flow_fail_closed");
   else edge(address+ins.getBytesLength(),after,addresses,states,queue,report,name,address);
  }
 }
 public static Report verify(SWF swf,Set<String> wanted,List<String> mapPrefixes){
  Report report=new Report();Map<String,Integer> counts=new HashMap<>();String mapClass="red.game.witcher3.menus.worldmap.MapMenu";
  for(var tag:swf.getAbcList()){
   ABC abc=tag.getABC();Set<String> names=new HashSet<>();Set<Integer> methods=new TreeSet<>();Map<Integer,String> labels=new HashMap<>();
   for(InstanceInfo ins:abc.instance_info){String name=ins.getName(abc.constants).getNameWithNamespace(new HashSet<String>(),abc,abc.constants,false).toString();names.add(name);if(wanted.contains(name)||(name.equals(mapClass)&&!mapPrefixes.isEmpty())){report.found.add(name);counts.put(name,counts.getOrDefault(name,0)+1);}
    if(wanted.contains(name)){
     ClassInfo cls=abc.class_info.get(abc.instance_info.indexOf(ins));
     methods.add(ins.iinit_index);methods.add(cls.cinit_index);
     labels.put(ins.iinit_index,name+"/iinit");labels.put(cls.cinit_index,name+"/cinit");
     requireTraits(ins.instance_traits,methods);requireTraits(cls.static_traits,methods);
    }
    if(name.equals(mapClass)&&!mapPrefixes.isEmpty()){
     methods.add(ins.iinit_index);labels.put(ins.iinit_index,mapClass+"/iinit");
     for(Trait trait:ins.instance_traits.traits)if(trait instanceof TraitMethodGetterSetter){TraitMethodGetterSetter m=(TraitMethodGetterSetter)trait;String n=trait.getName(abc).getName(new HashSet<String>(),abc,abc.constants,new ArrayList<>(),false,false);
      for(String prefix:mapPrefixes)if(n.startsWith(prefix)){methods.add(m.method_info);labels.put(m.method_info,mapClass+"/"+n);break;}
     }
    }
   }
   if(!Collections.disjoint(names,wanted)){
    if(!wanted.containsAll(names)){report.fail("ABC",-1,"mixed_unowned_support_classes_require_explicit_scope");continue;}
    for(ScriptInfo script:abc.script_info){methods.add(script.init_index);requireTraits(script.traits,methods);}
    for(MethodBody body:abc.bodies)methods.add(body.method_info);
   }
   if(methods.isEmpty())continue;
   Map<Integer,MethodBody> bodies=new HashMap<>();for(MethodBody body:abc.bodies)bodies.put(body.method_info,body);
   // Include function bodies referenced by selected owned methods, recursively.
   Deque<Integer> pending=new ArrayDeque<>(methods);Set<Integer> expanded=new HashSet<>();
   while(!pending.isEmpty()){
    int index=pending.remove();if(!expanded.add(index))continue;MethodBody body=bodies.get(index);
    if(body==null){report.fail("method#"+index,-1,"selected_method_body_missing");continue;}
    for(AVM2Instruction ins:body.getCode().code)if(ins.definition.instructionCode==0x40){int child=ins.operands[0];if(methods.add(child))pending.add(child);}
   }
   for(int index:methods){MethodBody body=bodies.get(index);if(body==null)continue;String n=abc.method_info.get(index).getName(abc.constants);String label=labels.getOrDefault(index,n==null||n.isEmpty()||n.equals("UNKNOWN")?"method#"+index:n);verifyBody(abc,body,report,label);}
  }
  for(String name:wanted)if(counts.getOrDefault(name,0)!=1)report.fail("classes",-1,"required_class_missing_or_duplicate:"+name);
  if(!mapPrefixes.isEmpty()&&counts.getOrDefault(mapClass,0)!=1)report.fail("classes",-1,"required_map_class_missing_or_duplicate");
  if(report.methods==0)report.fail("classes",-1,"no_owned_methods_checked");return report;
 }
 public static String json(Report r){StringBuilder b=new StringBuilder("{\"schemaVersion\":1,\"valid\":"+(r.failureCount==0)+",\"methodsChecked\":"+r.methods+",\"instructionsChecked\":"+r.instructions+",\"reachableInstructions\":"+r.reachable+",\"exceptionMethods\":"+r.exceptionMethods+",\"exceptionHandlersSupported\":true,\"exceptionEdgesConservative\":true,\"typeVerification\":false,\"nativeRuntimeVerified\":false,\"failureCount\":"+r.failureCount+",\"failures\":[");for(int i=0;i<r.failures.size();i++){if(i>0)b.append(',');Failure f=r.failures.get(i);b.append("{\"method\":"+quote(f.method)+",\"offset\":"+f.offset+",\"reason\":"+quote(f.reason)+"}");}return b.append("]}").toString();}
 public static void main(String[] args)throws Exception{
  if(args.length<2||args.length>3)throw new IllegalArgumentException("Usage: VerifyOwnedBytecode artifact.swf owned-class-csv [map-method-prefix-csv]");
  if(Files.size(Path.of(args[0]))>33554432)throw new IllegalArgumentException("Artifact exceeds32MiB");
  Report report=verify(new SWF(Files.newInputStream(Path.of(args[0])),false),new HashSet<>(Arrays.asList(args[1].split(","))),args.length==3?Arrays.asList(args[2].split(",")):Collections.emptyList());
  System.out.println(json(report));if(report.failureCount!=0)System.exit(1);
 }
}

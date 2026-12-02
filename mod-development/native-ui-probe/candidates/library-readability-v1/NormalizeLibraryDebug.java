import java.nio.file.*;import java.io.*;import java.util.*;
import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.abc.ABC;
public class NormalizeLibraryDebug {
 static Set<String>seen=new HashSet<>();static int annotations;
 static void normalize(VerifyManagement.Ref a,VerifyManagement.Ref b,String key)throws Exception{
  if(!seen.add(a.id()+":"+b.id()))return;
  if(!Arrays.equals(VerifyManagement.info(a.abc(),a.id()),VerifyManagement.info(b.abc(),b.id())))throw new Exception("Unmodified signature drift "+key);
  var old=a.body();var next=b.body();if(old==null||next==null){if(old!=next)throw new Exception("Body missing "+key);return;}
  if(old.max_stack!=next.max_stack||old.max_regs!=next.max_regs||old.init_scope_depth!=next.init_scope_depth||old.max_scope_depth!=next.max_scope_depth||old.exceptions.length!=next.exceptions.length||!Arrays.equals(VerifyManagement.traits(old.traits),VerifyManagement.traits(next.traits)))throw new Exception("Body metadata drift "+key);
  for(int i=0;i<old.exceptions.length;i++){var x=old.exceptions[i];var y=next.exceptions[i];if(x.start!=y.start||x.end!=y.end||x.target!=y.target||x.type_index!=y.type_index||x.name_index!=y.name_index)throw new Exception("Exception drift "+key);}
  var aa=old.getCode().code;var bb=next.getCode().code;if(aa.size()!=bb.size())throw new Exception("Instruction count drift "+key);
  boolean modified=false;
  for(int i=0;i<aa.size();i++){var x=aa.get(i);var y=bb.get(i);var opcode=x.definition.instructionCode;
   if(opcode!=y.definition.instructionCode||x.getAddress()!=y.getAddress()||x.getBytesLength()!=y.getBytesLength()||(x.operands==null?0:x.operands.length)!=(y.operands==null?0:y.operands.length))throw new Exception("Instruction shape drift "+key+":"+i);
   if(opcode==0xef||opcode==0xf0||opcode==0xf1){if(!Arrays.equals(x.operands,y.operands)){y.setOperands(x.operands.clone(),next.getCode(),next);annotations++;modified=true;}continue;}
   for(int n=0;n<(x.operands==null?0:x.operands.length);n++){
    if(n==0&&(opcode==0x40||opcode==0x44))normalize(VerifyManagement.ref(a.abc(),x.operands[n]),VerifyManagement.ref(b.abc(),y.operands[n]),key+"/method-ref");
    else if(x.operands[n]!=y.operands[n])throw new Exception("Non-debug operand drift "+key+":"+i);
   }
  }
  if(modified)next.setModified();
 }
 public static void main(String[]args)throws Exception{
  var old=new SWF(Files.newInputStream(Path.of(args[0])),false);var next=new SWF(Files.newInputStream(Path.of(args[1])),false);
  if(old.getAbcList().size()!=next.getAbcList().size())throw new Exception("ABC membership drift");
  for(int i=0;i<old.getAbcList().size();i++){ABC a=old.getAbcList().get(i).getABC(),b=next.getAbcList().get(i).getABC();if(!Arrays.equals(VerifyManagement.constantPrefix(a,a),VerifyManagement.constantPrefix(b,a)))throw new Exception("Constant prefix drift");}
  var a=VerifyLibraryOnly.methods(old);var b=VerifyLibraryOnly.methods(next);var changed=new HashSet<>(Arrays.asList(args[3].split(",")));changed.add("iinit");
  for(var key:a.keySet())if(!changed.contains(key.split("/")[0].substring(key.split("/")[0].lastIndexOf('.')+1))){if(!b.containsKey(key))throw new Exception("Native method lost "+key);normalize(a.get(key),b.get(key),key);}
  for(var tag:next.getAbcList())((com.jpexs.decompiler.flash.tags.Tag)tag).setModified(true);
  if(Files.exists(Path.of(args[2])))throw new Exception("New private output required");try(var out=Files.newOutputStream(Path.of(args[2]),StandardOpenOption.CREATE_NEW)){next.saveTo(out);}
  System.out.println("{\"restoredDebugAnnotations\":"+annotations+",\"nonDebugOperandChangesAllowed\":false}");
 }
}

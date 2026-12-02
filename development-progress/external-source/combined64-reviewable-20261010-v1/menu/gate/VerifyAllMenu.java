import java.nio.file.*;import java.util.*;
import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.abc.*;import com.jpexs.decompiler.flash.abc.types.*;import com.jpexs.decompiler.flash.abc.types.traits.*;
public class VerifyAllMenu {
 public static void main(String[] args)throws Exception {
  var swf=new SWF(Files.newInputStream(Path.of(args[0])),false);var report=new VerifyOwnedBytecode.Report();int found=0;
  for(var tag:swf.getAbcList()){ABC abc=tag.getABC();for(int c=0;c<abc.instance_info.size();c++){
   var instance=abc.instance_info.get(c);if(!VerifyManagement.name(abc,instance).equals("red.game.witcher3.menus.mainmenu.IngameMenu"))continue;found++;
   Set<Integer> methods=new TreeSet<>();methods.add(instance.iinit_index);methods.add(abc.class_info.get(c).cinit_index);
   VerifyOwnedBytecode.requireTraits(instance.instance_traits,methods);VerifyOwnedBytecode.requireTraits(abc.class_info.get(c).static_traits,methods);
   for(var script:abc.script_info)for(var trait:script.traits.traits)if(trait instanceof TraitClass&&((TraitClass)trait).class_info==c)methods.add(script.init_index);
   Map<Integer,MethodBody> bodies=new HashMap<>();for(var b:abc.bodies)bodies.put(b.method_info,b);
   Deque<Integer> pending=new ArrayDeque<>(methods);Set<Integer> seen=new HashSet<>();
   while(!pending.isEmpty()){int id=pending.remove();if(!seen.add(id))continue;var b=bodies.get(id);if(b==null){report.fail("IngameMenu",-1,"required_body_missing:"+id);continue;}
    for(var instruction:b.getCode().code)if(instruction.definition.instructionCode==0x40&&methods.add(instruction.operands[0]))pending.add(instruction.operands[0]);
   }
   for(int id:methods){var b=bodies.get(id);if(b!=null)VerifyOwnedBytecode.verifyBody(abc,b,report,"IngameMenu/method#"+id);}
  }}
  if(found!=1)report.fail("IngameMenu",-1,"class_missing_or_duplicate");if(report.methods==0)report.fail("IngameMenu",-1,"no_methods_checked");
  System.out.println(VerifyOwnedBytecode.json(report));if(report.failureCount!=0)System.exit(1);
 }
}

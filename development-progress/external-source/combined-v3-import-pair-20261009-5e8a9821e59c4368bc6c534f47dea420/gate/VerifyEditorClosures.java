import java.nio.file.*;import java.util.*;import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.abc.types.traits.*;
public class VerifyEditorClosures {
 public static void main(String[] args)throws Exception{
  var s=new SWF(Files.newInputStream(Path.of(args[0])),false);var report=new VerifyOwnedBytecode.Report();int count=0;
  for(var tag:s.getAbcList()){var a=tag.getABC();for(var c:a.instance_info){if(!VerifyManagement.name(a,c).endsWith("."+args[1]))continue;
   for(var t:c.instance_traits.traits){if(!(t instanceof TraitMethodGetterSetter)||!VerifyManagement.traitName(a,t).endsWith(args[2]))continue;
    var b=VerifyManagement.ref(a,((TraitMethodGetterSetter)t).method_info).body();for(var instruction:b.getCode().code)if(instruction.definition.instructionCode==0x40){var nested=VerifyManagement.ref(a,instruction.operands[0]).body();VerifyOwnedBytecode.verifyBody(a,nested,report,"editorClosure"+count);count++;}
   }
  }}
  if(count!=2)throw new Exception("Expected two scoped current/accept callbacks");System.out.println(VerifyOwnedBytecode.json(report));if(report.failureCount!=0)System.exit(1);
 }
}

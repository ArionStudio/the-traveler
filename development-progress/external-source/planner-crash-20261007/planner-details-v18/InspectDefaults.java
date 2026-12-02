import java.io.FileInputStream;
import java.util.Arrays;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.MethodInfo;
import com.jpexs.decompiler.flash.abc.types.ValueKind;
public class InspectDefaults {
 public static void main(String[] args) throws Exception {
  ABC abc=new SWF(new FileInputStream(args[0]),false).getAbcList().get(0).getABC();
  for(int i=0;i<abc.method_info.size();i++){
   MethodInfo info=abc.method_info.get(i);
   if(info.getName(abc.constants).contains("wpSetText")){
    System.out.println("methodIndex="+i+" identity="+info.getName(abc.constants));
    System.out.println("paramCount="+info.param_types.length+" flags="+info.flags+" hasOptional="+info.flagHas_optional());
    System.out.println("paramTypes="+Arrays.toString(info.param_types));
    for(int t:info.param_types)System.out.println("type="+abc.constants.multinameToString(t));
    for(ValueKind value:info.optional)System.out.println("optional kind="+value.value_kind+" index="+value.value_index+" resolved="+value.toString(abc)+" asm="+value.toASMString(abc));
   }
  }
 }
}

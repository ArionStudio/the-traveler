import java.io.FileInputStream;
import java.util.ArrayList;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.MethodBody;
import com.jpexs.decompiler.flash.abc.avm2.instructions.AVM2Instruction;
public class InspectFormatterOffsets {
 public static void main(String[] args)throws Exception{
  ABC abc=new SWF(new FileInputStream(args[0]),false).getAbcList().get(0).getABC();
  for(MethodBody body:abc.bodies)if(abc.method_info.get(body.method_info).getName(abc.constants).endsWith("/wpSetText")){
   for(AVM2Instruction instruction:body.getCode().code)System.out.printf("0x%04x %s%n",instruction.getAddress(),instruction.toStringNoAddress(abc.constants,new ArrayList<>()));
  }
 }
}

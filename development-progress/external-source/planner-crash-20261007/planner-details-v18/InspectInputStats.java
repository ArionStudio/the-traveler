import java.io.FileInputStream;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.MethodBody;
import com.jpexs.decompiler.flash.abc.avm2.CodeStats;
public class InspectInputStats {
 public static void main(String[] args)throws Exception {
  ABC abc=new SWF(new FileInputStream(args[0]),false).getAbcList().get(0).getABC();
  for(MethodBody body:abc.bodies){
   String name=abc.method_info.get(body.method_info).getName(abc.constants);
   if(name.contains("MapMenu/")&&(name.endsWith("/wpHandleInput")||name.endsWith("/wpShow")||name.endsWith("/wpToggleClick")||name.endsWith("/handleInput"))){
    body.getCode().checkValidOffsets(body);
    CodeStats stats=body.getCode().getStats(abc,body,body.init_scope_depth,false);
    System.out.println(name+" flags="+abc.method_info.get(body.method_info).flags+" stackDeclared="+body.max_stack+" computed="+stats.maxstack+" localsDeclared="+body.max_regs+" computed="+stats.maxlocal+" scopeDeclared="+body.max_scope_depth+" computed="+stats.maxscope+" offsetsValid=true");
    if(stats.maxstack>body.max_stack||stats.maxlocal>body.max_regs||stats.maxscope>body.max_scope_depth)throw new Exception("Metadata underallocated");
   }
  }
 }
}

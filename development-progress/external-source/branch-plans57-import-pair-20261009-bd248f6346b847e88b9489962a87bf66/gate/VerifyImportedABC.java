import java.nio.file.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
public class VerifyImportedABC {
 static byte[] bytes(com.jpexs.decompiler.flash.abc.ABC a)throws Exception{var out=new java.io.ByteArrayOutputStream();a.saveTo(out);return out.toByteArray();}
 public static void main(String[] args)throws Exception{
  SWF a=new SWF(Files.newInputStream(Path.of(args[0])),false),b=new SWF(Files.newInputStream(Path.of(args[1])),false);
  var aa=a.getAbcList();var bb=b.getAbcList();if(aa.size()!=bb.size())throw new Exception("ABC count changed");
  for(int i=0;i<aa.size();i++)if(!Arrays.equals(bytes(aa.get(i).getABC()),bytes(bb.get(i).getABC())))throw new Exception("ABC changed "+i);
  System.out.println("{\"importedABCsByteIdentical\":"+aa.size()+",\"assetConversionRuntimeVerified\":false}");
 }
}

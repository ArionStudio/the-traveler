import java.nio.file.*;import java.util.*;import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.tags.*;
public class VerifyImportedABC{
static List<byte[]> abcs(String path)throws Exception{SWF s=new SWF(Files.newInputStream(Path.of(path)),false);List<byte[]> r=new ArrayList<>();for(Tag t:s.getTags())if(t instanceof DoABC2Tag)r.add(t.getOriginalData());return r;}
public static void main(String[] args)throws Exception{List<byte[]> a=abcs(args[0]),b=abcs(args[1]);if(a.isEmpty()||a.size()!=b.size())throw new Exception("ABC carrier count mismatch");for(int i=0;i<a.size();i++)if(!Arrays.equals(a.get(i),b.get(i)))throw new Exception("ABC bytes changed "+i);System.out.println("allImportedABCCarriersByteIdentical="+a.size());}}

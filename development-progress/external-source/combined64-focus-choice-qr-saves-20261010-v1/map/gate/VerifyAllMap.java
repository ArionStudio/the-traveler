import java.nio.file.*;import java.util.*;import com.jpexs.decompiler.flash.SWF;
public class VerifyAllMap{public static void main(String[] a)throws Exception{var r=VerifyOwnedBytecode.verify(new SWF(Files.newInputStream(Path.of(a[0])),false),Collections.emptySet(),Arrays.asList(""));System.out.println(VerifyOwnedBytecode.json(r));if(r.failureCount!=0)System.exit(1);}}

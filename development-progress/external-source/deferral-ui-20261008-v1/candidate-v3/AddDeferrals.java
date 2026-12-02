import java.nio.file.*;
import java.io.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.*;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.avm2.parser.script.*;
public class AddDeferrals {
 public static void main(String[] args) throws Exception {
  SWF swf=new SWF(Files.newInputStream(Path.of(args[0])),false);
  int index=0;
  while(index<swf.getTags().size() && !(swf.getTags().get(index) instanceof DoABC2Tag))index++;
  if(index==swf.getTags().size())throw new Exception("No native ABC carrier");
  DoABC2Tag tag=new DoABC2Tag(swf);tag.name="TravelerDeferredStops";tag.flags=1;
  swf.addTag(index,tag);swf.clearAbcListCache();swf.resetAbcIndex();
  ABC abc=tag.getABC(); AbcIndexing compileIndex=swf.getAbcIndex(); compileIndex.selectAbc(abc);
  ActionScript3Parser.compile(Files.readString(Path.of(args[1])),abc,compileIndex,"TravelerDeferredStops.as",0,0,false,"");
  System.out.println("counts="+abc.instance_info.size()+","+abc.bodies.size()+",scripts="+abc.script_info.size()); if(abc.instance_info.size()<1 || abc.bodies.size()<10)throw new Exception("Missing browser class");
  try(OutputStream out=Files.newOutputStream(Path.of(args[2]))){swf.saveTo(out);}
  System.out.println("Private support class="+abc.instance_info.size()+" methodBodies="+abc.bodies.size()+" addedBeforeNativeABC="+index);
 }
}

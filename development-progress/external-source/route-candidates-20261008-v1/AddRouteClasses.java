import java.nio.file.*;import java.io.*;
import com.jpexs.decompiler.flash.*;import com.jpexs.decompiler.flash.tags.*;
import com.jpexs.decompiler.flash.abc.*;import com.jpexs.decompiler.flash.abc.avm2.parser.script.*;
public class AddRouteClasses {
 public static void main(String[] args)throws Exception {
  SWF swf;try(InputStream in=Files.newInputStream(Path.of(args[0]))){swf=new SWF(in,false);}
  int map=-1;for(int i=0;i<swf.getTags().size();i++){Tag t=swf.getTags().get(i);if(t instanceof DoABC2Tag && ((DoABC2Tag)t).getABC().findClassByName("red.game.witcher3.menus.worldmap.MapMenu")>=0){map=i;break;}}
  if(map<0)throw new Exception("MapMenu carrier missing");DoABC2Tag tag=new DoABC2Tag(swf);tag.flags=1;tag.name="TheTravelerRouteCandidates";swf.addTag(map,tag);ABC abc=tag.getABC();AbcIndexing index=swf.getAbcIndex();
  for(int i=1;i<3;i++){index.selectAbc(abc);Path src=Path.of(args[i]);System.out.println("COMPILING "+i+" "+src+" classes="+abc.instance_info.size());ActionScript3Parser.compile(Files.readString(src),abc,index,src.getFileName().toString(),i-1,0,false,"");index.refreshAbc(abc);}tag.setModified(true);
  try(OutputStream out=Files.newOutputStream(Path.of(args[3]),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){swf.saveTo(out);}
  System.out.println("AddedOwnedClasses="+abc.instance_info.size()+" methodBodies="+abc.bodies.size());
 }
}

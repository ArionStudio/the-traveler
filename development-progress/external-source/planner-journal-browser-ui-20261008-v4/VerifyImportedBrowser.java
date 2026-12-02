import java.nio.file.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.*;
import com.jpexs.decompiler.flash.abc.*;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;
public class VerifyImportedBrowser {
 public static void main(String[] args) throws Exception {
  SWF before=new SWF(Files.newInputStream(Path.of(args[0])),false);
  SWF after=new SWF(Files.newInputStream(Path.of(args[1])),false);
  List<Tag> b=new ArrayList<>(),a=new ArrayList<>();
  for(Tag t:before.getTags())if(t instanceof DoABC2Tag)b.add(t);
  for(Tag t:after.getTags())if(t instanceof DoABC2Tag)a.add(t);
  if(b.size()!=a.size())throw new Exception("ABC tag count changed after native import");
  for(int i=0;i<b.size();i++)if(!Arrays.equals(b.get(i).getOriginalData(),a.get(i).getOriginalData()))throw new Exception("ABC changed after native import at "+i);
  int helpers=0,nativeMaps=0; Set<String> ownMethods=new TreeSet<>();
  for(Tag t:after.getTags())if(t instanceof DoABC2Tag){
   DoABC2Tag d=(DoABC2Tag)t;ABC abc=d.getABC();
   for(InstanceInfo instance:abc.instance_info){
    String name=instance.getName(abc.constants).getNameWithNamespace(new HashSet<String>(),abc,abc.constants,false).toString();
    if(name.equals("TravelerJournalBrowser")){
     helpers++;if(abc.instance_info.size()!=1 || abc.bodies.size()!=26)throw new Exception("Unexpected support class/bodies");
     System.out.println("supportClasses="+abc.instance_info.size()+" supportBodies="+abc.bodies.size());
    }
    if(name.equals("red.game.witcher3.menus.worldmap.MapMenu")){
     nativeMaps++;
     for(Trait trait:instance.instance_traits.traits){if(!(trait instanceof TraitMethodGetterSetter))continue;String method=trait.getName(abc).getName(new HashSet<String>(),abc,abc.constants,new ArrayList<>(),false,false);if(method.startsWith("wj") || method.equals("ConfigureTravelerJournalBrowser") || method.equals("RefreshTravelerJournalBrowser"))ownMethods.add(method);}
    }
   }
  }
  if(helpers!=1 || nativeMaps!=1 || !ownMethods.contains("ConfigureTravelerJournalBrowser") || !ownMethods.contains("wjOwnFocusCurrent") || !ownMethods.contains("wjFrame") || ownMethods.size()<20)throw new Exception("Missing/duplicate compiled browser methods "+ownMethods);
  System.out.println("ABCTagsByteIdenticalAfterNativeImport="+b.size());
  System.out.println("nativeMapMenuClasses="+nativeMaps+" ownedMethods="+ownMethods.size()+" methods="+ownMethods);
 }
}

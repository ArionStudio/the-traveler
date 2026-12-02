import java.nio.file.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.*;
import com.jpexs.decompiler.flash.abc.*;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;

public class VerifyImportedManual {
 static List<Tag> abcTags(SWF swf) {
  List<Tag> result=new ArrayList<>();
  for(Tag t:swf.getTags()) if(t instanceof DoABC2Tag) result.add(t);
  return result;
 }
 static Set<String> methods(SWF swf,String prefix) throws Exception {
  Set<String> result=new TreeSet<>();
  for(Tag t:abcTags(swf)) {
   ABC abc=((DoABC2Tag)t).getABC();
   for(InstanceInfo instance:abc.instance_info) {
    String name=instance.getName(abc.constants).getNameWithNamespace(new HashSet<String>(),abc,abc.constants,false).toString();
    if(!name.equals("red.game.witcher3.menus.worldmap.MapMenu")) continue;
    for(Trait trait:instance.instance_traits.traits) {
     if(!(trait instanceof TraitMethodGetterSetter)) continue;
     String method=trait.getName(abc).getName(new HashSet<String>(),abc,abc.constants,new ArrayList<>(),false,false);
     boolean journal=method.startsWith("wj")||method.equals("ConfigureTravelerJournalBrowser")||method.equals("RefreshTravelerJournalBrowser");
     boolean route=method.startsWith("trp")||method.startsWith("trd")||method.matches("(?:Get|Set|Clear|Request)TravelerRouteProbe(?:Generation|Status)?");
     if(prefix.equals("journal")?journal:route) result.add(method);
    }
   }
  }
  return result;
 }
 public static void main(String[] args) throws Exception {
  if(args.length!=2) throw new Exception("Usage: VerifyImportedManual candidate.swf imported.gfx");
  SWF before=new SWF(Files.newInputStream(Path.of(args[0])),false);
  SWF after=new SWF(Files.newInputStream(Path.of(args[1])),false);
  List<Tag> b=abcTags(before),a=abcTags(after);
  if(b.size()!=2||a.size()!=2) throw new Exception("Expected exactly two ABC carrier tags");
  for(int i=0;i<b.size();i++) if(!Arrays.equals(b.get(i).getOriginalData(),a.get(i).getOriginalData())) throw new Exception("ABC tag bytes changed after native import at "+i);
  int browsers=0,manuals=0,maps=0;
  Set<String> wm=new TreeSet<>();
  for(Tag t:a) {
   ABC abc=((DoABC2Tag)t).getABC();
   for(InstanceInfo instance:abc.instance_info) {
    String name=instance.getName(abc.constants).getNameWithNamespace(new HashSet<String>(),abc,abc.constants,false).toString();
    if(name.equals("TravelerJournalBrowser")) {
     browsers++;
     if(abc.instance_info.size()!=2||abc.bodies.size()!=57||abc.findClassByName("TravelerManualSelection")<0) throw new Exception("Unexpected two-class support ABC");
    }
    if(name.equals("TravelerManualSelection")) manuals++;
    if(name.equals("red.game.witcher3.menus.worldmap.MapMenu")) {
     maps++;
     for(Trait trait:instance.instance_traits.traits) {
      String n=trait.getName(abc).getName(new HashSet<String>(),abc,abc.constants,new ArrayList<>(),false,false);
      if(n.startsWith("wm")) wm.add(n);
     }
    }
   }
  }
  if(browsers!=1||manuals!=1||maps!=1||wm.size()!=57||!wm.contains("wmSummary")||!wm.contains("wmSetListRow")||!wm.contains("wmBeginHeld")||!wm.contains("wmCanAdd")||!wm.contains("wmHandleInput")||!wm.contains("wmReceive")||!wm.contains("wmFrame")) throw new Exception("Missing/duplicate reviewed classes or57 manual traits: "+wm);
  Set<String> journal=methods(after,"journal"),route=methods(after,"route");
  if(journal.size()<26||route.size()<25||!journal.contains("wjOwnFocusCurrent")||!journal.contains("wjFrame")||!journal.equals(methods(before,"journal"))||!route.equals(methods(before,"route"))) throw new Exception("Journal/route method set changed or incomplete");
  System.out.println("ABCTagsByteIdenticalAfterNativeImport=2");
  System.out.println("supportClasses=2 supportBodies=57 Browser=1 ManualSelection=1 nativeMapMenuClasses=1 manualTraits=57");
  System.out.println("journalMethodsPreserved="+journal.size()+" routeMethodsPreserved="+route.size());
  System.out.println("NativeRuntimeVerified=false NativeRenderingVerified=false");
 }
}

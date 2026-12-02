import java.nio.file.*;import java.nio.charset.StandardCharsets;import com.jpexs.decompiler.flash.tags.gfx.ExporterInfo;import java.util.*;import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.tags.*;import com.jpexs.decompiler.flash.abc.*;import com.jpexs.decompiler.flash.abc.types.*;
public class VerifyImportedDeferrals {
 static List<Tag> abc(SWF s){List<Tag> r=new ArrayList<>();for(Tag t:s.getTags())if(t instanceof DoABC2Tag)r.add(t);return r;}
 static List<Tag> assets(SWF s){List<Tag> r=new ArrayList<>();for(Tag t:s.getTags())if(!(t instanceof DoABC2Tag))r.add(t);return r;}
 static Map<String,Integer> classes(SWF s){Map<String,Integer> r=new TreeMap<>();for(Tag t:abc(s)){ABC a=((DoABC2Tag)t).getABC();for(InstanceInfo i:a.instance_info){String n=i.getName(a.constants).getNameWithNamespace(new HashSet<String>(),a,a.constants,false).toString();r.put(n,r.getOrDefault(n,0)+1);}}return r;}
 public static void main(String[] args)throws Exception{
  if(args.length!=3)throw new Exception("candidate.swf imported.gfx prior-v10-imported.gfx required");
  SWF before=new SWF(Files.newInputStream(Path.of(args[0])),false),after=new SWF(Files.newInputStream(Path.of(args[1])),false);
  if(before.displayRect.Xmin!=after.displayRect.Xmin||before.displayRect.Xmax!=after.displayRect.Xmax||before.displayRect.Ymin!=after.displayRect.Ymin||before.displayRect.Ymax!=after.displayRect.Ymax||before.frameRate!=after.frameRate||before.frameCount!=after.frameCount)throw new Exception("Native frame header drift");
  List<Tag>b=abc(before),a=abc(after);if(b.size()!=a.size()||b.size()!=5)throw new Exception("Expected five ABC tags");
  for(int i=0;i<b.size();i++)if(!Arrays.equals(b.get(i).getOriginalData(),a.get(i).getOriginalData()))throw new Exception("Imported ABC bytes differ at "+i);
  SWF baseline=new SWF(Files.newInputStream(Path.of(args[2])),false);
  List<Tag>x=assets(baseline),y=assets(after);if(x.size()!=y.size()||x.size()!=855)throw new Exception("Imported native asset count drift");
  String oldPrefix=baseline.getExporterInfo().prefix,newPrefix=after.getExporterInfo().prefix;
  if(!oldPrefix.matches("panel-worldmap\\{[0-9a-f]{8}\\}")||!newPrefix.matches("panel-worldmap\\{[0-9a-f]{8}\\}"))throw new Exception("Unexpected native asset namespace");
  int exact=0,normalized=0;
  for(int i=0;i<x.size();i++){
   Tag left=x.get(i),right=y.get(i);if(left.getId()!=right.getId())throw new Exception("Native tag type drift "+i);
   byte[] lb=left.getOriginalData(),rb=right.getOriginalData();
   if(Arrays.equals(lb,rb)){exact++;continue;}
   if(left.getId()!=1000&&left.getId()!=1009)throw new Exception("Native asset bytes drift "+i);
   String ls=new String(lb,StandardCharsets.ISO_8859_1),rs=new String(rb,StandardCharsets.ISO_8859_1);
   if(!ls.contains(oldPrefix)||!rs.contains(newPrefix)||!ls.replace(oldPrefix,"panel-worldmap{00000000}").equals(rs.replace(newPrefix,"panel-worldmap{00000000}")))throw new Exception("Asset diff exceeds generated namespace "+i);
   normalized++;
  }
  if(exact!=849||normalized!=6)throw new Exception("Unexpected namespace-only delta count");
  Map<String,Integer> old=classes(before),now=classes(after);if(!old.equals(now))throw new Exception("Duplicate/missing owned classes");
  for(String n:Arrays.asList("TravelerJournalBrowser","TravelerManualSelection","TravelerRouteCandidateAdapter","TravelerRouteEligibility","TravelerNextDestination","TravelerDeferredStops","red.game.witcher3.menus.worldmap.MapMenu"))if(now.getOrDefault(n,0)!=1)throw new Exception("Missing class "+n);
  System.out.println("{\"frameHeaderUnchanged\":true,\"allCookedABCBytesExactlyMatchCandidate\":true,\"ABCTagsByteIdentical\":"+a.size()+",\"nativeImportedNonABCTags\":"+x.size()+",\"nativeTagsByteIdenticalToPriorImport\":"+exact+",\"generatedNamespaceOnlyTags\":"+normalized+",\"allNativeTagsEqualAfterExactNamespaceNormalization\":true,\"ownedClassesExactlyOnce\":7,\"nativeTexturePixelsVerified\":false,\"nativeRenderingVerified\":false}");
 }
}

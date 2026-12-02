import java.nio.file.*;import java.io.*;import java.util.*;import java.security.*;
import com.jpexs.decompiler.flash.*;import com.jpexs.decompiler.flash.tags.*;
public class AuditRouteCandidate {
 static SWF read(String p)throws Exception{try(InputStream in=Files.newInputStream(Path.of(p))){return new SWF(in,false);}}
 static String hash(byte[] b)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));}
 public static void main(String[] a)throws Exception{
  SWF base=read(a[0]),next=read(a[1]);List<String>b=new ArrayList<>(),n=new ArrayList<>();Map<String,String> oldSupport=new HashMap<>(),newSupport=new HashMap<>();Map<String,Integer> counts=new TreeMap<>();
  String[] names={"TravelerJournalBrowser","TravelerManualSelection","TravelerRouteEligibility","TravelerRouteCandidateAdapter","red.game.witcher3.menus.worldmap.MapMenu"};
  for(Tag t:base.getTags())if(t instanceof DoABC2Tag){DoABC2Tag d=(DoABC2Tag)t;for(String name:names)if(d.getABC().findClassByName(name)>=0)oldSupport.put(name,hash(t.getData()));}else b.add(t.getId()+":"+hash(t.getData()));
  for(Tag t:next.getTags())if(t instanceof DoABC2Tag){DoABC2Tag d=(DoABC2Tag)t;for(String name:names)if(d.getABC().findClassByName(name)>=0){newSupport.put(name,hash(t.getData()));counts.put(name,counts.getOrDefault(name,0)+1);}}else n.add(t.getId()+":"+hash(t.getData()));
  if(!b.equals(n))throw new Exception("Native assets changed");for(String name:new String[]{"TravelerJournalBrowser","TravelerManualSelection"})if(!Objects.equals(oldSupport.get(name),newSupport.get(name)))throw new Exception("Existing support ABC changed "+name);
  for(String name:names)if(counts.getOrDefault(name,0)!=1)throw new Exception("Class duplicate/missing "+name);
  System.out.println("{\"valid\":true,\"nativeNonABCTagsByteIdentical\":"+b.size()+",\"browserManualSupportABCByteIdentical\":true,\"oneEachOwnedFourClassesAndMapMenu\":true,\"nativeRuntimeVerified\":false}");
 }
}

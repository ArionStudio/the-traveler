import java.nio.file.*;import java.nio.charset.StandardCharsets;import java.util.*;import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.tags.*;
public class VerifyImportedPair {
 static byte[] abc(com.jpexs.decompiler.flash.abc.ABC x)throws Exception{var b=new java.io.ByteArrayOutputStream();x.saveTo(b);return b.toByteArray();}
 static List<Tag> assets(SWF s){var rows=new ArrayList<Tag>();for(Tag t:s.getTags())if(!(t instanceof DoABC2Tag))rows.add(t);return rows;}
 public static void main(String[] args)throws Exception{
 if(args.length!=4)throw new Exception("candidate imported prior-import exactnamespace required");
 var source=new SWF(Files.newInputStream(Path.of(args[0])),false);var imported=new SWF(Files.newInputStream(Path.of(args[1])),false);var prior=new SWF(Files.newInputStream(Path.of(args[2])),false);
 if(source.displayRect.Xmin!=imported.displayRect.Xmin||source.displayRect.Xmax!=imported.displayRect.Xmax||source.displayRect.Ymin!=imported.displayRect.Ymin||source.displayRect.Ymax!=imported.displayRect.Ymax||source.frameRate!=imported.frameRate||source.frameCount!=imported.frameCount)throw new Exception("Source frame header differs");
 var a=source.getAbcList();var b=imported.getAbcList();if(a.size()!=b.size()||a.size()==0)throw new Exception("ABC membership differs");for(int i=0;i<a.size();i++)if(!Arrays.equals(abc(a.get(i).getABC()),abc(b.get(i).getABC())))throw new Exception("Serialized ABC differs "+i);
 var x=assets(prior);var y=assets(imported);if(x.size()!=y.size()||x.isEmpty())throw new Exception("Converted native asset membership differs");
 String left=prior.getExporterInfo().prefix,right=imported.getExporterInfo().prefix,pattern=java.util.regex.Pattern.quote(args[3])+"\\{[0-9a-f]{8}\\}";if(!left.matches(pattern)||!right.matches(pattern))throw new Exception("Exact generated namespace required");int same=0,normalized=0;
 for(int i=0;i<x.size();i++){Tag p=x.get(i),q=y.get(i);if(p.getId()!=q.getId())throw new Exception("Converted native tag type differs "+i);byte[] pp=p.getOriginalData(),qq=q.getOriginalData();if(Arrays.equals(pp,qq)){same++;continue;}if(p.getId()!=1000&&p.getId()!=1009)throw new Exception("Native asset drift "+i);String u=new String(pp,StandardCharsets.ISO_8859_1),v=new String(qq,StandardCharsets.ISO_8859_1);if(!u.contains(left)||!v.contains(right)||!u.replace(left,args[3]+"{00000000}").equals(v.replace(right,args[3]+"{00000000}")))throw new Exception("Asset difference exceeds exact generated namespace "+i);normalized++;}
 System.out.println("{\"frameHeaderUnchanged\":true,\"allSerializedABCsByteIdentical\":"+a.size()+",\"nativeImportedNonABCTags\":"+x.size()+",\"nativeTagsByteIdenticalToPriorImport\":"+same+",\"generatedNamespaceOnlyTags\":"+normalized+",\"allNativeTagsEqualAfterExactNamespaceNormalization\":true,\"nativeTexturePixelsVerified\":false,\"nativeRenderingVerified\":false}");
 }
}

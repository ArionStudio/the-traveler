import com.jpexs.decompiler.flash.abc.types.MethodBody;
import java.nio.file.*;import java.util.*;import com.jpexs.decompiler.flash.SWF;
public class VerifyRouteChangesAssets{
 static int debugPositionChanges=0,typeNameAliases=0;
 static boolean typeNameAlias(VerifyManagement.Ref a,int x,VerifyManagement.Ref b,int y)throws Exception{
  var p=a.abc().constants.getMultiname(x);var q=b.abc().constants.getMultiname(y);
  if(p.kind!=com.jpexs.decompiler.flash.abc.types.Multiname.TYPENAME||q.kind!=p.kind)return false;
  var u=new java.io.ByteArrayOutputStream();var v=new java.io.ByteArrayOutputStream();
  new com.jpexs.decompiler.flash.abc.ABCOutputStream(u).writeMultiname(p);new com.jpexs.decompiler.flash.abc.ABCOutputStream(v).writeMultiname(q);
  return Arrays.equals(u.toByteArray(),v.toByteArray());
 }

    static boolean sameTraits(VerifyManagement.Ref a,VerifyManagement.Ref b)throws Exception{
  var x=a.body().traits;var y=b.body().traits;if(x.traits.size()!=y.traits.size())return false;
  var normalized=new com.jpexs.decompiler.flash.abc.types.traits.Traits();
  for(int i=0;i<x.traits.size();i++){
   var p=x.traits.get(i);var q=y.traits.get(i);
   if(p instanceof com.jpexs.decompiler.flash.abc.types.traits.TraitSlotConst && q instanceof com.jpexs.decompiler.flash.abc.types.traits.TraitSlotConst){
    var old=(com.jpexs.decompiler.flash.abc.types.traits.TraitSlotConst)p;var now=((com.jpexs.decompiler.flash.abc.types.traits.TraitSlotConst)q).clone();
    if(old.type_index!=now.type_index){if(!typeNameAlias(a,old.type_index,b,now.type_index))return false;now.type_index=old.type_index;typeNameAliases++;}normalized.traits.add(now);
   }else normalized.traits.add(q);
  }
  return Arrays.equals(VerifyManagement.traits(x),VerifyManagement.traits(normalized));
 }
 static void equivalent(VerifyManagement.Ref a,VerifyManagement.Ref b,Set<String> seen,String key)throws Exception{
        if(!seen.add(a.id()+":"+b.id()))return;
        if(!Arrays.equals(VerifyManagement.info(a.abc(),a.id()),VerifyManagement.info(b.abc(),b.id())))throw new Exception("Unowned method signature changed "+key);
        MethodBody x=a.body(),y=b.body();if(x==null||y==null){if(x!=y)throw new Exception("Unowned body missing "+key);return;}
        if(x.max_stack!=y.max_stack||x.max_regs!=y.max_regs||x.init_scope_depth!=y.init_scope_depth||x.max_scope_depth!=y.max_scope_depth||x.exceptions.length!=y.exceptions.length||!sameTraits(a,b))throw new Exception("Unowned body metadata changed "+key+" old="+x.max_stack+","+x.max_regs+","+x.init_scope_depth+","+x.max_scope_depth+","+x.exceptions.length+" new="+y.max_stack+","+y.max_regs+","+y.init_scope_depth+","+y.max_scope_depth+","+y.exceptions.length);
        for(int i=0;i<x.exceptions.length;i++){var e=x.exceptions[i];var f=y.exceptions[i];if(e.start!=f.start||e.end!=f.end||e.target!=f.target||e.type_index!=f.type_index||e.name_index!=f.name_index)throw new Exception("Unowned exception changed "+key);}
        var xx=x.getCode().code;var yy=y.getCode().code;if(xx.size()!=yy.size())throw new Exception("Unowned instruction count changed "+key);
        for(int i=0;i<xx.size();i++){var p=xx.get(i);var q=yy.get(i);
            if(p.definition.instructionCode!=q.definition.instructionCode||p.getAddress()!=q.getAddress()||p.getBytesLength()!=q.getBytesLength()||(p.operands==null?0:p.operands.length)!=(q.operands==null?0:q.operands.length))throw new Exception("Unowned instruction shape changed "+key+":"+i);
            if(p.definition.instructionCode!=0xEF && p.definition.instructionCode!=0xF0 && p.definition.instructionCode!=0x40 && p.definition.instructionCode!=0x44 && !p.toStringNoAddress(a.abc().constants,new ArrayList<>()).equals(q.toStringNoAddress(b.abc().constants,new ArrayList<>())))throw new Exception("Unowned resolved operand changed "+key+":"+i);
            for(int n=0;n<(p.operands==null?0:p.operands.length);n++){
                if((p.definition.instructionCode==0xEF && n==3)||(p.definition.instructionCode==0xF0 && n==0)){if(p.operands[n]!=q.operands[n])debugPositionChanges++;}
                else if(n==0&&(p.definition.instructionCode==0x40||p.definition.instructionCode==0x44))equivalent(VerifyManagement.ref(a.abc(),p.operands[n]),VerifyManagement.ref(b.abc(),q.operands[n]),seen,key+"/method-ref");
                else if(p.operands[n]!=q.operands[n] && p.definition.operands[n]==com.jpexs.decompiler.flash.abc.avm2.AVM2Code.DAT_MULTINAME_INDEX && typeNameAlias(a,p.operands[n],b,q.operands[n]))typeNameAliases++;
                else if(p.operands[n]!=q.operands[n])throw new Exception("Unowned instruction operand changed "+key+":"+i);
            }
        }
    }

 public static void main(String[] args)throws Exception{
  SWF old=new SWF(Files.newInputStream(Path.of(args[0])),false),next=new SWF(Files.newInputStream(Path.of(args[1])),false);
  var a=VerifyManagement.assets(old);var b=VerifyManagement.assets(next);
  if(a.size()!=b.size())throw new Exception("Asset count drift");
  for(int i=0;i<a.size();i++)if(a.get(i).getId()!=b.get(i).getId()||!Arrays.equals(a.get(i).getOriginalData(),b.get(i).getOriginalData()))throw new Exception("Native asset changed "+i);
  if(next.getAbcList().size()!=old.getAbcList().size()+1)throw new Exception("Expected one added support ABC");
  var retained=new ArrayList<com.jpexs.decompiler.flash.tags.ABCContainerTag>();int addedTags=0;
  for(var tag:next.getAbcList()){
   if(tag.getABC().findClassByName("TravelerRouteChanges")>=0){
    if(tag.getABC().instance_info.size()!=1)throw new Exception("Unexpected added classes");addedTags++;
   }else retained.add(tag);
  }
  if(addedTags!=1||retained.size()!=old.getAbcList().size())throw new Exception("Support membership mismatch");
  int support=0;
  for(int i=0;i<old.getAbcList().size();i++){
   var x=old.getAbcList().get(i);var y=retained.get(i);
   if(x.getABC().findClassByName("red.game.witcher3.menus.worldmap.MapMenu")<0){if(!Arrays.equals(((com.jpexs.decompiler.flash.tags.Tag)x).getOriginalData(),((com.jpexs.decompiler.flash.tags.Tag)y).getOriginalData()))throw new Exception("Unchanged ABC drift "+i);support++;}
   if(!Arrays.equals(VerifyManagement.constantPrefix(x.getABC(),x.getABC()),VerifyManagement.constantPrefix(y.getABC(),x.getABC())))throw new Exception("Old constant pool drift "+i);
  }
  var before=VerifyManagement.nativeBodies(old);var after=VerifyManagement.nativeBodies(next);int matched=0,exact=0,changed=0;
  var changedNames=Set.of("dfInit","dfReset","dfDispose","dfDrawControls","wmInfo","wmDraw","ndDrawDetails","cfActions","cfActivate","cfCapture","cfCurrent","wmInfoHeight");
  for(var key:before.keySet()){
   if(!after.containsKey(key))throw new Exception("Missing original body "+key);
   if(key.contains("MapMenu/")&&(key.endsWith("/iinit")||changedNames.stream().anyMatch(n->key.contains(":MapMenu."+n+"/")))){changed++;continue;}
   var x=before.get(key);var y=after.get(key);equivalent(x,y,new HashSet<>(),key);matched++;
   if(x.body()==null||Arrays.equals(x.body().getCodeBytes(),y.body().getCodeBytes()))exact++;
  }
  if(changed!=13)throw new Exception("Changed method allowlist mismatch "+changed);
  var added=new HashSet<>(after.keySet());added.removeAll(before.keySet());
  var newMap=Set.of("rcInit","rcReset","rcDispose","rcCurrent","RequestTravelerRouteChanges","rcFrame","rcReceive","GetTravelerRouteChanges","rcReason","rcName","rcInfo","rcRefreshClick","rcExpandClick","rcToggle","rcDraw");
  int mapAdded=0,modelAdded=0;
  for(var key:added){if(key.startsWith("TravelerRouteChanges/")){modelAdded++;continue;}if(key.contains("MapMenu/")&&newMap.stream().anyMatch(n->key.contains(":MapMenu."+n+"/")||key.equals("red.game.witcher3.menus.worldmap.MapMenu/"+n+"/1"))){mapAdded++;continue;}throw new Exception("Unexpected added body "+key);}
  if(mapAdded!=newMap.size()||modelAdded!=10)throw new Exception("Added method membership mismatch "+mapAdded+","+modelAdded);
  System.out.println("{\"nativeAssetTagsByteIdentical\":"+a.size()+",\"unchangedABCTagsByteIdentical\":"+support+",\"unchangedNamedBodiesEquivalent\":"+matched+",\"allowedChangedNamedBodyCount\":"+changed+",\"addedMapBodies\":"+mapAdded+",\"addedModelBodies\":"+modelAdded+",\"nativeRuntimeVerified\":false}");
 }
}

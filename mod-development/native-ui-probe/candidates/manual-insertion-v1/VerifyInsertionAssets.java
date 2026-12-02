import com.jpexs.decompiler.flash.abc.types.MethodBody;
import java.nio.file.*;import java.util.*;import com.jpexs.decompiler.flash.SWF;
public class VerifyInsertionAssets{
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

 static String method(String key){String tail=key.substring(key.indexOf('/')+1);if(!tail.contains("/"))return tail;tail=tail.substring(0,tail.lastIndexOf('/'));return tail.substring(tail.lastIndexOf('.')+1);}
 public static void main(String[] args)throws Exception{
 SWF old=new SWF(Files.newInputStream(Path.of(args[0])),false),next=new SWF(Files.newInputStream(Path.of(args[1])),false);
 var a=VerifyManagement.assets(old);var b=VerifyManagement.assets(next);if(a.size()!=b.size())throw new Exception("Asset count drift");
 for(int i=0;i<a.size();i++)if(!Arrays.equals(a.get(i).getOriginalData(),b.get(i).getOriginalData()))throw new Exception("Native asset changed "+i);
 if(old.getAbcList().size()!=next.getAbcList().size())throw new Exception("ABC membership changed");int support=0;
 for(int i=0;i<old.getAbcList().size();i++){
 var x=old.getAbcList().get(i);var y=next.getAbcList().get(i);boolean owned=x.getABC().findClassByName("red.game.witcher3.menus.worldmap.MapMenu")>=0||x.getABC().findClassByName("TravelerManualSelection")>=0;
 if(!owned){if(!Arrays.equals(((com.jpexs.decompiler.flash.tags.Tag)x).getOriginalData(),((com.jpexs.decompiler.flash.tags.Tag)y).getOriginalData()))throw new Exception("Unchanged ABC drift "+i);support++;}
 if(!Arrays.equals(VerifyManagement.constantPrefix(x.getABC(),x.getABC()),VerifyManagement.constantPrefix(y.getABC(),x.getABC())))throw new Exception("Old constant pool drift "+i);
 var ax=x.getABC();var ay=y.getABC();if(ax.script_info.size()!=ay.script_info.size())throw new Exception("Script membership drift "+i);for(int j=0;j<ax.script_info.size();j++)equivalent(VerifyManagement.ref(ax,ax.script_info.get(j).init_index),VerifyManagement.ref(ay,ay.script_info.get(j).init_index),new HashSet<>(),"script-initializer:"+i+":"+j);
 }
 Set<String> mapChanged=Set.of("cfActions","cfActivate","wmBeginClick","wmBind","wmClose","wmDownClick","wmDraw","wmFrame","wmInfo","wmMemberClick","wmQueue","wmRowClickHandled","wmRowDetailsClick","wmRowOverHandled","wmSwitch","wmUpClick","wpBackClick","wpHandleInput","iinit");
 Set<String> adapterChanged=Set.of("acceptCatalogue","command");
 var before=VerifyManagement.nativeBodies(old);var after=VerifyManagement.nativeBodies(next);int matched=0,exact=0;
 for(var key:before.keySet()){
 String m=method(key);if(key.startsWith("red.game.witcher3.menus.worldmap.MapMenu/")&&mapChanged.contains(m))continue;if(key.startsWith("TravelerManualSelection/")&&adapterChanged.contains(m))continue;
 if(!after.containsKey(key))throw new Exception("Missing unchanged method "+key);var x=before.get(key);var y=after.get(key);equivalent(x,y,new HashSet<>(),key);matched++;if(x.body()==null||Arrays.equals(x.body().getCodeBytes(),y.body().getCodeBytes()))exact++;
 }
 var added=new HashSet<>(after.keySet());added.removeAll(before.keySet());Set<String> expected=Set.of("piCancel","piCurrent","piOffer","piStart","piTarget","piCommit","piHandleInput","piInfo","piDraw","piClick","insertionSuggestion","insert");Set<String> actual=new HashSet<>();
 for(String k:added){String m=method(k);if(!(k.startsWith("red.game.witcher3.menus.worldmap.MapMenu/")&&m.startsWith("pi")||k.startsWith("TravelerManualSelection/")&&(m.equals("insertionSuggestion")||m.equals("insert"))))throw new Exception("Foreign added method "+k);if(!actual.add(m))throw new Exception("Duplicate added "+k);}
 if(!actual.equals(expected))throw new Exception("Exact added insertion method set required "+actual);
 System.out.println("{\"assetsByteIdentical\":"+a.size()+",\"unchangedABCsByteIdentical\":"+support+",\"unchangedBodiesEquivalent\":"+matched+",\"unchangedBodiesByteIdentical\":"+exact+",\"debugSourcePositionOperandChanges\":"+debugPositionChanges+",\"serializedTypeAliases\":"+typeNameAliases+",\"addedMethods\":"+added.size()+",\"nativeRuntimeVerified\":false}");
 }
}

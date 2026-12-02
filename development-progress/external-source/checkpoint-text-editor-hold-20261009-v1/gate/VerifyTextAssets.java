import com.jpexs.decompiler.flash.abc.types.MethodBody;
import java.nio.file.*;import java.util.*;import com.jpexs.decompiler.flash.SWF;
public class VerifyTextAssets{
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
  for(int i=0;i<a.size();i++)if(!Arrays.equals(a.get(i).getOriginalData(),b.get(i).getOriginalData()))throw new Exception("Native asset changed "+i);
  if(old.getAbcList().size()!=next.getAbcList().size())throw new Exception("ABC membership changed");
  int support=0;
  for(int i=0;i<old.getAbcList().size();i++){
   var x=old.getAbcList().get(i);var y=next.getAbcList().get(i);
   if(x.getABC().findClassByName("red.game.witcher3.menus.worldmap.MapMenu")<0){if(!Arrays.equals(((com.jpexs.decompiler.flash.tags.Tag)x).getOriginalData(),((com.jpexs.decompiler.flash.tags.Tag)y).getOriginalData()))throw new Exception("Unchanged ABC drift "+i);support++;}
   if(!Arrays.equals(VerifyManagement.constantPrefix(x.getABC(),x.getABC()),VerifyManagement.constantPrefix(y.getABC(),x.getABC())))throw new Exception("Old constant pool drift "+i);
  }
  var before=VerifyManagement.nativeBodies(old);var after=VerifyManagement.nativeBodies(next);int matched=0,exact=0;
  for(var key:before.keySet()){
   if(key.contains("MapMenu/") && (key.contains("coClose") || key.contains("coQueue") || key.contains("handleInput/1") || key.endsWith("/iinit")))continue;
   if(!after.containsKey(key))throw new Exception("Missing unchanged method "+key);
   var x=before.get(key);var y=after.get(key);try{equivalent(x,y,new HashSet<>(),key);}catch(Exception e){System.err.println(key);System.err.println("bodyTraitsOld="+Arrays.toString(VerifyManagement.traits(x.body().traits))+" bodyTraitsNew="+Arrays.toString(VerifyManagement.traits(y.body().traits)));var xc=x.body().getCode().code;var yc=y.body().getCode().code;for(int k=0;k<Math.min(xc.size(),yc.size());k++){String xp=xc.get(k).toStringNoAddress(x.abc().constants,new ArrayList<>()),yp=yc.get(k).toStringNoAddress(y.abc().constants,new ArrayList<>());if(!xp.equals(yp)||!java.util.Arrays.equals(xc.get(k).operands,yc.get(k).operands))System.err.println(k+" opcode="+xc.get(k).definition.instructionCode+" old="+xp+" new="+yp+" oldOperands="+Arrays.toString(xc.get(k).operands)+" newOperands="+Arrays.toString(yc.get(k).operands));}throw e;}matched++;
   if(x.body()==null||Arrays.equals(x.body().getCodeBytes(),y.body().getCodeBytes()))exact++;
  }
  var added=new HashSet<>(after.keySet());added.removeAll(before.keySet());
  if(added.size()!=16 || added.stream().noneMatch(k->k.contains(":MapMenu.teReject/")) || added.stream().anyMatch(k->!k.contains("MapMenu/") || !(k.contains(":MapMenu.te") || k.contains(":MapMenu.coKeyboard/"))))throw new Exception("Unexpected added body "+added);
  System.out.println("{\"nativeAssetTagsByteIdentical\":"+a.size()+",\"unchangedABCTagsByteIdentical\":"+support+",\"unchangedNamedBodiesEquivalent\":"+matched+",\"exactSerializedTypeNameAliasOperandChanges\":"+typeNameAliases+",\"debugSourcePositionOperandChanges\":"+debugPositionChanges+",\"unchangedNamedBodiesByteIdentical\":"+exact+",\"changedNamedBodies\":[\"MapMenu/iinit\",\"MapMenu/coClose\",\"MapMenu/coQueue\",\"MapMenu/handleInput\"],\"addedNamedBodyCount\":16,\"nativeRuntimeVerified\":false}");
 }
}

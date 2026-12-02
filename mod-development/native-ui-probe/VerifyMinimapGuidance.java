import java.nio.file.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.*;
import com.jpexs.decompiler.flash.abc.*;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;

/** Explicit HUD scope over the existing structural validator; no runtime proof. */
public class VerifyMinimapGuidance {
    static final String HUD="red.game.witcher3.hud.modules.HudModuleMinimap2";
    static final String MAP="red.game.witcher3.hud.modules.minimap2.CommonMap";
    static String traitName(ABC a,Trait t){return t.getName(a).getNameWithNamespace(new HashSet<String>(),a,a.constants,false).toString();}
    static String name(ABC a,InstanceInfo i){return i.getName(a.constants).getNameWithNamespace(new HashSet<String>(),a,a.constants,false).toString();}
    static List<Tag> assets(SWF s){List<Tag> r=new ArrayList<>();for(Tag t:s.getTags())if(!(t instanceof DoABC2Tag))r.add(t);return r;}
    static void body(Map<String,byte[]> result,ABC a,String key,int id){
        MethodBody b=null;for(MethodBody x:a.bodies)if(x.method_info==id)b=x;
        if(result.put(key,b==null?new byte[0]:b.getCodeBytes())!=null)throw new IllegalArgumentException("Duplicate native method "+key);
    }
    static Map<String,byte[]> nativeBodies(SWF s){
        Map<String,byte[]> r=new TreeMap<>();
        for(var tag:s.getAbcList()){
            ABC a=tag.getABC();for(int n=0;n<a.instance_info.size();n++){
                InstanceInfo i=a.instance_info.get(n);String cls=name(a,i);
                if(cls.equals(HUD)||cls.equals(MAP)||cls.equals("TravelerMinimapRoute"))continue;
                body(r,a,cls+"/iinit",i.iinit_index);body(r,a,cls+"/cinit",a.class_info.get(n).cinit_index);
                for(Traits traits:List.of(i.instance_traits,a.class_info.get(n).static_traits))for(Trait t:traits.traits){
                    if(t instanceof TraitMethodGetterSetter)body(r,a,cls+"/"+traitName(a,t)+"/"+t.kindType,((TraitMethodGetterSetter)t).method_info);
                    else if(t instanceof TraitFunction)body(r,a,cls+"/function/"+traitName(a,t),((TraitFunction)t).method_info);
                }
            }
        }return r;
    }
    public static void main(String[] args)throws Exception {
        SWF old=new SWF(Files.newInputStream(Path.of(args[0])),false),next=new SWF(Files.newInputStream(Path.of(args[1])),false);
        List<Tag> before=assets(old),after=assets(next);
        if(before.size()!=after.size())throw new Exception("Native asset count changed");
        for(int i=0;i<before.size();i++)if(before.get(i).getId()!=after.get(i).getId()||!Arrays.equals(before.get(i).getOriginalData(),after.get(i).getOriginalData()))throw new Exception("Native asset changed "+i);
        Map<String,byte[]> a=nativeBodies(old),b=nativeBodies(next);
        if(!a.keySet().equals(b.keySet()))throw new Exception("Native class/body membership changed");
        for(String k:a.keySet())if(!Arrays.equals(a.get(k),b.get(k)))throw new Exception("Unowned native body changed "+k);
        VerifyOwnedBytecode.Report report=VerifyOwnedBytecode.verify(next,Set.of("TravelerMinimapRoute"),List.of());int found=0,mapFound=0;
        for(var tag:next.getAbcList()){
            ABC abc=tag.getABC();for(int n=0;n<abc.instance_info.size();n++){
                InstanceInfo i=abc.instance_info.get(n);
                if(name(abc,i).equals(MAP))for(Trait t:i.instance_traits.traits)if(t instanceof TraitMethodGetterSetter && traitName(abc,t).endsWith("TravelerReadHighlightedQuest")){
                    mapFound++;int id=((TraitMethodGetterSetter)t).method_info;MethodBody body=null;for(MethodBody candidate:abc.bodies)if(candidate.method_info==id)body=candidate;
                    if(body==null)report.fail(MAP,-1,"required_read_method_missing");else VerifyOwnedBytecode.verifyBody(abc,body,report,MAP+"/TravelerReadHighlightedQuest");
                }
                if(!name(abc,i).equals(HUD) && !name(abc,i).equals(MAP))continue;if(name(abc,i).equals(HUD))found++;
                Set<Integer> methods=new TreeSet<>();methods.add(i.iinit_index);methods.add(abc.class_info.get(n).cinit_index);
                VerifyOwnedBytecode.requireTraits(i.instance_traits,methods);VerifyOwnedBytecode.requireTraits(abc.class_info.get(n).static_traits,methods);
                for(ScriptInfo script:abc.script_info)for(Trait t:script.traits.traits)if(t instanceof TraitClass && ((TraitClass)t).class_info==n)methods.add(script.init_index);
                for(int id:methods){MethodBody body=null;for(MethodBody candidate:abc.bodies)if(candidate.method_info==id)body=candidate;
                    if(body==null)report.fail(name(abc,i),-1,"required_method_body_missing:"+id);else VerifyOwnedBytecode.verifyBody(abc,body,report,name(abc,i)+"/method#"+id);
                }
            }
        }
        if(found!=1)report.fail(HUD,-1,"class_missing_or_duplicate");
        if(mapFound!=1)report.fail(MAP,-1,"read_method_missing_or_duplicate");
        System.out.println("{\"nativeAssetTagsByteIdentical\":"+before.size()+",\"unownedNativeBodiesByteIdentical\":"+a.size()+",\"structuralGate\":"+VerifyOwnedBytecode.json(report)+"}");
        if(report.failureCount!=0)System.exit(1);
    }
}

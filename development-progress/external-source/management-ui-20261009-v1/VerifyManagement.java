import java.nio.file.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.*;
import com.jpexs.decompiler.flash.abc.*;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;

/** Structural and preservation gate for the actual emitted main-menu artifact. */
public class VerifyManagement {
    static final String MENU="red.game.witcher3.menus.mainmenu.IngameMenu";
    static String traitName(ABC a,Trait t){return t.getName(a).getNameWithNamespace(new HashSet<String>(),a,a.constants,false).toString();}
    static String name(ABC a,InstanceInfo i){return i.getName(a.constants).getNameWithNamespace(new HashSet<String>(),a,a.constants,false).toString();}
    static List<Tag> assets(SWF s){List<Tag> r=new ArrayList<>();for(Tag t:s.getTags())if(!(t instanceof DoABC2Tag))r.add(t);return r;}
    static record Ref(ABC abc,int id,MethodBody body){}
    static void body(Map<String,Ref> result,ABC a,String key,int id){
        MethodBody b=null;for(MethodBody x:a.bodies)if(x.method_info==id)b=x;
        if(result.put(key,new Ref(a,id,b))!=null)throw new IllegalArgumentException("Duplicate native method "+key);
    }
    static Map<String,Ref> nativeBodies(SWF s){
        Map<String,Ref> r=new TreeMap<>();
        for(var tag:s.getAbcList()){
            ABC a=tag.getABC();for(int n=0;n<a.instance_info.size();n++){
                InstanceInfo i=a.instance_info.get(n);String cls=name(a,i);
                if(cls.equals(MENU))continue;
                body(r,a,cls+"/iinit",i.iinit_index);body(r,a,cls+"/cinit",a.class_info.get(n).cinit_index);
                for(Traits traits:List.of(i.instance_traits,a.class_info.get(n).static_traits))for(Trait t:traits.traits){
                    if(t instanceof TraitMethodGetterSetter)body(r,a,cls+"/"+traitName(a,t)+"/"+t.kindType,((TraitMethodGetterSetter)t).method_info);
                    else if(t instanceof TraitFunction)body(r,a,cls+"/function/"+traitName(a,t),((TraitFunction)t).method_info);
                }
            }
        }return r;
    }
    static byte[] constantPrefix(ABC a,ABC counts)throws Exception{
        var p=a.constants;var c=counts.constants;var out=new java.io.ByteArrayOutputStream();var w=new ABCOutputStream(out);
        if(p.getIntCount()<c.getIntCount()||p.getUIntCount()<c.getUIntCount()||p.getDoubleCount()<c.getDoubleCount()||p.getStringCount()<c.getStringCount()||p.getNamespaceCount()<c.getNamespaceCount()||p.getNamespaceSetCount()<c.getNamespaceSetCount()||p.getMultinameCount()<c.getMultinameCount())throw new Exception("Original constant pool shortened");
        if(p.getDecimalCount()>1||p.getFloatCount()>1||p.getFloat4Count()>1||c.getDecimalCount()>1||c.getFloatCount()>1||c.getFloat4Count()>1)throw new Exception("Extended constant-pool version requires explicit validator support");
        for(int i=1;i<c.getIntCount();i++)w.writeS32(p.getInt(i));
        for(int i=1;i<c.getUIntCount();i++)w.writeU32(p.getUInt(i));
        for(int i=1;i<c.getDoubleCount();i++)w.writeDouble(p.getDouble(i));
        for(int i=1;i<c.getStringCount();i++)w.writeString(p.getString(i));
        for(int i=1;i<c.getNamespaceCount();i++)w.writeNamespace(p.getNamespace(i));
        for(int i=1;i<c.getNamespaceSetCount();i++){var ns=p.getNamespaceSet(i).namespaces;w.writeU30(ns.length);for(int n:ns)w.writeU30(n);}
        for(int i=1;i<c.getMultinameCount();i++)w.writeMultiname(p.getMultiname(i));
        return out.toByteArray();
    }
    static byte[] info(ABC a,int id)throws Exception{var out=new java.io.ByteArrayOutputStream();var w=new ABCOutputStream(out);w.writeMethodInfo(a.method_info.get(id));return out.toByteArray();}
    static byte[] traits(Traits t)throws Exception{var out=new java.io.ByteArrayOutputStream();new ABCOutputStream(out).writeTraits(t);return out.toByteArray();}
    static Ref ref(ABC a,int id){for(MethodBody b:a.bodies)if(b.method_info==id)return new Ref(a,id,b);return new Ref(a,id,null);}
    static void equivalent(Ref a,Ref b,Set<String> seen,String key)throws Exception{
        if(!seen.add(a.id()+":"+b.id()))return;
        if(!Arrays.equals(info(a.abc(),a.id()),info(b.abc(),b.id())))throw new Exception("Unowned method signature changed "+key);
        MethodBody x=a.body(),y=b.body();if(x==null||y==null){if(x!=y)throw new Exception("Unowned body missing "+key);return;}
        if(x.max_stack!=y.max_stack||x.max_regs!=y.max_regs||x.init_scope_depth!=y.init_scope_depth||x.max_scope_depth!=y.max_scope_depth||x.exceptions.length!=y.exceptions.length||!Arrays.equals(traits(x.traits),traits(y.traits)))throw new Exception("Unowned body metadata changed "+key);
        for(int i=0;i<x.exceptions.length;i++){var e=x.exceptions[i];var f=y.exceptions[i];if(e.start!=f.start||e.end!=f.end||e.target!=f.target||e.type_index!=f.type_index||e.name_index!=f.name_index)throw new Exception("Unowned exception changed "+key);}
        var xx=x.getCode().code;var yy=y.getCode().code;if(xx.size()!=yy.size())throw new Exception("Unowned instruction count changed "+key);
        for(int i=0;i<xx.size();i++){var p=xx.get(i);var q=yy.get(i);
            if(p.definition.instructionCode!=q.definition.instructionCode||p.getAddress()!=q.getAddress()||p.getBytesLength()!=q.getBytesLength()||(p.operands==null?0:p.operands.length)!=(q.operands==null?0:q.operands.length))throw new Exception("Unowned instruction shape changed "+key+":"+i);
            if(p.definition.instructionCode!=0x40 && p.definition.instructionCode!=0x44 && !p.toStringNoAddress(a.abc().constants,new ArrayList<>()).equals(q.toStringNoAddress(b.abc().constants,new ArrayList<>())))throw new Exception("Unowned resolved operand changed "+key+":"+i);
            for(int n=0;n<(p.operands==null?0:p.operands.length);n++){
                if(n==0&&(p.definition.instructionCode==0x40||p.definition.instructionCode==0x44))equivalent(ref(a.abc(),p.operands[n]),ref(b.abc(),q.operands[n]),seen,key+"/method-ref");
                else if(p.operands[n]!=q.operands[n])throw new Exception("Unowned instruction operand changed "+key+":"+i);
            }
        }
    }
    public static void main(String[] args)throws Exception {
        if(args.length!=2)throw new IllegalArgumentException("stock artifact required, then candidate");
        SWF old=new SWF(Files.newInputStream(Path.of(args[0])),false),next=new SWF(Files.newInputStream(Path.of(args[1])),false);
        List<Tag> before=assets(old),after=assets(next);
        if(before.size()!=after.size())throw new Exception("Native asset count changed");
        for(int i=0;i<before.size();i++)if(before.get(i).getId()!=after.get(i).getId()||!Arrays.equals(before.get(i).getOriginalData(),after.get(i).getOriginalData()))throw new Exception("Native asset changed "+i);
        var oldABC=old.getAbcList();var newABC=next.getAbcList();if(oldABC.size()!=newABC.size())throw new Exception("ABC membership changed");
        for(int i=0;i<oldABC.size();i++)if(!Arrays.equals(constantPrefix(oldABC.get(i).getABC(),oldABC.get(i).getABC()),constantPrefix(newABC.get(i).getABC(),oldABC.get(i).getABC())))throw new Exception("Original constant pool changed "+i);
        Map<String,Ref> a=nativeBodies(old),b=nativeBodies(next);
        if(!a.keySet().equals(b.keySet()))throw new Exception("Native class/body membership changed");
        int exact=0;for(String k:a.keySet()){equivalent(a.get(k),b.get(k),new HashSet<>(),k);if(a.get(k).body()==null || Arrays.equals(a.get(k).body().getCodeBytes(),b.get(k).body().getCodeBytes()))exact++;}
        VerifyOwnedBytecode.Report report=new VerifyOwnedBytecode.Report();int found=0,management=0;
        for(var tag:next.getAbcList()){
            ABC abc=tag.getABC();for(int n=0;n<abc.instance_info.size();n++){
                InstanceInfo i=abc.instance_info.get(n);if(!name(abc,i).equals(MENU))continue;found++;
                Set<Integer> methods=new TreeSet<>();methods.add(i.iinit_index);methods.add(abc.class_info.get(n).cinit_index);
                VerifyOwnedBytecode.requireTraits(i.instance_traits,methods);VerifyOwnedBytecode.requireTraits(abc.class_info.get(n).static_traits,methods);
                for(Trait t:i.instance_traits.traits)if(t instanceof TraitMethodGetterSetter && traitName(abc,t).endsWith("mgReceive"))management++;
                for(ScriptInfo script:abc.script_info)for(Trait t:script.traits.traits)if(t instanceof TraitClass && ((TraitClass)t).class_info==n)methods.add(script.init_index);
                for(int id:methods){MethodBody body=null;for(MethodBody candidate:abc.bodies)if(candidate.method_info==id)body=candidate;
                    if(body==null)report.fail(MENU,-1,"required_method_body_missing:"+id);else VerifyOwnedBytecode.verifyBody(abc,body,report,MENU+"/method#"+id);
                }
            }
        }
        if(found!=1)report.fail(MENU,-1,"class_missing_or_duplicate");
        if(management!=1)report.fail(MENU,-1,"management_receiver_missing_or_duplicate");
        System.out.println("{\"nativeAssetTagsByteIdentical\":"+before.size()+",\"unownedNativeBodiesByteIdentical\":"+exact+",\"unownedNativeBodiesMethodReferencesEquivalent\":"+a.size()+",\"structuralGate\":"+VerifyOwnedBytecode.json(report)+"}");
        if(report.failureCount!=0)System.exit(1);
    }
}

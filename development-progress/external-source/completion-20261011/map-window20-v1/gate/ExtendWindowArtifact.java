import java.nio.file.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.Tag;

/** Change only the compiled companion's five-leg bound; preserve the installed UI. */
public final class ExtendWindowArtifact {
    public static void main(String[] args) throws Exception {
        if(args.length!=2)throw new IllegalArgumentException("input.swf output.swf");
        SWF swf=new SWF(Files.newInputStream(Path.of(args[0])),false);
        var before=VerifyManagement.nativeBodies(swf);
        var keys=before.keySet().stream().filter(k->k.startsWith("TravelerJourneyGroundWindow/") && k.endsWith("/receive/1")).toList();
        if(keys.size()!=1)throw new Exception("Expected exact companion receive method: "+keys);
        String key=keys.get(0);var target=before.get(key);byte[] original=target.body().getCodeBytes().clone();
        int changes=0;
        for(var instruction:target.body().getCode().code) {
            if(instruction.definition.instructionCode==0x24 && instruction.operands.length==1 && instruction.operands[0]==5) {
                int offset=(int)instruction.getAddress();
                if((original[offset]&255)!=0x24 || original[offset+1]!=5)throw new Exception("Unexpected bound encoding");
                original[offset+1]=20;changes++;
            }
        }
        if(changes!=1)throw new Exception("Expected one five-leg bound, got "+changes);
        target.body().setCodeBytes(original);target.body().getCode();target.body().setModified();((Tag)target.abc().parentTag).setModified(true);
        try(var output=Files.newOutputStream(Path.of(args[1]),StandardOpenOption.CREATE_NEW)){swf.saveTo(output);}
        SWF old=new SWF(Files.newInputStream(Path.of(args[0])),false), next=new SWF(Files.newInputStream(Path.of(args[1])),false);
        var a=VerifyManagement.assets(old);var b=VerifyManagement.assets(next);
        if(a.size()!=b.size() || old.getAbcList().size()!=next.getAbcList().size())throw new Exception("Asset or ABC membership changed");
        for(int i=0;i<a.size();i++)if(a.get(i).getId()!=b.get(i).getId() || !Arrays.equals(a.get(i).getOriginalData(),b.get(i).getOriginalData()))throw new Exception("Asset changed "+i);
        int exactABC=0;
        for(int i=0;i<old.getAbcList().size();i++) {
            var x=old.getAbcList().get(i);var y=next.getAbcList().get(i);
            if(x.getABC().findClassByName("TravelerJourneyGroundWindow")<0) {
                if(!Arrays.equals(((Tag)x).getOriginalData(),((Tag)y).getOriginalData()))throw new Exception("Unowned ABC changed "+i);exactABC++;
            }
            if(!Arrays.equals(VerifyManagement.constantPrefix(x.getABC(),x.getABC()),VerifyManagement.constantPrefix(y.getABC(),x.getABC())))throw new Exception("Constant pool changed "+i);
        }
        var left=VerifyManagement.nativeBodies(old);var right=VerifyManagement.nativeBodies(next);
        if(!left.keySet().equals(right.keySet()))throw new Exception("Method membership changed");
        int exactBodies=0;
        for(String name:left.keySet()) {
            var x=left.get(name);var y=right.get(name);
            if(!name.equals(key)) {VerifyManagement.equivalent(x,y,new HashSet<>(),name);exactBodies++;}
            else {
                byte[] expected=x.body().getCodeBytes().clone();int count=0;
                for(var instruction:x.body().getCode().code)if(instruction.definition.instructionCode==0x24 && instruction.operands.length==1 && instruction.operands[0]==5){expected[(int)instruction.getAddress()+1]=20;count++;}
                if(count!=1 || !Arrays.equals(expected,y.body().getCodeBytes()))throw new Exception("Unexpected receiver code change");
                if(!Arrays.equals(VerifyManagement.info(x.abc(),x.id()),VerifyManagement.info(y.abc(),y.id())) || x.body().max_stack!=y.body().max_stack || x.body().max_regs!=y.body().max_regs || x.body().init_scope_depth!=y.body().init_scope_depth || x.body().max_scope_depth!=y.body().max_scope_depth || x.body().exceptions.length!=y.body().exceptions.length || !Arrays.equals(VerifyManagement.traits(x.body().traits),VerifyManagement.traits(y.body().traits)))throw new Exception("Receiver metadata changed");
            }
        }
        var checked=VerifyOwnedBytecode.verify(next,Collections.emptySet(),Arrays.asList("TravelerJourneyGroundWindow"));
        if(checked.failureCount!=0)throw new Exception(VerifyOwnedBytecode.json(checked));
        System.out.println("{\"changedInstructions\":1,\"unchangedABCTagsByteIdentical\":"+exactABC+",\"unchangedNamedBodiesEquivalent\":"+exactBodies+",\"nativeAssetTagsByteIdentical\":"+a.size()+",\"newWindowBound\":20,\"nativeRuntimeVerified\":false}");
    }
}

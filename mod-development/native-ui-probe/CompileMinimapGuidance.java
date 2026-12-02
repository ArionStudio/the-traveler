import java.nio.file.*;
import java.io.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.DoABC2Tag;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.avm2.parser.script.*;

/** Add the owned pure model to a private baseline; existing ABCs stay intact. */
public class CompileMinimapGuidance {
    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("baseline.swf model.as new-support.swf");
        Path out=Path.of(args[2]);
        if (Files.exists(out)) throw new IOException("New output required");
        SWF swf=new SWF(Files.newInputStream(Path.of(args[0])),false);
        DoABC2Tag tag=new DoABC2Tag(swf);swf.addTag(tag);
        ABC abc=tag.getABC();
        ActionScript3Parser.compile(Files.readString(Path.of(args[1])),abc,swf.getAbcIndex(),"TravelerMinimapRoute.as",0,0,false,"");
        if (abc.instance_info.size()!=1 || abc.findClassByName("TravelerMinimapRoute")<0) throw new IOException("Owned model class missing");
        try (OutputStream stream=Files.newOutputStream(out,StandardOpenOption.CREATE_NEW)) {swf.saveTo(stream);}
        System.out.println("Compiled minimap model methods="+abc.bodies.size());
    }
}

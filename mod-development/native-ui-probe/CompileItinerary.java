import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;

import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.DoABC2Tag;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.avm2.parser.script.AbcIndexing;
import com.jpexs.decompiler.flash.abc.avm2.parser.script.ActionScript3Parser;

/** Compile owned pure classes, in dependency order, without loading a game SWF. */
public class CompileItinerary {
    public static void main(String[] args) throws Exception {
        if (args.length < 2) {
            throw new IllegalArgumentException("Expected source.as [dependent.as ...] and a new output.abc path");
        }
        SWF swf = new SWF();
        DoABC2Tag tag = new DoABC2Tag(swf);
        swf.addTag(tag);
        ABC abc = tag.getABC();
        AbcIndexing index = swf.getAbcIndex();
        for (int i = 0; i < args.length - 1; i++) {
            Path source = Path.of(args[i]);
            ActionScript3Parser.compile(Files.readString(source), abc, index,
                    source.getFileName().toString(), i, 0, false, "");
            index.refreshAbc(abc);
        }
        if (abc.instance_info.size() != args.length - 1 || abc.bodies.isEmpty()) {
            throw new IllegalStateException("Expected one compiled class per source with method bodies");
        }
        Path destination = Path.of(args[args.length - 1]);
        try (OutputStream output = Files.newOutputStream(destination,
                StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE)) {
            abc.saveToStream(output);
        }
        System.out.println("Compiled classes=" + abc.instance_info.size()
                + " methodBodies=" + abc.bodies.size()
                + " bytes=" + Files.size(destination));
    }
}

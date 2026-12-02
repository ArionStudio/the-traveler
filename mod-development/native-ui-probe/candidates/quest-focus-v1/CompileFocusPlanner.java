import java.nio.file.*;import java.io.*;import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.tags.*;import com.jpexs.decompiler.flash.abc.*;import com.jpexs.decompiler.flash.abc.avm2.parser.script.*;import com.jpexs.decompiler.flash.abc.types.traits.*;
public class CompileFocusPlanner{public static void main(String[] a)throws Exception{
SWF swf=new SWF(Files.newInputStream(Path.of(a[0])),false);DoABC2Tag support=null;int script=-1;
for(var t:swf.getAbcList()){ABC abc=t.getABC();int cls=abc.findClassByName("TravelerJourneyPlanner");if(cls<0)continue;if(support!=null)throw new Exception("Duplicate manual class");support=(DoABC2Tag)t;for(int i=0;i<abc.script_info.size();i++)for(var trait:abc.script_info.get(i).traits.traits)if(trait instanceof TraitClass&&((TraitClass)trait).class_info==cls){if(script!=-1)throw new Exception("Duplicate script owner");script=i;}}
if(support==null||script<0)throw new Exception("Unexpected original support layout");
ABC abc=support.getABC();int oldClasses=abc.instance_info.size(),oldScripts=abc.script_info.size();var all=new java.util.ArrayList<ABC>();for(var t:swf.getAbcList())all.add(t.getABC());var packs=abc.findScriptPacksByPath("TravelerJourneyPlanner",all);if(packs.size()!=1||!packs.get(0).isSimple)throw new Exception("Expected one simple Manual script");int appendedScript=abc.script_info.size(),insertionClass=abc.findClassByName("TravelerJourneyPlanner")+1;packs.get(0).delete(abc,true);var index=swf.getAbcIndex();index.selectAbc(abc);index.refreshAbc(abc);
// Follow FFDecAs3ScriptReplacer delete/append/swap/pack, with original
// generated file-private namespace suffix $0 explicitly retained.
ActionScript3Parser.compile(Files.readString(Path.of(a[1])),abc,index,"TravelerJourneyPlanner.as",insertionClass,0,false,swf.getDocumentClass());abc.script_info.set(script,abc.script_info.get(appendedScript));abc.script_info.remove(appendedScript);abc.script_info.get(script).setModified(true);abc.pack();index.refreshAbc(abc);support.setModified(true);
if(abc.instance_info.size()!=oldClasses||abc.script_info.size()!=oldScripts)throw new Exception("Support membership drift");
try(var out=Files.newOutputStream(Path.of(a[2]),StandardOpenOption.CREATE_NEW)){swf.saveTo(out);}System.out.println("Existing manual script replaced with original file-private namespace $0");
}}

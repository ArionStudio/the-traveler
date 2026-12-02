from pathlib import Path
import shutil,json,subprocess,hashlib
PAIR=Path('/mnt/data/user/agent-state/the-traveler/combined-v3-import-pair-20261009-5e8a9821e59c4368bc6c534f47dea420')
SOURCE=Path('/tmp/witcher-audit/journey-ground-window-deferral-cache-declarations-20261009-v3')
JAR=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
plan=json.loads((PAIR/'import-pair-plan.json').read_text());gate=PAIR/'gate';gate.mkdir()
for f in (SOURCE/'gate').glob('*.java'):shutil.copyfile(f,gate/f.name)
shutil.copyfile('/tmp/witcher-audit/VerifyImportedABC.java',gate/'VerifyImportedABC.java')
(gate/'VerifyAllMenu.java').write_text('''import java.nio.file.*;import java.util.*;
import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.abc.*;import com.jpexs.decompiler.flash.abc.types.*;import com.jpexs.decompiler.flash.abc.types.traits.*;
public class VerifyAllMenu {
 public static void main(String[] args)throws Exception {
  var swf=new SWF(Files.newInputStream(Path.of(args[0])),false);var report=new VerifyOwnedBytecode.Report();int found=0;
  for(var tag:swf.getAbcList()){ABC abc=tag.getABC();for(int c=0;c<abc.instance_info.size();c++){
   var instance=abc.instance_info.get(c);if(!VerifyManagement.name(abc,instance).equals("red.game.witcher3.menus.mainmenu.IngameMenu"))continue;found++;
   Set<Integer> methods=new TreeSet<>();methods.add(instance.iinit_index);methods.add(abc.class_info.get(c).cinit_index);
   VerifyOwnedBytecode.requireTraits(instance.instance_traits,methods);VerifyOwnedBytecode.requireTraits(abc.class_info.get(c).static_traits,methods);
   for(var script:abc.script_info)for(var trait:script.traits.traits)if(trait instanceof TraitClass&&((TraitClass)trait).class_info==c)methods.add(script.init_index);
   Map<Integer,MethodBody> bodies=new HashMap<>();for(var b:abc.bodies)bodies.put(b.method_info,b);
   Deque<Integer> pending=new ArrayDeque<>(methods);Set<Integer> seen=new HashSet<>();
   while(!pending.isEmpty()){int id=pending.remove();if(!seen.add(id))continue;var b=bodies.get(id);if(b==null){report.fail("IngameMenu",-1,"required_body_missing:"+id);continue;}
    for(var instruction:b.getCode().code)if(instruction.definition.instructionCode==0x40&&methods.add(instruction.operands[0]))pending.add(instruction.operands[0]);
   }
   for(int id:methods){var b=bodies.get(id);if(b!=null)VerifyOwnedBytecode.verifyBody(abc,b,report,"IngameMenu/method#"+id);}
  }}
  if(found!=1)report.fail("IngameMenu",-1,"class_missing_or_duplicate");if(report.methods==0)report.fail("IngameMenu",-1,"no_methods_checked");
  System.out.println(VerifyOwnedBytecode.json(report));if(report.failureCount!=0)System.exit(1);
 }
}
''')
subprocess.run(['javac','-cp',str(JAR),*[str(x)for x in gate.glob('*.java')]],check=True,capture_output=True)
cp=str(JAR)+':'+str(gate);post=[]
for row in plan['imports']:
 build=Path(row['build']);kind=row['kind'];source=build/('panel_'+kind+'.candidate.swf');gfx=build/('panel_'+kind+'.gfx')
 commands=[['java','-cp',cp,'VerifyImportedABC',str(source),str(gfx)]]
 if kind=='worldmap':
  commands += [['java','-cp',cp,'VerifyAllMap',str(gfx)],['java','-cp',cp,'VerifyOwnedBytecode',str(gfx),'TravelerJourneyGroundWindow'],['java','-cp',cp,'VerifyEditorClosures',str(gfx),'MapMenu','coKeyboard']]
 else:commands += [['java','-cp',cp,'VerifyAllMenu',str(gfx)]]
 # Execute only LOCAL candidate self-comparison/structural checks; these are not import results.
 for i,args in enumerate(commands):
  local=[str(source)if x==str(gfx)else x for x in args]
  result=subprocess.run(local,capture_output=True,text=True,check=True)
  (PAIR/(kind+'-local-gate-'+str(i)+'.json')).write_text(result.stdout)
 post.append({'kind':kind,'build':str(build),'commands':commands,'expectedImportedABCsByteIdentical':True,'nativeGateExecuted':False})
(PAIR/'post-import-gates.json').write_text(json.dumps({'schemaVersion':1,'classpath':cp,'commands':post,'nativeImportedGFXVerified':False},indent=2)+'\n')
shutil.copyfile(Path(__file__),PAIR/'prepare-gates.py')
print(json.dumps(post,indent=2))

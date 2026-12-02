from pathlib import Path
import importlib.util,json,hashlib
ROOT=Path('/home/user/projects/private/the-traveler');HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('seams',ROOT/'mod-development/native-ui-probe/compose-run-preferences.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
def compose(base,fragment):
 if 'private var cfZone:' in base:raise ValueError('Already composed')
 before=C.R.methods(base);result=base;changed=[]
 def edit(name,old,new):
  nonlocal result
  body=C.R.methods(result)[name];newbody=C.R.J.once(body,old,new);result=C.R.J.once(result,body,newbody);changed.append(name)
 edit('wpHandleInput','if(wmHandleInput(event)) return true;','if(cfHandleInput(event)) return true;\n            if(wmHandleInput(event)) return true;')
 edit('wmHandleInput','if(wmNativeReservedInput(d.code)) return false;','if(wmNativeReservedInput(d.code) || !cfStandardCode(d.code)) return false;')
 edit('wpClose','ptPaneClosed();','cfReset(true);\n            ptPaneClosed();')
 edit('wmBind','rsClose(false);','cfReset(false);\n            rsClose(false);')
 edit('wpDraw','wmDraw();','wmDraw();\n            cfDraw();')
 edit('wpLayoutHints','var left:Number = wpFooter["mcBackground"].x - 420 + 16;','cfAdjustHints();\n            var left:Number = wpFooter["mcBackground"].x - 420 + 16;')
 result=C.R.J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
 after=C.R.methods(result)
 for name in before:
  if name not in changed:assert before[name]==after[name],name
 assert before['wpSetText']==after['wpSetText'];assert before['wmQueue']==after['wmQueue'];assert before['wmCommitMove']==after['wmCommitMove'];assert before['wmFenceCurrent']==after['wmFenceCurrent']
 return result,changed
if __name__=='__main__':
 base=Path('/tmp/witcher-audit/planner-native-tab-v1/MapMenu.as');s,changed=compose(base.read_text(),(HERE/'PlannerControllerFocus.as.inc').read_text());(HERE/'MapMenu.as').write_text(s);script=HERE/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';script.parent.mkdir(parents=True,exist_ok=True);script.write_text(s);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();(HERE/'compose.json').write_text(json.dumps({'baseline':str(base),'baselineSHA256':sha(base),'outputSHA256':sha(HERE/'MapMenu.as'),'changedMethods':changed,'typedFormatterAndManualCASBodiesUnchanged':True,'nativeTabAndInputReservationPreserved':True,'nativeRuntimeVerified':False},indent=2));print(changed)

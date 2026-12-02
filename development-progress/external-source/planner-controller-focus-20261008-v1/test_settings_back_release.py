"""Exact composed v9 vs candidate handlers for one down/up Back sequence."""
from pathlib import Path
import importlib.util,json,subprocess
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('focus',P/'test_focus.py');F=importlib.util.module_from_spec(s);s.loader.exec_module(F)
old=Path('/tmp/traveler-click-only-ui-v9/source/ui/MapMenu.as').read_text();candidate=(P/'MapMenu.as').read_text();legacy=candidate
for n in ['wpHandleInput','wmHandleInput','wpClose']:
 legacy=F.C.C.R.J.once(legacy,F.C.C.R.methods(legacy)[n],F.C.C.R.methods(old)[n])
assert F.C.C.R.methods(old)['rsHandleInput']==F.C.C.R.methods(candidate)['rsHandleInput']
case=r'''let results=[];for(const key of ['PAD_B_CIRCLE','ESCAPE']){const d=setup();d.rsActive=true;const down=input(key);d.wpHandleInput(down);const afterDown={open:d.wpOpen,settings:d.rsActive,handled:down.handled};const up=input(key,'up');d.wpHandleInput(up);results.push({key,afterDown,afterUp:{open:d.wpOpen,settings:d.rsActive,handled:up.handled}});}console.log(JSON.stringify(results));'''
result={}
for kind,source in [('actualV9',legacy),('candidate',candidate)]:
 program=F.program(source).replace(F.TESTS,case);r=subprocess.run(['node','-e',program],capture_output=True,text=True);assert r.returncode==0,r.stderr;result[kind]=json.loads(r.stdout)
for row in result['actualV9']:assert row['afterDown']=={'open':True,'settings':False,'handled':True} and row['afterUp']['open'] is False
for row in result['candidate']:assert row['afterDown']=={'open':True,'settings':False,'handled':True} and row['afterUp']=={'open':True,'settings':False,'handled':True}
result['interpretation']='Settings closes on Back DOWN; before fix matching UP closes outer Planner. Candidate consumes only retained rsHeld release; ordinary outer Back remains native owned behavior.'
(P/'settings-back-release.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

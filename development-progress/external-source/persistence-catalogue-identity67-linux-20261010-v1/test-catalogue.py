#!/usr/bin/env python3
"""Actual copied WS bodies; mocked native API, no native ABI or IO claims."""
from pathlib import Path
import ast,importlib.util,json,re,subprocess,sys,hashlib
HERE=Path(__file__).resolve().parent
ROOT=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
spec=importlib.util.spec_from_file_location('persistence_native',ROOT/'test_isolated_persistence_ws.py');N=importlib.util.module_from_spec(spec);spec.loader.exec_module(N)
callbacks=ROOT/'candidates/persistence-list-ready-v1/test-callbacks.py'
tree=ast.parse(callbacks.read_text());prior=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='tests' for t in n.targets))
pre=N.PREAMBLE.replace("'use strict';",'').replace('gameFixture=theGame={};','gameFixture=theGame={GetLocalTimeAsMilliseconds(){if(clockHook)clockHook();return milliseconds;}};').replace("logs.at(-1).split('|')","logs.findLast(x=>x.startsWith('TRAVELER_PERSISTENCE|')).split('|')")
pre='let milliseconds=1000,clockHook=null;\n'+pre
pre+='\nfunction wrapped_OnGameSaveListUpdated(){calls.push(["stock_list"]);}\n'
pre+='Object.defineProperties(globalThis,{travelerPlannerCheckpointReady:{get:()=>checkpoint.success},travelerPlannerCheckpointLoadSerial:{get:()=>checkpoint.loadSerial},travelerPlannerCheckpointRevision:{get:()=>checkpoint.revision}});\n'
pre+='function TravelerPlannerChoiceIntentParse(){return {valid:false};} function TravelerPlannerChoiceIntentsRead(){return "mock-unchanged-intents";} function TravelerPlannerChoiceIntentsParse(s){return {valid:s==="mock-unchanged-intents"};}\n'
pre+='const captured='+json.dumps(json.loads((HERE/'captured-delta.json').read_text()))+';\n'
source=(HERE/'traveler_isolated_persistence.ws').read_text()
def run(s,cases,setup=pre):
    lowered=N.transpile(s)
    lowered=re.sub(r':\s*TravelerPlannerChoiceIntentParse(?=[\s,);{])','',lowered)
    return subprocess.run(['node','-e',setup+lowered+cases],capture_output=True,text=True,timeout=30)
focused=r'''
function setRows(rows){slotMap.clear();rows.forEach((v,i)=>slotMap.set(i,structuredClone(v)));}
function pending(){arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,7);}
function finish(rows){setRows(rows);OnGameSaveListUpdated();}
function created(){return captured.completedManual.find(x=>!captured.baseline.some(b=>b.filename===x.filename));}
function beginCaptured(){setRows(captured.baseline);pending();}
test('actual request660101 rows: renumbered baseline retained and exactly one new manual save accepted',()=>{beginCaptured();finish(captured.completedManual);assert.equal(travelerPersistencePhase,4);assert.equal(receipt().stage,'save_completed');assert.equal(receipt().created_filename,created().filename);assert.deepEqual(travelerPersistenceCreated,created());assert.equal(travelerTestLockOwned,true);assert.equal(travelerTestPauseOwned,true);assert.equal(calls.filter(x=>x[0]==='save').length,1);assert.ok(logs.some(x=>x.includes('|index_changes=2|')));TravelerPersistenceLoad(201,created().filename);assert.equal(travelerPersistencePhase,5);assert.deepEqual(calls.find(x=>x[0]==='load'),['load',created(),false]);checkpoint.loadSerial++;TravelerPersistenceVerify(201);assert.equal(travelerPersistencePhase,6);});
test('same index shift before Save remains rejected without releasing lock or dispatch',()=>{setRows(captured.baseline);arm();setRows(captured.baseline.map(x=>({...x,slotIndex:x.slotIndex+1})));TravelerPersistenceSave(201);assert.equal(receipt().reason,'native_list_changed');assert.equal(calls.filter(x=>x[0]==='save'||x[0]==='release').length,0);});
test('same created index shift before Load remains rejected without loading',()=>{beginCaptured();finish(captured.completedManual);slotMap.get(0).slotIndex++;TravelerPersistenceLoad(201,created().filename);assert.equal(receipt().reason,'created_save_changed');assert.equal(calls.filter(x=>x[0]==='load').length,0);});
test('missing old filename cannot be hidden by replacement at same old slot or total count',()=>{beginCaptured();finish([created(),captured.completedManual[1],{filename:'replacement',slotType:SGT_Manual,slotIndex:2}]);assert.equal(receipt().reason,'created_save_delta');assert.equal(travelerPersistencePhase,9);});
test('old manual changing type is missing despite same filename and slot',()=>{beginCaptured();finish(captured.completedManual.map((x,i)=>({...x,slotType:i===2?SGT_AutoSave:x.slotType})));assert.equal(receipt().reason,'created_save_delta');});
test('two newly allocated names cannot be adopted as a single owned save',()=>{beginCaptured();finish([...captured.completedManual,{filename:'second_new',slotType:SGT_Manual,slotIndex:3}]);assert.equal(receipt().reason,'created_save_delta');});
test('duplicate existing and duplicate created names both fail before publication',()=>{for(const item of [captured.completedManual[0],captured.completedManual[1]]){reset();beginCaptured();finish([...captured.completedManual,{...item,slotIndex:10}]);assert.equal(receipt().reason,'native_list_duplicate');assert.notEqual(receipt().stage,'save_completed');}});
test('renumbered but same filenames without a new name remain pending',()=>{beginCaptured();finish(captured.baseline.map(x=>({...x,slotIndex:x.slotIndex+10})));assert.equal(travelerPersistencePhase,7);assert.notEqual(receipt().stage,'save_completed');});
test('new name with negative or repeated slot metadata remains opaque',()=>{beginCaptured();finish(captured.completedManual.map(x=>({...x,slotIndex:-1})));assert.equal(travelerPersistencePhase,4);assert.equal(travelerPersistenceSlot,-1);});
test('mixed raw autosave row neither counts as created nor changes manual identity',()=>{beginCaptured();finish([...captured.completedManual,{filename:'fixture_auto',slotType:SGT_AutoSave,slotIndex:0}]);assert.equal(travelerPersistencePhase,4);assert.equal(travelerPersistenceCreated.filename,created().filename);});
test('identity helper does not treat changed type as same identity',()=>{travelerPersistenceBaseline=structuredClone(captured.baseline);assert.equal(TravelerPersistenceBaselineIdentitiesCurrent(captured.baseline.map(x=>({...x,slotType:SGT_AutoSave}))),false);});
test('diagnostic callback retirement still prevents publishing renumbered rows',()=>{beginCaptured();let oldLog=LogChannel,once=false;LogChannel=(ch,line)=>{oldLog(ch,line);if(!once&&line.startsWith('TRAVELER_PERSISTENCE_LIST_DELTA|')){once=true;OnSaveCompleted(SGT_Manual,true);}};try{finish(captured.completedManual);assert.equal(travelerPersistencePhase,9);assert.notEqual(receipt().stage,'save_completed');}finally{LogChannel=oldLog;}});
console.log(JSON.stringify({passed,failed}));if(failed)process.exit(1);
'''
# Earlier regression had wrongly classified a post-Save slot shift as corruption.
# Retain its deletion/multiple-new-name cases; new targeted test covers the shift.
legacy=re.sub(r'OnSaveCompleted\(([^;]*?)\);',r'OnSaveCompleted(\1);OnGameSaveListUpdated();',N.TESTS)
legacy=legacy.replace("assert.equal(travelerPersistencePhase,9);TravelerPersistenceLoad(201,'manual');","assert.equal(travelerPersistencePhase,bad&&bad.slotType===SGT_Manual?9:7);TravelerPersistenceLoad(201,'manual');")
old='()=>{slotMap.get(1).slotIndex=8;},';assert legacy.count(old)==1;legacy=legacy.replace(old,'')
legacy_pre=re.sub(r'OnSaveCompleted\(([^;]*?)\);',r'OnSaveCompleted(\1);OnGameSaveListUpdated();',pre)
for name,tests,setup in [('new actual-delta regressions',focused,pre),('callback regressions',prior,pre),('legacy preservation',legacy,legacy_pre)]:
 r=run(source,tests,setup);print(name);print(r.stdout,end='');print(r.stderr,end='',file=sys.stderr);assert r.returncode==0,name
base=Path('/mnt/data/user/agent-state/the-traveler/combined66-native-fix-20261010-v5/source/traveler_isolated_persistence.ws').read_text()
# Add unused helper so baseline regression remains behavior-based, not missing symbol.
helper=source.split('// ListSavedGames may renumber',1)[1].split('@addMethod(CR4Game)\nfunction TravelerPersistenceArm(',1)[0]
r=run(base+'\n// ListSavedGames may renumber'+helper,focused);assert r.returncode and 'actual request660101 rows' in r.stderr and 'SyntaxError'not in r.stderr
print('PASS original source reproduces captured delta rejection')
mutants={
 'baseline identities skipped':('!TravelerPersistenceBaselineIdentitiesCurrent(saves)','false'),
 'pre-Save slot strictness removed':('saves.Size() != travelerPersistenceBaseline.Size() || !TravelerPersistenceBaselineCurrent(saves)','saves.Size() != travelerPersistenceBaseline.Size() || !TravelerPersistenceBaselineIdentitiesCurrent(saves)'),
 'duplicate name guard removed':('if (saves[j].filename == listed[i].filename) return "native_list_duplicate";','if (false) return "native_list_duplicate";'),
 'multiple new names accepted':('if (reason == "" && saves.Size() != travelerPersistenceBaseline.Size() + 1) reason = "created_save_delta";',''),
}
for name,(a,b) in mutants.items():
 assert a in source,name;s=source.replace(a,b)
 if name=='multiple new names accepted':s=s.replace('createdCount != 1','createdCount < 1')
 r=run(s,focused);assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError'not in r.stderr,(name,r.stderr);print('PASS mutant '+name)
# Exact unmodified caller guards are part of the scope, not rewritten equivalents.
assert 'saves.Size() != travelerPersistenceBaseline.Size() || !TravelerPersistenceBaselineCurrent(saves)' in source
for method in ['TravelerPersistenceBaselineCurrent','TravelerPersistenceSave','TravelerPersistenceLoad']:
 pat=r'function '+method+r'\([\s\S]*?\n}'
 assert re.search(pat,source).group()==re.search(pat,base).group(),method
print('PASS pre-Save and pre-Load bodies byte-exact; native compile/runtime not executed')

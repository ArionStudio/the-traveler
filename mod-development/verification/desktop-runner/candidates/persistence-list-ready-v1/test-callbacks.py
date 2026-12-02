#!/usr/bin/env python3
"""Execute the candidate's actual native callbacks under list/update reentry."""
from pathlib import Path
import sys,subprocess,re,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT));import test_isolated_persistence_ws as native
source=(HERE/'traveler_isolated_persistence.ws').read_text()
pre=native.PREAMBLE.replace('gameFixture=theGame={};','gameFixture=theGame={GetLocalTimeAsMilliseconds(){if(clockHook)clockHook();return milliseconds;}};')
pre='let milliseconds=1000,clockHook=null;\n'+pre.replace("'use strict';",'')
pre+='\nfunction wrapped_OnGameSaveListUpdated(){calls.push(["stock_list"]);}\n'
pre+='\nObject.defineProperties(globalThis,{travelerPlannerCheckpointReady:{get:()=>checkpoint.success},travelerPlannerCheckpointLoadSerial:{get:()=>checkpoint.loadSerial},travelerPlannerCheckpointRevision:{get:()=>checkpoint.revision}});\n'
code=native.transpile(source)
tests=r'''
function preparePending(){arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,7);assert.equal(receipt().stage,'save_native_completed_waiting_list');assert.equal(travelerTestLockOwned,true);}
function publish(){slotMap.set(4,{filename:'ManualSave_owned',slotType:SGT_Manual,slotIndex:4});OnGameSaveListUpdated();}
test('actual completion before native list refresh remains pending, later update publishes once',()=>{preparePending();assert.equal(travelerPersistenceCreated.filename,'');publish();assert.equal(travelerPersistencePhase,4);assert.equal(receipt().created_filename,'ManualSave_owned');assert.equal(calls.filter(v=>v[0]==='save').length,1);assert.ok(calls.findIndex(v=>v[0]==='stock_complete')<calls.findIndex(v=>v[0]==='stock_list'));});
test('completion callback never queries unfinished catalogue',()=>{arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);hook=kind=>{if(kind==='list')throw Error('premature list read');};OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,7);});
test('empty unchanged early list event stays pending and never emits false completion',()=>{preparePending();OnGameSaveListUpdated();assert.equal(travelerPersistencePhase,7);assert.equal(receipt().stage,'save_native_completed_waiting_list');publish();assert.equal(travelerPersistencePhase,4);});
test('pre-completion list event cannot authorize save completion',()=>{arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);publish();assert.equal(travelerPersistencePhase,3);OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,7);OnGameSaveListUpdated();assert.equal(travelerPersistencePhase,4);});
test('no callback loop or Save retry while awaiting list',()=>{preparePending();for(let i=0;i<3;i++)TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,1);assert.equal(travelerPersistencePhase,7);});
test('duplicate completion during await invalidates ownership',()=>{preparePending();OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,9);publish();assert.notEqual(receipt().stage,'save_completed');});
test('new save-start while awaiting list cannot be adopted',()=>{preparePending();OnSaveStarted(SGT_AutoSave);publish();assert.equal(travelerPersistencePhase,9);});
test('late or clock-reversed list callback fails closed',()=>{for(const time of [17000,999]){reset();milliseconds=1000;preparePending();milliseconds=time;publish();assert.equal(travelerPersistencePhase,9);assert.equal(receipt().reason,'save_list_deadline');}milliseconds=1000;});
test('bounded unchanged catalogue events stop after16 reads',()=>{preparePending();for(let i=0;i<17;i++)OnGameSaveListUpdated();assert.equal(travelerPersistencePhase,9);assert.equal(receipt().reason,'save_list_deadline');});
test('list getter duplicate-completion reentry cannot publish retired row',()=>{preparePending();hook=kind=>{if(kind==='list'){hook=null;OnSaveCompleted(SGT_Manual,true);}};publish();assert.equal(travelerPersistencePhase,9);assert.notEqual(receipt().stage,'save_completed');});
test('final safety getter duplicate-start reentry cannot publish',()=>{preparePending();let seen=0;hook=kind=>{if(kind==='current'&&++seen===3){hook=null;OnSaveStarted(SGT_Manual);}};publish();assert.equal(travelerPersistencePhase,9);assert.notEqual(receipt().stage,'save_completed');});
test('final world getter checkpoint change cannot publish',()=>{preparePending();let worlds=0;hook=kind=>{if(kind==='world'&&++worlds===3){hook=null;checkpoint.revision++;}};publish();assert.notEqual(receipt().stage,'save_completed');});
test('final world getter delay cannot publish',()=>{preparePending();let worlds=0;hook=kind=>{if(kind==='world'&&++worlds===3){hook=null;milliseconds+=16000;}};publish();assert.notEqual(receipt().stage,'save_completed');milliseconds=1000;});
test('context change during deferred catalogue lookup fails',()=>{preparePending();hook=kind=>{if(kind==='list'){hook=null;checkpoint.revision++;}};publish();assert.equal(travelerPersistencePhase,9);});
test('getter delay past native deadline cannot publish',()=>{preparePending();hook=kind=>{if(kind==='list'){hook=null;milliseconds+=16000;}};publish();assert.equal(travelerPersistencePhase,9);milliseconds=1000;});
test('two created rows and changed baseline cannot identify this save',()=>{slotMap.set(1,{filename:'prior',slotType:SGT_Manual,slotIndex:1});preparePending();slotMap.set(5,{filename:'foreign',slotType:SGT_Manual,slotIndex:5});publish();assert.equal(travelerPersistencePhase,9);});
test('unavailable native list is not an empty success',()=>{preparePending();listFailed=true;publish();assert.equal(travelerPersistencePhase,9);assert.equal(receipt().reason,'native_list_failed');});
test('deferred exact result retains original load and verify path',()=>{preparePending();publish();TravelerPersistenceLoad(201,'ManualSave_owned');assert.equal(travelerPersistencePhase,5);checkpoint.loadSerial++;TravelerPersistenceVerify(201);assert.equal(travelerPersistencePhase,6);});
console.log(JSON.stringify({passed,failed}));if(failed)process.exit(1);
'''
def run(value, suite=tests, setup=pre):
    return subprocess.run(['node','-e',setup+native.transpile(value)+suite],capture_output=True,text=True,timeout=30)
result=run(source);print(result.stdout);print(result.stderr,file=sys.stderr)
if result.returncode:sys.exit(result.returncode)
# Prior scenarios retain their expectations, but model the actual later native
# catalogue event explicitly after successful/failed completion callbacks.
legacy_pre=re.sub(r'OnSaveCompleted\(([^;]*?)\);',r'OnSaveCompleted(\1);OnGameSaveListUpdated();',pre)
legacy_tests=re.sub(r'OnSaveCompleted\(([^;]*?)\);',r'OnSaveCompleted(\1);OnGameSaveListUpdated();',native.TESTS)
legacy_tests=legacy_tests.replace("assert.equal(travelerPersistencePhase,9);TravelerPersistenceLoad(201,'manual');","assert.equal(travelerPersistencePhase,bad&&bad.slotType===SGT_Manual?9:7);TravelerPersistenceLoad(201,'manual');")
legacy=run(source,legacy_tests,legacy_pre);print(legacy.stdout);print(legacy.stderr,file=sys.stderr)
if legacy.returncode:sys.exit(legacy.returncode)
mutants={
 'early completion reads catalogue':('travelerPersistencePhase = 7;\n    // OnSaveCompleted','travelerPersistencePhase = 7;TravelerPersistenceReadCompletedList();\n    // OnSaveCompleted'),
 'list deadline omitted':('now < started || now - started > 15000','false'),
 'list attempts unbounded':('travelerPersistenceListReads >= 16','false'),
 'duplicate completed ignored':('travelerPersistencePhase == 4 || travelerPersistencePhase == 7 || travelerPersistencePhase == 8','false'),
 'pending list falsely accepted':('travelerPersistencePhase = 7; return;','travelerPersistencePhase = 4; return;'),
 'pure final context omitted':('!TravelerPersistenceListContextCurrent(token, started)','false'),
 'new save replay':('if (travelerPersistencePhase != 1 || token != travelerPersistenceToken)','if (token != travelerPersistenceToken)'),
}
for name,(before,after) in mutants.items():
    assert before in source,name
    bad=run(source.replace(before,after))
    assert bad.returncode and 'FAIL ' in bad.stderr and 'SyntaxError' not in bad.stderr,name
print(str(len(mutants))+' focused mutations rejected')

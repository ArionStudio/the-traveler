#!/usr/bin/env python3
"""Actual58 callback source plus bounded read-only row diagnostics. No save IO."""
from pathlib import Path
import importlib.util,sys,re
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
s=importlib.util.spec_from_file_location('list_diagnostics_build',HERE/'prepare.py');G=importlib.util.module_from_spec(s);s.loader.exec_module(G)
s=importlib.util.spec_from_file_location('prior_callbacks',Path('/tmp/witcher-audit/persistence-list-ready-20261009-v1/test-callbacks.py'));B=importlib.util.module_from_spec(s);s.loader.exec_module(B)
source=G.build(G.BASE.read_text(encoding='utf-8-sig'))
# Model the actual broker's distinct TRAVELER_PERSISTENCE| receipt prefix.
B.pre=B.pre.replace("logs.at(-1).split('|')","logs.findLast(x=>x.startsWith('TRAVELER_PERSISTENCE|')).split('|')")
B.legacy_pre=B.legacy_pre.replace("logs.at(-1).split('|')","logs.findLast(x=>x.startsWith('TRAVELER_PERSISTENCE|')).split('|')")
# All18 list-ready and prior34 native scenarios execute unchanged candidate.
for setup,cases in [(B.pre,B.tests),(B.legacy_pre,B.legacy_tests)]:
 r=B.run(source,cases,setup);print(r.stdout);print(r.stderr,file=sys.stderr);assert r.returncode==0
cases=r'''
function diag(prefix){return logs.filter(x=>x.startsWith(prefix));}
function field(line,key){return line.split('|').find(x=>x.startsWith(key+'=')).split('=',2)[1];}
function pending(){arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,7);}
function added(){slotMap.set(4,{filename:'ManualSave_new',slotType:SGT_Manual,slotIndex:4});OnGameSaveListUpdated();}
test('Arm reports exact manual baseline filename type opaque negativeindex',()=>{slotMap.set(1,{filename:'ManualSave_prior',slotType:SGT_Manual,slotIndex:-1});arm();const line=diag('TRAVELER_PERSISTENCE_LIST_ROW|').find(x=>x.includes('|stage=arm_manual|'));assert.equal(field(line,'request'),'201');assert.equal(field(line,'filename'),'ManualSave_prior');assert.equal(field(line,'slot_type'),'1');assert.equal(field(line,'slot_index'),'-1');assert.equal(travelerPersistencePhase,1);});
test('index drift reported before unchanged created_save_delta rejection',()=>{slotMap.set(1,{filename:'ManualSave_prior',slotType:SGT_Manual,slotIndex:1});pending();slotMap.get(1).slotIndex=99;added();const d=diag('TRAVELER_PERSISTENCE_LIST_DELTA|').at(-1);assert.equal(field(d,'index_changes'),'1');assert.equal(field(d,'missing_names'),'0');assert.equal(field(d,'new_names'),'1');assert.equal(travelerPersistencePhase,9);assert.equal(receipt().reason,'created_save_delta');assert.equal(calls.filter(x=>x[0]==='save').length,1);});
test('missing baseline and two new names are separate counters',()=>{slotMap.set(1,{filename:'prior',slotType:SGT_Manual,slotIndex:1});pending();slotMap.delete(1);slotMap.set(5,{filename:'extra',slotType:SGT_Manual,slotIndex:5});added();const d=diag('TRAVELER_PERSISTENCE_LIST_DELTA|').at(-1);assert.equal(field(d,'missing_names'),'1');assert.equal(field(d,'new_names'),'2');assert.equal(field(d,'count_plus_one'),'true');assert.equal(field(d,'exact_baseline'),'false');assert.equal(receipt().reason,'created_save_delta');});
test('unchanged list diagnosis stays pending',()=>{pending();OnGameSaveListUpdated();const d=diag('TRAVELER_PERSISTENCE_LIST_DELTA|').at(-1);assert.equal(field(d,'count_equal'),'true');assert.equal(field(d,'new_names'),'0');assert.equal(travelerPersistencePhase,7);});
test('raw native rows include nonmanual while manual output remains filtered',()=>{slotMap.set(1,{filename:'auto_fixture',slotType:SGT_AutoSave,slotIndex:7});arm();assert.ok(diag('TRAVELER_PERSISTENCE_LIST_ROW|').some(x=>x.includes('filename=auto_fixture|slot_type=2')));assert.equal(field(diag('TRAVELER_PERSISTENCE_LIST_ROWS|').find(x=>x.includes('|stage=arm_manual|')),'count'),'0');});
test('diagnostic row cap and invalid filename redaction preserve bound rejection',()=>{const rows=Array.from({length:256},(_,i)=>({filename:i===0?'bad\nreceipt|x':('save_'+i),slotType:SGT_Manual,slotIndex:i}));TravelerPersistenceObserveRows('test',201,rows);assert.equal(diag('TRAVELER_PERSISTENCE_LIST_ROW|').length,32);assert.equal(field(diag('TRAVELER_PERSISTENCE_LIST_ROWS|')[0],'omitted'),'224');assert.ok(diag('TRAVELER_PERSISTENCE_LIST_ROW|')[0].includes('filename=invalid_redacted'));logs=[];rows.push(rows[0]);TravelerPersistenceObserveRows('test',201,rows);assert.equal(diag('TRAVELER_PERSISTENCE_LIST_ROW|').length,0);});
test('diagnostic callback retirement cannot overwrite current intent',()=>{pending();const log=LogChannel;let once=false;LogChannel=(name,line)=>{log(name,line);if(!once&&line.startsWith('TRAVELER_PERSISTENCE_LIST_DELTA|')){once=true;OnSaveCompleted(SGT_Manual,true);}};try{OnGameSaveListUpdated();assert.equal(travelerPersistencePhase,9);assert.notEqual(receipt().stage,'save_completed');assert.equal(calls.filter(x=>x[0]==='save').length,1);}finally{LogChannel=log;}});
console.log(passed+' diagnostic cases passed');if(failed)process.exit(1);
'''
r=B.run(source,cases,B.pre);print(r.stdout);print(r.stderr,file=sys.stderr);assert r.returncode==0
mutations=[('index counter omitted','else if (!exactFound) indexChanges += 1;',''),('row log unbounded','if (limit > 32) limit = 32;',''),('reentrant diagnostic fence omitted','TravelerPersistenceObserveDelta(token, saves);\n    if (token != travelerPersistenceToken || travelerPersistencePhase != 8 || started != travelerPersistenceListStarted) return;','TravelerPersistenceObserveDelta(token, saves);')]
for name,old,new in mutations:
 assert old in source
 mutated=source.replace(old,new)
 if name=='reentrant diagnostic fence omitted':mutated=mutated.replace('    if (reason == "" && !TravelerPersistenceListContextCurrent(token, started)) reason = "native_context_changed";\n    if (reason == "" && !TravelerPersistenceBaselineCurrent(saves))', '    if (reason == "" && !TravelerPersistenceBaselineCurrent(saves))')
 r=B.run(mutated,cases,B.pre);assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError'not in r.stderr,(name,r.stderr);print('PASS mutant '+name)
assert G.BASE.read_text(encoding='utf-8-sig').split('function TravelerPersistenceBaselineCurrent(',1)[1].split('@addMethod',1)[0] in source
print('Baseline exact identity invariant unchanged; native compile/type/callback/filesystem unverified')

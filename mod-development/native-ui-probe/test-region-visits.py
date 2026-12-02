#!/usr/bin/env python3
"""Exercise actual save-bound region producer against native getter boundaries."""
from pathlib import Path
import importlib.util,re,subprocess,tempfile

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_region_visits.ws'
spec=importlib.util.spec_from_file_location('region_deferrals',ROOT/'test-deferred-checkpoint.py')
D=importlib.util.module_from_spec(spec);spec.loader.exec_module(D)

def lowered(source):
    source=source.split('@addField(CR4HudModuleMinimap2)')[0]
    # Existing component owns ResetOwned. Preserve it beneath the new wrapper.
    source=source.replace('function TravelerPlannerCheckpointResetOwned(', 'function region_ResetOwned(')
    source=source.replace('wrappedMethod();','TravelerPlannerCheckpointResetOwned();')
    source=re.sub(r':\s*(?:CCommonMapManager|CR4Player|CJournalQuestObjective|TravelerPlannerDeferredRecord)(?=[\s,)\{])','',source)
    source=source.replace('visits.PushBack(travelerPlannerDeferredVisits[i]);','visits.PushBack(wsValue(travelerPlannerDeferredVisits[i]));')
    return D.C.transpile(source)

def program(source):
    tick=source.split('@addField(CR4HudModuleMinimap2)')[1]
    tick=tick.replace('@wrapMethod(CR4HudModuleMinimap2)','').replace('wrappedMethod(timeDelta)','regionWrappedTick(timeDelta)')
    tick=re.sub(r':\s*float(?=[\s,)])','',tick)
    tick=re.sub(r'(\d+)\.f\b',r'\1.0',tick)
    tick=re.sub(r'(\d+(?:\.\d+)?)f\b',r'\1',tick)
    return D.program(D.SOURCE.read_text())+lowered(source)+D.C.transpile(tick)+FIXTURE+TESTS

FIXTURE=r'''
let region,regionHook,areaReads,tickCalls,tickResult;
function regionWrappedTick(delta){tickCalls.push(delta);return tickResult;}
SAVED_FIELDS.push('travelerPlannerLastRegion');
function NameToString(value){return value;}
const areaManager={GetCurrentJournalAreaByPosition(){areaReads++;if(regionHook)regionHook();return region;}};
function GetCommonMapManager(){return areaManager;}
const regionResetBase=reset;reset=function(){regionResetBase();region='AN_Velen';regionHook=null;areaReads=0;travelerPlannerLastRegion='';
 thePlayer.GetWorldPosition=()=>({X:0,Y:0,Z:0});thePlayer.IsAlive=()=>true;
 gameFixture.GetCommonMapManager=GetCommonMapManager;
 Object.assign(gameFixture,{TravelerPlannerObserveRegion,TravelerPlannerRegionRead});
 travelerPlannerRegionElapsed=0;tickCalls=[];tickResult=true;
};
function ready(){boot();begin();add();}
function regionState(){return {last:travelerPlannerLastRegion,visits:wsValue(travelerPlannerDeferredVisits),revision:travelerPlannerCheckpointRevision,component:travelerPlannerDeferredRevision};}
function observe(){return TravelerPlannerObserveRegion();}
function number(id){return travelerPlannerDeferredVisits.find(x=>x.regionId===id)?.visitSerial;}
'''
TESTS=r'''
test('region read stays read-only and unavailable before observed baseline',()=>{ready();const before=regionState();assert.equal(TravelerPlannerRegionRead().success,false);assert.deepEqual(regionState(),before);});
test('first area baseline and repeated map reads cannot manufacture returns',()=>{ready();assert.equal(observe(),'');assert.equal(number('AN_Velen'),1);const before=regionState();for(let i=0;i<4;i++){assert.equal(observe(),'');assert.equal(TravelerPlannerRegionRead().visitSerial,1);}assert.deepEqual(regionState(),before);});
test('native leave then return advances only the returned region',()=>{ready();observe();const rule={condition:'next_region_visit',regionId:'AN_Velen',visitSerial:1};assert.equal(traveler_planner_region_deferred(rule,travelerPlannerDeferredVisits),true);region='AN_Bob';observe();assert.equal(number('AN_Velen'),1);region='AN_Velen';observe();assert.equal(number('AN_Velen'),2);assert.equal(number('AN_Bob'),1);assert.equal(traveler_planner_region_deferred(rule,travelerPlannerDeferredVisits),false);});
test('same-area reload and old-save migration preserve recorded visit counts',()=>{ready();observe();region='AN_Bob';observe();region='AN_Velen';observe();const state=regionState();assert.equal(observe(),'');assert.deepEqual(regionState(),state);travelerPlannerLastRegion='';assert.equal(observe(),'');assert.equal(number('AN_Velen'),2);assert.equal(travelerPlannerLastRegion,'AN_Velen');});
test('source checkpoint serialization restores the older area and count before another observation',()=>{ready();observe();const old=savedFields();region='AN_Bob';observe();region='AN_Velen';observe();const later=savedFields();assert.equal(number('AN_Velen'),2);nativeReload(old);assert.equal(travelerPlannerLastRegion,'AN_Velen');assert.equal(number('AN_Velen'),1);assert.equal(observe(),'');assert.equal(number('AN_Velen'),1);nativeReload(later);assert.equal(number('AN_Velen'),2);assert.equal(observe(),'');assert.equal(number('AN_Velen'),2);});
test('undefined and test worlds never overwrite the last real area',()=>{ready();observe();const before=regionState();for(const id of ['','AN_Undefined','AN_CombatTestLevel','foreign']){region=id;assert.equal(observe(),'native_region_unavailable');assert.deepEqual(regionState(),before);}region='AN_Velen';observe();assert.deepEqual(regionState(),before);});
test('new game clears last region with the existing owned checkpoint reset',()=>{ready();observe();region_ResetOwned();assert.equal(travelerPlannerLastRegion,'');assert.equal(travelerPlannerDeferredVisits.length,0);assert.equal(observe(),'checkpoint_unavailable');});
test('player movement into another area during native getters cannot commit',()=>{ready();observe();region='AN_Bob';const before=regionState();let reads=0;regionHook=()=>{if(++reads===2)region='AN_Velen';};assert.equal(observe(),'native_region_changed');assert.deepEqual(regionState(),before);});
test('checkpoint change during native read preserves previous owned area state',()=>{ready();observe();region='AN_Bob';const before=regionState();regionHook=()=>{regionHook=null;travelerPlannerCheckpointLoadSerial++;};assert.equal(observe(),'context_changed');assert.deepEqual(regionState(),before);});
test('return visit candidate uses value copies before final compare and swap',()=>{ready();observe();region='AN_Bob';observe();region='AN_Velen';const before=regionState();let reads=0;regionHook=()=>{if(++reads===2)travelerPlannerCheckpointLoadSerial++;};assert.equal(observe(),'context_changed');assert.deepEqual(regionState(),before);});
test('serial exhaustion and malformed persisted region fail without mutation',()=>{ready();observe();region='AN_Bob';observe();travelerPlannerDeferredVisits[0].visitSerial=2147483647;region='AN_Velen';const before=regionState();assert.equal(observe(),'visit_serial_exhausted');assert.deepEqual(regionState(),before);travelerPlannerLastRegion='foreign';assert.equal(observe(),'invalid_saved_region');});
test('region deferral needs the objective native area and a recorded current visit',()=>{ready();entries.get('a').GetWorld=()=>region;assert.equal(defer('q','a','next_region_visit'),'verified_region_visit_required');observe();assert.equal(defer('q','a','next_region_visit'),'');assert.equal(snapshot().records[0].regionId,'AN_Velen');assert.equal(snapshot().records[0].visitSerial,1);region='AN_Bob';observe();assert.equal(traveler_planner_region_deferred(snapshot().records[0],snapshot().visitHistory),true);region='AN_Velen';observe();assert.equal(traveler_planner_region_deferred(snapshot().records[0],snapshot().visitHistory),false);});
test('unknown or remote objective area cannot borrow the current region visit',()=>{ready();observe();for(const area of ['AN_Bob','AN_Undefined','foreign']){entries.get('a').GetWorld=()=>area;const before=regionState();assert.equal(defer('q','a','next_region_visit'),'verified_region_visit_required');assert.deepEqual(regionState(),before);assert.equal(snapshot().records.length,0);}});
test('actual HUD wrapper preserves stock tick and polls region after half a second',()=>{ready();assert.equal(OnTick(0.2),true);assert.equal(travelerPlannerLastRegion,'');assert.equal(OnTick(0.3),true);assert.equal(travelerPlannerLastRegion,'AN_Velen');assert.deepEqual(tickCalls,[0.2,0.3]);region='AN_Bob';OnTick(0.5);region='AN_Velen';OnTick(0.5);assert.equal(number('AN_Velen'),2);tickResult=false;assert.equal(OnTick(0.5),false);assert.equal(number('AN_Velen'),2);});
test('paused invalid and missing-session HUD ticks never manufacture a region visit',()=>{ready();for(const delta of [0,-1,NaN,Infinity,11])assert.equal(OnTick(delta),true);assert.equal(travelerPlannerLastRegion,'');assert.equal(travelerPlannerRegionElapsed,0);theGame=null;OnTick(0.5);assert.equal(travelerPlannerLastRegion,'');theGame=gameFixture;thePlayer=null;OnTick(0.5);assert.equal(travelerPlannerLastRegion,'');assert.equal(tickCalls.length,7);});
if(failed)process.exit(1);
'''

def run(source):
    with tempfile.TemporaryDirectory(prefix='traveler-region-test-') as directory:
        path=Path(directory)/'test.js';path.write_text(program(source))
        return subprocess.run(['node',str(path)],capture_output=True,text=True)

def main():
    source=SOURCE.read_text();result=run(source);print(result.stdout,end='');print(result.stderr,end='');assert result.returncode==0
    for label,before,after in [
        ('reload counts as return','else if (previous != "")','else'),
        ('missing final checkpoint fence','!TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)','false'),
        ('HUD observer disconnected','theGame.TravelerPlannerObserveRegion();','travelerPlannerRegionElapsed = 0.f;'),
        ('missing region stability fence','NameToString(manager.GetCurrentJournalAreaByPosition(player.GetWorldPosition())) != region || GetCommonMapManager() != manager || GetWorld() != world || !player.IsAlive()','false')]:
        assert before in source;result=run(source.replace(before,after,1));assert result.returncode and 'FAIL' in result.stderr,label
        print('PASS mutation rejects',label)

if __name__=='__main__':main()

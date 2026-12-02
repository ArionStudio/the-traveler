#!/usr/bin/env python3
"""Actual native collector/store/deferral publisher -> actual AS/Next control.
Native Flash, engine handles and visual presentation remain mocked boundaries.
"""
import argparse,importlib.util,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
U=load('deferral_ui_pipeline',ROOT/'test-deferral-ui.py')
B=load('deferral_ws_pipeline',ROOT/'test-deferral-bridge.py')
R=load('deferral_region_pipeline',ROOT/'test-region-visits.py')

def native_bridge():
 manual=U.D.C.M.BRIDGE;cat=U.D.C.M.COLLECTOR
 fixture=manual.FIXTURE.replace('bridgeResetBase','pipelineManualBridgeResetBase').replace('storageBase','pipelineManualBridgeStorageBase')
 follow=(ROOT/'source/planner_objective_follow.ws').read_text()
 start=follow.index('function OnPlannerRequestJournalCatalogue(');opening=follow.index('{',start);end=opening+1;depth=1
 while depth:depth+=(follow[end]=='{')-(follow[end]=='}');end+=1
 wrapper=follow[start:end].replace('wrappedMethod(', 'NativeCatalogueEvent(')
 source=B.program(B.SOURCE.read_text())+R.lowered(R.SOURCE.read_text())+R.FIXTURE+manual.transpile(manual.SOURCE.read_text())+fixture+cat.transpile(cat.SOURCE.read_text().replace('OnPlannerRequestJournalCatalogue','NativeCatalogueEvent'))+B.transpile(B.method(follow,'TravelerObjectiveFollowCatalogueContext'))+B.transpile(wrapper)
 return 'function nativeDeferralBridge(){\n'+source+r'''
reset();twoGoals();loadStart(false);
let ui=null,publishing=false,recursive=[];
const beforeStorage=GetMenuFlashValueStorage;
GetMenuFlashValueStorage=function(){const s=beforeStorage();return {...s,SetFlashObject(k,v){s.SetFlashObject(k,v);if(k==='map.planner.deferrals'){publishing=true;try{ui.dfReceive(publications.at(-1).data);}finally{publishing=false;}}}};};
const manualEvents={OnPlannerDescribeManualSelection,OnPlannerBeginManualSelection,OnPlannerAddManualSelection,OnPlannerReadManualSelection};
return {
 owner:()=>travelerJournalBrowserOwner,generation:()=>travelerJournalBrowserGeneration,
 bind(d){ui=d;ui.holdDeferrals(true,true);ui.syncNativeRevision(travelerPlannerCheckpointRevision);},
 catalogue(c){OnPlannerRequestJournalCatalogue(c.requestId,c.context);return publications.filter(x=>x.event==='map.planner.journal.catalogue').at(-1).data;},
 manual(c){manualEvents[c.event](...c.args);return publications.filter(x=>x.event==='map.planner.manual.selection').at(-1).data;},
 event(e){if(publishing)recursive.push(e.name);if(e.name==='OnPlannerReadDeferrals')OnPlannerReadDeferrals(...e.args);else if(e.name==='OnPlannerApplyDeferral')OnPlannerApplyDeferral(...e.args);else if(e.name==='OnPlannerCancelDeferralRequest')OnPlannerCancelDeferralRequest(...e.args);ui.syncNativeRevision(travelerPlannerCheckpointRevision);},
 state:()=>({revision:travelerPlannerCheckpointRevision,deferralRevision:travelerPlannerDeferredRevision,records:snapshot().records.map(x=>({...x})),order:members(),recursive:[...recursive]}),
 level(value){currentLevel=value;},
 region(value){region=value;for(const e of entries.values())e.GetWorld=()=> 'AN_Velen';assert.equal(observe(),'');ui.syncNativeRevision(travelerPlannerCheckpointRevision);},
 last:()=>dfLatest()
};}
'''

TESTS=U.D.C.FIXTURES+U.D.C.M.FIXTURE+r'''
function live(){const native=nativeDeferralBridge(),a=makeManualSelection();assert.equal(a.open(native.owner(),native.generation()).applied,true);const c=a.beginCatalogue(1);assert.equal(a.acceptCatalogue(native.catalogue(c)).applied,true);for(const cmd of [()=>a.describe(2),()=>a.beginEmpty(3,false),()=>a.add(4,'quest:q','journal:a'),()=>a.add(5,'quest:q','journal:b')]){const r=cmd();assert.equal(r.applied,true);assert.equal(a.accept(native.manual(r)).applied,true);}const d=destinationDriver(a,true);native.bind(d);d.onNativeRefresh(n=>{const c=a.beginCatalogue(n);assert.equal(a.acceptCatalogue(native.catalogue(c)).applied,true);});d.setHook(e=>native.event(e));return {native,a,d};}
function pump(d,n=12){for(let i=0;i<n;i++)d.pump();}
function read(d){assert.equal(d.dfRequestRead(),true);pump(d);assert.ok(d.dfState().snapshot);}
test('actual native catalogue/store -> deferred manual metadata -> AS Next skips exact first activity',()=>{const {native,a,d}=live();const before=native.state();read(d);assert.equal(d.dfApply('manual'),true);pump(d);assert.equal(native.last().success,true);assert.equal(native.last().records[0].objectiveId,'journal:a');assert.equal(native.state().revision,before.revision+1);assert.deepEqual(native.state().order,before.order);assert.equal(d.RequestTravelerNextDestination(),true);pump(d);assert.equal(d.state().rows[d.state().index].id,'journal:b');assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:a','journal:b']);assert.deepEqual(native.state().recursive,[]);assert.equal(d.state().tracked,'quest:old');});
test('actual native manual restore reselects original first goal and retains membership',()=>{const {native,d}=live();read(d);d.dfApply('manual');pump(d);read(d);d.dfApply('restore');pump(d);assert.equal(native.last().success,true);assert.equal(native.state().records.length,0);d.RequestTravelerNextDestination();pump(d);assert.equal(d.state().rows[d.state().index].id,'journal:a');assert.deepEqual(native.state().order,[['quest:q','journal:a'],['quest:q','journal:b']]);});
test('actual CR4Player level read returns due rule locally without native checkpoint writes',()=>{const {native,d}=live();read(d);d.dfApply('next_level');pump(d);const rev=native.state().revision;native.level(11);d.RequestTravelerNextDestination();pump(d);assert.equal(native.last().playerLevel,11);assert.equal(d.state().rows[d.state().index].id,'journal:a');assert.equal(native.state().records.length,1);assert.equal(native.state().revision,rev);assert.deepEqual(native.state().recursive,[]);});
test('actual native region observer -> saved rule -> UI Next returns the original stop after leaving and returning',()=>{const {native,a,d}=live();native.region('AN_Velen');read(d);assert.equal(d.dfState().snapshot.regionProducerVerified,true);assert.equal(d.dfApply('next_region_visit'),true);pump(d);assert.equal(native.last().success,true);assert.equal(native.last().records[0].visitSerial,1);d.RequestTravelerNextDestination();pump(d);assert.equal(d.state().rows[d.state().index].id,'journal:b');native.region('AN_Bob');native.region('AN_Velen');d.RequestTravelerNextDestination();pump(d);assert.equal(d.state().rows[d.state().index].id,'journal:a');assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:a','journal:b']);assert.equal(native.state().records.length,1);assert.deepEqual(native.state().recursive,[]);assert.equal(d.state().tracked,'quest:old');});
if(failed)process.exit(1);console.log(passed+' actual WS collector/store/deferral/AS Next pipeline cases passed');
'''

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path);args=parser.parse_args()
 driver=U.program(U.SOURCE.read_text(),base=args.baseline.read_text() if args.baseline else None).replace('let knownGoals=','let nativeRefresh=null;\n let knownGoals=').replace('known(wmAdapter,++wjNonce,knownGoals);','if(nativeRefresh)nativeRefresh(++wjNonce);else known(wmAdapter,++wjNonce,knownGoals);').replace('syncNativeRevision(x){','onNativeRefresh(fn){nativeRefresh=fn;},syncNativeRevision(x){')
 r=U.D.C.execute(driver+native_bridge()+TESTS)
 print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
if __name__=='__main__':main()

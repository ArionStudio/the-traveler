#!/usr/bin/env python3
"""Actual composed deferral/metadata/settings callback cache regressions."""
import argparse, importlib.util, re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
P=load('cache_patch',ROOT/'repair-deferral-cache.py')
U=load('cache_ui',ROOT/'test-deferral-ui.py')
BASE=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-settings-focus-20261009-v1/map/scripts/red/game/witcher3/menus/worldmap/MapMenu.as')

def program(candidate):
 methods=P.R.methods(candidate)
 fragment='\n'.join(re.findall(r'private var df[^;]+;',candidate))+'\n'+'\n'.join(body for name,body in methods.items() if name.startswith('df'))
 model=''
 if 'jwInit' in methods:
  fragment+='\n'+'\n'.join(re.findall(r'private var jw[^;]+;',candidate))+'\n'+'\n'.join(body for name,body in methods.items() if name.startswith('jw') or name in ('RequestTravelerJourneyGroundWindow','GetTravelerJourneyGroundWindow','GetTravelerJourneyWithGroundWindow'))
  model=U.D.C.transpile((ROOT/'candidates/journey-ground-window-v1/TravelerJourneyGroundWindow.as').read_text(),'TravelerJourneyGroundWindow')
 callbacks='\n'.join(methods[x] for x in ['coReceive','coValues','rsReceive','rsValues'])
 source=U.program(fragment).replace(':TravelerJourneyGroundWindow','')
 # Keep route-change and choice panes inactive in this cache-focused fixture.
 # Their production hooks remain in the actual candidate methods.
 source=source.replace('let rsActive=false,', 'let ccState=null;function ccReset(){}function rcInit(){}function rcReset(){}function rcDraw(){}function ccGuidance(p){return p;}function ccPair(rows,q,id){return rows.findIndex(x=>x.questId===q&&x.id===id);}\n let rsActive=false,')
 source=source.replace(' publishRows();ndInit();',U.D.lower(callbacks)+'\n publishRows();ndInit();')
 variables=r'''let coPending=null,coCancel=null,coDraft=null,coRead=0,coLoad=0,coRevision=0,coDirty=false,coUnassign=false,coMessage='',coFields=['runName','branchName','checkpointTitle','checkpointNote'];
 let rsPending=null,rsCancellation=null,rsDraft=null,rsReadRequest=0,rsLoad=0,rsRevision=0,rsDirty=false,rsMessage='',rsFields=['respectLevels','levelMargin','fastTravelMode','fastTravelThresholdMetres','ordinaryTravelMode','allowBoatShortcuts','preserveDestination','allowMeditation','includeRevealedLocations','informationScope','manualOrdering'];
 function coCurrent(){return wjUsable();}function rsCurrent(){return wjUsable();}function rsReceipt(){}
 let knownGoals='''
 source=source.replace('let knownGoals=',variables)
 api=r'''checkpointReply(pane,kind='apply',extra={}){const v=wmAdapter.getView(),revision=dfNativeRevision;
 const p={token:700,kind,owner:v.owner,generation:v.bindingGeneration,started:clock,dispatched:true,load:1,revision:kind==='apply'?revision-1:revision};
 const common={schemaVersion:1,requestId:p.token,kind,owner:p.owner,bindingGeneration:p.generation,success:true,reason:'',applied:kind==='apply'};
 if(pane==='metadata'){coPending=p;coReceive({...common,loadSerial:1,checkpointRevision:revision,associationAssigned:false,initialized:true,stopCount:2,nativeSavePhase:0,nativeSaveRevision:0,runName:'',branchName:'',checkpointTitle:'',checkpointNote:'',...extra});}
 else{rsPending=p;rsReceive({...common,checkpointLoadSerial:1,checkpointRevision:revision,respectLevels:true,levelMargin:5,fastTravelMode:0,fastTravelThresholdMetres:0,ordinaryTravelMode:0,allowBoatShortcuts:true,preserveDestination:true,allowMeditation:true,includeRevealedLocations:false,informationScope:0,manualOrdering:false,...extra});}
 },syncNativeRevision(x){'''
 source=source.replace('syncNativeRevision(x){',api)
 return model+source

TESTS=U.D.C.FIXTURES+U.D.C.M.FIXTURE+r'''
function opened(){const a=ready();addOne(a);addOne(a,'b',5,[stop('a'),stop('b')]);return {a,d:destinationDriver(a,true)};}
function pump(d,n=12){for(let i=0;i<n;i++)d.pump();}
function events(d,name){return d.events.filter(x=>x.name===name);}
function read(d){assert.equal(d.dfRequestRead(),true);pump(d);assert.ok(d.dfState().snapshot);}
test('actual metadata and settings Apply invalidate cached native revision without recursive read/write',()=>{
 for(const pane of ['metadata','settings']){const {d}=opened();read(d);d.syncNativeRevision(1);const before=d.events.length;d.checkpointReply(pane);assert.equal(d.dfState().snapshot,null);assert.equal(d.events.length,before);assert.equal(d.dfApply('manual'),false);d.dfDrawControls();assert.equal(d.dfState().pending.kind,'read');assert.equal(events(d,'OnPlannerApplyDeferral').length,0);pump(d);assert.equal(d.dfState().snapshot.checkpointRevision,1);assert.equal(d.dfApply('manual'),true);pump(d);assert.equal(events(d,'OnPlannerApplyDeferral').length,1);}
});
test('uncertain checkpoint Apply clears deferral authority but never retries the write',()=>{
 for(const pane of ['metadata','settings']){const {d}=opened();read(d);d.syncNativeRevision(1);d.checkpointReply(pane,'apply',{success:false,reason:'readback_unavailable',applied:true});assert.equal(d.dfState().snapshot,null);d.dfDrawControls();pump(d);assert.equal(d.dfState().snapshot.checkpointRevision,1);assert.equal(events(d,'OnPlannerApplyDeferral').length,0);}
});
test('unchanged checkpoint reads preserve cache; changed read versions invalidate it',()=>{
 for(const pane of ['metadata','settings']){const {d}=opened();read(d);const token=d.dfState().result;d.checkpointReply(pane,'read');assert.equal(d.dfState().result,token);assert.ok(d.dfState().snapshot);d.syncNativeRevision(2);d.checkpointReply(pane,'read');assert.equal(d.dfState().snapshot,null);}
});
test('actual manual adapter membership change hides actions and queues one later-frame refresh',()=>{
 const {a,d}=opened();read(d);const c=a.remove(6,'quest:q','journal:a');assert.equal(c.applied,true);assert.equal(a.accept(reply(a,c,[stop('b')])).applied,true);d.syncNativeRevision(1);assert.equal(d.dfCacheCurrent(),false);assert.equal(d.dfApply('manual'),false);const before=events(d,'OnPlannerReadDeferrals').length;d.dfDrawControls();assert.equal(d.dfState().pending.kind,'read');assert.equal(events(d,'OnPlannerReadDeferrals').length,before);pump(d);assert.equal(d.dfState().snapshot.checkpointRevision,1);d.dfDrawControls();assert.equal(events(d,'OnPlannerReadDeferrals').length,before+1);
});
test('manual epoch and membership change during pending read rejects old callback',()=>{
 const {a,d}=opened();d.holdDeferrals();d.dfRequestRead();pump(d,1);const old=d.deferralEnvelope();const c=a.remove(6,'quest:q','journal:a');a.accept(reply(a,c,[stop('b')]));d.dfReceive(old);assert.equal(d.dfState().snapshot,null);pump(d,1);assert.equal(d.dfState().pending,null);d.dfDrawControls();assert.equal(d.dfState().pending.kind,'read');
});
test('cache getter reentry keeps newer read and does not dereference retired snapshot',()=>{
 const {a,d}=opened();read(d);const original=a.getView;a.getView=()=>{const v=original();a.getView=original;assert.equal(d.dfRequestRead(),true);return v;};assert.equal(d.dfCacheCurrent(),false);assert.equal(d.dfState().pending.kind,'read');assert.equal(d.dfState().snapshot,null);
});
test('first and final reply validation getter cannot retire newer deferral read',()=>{
 for(const target of [4,6]){const {a,d}=opened();read(d);d.holdDeferrals(false,true);d.dfApply('manual');pump(d,1);const old=d.dfState().pending.token;const original=a.getView;let n=0;a.getView=()=>{const v=original();if(++n===target){a.getView=original;d.dfReset();assert.equal(d.dfRequestRead(),true);}return v;};d.applyDeferralReply({schemaVersion:target===4?2:1,success:false,reason:'stale_checkpoint',applied:false,records:[],visitHistory:[]});assert.ok(d.dfState().pending&&d.dfState().pending.token>old);}
});
test('same-scope failed refresh does not loop; completed Apply refreshes once before another action',()=>{
 const {d}=opened();d.holdDeferrals();d.dfDrawControls();pump(d,1);d.readDeferrals({success:false,reason:'unavailable',records:[],visitHistory:[]});for(let i=0;i<5;i++){d.dfDrawControls();pump(d,1);}assert.equal(events(d,'OnPlannerReadDeferrals').length,1);const e=opened().d;read(e);e.dfApply('manual');pump(e);assert.equal(e.dfApply('restore'),false);e.dfDrawControls();assert.equal(events(e,'OnPlannerReadDeferrals').length,1);pump(e);assert.equal(events(e,'OnPlannerReadDeferrals').length,2);e.dfDrawControls();pump(e);assert.equal(events(e,'OnPlannerReadDeferrals').length,2);assert.equal(e.dfApply('restore'),true);
});
if(failed)process.exit(1);console.log(passed+' actual composed cache regressions passed');
'''

def run(candidate):return U.D.C.execute(program(candidate)+TESTS)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--candidate',type=Path);args=parser.parse_args()
 base=BASE.read_text()
 if args.candidate:candidate=args.candidate.read_text();changes=[]
 else:candidate,changes=P.repair(base)
 r=run(candidate);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 original=run(base);assert original.returncode!=0 and 'FAIL ' in original.stdout,'Original defect must fail'
 mutations=[('membership cache fence','view.runtimeEpoch===saved.epoch && view.revision===saved.membershipRevision && view.selectedFresh===saved.selectedFresh','true'),('pending membership fence','view.runtimeEpoch===intent.epoch && view.revision===intent.membershipRevision && view.selectedFresh===intent.selectedFresh','true'),('writer invalidation','if(changed || (dfSnapshot!=null && (dfSnapshot.loadSerial!==load || dfSnapshot.checkpointRevision!==revision))) dfReset();',''),('changed membership redraw','dfSeenMembershipRevision!==view.revision','false'),('post Apply read authority renewal','if(intent.kind=="apply") dfSeenRequest=0;',''),('cache final identity fence','dfSnapshot===saved && dfSerial===serial &&',''),('current intent final identity fence','return current && dfPending===intent && intent.serial===dfSerial;','return current;')]
 for label,old,new in mutations:
  assert old in candidate;r=run(candidate.replace(old,new));assert r.returncode and 'FAIL ' in r.stdout and 'SyntaxError' not in r.stderr,label;print('PASS mutation',label)
 print('Actual full Map changed methods:',','.join(changes))
if __name__=='__main__':main()

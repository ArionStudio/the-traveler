#!/usr/bin/env python3
"""Actual WS bridge/store execution with explicit native boundary fixtures.
Reentry is injected to verify guards, not claimed as observed engine behavior.
No native compilation, UI acceptance, lifecycle/persistence or rendering proof.
"""
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_manual_selection_bridge.ws'
spec=importlib.util.spec_from_file_location('manual_fixture',ROOT/'test-manual-selection.py')
MANUAL=importlib.util.module_from_spec(spec);spec.loader.exec_module(MANUAL)

def transpile(source):
    return MANUAL.transpile(re.sub(r'\bthis\b','mapFixture',source))

FIXTURE=r'''
const bridgeResetBase=reset;
let flashBuildHook,publishHook;
const storageBase=GetMenuFlashValueStorage;
GetMenuFlashValueStorage=function(){const s=storageBase();return {
 CreateTempFlashArray(){return s.CreateTempFlashArray();},
 CreateTempFlashObject(){if(flashBuildHook){const h=flashBuildHook;flashBuildHook=null;h();}return s.CreateTempFlashObject();},
 SetFlashObject(k,v){s.SetFlashObject(k,v);if(publishHook){const h=publishHook;publishHook=null;h();}}
};};
reset=function(){bridgeResetBase();travelerManualBridgeLastRequest=travelerManualBridgeGeneration=0;travelerManualBridgeActive=false;travelerManualBridgeContext=travelerManualBridgeOwner='';travelerManualBridgeGUI=null;flashBuildHook=publishHook=null;guiFixture.TravelerManualBridgeInitialized=TravelerManualBridgeInitialized;Object.assign(mapFixture,{TravelerManualBridgeIntentMatches});};
function context(){return travelerJournalBrowserOwner+':e:1:g:'+travelerJournalBrowserGeneration+':manual';}
function runBridge(op,id=travelerManualBridgeLastRequest+1,q='q',o='a',target=0,discard=false,e=travelerManualSelectionEpoch,r=travelerManualSelectionRevision,c=context()){TravelerManualBridgeRun(op,id,c,e,r,'quest:'+q,'journal:'+o,target,discard);return publications.at(-1)?.data;}
function bridgeBegin(){return runBridge('begin');}
function setupBridge(){twoGoals();assert.equal(bridgeBegin().complete,true);}
function bridgeLogs(){return diagnostics.filter(x=>x.startsWith('TRAVELER_MANUAL_BRIDGE|'));}
'''
TESTS=r'''
test('describe is metadata only and never initializes membership',()=>{twoGoals();const n=calls.length;const d=runBridge('describe');assert.equal(d.complete,true);assert.equal(d.initialized,false);assert.equal(d.runtimeEpoch,0);assert.equal(d.selectedCount,0);assert.deepEqual(d.rows,[]);assert.equal(d.snapshotKind,'metadata');assert.equal(travelerManualSelectionActive,false);assert.ok(!calls.slice(n).includes('GetActivatedOfType'));});
test('explicit begin returns correlated initialized empty rows',()=>{twoGoals();const d=bridgeBegin();assert.equal(d.action,'begin');assert.equal(d.requestId,1);assert.equal(d.context,context());assert.equal(d.requestEpoch,0);assert.equal(d.requestRevision,0);assert.equal(d.runtimeEpoch,1);assert.equal(d.revision,1);assert.equal(d.initialized,true);assert.equal(d.mutationApplied,true);assert.deepEqual(d.rows,[]);assert.equal(travelerManualBridgeGUI,null);});
test('add exact native opaque tags returns only typed clean fields',()=>{const q="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476",o='東京😀\n|quest:step';catalogueQuest(q,[catalogueGoal(o)]);bridgeBegin();const d=runBridge('add',2,q,o);assert.equal(d.complete,true);assert.equal(d.rows[0].questId,'quest:'+q);assert.equal(d.rows[0].id,'journal:'+o);assert.equal(d.rows[0].nativeStatusKnown,true);assert.equal(d.rows[0].nativeStatus,JS_Active);assert.ok(Object.values(d.rows[0]).every(x=>['string','number','boolean'].includes(typeof x)));assert.equal(d.navigationAvailable,false);assert.equal(d.dependencyCoverage,'unknown');assert.ok(!calls.includes('GetTrackedQuest'));});
test('remove membership never completes objective',()=>{const {a}=twoGoals();bridgeBegin();runBridge('add');const d=runBridge('remove');assert.equal(d.complete,true);assert.equal(d.selectedCount,0);assert.equal(statuses.get(a),JS_Active);});
test('move keeps completed selected stops and explicit manual order',()=>{const {a}=twoGoals();bridgeBegin();runBridge('add');runBridge('add',3,'q','b');statuses.set(a,JS_Success);const d=runBridge('move',4,'q','a',1);assert.deepEqual(d.rows.map(x=>x.id),['journal:b','journal:a']);assert.equal(d.rows[1].completed,true);assert.equal(d.dependencyCoverage,'unknown');});
test('fresh older status snapshot reopens completion without membership loss',()=>{const {a}=twoGoals();bridgeBegin();runBridge('add');statuses.set(a,JS_Success);assert.equal(runBridge('read').rows[0].completed,true);statuses.set(a,JS_Active);assert.equal(runBridge('read').rows[0].completed,false);assert.equal(members().length,1);});
test('missing and inactive native selected rows remain with truthful unknown statuses',()=>{const {a}=twoGoals();bridgeBegin();runBridge('add');statuses.set(a,JS_Inactive);let d=runBridge('read');assert.equal(d.rows[0].resolved,false);assert.equal(d.rows[0].nativeStatusKnown,true);questFixtures=[];d=runBridge('read');assert.equal(d.rows[0].nativeStatusKnown,false);assert.equal('nativeStatus' in d.rows[0],false);assert.equal(d.rows[0].state,'unrevealed');assert.equal(d.selectedCount,1);});
test('failed native rows retained with raw failed enum and no availability',()=>{const {a}=twoGoals();bridgeBegin();runBridge('add');statuses.set(a,JS_Failed);const d=runBridge('read');assert.equal(d.rows[0].state,'failed');assert.equal(d.rows[0].nativeStatus,JS_Failed);assert.equal(d.rows[0].available,false);});
test('stale CAS replies incomplete without adopting newer revision',()=>{setupBridge();const e=travelerManualSelectionEpoch,r=travelerManualSelectionRevision;runBridge('add');const d=runBridge('add',3,'q','b',0,false,e,r);assert.equal(d.complete,false);assert.equal(d.reason,'stale_revision');assert.equal(d.mutationApplied,false);assert.deepEqual(d.rows,[]);assert.equal(d.requestRevision,r);assert.deepEqual(members(),[['quest:q','journal:a']]);});
test('invalid parent and duplicate native identity fail before commit',()=>{const {a}=twoGoals();bridgeBegin();a.parent=catalogueQuest('foreign',[]);assert.equal(runBridge('add').reason,'parent_mismatch');assert.deepEqual(members(),[]);reset();twoGoals();catalogueQuest('other',[catalogueGoal('a')]);bridgeBegin();assert.equal(runBridge('add').reason,'duplicate_identity');assert.deepEqual(members(),[]);});
test('unsupported internal operation returns failure and no mutation',()=>{setupBridge();const d=runBridge('unknown');assert.equal(d.reason,'unsupported_action');assert.equal(d.mutationApplied,false);assert.deepEqual(members(),[]);});
test('nonces are positive strict monotonic and retired requests cannot replay',()=>{setupBridge();runBridge('add',2);const n=publications.length,r=travelerManualSelectionRevision;for(const token of [0,-1,1,2])runBridge('remove',token);assert.equal(publications.length,n);assert.equal(travelerManualSelectionRevision,r);assert.equal(travelerManualBridgeLastRequest,2);});
test('context grammar is separate from native opaque IDs and fails foreign binding',()=>{setupBridge();const n=publications.length;for(const c of ['foreign:e:1:g:1:manual',context().replace(':e:1:',':e:01:'),context().replace(':e:1:',':e:x:'),context().replace(':g:1:',':g:2:'),'x'.repeat(129)])runBridge('add',2,'q','a',0,false,1,1,c);assert.equal(publications.length,n);assert.deepEqual(members(),[]);});
test('session loss never replies or changes membership',()=>{setupBridge();const n=publications.length;thePlayer=null;runBridge('add');assert.equal(publications.length,n);assert.equal(members().length,0);});
test('matching cancellation during native getter stops add at final pure fence',()=>{setupBridge();let fired=false;statusReadHook=()=>{if(!fired){fired=true;OnPlannerCancelManualSelectionRequest(2,context());}};runBridge('add',2);assert.deepEqual(members(),[]);assert.equal(publications.length,1);assert.equal(travelerManualBridgeActive,false);assert.equal(travelerManualBridgeGUI,null);assert.equal(travelerManualBridgeLastRequest,2);});
test('newer request during old native read retains newer response and cancels old mutation',()=>{setupBridge();let fired=false;statusReadHook=()=>{if(!fired){fired=true;runBridge('describe',3);}};runBridge('add',2);assert.deepEqual(members(),[]);assert.equal(publications.at(-1).data.requestId,3);assert.equal(publications.length,2);assert.equal(travelerManualBridgeLastRequest,3);});
test('original caller with same numeric token remains independent of canceled bridge',()=>{setupBridge();assert.equal(TravelerManualBridgeAccept(2,context()),'');OnPlannerCancelManualSelectionRequest(2,context());assert.equal(add('q','a',2),'');assert.equal(members().length,1);assert.equal(begin(),'selection_not_empty');});
test('all four optional core fences reject canceled bridge before commit',()=>{for(const op of ['begin','add','remove','move']){reset();twoGoals();catalogueQuest('extra',[catalogueGoal('c')]);if(op!=='begin'){bridgeBegin();runBridge('add');runBridge('add',3,'q','b');}const token=travelerManualBridgeLastRequest+1,c=context(),before=members(),e=travelerManualSelectionEpoch,r=travelerManualSelectionRevision;assert.equal(TravelerManualBridgeAccept(token,c),'');const nativeGame=theGame;let once=true;theGame={...nativeGame,GetWorld(){if(once){once=false;OnPlannerCancelManualSelectionRequest(token,c);}return worldFixture;}};try{const a=args(token);let reason;if(op==='begin')reason=TravelerManualSelectionBeginEmpty(...a,c);else if(op==='add')reason=TravelerManualSelectionAdd(...a,'quest:extra','journal:c',c);else if(op==='remove')reason=TravelerManualSelectionRemove(...a,'quest:q','journal:a',c);else reason=TravelerManualSelectionMove(...a,'quest:q','journal:a',1,c);assert.equal(reason,'intent_changed');assert.deepEqual(members(),before);assert.equal(travelerManualSelectionRevision,r);assert.equal(travelerManualSelectionEpoch,e);}finally{theGame=nativeGame;}}});
test('newer bridge add supersedes old read without overwriting newer commit',()=>{setupBridge();let fired=false;statusReadHook=()=>{if(!fired){fired=true;runBridge('add',3,'q','b');}};runBridge('add',2);assert.deepEqual(members(),[['quest:q','journal:b']]);assert.equal(publications.length,2);assert.equal(publications.at(-1).data.requestId,3);assert.equal(publications.at(-1).data.complete,true);});
test('foreign cancel cannot retire matching current intent',()=>{setupBridge();assert.equal(TravelerManualBridgeAccept(2,context()),'');OnPlannerCancelManualSelectionRequest(3,context());OnPlannerCancelManualSelectionRequest(2,'foreign');assert.equal(TravelerManualBridgeIntentMatches(2,context()),true);OnPlannerCancelManualSelectionRequest(2,context());assert.equal(TravelerManualBridgeIntentMatches(2,context()),false);});
test('Flash construction cancellation rejects publication',()=>{setupBridge();flashBuildHook=()=>OnPlannerCancelManualSelectionRequest(2,context());const n=publications.length;runBridge('describe',2);assert.equal(publications.length,n);assert.equal(travelerManualBridgeGUI,null);});
test('metadata construction concurrent original edit rejects stale metadata',()=>{setupBridge();flashBuildHook=()=>add();const n=publications.length;runBridge('describe',2);assert.equal(publications.length,n);assert.equal(members().length,1);assert.ok(bridgeLogs().at(-1).includes('publish_rejected'));});
test('metadata net-zero membership edit still rejects changed revision',()=>{setupBridge();flashBuildHook=()=>{assert.equal(add(),'');assert.equal(remove(),'');};const n=publications.length;runBridge('describe',2);assert.equal(publications.length,n);assert.deepEqual(members(),[]);});
test('successful row Flash build concurrent edit rejects stale row revision',()=>{setupBridge();runBridge('add');flashBuildHook=()=>add('q','b');const n=publications.length;runBridge('read',3);assert.equal(publications.length,n);assert.equal(members().length,2);});
test('SetFlashObject reentry newer intent is not retired by old completion',()=>{setupBridge();publishHook=()=>{assert.equal(TravelerManualBridgeAccept(3,context()),'');};runBridge('describe',2);assert.equal(travelerManualBridgeLastRequest,3);assert.equal(travelerManualBridgeActive,true);assert.equal(TravelerManualBridgeIntentMatches(3,context()),true);});
test('applied mutation is reported separately when followup read fails',()=>{setupBridge();const original=LogChannel;let once=true;LogChannel=(c,t)=>{original(c,t);if(once&&t.includes('|operation=add|')&&t.includes('|reason=|')){once=false;truncated=true;}};try{const d=runBridge('add');assert.equal(d.mutationApplied,true);assert.equal(d.complete,false);assert.equal(d.reason,'partial_quest_query');assert.deepEqual(d.rows,[]);assert.equal(members().length,1);}finally{LogChannel=original;}});
test('hidden invalidated membership requires explicit discard confirmation',()=>{setupBridge();runBridge('add');OnGameEnd();const before=members(),e=travelerManualSelectionEpoch,r=travelerManualSelectionRevision;let d=runBridge('describe');assert.equal(d.initialized,false);assert.equal(d.selectedCount,1);d=runBridge('begin',4);assert.equal(d.reason,'discard_confirmation_required');assert.deepEqual(members(),before);assert.equal(travelerManualSelectionEpoch,e);assert.equal(travelerManualSelectionRevision,r);d=runBridge('begin',5,'q','a',0,true);assert.equal(d.complete,true);assert.equal(d.runtimeEpoch,e+1);assert.equal(d.revision,r+1);assert.deepEqual(members(),[]);});
test('active nonempty cannot be discarded even with explicit flag',()=>{setupBridge();runBridge('add');const d=runBridge('begin',3,'q','a',0,true);assert.equal(d.reason,'selection_not_empty');assert.equal(members().length,1);});
test('closed browser rejects pending add without stale publication',()=>{setupBridge();let fired=false;statusReadHook=()=>{if(!fired){fired=true;OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);}};runBridge('add');assert.equal(members().length,0);assert.equal(publications.length,1);});
test('exact pair delimiter collisions do not alias add remove',()=>{catalogueQuest('a|journal:b',[catalogueGoal('c')]);catalogueQuest('a',[catalogueGoal('b|journal:c')]);bridgeBegin();runBridge('add',2,'a|journal:b','c');runBridge('add',3,'a','b|journal:c');runBridge('remove',4,'a|journal:b','c');assert.deepEqual(members(),[['quest:a','journal:b|journal:c']]);});
test('diagnostics are bounded structural and never include opaque IDs or contexts',()=>{catalogueQuest('SECRET\n|quest',[catalogueGoal('SECRET|step')]);bridgeBegin();runBridge('add',2,'SECRET\n|quest','SECRET|step');const logs=bridgeLogs();assert.ok(logs.length<=8);assert.ok(logs.every(x=>x.length<450&&!x.includes('SECRET')&&!x.includes(':manual')&&!/[\r\n]/.test(x)));assert.ok(publications.every(x=>x.event==='map.planner.manual.selection'));});
test('selected64 stop capacity distinct from native snapshot enumeration',()=>{catalogueQuest('q',Array.from({length:65},(_,i)=>catalogueGoal('o'+i)));bridgeBegin();for(let i=0;i<64;i++)assert.equal(runBridge('add',i+2,'q','o'+i).complete,true);const d=runBridge('add',66,'q','o64');assert.equal(d.reason,'selection_bound');assert.equal(d.selectedCount,64);assert.equal(d.rows.length,0);});
test('full1024unit tags accepted and1025 rejected without truncation',()=>{catalogueQuest('q'.repeat(1024),[catalogueGoal('o'.repeat(1024))]);bridgeBegin();assert.equal(runBridge('add',2,'q'.repeat(1024),'o'.repeat(1024)).complete,true);const d=runBridge('add',3,'q'.repeat(1025),'o');assert.equal(d.reason,'invalid_identity');assert.equal(members().length,1);});
if(failed)process.exit(1);console.log(passed+' actual manual-selection bridge tests passed');
'''

def run(source,store_source=None):
    program=MANUAL.PREAMBLE+MANUAL.NATIVE.transpile(MANUAL.NATIVE.OWNER_SOURCE.read_text())+MANUAL.NATIVE.transpile(MANUAL.NATIVE.SOURCE.read_text())+MANUAL.transpile(MANUAL.SOURCE.read_text() if store_source is None else store_source)+MANUAL.transpile(MANUAL.PROBE.read_text())+transpile(source)+FIXTURE+TESTS
    with tempfile.TemporaryDirectory(prefix='traveler-manual-bridge-') as directory:
        path=Path(directory)/'tests.cjs';path.write_text(program)
        return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=30)

def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='')
    if r.returncode:return r.returncode
    assert not re.search(r'\bsaved\s+var\b|\b(?:SetTrackedQuest|SaveGame|GetLocStringById|RequestMenuWithBackground)\s*\(',source)
    prior=Path('/mnt/data/user/agent-state/the-traveler/manual-selection-20261008-v1/frozen-sources/planner_manual_selection.ws')
    if prior.exists():
        current=MANUAL.SOURCE.read_text().replace(', optional bridgeContext : string','')
        current=current.replace('    // Pure optional bridge fence. Empty default preserves every original caller.\n    if (reason == "" && bridgeContext != "" && !mapMenu.TravelerManualBridgeIntentMatches(token, bridgeContext)) reason = "intent_changed";\n','')
        assert current==prior.read_text(), 'Unexpected mutation/store behavior change beyond four optional pure fences'
    if '--mutations' in sys.argv:
        mutations={
          'matching cancel ignored':('TravelerManualBridgeRetire(requestId, context);\n        TravelerManualBridgeReceipt("cancelled"','TravelerManualBridgeReceipt("cancelled"'),
          'reuse nonce allowed':('requestId <= travelerManualBridgeLastRequest','requestId < travelerManualBridgeLastRequest'),
          'discard confirmation removed':('&& !discardInvalidated','&& false'),
          'metadata revision guard removed':('gui.TravelerManualSelectionGetRevision() != publishedRevision','false'),
          'context grammar bypassed':('if (StrLen(middle) < 1 || StrLen(middle) > 10 || StrMid(middle, 0, 1) == "0") return false;','if (StrLen(middle) < 1 || StrLen(middle) > 10) return false;'),
          'missing status fabricated':('flashRow.SetMemberFlashBool("nativeStatusKnown", result.rows[i].questMatches == 1 && result.rows[i].objectiveMatches == 1);','flashRow.SetMemberFlashBool("nativeStatusKnown", true);'),
          'old completion retires new intent':('if (requestId == travelerManualBridgeLastRequest && context == travelerManualBridgeContext)','if (true)'),
        }
        for name,(before,after) in mutations.items():
            assert before in source,name;m=run(source.replace(before,after));assert m.returncode!=0 and 'FAIL ' in (m.stdout+m.stderr) and 'SyntaxError' not in m.stderr,name
        store=MANUAL.SOURCE.read_text();fence='if (reason == "" && bridgeContext != "" && !mapMenu.TravelerManualBridgeIntentMatches(token, bridgeContext)) reason = "intent_changed";'
        assert store.count(fence)==4
        m=run(source,store.replace(fence,''));assert m.returncode!=0 and 'FAIL ' in (m.stdout+m.stderr) and 'SyntaxError' not in m.stderr,'commit fence removed'
        print(str(len(mutations)+1)+' behavioral mutations rejected')
    return 0
if __name__=='__main__':raise SystemExit(main())

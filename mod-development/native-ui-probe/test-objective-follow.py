#!/usr/bin/env python3
"""Execute actual new Follow WS + existing collector/resolver with native boundary mocks.
No native setter linkage, runtime UI/tracking or save durability proof.
"""
from pathlib import Path
import importlib.util,re,subprocess,tempfile,sys,hashlib
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_objective_follow.ws'
PROBE=ROOT.parent/'verification/probes/traveler_objective_follow_probe.ws'
spec=importlib.util.spec_from_file_location('follow_manual',ROOT/'test-manual-selection.py');M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
def transpile(source):
    # Native handle up/down-cast changes the result type, not the receiver.
    # Fixture menu objects already model the native CR4Menu interface.
    source=source.replace('(CR4Menu)menu.GetSubMenu()', 'menu.GetSubMenu()')
    source=source.replace('@wrapMethod(CR4MapMenu)','').replace('@addMethod(CR4Game)','').replace('TravelerPlannerCheckpointState','TravelerManualCheckpointFixture')
    source=re.sub(r':\s*CR4Game(?=[\s,)\{])','',source)
    return M.transpile(re.sub(r'\bthis\b','mapFixture',source))
FIXTURE=r'''
function TravelerManualCheckpointFixture(){return {success:false,loadSerial:0,revision:0};}
let protectionReason,storageGets,storageGetHook,safetyHook,safetyCalls,protectedProbeGame;
var travelerCheckpointProbeSessionToken=77,travelerTestClosePrepared=false,travelerTestLockOwned=true,travelerTestPauseOwned=true,travelerTestLockWorld,travelerTestPauseWorld;
let checkpointLoad,checkpointRevision,checkpointHook,trackHook,highlightHook,flashHook,highlighted,highlightAccepted,writeCalls,configureHook;
const followResetBase=reset;
GetMenuFlash=function(){return {GetMemberFlashFunction(name){return {InvokeSelfThreeArgs(...values){configureCalls.push({name,values});if(configureHook)configureHook();}};}};};
const followStorageBase=GetMenuFlashValueStorage;
GetMenuFlashValueStorage=function(){storageGets++;if(storageGetHook)storageGetHook();const s=followStorageBase();return {CreateTempFlashArray(){return s.CreateTempFlashArray();},CreateTempFlashObject(){if(flashHook){const h=flashHook;flashHook=null;h();}return s.CreateTempFlashObject();},SetFlashObject(k,v){s.SetFlashObject(k,v);}};};
const checkpointCurrent=(load,revision)=>checkpointLoad===load&&checkpointRevision===revision;
reset=function(){followResetBase();travelerFollowCatalogueRequest=travelerFollowCatalogueGeneration=travelerFollowLastRequest=travelerFollowGeneration=travelerFollowLoad=travelerFollowRevision=travelerFollowIntentCatalogueRequest=0;travelerFollowCatalogueContext=travelerFollowCatalogueOwner=travelerFollowContext=travelerFollowQuestId=travelerFollowObjectiveId=travelerFollowOwner=travelerFollowIntentCatalogueContext='';travelerFollowCatalogueReady=travelerFollowActive=travelerFollowExecuting=false;m_menuState='GlobalMap';m_configUICalled=true;protectionReason='';storageGets=0;storageGetHook=safetyHook=null;safetyCalls=0;travelerCheckpointProbeSessionToken=77;travelerTestClosePrepared=false;travelerTestLockOwned=travelerTestPauseOwned=true;travelerTestLockWorld=travelerTestPauseWorld=worldFixture;checkpointLoad=1;checkpointRevision=3;checkpointHook=trackHook=highlightHook=flashHook=configureHook=null;highlighted=null;highlightAccepted=true;writeCalls=[];theGame=Object.freeze({...theGame,TravelerPlannerCheckpointRead(){const before={success:true,loadSerial:checkpointLoad,revision:checkpointRevision};if(checkpointHook)checkpointHook();return before;},TravelerPlannerCheckpointCurrent:checkpointCurrent,TravelerCheckpointProbeSafety(token){safetyCalls++;if(safetyHook)safetyHook();return token===77?protectionReason:'session_token_mismatch';},TravelerObjectiveFollowProbeCurrent});protectedProbeGame=theGame;};
var m_menuState='GlobalMap',m_configUICalled=true;
nativeReads.SetTrackedQuest=function(q){writeCalls.push(['track',q]);tracked=q;if(trackHook)trackHook();};
nativeReads.SetHighlightedObjective=function(o){writeCalls.push(['highlight',o]);if(highlightAccepted)highlighted=o;if(highlightHook)highlightHook();return highlightAccepted;};
nativeReads.GetHighlightedObjective=()=>highlighted;
wrappedMethod=function(id,context){NativeCatalogueEvent(id,context);};
const followContext=()=>travelerJournalBrowserOwner+':g:'+travelerJournalBrowserGeneration+':follow';
const catalogueContext=()=>travelerJournalBrowserOwner+':e:1:g:'+travelerJournalBrowserGeneration+':catalogue';
function prepare(){const fixture=twoGoals();OnPlannerRequestJournalCatalogue(10,catalogueContext());return {...fixture,quest:questFixtures[0]};}
function beginFollow(id=11,q='q',o='a',cat=10,c=catalogueContext()){return TravelerObjectiveFollowBegin(id,'quest:'+q,'journal:'+o,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,cat,c);}
function requestFollow(id=11,load=1,revision=3){TravelerObjectiveFollowRun(id,followContext(),travelerJournalBrowserOwner,travelerJournalBrowserGeneration,load,revision);return publications.filter(x=>x.event==='map.planner.objective.follow').at(-1)?.data;}
const followLogs=()=>diagnostics.filter(x=>x.startsWith('TRAVELER_OBJECTIVE_FOLLOW|'));
'''
TESTS=r'''
test('actual catalogue then explicit handshake does not track until request',()=>{const {quest:q,a}=prepare();assert.equal(travelerFollowCatalogueReady,true);assert.equal(beginFollow(),true);assert.deepEqual(writeCalls,[]);assert.equal(configureCalls.at(-1).name,'ConfigureTravelerObjectiveFollow');assert.deepEqual(configureCalls.at(-1).values,[11,1,3]);const d=requestFollow();assert.equal(d.success,true);assert.equal(d.questId,'quest:q');assert.equal(d.objectiveId,'journal:a');assert.equal(d.catalogueRequestId,10);assert.equal(d.catalogueContext,catalogueContext());assert.equal(d.checkpointLoadSerial,1);assert.equal(d.checkpointRevision,3);assert.deepEqual(writeCalls,[['track',q],['highlight',a]]);assert.equal(tracked,q);assert.equal(highlighted,a);assert.equal(d.trackObserved,true);assert.equal(d.highlightObserved,true);assert.equal(travelerFollowActive,false);});
test('opaque native STORY and delimiter identities preserved exactly',()=>{const q="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476",o='東京😀\n|journal:step';catalogueQuest(q,[catalogueGoal(o)]);OnPlannerRequestJournalCatalogue(10,catalogueContext());assert.equal(beginFollow(11,q,o),true);const d=requestFollow();assert.equal(d.questId,'quest:'+q);assert.equal(d.objectiveId,'journal:'+o);assert.equal(d.success,true);assert.ok(followLogs().every(x=>!x.includes('STORY')&&!x.includes('東京')&&!/[\r\n]/.test(x)));});
test('foreign or absent catalogue intent cannot begin',()=>{twoGoals();assert.equal(beginFollow(),false);OnPlannerRequestJournalCatalogue(10,'native-probe:10');assert.equal(beginFollow(),false);OnPlannerRequestJournalCatalogue(11,catalogueContext());assert.equal(beginFollow(12,'q','a',10),false);assert.deepEqual(writeCalls,[]);});
test('catalogue wrapper always invokes original and does not label partial query complete',()=>{twoGoals();truncated=true;OnPlannerRequestJournalCatalogue(10,catalogueContext());assert.equal(publications.at(-1).data.complete,false);assert.equal(beginFollow(),true);assert.equal(requestFollow().success,false);assert.deepEqual(writeCalls,[]);});
test('catalogue epoch grammar and repeated older correlation rejected',()=>{prepare();OnPlannerRequestJournalCatalogue(9,catalogueContext());assert.equal(travelerFollowCatalogueRequest,10);for(const suffix of ['0','01','-1','x','12345678901']){const c=travelerJournalBrowserOwner+':e:'+suffix+':g:1:catalogue';OnPlannerRequestJournalCatalogue(12,c);assert.equal(travelerFollowCatalogueRequest,10);}assert.equal(beginFollow(11,'q','a',9),false);});
test('new catalogue or cancelled request invalidates intent without tracking',()=>{prepare();beginFollow();OnPlannerRequestJournalCatalogue(12,catalogueContext());assert.equal(requestFollow(),undefined);assert.deepEqual(writeCalls,[]);reset();prepare();beginFollow();OnPlannerCancelObjectiveFollow(11,followContext());assert.equal(requestFollow(),undefined);assert.equal(beginFollow(),false);assert.deepEqual(writeCalls,[]);});
test('foreign cancellation cannot retire newer nonce',()=>{prepare();beginFollow();beginFollow(12);OnPlannerCancelObjectiveFollow(11,followContext());OnPlannerCancelObjectiveFollow(12,'foreign');assert.equal(requestFollow(12).success,true);});
test('closed owner world GUI journal and noncurrent map reject setters',()=>{for(const invalidate of [()=>OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,1),()=>worldFixture={},()=>guiFixture={},()=>theGame={...theGame,GetJournalManager(){return {}; }},()=>guiFixture.GetRootMenu=()=>({GetSubMenu(){return null;}}),()=>m_menuState='LocalMap',()=>m_configUICalled=false]){reset();prepare();beginFollow();invalidate();assert.equal(requestFollow(),undefined);assert.deepEqual(writeCalls,[]);}});
test('native menu traversal has hard eight node bound',()=>{prepare();const chains=(n)=>{let m=mapFixture;for(let i=0;i<n;i++){const child=m;m={GetSubMenu(){return child;}};}return m;};guiFixture.GetRootMenu=()=>chains(7);assert.equal(beginFollow(),true);guiFixture.GetRootMenu=()=>chains(8);assert.equal(requestFollow(),undefined);assert.deepEqual(writeCalls,[]);});
test('older checkpoint and request CAS mismatch never tracks',()=>{for(const action of [()=>checkpointLoad++,()=>checkpointRevision++]){reset();prepare();beginFollow();action();assert.equal(requestFollow(),undefined);assert.deepEqual(writeCalls,[]);}reset();prepare();beginFollow();assert.equal(requestFollow(11,2),undefined);assert.deepEqual(writeCalls,[]);});
test('completed failed inactive or inactive parent never tracked',()=>{for(const s of [JS_Success,JS_Failed,JS_Inactive]){reset();const {a}=prepare();beginFollow();statuses.set(a,s);assert.equal(requestFollow().success,false);assert.deepEqual(writeCalls,[]);}reset();const {quest:q}=prepare();beginFollow();statuses.set(q,JS_Success);assert.equal(requestFollow().success,false);assert.deepEqual(writeCalls,[]);});
test('duplicate missing GUID mismatch parent mismatch and partial query fail closed',()=>{for(const mutate of [()=>catalogueQuest('other',[catalogueGoal('a')]),()=>entries.set('a',catalogueGoal('wrong')),()=>questFixtures[0].children[0].children[0].parent=catalogueQuest('foreign',[]),()=>questFixtures=[],()=>truncated=true]){reset();prepare();beginFollow();mutate();assert.equal(requestFollow().success,false);assert.deepEqual(writeCalls,[]);}});
test('late actual parent change after resolver cannot track',()=>{const {a}=prepare();beginFollow();let reads=0;const old=a.GetParentQuest;const foreign=catalogueQuest('foreign',[]);a.GetParentQuest=function(){return ++reads>=3?foreign:old.call(this);};assert.equal(requestFollow().success,false);assert.deepEqual(writeCalls,[]);});
test('enumeration clock expiration cannot mutate tracking',()=>{prepare();beginFollow();localClocks=[100,126];assert.equal(requestFollow().success,false);assert.deepEqual(writeCalls,[]);});
test('cancel during resolver prevents setters and callback',()=>{prepare();beginFollow();statusReadHook=()=>OnPlannerCancelObjectiveFollow(11,followContext());assert.equal(requestFollow(),undefined);assert.deepEqual(writeCalls,[]);});
test('cancel during first setter preserves truthful partial effect and no highlight',()=>{prepare();beginFollow();trackHook=()=>OnPlannerCancelObjectiveFollow(11,followContext());assert.equal(requestFollow(),undefined);assert.equal(writeCalls.length,1);assert.match(followLogs().at(-1),/track_submitted=true.*highlight_submitted=false.*track_observed=true/);});
test('same accepted request reentry cannot execute setters twice',()=>{prepare();beginFollow();trackHook=()=>{trackHook=null;requestFollow();};const d=requestFollow();assert.equal(d.success,true);assert.equal(writeCalls.length,2);});
test('Flash storage captured once before final fence',()=>{prepare();beginFollow();storageGets=0;storageGetHook=()=>{if(storageGets===2)worldFixture={};};const d=requestFollow();assert.equal(storageGets,1);assert.equal(d.success,true);});
test('world or checkpoint changes after track prevent highlighting and expose effect',()=>{for(const invalidate of [()=>worldFixture={},()=>checkpointRevision++]){reset();prepare();beginFollow();trackHook=invalidate;const d=requestFollow();assert.equal(writeCalls.length,1);if(d){assert.equal(d.success,false);assert.equal(d.trackSubmitted,true);assert.equal(d.highlightSubmitted,false);}assert.match(followLogs().find(x=>x.includes('effects_observed')),/reason=context_changed_after_track/);}});
test('highlight refusal is partial failure and never rolls back or retries',()=>{prepare();beginFollow();highlightAccepted=false;const d=requestFollow();assert.equal(d.success,false);assert.equal(d.trackSubmitted,true);assert.equal(d.trackObserved,true);assert.equal(d.highlightSubmitted,true);assert.equal(d.highlightAccepted,false);assert.equal(d.highlightObserved,false);assert.equal(d.reason,'highlight_not_accepted');requestFollow();assert.equal(writeCalls.length,2);});
test('already highlighted getter remains truthful when setter refuses',()=>{const {a}=prepare();beginFollow();highlighted=a;highlightAccepted=false;const d=requestFollow();assert.equal(d.success,false);assert.equal(d.highlightSubmitted,true);assert.equal(d.highlightAccepted,false);assert.equal(d.highlightObserved,true);assert.equal(d.reason,'highlight_not_accepted');assert.equal(writeCalls.length,2);});
test('cancel after highlight or during Flash construction suppresses stale callback',()=>{for(const hookName of ['highlight','flash']){reset();prepare();beginFollow();const cancel=()=>OnPlannerCancelObjectiveFollow(11,followContext());if(hookName==='highlight')highlightHook=cancel;else flashHook=cancel;assert.equal(requestFollow(),undefined);assert.equal(writeCalls.length,2);assert.match(followLogs().find(x=>x.includes('effects_observed')),/track_submitted=true.*highlight_submitted=true/);}});
test('new intent during checkpoint read cannot be overwritten by old continuation',()=>{prepare();checkpointHook=()=>{checkpointHook=null;checkpointLoad=2;beginFollow(12,'q','b');};assert.equal(beginFollow(),false);assert.equal(travelerFollowLastRequest,12);assert.equal(travelerFollowObjectiveId,'journal:b');assert.equal(requestFollow(12,2).success,true);});
test('newer intent during first setter remains current and old cannot publish',()=>{prepare();beginFollow();trackHook=()=>{trackHook=null;beginFollow(12,'q','b');};assert.equal(requestFollow(),undefined);assert.equal(writeCalls.length,1);assert.equal(travelerFollowActive,true);assert.equal(requestFollow(12).success,true);assert.equal(highlighted.tag,'b');});
test('diagnostics fixed bound structural only and no route save progress writes',()=>{prepare();beginFollow();requestFollow();assert.equal(followLogs().length,4);assert.ok(followLogs().every(x=>x.length<400&&!x.includes('quest:')&&!x.includes('journal:')));assert.equal(travelerManualSelectionPairs.length,0);assert.equal(statuses.get(highlighted),JS_Active);});
test('opt-in protected status only reads actual tracking and parent',()=>{prepare();beginFollow();requestFollow();const before=writeCalls.length;traveler_objective_follow_status(77,91);assert.match(diagnostics.at(-1),/STATUS.*request=91.*reason=\|tracked_present=true.*highlighted_present=true.*parent_matches=true.*read_only=true/);assert.equal(writeCalls.length,before);});
test('unsafe status rejects before tracking getters and never mutates',()=>{for(const reason of ['session_token_mismatch','test_session_unsafe','owned_protection_missing','close_armed']){reset();prepare();protectionReason=reason;calls=[];traveler_objective_follow_status(77,91);assert.match(diagnostics.at(-1),new RegExp('reason='+reason));assert.ok(!calls.includes('GetTrackedQuest'));assert.deepEqual(writeCalls,[]);}});
test('status last Safety boundary cannot replace GUI journal or world unnoticed',()=>{for(const mutate of [()=>guiFixture={},()=>theGame={...theGame,GetJournalManager(){return {};}},()=>worldFixture={}]){reset();prepare();safetyHook=()=>{if(safetyCalls===2)mutate();};traveler_objective_follow_status(77,91);assert.match(diagnostics.at(-1),/reason=(native_context_changed|session_changed)/);assert.deepEqual(writeCalls,[]);}});
test('status final native getter cannot drop protection or arm close unnoticed',()=>{for(const mutate of [()=>travelerTestClosePrepared=true,()=>travelerCheckpointProbeSessionToken=88,()=>travelerTestLockOwned=false]){reset();prepare();let n=0;const old=theGame;theGame=Object.freeze({...theGame,GetWorld(){if(++n===3)mutate();return worldFixture;}});protectedProbeGame=theGame;traveler_objective_follow_status(77,91);assert.match(diagnostics.at(-1),/reason=session_changed/);assert.deepEqual(writeCalls,[]);}});
if(failed)process.exit(1);console.log(passed+' actual objective Follow tests passed');
'''
def run(source):
    collector=M.NATIVE.CAT.transpile(M.NATIVE.CAT.SOURCE.read_text().replace('OnPlannerRequestJournalCatalogue','NativeCatalogueEvent'))
    program=M.PREAMBLE+M.NATIVE.transpile(M.NATIVE.OWNER_SOURCE.read_text())+M.NATIVE.transpile(M.NATIVE.SOURCE.read_text())+M.transpile(M.SOURCE.read_text())+M.transpile(M.PROBE.read_text())+collector+transpile(source)+transpile(PROBE.read_text().replace("theGame == this","theGame == protectedProbeGame"))+FIXTURE+TESTS
    with tempfile.TemporaryDirectory(prefix='traveler-follow-') as d:
        p=Path(d)/'test.cjs';p.write_text(program);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='')
    if r.returncode:return r.returncode
    if '--mutations' in sys.argv:
        changes={
          'same token allowed in flight':(' || travelerFollowExecuting ||',' ||'),
          'native storage reacquired after fence':('storage.SetFlashObject("map.planner.objective.follow", envelope);','GetMenuFlashValueStorage().SetFlashObject("map.planner.objective.follow", envelope);'),
          'cancel ignored':('travelerFollowActive = false;\n        TravelerObjectiveFollowReceipt("cancelled"','TravelerObjectiveFollowReceipt("cancelled"'),
          'old request reused':('requestId <= travelerFollowLastRequest','requestId < travelerFollowLastRequest'),
          'late parent identity bypassed':('parentQuest.guid != row.nativeQuest.guid','false'),
          'catalogue freshness skipped':('travelerFollowIntentCatalogueRequest == travelerFollowCatalogueRequest','true'),
          'checkpoint CAS skipped':('game.TravelerPlannerCheckpointCurrent(travelerFollowLoad, travelerFollowRevision)','true'),
          'failed highlight claimed success':('reason == "" && trackObserved && highlightAccepted && highlightObserved','trackObserved'),
          'old read overwrites new intent':('if (!TravelerObjectiveFollowIntent(requestId, context) || theGame != game) return false;',''),
        }
        for name,(before,after) in changes.items():
            assert before in source,name;m=run(source.replace(before,after));assert m.returncode and 'FAIL ' in m.stderr and 'SyntaxError' not in m.stderr,name
        print(str(len(changes))+' Follow mutations rejected')
    assert not re.search(r'\b(saved|SaveGame|LoadGame|SetFact|SetPosition|SetHighlightedQuest)\b',source)
    print('Source SHA256 '+hashlib.sha256(source.encode()).hexdigest());return 0
if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
"""Actual WS component/Flash bridge with only native handle/Flash boundaries mocked.
No annotation linkage, native compiler, runtime UI or disk durability claim.
"""
import hashlib,importlib.util,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_deferral_bridge.ws'
s=importlib.util.spec_from_file_location('deferral_bridge_base',ROOT/'test-deferred-checkpoint.py');D=importlib.util.module_from_spec(s);s.loader.exec_module(D)

def method(source,name):
 m=re.search(r'@addMethod\(CR4MapMenu\)\s*function '+name+r'\(',source);assert m
 start=source.index('{',m.end());end=start+1;depth=1
 while depth:depth+=(source[end]=='{')-(source[end]=='}');end+=1
 return source[m.start():end]

def transpile(source):
 source=re.sub(r'\bthis\b','mapFixture',source).replace('(CR4Menu)menu.GetSubMenu()','menu.GetSubMenu()')
 return re.sub(r':\s*CR4Player(?=[\s,)\{])','',D.C.transpile(source))

def program(source,component=None):
 follow=(ROOT/'source/planner_objective_follow.ws').read_text()
 declarations=follow[:follow.index('@addMethod(CR4MapMenu)')]
 return D.program(component or D.SOURCE.read_text())+transpile(declarations+method(follow,'TravelerObjectiveFollowMapCurrent'))+transpile(source)+FIXTURE

FIXTURE=r'''
var m_menuState='GlobalMap',m_configUICalled=true;
let bridgeBuildHook,bridgePublishHook,bridgeStorageHook;
function TravelerPlannerRegionRead(){return {success:false};}
const bridgeResetBase=reset,bridgeStorageBase=GetMenuFlashValueStorage;
GetMenuFlashValueStorage=function(){if(bridgeStorageHook){const h=bridgeStorageHook;bridgeStorageHook=null;h();}const s=bridgeStorageBase();return {CreateTempFlashArray(){return s.CreateTempFlashArray();},CreateTempFlashObject(){if(bridgeBuildHook){const h=bridgeBuildHook;bridgeBuildHook=null;h();}return s.CreateTempFlashObject();},SetFlashObject(k,v){s.SetFlashObject(k,v);if(bridgePublishHook){const h=bridgePublishHook;bridgePublishHook=null;h();}}};};
reset=function(){bridgeResetBase();travelerDeferralBridgeLast=travelerDeferralBridgeGeneration=travelerDeferralBridgeCatalogue=travelerDeferralBridgeRead=travelerDeferralBridgeLoad=travelerDeferralBridgeRevision=travelerDeferralBridgeComponent=travelerDeferralBridgeReadGeneration=travelerDeferralBridgeReadCatalogue=0;
 travelerDeferralBridgeActive=travelerDeferralBridgeReadReady=false;travelerDeferralBridgeContext=travelerDeferralBridgeOwner=travelerDeferralBridgeCatalogueContext=travelerDeferralBridgeReadOwner=travelerDeferralBridgeReadCatalogueContext='';
 travelerFollowCatalogueRequest=travelerFollowCatalogueGeneration=0;travelerFollowCatalogueContext=travelerFollowCatalogueOwner='';travelerFollowCatalogueReady=false;m_menuState='GlobalMap';m_configUICalled=true;bridgeBuildHook=bridgePublishHook=bridgeStorageHook=null;
 Object.assign(mapFixture,{TravelerObjectiveFollowMapCurrent,TravelerDeferralBridgeIntent,TravelerDeferralBridgeNativeCurrent,TravelerDeferralBridgeReserve,TravelerDeferralBridgeReceipt,TravelerDeferralBridgePublish});
 gameFixture.TravelerPlannerRegionRead=TravelerPlannerRegionRead;
};
const dfContext=()=>travelerJournalBrowserOwner+':g:'+travelerJournalBrowserGeneration+':deferrals';
function catalogueBinding(id=10){travelerFollowCatalogueRequest=id;travelerFollowCatalogueOwner=travelerJournalBrowserOwner;travelerFollowCatalogueGeneration=travelerJournalBrowserGeneration;travelerFollowCatalogueContext=travelerJournalBrowserOwner+':e:1:g:'+travelerJournalBrowserGeneration+':catalogue';travelerFollowCatalogueReady=true;}
function setup(){twoGoals();loadStart(false);catalogueBinding();}
function dfLatest(){return publications.filter(x=>x.event==='map.planner.deferrals').at(-1)?.data;}
function dfRead(id=201){OnPlannerReadDeferrals(id,dfContext(),travelerJournalBrowserOwner,travelerJournalBrowserGeneration,travelerFollowCatalogueRequest,travelerFollowCatalogueContext);return dfLatest();}
function dfApply(action='manual',q='quest:q',o='journal:a',id=202,read=travelerDeferralBridgeRead,load=travelerDeferralBridgeLoad,rev=travelerDeferralBridgeRevision,defrev=travelerDeferralBridgeComponent){OnPlannerApplyDeferral(id,dfContext(),travelerJournalBrowserOwner,travelerJournalBrowserGeneration,read,load,rev,defrev,q,o,action);return dfLatest();}
function dfCancel(id=travelerDeferralBridgeLast){OnPlannerCancelDeferralRequest(id,dfContext());}
'''
TESTS=r'''
test('read typed empty metadata without initialization/order/progress mutation',()=>{setup();const before=savedFields(),d=dfRead();assert.equal(d.success,true);assert.equal(d.kind,'read');assert.equal(d.applied,false);assert.equal(d.loadSerial,travelerPlannerCheckpointLoadSerial);assert.equal(d.checkpointRevision,0);assert.equal(d.deferralRevision,0);assert.equal(d.playerLevel,10);assert.equal(d.levelSource,'native_player_level');assert.equal(d.regionProducerVerified,false);assert.equal(d.canNavigate,false);assert.deepEqual(d.records,[]);assert.deepEqual(savedFields(),before);});
test('manual apply echoes exact intent and preserves order/history/progress',()=>{setup();begin();add();add('q','b');const before=members(),status=statuses.get(entries.get('a'));dfRead();const old=travelerPlannerCheckpointRevision,d=dfApply();assert.equal(d.success,true);assert.equal(d.applied,true);assert.equal(d.context,dfContext());assert.equal(d.action,'manual');assert.equal(d.questId,'quest:q');assert.equal(d.objectiveId,'journal:a');assert.equal(d.records[0].condition,'manual');assert.equal(d.checkpointRevision,old+1);assert.equal(d.deferralRevision,1);assert.deepEqual(members(),before);assert.equal(statuses.get(entries.get('a')),status);assert.ok(!calls.includes('SetTrackedQuest'));});
test('explicit next-level captures live native level, read never reconciles saved fields',()=>{setup();dfRead();dfApply('next_level');assert.equal(dfLatest().records[0].level,10);currentLevel=11;const before=savedFields();const d=dfRead(203);assert.equal(d.playerLevel,11);assert.equal(d.records[0].level,10);assert.deepEqual(savedFields(),before);});
test('manual restore removes only exact rule with fresh read authority',()=>{setup();dfRead();dfApply();dfRead(203);dfApply('manual','quest:q','journal:b',204);dfRead(205);const d=dfApply('restore','quest:q','journal:a',206);assert.equal(d.success,true);assert.deepEqual(d.records.map(x=>x.objectiveId),['journal:b']);assert.equal(statuses.get(entries.get('a')),JS_Active);});
test('explicit resume requires actual higher level and empty pair',()=>{setup();dfRead();dfApply('next_level');dfRead(203);let d=dfApply('resume_levels','','',204);assert.equal(d.success,false);assert.equal(d.reason,'no_return_condition_met');currentLevel=11;dfRead(205);d=dfApply('resume_levels','','',206);assert.equal(d.success,true);assert.deepEqual(d.records,[]);});
test('read replay foreign catalogue context and stale owner cannot publish',()=>{setup();dfRead();const n=publications.length;dfRead();assert.equal(publications.length,n);OnPlannerReadDeferrals(202,dfContext(),travelerJournalBrowserOwner,travelerJournalBrowserGeneration,99,travelerFollowCatalogueContext);assert.equal(publications.length,n);OnPlannerReadDeferrals(203,'spoof',travelerJournalBrowserOwner,travelerJournalBrowserGeneration,10,travelerFollowCatalogueContext);assert.equal(publications.length,n);});
test('reopened owner/catalogue cannot reuse old read authority',()=>{for(const kind of ['generation','catalogue']){reset();setup();dfRead();const before=savedFields(),n=publications.length;if(kind==='generation'){travelerJournalBrowserGeneration++;catalogueBinding();}else catalogueBinding(11);const d=dfApply();if(d.requestId===202){assert.equal(d.success,false);assert.equal(d.reason,'read_snapshot_mismatch');}else assert.equal(publications.length,n);assert.deepEqual(savedFields(),before);}});
test('stale checkpoint/load/deferral read CAS consumes authority without mutation',()=>{for(const alter of ['load','revision','component']){reset();setup();dfRead();const before=savedFields();const args=[202,201,travelerDeferralBridgeLoad,travelerDeferralBridgeRevision,travelerDeferralBridgeComponent];args[{load:2,revision:3,component:4}[alter]]++;const d=dfApply('manual','quest:q','journal:a',...args);assert.equal(d.success,false);assert.equal(d.reason,'read_snapshot_mismatch');assert.deepEqual(savedFields(),before);assert.equal(travelerDeferralBridgeReadReady,false);}});
test('foreign read nonce cannot borrow current authority',()=>{setup();dfRead();const before=savedFields();const d=dfApply('manual','quest:q','journal:a',202,999);assert.equal(d.reason,'read_snapshot_mismatch');assert.equal(d.success,false);assert.deepEqual(savedFields(),before);});
test('cancel draft or unknown action has no native mutation',()=>{for(const action of ['cancel','next_region_visit','visit','complete']){reset();setup();dfRead();if(action==='cancel')dfCancel();const before=savedFields();const d=dfApply(action);assert.equal(d.success,false);assert.deepEqual(d.records,[]);assert.deepEqual(savedFields(),before);}});
test('malformed oversized identities/actions never enter Flash failure payload',()=>{for(const values of [['manual','quest:q','journal:'+('x'.repeat(1025))],['manual','quest:'+('x'.repeat(1025)),'journal:a'],['x'.repeat(100000),'quest:q','journal:a'],['resume_levels','quest:q','journal:a']]){reset();setup();dfRead();const before=savedFields(),n=publications.length;dfApply(...values);assert.deepEqual(savedFields(),before);assert.equal(publications.length,n);assert.equal(travelerDeferralBridgeReadReady,false);assert.equal(travelerDeferralBridgeActive,false);assert.match(diagnostics.at(-1),/invalid_identity_or_action_bound/);}});
test('completed unavailable conditional and wrong parent cannot defer',()=>{for(const kind of ['completed','conditional','parent']){reset();setup();dfRead();if(kind==='completed')statuses.set(entries.get('a'),JS_Success);if(kind==='conditional')entries.get('a').IsMutuallyExclusive=()=>true;const before=savedFields();const d=dfApply('manual',kind==='parent'?'quest:foreign':'quest:q');assert.equal(d.success,false);assert.deepEqual(savedFields(),before);}});
test('cancel during component Begin getter prevents commit before token allocation',()=>{setup();dfRead();const before=savedFields();const native=mapFixture.TravelerManualSelectionBrowserCurrent;let once=true;mapFixture.TravelerManualSelectionBrowserCurrent=function(...a){if(once){once=false;dfCancel(202);}return native(...a);};dfApply();assert.deepEqual(savedFields(),before);assert.equal(travelerDeferralBridgeActive,false);});
test('newer read during component Begin prevents unallocated older token from committing',()=>{setup();dfRead();const before=savedFields(),native=mapFixture.TravelerManualSelectionBrowserCurrent;let once=true;mapFixture.TravelerManualSelectionBrowserCurrent=function(...a){if(once){once=false;dfRead(203);}return native(...a);};dfApply();assert.deepEqual(savedFields(),before);assert.equal(dfLatest().requestId,203);assert.equal(travelerDeferralBridgeReadReady,true);});
test('newer read during native level read wins and blocks older saved commit',()=>{setup();dfRead();const before=savedFields();levelHook=()=>{levelHook=null;dfRead(203);};dfApply();assert.deepEqual(savedFields(),before);assert.equal(travelerDeferralBridgeLast,203);assert.equal(dfLatest().requestId,203);assert.equal(travelerDeferralBridgeReadReady,true);});
test('foreign cancel does not retire current draft',()=>{setup();dfRead();OnPlannerCancelDeferralRequest(200,dfContext());assert.equal(dfApply().success,true);});
test('reentry during native reserve preserves newer request authority',()=>{setup();guiReadHook=()=>{guiReadHook=null;dfRead(202);};dfRead();assert.equal(travelerDeferralBridgeLast,202);assert.equal(dfLatest().requestId,202);});
test('cancel or world replacement during Flash construction drops stale callback',()=>{for(const mutate of [()=>dfCancel(),()=>worldFixture={}]){reset();setup();bridgeBuildHook=mutate;dfRead();assert.equal(publications.length,0);assert.equal(travelerDeferralBridgeReadReady,false);}});
test('storage getter context replacement cannot publish old data',()=>{setup();bridgeStorageHook=()=>worldFixture={};dfRead();assert.equal(publications.length,0);});
test('live level changes while serializing cannot authorize stale next-level baseline',()=>{setup();bridgeBuildHook=()=>currentLevel++;dfRead();assert.equal(publications.length,0);assert.equal(travelerDeferralBridgeReadReady,false);});
test('cancel at final level getter cannot publish after native ownership check',()=>{setup();let n=0;levelHook=()=>{if(++n===2){levelHook=null;dfCancel(201);}};dfRead();assert.equal(publications.length,0);assert.equal(travelerDeferralBridgeReadReady,false);});
test('last native level getter cannot replace world or GUI before complete snapshot',()=>{for(const mutate of [()=>worldFixture={},()=>guiFixture={}]){reset();setup();let n=0;levelHook=()=>{if(++n===2){levelHook=null;mutate();}};dfRead();assert.equal(publications.length,0);assert.equal(travelerDeferralBridgeReadReady,false);}});
test('synchronous read callback can apply without recursive retirement',()=>{setup();bridgePublishHook=()=>dfApply();dfRead();assert.equal(dfLatest().kind,'apply');assert.equal(dfLatest().success,true);assert.equal(travelerDeferralBridgeLast,202);assert.equal(travelerDeferralBridgeActive,false);assert.equal(snapshot().records.length,1);});
test('opaque identities/punctuation survive typed Flash without split/sanitize',()=>{const q="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476",o='目标|quote"\n😀';catalogueQuest(q,[catalogueGoal(o)]);loadStart(false);catalogueBinding();dfRead();const d=dfApply('manual','quest:'+q,'journal:'+o);assert.equal(d.success,true);assert.equal(d.records[0].objectiveId,'journal:'+o);assert.equal(d.records[0].questId,'quest:'+q);});
test('bound structural receipts exclude tags/prose and no durable proof claim',()=>{setup();dfRead();dfApply();const logs=diagnostics.filter(x=>x.startsWith('TRAVELER_DEFERRAL_UI|'));assert.ok(logs.length<=3);assert.ok(logs.every(x=>x.length<400&&!x.includes('quest:')&&!x.includes('journal:')));assert.ok(logs.every(x=>x.includes('disk_durability=unverified')));});
if(failed)process.exit(1);console.log(passed+' actual deferral Flash bridge cases passed');
'''

def run(source,component=None):
 with tempfile.TemporaryDirectory(prefix='traveler-deferral-bridge-')as d:
  path=Path(d)/'test.cjs';path.write_text(program(source,component)+TESTS);return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=30)
def main():
 source=SOURCE.read_text();result=run(source);print(result.stdout,end='');print(result.stderr,end='');assert result.returncode==0
 if '--mutations'in sys.argv:
  changes=[('draft CAS omitted','readRequestId != travelerDeferralBridgeRead','false'),('catalogue authority omitted','catalogueRequestId != travelerFollowCatalogueRequest','false'),('cancellation ignored','travelerDeferralBridgeActive = false; travelerDeferralBridgeReadReady = false;',''),('fresh level omitted','if (player.GetLevel() != level) return;',''),('post-level native context omitted','if (!TravelerDeferralBridgeNativeCurrent(requestId, context, game)) return;\n    // No native getter follows','// No native getter follows'),('context grammar omitted','context != owner + ":g:" + generation + ":deferrals"','false')]
  for label,before,after in changes:
   assert before in source,label;changed=source.replace(before,after,1)
   if label=='catalogue authority omitted':changed=changed.replace('travelerDeferralBridgeCatalogue == travelerFollowCatalogueRequest','true')
   r=run(changed);assert r.returncode and 'FAIL 'in(r.stdout+r.stderr)and'SyntaxError'not in r.stderr,label;print('PASS mutation detects',label)
  component=D.SOURCE.read_text();needle='if (reason == "" && bridgeContext != "" && !mapMenu.TravelerDeferralBridgeIntent(token, bridgeContext)) reason = "context_changed";';assert needle in component;r=run(source,component.replace(needle,''));assert r.returncode and 'FAIL 'in(r.stdout+r.stderr),'commit context fence';print('PASS mutation detects commit context fence')
 print('Source SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest())
if __name__=='__main__':main()

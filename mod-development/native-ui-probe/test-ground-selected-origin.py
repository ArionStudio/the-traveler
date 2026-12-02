#!/usr/bin/env python3
"""Actual native checkpoint/deferral/journal/search/game role, native IO mocked."""
import argparse,hashlib,importlib.util,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R=load('selected_recompute',ROOT/'test-ground-recompute.py');B=R.B;G=R.G
C=load('selected_checkpoint',ROOT/'test-checkpoint-state.py')
D=load('selected_deferred',ROOT/'test-deferred-checkpoint.py')
COMPOSE=load('selected_compose',ROOT/'compose-ground-selected-origin.py')
SOURCE=COMPOSE.CANDIDATE/'planner_ground_selected_origin.ws'
def transpile(source):
 replacements=[]
 for match in re.finditer(r'@(add|wrap)Method\((CR4Game|CR4MapMenu)\)\s*(?:event|function)\s+(\w+)\(',source):
  start=source.index('{',match.end());end=start+1;depth=1
  while depth:depth+=(source[end]=='{')-(source[end]=='}');end+=1
  body=source[start:end].replace('this','guidanceGame'if match[2]=='CR4Game'else'mapFixture')
  if match[1]=='wrap':body=body.replace('wrappedMethod(',f'selectedBase_{match[3]}(')
  replacements.append((start,end,body))
 for a,b,body in reversed(replacements):source=source[:a]+body+source[b:]
 for name in ['TravelerGroundGuidanceClear','TravelerGroundGuidanceAccept','TravelerGroundGuidanceRead','OnPlannerBeginGroundRoute','OnPlannerCancelGroundRoute','OnPlannerBeginRoutePolicy']:
  source=source.replace('function '+name+'(','function Selected_'+name+'(')
 source=re.sub(r'@(?:add|wrap)Method\((CR4Game|CR4MapMenu)\)','',source)
 source=re.sub(r'@addField\((CR4Game|CR4MapMenu)\)\s*private var [^;]+;','',source)
 source=source.replace('TravelerGroundGuidance','TravelerObjectiveEndpointGroundGuidance').replace('TravelerObjectiveEndpointGroundGuidanceIntent','TravelerGroundGuidanceIntent').replace('TravelerObjectiveEndpointGroundGuidanceNextContentIntent','TravelerGroundGuidanceNextContentIntent').replace('TravelerObjectiveEndpointGroundGuidanceClear','TravelerGroundGuidanceClear').replace('TravelerObjectiveEndpointGroundGuidanceAccept','TravelerGroundGuidanceAccept').replace('TravelerObjectiveEndpointGroundGuidanceRead','TravelerGroundGuidanceRead')
 source=source.replace('TravelerGroundSelectedOrigin','TravelerObjectiveEndpointGroundSelectedOrigin')
 source=source.replace('(CR4Player)thePlayer','thePlayer')
 source=source.replace('pairs.PushBack(pair);','pairs.PushBack({...pair});')
 source=source.replace('candidate = travelerGroundSelectedOrigin;', 'candidate = {...travelerGroundSelectedOrigin};').replace('candidate = travelerGroundSelectedMark,travelerGroundSelectedReading;', 'candidate = {...travelerGroundSelectedMark};')
 source=source.replace('travelerGroundSelectedOrigin = candidate;', 'travelerGroundSelectedOrigin = {...candidate};').replace('travelerGroundSelectedMark = candidate;', 'travelerGroundSelectedMark = {...candidate};')
 # Native instance dispatch, not substituted control flow.
 game_names='TravelerGroundSelectedFirst|TravelerGroundSelectedReadFinish|TravelerPlannerCheckpointCurrent|TravelerPlannerCheckpointRead|TravelerPlannerReadDeferrals|TravelerGroundGuidanceIntent|TravelerGroundGuidanceNextContentIntent|GetJournalManager|GetCommonMapManager|GetWorld'
 map_names='TravelerGroundIntent|TravelerGroundSelectedMarkIntent|TravelerObjectiveFollowMapCurrent'
 source=re.sub(r'(?<![\w.])('+game_names+r')\(',r'guidanceGame.\1(',source)
 source=re.sub(r'(?<![\w.])('+map_names+r')\(',r'mapFixture.\1(',source)
 source=re.sub(r'function (guidanceGame|mapFixture)\.', 'function ',source)
 source=source.replace('GetLocalTimeAsMilliseconds()', 'guidanceGame.GetLocalTimeAsMilliseconds()')
 text=B.E.transpile(source)
 text=re.sub(r':\s*(?:CR4Player|CGameplayEntity|TravelerPlanner\w+|TravelerGroundSearch|CR4MapMenu)(?=[\s,)\{])','',text)
 return text.replace('empty = null;', 'empty = TravelerObjectiveEndpointGroundGuidance();')
CP_FIXTURE=r'''
const FlashArgBool=x=>x;
let gameFixture,ngplus=false,selectedLevel,selectedLevelHook;
function wsValue(v){if(v instanceof WSArray)return new WSArray(...v.map(wsValue));if(v&&v.constructor===Object)return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,wsValue(x)]));return v;}
let travelerGroundSelectedOrigin,travelerGroundSelectedEpoch,travelerGroundSelectedMarkRequest,travelerGroundSelectedMarkActive,travelerGroundSelectedMarkPreparing,travelerGroundSelectedPolicyRequest,travelerGroundSelectedPolicyOnly,travelerGroundSelectedMark,travelerGroundSelectedReading;
const selectedBase_TravelerGroundGuidanceRead=RecomputeRead,selectedBase_TravelerGroundGuidanceAccept=RecomputeAccept,selectedBase_TravelerGroundGuidanceClear=RecomputeClear;
const selectedBase_OnPlannerBeginGroundRoute=OnPlannerBeginGroundRoute,selectedBase_OnPlannerCancelGroundRoute=OnPlannerCancelGroundRoute;
const roleReset=reset;reset=function(){roleReset();gameFixture=guidanceGame;selectedLevel=10;selectedLevelHook=null;thePlayer.GetLevel=()=>{if(selectedLevelHook)selectedLevelHook();return selectedLevel;};thePlayer.IsAlive=()=>alive;
 travelerPlannerCheckpointSchema=1;travelerPlannerCheckpointRevision=1;travelerPlannerCheckpointLoadSerial=1;travelerPlannerCheckpointReady=true;travelerPlannerCheckpointModeBoundary=false;travelerPlannerCheckpointManualInitialized=true;travelerPlannerCheckpointRunKey=travelerPlannerCheckpointBranchKey='';travelerPlannerCheckpointStops=new WSArray();travelerPlannerCheckpointPreferences=traveler_planner_run_preferences_default();travelerPlannerCheckpointNewGamePlus=false;
 travelerPlannerDeferredSchema=travelerPlannerDeferredRevision=0;travelerPlannerDeferredRecords=new WSArray();travelerPlannerDeferredVisits=new WSArray();
 travelerGroundSelectedOrigin=TravelerObjectiveEndpointGroundSelectedOrigin();travelerGroundSelectedMark=TravelerObjectiveEndpointGroundSelectedOrigin();travelerGroundSelectedEpoch=travelerGroundSelectedMarkRequest=travelerGroundSelectedPolicyRequest=travelerRoutePolicyLastRequest=0;travelerGroundSelectedMarkActive=travelerGroundSelectedMarkPreparing=travelerGroundSelectedPolicyOnly=travelerGroundSelectedReading=false;travelerRoutePolicyRequestActive=false;travelerRoutePolicyRequestContext='';
 GetMenuFlash=()=>({GetMemberFlashFunction(name){return {InvokeSelfFourArgs(...args){configureCalls.push({name,args});},InvokeSelfThreeArgs(seed,owner,generation){configureCalls.push({seed,owner,generation});}};}});
 Object.assign(guidanceGame,{TravelerPlannerCheckpointCurrent,TravelerPlannerCheckpointRead,TravelerPlannerCheckpointValidate,TravelerPlannerDeferredValidate,TravelerPlannerReadDeferrals,TravelerGroundSelectedFirst,TravelerGroundSelectedReadFinish,TravelerGroundSelectedVersions,TravelerGroundSelectedArm,TravelerGroundGuidanceNextContentIntent,TravelerGroundGuidanceRead:Selected_TravelerGroundGuidanceRead,TravelerGroundGuidanceAccept:Selected_TravelerGroundGuidanceAccept,TravelerGroundGuidanceClear:Selected_TravelerGroundGuidanceClear});
 Object.assign(mapFixture,{TravelerGroundSelectedMarkIntent,TravelerObjectiveFollowMapCurrent});
};
function roleSetup(stops=['o']){setupGround();const q=entries.get('q');for(const name of stops)if(!entries.has(name)){const o=catalogueGoal(name);o.parent=q;q.children[0].children.push(o);}travelerPlannerCheckpointStops=new WSArray(...stops.map(id=>({questId:'quest:q',objectiveId:'journal:'+id})));Selected_OnPlannerBeginRoutePolicy(20,true,travelerJournalBrowserOwner,travelerJournalBrowserGeneration);}
function roleMark(id=21,objective='o',index=0){return OnPlannerMarkSelectedGroundOrigin(id,'quest:q','journal:'+objective,index,20,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,10,travelerFollowCatalogueContext,1,travelerPlannerCheckpointRevision,travelerPlannerDeferredRevision);}
function roleBegin(id=21,objective='o'){return Selected_OnPlannerBeginGroundRoute(id,gc(),'quest:q','journal:'+objective,'native-pin',travelerJournalBrowserOwner,travelerJournalBrowserGeneration,10,travelerFollowCatalogueContext,1,travelerPlannerCheckpointRevision);}
function roleAccept(){roleMark();assert.equal(travelerGroundSelectedMarkActive,true);roleBegin();assert.equal(finishRole().complete,true);return travelerGroundGuidance.serial;}
function finishRole(token=21){for(let n=0;n<256&&travelerGroundActive;n++)OnPlannerStepGroundRoute(token,gc(),travelerGroundSequence+1);return groundPublished().at(-1)?.data;}
function readRole(){return guidanceGame.TravelerGroundGuidanceRead();}
function rule(id,condition='manual',level=10){travelerPlannerDeferredSchema=1;travelerPlannerDeferredRevision=1;travelerPlannerDeferredRecords=new WSArray({questId:'quest:q',objectiveId:'journal:'+id,condition,level,regionId:'',visitSerial:0});}
'''
TESTS=r'''
test('actual ordered checkpoint -> native journal -> complete geometry has Selected next role',()=>{roleSetup();const serial=roleAccept();const d=readRole();assert.equal(d.active,true);assert.equal(d.nextContentVerified,true);assert.equal(guidanceGame.TravelerGroundGuidanceNextContentIntent(serial),true);assert.equal(d.scope,'verified_local_corridor');assert.ok(!calls.includes('SetTrackedQuest'));});
test('Known Details complete geometry has no Selected next role',()=>{roleSetup();roleBegin();finishRole();const d=readRole();assert.equal(d.active,true);assert.equal(d.nextContentVerified,false);assert.equal(guidanceGame.TravelerGroundGuidanceNextContentIntent(d.serial),false);});
test('exact saved order and ordinal prevent choosing later nearest pinned activity',()=>{roleSetup(['a','o']);roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,false);reset();roleSetup();roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,false);});
test('native completed/unavailable earlier selected activity is skipped without order writes',()=>{for(const status of [JS_Success,JS_Inactive]){reset();roleSetup(['a','o']);statuses.set(entries.get('a'),status);roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,true);assert.deepEqual(travelerPlannerCheckpointStops.map(x=>x.objectiveId),new WSArray('journal:a','journal:o'));}});
test('actual saved manual and reached-level rules distinguish first remaining pair',()=>{for(const condition of ['manual','next_level']){reset();roleSetup(['a','o']);rule('a',condition);roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,true);reset();roleSetup(['a','o']);rule('a',condition);selectedLevel=11;roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,condition==='manual');}});
test('choice is a barrier even when its activity is deferred',()=>{roleSetup(['a','o']);rule('a');entries.get('a').IsMutuallyExclusive=()=>true;roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,false);});
test('saved corrupt/duplicate/foreign catalogue/policy/version cannot declare role',()=>{for(const change of [()=>travelerPlannerCheckpointSchema=2,()=>travelerPlannerCheckpointStops.PushBack({...travelerPlannerCheckpointStops[0]}),()=>travelerPlannerCheckpointManualInitialized=false,()=>travelerFollowCatalogueContext+='stale',()=>travelerRoutePolicyLastRequest++,()=>travelerGroundSelectedPolicyOnly=false,()=>travelerPlannerDeferredRevision=2]){reset();roleSetup();const context=travelerFollowCatalogueContext;change();OnPlannerMarkSelectedGroundOrigin(21,'quest:q','journal:o',0,20,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,10,context,1,1,0);assert.equal(travelerGroundSelectedMarkActive,false);}});
test('Map close leaves fresh gameplay next role; saved reorder/load/defer invalidates it',()=>{for(const change of [()=>travelerPlannerCheckpointRevision++,()=>travelerPlannerCheckpointLoadSerial++,()=>rule('o')]){reset();roleSetup();roleAccept();travelerJournalBrowserActive=false;travelerFollowCatalogueReady=false;assert.equal(readRole().nextContentVerified,true);change();assert.equal(readRole().nextContentVerified,false);assert.equal(guidanceGame.TravelerGroundGuidanceNextContentIntent(travelerGroundGuidance.serial),false);}});
test('completion and live choice changes revoke next role',()=>{for(const change of [()=>statuses.set(entries.get('o'),JS_Success),()=>entries.get('o').IsMutuallyExclusive=()=>true]){reset();roleSetup();roleAccept();change();assert.equal(readRole().nextContentVerified,false);}});
test('newer Mark during native level read wins and old candidate cannot arm',()=>{roleSetup();selectedLevelHook=()=>{selectedLevelHook=null;roleMark(22);};roleMark(21);assert.equal(travelerGroundSelectedMarkRequest,22);assert.equal(travelerGroundSelectedMark.requestId,22);roleBegin(21);assert.equal(travelerGroundSelectedOrigin.active,false);});
test('cancel during arm native level read vetoes declaration but preserves geometry scope',()=>{roleSetup();roleMark();selectedLevelHook=()=>{selectedLevelHook=null;Selected_OnPlannerCancelGroundRoute(21,gc());};roleBegin();assert.equal(travelerGroundSelectedOrigin.active,false);});
test('new Known route clears old Selected role before geometry computation',()=>{roleSetup();roleAccept();Selected_OnPlannerBeginGroundRoute(22,gc(),'quest:q','journal:o','native-pin',travelerJournalBrowserOwner,travelerJournalBrowserGeneration,10,travelerFollowCatalogueContext,1,1);assert.equal(travelerGroundSelectedOrigin.active,false);});
test('last actor getter cannot falsely retain old world or earlier completed status',()=>{for(const changed of ['world','status']){reset();roleSetup(['a','o']);statuses.set(entries.get('a'),JS_Success);thePlayer.IsAlive=()=>{if(changed==='world')worldFixture={};else statuses.set(entries.get('a'),JS_Active);return true;};roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,false);}});
test('newer native Known policy after Mark cannot arm the older selected declaration',()=>{roleSetup();roleMark();Selected_OnPlannerBeginRoutePolicy(22,false,travelerJournalBrowserOwner,travelerJournalBrowserGeneration);roleBegin();assert.equal(travelerGroundSelectedOrigin.active,false);});
test('actual streamed gameplay recompute retains fresh Selected origin after Map close',()=>{roleSetup();const old=roleAccept();travelerJournalBrowserActive=false;travelerFollowCatalogueReady=false;pos.Y=2;const d=renewed(old);assert.equal(d.active,true);assert.ok(d.serial>old);assert.equal(d.nextContentVerified,true);assert.equal(guidanceGame.TravelerGroundGuidanceNextContentIntent(d.serial),true);assert.deepEqual(d.origin,pos);});
test('recorded return keeps the earlier unfinished stop ahead of a later candidate',()=>{roleSetup(['a','o']);rule('a','next_region_visit');travelerPlannerDeferredRecords[0].regionId='region:known';travelerPlannerDeferredRecords[0].visitSerial=1;travelerPlannerDeferredVisits=new WSArray({regionId:'region:known',visitSerial:2});roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,false);});
test('live revived earlier selected stop revokes role without changing order or route geometry',()=>{roleSetup(['a','o']);statuses.set(entries.get('a'),JS_Success);roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,true);roleBegin();assert.equal(finishRole().complete,true);assert.equal(readRole().nextContentVerified,true);statuses.set(entries.get('a'),JS_Active);const d=readRole();assert.equal(d.active,true);assert.equal(d.nextContentVerified,false);assert.deepEqual(travelerPlannerCheckpointStops.map(x=>x.objectiveId),new WSArray('journal:a','journal:o'));});
test('policy replay cannot change Selected role authorization',()=>{roleSetup();Selected_OnPlannerBeginRoutePolicy(20,false,travelerJournalBrowserOwner,travelerJournalBrowserGeneration);assert.equal(travelerGroundSelectedPolicyOnly,true);roleMark();assert.equal(travelerGroundSelectedMarkActive,true);});
test('late clock context replacement cannot certify first Selected activity',()=>{roleSetup();roleMark();const candidate={...travelerGroundSelectedMark},originalClock=guidanceGame.GetLocalTimeAsMilliseconds;let clocks=0;guidanceGame.GetLocalTimeAsMilliseconds=()=>{clocks++;return originalClock.call(guidanceGame);};assert.equal(guidanceGame.TravelerGroundSelectedFirst(candidate),true);const last=clocks;clocks=0;guidanceGame.GetLocalTimeAsMilliseconds=()=>{if(++clocks===last)worldFixture={};return originalClock.call(guidanceGame);};assert.equal(guidanceGame.TravelerGroundSelectedFirst(candidate),false);});

test('every attempted role produces bounded structural outcome without native prose or tags',()=>{roleSetup();roleMark();roleMark(22,'o',1);const logs=diagnostics.filter(x=>x.startsWith('TRAVELER_GROUND_SELECTED_ORIGIN|'));assert.equal(logs.filter(x=>x.includes('|stage=mark_attempt|')).length,2);assert.equal(logs.filter(x=>/stage=(marked|mark_rejected)\|/.test(x)).length,2);assert.ok(logs.every(x=>x.length<256&&!x.includes('quest:q')&&!x.includes('journal:o')));});
test('native return-level change during final actor read cannot certify old skipped stop',()=>{roleSetup(['a','o']);rule('a','next_level');thePlayer.IsAlive=()=>{selectedLevel=11;return true;};roleMark(21,'o',1);assert.equal(travelerGroundSelectedMarkActive,false);});
test('same-stack role reader reentry is empty and spends no repeated native navigation',()=>{roleSetup();roleAccept();selectedLevelHook=()=>{selectedLevelHook=null;const before=navQueries;assert.equal(readRole().active,false);assert.equal(navQueries,before);};assert.equal(readRole().nextContentVerified,true);});
if(failed)process.exit(1);console.log(passed+' actual native Selected-origin cases passed');
'''
def program(source):
 cp=C.SOURCE.read_text().replace('function TravelerPlannerCheckpointResetOwned(', 'function wrapped_TravelerPlannerCheckpointResetOwned(')
 policy=B.E.transpile((ROOT/'source/planner_route_policy.ws').read_text().replace('this','mapFixture').replace('OnPlannerBeginRoutePolicy(', 'selectedBase_OnPlannerBeginRoutePolicy('))
 text=B.PREFIX+B.G.transpile(B.G.SOURCE.read_text())+B.G.stream_source()+B.transpile(B.SOURCE.read_text())+G.transpile(COMPOSE.guidance_variant(G.SOURCE.read_text()))+R.transpile(R.SOURCE.read_text())+R.S.transpile(R.STEP.read_text())+C.transpile(cp)+D.transpile(D.SOURCE.read_text())+policy+transpile(source)+B.FIXTURE+G.FIXTURE+R.FIXTURE+CP_FIXTURE
 return text
def run(source=None):
 with tempfile.TemporaryDirectory(prefix='traveler-selected-origin-')as d:
  p=Path(d)/'test.cjs';p.write_text(program(source or SOURCE.read_text())+TESTS);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=40)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();src=SOURCE.read_text();B.audit_event_returns(src)
 for match in re.finditer(r'@wrapMethod\((CR4Game|CR4MapMenu)\)\s*function (\w+)\([^{}]+\{',src):
  start=match.end();end=start;depth=1
  while depth:depth+=(src[end]=='{')-(src[end]=='}');end+=1
  assert src[start:end].count('wrappedMethod(')==1,match[2]
 # Typed native receiver is checked before JS lowering, not inferred from mocks.
 assert re.search(r'var player\s*:\s*CR4Player;',src)
 assert 'candidate.player.GetLevel()'in src and 'candidate.player.IsAlive()'in src
 r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  for name,old,new in [('read reentry repeats queries','if (travelerGroundSelectedReading) return empty;',''),('saved first order ignored','chosen != candidate.orderIndex','false'),('manual rule ignored','deferred.records[j].condition == \"manual\"','false'),('level return ignored','level <= deferred.records[j].level','false'),('choice barrier removed','if (choices[i]) return false;',''),('older arm commits after native cancel','!menu.TravelerGroundSelectedMarkIntent(requestId, context)','false'),('old Mark overwrites new candidate','!travelerGroundSelectedMarkPreparing || requestId != travelerGroundSelectedMarkRequest','false'),('new policy accepts old mark','travelerGroundSelectedMark.policyRequest == travelerGroundSelectedPolicyRequest','true'),('fresh native status pass omitted','verifiedRows.rows[i].questStatus != resolved.rows[i].questStatus || verifiedRows.rows[i].objectiveStatus != resolved.rows[i].objectiveStatus ||',''),('read role validation bypassed','valid = TravelerGroundSelectedFirst(candidate);','valid = true;')]:
   assert old in src,name;changed=src.replace(old,new)
   # Removing native status verification also removes its semantic completed/available checks.
   if name=='fresh native status pass omitted':changed=changed.replace('verifiedRows.rows[i].completed != resolved.rows[i].completed || verifiedRows.rows[i].available != resolved.rows[i].available','false')
   if name=='new policy accepts old mark':changed=changed.replace('travelerGroundSelectedPolicyOnly &&','true &&').replace('travelerGroundSelectedPolicyRequest == travelerRoutePolicyLastRequest','true')
   r=run(changed);assert r.returncode and 'FAIL ' in (r.stdout+r.stderr) and 'SyntaxError'not in r.stderr,name;print('PASS mutation detects',name)
 print('SOURCE SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest())
if __name__=='__main__':main()

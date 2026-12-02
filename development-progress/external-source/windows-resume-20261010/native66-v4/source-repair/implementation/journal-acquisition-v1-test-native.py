#!/usr/bin/env python3
"""Execute the actual acquisition source with explicit native journal boundaries."""
import argparse, re, subprocess, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'planner_journal_acquisition.ws'
def lower(source):
 source=re.sub(r'struct \w+\s*\{[^}]+\}','',source)
 source=re.sub(r'//[^\n]*','',source)
 source=re.sub(r'@\w+\([^\n]+\)\s*','',source).replace('private var','var').replace('this','gameFixture')
 source=re.sub(r'var ([\w, ]+)\s*:\s*array<\w+>;',lambda m:'var '+','.join(v.strip()+'=[]' for v in m[1].split(','))+';',source)
 source=re.sub(r'var ([\w, ]+)\s*:\s*(int|bool|string);',lambda m:'var '+','.join(v.strip()+'='+dict(int='0',bool='false',string='""')[m[2]] for v in m[1].split(','))+';',source)
 source=re.sub(r'var ([\w, ]+)\s*:\s*TravelerJournalAcquisitionRead;',lambda m:'var '+','.join(v.strip()+'=newRead()' for v in m[1].split(','))+';',source)
 source=re.sub(r'var ([\w, ]+)\s*:\s*TravelerJournalAcquisitionPair;',r'var \1={questId:"",objectiveId:""};',source)
 source=re.sub(r'var ([\w, ]+)\s*:\s*\w+;',r'var \1;',source)
 source=re.sub(r'\((?:CJournalQuest|CJournalQuestObjective|CJournalQuestPhase)\)','',source)
 source=re.sub(r'\bout\s+','',source)
 source=re.sub(r':\s*\w+(?:<\w+>)?(?=[\s,)\{])','',source)
 source=source.replace('pair = travelerAcquisitionPending[i];','pair = {...travelerAcquisitionPending[i]};')
 source=source.replace('.Size()','.length').replace('.PushBack(','.pushValue(').replace('NULL','null')
 return source
PRE=r'''
const assert=require('node:assert/strict');let passed=0;
function newRead(){return {success:false,reason:'',pairs:[],serial:0,loadSerial:0,checkpointRevision:0};}
Object.defineProperty(Array.prototype,'pushValue',{value:function(x){this.push(x && Object.hasOwn(x,'questId')?{...x}:x);}});
Object.defineProperty(Array.prototype,'Clear',{value:function(){this.length=0;}});
const JS_Inactive=0,JS_Active=1,JS_Success=2,JS_Failed=3;
const names=new Map();function nativeName(text){if(!names.has(text))names.set(text,Object.freeze({text}));return names.get(text);}const NameToString=s=>{assert.equal(typeof s,"object");return s.text;},StrLen=s=>s.length,StrMid=(s,a)=>s.slice(a);
let gameFixture={},theGame,world,journal,entries,quests,enabled,clock,hook,queryCount,wrappedHook;
let travelerPlannerCheckpointReady,travelerPlannerCheckpointLoadSerial,travelerPlannerCheckpointRevision;
function LogChannel(){}function wrappedMethod(){if(wrappedHook)wrappedHook();}
function GetWorld(){if(hook)hook('world');return world;}function GetJournalManager(){if(hook)hook('journal');return journal;}function GetLocalTimeAsMilliseconds(){if(hook)hook('clock');return clock;}
function TravelerReadSharedPreference(){return {available:true,value:enabled?'true':'false',storedValueValid:true};}
function goal(q,id,status=JS_Active){const x={guid:id,tag:nativeName(id),parent:q,status,GetParentQuest(){return this.parent;},GetUniqueScriptTag(){return this.tag;}};q.children[0].children.push(x);entries.set(id,x);return x;}
function quest(id,status=JS_Active){const phase={children:[],GetNumChildren(){return this.children.length;},GetChild(i){return this.children[i];}};const q={guid:id,tag:nativeName(id),status,children:[phase],GetUniqueScriptTag(){return this.tag;},GetNumChildren(){return this.children.length;},GetChild(i){return this.children[i];}};entries.set(id,q);quests.push(q);return q;}
function reset(){theGame=gameFixture;world={};entries=new Map();quests=[];enabled=true;clock=0;hook=wrappedHook=null;queryCount=0;travelerPlannerCheckpointReady=true;travelerPlannerCheckpointLoadSerial=1;travelerPlannerCheckpointRevision=1;travelerAcquisitionSerial=0;TravelerAcquisitionReset('loading');journal={GetNumberOfActivatedOfType(){if(hook)hook('count');return quests.length;},GetActivatedOfType(t,out){queryCount++;out.push(...quests);if(hook)hook('activated');},GetEntryStatus(e){if(hook)hook('status');return e.status;},GetEntryByTag(t){if(hook)hook('tag');assert.equal(typeof t,"object");return entries.get(t.text);}};Object.assign(gameFixture,{TravelerAcquisitionEventToken,TravelerAcquisitionEventCurrent,TravelerAcquisitionObserve,TravelerAcquisitionObserveQuest,GetHud(){return gameFixture;}});}
function test(n,f){reset();try{f();passed++;console.log('PASS',n);}catch(e){console.error('FAIL',n);throw e;}}
'''
CASES=r'''
test('loaded revealed active completed and failed objectives establish baseline without pending additions',()=>{const q=quest('q');for(const state of [JS_Active,JS_Success,JS_Failed])goal(q,'o'+state,state);goal(q,'hidden',JS_Inactive);OnTick();assert.equal(travelerAcquisitionReady,true);assert.equal(travelerAcquisitionSeen.length,3);assert.equal(TravelerAcquisitionReadPending().pairs.length,0);OnTick();assert.equal(queryCount,1);assert.equal(TravelerAcquisitionPrime(),'already_attempted');assert.equal(queryCount,1);});
test('new active identity pair after baseline is counted once from stock objective event',()=>{const q=quest('q'),old=goal(q,'old');OnTick();OnQuestObjectiveEvent(q,old);const fresh=goal(q,'new');OnQuestObjectiveEvent(q,fresh);OnQuestObjectiveEvent(q,fresh);assert.deepEqual(TravelerAcquisitionReadPending().pairs.map(x=>({questId:x.questId,objectiveId:x.objectiveId})),[{questId:'quest:q',objectiveId:'journal:new'}]);assert.equal(queryCount,1);assert.equal(travelerPlannerCheckpointRevision,1);});
test('an existing hidden objective becoming active counts but a previously revealed completed goal does not',()=>{const q=quest('q'),hidden=goal(q,'h',0),done=goal(q,'d',2);OnTick();hidden.status=done.status=1;OnQuestObjectiveEvent(q,hidden);OnQuestObjectiveEvent(q,done);assert.deepEqual(TravelerAcquisitionReadPending().pairs.map(x=>x.objectiveId),['journal:h']);});
test('quest event discovers new active objectives without map opening',()=>{OnTick();const q=quest('newquest');goal(q,'a');goal(q,'b');goal(q,'c',0);OnQuestEvent(q);assert.equal(TravelerAcquisitionReadPending().pairs.length,2);assert.equal(queryCount,1);});
test('event before baseline is never treated as newly acquired',()=>{const q=quest('q'),o=goal(q,'o');OnQuestObjectiveEvent(q,o);OnTick();OnQuestObjectiveEvent(q,o);assert.equal(TravelerAcquisitionReadPending().pairs.length,0);});
test('native parent active status and exact tag roundtrip are required',()=>{const q=quest('q'),foreign=quest('r');OnTick();const o=goal(q,'o');o.parent=foreign;OnQuestObjectiveEvent(q,o);o.parent=q;o.status=2;OnQuestObjectiveEvent(q,o);o.status=1;q.status=2;OnQuestObjectiveEvent(q,o);q.status=1;entries.set('o',{guid:'other'});OnQuestObjectiveEvent(q,o);assert.equal(travelerAcquisitionPending.length,0);});
test('completion removes an acquisition from the active read but leaves baseline history',()=>{const q=quest('q');OnTick();const o=goal(q,'o');OnQuestObjectiveEvent(q,o);o.status=2;assert.equal(TravelerAcquisitionReadPending().pairs.length,0);assert.equal(travelerAcquisitionSeen.length,1);});
test('loading clears old pending and new loaded session baselines saved objectives',()=>{const q=quest('q');OnTick();OnQuestObjectiveEvent(q,goal(q,'o'));OnGameStarting(true);travelerPlannerCheckpointLoadSerial++;OnTick();assert.equal(queryCount,2);assert.equal(TravelerAcquisitionReadPending().pairs.length,0);});
test('world and journal replacement invalidate without silently baselining again',()=>{for(const kind of ['world','journal']){reset();const q=quest('q');OnTick();if(kind==='world')world={};else journal={...journal};OnQuestObjectiveEvent(q,goal(q,'o'));assert.equal(travelerAcquisitionReady,false);OnTick();assert.equal(queryCount,1);assert.equal(TravelerAcquisitionReadPending().success,false);}});
test('baseline bound failures are unavailable and never loop each frame',()=>{quest('q').GetNumChildren=()=>257;OnTick();assert.equal(travelerAcquisitionReady,false);assert.equal(travelerAcquisitionFailure,'hierarchy_bound');for(let i=0;i<10;i++)OnTick();assert.equal(queryCount,1);});
test('baseline native status drift rejects entire snapshot',()=>{const q=quest('q'),o=goal(q,'o');let reads=0;hook=k=>{if(k==='status'&&++reads===3)o.status=2;};OnTick();assert.equal(travelerAcquisitionReady,false);assert.equal(travelerAcquisitionFailure,'journal_changed');});
test('baseline native callback invalidates rather than silently losing new event',()=>{const q=quest('q');hook=k=>{if(k==='activated'){hook=null;OnQuestObjectiveEvent(q,goal(q,'new'));}};OnTick();assert.equal(travelerAcquisitionReady,false);assert.equal(travelerAcquisitionBusy,false);OnTick();assert.equal(queryCount,1);});
test('callback crossing stock load cannot count an old event in a newer session',()=>{const q=quest('q');OnTick();const o=goal(q,'o');wrappedHook=()=>{wrappedHook=null;OnGameStarting(true);travelerPlannerCheckpointLoadSerial++;OnTick();};OnQuestObjectiveEvent(q,o);assert.equal(TravelerAcquisitionReadPending().pairs.length,0);});
test('modules disabled never perform a journal enumeration',()=>{enabled=false;OnTick();assert.equal(queryCount,0);assert.equal(TravelerAcquisitionReadPending().success,false);});
test('monotonic time bound rejects baseline and event hierarchy',()=>{const q=quest('q');let calls=0;hook=k=>{if(k==='clock'&&++calls===2)clock=26;};OnTick();assert.equal(travelerAcquisitionFailure,'latency_bound');});
test('pending bound fails closed without changing checkpoint order or revision',()=>{const q=quest('q');OnTick();for(let i=0;i<65;i++)OnQuestObjectiveEvent(q,goal(q,'o'+i));assert.equal(travelerAcquisitionReady,false);assert.equal(travelerAcquisitionFailure,'event_bound');assert.equal(travelerPlannerCheckpointRevision,1);});
test('read final checkpoint revision fence rejects reentrant selection change',()=>{const q=quest('q');OnTick();OnQuestObjectiveEvent(q,goal(q,'o'));hook=k=>{if(k==='status'){hook=null;travelerPlannerCheckpointRevision++;}};assert.equal(TravelerAcquisitionReadPending().success,false);});
test('pending resolution retains opaque native names and original GUIDs',()=>{const q=quest('q');OnTick();const o=goal(q,'o');OnQuestObjectiveEvent(q,o);assert.equal(travelerAcquisitionPending[0].questTag,q.tag);assert.equal(travelerAcquisitionPending[0].objectiveTag,o.tag);assert.equal(TravelerAcquisitionReadPending().pairs.length,1);entries.set('o',{...o,guid:'replaced'});assert.equal(TravelerAcquisitionReadPending().pairs.length,0);});
test('changed current tag cannot replace the originally observed pair',()=>{const q=quest('q');OnTick();const o=goal(q,'o');OnQuestObjectiveEvent(q,o);o.tag=nativeName('alias');entries.set('alias',o);assert.equal(TravelerAcquisitionReadPending().pairs.length,0);assert.equal(travelerAcquisitionPending[0].objectiveId,'journal:o');});
test('tampered qualified identity cannot publish a different pair',()=>{const q=quest('q');OnTick();OnQuestObjectiveEvent(q,goal(q,'o'));travelerAcquisitionPending[0].objectiveId='journal:other';assert.equal(TravelerAcquisitionReadPending().pairs.length,0);});
console.log(passed+' native acquisition cases');
'''
def run(source=None):
 with tempfile.TemporaryDirectory(prefix='traveler-acquisition-') as d:
  p=Path(d)/'test.cjs';p.write_text(PRE+lower(source or SOURCE.read_text())+CASES)
  return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=60)
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--mutations',action='store_true');args=parser.parse_args()
 r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if args.mutations:
  source=SOURCE.read_text()
  for name,old,new in [
   ('baseline exclusion','TravelerAcquisitionPairIndex(travelerAcquisitionSeen, pair) >= 0','false'),
   ('one baseline per load','if (travelerAcquisitionAttemptedLoad == load) return "already_attempted";',''),
   ('active parent','parentState != JS_Active || objectiveState != JS_Active','objectiveState != JS_Active'),
   ('world identity','GetJournalManager() != journal || GetWorld() != world','GetJournalManager() != journal'),
   ('quest event producer','game.TravelerAcquisitionObserveQuest(nativeQuest);',';'),
   ('read revision fence',' || travelerPlannerCheckpointRevision != revision','')]:
   assert old in source
   result=run(source.replace(old,new));assert result.returncode and 'FAIL' in result.stderr and 'SyntaxError' not in result.stderr,name
   print('PASS mutant',name)

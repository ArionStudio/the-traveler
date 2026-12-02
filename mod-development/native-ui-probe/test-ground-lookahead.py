#!/usr/bin/env python3
"""Actual saved Selected queue/endpoint/streamed search producer; native IO mocked."""
from pathlib import Path
import argparse,importlib.util,itertools,re,subprocess,tempfile
ROOT=Path(__file__).resolve().parent
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
S=load('lookahead_successor',ROOT/'test-ground-successor.py');R=S.ROLE
GEN=load('lookahead_generate',ROOT/'generate-ground-lookahead.py')
SOURCE=ROOT/'candidates/ground-lookahead-v1/planner_ground_lookahead.ws';SEARCH=GEN.OUTPUT
def lower(source):
 source=source.replace(': TravelerSharedPreferenceRead','')
 for name in ['Endpoint','Queue','Leg','Snapshot']:
  source=re.sub(r'\bTravelerGroundLookahead'+name+r'\b','TravelerObjectiveEndpointGroundLookahead'+name,source)
 source=source.replace('TravelerStreamedGroundSearch','TravelerObjectiveEndpointStreamedGroundSearch')
 source=source.replace('seed = travelerGroundSelectedOrigin;', 'seed = {...travelerGroundSelectedOrigin};').replace('candidate = seed;', 'candidate = {...seed};')
 source=source.replace('result.rows.PushBack(candidate);','result.rows.PushBack({...candidate});').replace('view.legs.PushBack(leg);','view.legs.PushBack(wsValue(leg));')
 source=re.sub(r'leg = (view|travelerGroundLookaheadSnapshot)\.legs\[([^\]]+)\];',r'leg = wsValue(\1.legs[\2]);',source)
 source=source.replace('leg.points = snapshot.points;','leg.points = wsValue(snapshot.points);').replace('leg.points = pending.route;','leg.points = wsValue(pending.route);')
 source=source.replace('traveler_ground_lookahead_step(travelerGroundLookaheadWork,','traveler_ground_lookahead_step(lookaheadCopyWork(travelerGroundLookaheadWork),')
 source=source.replace('target.target = pins[i].position;', 'target.target = {...pins[i].position};')
 text=R.transpile(source).replace('Selected_TravelerGroundGuidanceRead(', 'LookaheadGuidanceRead(').replace('selectedBase_TravelerGroundGuidanceRead(', 'lookaheadBaseRead(')
 text=re.sub(r'(?<![\w.])(TravelerGroundLookahead\w+)\(',r'guidanceGame.\1(',text).replace('function guidanceGame.','function ')
 return text
FIXTURE=r'''
let lookaheadLimit='5';
function TravelerReadSharedPreference(key){assert.equal(key,'minimap_lookahead_visits');return {available:true,reason:'',value:lookaheadLimit};}
function TravelerSharedPreferenceValueValid(key,value){return /^(?:[1-9]|1[0-9]|20)$/.test(value);}
function StringToInt(value){return parseInt(value,10);}
const lookaheadBaseRead=SuccessorRead;
function lookaheadCopyWork(w){return Object.fromEntries(Object.entries(w).map(([k,v])=>{if(v instanceof WSArray){const out=new WSArray();for(const x of v)out.PushBack(x&&typeof x==='object'?{...x}:x);return[k,out];}return[k,v&&typeof v==='object'?{...v}:v];}));}
let travelerGroundLookaheadSnapshotReading,travelerGroundLookaheadEndpoints,travelerGroundLookaheadAnchor,travelerGroundLookaheadSeed,travelerGroundLookaheadEpoch,travelerGroundLookaheadActive,travelerGroundLookaheadReading,travelerGroundLookaheadRows,travelerGroundLookaheadSnapshot,travelerGroundLookaheadWork,travelerGroundLookaheadFrom,travelerGroundLookaheadTo,travelerGroundLookaheadIndex,travelerGroundLookaheadPhase,travelerGroundLookaheadStarted,travelerGroundLookaheadLastStep;
const lookaheadReset=reset;reset=function(){lookaheadReset();travelerGroundLookaheadAnchor=travelerGroundLookaheadFrom=travelerGroundLookaheadTo=TravelerObjectiveEndpointGroundGuidance();travelerGroundLookaheadSeed=TravelerObjectiveEndpointGroundSelectedOrigin();travelerGroundLookaheadEpoch=travelerGroundLookaheadIndex=travelerGroundLookaheadPhase=travelerGroundLookaheadStarted=travelerGroundLookaheadLastStep=0;travelerGroundLookaheadActive=travelerGroundLookaheadReading=travelerGroundLookaheadSnapshotReading=false;travelerGroundLookaheadRows=new WSArray();travelerGroundLookaheadEndpoints=new WSArray();travelerGroundLookaheadSnapshot=TravelerObjectiveEndpointGroundLookaheadSnapshot();travelerGroundLookaheadWork=TravelerObjectiveEndpointStreamedGroundSearch();Object.assign(guidanceGame,{TravelerGroundGuidanceRead:LookaheadGuidanceRead,TravelerGroundLookaheadIntent,TravelerGroundLookaheadNativeCurrent,TravelerGroundLookaheadQueueRead,TravelerGroundLookaheadPairCurrent,TravelerGroundLookaheadRetire,TravelerGroundLookaheadAdvance,TravelerGroundLookaheadRead,TravelerGroundLookaheadReadFinish,TravelerGroundLookaheadEndpointRead});};
function lookSetup(stops=['o','b','a']){roleSetup(stops);for(let i=1;i<stops.length;i++)successorPin(stops[i],12+8*i);roleAccept();successorPoll();assert.equal(travelerGroundLookaheadSnapshot.success,true);}
function finishLook(){for(let n=0;n<8192&&travelerGroundLookaheadIndex<travelerGroundLookaheadRows.length&&travelerGroundLookaheadActive;n++)successorPoll();return guidanceGame.TravelerGroundLookaheadRead();}
'''
CASES=r'''
test('actual active HUD reader computes saved adjacent original-XYZ geometry and directed distance after Map close',()=>{lookSetup();travelerJournalBrowserActive=false;const before=structuredClone([...travelerPlannerCheckpointStops]);const v=finishLook();assert.equal(v.success,true);assert.equal(v.completeCoverage,true);assert.equal(v.travelTimeVerified,false);assert.equal(v.globalRouteVerified,false);assert.deepEqual(v.legs.map(x=>x.objectiveId),new WSArray('journal:o','journal:b','journal:a'));assert.equal(v.legs[1].points[0].X,12);assert.equal(v.legs[1].points.at(-1).X,20);assert.equal(v.legs[2].points[0].X,20);assert.equal(v.legs[2].points.at(-1).X,28);assert.equal(v.knownDistanceMetres,28);assert.deepEqual([...travelerPlannerCheckpointStops],before);assert.ok(!calls.includes('SetTrackedQuest'));});
test('missing point yields unknown adjacent costs, never nearest replacement or free travel',()=>{lookSetup();entries.get('b').children=[];const v=finishLook();assert.equal(v.success,true);assert.equal(v.completeCoverage,false);assert.equal(v.legs[1].coverage,'unknown');assert.equal(v.legs[2].coverage,'unknown');assert.equal(v.knownDistanceMetres,12);assert.equal(v.legs[1].points.length,0);});
test('deferred/completed rows skipped without membership loss and choice barrier truncates coverage',()=>{roleSetup(['o','b','a']);successorPin('b',20);successorPin('a',28);rule('b','manual');roleAccept();successorPoll();const v=finishLook();assert.deepEqual(v.legs.map(x=>x.objectiveId),new WSArray('journal:o','journal:a'));assert.equal(travelerPlannerCheckpointStops.length,3);reset();lookSetup();entries.get('b').IsMutuallyExclusive=()=>true;successorPoll();assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);});
test('search outside supported native corridor records unknown per-leg range instead of global success',()=>{lookSetup();nativePins.find(p=>p.tag==='pin:b').position.X=3000;const v=finishLook();assert.equal(v.completeCoverage,false);assert.equal(v.legs[1].reason,'outside_streamed_range');assert.equal(v.legs[1].distanceMetres,0);});
test('actual native traversal rejection leaves no partial successful geometry or invented cost',()=>{lookSetup();worldFixture.NavigationComputeZ=function(){navQueries++;return[false,0];};const v=finishLook();assert.equal(v.completeCoverage,false);assert.equal(v.legs[1].coverage,'unknown');assert.equal(v.legs[1].points.length,0);});
test('native completion during pending adjacent search invalidates stale queue before more queries',()=>{lookSetup();successorPoll();successorPoll();const n=navQueries;statuses.set(entries.get('b'),JS_Success);successorPoll();assert.equal(navQueries,n+2);assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);});
test('checkpoint/deferral/world/death/new Known context rejects old cost cache without route mutation',()=>{for(const change of [()=>travelerPlannerCheckpointRevision++,()=>travelerPlannerDeferredRevision++,()=>worldFixture={},()=>alive=false,()=>successorKnownBegin()]){reset();lookSetup();change();assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);}});
test('lookahead native getter and search reentry are empty and spend no repeated nav queries',()=>{lookSetup();successorPoll();let nested=0;navHook=()=>{nested++;const n=navQueries;assert.equal(guidanceGame.TravelerGroundGuidanceRead().active,false);assert.equal(navQueries,n);};successorPoll();assert.ok(nested>0);});
test('first lookahead defaults to five content stops in exact saved order',()=>{lookaheadLimit='5';lookSetup(['o','b','a','c','d','e','f']);assert.equal(travelerGroundLookaheadRows.length,5);assert.deepEqual(travelerGroundLookaheadRows.map(x=>x.orderIndex),new WSArray(0,1,2,3,4));});
test('configured window can extend beyond five and changing it invalidates the cached queue',()=>{lookaheadLimit='7';lookSetup(['o','b','a','c','d','e','f']);assert.equal(travelerGroundLookaheadRows.length,7);lookaheadLimit='2';assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);lookaheadLimit='5';});
test('sub16ms calls cannot repeat two-query search work',()=>{lookSetup();successorPoll();successorPoll();const n=navQueries;guidanceGame.TravelerGroundGuidanceRead();assert.equal(navQueries,n+2);});
test('native pin mutation during final endpoint validation cannot publish old terminal geometry',()=>{lookSetup();successorPoll();while(travelerGroundLookaheadWork.status==='pending')successorPoll();const v=finishLook();assert.equal(v.success,true);nativePins.find(p=>p.tag==='pin:b').position.X=25;assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);});
test('snapshot reader synchronous reentry returns typed empty before native getters',()=>{lookSetup();selectedLevelHook=()=>{selectedLevelHook=null;assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);};assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,true);});
test('directed native line failure preserves unknown coverage and no positive-cost shortcut',()=>{lookSetup();const original=worldFixture.NavigationLineTest;worldFixture.NavigationLineTest=(a,b,...args)=>{if(a.X>=12){navQueries++;return false;}return original(a,b,...args);};const v=finishLook();assert.equal(v.completeCoverage,false);assert.equal(v.legs[1].coverage,'unknown');});
test('actual Known geometry and no initial accepted role cannot seed adjacent saved lookahead',()=>{roleSetup(['o','b']);successorPin('b',20);roleBegin();finishRole();successorPoll();assert.equal(travelerGroundLookaheadActive,false);assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);});
test('ambiguous native markers preserve an unknown leg rather than choosing nearer marker',()=>{lookSetup();nativePins.PushBack({...nativePins.find(p=>p.tag==='pin:b'),position:{X:21,Y:0,Z:0}});const v=finishLook();assert.equal(v.legs[1].coverage,'unknown');assert.equal(v.legs[1].distanceMetres,0);});
test('later native completion changes the whole window before spending current-adjacent search queries',()=>{lookSetup();successorPoll();successorPoll();const n=navQueries;statuses.set(entries.get('a'),JS_Success);successorPoll();assert.equal(navQueries,n+2);assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);});
test('coverage gap keeps later known leg exact source endpoint provenance',()=>{lookSetup(['o','b','a','c']);entries.get('b').children=[];const v=finishLook();assert.equal(v.legs[3].coverage,'verified_directed_corridor');nativePins.find(p=>p.tag==='pin:a').position.X=29;assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);});
test('new Known request during native search cancels stale coverage without clearing its newer route',()=>{lookSetup();successorPoll();const n=navQueries;let callsInPoll=0;navHook=()=>{if(++callsInPoll===3){navHook=null;successorKnownBegin(40);}};successorPoll();assert.equal(navQueries,n+3);assert.equal(travelerGroundRequest,40);assert.equal(travelerGroundWork.status,'pending');assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);});
test('native search exceeding frame budget returns unknown view and never terminal geometry',()=>{lookSetup();successorPoll();const n=navQueries;let callsInPoll=0;navHook=()=>{if(++callsInPoll===3)bridgeClock+=26;};successorPoll();assert.equal(navQueries,n+3);assert.equal(guidanceGame.TravelerGroundLookaheadRead().success,false);});
test('shared endpoint changing after completed leg cannot replace provenance and bless its old geometry/cost',()=>{lookSetup();while(travelerGroundLookaheadIndex<2)successorPoll();const old=travelerGroundLookaheadSnapshot.legs[1].points.at(-1).X;nativePins.find(p=>p.tag==='pin:b').position.X=old+1;assert.equal(finishLook().success,false);assert.equal(travelerGroundLookaheadSnapshot.legs[1].points.at(-1).X,old);assert.ok(diagnostics.some(s=>s.includes('shared_endpoint_changed')));});
if(failed)process.exit(1);console.log(passed+' actual native lookahead cases passed');
'''
def program(source=None,search=None,order=('lookahead','successor','role','recompute'),cases=True):
 native=search or SEARCH.read_text();part=native.index('@addMethod(CR4Game)')
 text=R.program(R.SOURCE.read_text())+S.lower(S.SOURCE.read_text())+R.R.S.transpile(S.SEARCH.read_text()[:S.SEARCH.read_text().index('@addMethod(CR4Game)')])+S.lower(S.SEARCH.read_text()[S.SEARCH.read_text().index('@addMethod(CR4Game)'):])+S.FIXTURE+lower(source or SOURCE.read_text())+R.R.S.transpile(native[:part])+lower(native[part:])+FIXTURE+(CASES if cases else '')
 methods={'lookahead':'LookaheadGuidanceRead','successor':'SuccessorRead','role':'Selected_TravelerGroundGuidanceRead','recompute':'RecomputeRead'}
 aliases={'lookahead':('lookaheadBaseRead','SuccessorRead'),'successor':('successorBaseRead','Selected_TravelerGroundGuidanceRead'),'role':('selectedBase_TravelerGroundGuidanceRead','RecomputeRead'),'recompute':('baseGuidanceRead','TravelerGroundGuidanceRead')}
 for i,layer in enumerate(order):
  key,old=aliases[layer];text=text.replace(key+'='+old,key+'='+(methods[order[i+1]]if i<3 else'TravelerGroundGuidanceRead'))
 text=text.replace('TravelerGroundGuidanceRead:LookaheadGuidanceRead','TravelerGroundGuidanceRead:'+methods[order[0]])
 return text
def run(source=None,search=None,order=('lookahead','successor','role','recompute')):
 text=program(source,search,order)
 with tempfile.TemporaryDirectory(prefix='traveler-lookahead-')as d:
  p=Path(d)/'test.cjs';p.write_text(text);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=90)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 assert SEARCH.read_text()==GEN.generate(S.SOURCE.read_text(),(ROOT/'source/planner_ground_background_step.ws').read_text())
 print('PASS reviewed native endpoint/search reverse parity with2-query ownership budget')
 src=SOURCE.read_text();assert '@addMethod(CR4Game)\nprivate function'not in src
 for match in re.finditer(r'@wrapMethod\(CR4Game\)\s*function (\w+)\([^{}]+\{',src):
  start=match.end();end=start;depth=1
  while depth:depth+=(src[end]=='{')-(src[end]=='}');end+=1
  assert src[start:end].count('wrappedMethod(')==1,match[1]
 native=R.B.G.NATIVE
 for path,symbol in [('game/player/r4Player.ws','function GetLevel() : int'),('game/actor.ws','function IsAlive() : bool')]:assert symbol in (native/path).read_text(encoding='utf-8-sig')
 print('PASS native typed player/API and raw wrapper audit')
 for order in itertools.permutations(['lookahead','successor','role','recompute']):
  result=run(order=order);assert result.returncode==0,(order,result.stdout,result.stderr)
 print('PASS all24 actual reader wrapper orders')
 if a.mutations:
  for name,old,new in [('snapshot reentry','if (travelerGroundLookaheadSnapshotReading) return empty;',''),('choice barrier','if (resolved.rows[i].objective.IsMutuallyExclusive())','if (false)'),('saved queue validation','!TravelerGroundLookaheadPairCurrent(seed)','false'),('cached endpoint freshness','traveler_ground_guidance_endpoint(travelerGroundLookaheadEndpoints[i], now)','true'),('immutable completed-leg provenance','travelerGroundLookaheadSnapshot.legs[i-1].coverage == "verified_directed_corridor" &&','false &&')]:
   src=SOURCE.read_text();assert old in src;changed=src.replace(old,new)
   if name=='cached endpoint freshness':changed=changed.replace('traveler_ground_guidance_endpoint(travelerGroundLookaheadEndpoints[i-1], now)','true')
   result=run(changed);assert result.returncode and 'FAIL' in result.stderr and 'SyntaxError'not in result.stderr,(name,result.stderr);print('PASS mutation',name)
  result=run(search=SEARCH.read_text().replace('queries < 2','queries < 4'));assert result.returncode and 'FAIL' in result.stderr and 'SyntaxError'not in result.stderr;print('PASS mutation total four-query budget')
if __name__=='__main__':main()

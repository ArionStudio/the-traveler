#!/usr/bin/env python3
"""Real accepted endpoint/search -> game reader -> actual streamed recompute."""
import argparse,importlib.util,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('recompute_guidance',ROOT/'test-ground-guidance.py');B=G.B
S=load('recompute_stream',ROOT/'test-streamed-ground-search.py')
M=load('recompute_minimap',ROOT/'test-minimap-ground-pipeline.py')
D=load('recompute_generator',ROOT/'generate-ground-background-step.py')
SOURCE=ROOT/'source/planner_ground_recompute.ws';STEP=ROOT/'source/planner_ground_background_step.ws'
def transpile(source):
 source=source.replace('@wrapMethod(CR4Game)','')
 for name,base in [('Accept','baseGuidanceAccept'),('Clear','baseGuidanceClear'),('Read','baseGuidanceRead')]:
  start=source.index('function TravelerGroundGuidance'+name+'(');a=source.index('{',start);end=a+1;depth=1
  while depth:depth+=(source[end]=='{')-(source[end]=='}');end+=1
  body=source[start:end].replace('function TravelerGroundGuidance'+name+'(', 'function Recompute'+name+'(').replace('wrappedMethod(',base+'(')
  source=source[:start]+body+source[end:]
 source=source.replace('traveler_ground_background_step(travelerGroundRecomputeWork,', 'traveler_ground_background_step(copyNativeWork(travelerGroundRecomputeWork),')
 source=source.replace('travelerGroundRecomputeTarget = travelerGroundGuidance;', 'travelerGroundRecomputeTarget = {...travelerGroundGuidance};').replace('target = travelerGroundRecomputeTarget;', 'target = {...travelerGroundRecomputeTarget};')
 source=source.replace('TravelerStreamedGroundSearch','TravelerObjectiveEndpointStreamedGroundSearch')
 source=source.replace('(CActor)target.player','castActor(target.player)')
 text=G.transpile(source)
 names='TravelerGroundRecomputeIntent|TravelerGroundRecomputeNativeCurrent|TravelerGroundRecomputeStop|TravelerGroundRecomputeAdvance|TravelerGroundGuidanceAccept'
 text=re.sub(r'(?<![\w.])('+names+r')\(',r'guidanceGame.\1(',text)
 text=re.sub(r'function guidanceGame\.', 'function ',text)
 return text
FIXTURE=r'''
const baseGuidanceAccept=TravelerGroundGuidanceAccept,baseGuidanceRead=TravelerGroundGuidanceRead,baseGuidanceClear=TravelerGroundGuidanceClear;
function copyNativeWork(w){return Object.fromEntries(Object.entries(w).map(([k,v])=>[k,v instanceof WSArray?new WSArray(...v.map(x=>x&&typeof x==='object'?{...x}:x)):v&&typeof v==='object'?{...v}:v]));}
let travelerGroundRecomputeTarget,travelerGroundRecomputeEpoch,travelerGroundRecomputePhase,travelerGroundRecomputeStarted,travelerGroundRecomputeLastStep,travelerGroundRecomputeRestarts,travelerGroundRecomputeExecuting,travelerGroundRecomputeWork;
const recomputeResetBase=reset;reset=function(){recomputeResetBase();travelerGroundRecomputeTarget=TravelerObjectiveEndpointGroundGuidance();travelerGroundRecomputeWork=TravelerObjectiveEndpointStreamedGroundSearch();travelerGroundRecomputeEpoch=travelerGroundRecomputePhase=travelerGroundRecomputeStarted=travelerGroundRecomputeLastStep=travelerGroundRecomputeRestarts=0;travelerGroundRecomputeExecuting=false;
Object.assign(guidanceGame,{TravelerGroundGuidanceRead:RecomputeRead,TravelerGroundGuidanceAccept:RecomputeAccept,TravelerGroundGuidanceClear:RecomputeClear,TravelerGroundRecomputeIntent,TravelerGroundRecomputeNativeCurrent,TravelerGroundRecomputeStop,TravelerGroundRecomputeAdvance});};
function poll(){const n=navQueries;bridgeClock+=20;const d=guidanceGame.TravelerGroundGuidanceRead();assert.ok(navQueries-n<=4,'all validation/search/reanchor navigation calls <=4 per poll');return d;}
function renewed(old){let d;for(let n=0;n<8192;n++){d=poll();if(d.active&&d.serial>old)return d;if(!travelerGroundRecomputeTarget.active)break;}return d;}
function accept(){setupGround();beginGround();assert.equal(finishGround().complete,true);return travelerGroundGuidance.serial;}
'''
TESTS=r'''
test('real accepted objective drift triggers real streamed refresh without reopening Map',()=>{const old=accept();travelerJournalBrowserActive=false;travelerFollowCatalogueReady=false;pos={X:1,Y:2,Z:0};const d=renewed(old);assert.equal(d.active,true);assert.ok(d.serial>old);assert.deepEqual(d.origin,pos);assert.deepEqual(d.points.at(-1),{X:12,Y:0,Z:0});assert.equal(d.questId,'quest:q');assert.equal(d.objectiveId,'journal:o');assert.equal(d.scope,'verified_local_corridor');assert.equal(d.points.length>=2,true);assert.ok(!calls.includes('SetTrackedQuest'));});
test('15second expiry renews exact target with new actual native serial',()=>{const old=accept();bridgeClock+=15001;const d=renewed(old);assert.equal(d.active,true);assert.ok(d.serial>old);assert.equal(d.target.X,12);});
test('sub16ms repeated reader cannot replay incremental native Step',()=>{accept();pos.Y=2;poll();poll();const n=navQueries;guidanceGame.TravelerGroundGuidanceRead();guidanceGame.TravelerGroundGuidanceRead();assert.equal(navQueries,n);});
test('completed/foreign-world/load/dead target never becomes a nearest available quest',()=>{for(const change of [()=>statuses.set(entries.get('o'),JS_Success),()=>worldFixture={},()=>loadSerial++,()=>alive=false]){reset();accept();pos.Y=2;change();let d;for(let n=0;n<3;n++)d=poll();assert.equal(d.active,false);assert.equal(travelerGroundRecomputeTarget.active,false);assert.equal(travelerGroundGuidance.serial,1);}});
test('new Begin clears background ownership before any old query',()=>{accept();pos.Y=2;poll();poll();assert.equal(travelerGroundRecomputePhase,1);beginGround(12);const n=navQueries;poll();assert.equal(travelerGroundRecomputeTarget.active,false);assert.equal(navQueries,n);});
test('new accepted route during native query wins over old pending job',()=>{accept();pos.Y=2;poll();poll();const epoch=travelerGroundRecomputeEpoch;navHook=()=>{navHook=null;pos.Y=0;const w={...travelerGroundWork,route:new WSArray(...travelerGroundWork.route)};assert.ok(guidanceGame.TravelerGroundGuidanceAccept(worldFixture,travelerGroundJournal,manager,thePlayer,'quest:q','journal:o','native-pin',1,0,w)>1);};poll();assert.ok(travelerGroundRecomputeEpoch>epoch);assert.equal(travelerGroundRecomputePhase,0);assert.equal(travelerGroundGuidance.active,true);assert.equal(travelerGroundRecomputeWork.status,'pending');assert.equal(travelerGroundRecomputeWork.steps,0);});
test('cancellation/replacement during first native query stops after one and no geometry',()=>{for(const hook of [()=>guidanceGame.TravelerGroundGuidanceClear(0),()=>worldFixture={},()=>savedRevision++]){reset();accept();pos.Y=2;poll();poll();const n=navQueries;navHook=hook;poll();assert.equal(navQueries,n+1);assert.equal(travelerGroundGuidance.active,false);}});
test('player moves while searching: terminal reanchor is current player, not old origin',()=>{const old=accept();pos.Y=2;poll();poll();for(let n=0;n<8192&&travelerGroundRecomputePhase===1;n++)poll();assert.equal(travelerGroundRecomputePhase,2);pos={X:6,Y:1,Z:0};const d=renewed(old);assert.equal(d.active,true);assert.deepEqual(d.origin,pos);assert.deepEqual(d.points[0],pos);assert.deepEqual(d.target,{X:12,Y:0,Z:0});});
test('moving outside computed corridor restarts from fresh origin with finite restart cap',()=>{accept();pos.Y=2;poll();poll();for(let trial=0;trial<4;trial++){for(let n=0;n<8192&&travelerGroundRecomputePhase===1;n++)poll();assert.equal(travelerGroundRecomputePhase,2);pos.Y+=10;poll();if(trial<3){assert.equal(travelerGroundRecomputePhase,0);poll();assert.deepEqual(travelerGroundRecomputeWork.origin,pos);}else assert.equal(travelerGroundRecomputeTarget.active,false);}assert.equal(travelerGroundGuidance.serial,1);});
test('terminal native objective completion blocks geometry even after successful nav link',()=>{accept();pos.Y=2;poll();poll();for(let n=0;n<8192&&travelerGroundRecomputePhase===1;n++)poll();navHook=()=>{statuses.set(entries.get('o'),JS_Success);};poll();assert.equal(travelerGroundGuidance.active,false);assert.equal(travelerGroundGuidance.serial,1);});
test('search timeout and slow native read never publish partial geometry',()=>{for(const mode of ['timeout','slow']){reset();accept();pos.Y=2;poll();poll();if(mode==='timeout')bridgeClock+=120001;else navHook=()=>bridgeClock+=26;poll();assert.equal(travelerGroundRecomputeTarget.active,false);assert.equal(travelerGroundGuidance.active,false);}});
test('same-stack reader reentry cannot advance two searches',()=>{accept();pos.Y=2;poll();poll();const n=navQueries;navHook=()=>{navHook=null;const nested=guidanceGame.TravelerGroundGuidanceRead();assert.equal(nested.active,false);};poll();assert.ok(navQueries-n<=4);assert.equal(travelerGroundRecomputeExecuting,false);});
test('nested read after synchronous newer adoption performs no additional native reads',()=>{accept();pos.Y=2;poll();poll();navHook=()=>{navHook=null;pos.Y=0;const w={...travelerGroundWork,route:new WSArray(...travelerGroundWork.route)};guidanceGame.TravelerGroundGuidanceAccept(worldFixture,travelerGroundJournal,manager,thePlayer,'quest:q','journal:o','native-pin',1,0,w);const before=navQueries;assert.equal(guidanceGame.TravelerGroundGuidanceRead().active,false);assert.equal(navQueries,before);};poll();assert.equal(travelerGroundGuidance.active,true);});
test('endpoint changed is never replaced by nearby or unsorted catalogue pin',()=>{accept();pos.Y=2;nativePins[0].position.X=13;poll();poll();assert.equal(travelerGroundRecomputeTarget.active,false);assert.equal(travelerGroundGuidance.serial,1);});
test('actual HUD consumer clears old serial then publishes recomputed route through actual AS model',()=>{const old=miniSetup();miniPublish();assert.equal(miniRoutes.length,1);travelerJournalBrowserActive=false;travelerFollowCatalogueReady=false;pos={X:1,Y:2,Z:0};for(let n=0;n<8192;n++){const before=navQueries;bridgeClock+=20;miniPublish();assert.ok(navQueries-before<=4);if(travelerMinimapGroundSerial>old)break;}assert.ok(travelerMinimapGroundSerial>old);assert.equal(miniRoutes[1].complete,false);const d=miniRoutes.at(-1);assert.equal(d.scope,'verified_local_corridor');assert.equal(d.legs[0].content,false);assert.deepEqual(d.legs[0].points[0],{x:1,y:2,z:0});assert.deepEqual(d.legs[0].points.at(-1),{x:12,y:0,z:0});const model=new TravelerMinimapRoute();model.configure(1,'test');assert.equal(model.accept(d),true);assert.equal(model.window()[0].content,false);});
test('epoch exhaustion never keeps old background target after newer accepted geometry',()=>{const old=accept();travelerGroundRecomputeEpoch=2147483647;const w={...travelerGroundWork,route:new WSArray(...travelerGroundWork.route)};assert.equal(guidanceGame.TravelerGroundGuidanceAccept(worldFixture,travelerGroundJournal,manager,thePlayer,'quest:q','journal:o','native-pin',1,0,w),old+1);assert.equal(travelerGroundRecomputeTarget.active,false);pos.Y=2;for(let n=0;n<3;n++)poll();assert.equal(travelerGroundGuidance.serial,old+1);assert.equal(travelerGroundRecomputeEpoch,2147483647);});
test('actual wrapper default scopes leave frozen base reader semantics unchanged without accepted target',()=>{assert.equal(poll().active,false);assert.equal(navQueries,0);assert.equal(travelerGroundRecomputeTarget.active,false);});
if(failed)process.exit(1);console.log(passed+' actual gameplay background recompute cases passed');
'''
def run(source=None,step=None):
 text=B.PREFIX+B.G.transpile(B.G.SOURCE.read_text())+B.G.stream_source()+B.transpile(B.SOURCE.read_text())+G.transpile(G.SOURCE.read_text())+transpile(source or SOURCE.read_text())+S.transpile(step or STEP.read_text())+B.FIXTURE+G.FIXTURE+FIXTURE+M.P.AS.model(M.P.AS.MODEL.read_text())+M.P.transpile(M.P.SOURCE.read_text())+M.FIXTURE+TESTS
 with tempfile.TemporaryDirectory(prefix='traveler-ground-recompute-')as d:
  p=Path(d)/'test.cjs';p.write_text(text);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=40)
def audit_wrappers(source):
 for name in ['TravelerGroundGuidanceAccept','TravelerGroundGuidanceClear','TravelerGroundGuidanceRead']:
  m=re.search(r'@wrapMethod\(CR4Game\)\s*function '+name+r'\([^{}]*\)\s*:\s*\w+\s*\{',source)
  assert m,name
  end=m.end();depth=1
  while depth:depth+=(source[end]=='{')-(source[end]=='}');end+=1
  assert source[m.end():end].count('wrappedMethod(')==1,name
 assert '@addMethod(CR4Game)\nprivate function' not in source
 return True

def main():
 assert audit_wrappers(SOURCE.read_text());print('PASS raw native wrappers exactly one stock-method reference/type-preserving headers')
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();assert STEP.read_text()==D.generate(D.SOURCE.read_text());print('PASS generated Step exact reverse-parity with actual streamed algorithm');print('Native API audit:',len(B.G.audit()));r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  for name,old,new in [('epoch exhaustion retirement','travelerGroundRecomputeTarget.active = false;travelerGroundRecomputePhase = 0;','travelerGroundRecomputePhase = 0;'),('nested read boundary','if (nested) return empty;',''),('reader production invocation','TravelerGroundRecomputeAdvance(epoch);',';'),('new Begin revocation','serial == 0 || serial == travelerGroundRecomputeTarget.serial','serial == travelerGroundRecomputeTarget.serial'),('terminal fresh anchor','complete.origin = position;','complete.origin = pending.origin;'),('native step throttle','started-travelerGroundRecomputeLastStep < 16','false'),('terminal endpoint recheck','if (valid) valid = traveler_ground_guidance_endpoint(target, started);',''),('pure newer ownership','epoch == travelerGroundRecomputeEpoch &&','')]:
   s=SOURCE.read_text();assert old in s;r=run(s.replace(old,new,1));assert r.returncode!=0 and 'FAIL' in (r.stdout+r.stderr) and 'SyntaxError'not in r.stderr,name;print('PASS mutation detects',name)
if __name__=='__main__':main()

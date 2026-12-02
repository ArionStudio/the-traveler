#!/usr/bin/env python3
"""Actual endpoint/GUID reader + incremental search + native bridge, mocked reads."""
import argparse,importlib.util,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('ground_bridge_search',ROOT/'test-ground-search.py');E=G.E;F=load('ground_bridge_follow',ROOT/'test-objective-follow.py')
SOURCE=ROOT/'source/planner_ground_route_bridge.ws'
def audit_event_returns(source):
 for match in re.finditer(r'event\s+(OnPlanner\w+)\([^{}]*\)\s*:\s*void\s*\{',source):
  start=match.end();end=start;depth=1
  while depth:
   if end>=len(source):raise ValueError('Unclosed native event')
   depth+=(source[end]=='{')-(source[end]=='}');end+=1
  if re.search(r'\breturn\s*;',source[start:end-1]):raise ValueError('Native event requires bool return despite explicit void: '+match[1])
 return True
def transpile(source):
 source=source.replace('TravelerGroundSearch','TravelerObjectiveEndpointGroundSearch')
 text=E.transpile(re.sub(r"\bthis\b","mapFixture",source))
 return re.sub(r':\s*(?:CScriptedFlashValueStorage|Vector|array<Vector>|CR4MapMenu)(?=[\s,)\{])','',text).replace('mapFixture.TravelerObjectiveEndpointGroundSearch','mapFixture.TravelerGroundSearch')
PREFIX=E.PREFIX+E.M.NATIVE.CAT.transpile(E.M.NATIVE.CAT.SOURCE.read_text().replace('OnPlannerRequestJournalCatalogue','NativeCatalogueEvent'))+F.transpile(F.SOURCE.read_text())+E.transpile(E.SOURCE.read_text())+E.transpile(E.PROBE.read_text())+E.FIXTURE
FIXTURE=r'''
WSArray.prototype.Erase=function(index){this.splice(index,1);};
const AbsF=Math.abs;const VecDistance=(a,b)=>Math.hypot(a.X-b.X,a.Y-b.Y,a.Z-b.Z),VecDistance2D=(a,b)=>Math.hypot(a.X-b.X,a.Y-b.Y);
let pos,navQueries,navHook,playerPositionHook,bridgeClock,publicationHook,groundStorageHook;
var m_menuState='GlobalMap',m_configUICalled=true;
const groundResetBase=reset;reset=function(){groundResetBase();bridgeClock=100;navQueries=0;navHook=publicationHook=playerPositionHook=groundStorageHook=null;pos={X:0,Y:0,Z:0};travelerGroundRequest=travelerGroundSequence=travelerGroundGeneration=travelerGroundCatalogueRequest=travelerGroundLoad=travelerGroundRevision=travelerGroundStarted=0;travelerGroundOwner=travelerGroundContext=travelerGroundCatalogueContext=travelerGroundQuestId=travelerGroundObjectiveId=travelerGroundPinTag=travelerGroundWorldPath='';travelerGroundActive=travelerGroundExecuting=travelerGroundPreparing=false;travelerGroundGame=travelerGroundPlayer=travelerGroundWorld=travelerGroundJournal=travelerGroundManager=null;travelerGroundWork=TravelerObjectiveEndpointGroundSearch();travelerFollowCatalogueRequest=travelerFollowCatalogueGeneration=0;travelerFollowCatalogueContext=travelerFollowCatalogueOwner='';travelerFollowCatalogueReady=false;thePlayer={GetWorldPosition(){if(playerPositionHook)playerPositionHook();return {...pos};}};theGame={...theGame,GetLocalTimeAsMilliseconds(){return bridgeClock;},TravelerGroundGuidanceClear(){},TravelerGroundGuidanceAccept(){return 1;}};
Object.assign(mapFixture,{TravelerGroundIntent,TravelerGroundCurrent,TravelerGroundPublish});
Object.assign(worldFixture,{NavigationComputeZ(p,min,max){navQueries++;if(navHook)navHook();return [true,0];},NavigationCircleTest(p,r,ignore){navQueries++;if(navHook)navHook();return true;},NavigationLineTest(a,b,r,ignore,z,filter){navQueries++;if(navHook)navHook();return true;}});
};
wrappedMethod=function(id,context){NativeCatalogueEvent(id,context);};
function setupGround(){setup('q','o','native-pin');nativePins[0].position={X:12,Y:0,Z:0};OnPlannerRequestJournalCatalogue(10,travelerJournalBrowserOwner+':e:1:g:'+travelerJournalBrowserGeneration+':catalogue');assert.equal(travelerFollowCatalogueReady,true);}
function gc(){return travelerJournalBrowserOwner+':g:'+travelerJournalBrowserGeneration+':ground-route';}
function beginGround(token=11,tag='native-pin'){OnPlannerBeginGroundRoute(token,gc(),'quest:q','journal:o',tag,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,10,travelerFollowCatalogueContext,1,0);}
function stepGround(sequence=travelerGroundSequence+1,token=11){OnPlannerStepGroundRoute(token,gc(),sequence);}
function groundPublished(){return publications.filter(x=>x.event==='map.planner.ground.route');}
function finishGround(){for(let n=0;n<256&&travelerGroundActive;n++)stepGround();return groundPublished().at(-1)?.data;}
const groundStorage={CreateTempFlashObject(){return {data:{},SetMemberFlashInt(k,v){this.data[k]=v;},SetMemberFlashNumber(k,v){this.data[k]=v;},SetMemberFlashString(k,v){this.data[k]=v;},SetMemberFlashBool(k,v){this.data[k]=v;},SetMemberFlashArray(k,v){this.data[k]=v.data;}};},CreateTempFlashArray(){return {data:[],GetLength(){return this.data.length;},PushBackFlashObject(x){this.data.push(x.data);}};},SetFlashObject(event,x){publications.push({event,data:x.data});if(publicationHook)publicationHook();}};
GetMenuFlashValueStorage=()=>{if(groundStorageHook)groundStorageHook();return groundStorage;};
'''
TESTS=r'''
test('actual qualified native endpoint -> incremental search -> primitive complete path',()=>{setupGround();beginGround();assert.equal(navQueries,0);assert.equal(groundPublished().at(-1).data.status,'pending');const d=finishGround();assert.equal(d.status,'complete');assert.equal(d.complete,true);assert.equal(d.metres,12);assert.deepEqual(d.points[0],{x:0,y:0,z:0});assert.deepEqual(d.points.at(-1),{x:12,y:0,z:0});assert.equal(d.durationKnown,false);assert.equal(d.canNavigate,false);assert.equal(d.globalRouteVerified,false);assert.equal(d.scope,'verified_local_corridor');assert.ok(d.nativeCalls<=466);assert.ok(!calls.includes('GetTrackedQuest'));});
test('each explicit step consumes next sequence once with at most4 nav calls',()=>{setupGround();beginGround();const before=navQueries;stepGround(1);assert.ok(navQueries-before<=4);const n=navQueries;stepGround(1);stepGround(3);assert.equal(navQueries,n);});
test('foreign owner/catalogue/checkpoint and missing pin refuse before nav queries',()=>{setupGround();beginGround(11,'other');assert.equal(groundPublished().at(-1).data.status,'endpoint_unavailable');assert.equal(navQueries,0);const count=groundPublished().length;loadSerial++;beginGround(12);assert.equal(groundPublished().length,count);});
test('search areas and outside32m are not fabricated exact reachable points',()=>{setupGround();nativePins[0].radius=20;beginGround();assert.equal(groundPublished().at(-1).data.status,'endpoint_unavailable');reset();setupGround();nativePins[0].position.X=2049;beginGround();assert.equal(groundPublished().at(-1).data.status,'outside_streamed_range');assert.equal(groundPublished().at(-1).data.points.length,0);assert.equal(navQueries,0);});
test('same-token reentry while nav callback cannot replay Step',()=>{setupGround();beginGround();navHook=()=>{navHook=null;stepGround(2);};stepGround(1);assert.equal(travelerGroundSequence,1);assert.equal(navQueries,4);});
test('native query cancellation stops afterone and publishes no partial geometry',()=>{setupGround();beginGround();const n=groundPublished().length;navHook=()=>OnPlannerCancelGroundRoute(11,gc());stepGround(1);assert.equal(navQueries,1);assert.equal(groundPublished().length,n);});
test('newer Begin during captured position read preserves exact newer pending work',()=>{setupGround();playerPositionHook=()=>{playerPositionHook=null;beginGround(12);};beginGround(11);assert.equal(travelerGroundRequest,12);assert.equal(travelerGroundActive,true);assert.equal(travelerGroundWork.status,'pending');assert.equal(groundPublished().at(-1).data.requestId,12);assert.equal(groundPublished().at(-1).data.status,'pending');});
test('cancel during captured position read vetoes accepted failure and work assignment',()=>{setupGround();playerPositionHook=()=>{playerPositionHook=null;OnPlannerCancelGroundRoute(11,gc());};beginGround();assert.equal(travelerGroundActive,false);assert.equal(groundPublished().length,0);assert.equal(navQueries,0);});
test('newer Begin during depot-path getter cannot be overwritten by old correlation',()=>{setupGround();const original=worldFixture.GetDepotPath;worldFixture.GetDepotPath=function(){worldFixture.GetDepotPath=original;beginGround(12);return original.call(this);};beginGround(11);assert.equal(travelerGroundRequest,12);assert.equal(travelerGroundWork.status,'pending');assert.equal(travelerGroundActive,true);});
test('newer Begin during nav read owns subsequent publication without old retirement',()=>{setupGround();beginGround();navHook=()=>{navHook=null;beginGround(12);};stepGround(1);assert.equal(travelerGroundRequest,12);assert.equal(travelerGroundActive,true);assert.equal(travelerGroundSequence,0);assert.equal(groundPublished().at(-1).data.requestId,12);assert.equal(navQueries,1);});
test('movement/native context/load drift invalidates all pending geometry',()=>{for(const change of [()=>pos.X=1,()=>worldFixture={},()=>loadSerial++,()=>travelerJournalBrowserActive=false]){reset();setupGround();beginGround();const n=groundPublished().length;change();stepGround();assert.equal(groundPublished().length,n);}});
test('exact native marker/status recheck prevents stale terminal path',()=>{for(const change of [()=>nativePins[0].position.X=13,()=>statuses.set(entries.get('o'),JS_Success),()=>nativePins[0].isDisabled=true]){reset();setupGround();beginGround();for(let n=0;n<256&&travelerGroundWork.phase<3&&travelerGroundActive;n++)stepGround();assert.equal(travelerGroundWork.phase,3);change();const d=finishGround();assert.equal(d.status,'endpoint_changed');assert.equal(d.points.length,0);assert.equal(d.complete,false);}});
test('storage getter context replacement cannot publish geometry',()=>{setupGround();beginGround();const n=groundPublished().length;groundStorageHook=()=>worldFixture={};stepGround(1);assert.equal(groundPublished().length,n);});
test('newer Begin in synchronous terminal callback cannot be cleared by old publish',()=>{setupGround();beginGround();publicationHook=()=>{if(groundPublished().at(-1).data.complete){publicationHook=null;beginGround(12);}};for(let n=0;n<256&&travelerGroundRequest===11;n++)stepGround();assert.equal(travelerGroundRequest,12);assert.equal(travelerGroundActive,true);assert.equal(groundPublished().at(-1).data.status,'pending');});
test('clock expiry and terminal replay issue no further queries',()=>{setupGround();beginGround();bridgeClock+=15001;stepGround(1);assert.equal(navQueries,0);reset();setupGround();beginGround();finishGround();const n=navQueries;stepGround(travelerGroundSequence+1);assert.equal(navQueries,n);});
if(failed)process.exit(1);console.log(passed+' actual native ground bridge cases passed');
'''
def run(source=None):
 text=PREFIX+G.transpile(G.SOURCE.read_text())+G.stream_source()+transpile(source or SOURCE.read_text())+FIXTURE+TESTS
 with tempfile.TemporaryDirectory(prefix='traveler-ground-bridge-')as d:
  p=Path(d)/'test.cjs';p.write_text(text);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');args=p.parse_args();audit_event_returns(SOURCE.read_text());
 source=SOURCE.read_text();start=source.index('event OnPlannerBeginGroundRoute')
 try:audit_event_returns(source[:start]+source[start:].replace('return false;','return;',1))
 except ValueError:print('PASS raw native implicit-bool event regression')
 else:raise AssertionError('Bare native event return not rejected')
 print('Native signature audit:',len(G.audit()));r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if args.mutations:
  for name,old,new in [('Begin final reservation fence','if (!travelerGroundPreparing || requestId != travelerGroundRequest || travelerGroundContext != context || theGame != game || thePlayer != player ||','if (false ||'),('step replay','sequence != travelerGroundSequence + 1','false'),('same-token execution latch removed','travelerGroundExecuting ||',''),('marker final identity ignored','if (matches != 1) {','if (false) {'),('position drift ignored','VecDistance(position, travelerGroundWork.origin) > 0.5f','false'),('serialization final context ignored','envelope.SetMemberFlashArray("points", points);\n    if (!TravelerGroundCurrent(requestId, context)) return;','envelope.SetMemberFlashArray("points", points);')]:
   s=SOURCE.read_text();assert old in s;r=run(s.replace(old,new,1));assert r.returncode!=0 and 'FAIL' in (r.stdout+r.stderr) and 'SyntaxError'not in r.stderr,name;print('PASS mutation detects',name)
if __name__=='__main__':main()

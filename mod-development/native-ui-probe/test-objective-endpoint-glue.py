#!/usr/bin/env python3
"""Actual receiver and native endpoint publisher; native boundaries mocked."""
import argparse,importlib.util,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('endpoint_policy_fixture',ROOT/'test-route-candidates.py')
E=load('endpoint_native_fixture',ROOT/'test-objective-endpoints.py')
AS=ROOT/'source/PlannerObjectiveEndpoints.as.inc';WS=ROOT/'source/planner_objective_endpoint_bridge.ws'
PROBE=ROOT.parent/'verification/probes/traveler_selected_endpoint_probe.ws'
def driver(source):
    names=re.findall(r'(?:private|public) function (\w+)\(',source)
    source=re.sub(r'\b(?:private|public)\s+(?=(?:var|function)\b)','',source)
    source=re.sub(r':(?:Object|int|Boolean|String|void|Number|Event|Array)(?=[\s,)=;{])','',source)
    source=re.sub(r'(\w+(?:\.\w+)*) is Array',r'Array.isArray(\1)',source)
    return r'''function endpointDriver(wmAdapter,rpProjection){let wpOpen=true,wjLive=true,stage={},wmTab='known',wpIndex=0,wpData=rpProjection.rows.map(x=>({...x})),clock=100,listener=false,events=[],onEvent=null;
function getTimer(){return clock;}function addEventListener(){listener=true;}function removeEventListener(){listener=false;}function trace(x){events.push({trace:x});}function wjDiagnosticCode(x){return String(x).replace(/[^A-Za-z0-9_:.-]/g,'_').slice(0,96);}
function dispatchEvent(e){events.push(e);if(onEvent)onEvent(e);}function GameEvent(type,name,args){return {type,name,args};}GameEvent.CALL='call';GameEvent.REGISTER='register';const Event={ENTER_FRAME:'frame'};
'''+source+'\nreturn {'+','.join(names)+r''',setClock(x){clock=x;},listener(){return listener;},events,onEvent(fn){onEvent=fn;},select(i){wpIndex=i;},setProjection(x){rpProjection=x;},manual(){wmTab='selected';},hide(){wpOpen=false;epCancel();}};}
'''
FIXTURE=C.FIXTURES+C.M.FIXTURE+r'''
function projected(a,manual=false){const p=new TravelerRouteCandidateAdapter().project(a,settings(),[],manual);p.checkpointLoadSerial=1;p.checkpointRevision=0;return p;}
function openedEndpoint(manual=false){const a=ready();if(manual)addOne(a);const p=projected(a,manual);const d=endpointDriver(a,p);if(manual)d.manual();return {a,p,d};}
function requestEndpoint(d,token=1){assert.equal(d.RequestTravelerObjectiveEndpoints(token),true);assert.equal(d.events.filter(x=>x.name==='OnPlannerRequestObjectiveEndpoints').length,0);d.epFrame({});return d.events.filter(x=>x.name==='OnPlannerRequestObjectiveEndpoints').at(-1);}
function endpointData(d,extra={}){const e=d.events.filter(x=>x.name==='OnPlannerRequestObjectiveEndpoints').at(-1);const [requestId,questId,objectiveId,owner,bindingGeneration,catalogueRequestId,catalogueContext,checkpointLoadSerial,checkpointRevision]=e.args;const worldPath='levels/novigrad/novigrad.w2w';return {schemaVersion:1,requestId,questId,objectiveId,owner,bindingGeneration,catalogueRequestId,catalogueContext,checkpointLoadSerial,checkpointRevision,success:true,reason:'',kind:'native_markers',worldPath,catalogueCorrelationVerified:false,groundVerified:false,canNavigate:false,endpoints:[{pinTag:'real pin',worldPath,kind:'point_marker',x:642.154541,y:1841.893799,z:10.107275,authoredRadius:0,radius:0,visibleRadius:0,known:true,discovered:false}],...extra};}
'''
TESTS=r'''
test('init has no automatic read; explicit request is queued until one later frame',()=>{const {d}=openedEndpoint();d.epInit();assert.equal(d.events.filter(x=>x.type==='call').length,0);requestEndpoint(d);d.epFrame({});assert.equal(d.events.filter(x=>x.name==='OnPlannerRequestObjectiveEndpoints').length,1);});
test('matching point keeps exact original XYZ and separate qualified identity',()=>{const {d}=openedEndpoint();requestEndpoint(d);d.epReceive(endpointData(d));const r=d.GetTravelerObjectiveEndpoints();assert.equal(r.applied,true);assert.equal(r.questId,'quest:q');assert.equal(r.objectiveId,'journal:a');assert.equal(r.endpoints[0].x,642.154541);assert.equal(r.endpoints[0].z,10.107275);assert.equal(r.acceptedCatalogueCorrelated,true);assert.equal(r.canNavigate,false);assert.equal(r.nativeFreshnessVerified,false);assert.equal(d.listener(),false);});
test('search area preserves three independent radii and never becomes point',()=>{const {d}=openedEndpoint();requestEndpoint(d);const data=endpointData(d);Object.assign(data.endpoints[0],{kind:'search_area',authoredRadius:15,radius:12,visibleRadius:20});d.epReceive(data);const point=d.GetTravelerObjectiveEndpoints().endpoints[0];assert.equal(point.kind,'search_area');assert.deepEqual([point.authoredRadius,point.radius,point.visibleRadius],[15,12,20]);});
test('truthful empty categories remain unavailable without synthetic geometry',()=>{for(const kind of ['no_pin','inactive_objective','outside_current_world','no_visible_native_pin']){const {d}=openedEndpoint();requestEndpoint(d);d.epReceive(endpointData(d,{kind,endpoints:[],worldPath:''}));const r=d.GetTravelerObjectiveEndpoints();assert.equal(r.applied,true);assert.equal(r.kind,kind);assert.deepEqual(r.endpoints,[]);assert.equal(r.canNavigate,false);}});
test('strict token types/reuse and missing projection never dispatch',()=>{const {d}=openedEndpoint();for(const token of [0,-1,1.5,'1',true,NaN,Infinity,2147483648])assert.equal(d.RequestTravelerObjectiveEndpoints(token),false);requestEndpoint(d);assert.equal(d.RequestTravelerObjectiveEndpoints(1),false);d.setProjection(null);assert.equal(d.RequestTravelerObjectiveEndpoints(2),false);});
test('projection must contain selected exact pair; unknown or old checkpoint cannot dispatch',()=>{const {d,p}=openedEndpoint();p.rows=[];assert.equal(d.RequestTravelerObjectiveEndpoints(1),false);const f=openedEndpoint();f.p.checkpointRevision='0';assert.equal(f.d.RequestTravelerObjectiveEndpoints(1),false);});
test('foreign identity/token/context cannot replace matching pending request',()=>{const {d}=openedEndpoint();requestEndpoint(d);for(const patch of [{requestId:2},{questId:'quest:foreign'},{objectiveId:'journal:b'},{owner:'foreign'},{bindingGeneration:2}]){d.epReceive(endpointData(d,patch));assert.equal(d.listener(),true);}d.epReceive(endpointData(d));assert.equal(d.GetTravelerObjectiveEndpoints().applied,true);});
test('old catalogue/checkpoint/schema/failure on matching reply hides geometry',()=>{for(const patch of [{schemaVersion:2},{catalogueRequestId:9},{catalogueContext:'foreign'},{checkpointLoadSerial:2},{checkpointRevision:1},{success:false,reason:'time_budget'},{canNavigate:true},{groundVerified:true},{catalogueCorrelationVerified:true}]){const {d}=openedEndpoint();requestEndpoint(d);d.epReceive(endpointData(d,patch));assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);}});
test('invalid last marker never leaks earlier valid geometry',()=>{for(const bad of [NaN,Infinity,1000001,'3']){const {d}=openedEndpoint();requestEndpoint(d);const data=endpointData(d);data.endpoints.push({...data.endpoints[0],pinTag:'second',x:bad});d.epReceive(data);assert.deepEqual(d.GetTravelerObjectiveEndpoints().endpoints,[]);}});
test('invalid radius/kind/visibility/world/duplicate/tag rejected atomically',()=>{for(const patch of [{radius:-1},{radius:1},{known:false},{worldPath:'foreign'},{pinTag:''},{visibleRadius:Infinity},{kind:'route_target'}]){const {d}=openedEndpoint();requestEndpoint(d);const data=endpointData(d);Object.assign(data.endpoints[0],patch);d.epReceive(data);assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);}const {d}=openedEndpoint();requestEndpoint(d);const data=endpointData(d);data.endpoints.push({...data.endpoints[0]});d.epReceive(data);assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);});
test('32 marker bound and geometry-kind mismatch cannot be admitted',()=>{for(const patch of [{endpoints:[]},{endpoints:Array.from({length:33},()=>({}))},{kind:'no_pin'}]){const {d}=openedEndpoint();requestEndpoint(d);d.epReceive(endpointData(d,patch));assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);}});
test('selection change/refresh/close/timeout before frame does not read old objective',()=>{for(const action of ['select','refresh','close','timeout']){const {a,d}=openedEndpoint();d.RequestTravelerObjectiveEndpoints(1);if(action==='select')d.select(1);if(action==='refresh')a.beginCatalogue(4);if(action==='close')d.hide();if(action==='timeout')d.setClock(2101);d.epFrame({});assert.equal(d.events.filter(x=>x.name==='OnPlannerRequestObjectiveEndpoints').length,0);}});
test('response timeout/reversed clock and Selected revision drift reject stale geometry',()=>{for(const now of [99,2101]){const {d}=openedEndpoint();requestEndpoint(d);d.setClock(now);d.epReceive(endpointData(d));assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);}const {a,d}=openedEndpoint(true);requestEndpoint(d);addOne(a,'b',5,[stop('a'),stop('b')]);d.epReceive(endpointData(d));assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);});
test('accepted cache is copied and hidden after projection/row change',()=>{const {d}=openedEndpoint();requestEndpoint(d);d.epReceive(endpointData(d));d.GetTravelerObjectiveEndpoints().endpoints[0].x=0;assert.equal(d.GetTravelerObjectiveEndpoints().endpoints[0].x,642.154541);d.select(1);assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);});
test('route candidate copy receives original endpoints for exact qualified pair only',()=>{const {d,p}=openedEndpoint();requestEndpoint(d);d.epReceive(endpointData(d));const copy={...p,rows:p.rows.map(x=>({...x}))};d.epDecorateProjection(copy);assert.equal(copy.rows[0].locationVerified,true);assert.equal(copy.rows[0].nativeEndpoints[0].x,642.154541);assert.equal(copy.rows[0].endpointFreshnessVerified,false);assert.equal(copy.rows[0].canNavigate,false);assert.equal(copy.rows[1].locationVerified,false);copy.rows[0].nativeEndpoints[0].x=0;assert.equal(d.GetTravelerObjectiveEndpoints().endpoints[0].x,642.154541);assert.equal(p.rows[0].locationVerified,false);const wrong={...p,checkpointRevision:9,rows:p.rows.map(x=>({...x}))};d.epDecorateProjection(wrong);assert.equal(wrong.rows[0].locationVerified,false);});
test('cancel callback newer intent cannot be overwritten by older request',()=>{const {d}=openedEndpoint();requestEndpoint(d);let done=false;d.onEvent(e=>{if(e.name==='OnPlannerCancelObjectiveEndpoints'&&!done){done=true;assert.equal(d.RequestTravelerObjectiveEndpoints(3),true);}});assert.equal(d.RequestTravelerObjectiveEndpoints(2),false);d.epFrame({});assert.equal(d.events.filter(x=>x.name==='OnPlannerRequestObjectiveEndpoints').at(-1).args[0],3);});
test('newer request during marker getter cannot commit/cancel old geometry',()=>{const {d}=openedEndpoint();requestEndpoint(d);const data=endpointData(d);Object.defineProperty(data.endpoints[0],'x',{get(){d.RequestTravelerObjectiveEndpoints(2);return 642.154541;}});d.epReceive(data);assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);assert.equal(d.listener(),true);d.epFrame({});assert.equal(d.events.filter(x=>x.name==='OnPlannerRequestObjectiveEndpoints').at(-1).args[0],2);});
test('matching cached response before dispatch and replay after receipt do nothing',()=>{const {d}=openedEndpoint();const e=requestEndpoint(d);const data=endpointData(d);d.epCancel();d.RequestTravelerObjectiveEndpoints(2);d.epReceive({...data,requestId:2});assert.equal(d.GetTravelerObjectiveEndpoints().applied,false);d.epFrame({});const current=endpointData(d);d.epReceive(current);d.epReceive({...current,endpoints:[]});assert.equal(d.GetTravelerObjectiveEndpoints().applied,true);});
if(failed)process.exit(1);console.log(passed+' actual endpoint receiver cases passed');
'''
def execute(source):return C.execute(C.program(C.POLICY.read_text(),C.ADAPTER.read_text())+driver(source)+FIXTURE+TESTS)
def native(source):
    prefix=E.PREFIX+E.transpile(E.SOURCE.read_text())+E.FIXTURE+E.transpile(E.PROBE.read_text())+E.transpile(source)
    prefix=re.sub(r':\s*CScriptedFlashValueStorage(?=[\s,)\{])','',prefix)
    code=r'''
let storageHook=null;
const endpointStorage={CreateTempFlashObject(){return {data:{},SetMemberFlashInt(k,v){this.data[k]=v;},SetMemberFlashNumber(k,v){this.data[k]=v;},SetMemberFlashString(k,v){this.data[k]=v;},SetMemberFlashBool(k,v){this.data[k]=v;},SetMemberFlashArray(k,v){this.data[k]=v.data;}};},CreateTempFlashArray(){return {data:[],GetLength(){return this.data.length;},PushBackFlashObject(x){this.data.push(x.data);}};},SetFlashObject(event,x){publications.push({event,data:x.data});}};
GetMenuFlashValueStorage=()=>{if(storageHook)storageHook();return endpointStorage;};
function bridge(token=1){OnPlannerRequestObjectiveEndpoints(token,'quest:q','journal:o',travelerJournalBrowserOwner,travelerJournalBrowserGeneration,1,travelerJournalBrowserOwner+':e:1:g:'+travelerJournalBrowserGeneration+':catalogue',1,0);}
function init(){reset();setup();travelerEndpointRequest=0;travelerEndpointActive=false;storageHook=null;}
init();bridge();let d=publications.at(-1).data;assert.equal(d.endpoints[0].x,12.25);assert.equal(d.endpoints[0].y,-32.125);assert.equal(d.canNavigate,false);assert.equal(travelerEndpointActive,false);console.log('PASS actual native endpoint adapter to primitive Flash publisher');
init();nativePins[0].position.X=NaN;bridge();d=publications.at(-1).data;assert.equal(d.success,false);assert.equal(d.endpoints.length,0);console.log('PASS native failure publication has no partial geometry');
init();bridge();const n=publications.length;bridge();assert.equal(publications.length,n);console.log('PASS native nonce replay does not query or publish');
init();mapQueryHook=()=>OnPlannerCancelObjectiveEndpoints(1,travelerJournalBrowserOwner,travelerJournalBrowserGeneration);bridge();assert.equal(publications.length,0);console.log('PASS native cancellation during bulk query suppresses publication');
init();storageHook=()=>savedRevision++;bridge();assert.equal(publications.length,0);console.log('PASS native saved revision change during serializer suppresses publication');
init();mapQueryHook=()=>OnPlannerCancelObjectiveEndpoints(1,'foreign',travelerJournalBrowserGeneration);bridge();assert.equal(publications.length,1);console.log('PASS foreign cancellation leaves matching native intent');
'''
    result=C.execute(prefix+code)
    return result
def pipeline(source,bridge):
    prefix=E.PREFIX+E.transpile(E.SOURCE.read_text())+E.FIXTURE+E.transpile(E.PROBE.read_text())+E.transpile(bridge)
    prefix=re.sub(r':\s*CScriptedFlashValueStorage(?=[\s,)\{])','',prefix)
    prefix+=C.M.COLLECTOR.transpile(C.M.COLLECTOR.SOURCE.read_text())+C.program(C.POLICY.read_text(),C.ADAPTER.read_text())+driver(source)+E.transpile(PROBE.read_text())
    code=r'''
reset();setup();travelerEndpointRequest=0;travelerEndpointActive=false;
let endpointDriverInstance;
const pipelineStorage={CreateTempFlashObject(){return {data:{},SetMemberFlashInt(k,v){this.data[k]=v;},SetMemberFlashNumber(k,v){this.data[k]=v;},SetMemberFlashString(k,v){this.data[k]=v;},SetMemberFlashBool(k,v){this.data[k]=v;},SetMemberFlashArray(k,v){this.data[k]=v.data;}};},CreateTempFlashArray(){return {data:[],GetLength(){return this.data.length;},PushBackFlashObject(x){this.data.push(x.data);}};},SetFlashObject(event,x){publications.push({event,data:x.data});}};
GetMenuFlashValueStorage=()=>pipelineStorage;
const a=makeManualSelection();a.open(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);const c=a.beginCatalogue(1);OnPlannerRequestJournalCatalogue(c.requestId,c.context);assert.equal(a.acceptCatalogue(publications.at(-1).data).applied,true);
const p=new TravelerRouteCandidateAdapter().project(a,{informationScope:0,respectLevels:true,includeRevealedLocations:false,geraltLevel:10,levelMargin:5},[],false);assert.equal(p.applied,true);p.checkpointLoadSerial=1;p.checkpointRevision=0;
endpointDriverInstance=endpointDriver(a,p);endpointDriverInstance.onEvent(e=>{if(e.name==='OnPlannerRequestObjectiveEndpoints')OnPlannerRequestObjectiveEndpoints(...e.args);if(e.name==='OnPlannerCancelObjectiveEndpoints')OnPlannerCancelObjectiveEndpoints(...e.args);});
mapFixture.GetMenuFlash=()=>({GetMemberFlashFunction(name){assert.equal(name,'RequestTravelerObjectiveEndpoints');return {InvokeSelfOneArg(token){endpointDriverInstance.RequestTravelerObjectiveEndpoints(token);}};}});
assert.equal(endpointDriverInstance.events.filter(x=>x.name==='OnPlannerRequestObjectiveEndpoints').length,0);traveler_probe_selected_endpoint(900);assert.match(diagnostics.at(-1),/result=request_submitted/);endpointDriverInstance.epFrame({});const payload=publications.at(-1).data;endpointDriverInstance.epReceive(payload);
const result=endpointDriverInstance.GetTravelerObjectiveEndpoints();assert.equal(result.applied,true);assert.equal(result.questId,'quest:q');assert.equal(result.objectiveId,'journal:o');assert.equal(result.endpoints[0].x,12.25);assert.equal(result.canNavigate,false);assert.equal(travelerManualSelectionPairs.length,0);assert.ok(!calls.includes('GetTrackedQuest'));
console.log('PASS actual native catalogue -> manual/route candidates -> explicit probe -> native endpoints/publisher -> owned AS receiver');
'''
    return C.execute(prefix+code)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();source=AS.read_text()
    for result in [execute(source),native(WS.read_text()),pipeline(source,WS.read_text())]:print(result.stdout,end='');print(result.stderr,end='');assert result.returncode==0
    if a.mutations:
        changes=[('frame replays consumed read','if(intent.dispatched===true) return;',''),('old checkpoint admitted','data.checkpointRevision!==intent.savedRevision ||',''),('invalid marker kind accepted','markerKind!==((authored>0 || radius>0 || visible>0)?"search_area":"point_marker")','false'),('snapshot time omitted','now-intent.started>2000','false'),('getter supersession admitted','!epCurrent(intent) || epPending!==intent ||','!epCurrent(intent) ||'),('owned cache exposed','endpoints:copied,acceptedCatalogueCorrelated','endpoints:epCache.endpoints,acceptedCatalogueCorrelated')]
        for name,before,after in changes:
            assert before in source;result=execute(source.replace(before,after));assert result.returncode!=0 and 'FAIL' in result.stdout and 'SyntaxError' not in result.stderr,name;print('PASS mutation detects',name)
if __name__=='__main__':main()

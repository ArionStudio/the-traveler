#!/usr/bin/env python3
"""Run actual owned AS driver/display methods with native event/display boundaries mocked."""

import argparse
import ast
import importlib.util
import re
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--baseline", type=Path, help="Private original v23 MapMenu for the additional 35-method preservation proof")
parser.add_argument("--source", type=Path, default=root.parents[1] / "source/ui/MapMenu.as",
                    help="Composed MapMenu to audit; defaults to the actual repository source")
args = parser.parse_args()
display_source = (root / "source/PlannerRouteDisplayProbe.as.inc").read_text()
driver_source = (root / "source/PlannerRouteRequestProbe.as.inc").read_text()


def as_to_js(source):
    body = re.sub(r"//[^\n]*", "", source)
    body = re.sub(r"\b(?:private|public|protected)\s+", "", body)
    body = re.sub(r":\s*(?:Sprite|Array|Number|String|int|Boolean|Object|Event|Point|Rectangle|void)(?=[\s,)=;{])", "", body)
    body = re.sub(r"(\w+(?:\.\w+)*)\s+is\s+Array", r"Array.isArray(\1)", body)
    return body


# Reuse the independently tested affine display-tree boundary without running
# another script at import time or duplicating native projection expectations.
tree = ast.parse((root / "test-route-display-probe.py").read_text())
preamble = next(ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "preamble" for t in node.targets))
preamble = preamble.replace('const Event={ENTER_FRAME:"frame"};', 'const Event={ENTER_FRAME:"frame",REMOVED_FROM_STAGE:"removed"};')
preamble = preamble.replace("stockChildren=mcHubMap.children.slice();", "stockChildren=mcHubMap.children.slice();driverReset();")

driver_boundaries = r'''
let stage,now,events,binding,initialPush,replyHook,cancels,rejections,nativeInit,areaCache;
function getTimer(){return now;}
function GameEvent(type,name,args){this.type=type;this.name=name;this.args=args;}
GameEvent.REGISTER="register";GameEvent.CALL="call";
function dispatchEvent(event){
    events.push(event);
    if(event.type===GameEvent.REGISTER&&event.name==="map.traveler.route.probe"){binding=event.args[0];if(initialPush)binding(initialPush);}
    if(event.type===GameEvent.REGISTER&&event.name==="map.current.area.id"&&areaCache!==null)event.args[0](areaCache);
    if(event.name==="OnConfigUI"&&nativeInit)nativeInit();
    if(event.name==="OnTravelerRouteProbeCancel"){cancels.push(event.args[0]);}
    if(event.name==="OnTravelerRouteProbeRejected"){rejections.push(event.args.slice());}
    if(event.name==="OnTravelerRouteProbeRequest"&&replyHook)replyHook(event);
}
function driverReset(){
    trdRegistered=trdActive=trdPending=trdReceiving=trdDispatching=false;
    trdLastToken=trdToken=trdExpectedGeneration=0;trdExpectedArea=trdExpectedWorld="";
    trdRequestedAt=-1;trdQueued=null;stage={};now=1000;events=[];binding=null;initialPush=null;replyHook=null;cancels=[];rejections=[];nativeInit=null;areaCache=null;
    trdInit();
}
function request(token=1,world="levels/test/test.w2w",dx=2,dy=0,mapSize=4096,textureSize=1024,imagePath="novigrad"){RequestTravelerRouteProbe(token,world,dx,dy,mapSize,textureSize,imagePath);}
function response(extra={}){return {token:trdToken,generation:trdExpectedGeneration,imagePath:trdExpectedArea,
    worldPath:trdExpectedWorld,status:"ok",points:[point(100,200,10),point(102,200,10.1),point(104,200,10.05)],...extra};}
function delivered(extra={}){const data=response(extra);binding(data);return data;}
function configured(){setup();}
function nativeRequests(){return events.filter(e=>e.name==="OnTravelerRouteProbeRequest");}
function setMapName(){}
function settings(area="newarea"){trdCancel();trpConfigureMap(4096,1024,area);}
function invalidate(){trdCancel();trpInvalidateMap();}
function close(){trdClose();trpClose();}
'''

tests = r'''
test("registering callback and map configuration never request native navigation",()=>{
    assert.equal(events.length,1);assert.equal(events[0].name,"map.traveler.route.probe");
    configured();for(let i=0;i<20;i++)frame();assert.equal(nativeRequests().length,0);gone();
    trdInit();assert.equal(events.filter(e=>e.type==="register").length,1);
});
test("cached initial binding push cannot draw or request",()=>{
    initialPush={token:1,generation:1,imagePath:"novigrad",worldPath:"levels/test/test.w2w",status:"ok",points:[point(),point(2)]};
    trdRegistered=false;trdInit();configured();frame();gone();assert.equal(nativeRequests().length,0);
});
test("request contract is exact and only a later frame projects cached data",()=>{
    configured();request();assert.deepEqual(nativeRequests()[0].args,[1,trpGeneration,"novigrad","levels/test/test.w2w",2,0]);
    const data=delivered();assert.equal(trpRoot,null);assert.ok(trdQueued);data.points[0].x=999;frame();
    assert.deepEqual(trpPoints.map(p=>p.x),[100,102,104]);assert.equal(trdPending,false);assert.equal(trdQueued,null);
    assert.equal(listeners.get("frame").has(trdFrame),false);assert.deepEqual(cancels,[]);
});
test("explicit new request clears previous overlay and cancels only prior pending token",()=>{
    configured();request();delivered();frame();assert.ok(trpRoot);request(2);assert.equal(trpRoot,null);assert.ok(trdPending);
    request(3);assert.deepEqual(cancels,[2]);assert.equal(trdToken,3);assert.equal(nativeRequests().length,3);
});
test("token reuse and old foreign requests cannot replace accepted route",()=>{
    configured();request(4);delivered();frame();const old=trpRoot;request(4);request(3);
    assert.equal(trpRoot,old);assert.equal(nativeRequests().length,1);assert.deepEqual(cancels,[]);
});
test("signed request bounds reject invalid types, zero, grid extremes and nonce values",()=>{
    configured();for(const token of [0,-1,1.5,NaN,Infinity,"1",2147483648])request(token);
    assert.equal(nativeRequests().length,0);
    let token=1;for(const [dx,dy] of [[0,0],[-3,0],[3,0],[0,-3],[0,3],[0.5,1],["1",0],[NaN,0]])request(token++,"levels/test/test.w2w",dx,dy);
    for(const world of [null,"",2,"x".repeat(513)])request(token++,world);
    assert.equal(nativeRequests().length,0);assert.equal(trdPending,false);gone();
    request(token,"levels/test/test.w2w",-2,2);assert.equal(nativeRequests().length,1);
});
test("stale token/generation and foreign area/world preserve current queued response",()=>{
    configured();request();delivered();const copied=trdQueued;
    for(const extra of [{token:2},{generation:trpGeneration+1},{imagePath:"foreign"},{worldPath:"other.w2w"},
        {token:"1"},{token:1.5},{generation:"1"},{generation:NaN}])delivered(extra);
    assert.equal(trdQueued,copied);assert.equal(trdPending,true);assert.deepEqual(cancels,[]);frame();assert.ok(trpRoot);
});
test("unidentifiable payloads do not clear or consume a current session",()=>{
    configured();request();delivered();const old=trdQueued;for(const data of [null,[],false,0,"bad",{},Object.assign([],{token:1,generation:trpGeneration})])binding(data);
    assert.equal(trdQueued,old);assert.ok(trdPending);frame();assert.ok(trpRoot);
});
test("matching rejected status or malformed metadata clears queue and owned request",()=>{
    configured();let token=0;for(const extra of [{status:"disconnected",points:[]},{status:2},{imagePath:null},{worldPath:2},{points:null},{points:{}},
        {points:[]},{points:[point()]},{points:Array.from({length:26},()=>point())}]){
        request(++token);delivered();delivered(extra);gone();assert.equal(trdPending,false);assert.equal(trdQueued,null);assert.equal(cancels.at(-1),token);
    }
});
test("point primitive/type/finite/source bounds fail before any display",()=>{
    configured();let token=0;
    for(const p of [null,[],{...point(),x:"3"},{...point(),y:null},{...point(),z:undefined},{...point(),x:NaN},
        {...point(),y:Infinity},{...point(),z:-Infinity},point(1000001,0,0),point(0,-1000001,0),
        {...point(),source:"native-journal"},{...point(),source:new String("the-traveler-owned-fixture")}]){
        request(++token);delivered({points:[point(),p]});gone();assert.equal(trdPending,false);
    }
});
test("25-point copy is bounded and independent of mutable source getters",()=>{
    configured();request();let reads=0;const points=Array.from({length:25},(_,i)=>({get x(){reads++;return i;},y:i,z:10,source:"the-traveler-owned-fixture"}));
    delivered({points});assert.equal(reads,25);points.push(point());frame();assert.equal(reads,25);assert.equal(trpPoints.length,25);
});
test("frozen source arrays and records are copied without mutation",()=>{
    configured();request();const data=Object.freeze([Object.freeze(point()),Object.freeze(point(2,3,4))]);delivered({points:data});frame();
    assert.deepEqual(trpPoints,data);assert.notEqual(trpPoints[0],data[0]);
});
test("reentrant native reply and frame stay queued during dispatch",()=>{
    configured();replyHook=()=>{delivered();frame();assert.equal(trpRoot,null);};request();
    assert.equal(trpRoot,null);assert.ok(trdQueued);frame();assert.ok(trpRoot);
});
test("reentrant frame during point getters cannot publish incomplete data",()=>{
    configured();request();const first={get x(){frame();assert.equal(trpRoot,null);return 100;},y:200,z:10,source:"the-traveler-owned-fixture"};
    delivered({points:[first,point(102,200,10)]});assert.equal(trpRoot,null);frame();assert.ok(trpRoot);
});
test("reentrant newer request during response cannot adopt older geometry",()=>{
    configured();request(1);const data=response();Object.defineProperty(data,"imagePath",{get(){request(2);return "novigrad";}});
    binding(data);assert.equal(trdToken,2);assert.equal(trdQueued,null);assert.ok(trdPending);frame();assert.equal(trpRoot,null);
    delivered();frame();assert.ok(trpRoot);assert.deepEqual(cancels,[1]);
});
test("expired queued response cancels pending WS token and draws nothing",()=>{
    configured();request();delivered();now=3001;frame();gone();assert.equal(trdPending,false);assert.deepEqual(cancels,[1]);
});
test("exact2sec boundary is accepted; backward/wrapped/invalid clocks fail closed",()=>{
    configured();request();delivered();now=3000;frame();assert.ok(trpRoot);
    for(const value of [999,-2147483648,NaN,Infinity]){now=1000;request(trdLastToken+1);delivered();now=value;frame();gone();}
});
test("stale responses after a new session never replace newer accepted route",()=>{
    configured();request(1);const old=response();request(2);delivered();frame();const root=trpRoot;binding(old);binding({...old,status:"error"});
    assert.equal(trpRoot,root);assert.deepEqual(cancels,[1]);
});
test("map settings/area/reinitialization cancel and invalidate queued geometry",()=>{
    configured();request(1);const old=response();delivered();settings("newarea");gone();assert.deepEqual(cancels,[1]);binding(old);frame();gone();
    request(2);delivered();invalidate();gone();assert.deepEqual(cancels,[1,2]);assert.equal(GetTravelerRouteProbeGeneration(),0);
});
test("unexpected generation change or native load/layer transition clears pending request",()=>{
    for(const transition of [()=>{trpGeneration++;},()=>{m_loadingState=true;},()=>{hubLayer=false;},()=>{stage=null;}]){
        reset();configured();request();delivered();transition();frame();gone();assert.deepEqual(cancels,[1]);
        m_loadingState=false;hubLayer=true;
    }
});
test("close/unload removes only owned listeners and ignores late data",()=>{
    configured();request();const old=response();delivered();close();gone();assert.deepEqual(cancels,[1]);assert.equal(trdActive,false);
    binding(old);request(2);frame();gone();assert.equal(nativeRequests().length,1);assert.equal(listeners.get("removed").has(trdRemoved),false);
    trdInit();configured();request(3);delivered();trdRemoved.call(menu,{target:{}});assert.ok(trdPending);
    trdRemoved.call(menu,{target:menu});gone();assert.equal(trdActive,false);assert.deepEqual(cancels,[1,2,3]);
});
test("fresh accepted nonce reports exact rejection and cancels context once",()=>{
    for(const [reject,reason] of [[()=>{trdActive=false;},"inactive"],[()=>{stage=null;},"stage_unavailable"],
        [()=>{m_loadingState=true;},"loading"],[()=>{hubLayer=false;},"wrong_layer"],
        [()=>{now=NaN;},"invalid_clock"],[()=>{trpGeneration=2147483647;},"map_configuration_unavailable"]]){
        reset();configured();reject();request(7);assert.deepEqual(cancels,[7]);assert.deepEqual(rejections,[[7,reason]]);
        assert.equal(nativeRequests().length,0);assert.equal(trdPending,false);m_loadingState=false;hubLayer=true;
    }
    reset();configured();request(1,"");request(2,"world",0,0);request(3,"world",3,0);
    assert.deepEqual(cancels,[1,2,3]);assert.deepEqual(rejections,[[1,"invalid_world"],[2,"invalid_target"],[3,"invalid_target"]]);
    request(4);request(4);request(3);assert.deepEqual(cancels,[1,2,3]);assert.equal(trdToken,4);assert.ok(trdPending);
    assert.equal(rejections.length,3);
});
test("explicit settings restore configuration after native area binding arrives late",()=>{
    configured();settings("novigrad");invalidate();assert.equal(trpConfigured,false);assert.equal(nativeRequests().length,0);
    request(1,"levels/test/test.w2w",2,0,8192.75,2048,"novigrad");
    assert.ok(trpConfigured);assert.equal(trpMapSize,8192);assert.equal(trpTextureSize,2048);assert.equal(trpArea,"novigrad");
    assert.equal(rejections.length,0);assert.equal(nativeRequests().length,1);delivered();frame();assert.ok(trpRoot);
    // A later genuine area transition still cancels this request/overlay.
    request(2);delivered();invalidate();gone();assert.deepEqual(cancels,[2]);
});
test("actual composed configUI native-call then cached area binding invalidates settings, explicit request restores",()=>{
    mcHubMap.SetMapSettings=()=>{};mcHubMap.setCurrentAreaId=()=>{};
    nativeInit=()=>{areaCache=42;SetMapSettings(4096,4,1024,0,4,"novigrad",false,1);assert.ok(trpConfigured);};
    composedNativeConfigUI();assert.equal(trpConfigured,false);assert.equal(nativeRequests().length,0);
    request();assert.ok(trpConfigured);assert.equal(nativeRequests().length,1);delivered();frame();assert.ok(trpRoot);
});
test("explicit map settings reject primitive type and projection envelope violations",()=>{
    configured();let token=0;
    for(const value of [null,"4096",NaN,Infinity,-1,0,0.99,2147483648]){
        request(++token,"world",2,0,value);assert.deepEqual(rejections.at(-1),[token,"invalid_map_size"]);
    }
    for(const value of [null,"1024",NaN,Infinity,-1,0,0.5,2147483648]){
        request(++token,"world",2,0,4096,value);assert.deepEqual(rejections.at(-1),[token,"invalid_texture_size"]);
    }
    for(const value of [null,1,"","x".repeat(513)]){
        request(++token,"world",2,0,4096,1024,value);assert.deepEqual(rejections.at(-1),[token,"invalid_image_path"]);
    }
    assert.equal(nativeRequests().length,0);assert.equal(cancels.length,token);assert.equal(rejections.length,token);
    request(++token,"world",-2,2,1,2147483647,"x");assert.equal(nativeRequests().length,1);
});
test("pan/zoom/dots use native source projection without forced camera state",()=>{
    configured();request();delivered();frame();const old=trpLine;const before=lineVertices();
    const circles=old.graphics.commands.filter(c=>c[0]==="circle");assert.deepEqual(circles,[["circle",...before[0],3.5],["circle",...before.at(-1),3.5]]);
    assert.equal(trpLine.mask,trpMask);container.matrix[4]=17;frame();assert.equal(trpLine,old);assert.deepEqual(lineVertices(),before.map(([x,y])=>[x+17,y]));
    assert.equal(container.matrix[0],1);assert.equal(mcVisibleArea.graphics.clears,0);
});
test("stage receipts locate native publication boundaries without claiming rendering",()=>{
    configured();request();delivered();assert.ok(receipts.some(r=>r.includes("|stage=received_matching|records_type=object|array=true|count=3")));
    assert.ok(receipts.some(r=>r.includes("|stage=queued|count=3")));assert.ok(!receipts.some(r=>r.includes("|stage=frame_consumed|")));
    frame();for(const stage of ["request_dispatched","receive_called","received_matching","queued","frame_consumed","display_attached","draw_commands_issued"])
        assert.equal(receipts.filter(r=>r.includes("|stage="+stage+"|")).length,1);
    assert.ok(GetTravelerRouteProbeStatus().includes("|viewport_aabb_intersection=1|"));
    assert.ok(GetTravelerRouteProbeStatus().includes("|root_visible=true|root_alpha=1|hub_visible=true|hub_alpha=1"));
    assert.ok(!receipts.some(r=>r.includes("rendered_verified")||r.includes("worldPath=")||r.includes("points=")));
    assert.ok(receipts.every(r=>r.length<1024));
});
test("callback entry receipt reads no payload getter and invalid primitive identity remains bounded",()=>{
    configured();request();const payload={get token(){assert.ok(receipts.at(-1).includes("|stage=receive_called|pending=true|data_type=object|array=false"));return "1";},generation:trpGeneration};
    binding(payload);assert.ok(GetTravelerRouteProbeStatus().includes("reason=invalid_identity_type_or_value|token_type=string|generation_type=number"));
    assert.ok(trdPending);assert.equal(trdQueued,null);assert.deepEqual(cancels,[]);
    binding(null);assert.ok(GetTravelerRouteProbeStatus().includes("|stage=receive_called|pending=true|data_type=object|array=false"));
    binding([]);assert.ok(GetTravelerRouteProbeStatus().includes("|data_type=object|array=true"));assert.ok(trdPending);
    delivered();frame();assert.ok(trpRoot);
});
test("foreign identity receipt preserves current queue and route without serializing input",()=>{
    configured();request();delivered();const queue=trdQueued;
    delivered({token:2});assert.ok(GetTravelerRouteProbeStatus().includes("reason=foreign_identity"));
    assert.equal(trdQueued,queue);assert.ok(trdPending);assert.deepEqual(cancels,[]);frame();const root=trpRoot;
    binding({token:999999,generation:1});assert.equal(trpRoot,root);assert.ok(GetTravelerRouteProbeStatus().includes("pending=false"));
    for(let i=0;i<100;i++)binding({token:"foreign",generation:"bad"});assert.equal(receipts.length,16);
    assert.ok(receipts.every(r=>!r.includes("999999")&&!r.includes("foreign|")&&!r.includes("bad|")&&r.length<1024));
});
test("receipts diagnose off-viewport projection and suppress identical-frame spam",()=>{
    configured();request();delivered();container.matrix[4]=10000;frame();
    assert.ok(GetTravelerRouteProbeStatus().includes("|viewport_aabb_intersection=0|"));const count=receipts.length;
    for(let i=0;i<1000;i++)frame();assert.equal(receipts.length,count);
    for(let i=0;i<100;i++){container.matrix[4]=(i%2)*10000;frame();}
    assert.equal(receipts.length,16);assert.ok(trpRoot);assert.equal(trpDiagnosticCount,16);
});
test("receipts explain malformed native Array wrapper, projection failure and lifetime cleanup",()=>{
    configured();request();delivered({points:{length:3}});assert.ok(GetTravelerRouteProbeStatus().includes("reason=response_metadata_or_count"));
    assert.ok(receipts.some(r=>r.includes("records_type=object|array=false|count=-1")));gone();
    request(2);delivered();mcHubMap.mcHubMapPinContainer.parent=null;frame();
    assert.ok(GetTravelerRouteProbeStatus().includes("reason=display_pin_parent"));gone();
    mcHubMap.mcHubMapPinContainer.parent=mcHubMap;request(3);delivered();frame();close();
    assert.ok(GetTravelerRouteProbeStatus().includes("|stage=clear|reason=close"));gone();
    request(4);assert.ok(GetTravelerRouteProbeStatus().includes("|stage=rejected|reason=inactive"));
});
console.log(`${passed} route request checks passed; ${failed} failed. AS3/native rendering not verified.`);
if(failed)process.exitCode=1;
'''

spec = importlib.util.spec_from_file_location("route_composer", root / "compose-route-probe.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
composed = args.source.read_bytes().decode("utf-8-sig")
for label, fragment in (("display", display_source), ("request", driver_source)):
    if composed.count(fragment) != 1:
        raise SystemExit("FAIL composed MapMenu does not contain exactly one current owned " + label + " fragment; source is out of sync")
if display_source + "\n" + driver_source + "\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;" not in composed:
    raise SystemExit("FAIL current owned fragments are not at the expected native composition seam")
for name in ("flash.display.Sprite", "flash.events.Event", "flash.geom.Point", "flash.geom.Rectangle", "flash.utils.getTimer"):
    assert "import " + name + ";" in composed, "Missing native import: " + name
if args.baseline:
    baseline = args.baseline.read_bytes().decode("utf-8-sig")
    expected, hashes = module.compose(baseline, display_source, driver_source)
    assert len(hashes) == 35 and module.planner_methods(composed) == module.planner_methods(baseline)
    assert expected == composed, "MapMenu differs from current owned fragments composed with the supplied baseline"
assert composed.count('"OnTravelerRouteProbeRequest"') == 1
assert composed.count('"map.traveler.route.probe"') == 1
assert 'trdCancel("map_settings");\n\t\t\tmcHubMap.SetMapSettings' in composed
assert 'trdCancel("reinitialize");\n            trpInvalidateMap();\n\t\t\tmcHubMap.ReinitializeMap' in composed
assert 'trdCancel("current_area");\n            trpInvalidateMap();\n\t\t\tmcHubMap.setCurrentAreaId' in composed
assert composed.count("            trdInit();") == 1
assert '            trdClose();\n            trpClose();\n\t\t\twpClose();' in composed



def native_method(name):
    match = re.search(r"(?:private|public|protected)\s+function\s+" + name + r"\s*\(", composed)
    start = composed.index("{", match.end())
    depth, end = 1, start + 1
    while depth:
        depth += (composed[end] == "{") - (composed[end] == "}")
        end += 1
    return composed[match.start():end]

config_start = composed.index("            trdInit();", composed.index("function configUI"))
config_end = composed.index("dispatchEvent( new GameEvent( GameEvent.REGISTER, 'map.current.area.id'", config_start)
config_end = composed.index(";", config_end) + 1
config_seam = composed[config_start:config_end]
assert config_seam.index('"OnConfigUI"') < config_seam.index("'map.current.area.id'")
native_seams = native_method("SetMapSettings") + "\n" + native_method("setCurrentArea") + "\nfunction composedNativeConfigUI(){\n" + config_seam + "\n}"

with tempfile.TemporaryDirectory(prefix="traveler-route-request-test-") as temporary:
    path = Path(temporary) / "route-request.cjs"
    path.write_text(preamble + "\n" + driver_boundaries + "\n" + as_to_js(display_source) + "\n" + as_to_js(driver_source) + "\n" + as_to_js(native_seams) + "\n" + tests)
    result = subprocess.run(["node", str(path)], capture_output=True, text=True)
    print(result.stdout, end="")
    if result.returncode:
        print(result.stderr, end="")
        raise SystemExit(result.returncode)


print("PASS actual MapMenu composition seams and current owned route fragments/protocol")
if args.baseline:
    print("PASS supplied private baseline: all35 wp methods preserved; exact current composition matches")
else:
    print("NOT RUN native baseline preservation proof: supply --baseline <private original v23 MapMenu.as>. Native rendering not verified.")

#!/usr/bin/env python3
"""Offline checks of the actual owned route library and WS -> AS bridge.

Reuses the existing local-route translator/native navigation fixtures. Native
annotations, field injection, Flash transport, and GUI lifetime need separate
official compilation and user-operated runtime verification.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from types import SimpleNamespace

import verify_local_route_probe as local

ROOT = Path(__file__).resolve().parent
BRIDGE_DECLARATIONS = [
    ("game/gui/r4guimanager.ws", "GetRootMenu", "import final function GetRootMenu() : CR4Menu;"),
    ("game/gui/menus/menu.ws", "GetSubMenu", "import function GetSubMenu() : CMenu;"),
    ("game/gui/flashScriptImports.ws", "GetMenuFlash", "import final function GetMenuFlash() : CScriptedFlashSprite;"),
    ("game/gui/flashScriptImports.ws", "GetMemberFlashFunction", "import final function GetMemberFlashFunction(memberName : string) : CScriptedFlashFunction;"),
    ("game/gui/flashScriptImports.ws", "InvokeSelfSevenArgs", "import final function InvokeSelfSevenArgs(arg0, arg1, arg2, arg3, arg4, arg5, arg6 : SFlashArg);"),
    ("game/gui/flashScriptImports.ws", "FlashArgInt", "import function FlashArgInt(value : int) : SFlashArg;"),
    ("game/gui/flashScriptImports.ws", "FlashArgString", "import function FlashArgString(value : string) : SFlashArg;"),
    ("game/gui/flashScriptImports.ws", "FlashArgNumber", "import function FlashArgNumber(value : float) : SFlashArg;"),
    ("game/gui/flashScriptImports.ws", "SetMemberFlashNumber", "import final function SetMemberFlashNumber(memberName : string, value : float);"),
    ("game/gui/flashScriptImports.ws", "GetLength", "import final function GetLength() : int;"),
    ("game/gui/flashScriptImports.ws", "SetFlashObject", "import final function SetFlashObject(key : string, value : CScriptedFlashObject, optional index : int);"),
    ("game/r4Game.ws", "GetMiniMapSize", "public function GetMiniMapSize(areaType : name) : float"),
    ("game/r4Game.ws", "GetMiniMapTextureSize", "public function GetMiniMapTextureSize(areaType : name) : int"),
    ("game/gui/menus/mapMenu.ws", "GetShownMapType", "function GetShownMapType() : name"),
]


def bridge_declaration_audit(root):
    result = []
    for relative, name, signature in BRIDGE_DECLARATIONS:
        path = root / "scripts" / relative
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
        assert re.sub(r"\s+", "", signature) in re.sub(r"\s+", "", text), "Native bridge signature mismatch: " + name
        match = re.search(r"\bfunction\s+" + name + r"\s*\(", text)
        assert match
        result.append({"file": relative, "symbol": name, "line": text.count("\n", 0, match.start())+1,
                       "sha256": hashlib.sha256(raw).hexdigest()})
    return result


class RouteResult:
    def __init__(self):
        self.status = local.WSString("")
        self.stage = local.WSString("")
        self.points = local.WSArray()
        self.nativeCalls = self.localMilliseconds = 0
        self.engineSeconds = self.length = 0.0


def solver_parity(source, original):
    """Compare all original algorithm/clock decisions after removing output code."""
    def normalize(text, result_mode):
        if result_mode:
            text = text[text.index("function traveler_map_route_budget_ok"):]
            text = text[:text.index("    // Return only the fully cached")]
            text = text.replace("traveler_map_route_budget_ok", "traveler_local_route_budget_ok")
            text = text.replace(", out result : TravelerMapRouteResult", "")
            text = text.replace(", result)", ")")
            text = text.replace("function traveler_map_route_solve_local(dx : int, dy : int) : TravelerMapRouteResult",
                                "exec function traveler_probe_local_route(dx : int, dy : int)")
            text = re.sub(r"^\s*(?:var result : TravelerMapRouteResult;|result\.\w+ = [^\n]*;)\s*$", "", text, flags=re.M)
            text = text.replace("return result;", "return;")
        else:
            text = text[text.index("function traveler_local_route_budget_ok"):]
            text = text[:text.index("    // Publish only the fully cached")]
            text = re.sub(r"^\s*LogChannel\([^\n]*;\s*$", "", text, flags=re.M)
        text = re.sub(r"//[^\n]*", "", text)
        return re.sub(r"\s+", "", text)
    assert normalize(source, True) == normalize(original, False), "Solver algorithm or budget decisions differ from proven local exec"
    assert source.count("result.points = route;") == 1
    assert source.index("result.points = route;") > source.index('"before_publish", result)')
    assert "LogChannel" not in source and "exec function" not in source


def translate_library(source):
    # Only adapt the two declaration headers to the existing translator. Calls,
    # branches, native queries, and result assignments remain actual source.
    code = source[source.index("function traveler_map_route_budget_ok"):]
    code = code.replace("traveler_map_route_budget_ok", "traveler_local_route_budget_ok")
    code = code.replace("function traveler_map_route_solve_local(dx : int, dy : int) : TravelerMapRouteResult",
                        "exec function traveler_probe_local_route(dx : int, dy : int)")
    code = code.replace(", out result : TravelerMapRouteResult", "")
    actual_ast = local.ast

    def parse(text):
        tree = actual_ast.parse(text)
        for function in tree.body:
            if isinstance(function, ast.FunctionDef) and function.name == "traveler_local_route_budget_ok":
                function.args.args.append(ast.arg(arg="result"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "result" and isinstance(node.value, ast.Constant) and node.value.value is None:
                node.value = ast.Call(func=ast.Name(id="RouteResult", ctx=ast.Load()), args=[], keywords=[])
        return tree

    local.ast = SimpleNamespace(parse=parse, fix_missing_locations=ast.fix_missing_locations)
    try:
        return local.translate(code)
    finally:
        local.ast = actual_ast


def run_solver(program, dx=2, dy=0, **options):
    expire = options.pop("local_expire_stages", None)
    env, logs, world, game = local.environment(program, **options)
    env["RouteResult"] = RouteResult
    if expire:
        guard = env["traveler_local_route_budget_ok"]
        def expire_stage(started, local_started, calls, capacity, stage, result):
            if str(stage) in expire:
                game.local_now = 1026
            return guard(started, local_started, calls, capacity, stage, result)
        env["traveler_local_route_budget_ok"] = expire_stage
    result = env["traveler_probe_local_route"](dx, dy)
    assert not logs, "Result library must not publish diagnostic geometry"
    assert result.nativeCalls == len(world.calls) <= 130
    if result.status != "complete":
        assert not result.points, "Failed solve leaked partial geometry"
    return result, world, game


def solver_checks(source, original):
    solver_parity(source, original)
    program = translate_library(source)
    cases = []
    options = [
        ("no_session", {"game_present": False}), ("no_session", {"player_present": False}),
        ("no_world", {"world_present": False}), ("center_unavailable", {"circles": {12: False}}),
        ("target_unavailable", {"heights": {14: (False, 10.05)}}),
        ("target_unavailable", {"heights": {14: (True, float("nan"))}}),
        ("target_unavailable", {"heights": {14: (True, 11.1)}}),
        ("target_unavailable", {"circles": {14: False}}),
        ("disconnected", {"allowed_edges": set()}),
        ("disconnected", {"allowed_edges": {(13, 12), (14, 13)}}),
        ("disconnected", {"heights": {14: (True, 10.8)}}),
        ("time_budget", {"costs": {("z", 0, None): (0.03, 0)}}),
        ("time_budget", {"costs": {("circle", 0, None): (0, 26)}, "engine_frozen": True}),
        ("time_budget", {"costs": {("line", 0, 1): (0, 26)}, "engine_frozen": True}),
        ("invalid_clock", {"engine_reads": {2: float("nan")}}),
        ("invalid_clock", {"engine_reads": {2: 9.0}}),
        ("invalid_clock", {"local_reads": {2: 999}}),
        ("invalid_clock", {"local_now": -1}),
    ]
    for expected, configuration in options:
        result, _, _ = run_solver(program, **configuration)
        assert result.status == expected, (configuration, result.status)
        cases.append(expected + " " + str(configuration))
    for dx, dy in [(0, 0), (3, 0), (-3, 0), (0, 3), (0, -3)]:
        result, world, _ = run_solver(program, dx, dy)
        assert result.status == "invalid_target" and not world.calls
        cases.append("signed target " + str((dx, dy)))
    for stage in ["dijkstra", "reconstruct", "before_publish"]:
        result, _, _ = run_solver(program, local_expire_stages={stage}, engine_frozen=True)
        assert result.status == "time_budget" and result.stage == stage and result.localMilliseconds == 26
        cases.append("no partial geometry on late local expiry: " + stage)
    _, _, baseline_game = run_solver(program)
    result, _, _ = run_solver(program, local_reads={baseline_game.local_count: 1026}, engine_frozen=True)
    assert result.status == "time_budget" and result.stage == "publish_measurement" and result.localMilliseconds == 26
    cases.append("final expiry reports actual final clock values")
    env, _, _, _ = local.environment(program)
    for calls, capacity in [(-1, False), (130, True), (131, False)]:
        result = RouteResult()
        assert env["traveler_local_route_budget_ok"](10.0, 1000, calls, capacity, "test", result) is False
        assert result.status == "call_cap" and result.nativeCalls == calls
    cases.append("capacity guard retains failure metadata and rejects a 131st call")
    for configuration, expected_nodes in [({}, [12, 13, 14]),
            ({"circles": {13: False}}, [12, 7, 8, 9, 14]),
            ({"heights": {13: (False, float("nan"))}}, [12, 7, 8, 9, 14]),
            ({"allowed_edges": {(12, 13), (13, 14)}}, [12, 13, 14])]:
        result, world, _ = run_solver(program, engine_frozen=True, **configuration)
        assert result.status == "complete"
        assert [world.node(point) for point in result.points] == expected_nodes
        assert 2 <= len(result.points) <= 25
        for point in result.points:
            assert point.Z == world.height(world.node(point))[1]
        for start, end in zip(result.points, result.points[1:]):
            assert world.results[world.node(start), world.node(end)] is True
        cases.append("original native XYZ/directed route " + str(expected_nodes))
    maximum = [12,13,8,7,6,11,16,17,18,19,14,9,4,3,2,1,0,5,10,15,20,21,22,23,24]
    result, world, _ = run_solver(program, 2, 2, allowed_edges=set(zip(maximum, maximum[1:])))
    assert result.status == "complete" and [world.node(point) for point in result.points] == maximum
    cases.append("25-point reconstruction")
    # Every successful/failed native observation must match the existing exec's
    # call trace. This tests the returned-library adaptation independently of logs.
    original_program = local.translate(original)
    for configuration in [{}, {"circles": {13: False}}, {"allowed_edges": set()},
                          {"costs": {("line", 0, 1): (0, 26)}, "engine_frozen": True}]:
        result, world, _ = run_solver(program, **configuration)
        logs, previous_world, _ = local.execute(original_program, **configuration)
        assert world.calls == previous_world.calls and world.results == previous_world.results
        assert str(result.status) == local.fields(logs[-1])["status"]
    cases.append("call/result parity against existing exec in four scenarios")
    for name, changed in [
        ("false edge adopted", source.replace("edgeAllowed[edge] = lineOk;", "edgeAllowed[edge] = true;")),
        ("endpoint Z ignored", source.replace("0.4f, false, false, false", "0.4f, false, true, false")),
        ("local budget removed", source.replace("localElapsed > 25", "localElapsed > 10000")),
    ]:
        try:
            solver_parity(changed, original)
        except AssertionError:
            cases.append("regression rejected: " + name)
        else:
            raise AssertionError("Solver mutation passed parity: " + name)
    return cases


def functions(source):
    """Read annotated owners and balanced function bodies from actual WS."""
    pattern = re.compile(r"(?:(@addMethod\((\w+)\))\s*)?((?:exec\s+)?(?:function|event)\s+(\w+)\([^)]*\)(?:\s*:\s*\w+)?\s*\{)")
    found = []
    for match in pattern.finditer(source):
        start = match.end() - 1
        end, depth = start + 1, 1
        while depth:
            depth += (source[end] == "{") - (source[end] == "}")
            end += 1
        found.append((match[2], match[4], source[match.start(3):end]))
    return found


def bridge_javascript(source):
    field_names = re.findall(r"@addField\(CR4GuiManager\)\s*private var (\w+)\s*:", source)
    assert len(field_names) == 9 and "saved" not in re.sub(r"//[^\n]*", "", source)
    owner_methods = {}
    parsed = functions(source)
    for owner, name, _ in parsed:
        if owner:
            owner_methods.setdefault(owner, set()).add(name)
    program = []
    for owner, name, code in parsed:
        code = re.sub(r"//[^\n]*", "", code).replace("exec function", "function").replace("event ", "function ")
        def declaration(match):
            kind = match[2]
            initial = {"int":"0", "bool":"false", "string":'""', "Vector":"new Vector()",
                       "TravelerMapRouteResult":"new RouteResult()"}.get(kind, "null")
            return "var " + ",".join(part.strip()+"="+initial for part in match[1].split(",")) + ";"
        code = re.sub(r"var ([\w, ]+)\s*:\s*(\w+)\s*;", declaration, code)
        code = re.sub(r":\s*(?:CR4MapMenu|CR4GuiManager|CWorld|CScriptedFlashFunction|int|float|bool|string|void)(?=[\s,)\{])", "", code)
        code = re.sub(r"\((CR4\w+)\)(\w+(?:\.\w+\(\))?)", lambda m:'cast("'+m[1]+'",'+m[2]+')', code)
        code = re.sub(r"(\d+)\.f\b", r"\1.0", code)
        code = re.sub(r"(\d+(?:\.\d+)?)f\b", r"\1", code)
        code = re.sub(r"\bNULL\b", "null", code)
        if owner:
            names = owner_methods[owner] | (set(field_names) if owner == "CR4GuiManager" else {"m_guiManager", "GetMenuFlashValueStorage", "IsCurrentAreaShown", "GetShownMapName", "GetShownMapType"})
            for member in sorted(names, key=len, reverse=True):
                code = re.sub(r"(?<![.\w])"+member+r"\b", "this."+member, code)
            code = code.replace("function this."+name, "function "+name)
            program.append(owner+".prototype."+name+" = "+code+";")
        else:
            program.append(code)
    assert len(parsed) == 16, "Unexpected bridge function set"
    return "\n".join(program)


BRIDGE_PREAMBLE = r'''
"use strict";
const assert=require("node:assert/strict");
class Vector{constructor(X=0,Y=0,Z=0){Object.assign(this,{X,Y,Z});}}
class WSArray extends Array{Size(){return this.length;}PushBack(value){this.push(value);}}
class RouteResult{constructor(status="",points=[]){this.status=status;this.stage="";this.points=new WSArray(...points);this.nativeCalls=0;this.engineSeconds=0;this.localMilliseconds=0;this.length=0;}}
const StrLen=value=>value.length,AbsF=Math.abs;
const FlashArgInt=value=>{assert.equal(typeof value,"number");return value;};
const FlashArgString=value=>{assert.equal(typeof value,"string");return value;};
const FlashArgNumber=value=>{assert.equal(typeof value,"number");return value;};
let publications,requests,logs,solverCalls,corridorCalls,scanCalls,solverResult,afterSolver,onPublish,theGame,thePlayer,gui,menu,world;
class FlashObject{
 constructor(){this.data={};} SetMemberFlashInt(key,value){this.data[key]=value;}
 SetMemberFlashString(key,value){this.data[key]=value;} SetMemberFlashNumber(key,value){this.data[key]=value;}
 SetMemberFlashArray(key,value){this.data[key]=value.data;}
}
class FlashArray{constructor(){this.data=[];}PushBackFlashObject(value){this.data.push(value.data);}GetLength(){return this.data.length;}}
class CR4Menu{constructor(child=null){this.child=child;this.visits=0;}GetSubMenu(){this.visits++;return this.child;}}
class CR4MapMenu extends CR4Menu{
 constructor(){super();this.imagePath="novigrad";this.current=true;this.driver=true;this.flash=true;this.area="AN_NMLandNovigrad";}
 IsCurrentAreaShown(){return this.current;}GetShownMapName(){return this.imagePath;}
 GetShownMapType(){return this.area;}
 GetMenuFlashValueStorage(){return {
  CreateTempFlashObject:()=>new FlashObject(),CreateTempFlashArray:()=>new FlashArray(),
  SetFlashObject:(event,value)=>{publications.push({event,data:structuredClone(value.data)});if(onPublish)onPublish();}};}
 GetMenuFlash(){return this.flash ? {GetMemberFlashFunction:name=>{
  assert.equal(name,"RequestTravelerRouteProbe");return this.driver ? {InvokeSelfSevenArgs:(...args)=>requests.push({menu:this,args})}:null;
 }}:null;}
}
class CR4GuiManager{constructor(){this.travelerMapRouteNonce=0;this.travelerMapRoutePendingToken=0;this.travelerMapRoutePendingMap=null;this.travelerMapRoutePendingWorld=null;this.travelerMapRoutePendingWorldPath="";this.travelerMapRoutePendingDX=0;this.travelerMapRoutePendingDY=0;this.travelerMapRoutePendingCorridor=false;this.travelerMapRoutePendingScan=false;}GetRootMenu(){return this.root;}}
function cast(name,value){return value instanceof ({CR4Menu,CR4MapMenu,CR4GuiManager}[name]) ? value:null;}
function LogChannel(channel,text){assert.equal(channel,"TheTravelerProbe");assert.ok(text.includes("ground_verified=false"));logs.push(text);}
function traveler_map_route_solve_local(dx,dy){solverCalls.push([dx,dy]);if(afterSolver)afterSolver();return solverResult;}
function traveler_map_route_solve_corridor(hx,hy){corridorCalls.push([hx,hy]);if(afterSolver)afterSolver();return solverResult;}
function traveler_map_route_solve_corridor_scan(){scanCalls.push([]);if(afterSolver)afterSolver();return solverResult;}
function gameFixture(){return {mapSize:10000,textureSize:1024,GetGuiManager:()=>gui,GetWorld:()=>world,
 GetMiniMapSize(area){assert.equal(area,menu.area);return this.mapSize;},
 GetMiniMapTextureSize(area){assert.equal(area,menu.area);return this.textureSize;}};}
function reset(){publications=[];requests=[];logs=[];solverCalls=[];corridorCalls=[];scanCalls=[];afterSolver=onPublish=null;
 solverResult=new RouteResult("complete",[new Vector(1,2,3),new Vector(3,2,3)]);solverResult.nativeCalls=130;solverResult.engineSeconds=0.01;solverResult.localMilliseconds=1;
 gui=new CR4GuiManager();menu=new CR4MapMenu();menu.m_guiManager=gui;gui.root=new CR4Menu(menu);
 world={path:"levels/novigrad/novigrad.w2w",GetDepotPath(){return this.path;}};
 theGame=gameFixture();thePlayer={};}
function begin(dx=2,dy=0){traveler_probe_map_route(dx,dy);return requests.at(-1)?.args[0];}
function beginCorridor(hx=1,hy=0){traveler_probe_map_corridor(hx,hy);return requests.at(-1)?.args[0];}
function beginScan(){traveler_probe_map_scan();return requests.at(-1)?.args[0];}
function deliver(token=begin(),generation=7,imagePath="novigrad",worldPath=world.GetDepotPath(),dx=2,dy=0){menu.OnTravelerRouteProbeRequest(token,generation,imagePath,worldPath,dx,dy);return publications.at(-1).data;}
function cleared(){assert.equal(gui.travelerMapRoutePendingToken,0);assert.equal(gui.travelerMapRoutePendingMap,null);assert.equal(gui.travelerMapRoutePendingWorld,null);assert.equal(gui.travelerMapRoutePendingWorldPath,"");assert.equal(gui.travelerMapRoutePendingCorridor,false);assert.equal(gui.travelerMapRoutePendingScan,false);}
let passed=0,failed=0;
function test(name,fn){reset();try{fn();passed++;console.log("PASS "+name);}catch(error){failed++;console.error("FAIL "+name+": "+error.message);}}
'''


BRIDGE_TESTS = r'''
test("explicit exec uses only already-open map and primitive invocation",()=>{
 const token=begin();assert.equal(token,1);assert.deepEqual(requests[0].args,[1,world.path,2,0,10000,1024,"novigrad"]);assert.equal(requests[0].menu,menu);assert.equal(solverCalls.length,0);
});
test("each explicit invocation receives fresh shown-map dimensions and image key",()=>{
 begin();theGame.mapSize=4096;theGame.textureSize=2048;menu.imagePath="native-new-image-key";begin(-2,1);
 assert.deepEqual(requests.at(-1).args,[2,world.path,-2,1,4096,2048,"native-new-image-key"]);
 assert.equal(solverCalls.length,0);
});
test("invalid native map settings reject and release context before Flash entry",()=>{
 for(const invalid of [{mapSize:NaN},{mapSize:Infinity},{mapSize:0},{mapSize:-1},{mapSize:2147483648},
  {textureSize:0},{textureSize:-1},{imagePath:""},{imagePath:"x".repeat(1025)}]){
  reset();if(Object.hasOwn(invalid,"imagePath"))menu.imagePath=invalid.imagePath;else Object.assign(theGame,invalid);
  begin();assert.equal(requests.length,0);assert.equal(solverCalls.length,0);assert.equal(gui.travelerMapRouteNonce,1);cleared();
  assert.ok(logs.at(-1).includes("MAP_ROUTE_REJECT|token=1|reason=invalid_settings|"));
 }
});
test("missing game/player/gui/world/map/driver cannot allocate or solve",()=>{
 for(const missing of ["game","player","gui","world","map","driver","flash"]){
  reset();if(missing==="game")theGame=null;if(missing==="player")thePlayer=null;
  if(missing==="gui")theGame.GetGuiManager=()=>null;if(missing==="world")theGame.GetWorld=()=>null;
  if(missing==="map")gui.root=null;if(missing==="driver")menu.driver=false;if(missing==="flash")menu.flash=false;
  begin();assert.equal(gui.travelerMapRouteNonce,0,missing);assert.equal(requests.length,0);assert.equal(solverCalls.length,0);
 }
});
test("menu lookup terminates within eight nodes including cycles",()=>{
 const nodes=Array.from({length:9},()=>new CR4Menu());nodes.forEach((n,i)=>n.child=nodes[i+1]??menu);gui.root=nodes[0];begin();
 assert.equal(requests.length,0);assert.equal(nodes.reduce((sum,n)=>sum+n.visits,0),8);
 gui.root=nodes[0];nodes[0].child=nodes[0];begin();assert.ok(nodes[0].visits<=9);
});
test("token advances across map instances without reusing or saving it",()=>{
 assert.equal(begin(),1);const old=menu;menu=new CR4MapMenu();menu.m_guiManager=gui;gui.root=new CR4Menu(menu);assert.equal(begin(-2,0),2);
 old.OnTravelerRouteProbeCancel(1);assert.equal(gui.travelerMapRoutePendingToken,2);assert.equal(gui.travelerMapRoutePendingMap,menu);
 menu.OnTravelerRouteProbeCancel(2);cleared();assert.equal(gui.travelerMapRouteNonce,2);assert.equal(begin(),3);
});
test("counter exhaustion/negative state fails closed",()=>{
 for(const value of [2147483647,-1]){reset();gui.travelerMapRouteNonce=value;begin();assert.equal(requests.length,0);assert.equal(solverCalls.length,0);}
});
test("valid response preserves original XYZ and consumes pending references",()=>{
 const data=deliver();assert.deepEqual(data,{token:1,generation:7,imagePath:"novigrad",worldPath:world.path,status:"ok",points:[
  {x:1,y:2,z:3,source:"the-traveler-owned-fixture"},{x:3,y:2,z:3,source:"the-traveler-owned-fixture"}]});
 assert.equal(publications[0].event,"map.traveler.route.probe");assert.deepEqual(solverCalls,[[2,0]]);cleared();
 assert.equal(logs.filter(line=>line.startsWith("MAP_ROUTE_RESULT|")).length,1);
 assert.ok(logs.at(-1).includes("|status=ok|point_count=2|native_calls=130|"));
});
test("token replay and superseded request cannot solve or clear new intent",()=>{
 const old=begin();const current=begin();let data=deliver(old);assert.equal(data.status,"stale_request");assert.deepEqual(data.points,[]);
 assert.equal(gui.travelerMapRoutePendingToken,current);assert.equal(solverCalls.length,0);data=deliver(current);assert.equal(data.status,"ok");
 data=deliver(current);assert.equal(data.status,"stale_request");assert.equal(solverCalls.length,1);
});
test("changed target/world or originating menu rejects exact-intent mismatch",()=>{
 for(const change of ["target","path","world-handle","menu-handle"]){
  reset();const token=begin();let dx=2,path=world.path;
  if(change==="target")dx=-2;if(change==="path")path="levels/other/other.w2w";
  if(change==="world-handle")world={...world};if(change==="menu-handle")menu=new CR4MapMenu();
  const data=deliver(token,7,"novigrad",path,dx,0);assert.notEqual(data.status,"ok");assert.deepEqual(data.points,[]);assert.equal(solverCalls.length,0);
 }
});
test("map image/current-area/root changes reject before native query",()=>{
 for(const change of ["image","area","root"]){reset();const token=begin();
  if(change==="image")menu.imagePath="skellige";if(change==="area")menu.current=false;if(change==="root")gui.root=null;
  const data=deliver(token);assert.equal(data.status,"map_mismatch");assert.deepEqual(data.points,[]);assert.equal(solverCalls.length,0);cleared();}
});
test("invalid numeric IDs/target and bounded strings publish empty rejection",()=>{
 for(const args of [[0,7,"novigrad",world.path,2,0],[1,0,"novigrad",world.path,2,0],
  [1,7,"",world.path,2,0],[1,7,"novigrad","x".repeat(1025),2,0],[1,7,"novigrad",world.path,3,0],[1,7,"novigrad",world.path,0,0]]){
  reset();begin();const data=deliver(...args);assert.notEqual(data.status,"ok");assert.deepEqual(data.points,[]);assert.equal(solverCalls.length,0);
  assert.ok(logs.at(-1).includes("|point_count=0|native_calls=0|"));
 }
});
test("post-solver token/map/world/session changes suppress every point",()=>{
 for(const change of ["token","image","area","root","path","world","game","player"]){
  reset();const token=begin();afterSolver=()=>{
   if(change==="token")begin();if(change==="image")menu.imagePath="skellige";if(change==="area")menu.current=false;
   if(change==="root")gui.root=null;if(change==="path")world.path="levels/other/other.w2w";
   if(change==="world")world={...world};if(change==="game")theGame=null;if(change==="player")thePlayer=null;
  };
  const data=deliver(token);assert.notEqual(data.status,"ok",change);assert.deepEqual(data.points,[],change);
  if(change==="token")assert.equal(gui.travelerMapRoutePendingToken,2);
  else cleared();
 }
});
test("solver failure or malformed complete geometry never publishes partial points",()=>{
 for(const result of [new RouteResult("disconnected"),new RouteResult("time_budget"),new RouteResult("complete",[]),
  new RouteResult("complete",[new Vector(),new Vector(NaN,2,3)]),
  new RouteResult("complete",Array.from({length:26},()=>new Vector())),
  new RouteResult("complete",[new Vector(),new Vector(1,2,1000001)])]){
  reset();solverResult=result;const data=deliver();assert.notEqual(data.status,"ok");assert.deepEqual(data.points,[]);cleared();
 }
});
test("matching cancellation clears once while foreign cancellation is inert",()=>{
 const token=begin();menu.OnTravelerRouteProbeCancel(token+1);assert.equal(gui.travelerMapRoutePendingToken,token);
 menu.OnTravelerRouteProbeCancel(token);cleared();const data=deliver(token);assert.equal(data.status,"stale_request");assert.equal(solverCalls.length,0);
});
test("known AS rejection reasons produce bounded receipts and matching cleanup",()=>{
 for(const reason of ["inactive","stage_unavailable","wrong_layer","loading","invalid_world","invalid_target",
  "invalid_map_size","invalid_texture_size","invalid_image_path","invalid_clock","map_configuration_unavailable"]){
  reset();const token=begin();menu.OnTravelerRouteProbeRejected(token,reason);cleared();
  assert.ok(logs.at(-1).includes("|reason="+reason+"|"));assert.equal(solverCalls.length,0);
 }
});
test("foreign/replayed rejection cannot clear current pending intent",()=>{
 const old=begin(),current=begin();menu.OnTravelerRouteProbeRejected(old,"loading");
 assert.equal(gui.travelerMapRoutePendingToken,current);assert.equal(gui.travelerMapRoutePendingMap,menu);
 menu.OnTravelerRouteProbeRejected(current,"unknown\n".repeat(1000));cleared();
 assert.ok(logs.at(-1).includes("|reason=invalid_reason|"));assert.ok(logs.at(-1).length<120);
});
test("cancellation uses originating GUI even after session/GUI replacement",()=>{
 const token=begin();const original=gui;theGame=null;menu.OnTravelerRouteProbeCancel(token);cleared();
 theGame=gameFixture();assert.equal(begin(),token+1);
 gui=new CR4GuiManager();menu.OnTravelerRouteProbeCancel(token+1);
 assert.equal(original.travelerMapRoutePendingMap,null);assert.equal(original.travelerMapRouteNonce,token+1);
});
test("publication reentrancy preserves a newer pending request",()=>{
 const old=begin();onPublish=()=>{onPublish=null;begin(-2,0);};const data=deliver(old);
 assert.equal(data.status,"ok");assert.equal(gui.travelerMapRoutePendingToken,2);assert.equal(gui.travelerMapRoutePendingDX,-2);
});
test("GUI replacement during solve releases only old originating context",()=>{
 const old=gui,token=begin();afterSolver=()=>{gui=new CR4GuiManager();gui.root=new CR4Menu(menu);};
 const data=deliver(token);assert.equal(data.status,"stale_request");assert.deepEqual(data.points,[]);
 assert.equal(old.travelerMapRoutePendingMap,null);assert.equal(old.travelerMapRoutePendingWorld,null);assert.equal(gui.travelerMapRouteNonce,0);
});
test("corridor command accepts only four strict headings and allocates no invalid request",()=>{
 for(const [hx,hy] of [[0,0],[2,0],[-2,0],[1,1],[0,2],[0,-2],[.5,0]]){
  reset();beginCorridor(hx,hy);assert.equal(gui.travelerMapRouteNonce,0);assert.equal(requests.length,0);
  assert.equal(corridorCalls.length,0);assert.equal(solverCalls.length,0);cleared();
 }
 for(const [hx,hy] of [[1,0],[-1,0],[0,1],[0,-1]]){
  reset();const token=beginCorridor(hx,hy);assert.equal(token,1);
  assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,token),true);
  assert.deepEqual(requests[0].args,[1,world.path,hx,hy,10000,1024,"novigrad"]);
  assert.equal(corridorCalls.length,0);assert.equal(solverCalls.length,0);
 }
});
test("corridor mode belongs to exact current map nonce and matching finish only",()=>{
 const token=beginCorridor();const foreign=new CR4MapMenu();
 assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,token),true);
 for(const [map,id] of [[foreign,token],[menu,0],[menu,token-1],[menu,token+1]]){
  assert.equal(gui.TravelerMapRouteIsCorridorRequest(map,id),false);gui.TravelerMapRouteFinishRequest(map,id);
  assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,token),true);
 }
 gui.TravelerMapRouteFinishRequest(menu,token);cleared();
});
test("short request resets mode and foreign old cancellation preserves newer corridor",()=>{
 const first=beginCorridor(),short=begin(1,0);assert.equal(gui.travelerMapRoutePendingCorridor,false);
 const data=deliver(short,7,"novigrad",world.path,1,0);assert.equal(data.status,"ok");
 assert.deepEqual(solverCalls,[[1,0]]);assert.deepEqual(corridorCalls,[]);
 const next=beginCorridor(0,-1);menu.OnTravelerRouteProbeCancel(first);
 assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,next),true);
 menu.OnTravelerRouteProbeCancel(next);cleared();
});
test("invalid heading or exhausted nonce cannot relabel an existing short request",()=>{
 const token=begin();const nextNonce=gui.travelerMapRouteNonce;
 assert.equal(gui.TravelerMapRouteBeginCorridorRequest(menu,world,1,1),0);
 assert.equal(gui.travelerMapRouteNonce,nextNonce);assert.equal(gui.travelerMapRoutePendingToken,token);
 assert.equal(gui.travelerMapRoutePendingCorridor,false);
 gui.travelerMapRouteNonce=2147483647;beginCorridor();assert.equal(requests.length,1);
 assert.equal(gui.travelerMapRoutePendingCorridor,false);
});
test("BeginCorridor cannot adopt a reentrant newer token returned by BeginRequest",()=>{
 const original=gui.TravelerMapRouteBeginRequest;
 gui.TravelerMapRouteBeginRequest=function(map,w,hx,hy){
  original.call(this,map,w,hx,hy);return original.call(this,map,w,2,0);
 };
 assert.equal(gui.TravelerMapRouteBeginCorridorRequest(menu,world,1,0),0);
 assert.equal(gui.travelerMapRouteNonce,2);assert.equal(gui.travelerMapRoutePendingDX,2);
 assert.equal(gui.travelerMapRoutePendingCorridor,false);
});
test("corridor keeps missing-session/map/settings guards and matching rejection cleanup",()=>{
 for(const missing of ["game","player","gui","world","map","driver","flash"]){
  reset();if(missing==="game")theGame=null;if(missing==="player")thePlayer=null;
  if(missing==="gui")theGame.GetGuiManager=()=>null;if(missing==="world")theGame.GetWorld=()=>null;
  if(missing==="map")gui.root=null;if(missing==="driver")menu.driver=false;if(missing==="flash")menu.flash=false;
  beginCorridor();assert.equal(gui.travelerMapRouteNonce,0);assert.equal(requests.length,0);cleared();
 }
 reset();theGame.mapSize=NaN;beginCorridor();assert.equal(requests.length,0);cleared();
});
test("actual corridor solver fixtures publish exact native XYZ length and bounded point diagnostics",()=>{
 for(const fixture of REAL_CORRIDOR_FIXTURES){
  reset();solverResult=new RouteResult(fixture.status,fixture.points.map(p=>new Vector(p.X,p.Y,p.Z)));
  Object.assign(solverResult,{length:fixture.length,nativeCalls:fixture.nativeCalls,engineSeconds:fixture.engineSeconds,localMilliseconds:fixture.localMilliseconds});
  const [hx,hy]=fixture.heading,token=beginCorridor(hx,hy),data=deliver(token,7,"novigrad",world.path,hx,hy);
  assert.equal(data.status,"ok");assert.deepEqual(corridorCalls,[[hx,hy]]);assert.deepEqual(solverCalls,[]);
  assert.deepEqual(data.points,fixture.points.map(p=>({x:p.X,y:p.Y,z:p.Z,source:"the-traveler-owned-fixture"})));
  const summary=logs.find(s=>s.startsWith("MAP_ROUTE_RESULT|"));
  assert.ok(summary.includes("|probe=corridor|path_length="+fixture.length+"|"));
  const first=fixture.points[0],last=fixture.points.at(-1);
  assert.ok(summary.includes("|source_xy="+first.X+","+first.Y+"|target_xy="+last.X+","+last.Y+"|heading="+hx+","+hy+"|"));
  const rows=logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|"));assert.equal(rows.length,fixture.points.length);assert.ok(rows.length<=24);
  rows.forEach((row,index)=>assert.ok(row.includes("|index="+index+"|x="+fixture.points[index].X+"|y="+fixture.points[index].Y+"|z="+fixture.points[index].Z+"|")));
  cleared();
 }
});
test("short solver retains old25 point acceptance and emits no corridor point rows",()=>{
 solverResult=new RouteResult("complete",Array.from({length:25},(_,i)=>new Vector(i,2,3)));
 const data=deliver();assert.equal(data.status,"ok");assert.equal(data.points.length,25);
 assert.deepEqual(corridorCalls,[]);assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,0);
 assert.ok(logs.find(s=>s.startsWith("MAP_ROUTE_RESULT|")).includes("|probe=short|"));
});
test("corridor rejects25 points or failed solve without partial or diagnostic geometry",()=>{
 for(const result of [new RouteResult("complete",Array.from({length:25},()=>new Vector())),new RouteResult("disconnected")]){
  reset();solverResult=result;const token=beginCorridor(),data=deliver(token,7,"novigrad",world.path,1,0);
  assert.notEqual(data.status,"ok");assert.deepEqual(data.points,[]);
  assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,0);cleared();
 }
});
test("mode mutation after either solver rejects publication of otherwise complete geometry",()=>{
 for(const corridor of [false,true]){
  reset();const token=corridor?beginCorridor():begin(1,0);
  afterSolver=()=>{gui.travelerMapRoutePendingCorridor=!corridor;};
  const data=deliver(token,7,"novigrad",world.path,1,0);
  assert.equal(data.status,"probe_mode_changed");assert.deepEqual(data.points,[]);
  assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,0);cleared();
 }
});
test("corridor post-solve context loss and cancellation cannot leak points",()=>{
 for(const change of ["game","player","world","image","cancel"]){
  reset();const token=beginCorridor();afterSolver=()=>{
   if(change==="game")theGame=null;if(change==="player")thePlayer=null;if(change==="world")world={...world};
   if(change==="image")menu.imagePath="other";if(change==="cancel")menu.OnTravelerRouteProbeCancel(token);
  };
  const data=deliver(token,7,"novigrad",world.path,1,0);assert.notEqual(data.status,"ok");assert.deepEqual(data.points,[]);
  assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,0);cleared();
 }
});
test("corridor stale request and newer reentrant solve preserve newer mode and nonce",()=>{
 const old=beginCorridor(),current=beginCorridor(0,1);let data=deliver(old,7,"novigrad",world.path,1,0);
 assert.equal(data.status,"stale_request");assert.equal(corridorCalls.length,0);
 assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,current),true);
 afterSolver=()=>{afterSolver=null;beginCorridor(-1,0);};
 data=deliver(current,7,"novigrad",world.path,0,1);assert.equal(data.status,"stale_request");assert.deepEqual(data.points,[]);
 assert.equal(gui.travelerMapRoutePendingToken,3);assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,3),true);
});
test("short publication callback creating corridor leaves new mode owned by new nonce",()=>{
 const token=begin();onPublish=()=>{onPublish=null;beginCorridor(0,-1);};
 const data=deliver(token);assert.equal(data.status,"ok");
 assert.equal(gui.travelerMapRoutePendingToken,2);assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,2),true);
 assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,0);
});
test("scan binds fresh corridor mode to exact map nonce and descriptor only",()=>{
 const token=beginScan();assert.equal(token,1);
 assert.deepEqual(requests[0].args,[1,world.path,1,0,10000,1024,"novigrad"]);
 assert.equal(gui.TravelerMapRouteIsScanRequest(menu,token),true);
 assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,token),true);
 for(const [map,id] of [[new CR4MapMenu(),token],[menu,0],[menu,token+1]]){
  assert.equal(gui.TravelerMapRouteIsScanRequest(map,id),false);gui.TravelerMapRouteFinishRequest(map,id);
  assert.equal(gui.TravelerMapRouteIsScanRequest(menu,token),true);
 }
 assert.deepEqual(scanCalls,[]);gui.TravelerMapRouteFinishRequest(menu,token);cleared();
});
test("new short or single-corridor request resets scan mode without accepting stale cancellation",()=>{
 const first=beginScan(),short=begin(1,0);assert.equal(gui.travelerMapRoutePendingScan,false);assert.equal(gui.travelerMapRoutePendingCorridor,false);
 const next=beginScan(),single=beginCorridor(0,1);assert.equal(gui.travelerMapRoutePendingScan,false);assert.equal(gui.travelerMapRoutePendingCorridor,true);
 menu.OnTravelerRouteProbeCancel(first);menu.OnTravelerRouteProbeCancel(next);
 assert.equal(gui.travelerMapRoutePendingToken,single);assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,single),true);
 assert.equal(gui.TravelerMapRouteIsScanRequest(menu,single),false);
});
test("BeginScan cannot relabel a newer reentrant corridor token",()=>{
 const original=gui.TravelerMapRouteBeginCorridorRequest;
 gui.TravelerMapRouteBeginCorridorRequest=function(map,w,hx,hy){
  original.call(this,map,w,hx,hy);return original.call(this,map,w,0,1);
 };
 assert.equal(gui.TravelerMapRouteBeginScanRequest(menu,world),0);
 assert.equal(gui.travelerMapRoutePendingToken,2);assert.equal(gui.travelerMapRoutePendingDY,1);
 assert.equal(gui.travelerMapRoutePendingScan,false);assert.equal(gui.travelerMapRoutePendingCorridor,true);
});
test("scan missing session/driver/settings and exhausted nonce cannot solve or leak mode",()=>{
 for(const missing of ["game","player","gui","world","map","driver","flash"]){
  reset();if(missing==="game")theGame=null;if(missing==="player")thePlayer=null;
  if(missing==="gui")theGame.GetGuiManager=()=>null;if(missing==="world")theGame.GetWorld=()=>null;
  if(missing==="map")gui.root=null;if(missing==="driver")menu.driver=false;if(missing==="flash")menu.flash=false;
  beginScan();assert.equal(gui.travelerMapRouteNonce,0);assert.deepEqual(scanCalls,[]);assert.deepEqual(requests,[]);cleared();
 }
 reset();theGame.mapSize=NaN;beginScan();assert.deepEqual(requests,[]);cleared();
 reset();gui.travelerMapRouteNonce=2147483647;beginScan();assert.deepEqual(requests,[]);cleared();
});
test("invalid corridor heading leaves an existing scan mode and nonce intact",()=>{
 const token=beginScan();beginCorridor(1,1);
 assert.equal(gui.travelerMapRoutePendingToken,token);assert.equal(gui.TravelerMapRouteIsScanRequest(menu,token),true);
 assert.equal(requests.length,1);assert.deepEqual(scanCalls,[]);
});
test("scanner selection uses actual returned XYZ without relabeling descriptor as chosen heading",()=>{
 const token=beginScan();solverResult=new RouteResult("complete",[new Vector(10,20,3),new Vector(10,34,3)]);
 solverResult.length=14;solverResult.stage="before_publish";
 const data=deliver(token,7,"novigrad",world.path,1,0);
 assert.equal(data.status,"ok");assert.deepEqual(scanCalls,[[]]);assert.deepEqual(solverCalls,[]);assert.deepEqual(corridorCalls,[]);
 assert.deepEqual(data.points.map(p=>[p.x,p.y,p.z]),[[10,20,3],[10,34,3]]);
 const summary=logs.find(s=>s.startsWith("MAP_ROUTE_RESULT|"));
 assert.ok(summary.includes("|probe=scan|path_length=14|source_xy=10,20|target_xy=10,34|request_heading=1,0|"));
 assert.ok(!summary.includes("|heading="));assert.ok(summary.includes("|solver_status=complete|solver_stage=before_publish|"));
 assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,2);cleared();
});
test("actual scanner source selects each available heading and preserves exact native geometry",()=>{
 for(const fixture of REAL_SCAN_FIXTURES.filter(row=>row.status==="complete")){
  reset();solverResult=new RouteResult(fixture.status,fixture.points.map(p=>new Vector(p.X,p.Y,p.Z)));
  Object.assign(solverResult,{stage:fixture.stage,length:fixture.length,nativeCalls:fixture.nativeCalls,engineSeconds:fixture.engineSeconds,localMilliseconds:fixture.localMilliseconds});
  const token=beginScan();
  const data=deliver(token,7,"novigrad",world.path,1,0);
  assert.equal(data.status,"ok");assert.deepEqual(scanCalls,[[]]);assert.deepEqual(corridorCalls,[]);assert.deepEqual(solverCalls,[]);
  assert.deepEqual(data.points,fixture.points.map(p=>({x:p.X,y:p.Y,z:p.Z,source:"the-traveler-owned-fixture"})));
  const receipt=logs.find(line=>line.startsWith("MAP_ROUTE_RESULT|"));
  assert.ok(receipt.includes("|native_calls="+fixture.nativeCalls+"|"));
  assert.ok(receipt.includes("|probe=scan|path_length="+fixture.length+"|"));
  assert.ok(receipt.includes("|request_heading=1,0|"));assert.ok(!receipt.includes("|heading="));
  const points=logs.filter(line=>line.startsWith("MAP_ROUTE_POINT|"));assert.equal(points.length,fixture.points.length);
  for(let i=0;i<points.length;i++){
   const p=fixture.points[i];assert.ok(points[i].includes("|index="+i+"|x="+p.X+"|y="+p.Y+"|z="+p.Z+"|"));
  }
  assert.ok(points.length<=24);cleared();
 }
});
test("actual scanner no-corridor and shared-deadline failures publish no geometry",()=>{
 for(const fixture of REAL_SCAN_FIXTURES.filter(row=>row.status!=="complete")){
  reset();solverResult=new RouteResult(fixture.status,[]);
  Object.assign(solverResult,{stage:fixture.stage,length:fixture.length,nativeCalls:fixture.nativeCalls,engineSeconds:fixture.engineSeconds,localMilliseconds:fixture.localMilliseconds});
  const token=beginScan();const data=deliver(token,7,"novigrad",world.path,1,0);
  assert.equal(data.status,fixture.status);assert.deepEqual(data.points,[]);assert.deepEqual(scanCalls,[[]]);
  assert.equal(logs.filter(line=>line.startsWith("MAP_ROUTE_POINT|")).length,0);
  assert.ok(logs.at(-1).includes("|native_calls="+fixture.nativeCalls+"|"));
  assert.ok(logs.at(-1).includes("|solver_status="+fixture.status+"|solver_stage="+fixture.stage+"|"));cleared();
 }
});
test("scanner all-failure and time-budget results explain rejection with no point rows",()=>{
 for(const status of ["no_corridor_available","time_budget","call_cap"]){
  reset();const token=beginScan();solverResult=new RouteResult(status);solverResult.stage="after_heading";
  const data=deliver(token,7,"novigrad",world.path,1,0);
  assert.equal(data.status,status);assert.deepEqual(data.points,[]);assert.deepEqual(scanCalls,[[]]);
  assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,0);
  assert.ok(logs.at(-1).includes("|probe=scan|"));assert.ok(logs.at(-1).includes("|solver_status="+status+"|solver_stage=after_heading|"));cleared();
 }
});
test("post-query changes to either captured flag reject otherwise complete scanner result",()=>{
 for(const changed of ["scan","corridor"]){
  reset();const token=beginScan();afterSolver=()=>{if(changed==="scan")gui.travelerMapRoutePendingScan=false;else gui.travelerMapRoutePendingCorridor=false;};
  const data=deliver(token,7,"novigrad",world.path,1,0);
  assert.equal(data.status,"probe_mode_changed");assert.deepEqual(data.points,[]);
  assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,0);cleared();
 }
 reset();const token=beginCorridor();afterSolver=()=>{gui.travelerMapRoutePendingScan=true;};
 assert.equal(deliver(token,7,"novigrad",world.path,1,0).status,"probe_mode_changed");cleared();
});
test("scanner stale descriptor/context/newer request never emits old geometry or clears new mode",()=>{
 for(const change of ["world","image","player","heading","new_scan"]){
  reset();const token=beginScan();afterSolver=()=>{
   if(change==="world")world={...world};if(change==="image")menu.imagePath="other";if(change==="player")thePlayer=null;
   if(change==="heading")gui.travelerMapRoutePendingDY=1;if(change==="new_scan"){afterSolver=null;beginScan();}
  };
  const data=deliver(token,7,"novigrad",world.path,1,0);assert.notEqual(data.status,"ok");assert.deepEqual(data.points,[]);
  assert.equal(logs.filter(s=>s.startsWith("MAP_ROUTE_POINT|")).length,0);
  if(change==="new_scan"){assert.equal(gui.travelerMapRoutePendingToken,2);assert.equal(gui.TravelerMapRouteIsScanRequest(menu,2),true);}else cleared();
 }
});
test("publication callback creating scan preserves both new mode flags and newer token",()=>{
 const token=beginCorridor();onPublish=()=>{onPublish=null;beginScan();};
 const data=deliver(token,7,"novigrad",world.path,1,0);assert.equal(data.status,"ok");
 assert.equal(gui.travelerMapRoutePendingToken,2);assert.equal(gui.TravelerMapRouteIsScanRequest(menu,2),true);
 assert.equal(gui.TravelerMapRouteIsCorridorRequest(menu,2),true);
});
console.log(`${passed} bridge checks passed; ${failed} failed.`);if(failed)process.exitCode=1;
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-source-root", type=Path)
    args = parser.parse_args()
    library = ROOT / "traveler_map_route_library.ws"
    bridge = ROOT / "traveler_map_route_bridge.ws"
    cases = solver_checks(library.read_text(), (ROOT / "traveler_local_route.ws").read_text())
    print(str(len(cases)) + " solver/parity checks passed.")
    # Execute the actual new corridor library independently before feeding its
    # complete validated results through the actual bridge control flow.
    import verify_map_route_corridor as corridor
    corridor_program = corridor.translated(corridor.CORRIDOR.read_text(), corridor.SHORT.read_text())
    fixtures = []
    for heading in corridor.HEADINGS:
        for options in ({}, {"circles": {11: False}}):
            result, world, _ = corridor.solve(corridor_program, heading, **options)
            corridor.completed(result, world)
            fixtures.append({"heading": heading, "status": str(result.status), "length": result.length,
                             "nativeCalls": result.nativeCalls, "engineSeconds": result.engineSeconds,
                             "localMilliseconds": result.localMilliseconds,
                             "points": [{"X": p.X, "Y": p.Y, "Z": p.Z} for p in result.points]})
    fixture_js = "const REAL_CORRIDOR_FIXTURES=" + json.dumps(fixtures) + ";\n"
    scan_fixtures = []
    scan_options = [{heading: {"circles": {15: False}} for heading in corridor.HEADINGS[:selected]}
                    for selected in range(4)]
    scan_options += [{corridor.HEADINGS[0]: {"circles": {15: False}},
                      corridor.HEADINGS[1]: {"circles": {11: False}}},
                     {heading: {"allowed_edges": set()} for heading in corridor.HEADINGS},
                     {corridor.HEADINGS[0]: {"costs": {("z", 0, None): (0, 26)}}}]
    for options in scan_options:
        result, attempts, _, _ = corridor.solve_scan(corridor_program, per_heading=options, engine_frozen=True)
        if result.status == "complete":
            corridor.completed(result, attempts[-1])
        else:
            assert result.status in ("no_corridor_available", "time_budget") and not result.points
        scan_fixtures.append({"status": str(result.status), "stage": str(result.stage),
                              "length": result.length, "nativeCalls": result.nativeCalls,
                              "engineSeconds": result.engineSeconds, "localMilliseconds": result.localMilliseconds,
                              "points": [{"X": p.X, "Y": p.Y, "Z": p.Z} for p in result.points]})
    fixture_js += "const REAL_SCAN_FIXTURES=" + json.dumps(scan_fixtures) + ";\n"
    with tempfile.TemporaryDirectory(prefix="traveler-map-route-bridge-") as directory:
        file = Path(directory) / "bridge.cjs"
        file.write_text(BRIDGE_PREAMBLE + fixture_js + bridge_javascript(bridge.read_text()) + BRIDGE_TESTS)
        process = subprocess.run(["node", str(file)], capture_output=True, text=True, timeout=30)
        print(process.stdout, end="");print(process.stderr, end="")
        if process.returncode:
            raise SystemExit(process.returncode)
    if args.native_source_root:
        print(str(len(local.declaration_audit(args.native_source_root))) + " exact native solver declarations matched.")
        print(str(len(bridge_declaration_audit(args.native_source_root))) + " exact native bridge declarations matched.")
    for path in (library, bridge):
        print(path.name + " SHA256 " + hashlib.sha256(path.read_bytes()).hexdigest())
    print("Offline source execution only; native compile, transport and display are not verified.")


if __name__ == "__main__":
    main()

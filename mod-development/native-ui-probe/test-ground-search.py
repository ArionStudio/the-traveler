#!/usr/bin/env python3
"""Actual incremental WS search, with audited native navigation boundaries."""
import argparse,hashlib,importlib.util,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'source/planner_ground_search.ws'
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
E=load('ground_endpoint',ROOT/'test-objective-endpoints.py')
STREAM_SOURCE=ROOT/'source/planner_streamed_ground_search.ws'
def stream_source():
 s=load('streamed_fixture',ROOT/'test-streamed-ground-search.py');return s.transpile(STREAM_SOURCE.read_text())
NATIVE=Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts')
SIGNATURES=[('engine/game.ws','GetWorld','import final function GetWorld() : CWorld;'),('engine/node.ws','GetWorldPosition','import final function GetWorldPosition() : Vector;'),('core/math.ws','AbsF','import function AbsF(a : float) : float;'),('engine/world.ws','NavigationComputeZ','import final function NavigationComputeZ(position : Vector, zMin : float, zMax : float, out z : float) : bool;'),('engine/world.ws','NavigationCircleTest','import final function NavigationCircleTest(position : Vector, radius : float, optional ignoreObstacles : bool) : bool;'),('engine/world.ws','NavigationLineTest','import final function NavigationLineTest(pos1 : Vector, pos2 : Vector, radius : float, optional ignoreObstacles : bool, optional noEndpointZ : bool, optional filterObstacles : bool) : bool;'),('engine/game.ws','GetLocalTimeAsMilliseconds','import final function GetLocalTimeAsMilliseconds() : int;'),('core/math.ws','VecDistance2D','import function VecDistance2D(from, to : Vector) : float;'),('core/math.ws','VecDistance','import function VecDistance(from, to : Vector) : float;')]
def audit():
 out=[]
 for name,symbol,signature in SIGNATURES:
  p=NATIVE/name;t=p.read_text(encoding='utf-8-sig');compact=lambda x:re.sub(r'\s+','',x)
  assert compact(signature)in compact(t),symbol
  line=t[:t.index(symbol+'(')if symbol+'('in t else t.index(symbol+' (')].count('\n')+1
  out.append({'file':str(p),'symbol':symbol,'line':line,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 return out
def transpile(source):
 # Preserve all owned control flow. Native out-float is a tuple boundary only.
 source=source.replace('allowed = world.NavigationComputeZ(sample, work.origin.Z - 1.f, work.origin.Z + 1.f, nativeZ);','[allowed, nativeZ] = world.NavigationComputeZ(sample, work.origin.Z - 1.f, work.origin.Z + 1.f);')
 source=source.replace('TravelerGroundSearch','TravelerObjectiveEndpointGroundSearch')
 text=E.transpile(source)
 text=re.sub(r':\s*(?:CR4MapMenu|CR4Game|Vector|array<Vector>|array<bool>|array<float>)(?=[\s,)\{])','',text)
 # Actual native struct fields/defaults have value semantics; numbers default0.
 text=text.replace('work.origin = origin; work.target = target;', 'work.origin = {...origin}; work.target = {...target};').replace('length:null','length:0').replace('var sample = null;', 'var sample = {X:0,Y:0,Z:0};')
 return text
PREAMBLE=r'''
'use strict';const assert=require('node:assert/strict');let passed=0,failed=0;
function test(name,fn){try{reset();fn();passed++;console.log('PASS',name);}catch(e){failed++;console.log('FAIL',name,e.stack);}}
class WSArray extends Array{Size(){return this.length;}PushBack(x){this.push(x&&typeof x==='object'?{...x}:x);}Clear(){this.length=0;}}
function VecDistance(a,b){return Math.hypot(a.X-b.X,a.Y-b.Y,a.Z-b.Z);}function VecDistance2D(a,b){return Math.hypot(a.X-b.X,a.Y-b.Y);}const AbsF=Math.abs;
let theGame,world,menu,clock,queryHook,queries,circle,line,height,active;
function pos(X=0,Y=0,Z=0){return {X,Y,Z};}
function reset(){clock=100;queries=[];queryHook=null;height=p=>[true,p.Z];circle=p=>true;line=(a,b)=>true;active=true;
world={NavigationComputeZ(p,min,max){queries.push('z');if(queryHook)queryHook();assert.equal(min,-1);assert.equal(max,1);return height(p);},NavigationCircleTest(p,radius,ignore){queries.push('circle');if(queryHook)queryHook();assert.equal(radius,.4);assert.equal(ignore,false);return circle(p);},NavigationLineTest(a,b,r,ignore,z,filter){queries.push('line');if(queryHook)queryHook();assert.equal(r,.4);assert.deepEqual([ignore,z,filter],[false,false,false]);return line(a,b);}};
theGame={GetWorld(){return world;},GetLocalTimeAsMilliseconds(){return clock;}};menu={TravelerGroundIntent(t,c){return active&&t===1&&c==='context';}};}
function begin(target=pos(12,0,0)){return traveler_ground_begin(pos(),target);}
function step(w){const before=queries.length;const result=traveler_ground_step(w,world,theGame,menu,1,'context');assert.ok(queries.length-before<=4,'per-frame navigation query cap');return result;}
function finish(w=begin()){for(let n=0;n<256&&w.status==='pending';n++)w=step(w);assert.notEqual(w.status,'pending');return w;}
'''
TESTS=r'''
test('exact native point connection completes via fully validated directed segments',()=>{const w=finish();assert.equal(w.status,'complete');assert.deepEqual(w.route[0],pos());assert.deepEqual(w.route.at(-1),pos(12,0,0));assert.equal(w.length,12);assert.ok(w.calls<=466&&w.steps<=256&&w.route.length<=64);assert.ok(queries.includes('z')&&queries.includes('circle')&&queries.includes('line'));});
test('noncardinal endpoint XY are exact rather than rounded grid targets',()=>{const target=pos(9.125,6.25,0),w=finish(begin(target));assert.equal(w.status,'complete');assert.equal(w.route.at(-1).X,target.X);assert.equal(w.route.at(-1).Y,target.Y);});
test('local range and original floor band fail without any query',()=>{for(const target of [pos(2048.001,0,0),pos(3,0,1.01),pos(NaN),pos(0)]){const w=begin(target);assert.notEqual(w.status,'pending');assert.equal(queries.length,0);assert.equal(w.route.length,0);}});
test('maximum32m range remains bounded across frames',()=>{const w=finish(begin(pos(32)));assert.equal(w.status,'complete');assert.equal(w.points.length,85);assert.equal(w.calls,466);assert.equal(w.length,32);});
test('blocked direct segment finds valid lateral detour instead of interpolating',()=>{line=(a,b)=>!(Math.min(a.X,b.X)<6.1&&Math.max(a.X,b.X)>5.9&&a.Y===0&&b.Y===0);const w=finish();assert.equal(w.status,'complete');assert.ok(w.route.some(p=>p.Y!==0));assert.ok(w.length>12);});
test('one-way native line access is not inferred in reverse',()=>{line=(a,b)=>b.X<=a.X;const w=finish();assert.equal(w.status,'no_path_within_local_corridor');assert.equal(w.route.length,0);});
test('invalid heights and blocked endpoint reject rather than publish partial path',()=>{for(const mode of ['nan','high','false','circle']){reset();if(mode==='circle')circle=p=>p.X!==12;else height=p=>[mode!=='false',mode==='nan'?NaN:mode==='high'?50:0];const w=finish();assert.equal(w.status,'endpoint_not_walkable');assert.equal(w.route.length,0);}});
test('floor projection greater than0.6 at exact marker refuses endpoint',()=>{height=p=>[true,.8];assert.equal(finish().status,'endpoint_floor_mismatch');});
test('step exceeding25ms after unpreemptible query stops without partial geometry',()=>{queryHook=()=>clock+=26;const w=step(begin());assert.equal(w.status,'frame_budget_or_context');assert.equal(queries.length,1);assert.equal(w.route.length,0);});
test('backwards clock is not treated as an unused frame budget',()=>{queryHook=()=>clock--;assert.equal(step(begin()).status,'frame_budget_or_context');assert.equal(queries.length,1);});
test('cancel/newer request during first native read stops further queries',()=>{queryHook=()=>active=false;const w=step(begin());assert.equal(w.status,'frame_budget_or_context');assert.equal(queries.length,1);assert.equal(w.route.length,0);});
test('world replacement during query stops further native access',()=>{queryHook=()=>world={};const w=step(begin());assert.equal(w.status,'frame_budget_or_context');assert.equal(queries.length,1);});
test('invalid work/call/step bounds reject before navigation',()=>{for(const change of [w=>w.points.push(pos()),w=>w.steps=256,w=>w.calls=467,w=>w.cursor=100,w=>w.edgeFrom.push(1)]){reset();const w=begin();change(w);assert.equal(step(w).status,'invalid_work_or_cap');assert.equal(queries.length,0);}});
test('finished work is inert and cannot replay native queries',()=>{const w=finish(),count=queries.length;assert.equal(step(w).status,'complete');assert.equal(queries.length,count);});
if(failed)process.exit(1);console.log(passed+' actual incremental ground search cases passed');
'''
def run(source):
 with tempfile.TemporaryDirectory(prefix='traveler-ground-search-')as d:
  p=Path(d)/'test.cjs';p.write_text(PREAMBLE+transpile(source)+stream_source()+TESTS);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');args=p.parse_args();print('Native signature audit:',len(audit()));source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if args.mutations:
  for name,old,new in [('four-query cap omitted','queries < 4','queries < 400'),('native directed line bypassed','allowed = world.NavigationLineTest','allowed = true; world.NavigationLineTest'),('cancellation ignored',' || !menu.TravelerGroundIntent(requestId, context)',''),('clock budget ignored','now - started <= 25','now - started <= 2500'),('known false height adopted','if (allowed && traveler_ground_scalar(nativeZ)','if (traveler_ground_scalar(nativeZ)')]:
   assert old in source;r=run(source.replace(old,new));assert r.returncode!=0 and 'FAIL' in r.stdout and 'SyntaxError'not in r.stderr,name;print('PASS mutation detects',name)
if __name__=='__main__':main()

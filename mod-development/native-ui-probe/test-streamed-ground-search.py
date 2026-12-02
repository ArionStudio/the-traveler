#!/usr/bin/env python3
"""Execute actual streamed frontier WS with audited native nav/out-vector boundaries."""
import argparse,importlib.util,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'source/planner_streamed_ground_search.ws'
s=importlib.util.spec_from_file_location('stream_ground',ROOT/'test-ground-search.py');G=importlib.util.module_from_spec(s);s.loader.exec_module(G)
def transpile(source):
 source=source.replace('TravelerStreamedGroundSearch','TravelerObjectiveEndpointStreamedGroundSearch')
 source=source.replace('allowed = world.NavigationComputeZ(sample, floorZ-3.f, floorZ+3.f, nativeZ);','[allowed,nativeZ] = world.NavigationComputeZ(sample, floorZ-3.f, floorZ+3.f);')
 source=source.replace('parentIndex = (index-1)/2;', 'parentIndex = Math.trunc((index-1)/2);')
 source=source.replace('work.origin = origin;work.target = target;', 'work.origin = {...origin};work.target = {...target};').replace('sample = target;', 'sample = {...target};')
 text=G.E.transpile(source);text=re.sub(r':\s*(?:CR4MapMenu|Vector|array<Vector>|TravelerObjectiveEndpointStreamedGroundSearch)(?=[\s,)\{])','',text)
 return text.replace('var sample = null;', 'var sample = {X:0,Y:0,Z:0};')
FIXTURE=r'''
WSArray.prototype.Erase=function(i){this.splice(i,1);};
const sr=reset;reset=function(){sr();world.NavigationComputeZ=function(p,min,max){queries.push('z');if(queryHook)queryHook();const result=height(p);assert.ok(Math.abs(max-min-6)<1e-9);return result;};};
function sb(target=pos(128)){return traveler_streamed_ground_begin(pos(),target);}
function ss(w){const n=queries.length;const d=traveler_streamed_ground_step(w,world,theGame,menu,1,'context');assert.ok(queries.length-n<=4,'four-query budget');return d;}
function sf(w=sb()){for(let n=0;n<8192&&w.status==='pending';n++)w=ss(w);assert.notEqual(w.status,'pending');return w;}
'''
TESTS=r'''
test('128m exact endpoint is reached through real streamed frontier and verified shortcuts',()=>{const w=sf();assert.equal(w.status,'complete');assert.deepEqual(w.route[0],pos());assert.deepEqual(w.route.at(-1),pos(128));assert.equal(w.length,128);assert.ok(w.route.length>=2&&w.route.length<=64);assert.ok(w.steps<=8192&&w.calls<=24000);assert.ok(queries.includes('z')&&queries.includes('circle')&&queries.includes('line'));});
test('2048m maximum bound remains finite and compact geometry requires native line checks',()=>{const w=sf(sb(pos(2048)));assert.equal(w.status,'complete');assert.equal(w.points.length,3591);assert.equal(w.route.at(-1).X,2048);assert.ok(w.route.length<=64);assert.ok(w.route.length>20);assert.ok(w.steps<8192&&w.calls<24000);});
test('terrain height propagates from frontier rather than original global Zband',()=>{height=p=>[true,p.X/10];const w=sf(sb(pos(128,0,12.8)));assert.equal(w.status,'complete');assert.equal(w.route.at(-1).Z,12.8);assert.ok(w.route.some(p=>p.Z>3));});
test('noncardinal opaque endpoint XYZ survives grid arithmetic',()=>{const target=pos(91.125,73.875,0),w=sf(sb(target));assert.equal(w.status,'complete');assert.deepEqual(w.route.at(-1),target);});
test('a blocked centre edge explores lateral alternatives without greedy chunk assumption',()=>{line=(a,b)=>!(Math.min(a.X,b.X)<62.1&&Math.max(a.X,b.X)>61.9&&Math.abs(a.Y)<1&&Math.abs(b.Y)<1);const w=sf();assert.equal(w.status,'complete');assert.ok(w.raw.some(p=>p.Y!==0));assert.ok(w.length>128);for(let i=1;i<w.route.length;i++)assert.equal(line(w.route[i-1],w.route[i]),true);});
test('directed access is never assumed reversible and terrain absence is honest bounded failure',()=>{line=(a,b)=>b.X<=a.X;assert.equal(sf().status,'no_path_within_streamed_corridor');reset();height=p=>[p.X<60,0];const w=sf();assert.equal(w.status,'no_path_within_streamed_corridor');assert.equal(w.route.length,0);});
test('exact objective floor mismatch cannot become a completed lower-floor route',()=>{height=p=>[true,0];const w=sf(sb(pos(128,0,8)));assert.notEqual(w.status,'complete');assert.equal(w.route.length,0);});
test('invalid position/range/work rejects without navigation calls',()=>{for(const target of [pos(2048.01),pos(NaN),pos(Infinity)]){reset();assert.notEqual(sb(target).status,'pending');assert.equal(queries.length,0);}for(const change of [w=>w.steps=8192,w=>w.calls=24001,w=>w.points.push(pos()),w=>w.phase=8]){reset();const w=sb();change(w);assert.equal(ss(w).status,'invalid_work_or_cap');assert.equal(queries.length,0);}});
test('native25ms overrun/cancel/world replacement stop immediately after first read',()=>{for(const hook of [()=>clock+=26,()=>active=false,()=>world={}]){reset();queryHook=hook;const w=ss(sb());assert.equal(w.status,'frame_budget_or_context');assert.equal(queries.length,1);assert.equal(w.route.length,0);}});
test('failed shortcut revalidation never publishes raw unverified compression',()=>{let compression=false;line=(a,b)=>Math.abs(b.X-a.X)<=4.001&&Math.abs(b.Y-a.Y)<=2.001;const w=sf(sb(pos(512)));assert.notEqual(w.status,'complete');assert.equal(w.status,'route_point_bound');assert.equal(w.route.length,0);});
test('complete streamed work is inert and not replayed',()=>{const w=sf(),n=queries.length;assert.equal(ss(w).status,'complete');assert.equal(queries.length,n);});
if(failed)process.exit(1);console.log(passed+' actual streamed frontier cases passed');
'''
def run(source=None):
 text=G.PREAMBLE+G.transpile(G.SOURCE.read_text())+transpile(source or SOURCE.read_text())+FIXTURE+TESTS
 with tempfile.TemporaryDirectory(prefix='traveler-streamed-')as d:
  p=Path(d)/'test.cjs';p.write_text(text);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=45)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();assert 'arr.Erase(i)' in (G.NATIVE/'core/array.ws').read_text(encoding='utf-8-sig');print('PASS shipped native array Erase usage audit');print('Existing native signature audit:',len(G.audit()));r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  for name,old,new in [('frame nav budget','queries < 4','queries < 400'),('directed link proof','allowed = world.NavigationLineTest(work.points[work.current], work.points[work.neighbour], 0.4f, false, false, false);','allowed = true;'),('shortcut proof','allowed = world.NavigationLineTest(work.raw[work.anchor], work.raw[work.shortcut], 0.4f, false, false, false);','allowed = true;'),('postquery scope',' || !menu.TravelerGroundIntent(requestId, context)',''),('endpoint floor proof','AbsF(work.points[work.neighbour].Z-(work.neighbour == 3 ? work.origin.Z : work.target.Z)) <= 0.6f','true')]:
   t=SOURCE.read_text();assert old in t;r=run(t.replace(old,new));assert r.returncode!=0 and 'FAIL' in (r.stdout+r.stderr) and 'SyntaxError'not in r.stderr,name;print('PASS mutation detects',name)
if __name__=='__main__':main()

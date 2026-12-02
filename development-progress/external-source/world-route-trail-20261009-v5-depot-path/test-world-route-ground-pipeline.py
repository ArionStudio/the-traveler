#!/usr/bin/env python3
"""Actual native endpoint/search/gameplay guidance -> actual footprint service.
Trace, resource, entity, native actor and runtime appearance remain engine boundaries.
"""
import argparse,importlib.util,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def load(name,file):
 s=importlib.util.spec_from_file_location(name,ROOT/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('trail_ground','test-ground-guidance.py');T=load('trail_renderer','test-world-route-trail.py')
FIXTURE=r'''
const vec=(X=0,Y=0,Z=0)=>({X,Y,Z}),trailAdd=(a,b)=>vec(a.X+b.X,a.Y+b.Y,a.Z+b.Z),trailSub=(a,b)=>vec(a.X-b.X,a.Y-b.Y,a.Z-b.Z),trailMul=(a,t)=>vec(a.X*t,a.Y*t,a.Z*t);
const VecDot=(a,b)=>a.X*b.X+a.Y*b.Y+a.Z*b.Z,VecLength=a=>Math.sqrt(VecDot(a,a)),VecNormalize=a=>trailMul(a,1/VecLength(a)),VecHeading=a=>Math.atan2(a.Y,a.X)*180/Math.PI,Rad2Deg=x=>x*180/Math.PI,AtanF=Math.atan2,RotForward=r=>vec(Math.cos(r.Yaw*Math.PI/180),Math.sin(r.Yaw*Math.PI/180)),RotRight=r=>vec(-Math.sin(r.Yaw*Math.PI/180),Math.cos(r.Yaw*Math.PI/180)),PM_DontPersist='PM_DontPersist';
let game,trailHook,trailCreated,trailQueries;
const castDecal=c=>c?.kind==='decal'?c:null,castMist=c=>c?.kind==='mist'?c:null;
function trailBoundary(n){if(trailHook)trailHook(n);}
class TrailComponent{constructor(entity,kind){this.entity=entity;this.kind=kind;this.enabled=true;this.visible=false;this.diffuseTexture={};this.particleSystem={visibleThroughWalls:false};}GetEntity(){return this.entity;}IsEnabled(){return this.enabled;}IsVisible(){return this.visible;}SetVisible(b){this.visible=b;}SetEnabled(b){this.enabled=b;}SetShouldSave(b){assert.equal(b,false);}}
class NativeEntity{constructor(){this.decal=new TrailComponent(this,'decal');this.mist=new TrailComponent(this,'mist');this.destroyed=false;}GetComponent(n){return n==='traveler_route_decal'?this.decal:this.mist;}GetComponentByClassName(){return null;}StopAllEffects(){}Destroy(){this.destroyed=true;this.decal.enabled=this.mist.enabled=false;}TeleportWithRotation(p,r){this.position={...p};this.rotation={...r};trailBoundary('placement');}}
function TravelerReadSharedPreference(k){assert.equal(k,'world_route_mode');return {available:true,value:'always',reason:''};}
function GetWorld(){return guidanceGame.GetWorld();}function GetGuiManager(){return {IsAnyMenu:()=>false};}function IsFocusModeActive(){return false;}function GetLocalTimeAsMilliseconds(){return bridgeClock;}
function LoadResource(n,isDepotPath){assert.equal(isDepotPath,true);assert.ok(n.startsWith('gameplay/the_traveler/world_route/'));return {path:n};}
function CreateEntity(t,p,r,a,b,c,persistence){assert.equal(persistence,PM_DontPersist);const e=new NativeEntity();trailCreated.push(e);trailBoundary('spawn');return e;}
function wrappedMethod(){return true;}
function trailSetup(distance=12){if(distance===12)acceptedGuidance();else{setupGround();nativePins[0].position.X=distance;beginGround();for(let n=0;n<8192&&travelerGroundActive;n++)stepGround();assert.equal(travelerGroundGuidance.active,true);}game=guidanceGame;trailCreated=[];trailQueries=0;trailHook=null;travelerWorldTrailEntities=new WSArray();travelerWorldTrailEpoch=travelerWorldTrailSerial=travelerWorldTrailElapsed=0;travelerWorldTrailBusy=travelerWorldTrailSaving=travelerWorldTrailAssetsMissing=false;Object.assign(game,{TravelerWorldTrailCurrent,TravelerWorldTrailClear,TravelerWorldTrailReject});thePlayer.IsAlive=()=>alive;thePlayer.IsInCombat=()=>false;worldFixture.StaticTrace=(a,b,h,n)=>{trailQueries++;Object.assign(h,{X:a.X,Y:a.Y,Z:(a.Z+b.Z)/2});Object.assign(n,{X:0,Y:0,Z:1});trailBoundary('trace');return true;};}
function drawTrail(){return TravelerWorldTrailRenderCurrent.call(game);}
'''
TESTS=r'''
test('actual12m endpoint/navigation/gameplay route places original forward points',()=>{trailSetup();assert.equal(drawTrail(),true);assert.equal(trailCreated.length,4);assert.ok(Math.abs(trailCreated[0].position.X-.6)<1e-8);assert.equal(trailCreated[0].position.Z,0);assert.equal(travelerGroundGuidance.scope,'verified_local_corridor');});
test('actual streamed128m route renders only nearby first portion not global geometry',()=>{trailSetup(128);assert.equal(drawTrail(),true);assert.equal(drawTrail(),true);assert.equal(trailCreated.length,8);assert.ok(trailCreated.every(e=>e.position.X<10&&e.position.Z===0));assert.equal(travelerGroundGuidance.points.at(-1).X,128);});
test('Map closes yet actual game-owned guidance still drives transient trail',()=>{trailSetup();travelerJournalBrowserActive=false;travelerFollowCatalogueReady=false;assert.equal(drawTrail(),true);});
test('native objective completion/expiry/adherence/death revokes and destroys existing art',()=>{for(const change of [()=>statuses.set(entries.get('o'),JS_Success),()=>bridgeClock+=15001,()=>pos={X:6,Y:1,Z:0},()=>alive=false]){reset();trailSetup();drawTrail();change();assert.equal(drawTrail(),false);assert.ok(trailCreated.every(e=>e.destroyed));}});
test('spawn callback replaces actual checkpoint and old copied geometry cannot activate',()=>{trailSetup();trailHook=n=>{if(n==='spawn')savedRevision++;};assert.equal(drawTrail(),false);assert.equal(trailCreated.length,1);assert.ok(trailCreated[0].destroyed&&!trailCreated[0].decal.enabled);});
test('contact exceeds bounded real clock and does not leave previous displays',()=>{trailSetup();drawTrail();const count=trailQueries;trailHook=n=>{if(n==='trace')bridgeClock+=26;};assert.equal(drawTrail(),false);assert.equal(trailQueries,count+1);assert.ok(trailCreated.every(e=>e.destroyed));});
if(failed)process.exit(1);console.log(passed+' actual producer -> world trail pipeline cases passed');
'''
def run(source=None):
 text=G.B.PREFIX+G.B.G.transpile(G.B.G.SOURCE.read_text())+G.B.G.stream_source()+G.B.transpile(G.B.SOURCE.read_text())+G.transpile(G.SOURCE.read_text())+G.B.FIXTURE+G.FIXTURE+FIXTURE+T.transpile(source or T.SOURCE.read_text()).replace('add(', 'trailAdd(').replace('sub(', 'trailSub(').replace('mul(', 'trailMul(')+TESTS
 with tempfile.TemporaryDirectory(prefix='traveler-world-trail-')as d:
  p=Path(d)/'test.cjs';p.write_text(text);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();r=run();print(r.stdout,end='');print(r.stderr,end='');assert not r.returncode
 if a.mutations:
  source=T.SOURCE.read_text()
  for name,old,new in [('actual native reader','snapshot = TravelerGroundGuidanceRead();','snapshot = travelerGroundGuidance;'),('final native intent','TravelerGroundGuidanceIntent(snapshot.serial)','true')]:
   r=run(source.replace(old,new));assert r.returncode and 'FAIL' in r.stdout+r.stderr and 'SyntaxError' not in r.stderr,name;print('PASS mutant',name)
if __name__=='__main__':main()

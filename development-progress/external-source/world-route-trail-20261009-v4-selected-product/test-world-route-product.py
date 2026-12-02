#!/usr/bin/env python3
"""Actual saved-order/status/deferral search -> Selected role -> native-visual pool.

Entity/resource/contact/appearance remain explicit native boundaries. The role,
checkpoint, deferral and ground-search algorithms are actual production source.
"""
from pathlib import Path
import argparse,importlib.util,subprocess,tempfile,re
ROOT=Path(__file__).resolve().parent
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
S=load('world_role_source','test-ground-selected-origin.py');T=load('world_role_trail','test-world-route-trail.py');P=load('world_role_pipeline','test-world-route-ground-pipeline.py');C=load('world_role_compose','prepare-world-route-product.py')
def lower(source):
 text=T.transpile(source.replace('optional ',''))
 text=text.replace('TravelerGroundGuidanceRead.call(game)', 'game.TravelerGroundGuidanceRead()')
 text=text.replace('TravelerGroundGuidanceNextContentIntent(snapshot.serial)','game.TravelerGroundGuidanceNextContentIntent(snapshot.serial)')
 return text.replace('add(', 'trailAdd(').replace('sub(', 'trailSub(').replace('mul(', 'trailMul(')
SETUP=r'''
function readyProduct(stops=['o']){roleSetup(stops);roleAccept();game=guidanceGame;trailCreated=[];trailQueries=0;trailHook=null;travelerWorldTrailEntities=new WSArray();travelerWorldTrailEpoch=travelerWorldTrailSerial=travelerWorldTrailElapsed=0;travelerWorldTrailBusy=travelerWorldTrailSaving=travelerWorldTrailAssetsMissing=false;Object.assign(game,{TravelerWorldTrailCurrent,TravelerWorldTrailClear,TravelerWorldTrailReject});thePlayer.IsInCombat=()=>false;worldFixture.StaticTrace=(a,b,h,n)=>{trailQueries++;Object.assign(h,{X:a.X,Y:a.Y,Z:(a.Z+b.Z)/2});Object.assign(n,{X:0,Y:0,Z:1});trailBoundary('trace');return true;};}
function drawProduct(){return TravelerWorldTrailRenderCurrent.call(game,true);}
'''
CASES=r'''
test('product native tick wraps stock once and uses required Selected role',()=>{readyProduct();nativeProductTicks=0;wrappedMethod=()=>{nativeProductTicks++;};bridgeClock+=250;OnTick.call(game);assert.equal(nativeProductTicks,1);assert.equal(trailCreated.length,4);travelerGroundSelectedOrigin.active=false;bridgeClock+=250;OnTick.call(game);assert.equal(nativeProductTicks,2);assert.ok(trailCreated.every(e=>e.destroyed));});
test('actual first saved Selected objective produces transient current portion only',()=>{readyProduct();assert.equal(drawProduct(),true);assert.equal(trailCreated.length,4);assert.equal(trailCreated[0].position.X,.6);assert.equal(trailCreated[0].position.Z,0);assert.ok(trailCreated.every(e=>e.position.X<10));assert.equal(readRole().nextContentVerified,true);});
test('Known-only geometry is diagnostic and cannot activate product pool',()=>{readyProduct();guidanceGame.TravelerGroundGuidanceClear();OnPlannerBeginGroundRoute(30,gc(),'quest:q','journal:o','native-pin',travelerJournalBrowserOwner,travelerJournalBrowserGeneration,10,travelerFollowCatalogueContext,1,1);finishRole();assert.equal(readRole().nextContentVerified,false);const before=trailQueries;assert.equal(drawProduct(),false);assert.equal(trailQueries,before);assert.equal(trailCreated.length,0);});
test('native Selected role survives Map close without fabricated itinerary geometry',()=>{readyProduct();travelerJournalBrowserActive=false;travelerFollowCatalogueReady=false;assert.equal(drawProduct(),true);assert.equal(travelerGroundGuidance.scope,'verified_local_corridor');assert.equal(travelerPlannerCheckpointStops[0].objectiveId,'journal:o');});
test('new saved order or deferral revokes old product visuals without membership writes',()=>{for(const change of [()=>travelerPlannerCheckpointStops=new WSArray({questId:'quest:q',objectiveId:'journal:other'}),()=>rule('o','manual')]){reset();readyProduct();drawProduct();change();assert.equal(drawProduct(),false);assert.ok(trailCreated.every(e=>e.destroyed));}});
test('last native renderer clock role change fails pure final gate',()=>{readyProduct();trailHook=n=>{if(n==='clock')travelerGroundSelectedOrigin.active=false;};assert.equal(drawProduct(),false);assert.equal(trailCreated.length,0);});
test('late contact callback changing role cannot activate old native entity',()=>{readyProduct();trailHook=n=>{if(n==='trace')travelerGroundSelectedOrigin.active=false;};assert.equal(drawProduct(),false);assert.equal(trailCreated.length,0);});
test('late native spawn replacing checkpoint burns old snapshot before visible activation',()=>{readyProduct();trailHook=n=>{if(n==='spawn')travelerPlannerCheckpointRevision++;};assert.equal(drawProduct(),false);assert.equal(trailCreated.length,1);assert.ok(trailCreated[0].destroyed&&!trailCreated[0].decal.visible);});
test('explicit diagnostic render remains available without claiming Selected role',()=>{readyProduct();travelerGroundSelectedOrigin.active=false;assert.equal(TravelerWorldTrailRenderCurrent.call(game,false),true);assert.equal(readRole().nextContentVerified,false);});
if(failed)process.exit(1);console.log(passed+' actual Selected Next -> world-trail source cases passed');
'''
def run(source=None):
 source=source or C.renderer_variant(T.SOURCE.read_text())
 fixture=P.FIXTURE.replace('function TravelerGroundGuidanceRead(){','function unused_TravelerGroundGuidanceRead(){').replace('function GetLocalTimeAsMilliseconds(){return bridgeClock;}',"function GetLocalTimeAsMilliseconds(){trailBoundary('clock');return bridgeClock;}")
 fixture=fixture.replace('function wrappedMethod(){return true;}', 'let nativeProductTicks=0;function wrappedMethod(){nativeProductTicks++;return true;}')
 text=S.program(S.SOURCE.read_text())+fixture+lower(source+C.PRODUCT)+SETUP+CASES
 with tempfile.TemporaryDirectory(prefix='traveler-world-product-')as d:
  p=Path(d)/'test.cjs';p.write_text(text);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=40)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  source=C.renderer_variant(T.SOURCE.read_text())
  for name,old,new in [('last pure Selected fence omitted','TravelerGroundGuidanceNextContentIntent(snapshot.serial)','true'),('show omits role','TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)','TravelerWorldTrailCurrent(snapshot, epoch, started,false)')]:
   mutated=source.replace(old,new);r=run(mutated);assert r.returncode and 'FAIL 'in r.stdout+r.stderr and 'SyntaxError'not in r.stderr,(name,r.stdout,r.stderr);print('PASS mutant',name)
if __name__=='__main__':main()

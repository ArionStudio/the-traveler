#!/usr/bin/env python3
"""Actual native search/endpoint/bridge -> gameplay route ownership, no simulated planner."""
import argparse,importlib.util,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('guidance_bridge',ROOT/'test-ground-route-bridge.py');B=importlib.util.module_from_spec(s);s.loader.exec_module(B)
SOURCE=ROOT/'source/planner_ground_guidance.ws'
def transpile(source):
 source=source.replace('TravelerGroundGuidance','TravelerObjectiveEndpointGroundGuidance').replace('TravelerGroundSearch','TravelerObjectiveEndpointGroundSearch')
 source=source.replace('TravelerObjectiveEndpointGroundGuidanceIntent','TravelerGroundGuidanceIntent').replace('TravelerObjectiveEndpointGroundGuidanceClear','TravelerGroundGuidanceClear').replace('TravelerObjectiveEndpointGroundGuidanceAccept','TravelerGroundGuidanceAccept').replace('TravelerObjectiveEndpointGroundGuidanceRead','TravelerGroundGuidanceRead')
 source=re.sub(r'@addField\(CR4Game\)\s*private var [^;]+;','',source)
 source=source.replace('@addMethod(CR4Game)','')
 source=source.replace('(CActor)snapshot.player','castActor(snapshot.player)')
 source=re.sub(r'\bthis\b','guidanceGame',source)
 # Native structs/vectors are value types; preserve copying at their read boundary.
 source=source.replace('snapshot = travelerGroundGuidance;', 'snapshot = {...travelerGroundGuidance};')
 source=re.sub(r'(?<![\w.])(GetLocalTimeAsMilliseconds|GetJournalManager|GetCommonMapManager|GetWorld|TravelerPlannerCheckpointCurrent)\(',r'guidanceGame.\1(',source)
 text=B.E.transpile(source)
 text=re.sub(r':\s*(?:CGameplayEntity|Vector|array<Vector>|TravelerObjectiveEndpointGroundSearch)(?=[\s,)\{])','',text)
 text=text.replace('var nearest = null;', 'var nearest = {X:0,Y:0,Z:0};')
 return text
FIXTURE=r'''
let alive;function castActor(player){return player===thePlayer?{IsAlive(){return alive;}}:null;}
let guidanceGame,navBlocked,guidanceReadHook,travelerGroundGuidanceSerial,travelerGroundGuidance;
const guidanceResetBase=reset;reset=function(){guidanceResetBase();alive=true;navBlocked=false;guidanceReadHook=null;travelerGroundGuidanceSerial=0;travelerGroundGuidance=TravelerObjectiveEndpointGroundGuidance();guidanceGame=theGame;
Object.assign(guidanceGame,{TravelerGroundGuidanceIntent,TravelerGroundGuidanceClear,TravelerGroundGuidanceAccept,TravelerGroundGuidanceRead});
Object.assign(mapFixture,{OnPlannerBeginGroundRoute,OnPlannerStepGroundRoute});
};
function acceptedGuidance(){setupGround();beginGround();assert.equal(finishGround().complete,true);assert.equal(travelerGroundGuidance.active,true);return travelerGroundGuidance.serial;}
function readGuidance(){return TravelerGroundGuidanceRead();}
'''
TESTS=r'''
test('actual endpoint/search terminal publication hands off unsaved gameplay route',()=>{const serial=acceptedGuidance();const d=readGuidance();assert.equal(d.active,true);assert.equal(d.serial,serial);assert.equal(d.scope,'verified_local_corridor');assert.equal(d.status,'complete');assert.equal(d.points.length,7);assert.equal(d.validatedMs,bridgeClock);assert.deepEqual(d.points.at(-1),{X:12,Y:0,Z:0});});
test('Map close does not revoke authenticated gameplay handoff',()=>{acceptedGuidance();travelerJournalBrowserActive=false;travelerFollowCatalogueReady=false;assert.equal(readGuidance().active,true);});
test('movement along corridor remains accepted but lateral or different floor is cleared',()=>{for(const moved of [{X:6,Y:0,Z:0},{X:6,Y:.75,Z:0}]){reset();acceptedGuidance();pos=moved;assert.equal(readGuidance().active,true);}for(const moved of [{X:6,Y:.751,Z:0},{X:6,Y:0,Z:1},{X:-1,Y:0,Z:0}]){reset();acceptedGuidance();pos=moved;assert.equal(readGuidance().active,false);assert.equal(travelerGroundGuidance.active,false);}});
test('endpoint native status/parent/point/radius/duplicate/visibility drift clears handoff',()=>{for(const change of [()=>statuses.set(entries.get('o'),JS_Success),()=>entries.get('o').parent=catalogueQuest('wrong',[]),()=>nativePins[0].position.X=13,()=>nativePins[0].radius=5,()=>nativePins.PushBack({...nativePins[0]}),()=>nativePins[0].isDisabled=true,()=>entries.get('o').children[0].radius=1]){reset();acceptedGuidance();change();assert.equal(readGuidance().active,false);assert.equal(travelerGroundGuidance.active,false);}});
test('expiry/backward clock/load/world/manager/journal/player invalidate without geometry',()=>{for(const change of [()=>bridgeClock+=15001,()=>bridgeClock=-1,()=>loadSerial++,()=>worldFixture={},()=>manager={...manager},()=>thePlayer={},()=>guidanceGame.GetJournalManager=()=>({})]){reset();acceptedGuidance();change();assert.equal(readGuidance().active,false);}});
test('native actor dead or non-actor cannot keep gameplay geometry',()=>{acceptedGuidance();alive=false;assert.equal(readGuidance().active,false);});
test('current blocked circle or next directed segment never leaves valid geometry',()=>{for(const type of ['circle','line']){reset();acceptedGuidance();worldFixture[type==='circle'?'NavigationCircleTest':'NavigationLineTest']=()=>false;assert.equal(readGuidance().active,false);}});
test('post-endpoint context replacement issues no navigation query',()=>{acceptedGuidance();const count=navQueries;mapQueryHook=()=>worldFixture={};assert.equal(readGuidance().active,false);assert.equal(navQueries,count);});
test('world replacement during circle prevents next line query',()=>{acceptedGuidance();const count=navQueries;navHook=()=>{navHook=null;worldFixture={};};assert.equal(readGuidance().active,false);assert.equal(navQueries,count+1);});
test('unpreemptible endpoint or navigation exceeding25ms clears all geometry',()=>{for(const boundary of ['pins','nav']){reset();acceptedGuidance();if(boundary==='pins')mapQueryHook=()=>bridgeClock+=26;else navHook=()=>bridgeClock+=26;assert.equal(readGuidance().active,false);}});
test('new accepted Begin clears old gameplay path before incremental search',()=>{acceptedGuidance();beginGround(12);assert.equal(travelerGroundGuidance.active,false);assert.equal(readGuidance().active,false);});
test('getter adopts newer complete route; older failed read cannot retire it',()=>{const old=acceptedGuidance();mapQueryHook=()=>{mapQueryHook=null;const work={...travelerGroundWork,route:new WSArray(...travelerGroundWork.route)};assert.equal(guidanceGame.TravelerGroundGuidanceAccept(worldFixture,travelerGroundJournal,manager,thePlayer,'quest:q','journal:o','native-pin',1,0,work),old+1);};assert.equal(readGuidance().active,false);assert.equal(travelerGroundGuidance.active,true);assert.equal(travelerGroundGuidance.serial,old+1);assert.equal(readGuidance().active,true);});
test('scoped clear never removes a newer serial and serial exhaustion fails',()=>{const serial=acceptedGuidance();TravelerGroundGuidanceClear(serial+1);assert.equal(travelerGroundGuidance.active,true);travelerGroundGuidanceSerial=2147483647;assert.equal(TravelerGroundGuidanceAccept(worldFixture,travelerGroundJournal,manager,thePlayer,'quest:q','journal:o','native-pin',1,0,travelerGroundWork),0);});
test('final native world getter reentry load change cannot return stale route',()=>{acceptedGuidance();guidanceGame.GetWorld=()=>{savedRevision++;return worldFixture;};assert.equal(readGuidance().active,false);});
if(failed)process.exit(1);console.log(passed+' actual search -> gameplay guidance cases passed');
'''
def run(source=None):
 text=B.PREFIX+B.G.transpile(B.G.SOURCE.read_text())+B.G.stream_source()+B.transpile(B.SOURCE.read_text())+transpile(source or SOURCE.read_text())+B.FIXTURE+FIXTURE+TESTS
 with tempfile.TemporaryDirectory(prefix='traveler-ground-guidance-')as d:
  p=Path(d)/'test.cjs';p.write_text(text);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
 actor=(B.G.NATIVE/'game/actor.ws').read_text(encoding='utf-8-sig')
 assert re.search(r'public\s+final\s+function\s+IsAlive\(\)\s*:\s*bool\s*\{\s*return GetAliveFlag\(\);',actor)
 print('PASS shipped CActor IsAlive receiver/API audit')
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  for name,old,new in [('expiry','started-snapshot.issuedMs <= 15000','true'),('corridor drift','if (nearest > 0.75f)','if (false)'),('endpoint current','if (valid) valid = traveler_ground_guidance_endpoint(snapshot, started);',''),('circle rejection','valid = snapshot.world.NavigationCircleTest(position, 0.4f, false);','valid = true; snapshot.world.NavigationCircleTest(position, 0.4f, false);'),('newer route protection','if (!TravelerGroundGuidanceIntent(snapshot.serial)) return empty;\n    if (!valid)','if (!valid)')]:
   source=SOURCE.read_text();assert old in source;changed=source.replace(old,new,1)
   if name=='expiry':changed=changed.replace('now-snapshot.issuedMs > 15000','false')
   r=run(changed);assert r.returncode!=0 and 'FAIL' in (r.stdout+r.stderr) and 'SyntaxError'not in r.stderr,name;print('PASS mutation detects',name)
if __name__=='__main__':main()

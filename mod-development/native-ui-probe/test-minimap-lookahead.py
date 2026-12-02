#!/usr/bin/env python3
"""Run the native window publisher and real AS receiver; engine IO is mocked."""
from pathlib import Path
import importlib.util, re, subprocess
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('publisher',ROOT/'test-minimap-publisher.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
SOURCE=ROOT/'source/planner_minimap_lookahead.ws'
FIXTURE=r'''
let view,anchor,epoch,index,intent;
function traveler_ground_position(p){return p && ['X','Y','Z'].every(k=>Number.isFinite(p[k])&&Math.abs(p[k])<=1000000);}
function arr(a){a.Size=()=>a.length;return a;}
function windowSetup(){
  travelerMinimapWindowSignature='';epoch=1;index=3;intent=true;
  anchor={active:true,serial:1,loadSerial:1,revision:2,world,questId:'quest:q',objectiveId:'journal:0',scope:'verified_local_corridor',status:'complete',points:arr([{X:0,Y:0,Z:0},{X:10,Y:0,Z:0}])};
  view={success:true,serial:1,loadSerial:1,revision:2,deferralRevision:0,observedAt:100,windowOnly:true,travelTimeVerified:false,globalRouteVerified:false,
    legs:arr(Array.from({length:3},(_,i)=>({questId:'quest:q',objectiveId:'journal:'+i,ordinal:i,fromQuestId:i?'quest:q':'',fromObjectiveId:i?'journal:'+(i-1):'',fromOrdinal:i-1,coverage:'verified_directed_corridor',points:arr([{X:i*10,Y:0,Z:0},{X:(i+1)*10,Y:0,Z:0}])})))};
  game.TravelerGroundGuidanceRead=()=>anchor;game.TravelerGroundGuidanceIntent=s=>intent&&s===anchor.serial;
  game.TravelerJourneyWindowEpoch=()=>epoch;game.TravelerJourneyWindowIndex=()=>index;
  game.TravelerGroundLookaheadRead=()=>view;
  game.TravelerJourneyWindowIntent=(e,i,s,t,l,r,d)=>intent&&e===epoch&&i===index&&s===view.serial&&t===view.observedAt&&l===view.loadSerial&&r===view.revision&&d===view.deferralRevision;
}
const windowCheck=check;check=(name,fn)=>windowCheck(name,()=>{windowSetup();fn();});
function emit(){return TravelerPublishMinimapGroundRoute.call(moduleFixture);}
function receiver(){const m=new TravelerMinimapRoute();m.configure(1,'test');assert.equal(m.accept(publications.at(-1)),true);return m.window();}
'''
TESTS=r'''
check('saved stop corridors reach real receiver with exact XYZ and separate visit identities',()=>{assert.equal(emit(),true);const rows=receiver();assert.equal(rows.length,3);assert.deepEqual(rows.map(x=>x.visitId),['selected:1:2:0','selected:1:2:1','selected:1:2:2']);assert.deepEqual(rows[2].points.at(-1),{x:30,y:0,z:0});assert.ok(rows.every(x=>x.content));});
check('unknown gap truncates prefix instead of jumping to a later verified leg',()=>{view.legs[1].coverage='unknown';assert.equal(emit(),true);assert.equal(receiver().length,1);});
check('configured lookahead limits emitted visits',()=>{lookaheadPreference.value='2';emit();assert.equal(publications.at(-1).legs.length,2);assert.equal(receiver().length,2);assert.equal(publications.at(-1).lookahead,2);});
check('unchanged native window does not republish while a finished leg does',()=>{emit();assert.equal(emit(),false);assert.equal(publications.length,1);view.observedAt++;index++;assert.equal(emit(),true);assert.equal(publications.length,2);});
check('replacement Flash with the same generation receives fresh geometry again',()=>{emit();currentFlash={};OnTravelerMinimapConfigured(1,'test');assert.equal(travelerMinimapGroundSerial,0);assert.equal(emit(),true);assert.equal(publications.length,2);});
check('invalidated lookahead falls back to fresh current geometry and removes wider overlay',()=>{emit();view.success=false;assert.equal(emit(),true);assert.equal(publications.at(-1).scope,'verified_local_corridor');assert.equal(receiver().length,1);assert.equal(receiver()[0].content,false);});
check('Flash reentry replacing checkpoint or epoch vetoes the entire older publication',()=>{for(const change of [()=>intent=false,()=>epoch++,()=>travelerMinimapRevision+=10,()=>travelerMinimapGuidanceEnabled=false]){setup();windowSetup();flashHook=change;assert.equal(emit(),false);assert.equal(publications.length,0);}});
check('unavailable read cannot clear newer route during scope replacement',()=>{emit();const sig=travelerMinimapWindowSignature;game.TravelerGroundLookaheadRead=()=>{epoch++;return {...view,success:false};};assert.equal(emit(),false);assert.equal(travelerMinimapWindowSignature,sig);assert.equal(publications.length,1);});
check('foreign first pair broken chain and invalid XYZ never publish',()=>{for(const change of [()=>view.legs[0].objectiveId='journal:foreign',()=>view.legs[1].fromOrdinal=99,()=>view.legs[1].points[1].X=NaN]){setup();windowSetup();change();assert.equal(emit(),false);assert.equal(publications.length,0);}});
check('lost native anchor clears all published geometry through existing local lifecycle',()=>{emit();game.TravelerGroundGuidanceRead=()=>({active:false});assert.equal(emit(),true);assert.equal(publications.at(-1).complete,false);assert.deepEqual(publications.at(-1).legs,[]);});
if(process.exitCode)process.exit(1);
'''
def run(source):
    native=re.sub(r':\s*TravelerGroundLookaheadSnapshot(?=[\s,);{])','',P.transpile(source))
    fixture=P.FIXTURE.replace('function TravelerPublishMinimapLookahead(){return 0;}','')
    code=P.AS.model(P.AS.MODEL.read_text())+fixture+P.transpile(P.SOURCE.read_text())+native+FIXTURE+TESTS
    return subprocess.run(['node','-e',code],text=True,capture_output=True,timeout=30)
def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    for name,old,new in [('unknown-gap','if (view.legs[i].coverage != "verified_directed_corridor") break;',''),('window-intent','if (!game.TravelerJourneyWindowIntent(epoch, index, view.serial, view.observedAt, view.loadSerial, view.revision, view.deferralRevision) || !game.TravelerGroundGuidanceIntent(anchor.serial)) return -1;',''),('configured-window','i < limit','i < 20')]:
        assert old in source;r=run(source.replace(old,new));assert r.returncode and 'FAIL' in r.stderr and 'SyntaxError' not in r.stderr,name
        print('PASS mutation',name)
if __name__=='__main__':main()

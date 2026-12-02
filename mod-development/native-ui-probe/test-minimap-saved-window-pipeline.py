#!/usr/bin/env python3
"""Actual saved queue, endpoint search, window publisher and AS route model."""
from pathlib import Path
import importlib.util,re,subprocess,tempfile
ROOT=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
L=load('window_lookahead','test-ground-lookahead.py')
M=load('window_mini','test-minimap-ground-pipeline.py')
T=load('window_publisher','test-minimap-lookahead.py')
FIXTURE=r'''
function savedMiniSetup(stops=['o','b','a'],deferred=null){
  reset();miniEnabled=true;miniDirection=false;miniHook=null;miniRoutes=[];miniPreferences=[];minimapFlash={};
  lookaheadLimit='5';
  if(deferred===null)lookSetup(stops);
  else{roleSetup(stops);for(let i=1;i<stops.length;i++)successorPin(stops[i],12+8*i);rule(deferred,'manual');roleAccept();successorPoll();}
  finishLook();
  minimapModule={TravelerPublishMinimapGroundRoute,TravelerPublishMinimapPreferences,TravelerPublishMinimapGeometry,TravelerPublishMinimapLookahead};
  minimapHUD={GetHudModule(){return minimapModule;}};guidanceGame.GetHud=()=>minimapHUD;
  Object.assign(guidanceGame,{TravelerJourneyWindowEpoch,TravelerJourneyWindowIndex,TravelerJourneyWindowIntent});
  travelerMinimapGeneration=1;travelerMinimapRevision=travelerMinimapPreferenceRevision=travelerMinimapGroundSerial=0;
  travelerMinimapWindowSignature='';travelerMinimapWorld=worldFixture;travelerMinimapWorldName='test';travelerMinimapFlash=minimapFlash;
  travelerMinimapDisplayed=false;travelerMinimapGuidanceEnabled=true;
}
function savedReceive(){const m=new TravelerMinimapRoute();m.configure(1,'test');assert.equal(m.accept(miniRoutes.at(-1)),true);return m.window();}
'''
TESTS=r'''
test('real saved queue and native directed corridors publish three original-XYZ visits',()=>{savedMiniSetup();assert.equal(miniPublish(),true);const rows=savedReceive();assert.equal(rows.length,3);assert.deepEqual(rows[1].points.at(-1),{x:20,y:0,z:0});assert.deepEqual(rows[2].points.at(-1),{x:28,y:0,z:0});assert.equal(travelerPlannerCheckpointStops.length,3);});
test('real endpoint loss clears wide overlay and preserves only the still-valid current corridor',()=>{savedMiniSetup();miniPublish();entries.get('b').children=[];assert.equal(miniPublish(),true);assert.equal(miniRoutes.at(-1).scope,'verified_local_corridor');assert.equal(savedReceive().length,1);});
test('saved deferred stop stays in membership but is excluded from emitted geometry',()=>{savedMiniSetup(['o','b','a'],'b');assert.equal(miniPublish(),true);assert.equal(savedReceive().length,2);assert.equal(savedReceive()[1].points.at(-1).x,28);assert.equal(travelerPlannerCheckpointStops.length,3);});
test('real checkpoint replacement during Flash building vetoes old publication',()=>{savedMiniSetup();miniHook=()=>travelerPlannerCheckpointRevision++;assert.equal(miniPublish(),false);assert.equal(miniRoutes.length,0);});
if(failed)process.exit(1);console.log(passed+' saved-window pipeline cases passed');
'''
def main():
    fixture=M.FIXTURE.replace('function TravelerPublishMinimapLookahead(){return 0;}','').replace(',StringToInt=x=>parseInt(x,10)','').replace(":'5'",':lookaheadLimit').replace("return v==='5';","return /^(?:[1-9]|1[0-9]|20)$/.test(v);")
    window=(ROOT/'candidates/journey-ground-window-v1/planner_journey_ground_window.ws').read_text().split('@addField(CR4MapMenu)')[0]
    publisher=re.sub(r':\s*TravelerGroundLookaheadSnapshot(?=[\s,);{])','',M.P.transpile(T.SOURCE.read_text()))
    code=L.program(cases=False)+M.P.AS.model(M.P.AS.MODEL.read_text())+M.P.transpile(M.P.SOURCE.read_text())+publisher+L.lower(window)+fixture+FIXTURE+TESTS
    with tempfile.TemporaryDirectory(prefix='traveler-minimap-saved-window-') as directory:
        path=Path(directory)/'pipeline.cjs';path.write_text(code);r=subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=90)
    print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
if __name__=='__main__':main()

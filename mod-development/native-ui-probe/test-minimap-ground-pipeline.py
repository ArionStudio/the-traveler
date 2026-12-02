#!/usr/bin/env python3
"""Actual catalogue/endpoint/search/gameplay reader -> HUD publisher -> AS model.
Native engine, Flash and actor/nav calls are explicit boundaries; no WCC proof.
"""
import argparse, importlib.util, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
G=load('minimap_ground','test-ground-guidance.py');P=load('minimap_publisher','test-minimap-publisher.py')
FIXTURE=r'''
function TravelerPublishMinimapLookahead(){return 0;}
const int=x=>x|0,StrChar=String.fromCharCode,StrReplace=(x,a,b)=>x.replace(a,b),StrAfterLast=(x,s)=>x.substring(x.lastIndexOf(s)+1),StringToInt=x=>parseInt(x,10);
class MiniFlash{constructor(array=false){this.value=array?[]:{};}SetMemberFlashInt(k,v){this.value[k]=v;}SetMemberFlashString(k,v){this.value[k]=v;}SetMemberFlashBool(k,v){this.value[k]=v;}SetMemberFlashNumber(k,v){this.value[k]=v;}SetMemberFlashArray(k,v){this.value[k]=v.value;}PushBackFlashObject(v){this.value.push(v.value);}GetLength(){return this.value.length;}}
let minimapModule,minimapHUD,minimapFlash,miniRoutes,miniPreferences,miniHook,miniDirection,miniEnabled;
function TravelerReadSharedPreference(k){return {available:true,value:k==='minimap_guidance_enabled'?String(miniEnabled):k==='show_native_quest_direction'?String(miniDirection):'5',reason:''};}
function TravelerSharedPreferenceValueValid(k,v){return v==='5';}
function GetModuleFlash(){return minimapFlash;}
function GetModuleFlashValueStorage(){return {CreateTempFlashObject(){if(miniHook)miniHook();return new MiniFlash();},CreateTempFlashArray(){return new MiniFlash(true);},SetFlashObject(k,v){(k==='hud.minimap.traveler.route'?miniRoutes:miniPreferences).push(v.value);}};}
function wrappedMethod(){return false;}
function miniSetup(distance=12){let serial;if(distance===12)serial=acceptedGuidance();else{setupGround();nativePins[0].position.X=distance;beginGround();for(let n=0;n<8192&&travelerGroundActive;n++)stepGround();assert.equal(groundPublished().at(-1).data.complete,true);assert.equal(travelerGroundGuidance.active,true);serial=travelerGroundGuidance.serial;}miniEnabled=true;miniDirection=false;miniHook=null;miniRoutes=[];miniPreferences=[];minimapFlash={};minimapModule={TravelerPublishMinimapGroundRoute,TravelerPublishMinimapPreferences,TravelerPublishMinimapGeometry};minimapHUD={GetHudModule(){return minimapModule;}};guidanceGame.GetHud=()=>minimapHUD;worldFixture.GetPath=()=>String.raw`levels\test\test.w2w`;travelerMinimapGeneration=1;travelerMinimapRevision=travelerMinimapPreferenceRevision=travelerMinimapGroundSerial=0;travelerMinimapWorld=worldFixture;travelerMinimapWorldName='test';travelerMinimapFlash=minimapFlash;travelerMinimapDisplayed=false;travelerMinimapGuidanceEnabled=true;travelerMinimapPreferenceElapsed=0;travelerMinimapPreferenceSignature='';return serial;}
function miniPublish(){return TravelerPublishMinimapGroundRoute.call(minimapModule);}
'''
TESTS=r'''
test('actual accepted native geometry reaches HUD and AS unchanged without content visit',()=>{const serial=miniSetup();assert.equal(miniPublish(),true);const route=miniRoutes.at(-1);assert.equal(travelerMinimapGroundSerial,serial);assert.equal(route.scope,'verified_local_corridor');assert.deepEqual(route.legs[0].points.at(-1),{x:12,y:0,z:0});assert.equal(route.legs[0].content,false);const m=new TravelerMinimapRoute();m.configure(1,'test');assert.equal(m.accept(route),true);assert.equal(m.window().length,1);assert.equal(m.window()[0].content,false);});
test('actual streamed128m endpoint search reaches HUD with original terminal XYZ',()=>{miniSetup(128);assert.equal(miniPublish(),true);const d=miniRoutes.at(-1);assert.equal(d.complete,true);assert.equal(d.scope,'verified_local_corridor');assert.deepEqual(d.legs[0].points.at(-1),{x:128,y:0,z:0});assert.ok(d.legs[0].points.length>=2&&d.legs[0].points.length<=64);assert.equal(d.legs[0].content,false);});
test('Map close retains gameplay route but each tick still validates actual player position',()=>{miniSetup();miniPublish();travelerJournalBrowserActive=false;travelerFollowCatalogueReady=false;assert.equal(miniPublish(),false);assert.equal(miniRoutes.length,1);pos={X:6,Y:.751,Z:0};assert.equal(miniPublish(),true);assert.equal(miniRoutes.at(-1).complete,false);assert.equal(travelerMinimapGroundSerial,0);});
test('expiry/status/native obstruction/death independently clear previously published geometry',()=>{for(const change of [()=>bridgeClock+=15001,()=>statuses.set(entries.get('o'),JS_Success),()=>worldFixture.NavigationCircleTest=()=>false,()=>alive=false]){reset();miniSetup();miniPublish();change();assert.equal(miniPublish(),true);assert.equal(miniRoutes.at(-1).complete,false);assert.deepEqual(miniRoutes.at(-1).legs,[]);}});
test('new accepted search clears prior gameplay geometry before completion',()=>{miniSetup();miniPublish();beginGround(12);assert.equal(miniPublish(),true);assert.equal(miniRoutes.at(-1).complete,false);assert.equal(miniRoutes.length,2);});
test('Flash allocation checkpoint replacement vetoes copied native snapshot at final pure fence',()=>{miniSetup();miniHook=()=>savedRevision++;assert.equal(miniPublish(),false);assert.equal(miniRoutes.length,0);});
test('Flash allocation newer native route prevents older publication',()=>{const serial=miniSetup();miniHook=()=>{miniHook=null;const work={...travelerGroundWork,route:new WSArray(...travelerGroundWork.route)};assert.equal(guidanceGame.TravelerGroundGuidanceAccept(worldFixture,travelerGroundJournal,manager,thePlayer,'quest:q','journal:o','native-pin',1,0,work),serial+1);};assert.equal(miniPublish(),false);assert.equal(miniRoutes.length,0);assert.equal(miniPublish(),true);assert.equal(travelerMinimapGroundSerial,serial+1);});
test('guidance preference disables only owned route while optional direction remains separate',()=>{miniSetup();miniPublish();miniEnabled=false;miniDirection=true;TravelerPublishMinimapPreferences.call(minimapModule,true);assert.equal(miniPreferences.at(-1).guidanceEnabled,false);assert.equal(miniPreferences.at(-1).nativeQuestDirection,true);assert.equal(miniPublish(),false);miniEnabled=true;TravelerPublishMinimapPreferences.call(minimapModule,true);assert.equal(miniPublish(),true);assert.equal(miniRoutes.length,2);});
if(failed)process.exit(1);console.log(passed+' actual producer -> minimap pipeline cases passed');
'''

def run(source=None):
 text=G.B.PREFIX+G.B.G.transpile(G.B.G.SOURCE.read_text())+G.B.G.stream_source()+G.B.transpile(G.B.SOURCE.read_text())+G.transpile(G.SOURCE.read_text())+G.B.FIXTURE+G.FIXTURE+P.AS.model(P.AS.MODEL.read_text())+P.transpile(source or P.SOURCE.read_text())+FIXTURE+TESTS
 with tempfile.TemporaryDirectory(prefix='traveler-minimap-ground-')as d:
  p=Path(d)/'test.cjs';p.write_text(text);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)

def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');args=p.parse_args();r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if args.mutations:
  source=P.SOURCE.read_text()
  for name,old,new in [('final native intent','if (groundSerial > 0 && !game.TravelerGroundGuidanceIntent(groundSerial)) return false;',''),('fresh reader bypass','snapshot = game.TravelerGroundGuidanceRead();','snapshot = travelerGroundGuidance;'),('ground clear owner erased','if (previous <= 0) return false;','return false;')]:
   assert old in source;r=run(source.replace(old,new,1));assert r.returncode and 'FAIL' in r.stdout+r.stderr and 'SyntaxError' not in r.stderr,name;print('PASS mutant',name)
if __name__=='__main__':main()

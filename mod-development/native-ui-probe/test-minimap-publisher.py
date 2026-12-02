#!/usr/bin/env python3
"""Actual native publisher source at mocked engine/Flash boundaries; no WCC proof."""
import argparse,importlib.util,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'source/planner_minimap_guidance.ws'
s=importlib.util.spec_from_file_location('minimap_as',ROOT/'test-minimap-guidance.py');AS=importlib.util.module_from_spec(s);s.loader.exec_module(AS)
def transpile(source):
 source=re.sub(r'//[^\n]*','',source);source=re.sub(r'@(?:addField|addMethod|wrapMethod)\([^)]*\)','',source).replace('private var ','var ').replace('event ','function ')
 source=re.sub(r':\s*(?:int|float|bool|string|void|CR4Game|CWorld|CR4MapMenu|CR4ScriptedHud|CR4HudModuleMinimap2|CScriptedFlashObject|CScriptedFlashArray|CScriptedFlashValueStorage|CScriptedFlashSprite|TravelerMapRouteResult|TravelerSharedPreferenceRead|TravelerGroundGuidance|Vector)(?=[\s,);{])','',source)
 source=re.sub(r':\s*array<Vector>', '', source)
 source=source.replace('var empty;', 'var empty = []; empty.Size=()=>empty.length;')
 source=re.sub(r'(?<!function )TravelerPublishMinimapGeometry\(', 'TravelerPublishMinimapGeometry.call(this,', source)
 source=re.sub(r'(?<!function )TravelerPublishMinimapGroundRoute\(\)', 'TravelerPublishMinimapGroundRoute.call(this)', source)
 source=re.sub(r'(?<!function )TravelerPublishMinimapLookahead\(', 'TravelerPublishMinimapLookahead.call(this,', source)
 source=re.sub(r'\((?:CR4ScriptedHud|CR4HudModuleMinimap2)\)','',source);source=re.sub(r'(\d+)\.f',r'\1',source);source=re.sub(r'(\d+(?:\.\d+)?)f',r'\1',source)
 source=source.replace('TravelerPublishMinimapLocalRoute(travelerMinimapWorld','TravelerPublishMinimapLocalRoute.call(this,travelerMinimapWorld')
 source=re.sub(r'(?<!function )TravelerPublishMinimapPreferences\((true|false)\)',r'TravelerPublishMinimapPreferences.call(this,\1)',source)
 source=source.replace('function OnTravelerMinimapConfigured(', 'function NativeConfigured(')
 assert '@' not in source and ': CR4' not in source
 return source
FIXTURE=r'''
function TravelerPublishMinimapLookahead(){return 0;}
const assert=require('node:assert/strict');const int=x=>x|0,StrLen=x=>x.length,StrChar=String.fromCharCode,StrReplace=(x,a,b)=>x.replace(a,b),StrAfterLast=(x,s)=>x.substring(x.lastIndexOf(s)+1),AbsF=Math.abs,StringToInt=x=>parseInt(x,10);
class Flash{constructor(array=false){this.value=array?[]:{};}SetMemberFlashInt(k,v){this.value[k]=v;}SetMemberFlashString(k,v){this.value[k]=v;}SetMemberFlashBool(k,v){this.value[k]=v;}SetMemberFlashNumber(k,v){this.value[k]=v;}SetMemberFlashArray(k,v){this.value[k]=v.value;}PushBackFlashObject(v){this.value.push(v.value);}GetLength(){return this.value.length;}}
let publications,preferencePublications,logs,currentWorld,currentHUD,currentModule,world,game,theGame,moduleFixture,nativeHook,flashHook,enabledPreference,directionPreference,lookaheadPreference,tickCalls,currentFlash,storageMissing;
function TravelerReadSharedPreference(k){assert.ok(['minimap_guidance_enabled','show_native_quest_direction','minimap_lookahead_visits'].includes(k));return k==='minimap_guidance_enabled'?enabledPreference:k==='show_native_quest_direction'?directionPreference:lookaheadPreference;}
function TravelerSharedPreferenceValueValid(k,v){assert.equal(k,'minimap_lookahead_visits');return /^(?:[1-9]|1[0-9]|20)$/.test(v);}
function OnTravelerMinimapConfigured(...args){return NativeConfigured.call(moduleFixture,...args);}
function wrappedMethod(delta){tickCalls++;return false;}
const storage={CreateTempFlashObject(){if(flashHook)flashHook();return new Flash();},CreateTempFlashArray(){return new Flash(true);},SetFlashObject(channel,payload){assert.ok(['hud.minimap.traveler.route','hud.minimap.traveler.preferences'].includes(channel));(channel==='hud.minimap.traveler.route'?publications:preferencePublications).push(payload.value);}};
function GetModuleFlash(){return currentFlash;}function GetModuleFlashValueStorage(){return storageMissing?null:storage;}function LogChannel(c,s){logs.push(s);}
function setup(){storageMissing=false;travelerMinimapGeneration=travelerMinimapRevision=travelerMinimapPreferenceRevision=0;travelerMinimapPreferenceElapsed=0;travelerMinimapPreferenceSignature='';travelerMinimapGroundSerial=0;travelerMinimapGuidanceEnabled=false;travelerMinimapWorld=null;travelerMinimapWorldName='';travelerMinimapDisplayed=false;travelerMinimapFlash=null;currentFlash={};enabledPreference={available:true,value:'true',reason:''};directionPreference={available:true,value:'false',reason:''};lookaheadPreference={available:true,value:'5',reason:''};tickCalls=0;publications=[];preferencePublications=[];logs=[];nativeHook=flashHook=null;world={GetPath:()=>String.raw`levels\test\test.w2w`};currentWorld=world;moduleFixture={TravelerPublishMinimapLocalRoute,TravelerPublishMinimapPreferences,TravelerPublishMinimapGroundRoute,TravelerPublishMinimapGeometry};currentModule=moduleFixture;currentHUD={GetHudModule(name){assert.equal(name,'Minimap2Module');if(nativeHook)nativeHook('module');return currentModule;}};game={TravelerGroundGuidanceRead(){return {active:false};},TravelerGroundGuidanceIntent(){return false;},GetWorld(){if(nativeHook)nativeHook('world');return currentWorld;},GetHud(){if(nativeHook)nativeHook('hud');return currentHUD;}};theGame=game;OnTravelerMinimapConfigured(1,'test');}
function result(points=[{X:0,Y:0,Z:0},{X:14,Y:2,Z:0}]){points.Size=()=>points.length;return {status:'complete',points};}
function publish(r=result(),clear=false){return TravelerPublishMinimapLocalRoute.call(moduleFixture,world,r,clear);}
let passed=0;function check(n,fn){try{setup();fn();passed++;console.log('PASS '+n);}catch(e){console.error('FAIL '+n+': '+e.stack);process.exitCode=1;}}
'''
TESTS=r'''
check('configuration only binds exact native world basename and increasing generation',()=>{assert.equal(travelerMinimapGeneration,1);OnTravelerMinimapConfigured(2,'foreign');assert.equal(travelerMinimapGeneration,1);OnTravelerMinimapConfigured(1,'test');assert.equal(travelerMinimapGeneration,1);assert.equal(publications.length,0);});
check('new Flash instance can bind generation1 but old-generation same instance cannot',()=>{OnTravelerMinimapConfigured(3,'test');OnTravelerMinimapConfigured(1,'test');assert.equal(travelerMinimapGeneration,3);currentFlash={};OnTravelerMinimapConfigured(1,'test');assert.equal(travelerMinimapGeneration,1);assert.equal(travelerMinimapFlash,currentFlash);});
check('complete local XYZ is published with diagnostic scope and no content visit',()=>{assert.equal(publish(),true);const d=publications.at(-1);assert.equal(d.complete,true);assert.equal(d.token,1);assert.equal(d.scope,'verified_local_corridor');assert.equal(d.legs[0].content,false);assert.deepEqual(d.legs[0].points,[{x:0,y:0,z:0},{x:14,y:2,z:0}]);});
check('new-request clear and failed/invalid solve publish only empty incomplete snapshot',()=>{for(const [r,clear] of [[result(),true],[{...result(),status:'target_unavailable'},false],[result([]),false],[result([{X:0,Y:0,Z:0},{X:NaN,Y:0,Z:0}]),false],[result(Array.from({length:26},()=>({X:0,Y:0,Z:0}))),false]]){assert.equal(publish(r,clear),true);assert.equal(publications.at(-1).complete,false);assert.deepEqual(publications.at(-1).legs,[]);}assert.equal(publications.at(-1).token,5);});
check('disabled preference hides only planner channel and stock tick runs exactly once',()=>{publish();enabledPreference={available:true,value:'false',reason:''};assert.equal(OnTick.call(moduleFixture,1),false);assert.equal(tickCalls,1);assert.equal(preferencePublications.at(-1).guidanceEnabled,false);enabledPreference.value='true';OnTick.call(moduleFixture,1);assert.equal(publications.length,1);assert.equal(preferencePublications.at(-1).guidanceEnabled,true);});
check('foreign world HUD/module and global game cannot publish',()=>{currentWorld={};assert.equal(publish(),false);setup();currentModule={};assert.equal(publish(),false);setup();theGame=null;assert.equal(publish(),false);assert.equal(publications.length,0);});
check('Flash allocation reentry cancels stale geometry before native commit',()=>{let once=false;flashHook=()=>{if(!once){once=true;travelerMinimapRevision=7;}};assert.equal(publish(),false);assert.equal(publications.length,0);assert.equal(travelerMinimapRevision,7);});
check('Flash allocation global game replacement cannot retain old session publication',()=>{flashHook=()=>{theGame={};};assert.equal(publish(),false);assert.equal(publications.length,0);});
check('last native module getter replacing world rejects before commit',()=>{let n=0;nativeHook=which=>{if(which==='module'&&++n===2)currentWorld={};};assert.equal(publish(),false);assert.equal(publications.length,0);});
check('exact originating map request must remain valid after HUD lookup',()=>{const map={TravelerMapRouteValidateRequest(){return 'stale_request';}};traveler_minimap_publish_local(map,1,1,'test','world',1,0,result(),false);assert.equal(publications.length,0);});
check('native envelope executes actual AS receiver/window with no fabricated itinerary',()=>{publish();const receiver=new TravelerMinimapRoute();receiver.configure(1,'test');assert.equal(receiver.accept(publications.at(-1)),true);assert.equal(receiver.window()[0].content,false);publish(result(),true);assert.equal(receiver.accept(publications.at(-1)),false);assert.deepEqual(receiver.window(),[]);});
check('preferences publish independently bounded lookahead and optional native direction',()=>{assert.equal(preferencePublications.length,1);assert.equal(preferencePublications[0].nativeQuestDirection,false);directionPreference.value='true';lookaheadPreference.value='7';OnTick.call(moduleFixture,.1);assert.equal(preferencePublications.length,1);OnTick.call(moduleFixture,.15);assert.equal(preferencePublications.length,2);assert.equal(preferencePublications.at(-1).lookahead,7);assert.equal(preferencePublications.at(-1).nativeQuestDirection,true);assert.equal(publications.length,0);OnTick.call(moduleFixture,1);assert.equal(preferencePublications.length,2);});
check('invalid stored lookahead disables guidance and never reads world route mode',()=>{lookaheadPreference={available:true,value:'100',reason:'invalid_stored_value'};OnTick.call(moduleFixture,1);assert.equal(preferencePublications.at(-1).guidanceEnabled,false);assert.equal(preferencePublications.at(-1).lookahead,5);});
check('last preference module getter replacing world cannot publish',()=>{lookaheadPreference.value='2';let n=0;nativeHook=which=>{if(which==='module'&&++n===2)currentWorld={};};assert.equal(TravelerPublishMinimapPreferences.call(moduleFixture,false),false);assert.equal(preferencePublications.length,1);});
check('missing native Flash storage rejects prefs and geometry without a commit',()=>{storageMissing=true;lookaheadPreference.value='2';assert.equal(TravelerPublishMinimapPreferences.call(moduleFixture,true),false);assert.equal(publish(),false);assert.equal(publications.length,0);assert.equal(preferencePublications.length,1);assert.equal(travelerMinimapRevision,0);});
if(!process.exitCode)console.log(JSON.stringify({nativeSourceChecks:passed,nativeCompilation:false}));
'''
def run(source):return subprocess.run(['node','-e',AS.model(AS.MODEL.read_text())+FIXTURE+transpile(source)+TESTS],capture_output=True,text=True)
def native_declaration(source):
 # Native OnTick is an event with implicit bool. Check BEFORE type erasure.
 header=re.search(r"@wrapMethod\(CR4HudModuleMinimap2\)\s*function OnTick\(timeDelta\s*:\s*float\)\s*\{",source)
 assert header, "Native OnTick wrapper must retain implicit event return type"
 body=source[header.end():source.index("@addMethod",header.end())]
 assert body.count("wrappedMethod(timeDelta)")==1 and "return stockResult;" in body
 configured=re.search(r'event OnTravelerMinimapConfigured\([^)]*\) : void\s*\{',source)
 assert configured
 end=source.index('@addMethod',configured.end())
 assert 'return;' not in source[configured.end():end], "Native event exits must return implicit bool"
 assert 'return true;' in source[configured.end():end]
 return True

def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();source=SOURCE.read_text();native_declaration(source);print('PASS raw native event wrapper declaration');
 try: native_declaration(source.replace('function OnTick(timeDelta : float)', 'function OnTick(timeDelta : float) : bool'))
 except AssertionError: print('PASS native explicit return type rejected before lowering')
 else: raise AssertionError('Raw native declaration regression missing')
 try: native_declaration(source.replace('return false;', 'return;', 1))
 except AssertionError: print('PASS native bare event return rejected before lowering')
 else: raise AssertionError('Raw native return regression missing')
 r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  changes=[('partial route admitted',source.replace('result.status == "complete"','true')),('write CAS bypassed',source.replace('revision != travelerMinimapRevision + 1','false')),('native world mismatch ignored',source.replace('game.GetWorld() != world','false')),('global game fence removed',source.replace('theGame != game','false')),('local scope falsely counts visit',source.replace('"content", false','"content", true')),('lookahead setting ignored',source.replace('count = StringToInt(lookahead.value);','count = 5;')),('native direction setting ignored',source.replace('nativeDirection = direction.available && direction.reason != "invalid_stored_value" && direction.value == "true";','nativeDirection = true;')),('world route incorrectly gates minimap',source.replace('TravelerReadSharedPreference("minimap_guidance_enabled")','TravelerReadSharedPreference("world_route_mode")'))]
  for n,c in changes:
   r=run(c);assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,n;print('PASS mutant',n)
if __name__=='__main__':main()

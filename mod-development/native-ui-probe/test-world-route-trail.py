#!/usr/bin/env python3
"""Actual WS sampler/pool at explicit trace/entity/resource boundaries. No WCC/render claim."""
import argparse,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_world_route_trail.ws'

def transpile(source):
 source=re.sub(r'//[^\n]*','',source)
 source=re.sub(r'@(?:addField|addMethod|wrapMethod)\([^)]*\)','',source)
 source=source.replace('private var ','var ').replace('class TravelerWorldRouteFootprint extends IScriptable','class TravelerWorldRouteFootprint')
 a=source.index('class TravelerWorldRouteFootprint');b=source.index('struct TravelerWorldTrailSample')
 cls=source[a:b]
 cls=cls.replace('public var visualEntity : CEntity;', 'VISUAL_FIELD')
 cls=re.sub(r'(?<![\w.])visualEntity\b', 'this.visualEntity', cls).replace('VISUAL_FIELD', 'visualEntity = null;')
 cls=cls.replace('function ','').replace('out decal : CComponent, out mist : CComponent','components')
 cls=cls.replace('decal = this.visualEntity.GetComponent("traveler_route_decal");','const decal = components.decal = this.visualEntity.GetComponent("traveler_route_decal");')
 cls=cls.replace('mist = this.visualEntity.GetComponent("traveler_route_mist");','const mist = components.mist = this.visualEntity.GetComponent("traveler_route_mist");')
 cls=cls.replace('var decal, mist : CComponent;', 'var parts={};')
 cls=cls.replace('TravelerTrailComponents(decal, mist)', 'this.TravelerTrailComponents(parts)').replace('decal.Set', 'parts.decal.Set').replace('mist.Set','parts.mist.Set').replace('decal.IsEnabled()', 'parts.decal.IsEnabled()').replace('mist.IsEnabled()', 'parts.mist.IsEnabled()')
 cls=cls.replace('(CDecalComponent)decal','castDecal(parts.decal)').replace('(CParticleComponent)mist','castMist(parts.mist)')
 cls=cls.replace('== this','== this').replace('TravelerTrailHide();','this.TravelerTrailHide();')
 source=source[:a]+cls+source[b:]
 source=re.sub(r'struct TravelerWorldTrailSample\s*\{[^}]+\}', 'function TravelerWorldTrailSample(){return {valid:false,position:vec(),tangent:vec()};}',source)
 source=source.replace('var result : TravelerWorldTrailSample;', 'var result = TravelerWorldTrailSample();').replace('var sample : TravelerWorldTrailSample;', 'var sample = TravelerWorldTrailSample();')
 source=re.sub(r'var ([\w, ]+)\s*:\s*(int|float|bool)\s*;',lambda m:'var '+','.join(n.strip()+'='+('false' if m[2]=='bool' else '0') for n in m[1].split(','))+';',source)
 source=re.sub(r':\s*array<[^>]+>', '',source)
 source=re.sub(r':\s*(?:bool|float|int|void|CR4Game|CComponent|CDecalComponent|CParticleComponent|CEntityTemplate|CEntity|CActor|ESaveGameType|CR4GuiManager|Vector|EulerAngles|TravelerGroundGuidance|TravelerWorldTrailSample|TravelerWorldRouteFootprint|TravelerSharedPreferenceRead)(?=[\s,);{])','',source)
 source=re.sub(r'\((?:CActor|CEntityTemplate|TravelerWorldRouteFootprint|float)\)', '',source)
 source=source.replace('NULL','null')
 source=re.sub(r'(\d+)\.f\b',r'\1',source);source=re.sub(r'(\d+(?:\.\d+)?)f\b',r'\1',source)
 source=source.replace('var rotation ;', 'var rotation={Yaw:0,Pitch:0,Roll:0};')
 source=source.replace('var old ;', 'var old = new WSArray();').replace('old = travelerWorldTrailEntities;', 'old = new WSArray(...travelerWorldTrailEntities);')
 # Native Vector is a value type. These exact actual-source operations preserve it.
 for old,new in [('delta = b-a','delta = sub(b,a)'),('VecDot(playerPosition-a, delta)','VecDot(sub(playerPosition,a), delta)'),('projected = a+delta*t','projected = add(a,mul(delta,t))'),('result.position = a+delta*(remaining/length)','result.position = add(a,mul(delta,remaining/length))'),('traceA = sample.position;traceB = sample.position;', 'traceA = {...sample.position};traceB = {...sample.position};')]:source=source.replace(old,new)
 source=source.replace('var position, hit, normal, forward, right, traceA, traceB ;', 'var position, hit=vec(), normal=vec(), forward, right, traceA, traceB;')
 methods=['TravelerWorldTrailClear','TravelerWorldTrailCurrent','TravelerWorldTrailReject','TravelerWorldTrailRenderCurrent','TravelerWorldTrailTick','TravelerGroundGuidanceRead','TravelerGroundGuidanceIntent','GetWorld','GetGuiManager','IsFocusModeActive','GetLocalTimeAsMilliseconds','CreateEntity']
 for method in methods:source=re.sub(r'(?<!function )(?<![\w.])'+method+r'\(',method+'.call(game,',source)
 source=source.replace('.call(game,)','.call(game)')
 assert not re.search(r'@|\bstruct\b|\bimport\b|:\s*(?:Traveler|CActor|bool|Vector)',source)
 return source

FIXTURE=r'''
const assert=require('node:assert/strict');
class WSArray extends Array{Size(){return this.length;}PushBack(v){this.push(v);}Clear(){this.length=0;}}
const vec=(X=0,Y=0,Z=0)=>({X,Y,Z}),add=(a,b)=>vec(a.X+b.X,a.Y+b.Y,a.Z+b.Z),sub=(a,b)=>vec(a.X-b.X,a.Y-b.Y,a.Z-b.Z),mul=(a,t)=>vec(a.X*t,a.Y*t,a.Z*t);
const VecDot=(a,b)=>a.X*b.X+a.Y*b.Y+a.Z*b.Z,VecLength=a=>Math.sqrt(VecDot(a,a)),VecDistance=(a,b)=>VecLength(sub(a,b)),VecNormalize=a=>mul(a,1/VecLength(a)),AbsF=Math.abs;
const VecHeading=a=>Math.atan2(a.Y,a.X)*180/Math.PI,Rad2Deg=x=>x*180/Math.PI,AtanF=Math.atan2,RotForward=r=>vec(Math.cos(r.Yaw*Math.PI/180),Math.sin(r.Yaw*Math.PI/180)),RotRight=r=>vec(-Math.sin(r.Yaw*Math.PI/180),Math.cos(r.Yaw*Math.PI/180));
const traveler_ground_position=p=>p&&[p.X,p.Y,p.Z].every(x=>Number.isFinite(x)&&Math.abs(x)<=1000000),PM_DontPersist='PM_DontPersist';
let game,theGame,thePlayer,world,clock,mode,senses,combat,menu,alive,resources,created,traceCalls,spawnCalls,hook,stockCalls,snapshot;
const castDecal=c=>c?.kind==='decal'?c:null,castMist=c=>c?.kind==='mist'?c:null;
function boundary(name){if(hook)hook(name);}
class Component{constructor(entity){this.entity=entity;this.enabled=true;this.visible=false;this.saved=true;}GetEntity(){boundary('component-owner');return this.entity;}SetEnabled(on){boundary('enable');this.enabled=on;}SetShouldSave(on){this.saved=on;}IsEnabled(){return this.enabled;}IsVisible(){return this.visible;}SetVisible(on){boundary('visibility');this.visible=on;}}
class NativeEntity{constructor(){this.destroyed=false;this.decal=new Component(this);this.decal.kind='decal';this.decal.diffuseTexture={};this.mist=new Component(this);this.mist.kind='mist';this.mist.particleSystem={visibleThroughWalls:false};this.position=vec();}GetComponent(n){boundary('component');return n==='traveler_route_decal'?this.decal:n==='traveler_route_mist'?this.mist:null;}GetComponentByClassName(n){return null;}StopAllEffects(){}Destroy(){boundary('destroy');this.destroyed=true;this.decal.enabled=false;this.mist.enabled=false;}TeleportWithRotation(p,r){boundary('teleport');this.position={...p};this.rotation={...r};}}
function newFootprint(){const f=new TravelerWorldRouteFootprint();f.visualEntity=new NativeEntity();f.decal=f.visualEntity.decal;f.mist=f.visualEntity.mist;Object.defineProperty(f,'destroyed',{get:()=>!f.visualEntity||f.visualEntity.destroyed});return f;}
function GetWorld(){boundary('world');return world;}function GetGuiManager(){return {IsAnyMenu(){boundary('menu');return menu;}};}function IsFocusModeActive(){boundary('senses');return senses;}function GetLocalTimeAsMilliseconds(){boundary('clock');return clock;}
function TravelerReadSharedPreference(k){assert.equal(k,'world_route_mode');boundary('prefs');return mode;}
function TravelerGroundGuidanceRead(){boundary('guidance');return {...snapshot,points:new WSArray(...snapshot.points)};}
function TravelerGroundGuidanceIntent(serial){return theGame===game&&snapshot.active&&snapshot.serial===serial&&thePlayer===snapshot.player;}
function LoadResource(path,isDepotPath){assert.equal(isDepotPath,true);boundary('resource');assert.ok(/^gameplay\/the_traveler\/world_route\/traveler_route_(left|right)\.w2ent$/.test(path));return resources?{path}:null;}
function CreateEntity(template,p,r,appearances,pose,adjust,persistence){spawnCalls++;assert.equal(persistence,PM_DontPersist);assert.equal(adjust,true);const e=new NativeEntity();e.position={...p};e.rotation={...r};e.template=template;created.push(e);boundary('spawn');return e;}
function wrappedMethod(){stockCalls++;return true;}
function setup(){clock=1000;senses=true;combat=menu=false;alive=resources=true;hook=null;created=[];traceCalls=spawnCalls=stockCalls=0;travelerWorldTrailEntities=new WSArray();travelerWorldTrailEpoch=travelerWorldTrailSerial=travelerWorldTrailElapsed=0;travelerWorldTrailBusy=travelerWorldTrailSaving=travelerWorldTrailAssetsMissing=false;mode={available:true,value:'witcher_senses',reason:''};world={StaticTrace(a,b,hit,normal){traceCalls++;Object.assign(hit,vec(a.X,a.Y,(a.Z+b.Z)/2));Object.assign(normal,vec(0,0,1));boundary('trace');return true;}};thePlayer={GetWorldPosition(){boundary('player-position');return vec();},IsInCombat(){boundary('combat');return combat;},IsAlive(){boundary('alive');return alive;}};game={GetWorld,GetGuiManager,IsFocusModeActive,GetLocalTimeAsMilliseconds,TravelerGroundGuidanceRead,TravelerGroundGuidanceIntent,TravelerWorldTrailCurrent,TravelerWorldTrailClear,TravelerWorldTrailReject,TravelerWorldTrailRenderCurrent};theGame=game;snapshot={active:true,serial:1,world,player:thePlayer,status:'complete',scope:'verified_local_corridor',points:new WSArray(vec(),vec(12))};}
function render(){return TravelerWorldTrailRenderCurrent.call(game);}
let passed=0,failed=0;function test(n,fn){try{setup();fn();passed++;console.log('PASS '+n);}catch(e){failed++;console.error('FAIL '+n+': '+e.stack);}}
'''
TESTS=r'''
test('actual 3D sampler returns only forward original polyline with bounded eight steps',()=>{for(let i=0;i<8;i++){const d=traveler_world_trail_sample(snapshot.points,vec(),i);assert.equal(d.valid,true);assert.ok(Math.abs(d.position.X-(.6+i*1.2))<1e-9);assert.deepEqual(d.tangent,vec(1));}assert.equal(traveler_world_trail_sample(snapshot.points,vec(),8).valid,false);assert.equal(traveler_world_trail_sample(snapshot.points,vec(0,0,.751),0).valid,false);});
test('vertical route geometry is retained and short route never extended',()=>{const d=traveler_world_trail_sample(new WSArray(vec(),vec(3,0,3)),vec(),0);assert.ok(Math.abs(d.position.X-d.position.Z)<1e-9);assert.equal(traveler_world_trail_sample(new WSArray(vec(),vec(.5)),vec(),0).valid,false);assert.equal(traveler_world_trail_sample(new WSArray(vec(),vec()),vec(),0).valid,false);assert.equal(traveler_world_trail_sample(new WSArray(vec(),vec(0,0,3)),vec(),0).valid,false);});
test('actual pool creates four per update then reuses eight nonpersistent owned entities',()=>{assert.equal(render(),true);assert.equal(spawnCalls,4);assert.equal(traceCalls,8);assert.equal(render(),true);assert.equal(spawnCalls,8);assert.equal(travelerWorldTrailEntities.length,8);assert.equal(render(),true);assert.equal(spawnCalls,8);assert.equal(created.filter(e=>e.decal.enabled&&e.mist.enabled).length,8);assert.ok(created.every(e=>!e.decal.saved&&!e.mist.saved));assert.ok(created[0].template.path.includes('left'));assert.ok(created[1].template.path.includes('right'));});
test('none invalid preference senses off and combat destroy only owned pool without changing preferences',()=>{for(const change of [()=>mode.value='none',()=>mode.reason='invalid_stored_value',()=>senses=false,()=>combat=true,()=>alive=false,()=>menu=true]){setup();render();change();assert.equal(render(),false);assert.equal(travelerWorldTrailEntities.length,0);assert.ok(created.every(e=>e.destroyed));}assert.equal(mode.value,'witcher_senses');});
test('always displays without senses while default senses remains read only',()=>{mode.value='always';senses=false;assert.equal(render(),true);assert.equal(mode.value,'always');});
test('inactive partial foreign-scope and changed world return no entity or traces',()=>{for(const change of [()=>snapshot.active=false,()=>snapshot.status='pending',()=>snapshot.scope='verified_itinerary_geometry',()=>world={}]){setup();change();assert.equal(render(),false);assert.equal(spawnCalls,0);assert.equal(traceCalls,0);}});
test('missing fixed authored template fails closed without stock clue fallback',()=>{resources=false;assert.equal(render(),false);assert.equal(spawnCalls,0);assert.equal(created.length,0);});
test('missing asset stops repeat tick resource/trace work until next game',()=>{resources=false;TravelerWorldTrailTick.call(game);const count=traceCalls;clock+=1000;TravelerWorldTrailTick.call(game);assert.equal(traceCalls,count);OnGameStarted.call(game,false);resources=true;clock+=1000;TravelerWorldTrailTick.call(game);assert.ok(spawnCalls>0);});
test('native visibility at birth is required before manager disables simulation',()=>{const f=newFootprint();f.decal.visible=true;assert.equal(f.TravelerTrailPrepare(),false);assert.equal(f.decal.saved,true);});
test('native CEntity wrapper accepts invisible enabled components then disables them',()=>{const f=newFootprint();assert.equal(f.decal.enabled,true);assert.equal(f.TravelerTrailPrepare(),true);assert.equal(f.decal.enabled,false);assert.equal(f.mist.enabled,false);assert.equal(f.decal.visible,false);});
test('visual component types textures and ordinary depth are required',()=>{for(const change of [e=>e.decal.kind='interaction',e=>e.decal.diffuseTexture=null,e=>e.mist.particleSystem=null,e=>e.mist.particleSystem.visibleThroughWalls=true]){const e=newFootprint();change(e);assert.equal(e.TravelerTrailPrepare(),false);}});
test('wrong floor steep normal miss or malformed contact hide owned slots no fallback',()=>{render();for(const how of ['miss','floor','steep','nan']){world.StaticTrace=(a,b,hit,normal)=>{traceCalls++;Object.assign(hit,vec(a.X,a.Y,how==='floor'?1:how==='nan'?NaN:0));Object.assign(normal,how==='steep'?vec(0,1,0):vec(0,0,1));return how!=='miss';};assert.equal(render(),true);assert.ok(created.every(e=>!e.decal.enabled));}});
test('native trace replacement and overbudget destroy old visuals without further queries',()=>{for(const change of [()=>world={},()=>clock+=26,()=>snapshot.serial++,()=>theGame={}]){setup();render();const before=traceCalls;hook=n=>{if(n==='trace')change();};assert.equal(render(),false);assert.equal(traceCalls,before+1);assert.ok(created.every(e=>e.destroyed));}});
test('stale synchronous spawn is destroyed before any activation',()=>{hook=n=>{if(n==='spawn')snapshot.serial++;};assert.equal(render(),false);assert.equal(spawnCalls,1);assert.equal(created[0].destroyed,true);assert.equal(created[0].decal.enabled,false);assert.equal(travelerWorldTrailEntities.length,0);});
test('new intent and detached cleanup cannot remove newer owned pool',()=>{render();let replacement;hook=n=>{if(n==='destroy'&&!replacement){replacement=newFootprint();travelerWorldTrailEpoch++;travelerWorldTrailEntities.PushBack(replacement);}};TravelerWorldTrailClear.call(game);assert.deepEqual([...travelerWorldTrailEntities],[replacement]);assert.equal(replacement.destroyed,false);});
test('route serial replacement retires old pool and rebuilds only new serial',()=>{render();const old=created.slice();snapshot.serial=2;assert.equal(render(),true);assert.ok(old.every(e=>e.destroyed));assert.equal(travelerWorldTrailSerial,2);assert.equal(travelerWorldTrailEntities.length,4);});
test('native component lookup loss does not enable stale art',()=>{hook=n=>{if(n==='component')snapshot.active=false;};assert.equal(render(),false);assert.ok(created.every(e=>e.destroyed&&!e.decal.enabled&&!e.mist.enabled));});
test('save start clears and blocks visuals until complete without saving or unlocking',()=>{render();OnSaveStarted.call(game,'Manual');assert.equal(stockCalls,1);assert.equal(travelerWorldTrailSaving,true);assert.ok(created.every(e=>e.destroyed));assert.equal(render(),false);OnSaveCompleted.call(game,'Manual',true);assert.equal(stockCalls,2);assert.equal(render(),true);});
test('world end clears old pool and restored start resets only owned transient fields',()=>{render();OnGameEnded.call(game);assert.equal(stockCalls,1);assert.equal(render(),false);OnGameStarted.call(game,true);assert.equal(stockCalls,2);assert.equal(render(),true);});
test('renderer tick rate limits work without an automatic production hook',()=>{TravelerWorldTrailTick.call(game);const n=traceCalls;clock+=100;TravelerWorldTrailTick.call(game);assert.equal(traceCalls,n);clock+=150;TravelerWorldTrailTick.call(game);assert.ok(traceCalls>n);assert.equal(stockCalls,0);});
if(failed)process.exit(1);console.log(passed+' actual world-trail source cases passed');
'''

def run(source):return subprocess.run(['node','-e',FIXTURE+transpile(source)+TESTS],capture_output=True,text=True,timeout=30)
def raw_audit(source):
 native=Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts')
 assert 'PM_DontPersist' in (native/'game/temp.ws').read_text(encoding='utf-8-sig')
 resource=(native/'core/resource.ws').read_text(encoding='utf-8-sig')
 assert re.search(r'import function LoadResource\(\s*resource\s*:\s*string,\s*optional isDepotPath\s*:\s*bool\s*\)\s*:\s*CResource',resource)
 journal=(native/'game/journal.ws').read_text(encoding='utf-8-sig')
 assert re.search(r'LoadResource\(\s*"gameplay[^"\n]+\.journal",\s*true\s*\)',journal), 'Actual stock depot-path call required'
 calls=re.findall(r'LoadResource\(([^)]+)\)',source)
 assert calls==['"gameplay/the_traveler/world_route/traveler_route_left.w2ent", true','"gameplay/the_traveler/world_route/traveler_route_right.w2ent", true'], 'Only exact STRING depot-path loads allowed before lowering'
 for name in ['VecHeading','RotForward','RotRight','AtanF','Rad2Deg','VecDot','VecLength']:
  assert re.search(r'function\s+'+name+r'\(', (native/'core/math.ws').read_text(encoding='utf-8-sig')),name
 game=(native/'game/r4Game.ws').read_text(encoding='utf-8-sig')
 for name in ['OnSaveStarted','OnSaveCompleted','OnGameStarted','OnGameEnded']:
  header=re.search(r'@wrapMethod\(CR4Game\)\s*function '+name+r'\([^)]*\)\s*\{',source);assert header,name
  end=source.find('@wrapMethod',header.end());body=source[header.end():end if end>=0 else None];assert body.count('wrappedMethod(')==1,name
  assert re.search(r'(?:event|function)\s+'+name+r'\(',game),name
 for forbidden in ['DebugDraw','W3MonsterClue','SetFocusMode','SaveGame(','Unlock','SetTracked','SetFacts','CreateEntityAsync']:
  assert forbidden not in source,forbidden
 assert 'saved var' not in source
 assert not re.search(r'function OnTick\(',source), 'No arbitrary Known corridor may activate as next-content product trail'

def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();source=SOURCE.read_text();raw_audit(source);print('PASS raw native signatures/nonpersistent enum stock use and no gameplay setters')
 for wrong in [source.replace('LoadResource("gameplay/the_traveler/world_route/traveler_route_left.w2ent", true)', "LoadResource('gameplay/the_traveler/world_route/traveler_route_left.w2ent', true)"),source.replace(', true);', ');')]:
  try:raw_audit(wrong)
  except AssertionError:pass
  else:raise AssertionError('Raw native resource-call regression was accepted')
 print('PASS raw native rejects name-literal depot paths and missing isDepotPath=true')
 r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  changes=[('native birth visibility','visualDecal.IsVisible() || visualMist.IsVisible() ||','false ||'),('combat suppression',' || thePlayer.IsInCombat()',''),('mode none','mode.value == "always"','true'),('floor guard','VecDistance(hit, sample.position) > 0.2f','false'),('budget','now-started > 25','false'),('spawn cap','newCount >= 4','false'),('route serial final fence','TravelerGroundGuidanceIntent(snapshot.serial)','true'),('sampler bound','index >= 8','index >= 100'),('owned detach','travelerWorldTrailEntities.Clear();travelerWorldTrailSerial = 0;','travelerWorldTrailSerial = 0;'),('missing asset backoff','travelerWorldTrailBusy || travelerWorldTrailAssetsMissing ||','travelerWorldTrailBusy ||')]
  for name,old,new in changes:
   assert old in source,name;r=run(source.replace(old,new,1));assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,name;print('PASS mutation',name)
if __name__=='__main__':main()

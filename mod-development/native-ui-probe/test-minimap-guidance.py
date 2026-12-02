#!/usr/bin/env python3
"""Execute owned AS model/renderer with affine display-tree native boundaries.
No AVM2, native pixel, floor-connectivity or itinerary geometry completeness proof.
"""
import argparse,ast,importlib.util,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'source/TravelerMinimapRoute.as';RENDER=ROOT/'source/PlannerMinimapGuidance.as.inc'
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
COMPOSE=load('minimap_compose',ROOT/'compose-minimap-guidance.py')
def syntax(source):
 source=re.sub(r'//[^\n]*','',source)
 source=re.sub(r'\b(?:private|public|protected)\s+','',source)
 source=re.sub(r':\s*(?:int|Number|Boolean|String|Object|Array|void|Event|Sprite|MovieClip|Class|MapPin|Point|Rectangle|TravelerMinimapRoute)(?=[\s,)=;{])','',source)
 source=re.sub(r'(\w+(?:\.\w+)*)\s+is\s+Array',r'Array.isArray(\1)',source)
 source=re.sub(r'\s+as\s+(?:Class|MovieClip)', '',source)
 return source
def model(source):
 body=source[source.index('{',source.index('public class'))+1:source.rfind('}')].rsplit('}',1)[0]
 body=re.sub(r'public function TravelerMinimapRoute\s*\(\s*\)\s*\{\s*super\(\);\s*\}','',body)
 return 'function TravelerMinimapRoute(){'+syntax(body)+'return {configure,clear,accept,window,clip};}'
tree=ast.parse((ROOT/'test-route-display-probe.py').read_text())
AFFINE=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='preamble' for t in n.targets))
AFFINE=AFFINE[:AFFINE.index('let mcHubMap,')].replace('const Event={ENTER_FRAME:"frame"};','const Event={ENTER_FRAME:"frame",REMOVED_FROM_STAGE:"removed"};')
BOUNDARY=r'''
let menu,mcCommonMap,mcCommonMapMask,m_worldName,m_isInterior,m_isDebug,m_playerWorldPosZ,stage,listeners,events,stockChildren,cachedPush,mcPlayerMarker,m_playerWorldPosX,m_playerWorldPosY,m_radiusSquared,_highlightedMapPin,_mapPins;
const HEIGHT_THRESHOLD=4;
function WorldToMapX(x){return x/2;}function WorldToMapY(y){return -y/2;}
function globalToLocal(p){return menu.globalToLocal(p);}function localToGlobal(p){return menu.localToGlobal(p);}
function addEventListener(t,f){if(!listeners.has(t))listeners.set(t,new Set());listeners.get(t).add(f);}
function removeEventListener(t,f){listeners.get(t)?.delete(f);}
function registerDataBinding(name,cb){assert.ok(['hud.minimap.traveler.route','hud.minimap.traveler.preferences'].includes(name));events.push(['binding',cb]);if(cachedPush)cb(cachedPush);}
function getDefinitionByName(n){assert.equal(n,"QuestDirectionCurrentMain");return Sprite;}
function addChild(o){return menu.addChild(o);}
function GetCameraAngle(){return 15;}
function pref(extra={}){return {schemaVersion:1,token:1,generation:tmmGeneration,worldName:m_worldName,guidanceEnabled:true,nativeQuestDirection:false,lookahead:5,...extra};}
function GameEvent(type,name,args){Object.assign(this,{type,name,args});}GameEvent.CALL='call';
function dispatchEvent(e){events.push(e);}
function setup(){menu=new Sprite();mcCommonMap=new Sprite();menu.addChild(mcCommonMap);const container=new Sprite();mcCommonMap.addChild(container);mcCommonMap.mcCommonMapContainer=container;mcCommonMap.GetMapPinScale=()=>1;mcCommonMapMask=new Sprite();mcCommonMapMask.bounds=new Rectangle(-50,-50,100,100);menu.addChild(mcCommonMapMask);mcCommonMap.mask=mcCommonMapMask;stockChildren=mcCommonMap.children.slice();m_worldName='test';m_isInterior=m_isDebug=false;m_playerWorldPosZ=m_playerWorldPosX=m_playerWorldPosY=0;m_radiusSquared=10000;mcPlayerMarker=new Sprite();menu.addChild(mcPlayerMarker);_highlightedMapPin=null;_mapPins={};mcCommonMap.TravelerReadHighlightedQuest=TravelerReadHighlightedQuest;stage={};listeners=new Map();events=[];cachedPush=null;tmmModel=tmmRoot=tmmQuestArrow=null;tmmPreferencesReady=false;tmmPreferenceToken=0;tmmGeneration=0;tmmRegistered=tmmReceivingEnabled=false;tmmConfigure();tmmReceivePreferences(pref());}
function p(x,y=0,z=0){return {x,y,z};}function leg(id,content=true,completed=false){return {visitId:id,content,completed,points:[p(0),p(20)]};}
function env(legs=[leg('local',false)],extra={}){return {schemaVersion:1,token:1,generation:tmmGeneration,worldName:m_worldName,complete:true,scope:'verified_local_corridor',lookahead:5,legs,...extra};}
function itinerary(rows,limit=5){return env(rows,{scope:'verified_itinerary_geometry',lookahead:limit});}
function frame(){for(const f of [...listeners.get('frame')??[]])f({});}
function vertices(){return tmmRoot.graphics.commands.filter(c=>c[0]=='move'||c[0]=='line').map(c=>c.slice(1));}
let passed=0;function check(name,fn){setup();try{fn();passed++;console.log('PASS '+name);}catch(e){console.error('FAIL '+name+': '+e.stack);process.exitCode=1;}}
'''
TESTS=r'''
check('configure registers separate channel with no implicit route/native direction writes',()=>{assert.equal(tmmRoot,null);assert.equal(events[0][0],'binding');assert.equal(events[2].name,'OnTravelerMinimapConfigured');assert.equal(listeners.get('frame')?.size??0,1);});
check('cached registration push cannot resurrect route from an earlier HUD',()=>{tmmModel=null;tmmGeneration=0;tmmRegistered=tmmReceivingEnabled=false;cachedPush=env();tmmConfigure();frame();assert.equal(tmmRoot,null);assert.deepEqual(tmmModel.window(),[]);});
check('only later frame draws copied original XYZ local geometry below unchanged stock pins',()=>{const e=env();tmmReceive(e);assert.equal(tmmRoot,null);e.legs[0].points[1].x=900;frame();assert.deepEqual(vertices(),[[0,0],[10,0]]);assert.deepEqual(mcCommonMap.children.filter(x=>x!==tmmRoot),stockChildren);assert.equal(mcCommonMap.children[0],tmmRoot);assert.equal(mcCommonMap.mask,mcCommonMapMask);assert.equal(tmmRoot.mouseEnabled,false);});
check('matching malformed response consumes token and hides previous overlay',()=>{tmmReceive(env());frame();tmmReceive(env([],{token:2}));assert.equal(tmmRoot,null);tmmReceive(env(undefined,{token:2}));frame();assert.equal(tmmRoot,null);});
check('old world generation and reused token cannot delete newer route',()=>{tmmReceive(env());frame();const root=tmmRoot;for(const patch of [{token:0},{token:'2'},{token:1},{token:2,generation:99},{token:2,worldName:'foreign'}])tmmReceive(env(undefined,patch));assert.equal(tmmRoot,root);});
check('model rejects exact foreign generation/world before copying replacement',()=>{assert.equal(tmmModel.accept(env(undefined,{token:2,generation:99})),false);assert.equal(tmmModel.accept(env(undefined,{token:2,worldName:'foreign'})),false);assert.deepEqual(tmmModel.window(),[]);});
check('invalid metadata and record types fail closed',()=>{for(const patch of [{schemaVersion:true},{schemaVersion:'1'},{complete:1},{scope:'global_route'},{lookahead:0},{lookahead:65},{lookahead:'5'},{legs:[]},{legs:[leg('content')]}]){setup();tmmReceive(env(undefined,patch));frame();assert.equal(tmmRoot,null);}for(const bad of [null,[],{x:'0',y:0,z:0},p(Infinity),p(NaN),p(0,0,1000001)]){setup();const l=leg('local',false);l.points[1]=bad;tmmReceive(env([l]));frame();assert.equal(tmmRoot,null);}});
check('window counts five remaining content visits independent of point density',()=>{const rows=Array.from({length:8},(_,i)=>leg('visit'+i));rows[0].points=Array.from({length:64},(_,i)=>p(i));assert.equal(tmmModel.accept(itinerary(rows)),true);assert.deepEqual(tmmModel.window().map(x=>x.visitId),['visit0','visit1','visit2','visit3','visit4']);});
check('completed visits skip guidance while input/order remains unchanged',()=>{const rows=[leg('done',true,true),leg('a'),leg('b'),leg('doneLater',true,true),leg('c')];const copy=JSON.stringify(rows);tmmModel.accept(itinerary(rows,2));assert.deepEqual(tmmModel.window().map(x=>x.visitId),['a','b']);assert.equal(JSON.stringify(rows),copy);});
check('required transport attached to selected visit does not consume window or extend past it',()=>{const rows=[leg('a',false),leg('a'),leg('b',false),leg('b'),leg('c',false),leg('c')];tmmModel.accept(itinerary(rows,2));assert.deepEqual(tmmModel.window().map(x=>[x.visitId,x.content]),[['a',false],['a',true],['b',false],['b',true]]);});
check('transport for completed visit and orphan trailing transport never drawn',()=>{tmmModel.accept(itinerary([leg('done',false),leg('done',true,true),leg('next'),leg('orphan',false)],1));assert.deepEqual(tmmModel.window().map(x=>x.visitId),['next']);});
check('grouped actions count once but genuine return with new visit identity counts again',()=>{tmmModel.accept(itinerary([leg('a'),leg('a'),leg('b'),leg('return-a'),leg('c')],3));assert.deepEqual(tmmModel.window().map(x=>x.visitId),['a','a','b','return-a']);});
check('bounded64legs256points and configured1..64 content limit',()=>{assert.equal(tmmModel.accept(itinerary(Array.from({length:64},(_,i)=>leg('v'+i)),64)),true);assert.equal(tmmModel.window().length,64);assert.equal(tmmModel.accept({...itinerary(Array.from({length:65},(_,i)=>leg('v'+i))),token:2}),false);setup();const rows=Array.from({length:4},(_,i)=>({...leg('v'+i),points:Array.from({length:64},(_,j)=>p(j))}));assert.equal(tmmModel.accept(itinerary(rows)),true);assert.equal(tmmModel.accept({...itinerary([...rows,leg('extra')]),token:2}),false);});
check('point getter cannot expand work beyond captured array bound',()=>{const points=[p(0),p(1)];let reads=0;const grow={get x(){reads++;if(points.length<300)points.push(grow);return 1;},y:0,z:0};points[1]=grow;assert.equal(tmmModel.accept(env([{...leg('local',false),points}])),false);assert.ok(reads<=2);assert.deepEqual(tmmModel.window(),[]);});
check('row growth or later-row point shrink rejects bounded copied snapshot',()=>{const rows=[leg('a'),leg('b')];Object.defineProperty(rows[0].points[0],'x',{get(){rows.push(leg('extra'));return 0;}});assert.equal(tmmModel.accept(itinerary(rows)),false);setup();const again=[leg('a'),leg('b')];Object.defineProperty(again[1].points[0],'x',{get(){again[0].points.pop();return 0;}});assert.equal(tmmModel.accept(itinerary(again)),false);assert.deepEqual(tmmModel.window(),[]);});
check('immutable copied window and envelope mutation cannot change accepted route',()=>{const e=itinerary([leg('a')]);tmmModel.accept(e);e.legs[0].visitId='bad';const w=tmmModel.window();w[0].points[0].x=999;assert.equal(tmmModel.window()[0].points[0].x,0);assert.equal(tmmModel.window()[0].visitId,'a');});
check('getter reentry cannot replace newer generation or accepted route',()=>{const e=env();Object.defineProperty(e,'legs',{get(){tmmModel.configure(2,'new');return [leg('old',false)];}});assert.equal(tmmModel.accept(e),false);assert.deepEqual(tmmModel.window(),[]);});
check('circle clips crossing segment with both endpoints outside and rejects invisible/tangent portions',()=>{assert.deepEqual(tmmModel.clip(-2,0,2,0,0,0,1),[{x:-1,y:0},{x:1,y:0}]);assert.deepEqual(tmmModel.clip(-2,2,2,2,0,0,1),[]);assert.deepEqual(tmmModel.clip(-2,1,2,1,0,0,1),[]);assert.deepEqual(tmmModel.clip(0,0,.5,0,0,0,1),[{x:0,y:0},{x:.5,y:0}]);});
check('actual renderer only issues viewport portion retaining native mask',()=>{tmmReceive(env([{...leg('local',false),points:[p(-200),p(200)]}]));frame();assert.deepEqual(vertices(),[[-50,0],[50,0]]);assert.equal(mcCommonMap.mask,mcCommonMapMask);});
check('native zoom rotation player translation and ancestor transforms are reused',()=>{menu.matrix=[2,0,0,3,100,200];mcCommonMap.matrix=[0,2,-2,0,0,0];mcCommonMap.mcCommonMapContainer.matrix=[1,0,0,1,-5,3];tmmReceive(env());frame();assert.deepEqual(vertices(),[[-5,3],[5,3]]);mcCommonMap.mcCommonMapContainer.matrix[4]=-7;frame();assert.deepEqual(vertices(),[[-7,3],[3,3]]);});
check('height safety band omits other floors and exterior-only transition clears permanently',()=>{tmmReceive(env([{...leg('local',false),points:[p(0,0,5),p(20,0,5)]}]));frame();assert.deepEqual(vertices(),[]);m_isInterior=true;frame();assert.equal(tmmRoot,null);m_isInterior=false;frame();assert.equal(tmmRoot,null);});
check('disabled native mask debug or removed HUD clears only owned overlay',()=>{for(const kind of ['mask','debug','removed']){setup();tmmReceive(env());frame();if(kind==='mask')mcCommonMap.mask=null;else if(kind==='debug')m_isDebug=true;else tmmRemoved({target:globalThis});if(kind!=='removed')frame();else tmmRemoved.call(globalThis,{target:globalThis});assert.equal(tmmRoot,null);assert.deepEqual(mcCommonMap.children,stockChildren);}});
check('world reconfiguration rejects cached old geometry and clears listeners',()=>{tmmReceive(env());frame();m_worldName='new';tmmConfigure();assert.equal(tmmRoot,null);assert.equal(listeners.get('frame').size,0);tmmReceive(env(undefined,{generation:1,worldName:'test',token:2}));frame();assert.equal(tmmRoot,null);});
check('fresh shared preferences change lookahead without reordering geometry',()=>{tmmReceive(itinerary(Array.from({length:8},(_,i)=>leg('v'+i))));tmmReceivePreferences(pref({token:2,lookahead:2}));frame();assert.equal(vertices().length,4);assert.equal(tmmModel.window().length,5);assert.equal(tmmModel.window(2).length,2);});
check('disabled guidance clears old geometry but native direction remains independently enabled',()=>{tmmReceive(env());frame();_highlightedMapPin={id:7,highlighted:true,isQuestPin:true,posX:20,posY:10,posZ:0};_mapPins[7]=_highlightedMapPin;tmmReceivePreferences(pref({token:2,guidanceEnabled:false,nativeQuestDirection:true}));frame();assert.equal(tmmRoot,null);assert.ok(tmmQuestArrow);assert.equal(tmmQuestArrow.mouseEnabled,false);assert.equal(tmmQuestArrow.rotation,15+Math.atan2(-5,10)*180/Math.PI);tmmReceivePreferences(pref({token:3,guidanceEnabled:true,nativeQuestDirection:false}));frame();assert.equal(tmmQuestArrow,null);assert.equal(tmmRoot,null);});
check('native direction only uses fresh highlighted quest inside viewport and never writes pins',()=>{const pin={id:9,highlighted:true,isQuestPin:true,posX:10,posY:0,posZ:0};_highlightedMapPin=pin;_mapPins[9]=pin;const original=JSON.stringify(pin);tmmReceivePreferences(pref({token:2,nativeQuestDirection:true}));frame();assert.ok(tmmQuestArrow);assert.equal(JSON.stringify(pin),original);for(const change of [{highlighted:false},{isQuestPin:false},{posX:1000},{posZ:5},{posX:NaN}]){Object.assign(pin,{highlighted:true,isQuestPin:true,posX:10,posZ:0},change);frame();assert.equal(tmmQuestArrow,null);}delete _mapPins[9];assert.equal(TravelerReadHighlightedQuest(),null);});
check('preference getter reentry cannot overwrite newer world or accepted settings',()=>{const value=pref({token:2});Object.defineProperty(value,'guidanceEnabled',{get(){m_worldName='new';tmmConfigure();return true;}});tmmReceivePreferences(value);assert.equal(tmmPreferencesReady,false);assert.equal(tmmPreferenceToken,0);});
check('foreign preferences cannot clear route while matching malformed ones fail closed',()=>{tmmReceive(env());frame();const old=tmmRoot;tmmReceivePreferences(pref({token:2,generation:99}));frame();assert.equal(tmmRoot,old);tmmReceivePreferences(pref({token:2,guidanceEnabled:'false'}));frame();assert.equal(tmmRoot,null);});
check('read-only highlighted pin getter rejects replacement during a field read',()=>{const pin={id:1,highlighted:true,isQuestPin:true,posY:0,posZ:0};_mapPins[1]=pin;_highlightedMapPin=pin;Object.defineProperty(pin,'posX',{get(){_highlightedMapPin={};return 5;}});assert.equal(TravelerReadHighlightedQuest(),null);});
if(!process.exitCode)console.log(JSON.stringify({checks:passed,nativeRuntimeVerified:false}));
'''
def run(ms=None,rs=None,qs=None):
 code=AFFINE+model(ms or MODEL.read_text())+BOUNDARY+syntax(qs or (ROOT/'source/PlannerMinimapNativeQuest.as.inc').read_text())+syntax(rs or RENDER.read_text()).replace('getBounds(this)','getBounds(menu)')+TESTS
 return subprocess.run(['node','-e',code],text=True,capture_output=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');p.add_argument('--baseline',type=Path);a=p.parse_args();r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.baseline:
  source=a.baseline.read_text(encoding='utf-8-sig');candidate=COMPOSE.compose(source);before=COMPOSE.methods(source);after=COMPOSE.methods(candidate);assert set(before)<=set(after);assert [k for k in before if before[k]!=after[k]]==['SetMapSettings','NotifyPlayerEnteredInterior','NotifyPlayerExitedInterior','EnableMask'];print('PASS actual stock minimap composition preservation')
 if a.mutations:
  ms=MODEL.read_text();rs=RENDER.read_text()
  mutations=[('completed included',ms.replace('if(row.completed) continue;','if(false) continue;'),rs),('transport consumes count',ms.replace('if(!row.content) {waiting.push(row);continue;}','if(false) {waiting.push(row);continue;}'),rs),('outside-window extension',ms.replace('if(!known && visits.length>=effective) break;','if(false) break;'),rs),('stale generation accepted',ms.replace('gen!=generation || world!=worldName ||','').replace('generation!=gen || worldName!=world ||',''),rs),('unrelated transport attached',ms.replace('if(waiting[j].visitId==row.visitId)',''),rs),('native layer order changed',ms,rs.replace('mcCommonMap.addChildAt(tmmRoot,0);','mcCommonMap.addChild(tmmRoot);')),('height fence omitted',ms,rs.replace('if(Math.abs(a.z-m_playerWorldPosZ)>HEIGHT_THRESHOLD || Math.abs(b.z-m_playerWorldPosZ)>HEIGHT_THRESHOLD) continue;','if(false) continue;')),('viewport clipping omitted',ms,rs.replace('var clipped:Array=tmmModel.clip((av.x-cx)/rx,(av.y-cy)/ry,(bv.x-cx)/rx,(bv.y-cy)/ry,0,0,1);','var clipped:Array=[{x:(av.x-cx)/rx,y:(av.y-cy)/ry},{x:(bv.x-cx)/rx,y:(bv.y-cy)/ry}];'))]
  mutations.extend([('preference disable ignored',ms,rs.replace('tmmGuidanceEnabled=valid && guidance===true;','tmmGuidanceEnabled=valid;')),('native direction opt-in ignored',ms,rs.replace('tmmNativeDirection=valid && direction===true;','tmmNativeDirection=valid;')),('late preference generation fence removed',ms,rs.replace('if(gen!==tmmGeneration || world!==m_worldName || token<=tmmPreferenceToken) return;',''))])
  mutations.extend([('point work not bounded',ms.replace('j<pointCount','j<points.length'),rs),('late input array size drift ignored',ms.replace('if(valid && rows.length!=rowCount) valid=false;','').replace('if(valid) for(var k:int=0;k<sourcePoints.length;k++) if(sourcePoints[k].length!=pointCounts[k]) {valid=false;break;}',''),rs)])
  for name,m,f in mutations:
   r=run(m,f);assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,name;print('PASS mutant',name)
  qs=(ROOT/'source/PlannerMinimapNativeQuest.as.inc').read_text()
  changed=qs.replace('if(_highlightedMapPin!==pin || _mapPins[pin.id]!==pin || !pin.highlighted || !pin.isQuestPin) return null;','')
  r=run(qs=changed);assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr;print('PASS mutant late pin identity fence removed')
if __name__=='__main__':main()

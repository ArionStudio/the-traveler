#!/usr/bin/env python3
"""Execute owned run-settings AS decisions; native/visual boundaries are mocked."""
import argparse,hashlib,importlib.util,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('run_preferences_runtime',ROOT/'test-route-candidates.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
SOURCE=ROOT/'source/PlannerRunPreferences.as.inc'

def lower(source):
 source=re.sub(r'\b(?:private|public)\s+(?=(?:var|function)\b)','',source)
 source=re.sub(r':(?:Sprite|MovieClip|InputFeedbackButton|InputEvent|InputDetails|Object|int|Boolean|String|void|Number|MouseEvent|Event|Array|Function|TextFormat|TextField)(?=[\s,)=;{])','',source)
 source=re.sub(r'\s+as\s+(?:MovieClip|InputFeedbackButton|TextField)\b','',source)
 return re.sub(r'(\w+(?:\.\w+)*) is Array',r'Array.isArray(\1)',source)

def action_helpers():
 source=(ROOT/'source/PlannerDestination.as.inc').read_text()
 start=source.index('        private function ndMakeAction(')
 end=source.index('        private function ndEnsureControls(',start)
 return source[start:end]

def program(source):
 return r'''
const assert=require('node:assert/strict');
const int=x=>Number(x)|0;
const draftDefaults={respectLevels:true,levelMargin:5,fastTravelMode:0,fastTravelThresholdMetres:0,ordinaryTravelMode:0,allowBoatShortcuts:true,preserveDestination:true,allowMeditation:true,includeRevealedLocations:false,informationScope:0,manualOrdering:false};
function driver(){
 let wjOwner='journal-browser:1',wjGeneration=1,live=true,stage={},wpOpen=true,wpDetails=false;
 let wmMove=null,wmDiscardConfirm=false,wmQueued=null,wmPendingCommand=null,wjRenderWanted=false,wjDetailWanted=false,wjWantFocus=false;
 let time=100,nonce=50,events=[],listeners=new Set(),onEvent=null,onCancel=null,holds=false;
 const wmUpButton=null,wmDownButton=null;
 const wpPanel={children:[],addChild(x){this.children.push(x);}},wpRows=[],wmDetailButtons=[];
 function clip(){return {visible:true,mcBackground:{x:420,height:32,width:420},tfObjective:{visible:true,textWidth:100},addChild(){},validateNow(){},handlers:{},addEventListener(t,f){this.handlers[t]=f;}};}
 const wmTabs=clip(),wmActions=clip(),wmSummary=clip(),wpInfo=clip(),wpFooter=clip(),wmKnownButton=hint(),wmSelectedButton=hint();
 const Event={ENTER_FRAME:'frame'},ButtonEvent={CLICK:'click'},MouseEvent={CLICK:'click',MOUSE_WHEEL:'wheel'};
 const InputValue={KEY_DOWN:'down',KEY_UP:'up'},NavigationCode={GAMEPAD_L2:'l2',GAMEPAD_X:'x',GAMEPAD_B:'b'};
 const KeyCode={C:67,X:88,E:69,ENTER:13,ESCAPE:27,W:87,S:83,UP:38,DOWN:40,LEFT:37,RIGHT:39,PAD_LEFT_TRIGGER:150,PAD_X_SQUARE:138,PAD_B_CIRCLE:139,PAD_A_CROSS:137,PAD_DIGIT_UP:140,PAD_DIGIT_DOWN:141,PAD_DIGIT_LEFT:142,PAD_DIGIT_RIGHT:143};
 function Sprite(){return {visible:false,children:[],addChild(x){this.children.push(x);}};}
 function hint(){return {visible:true,label:'',scaleX:1,updateDataFromStage(){},getViewWidth(){return 100;},addEventListener(){}};}
 function wmHint(parent,pad,key,label){return Object.assign(hint(),{pad,key,label});}
 function wpMakeRow(){return clip();}
 function wpSetText(row,text,selected,body=false,width=420,size=0,color=-1,limit=0){row.text=text;row.tfObjective.textWidth=Math.min(width-32,text.length*9);row.selected=selected;row.mcBackground.height=Math.min(limit||132,Math.max(32,text.split('<br>').length*22));}
 function wmLayout(buttons,row){row.buttons=buttons.filter(x=>x.visible);row.mcBackground.height=36;}
 function wmEscape(x){return x.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
 function wpText(key){return key;}
 function wjDiagnosticCode(x){return String(x).replace(/[^A-Za-z0-9_:.-]/g,'_').slice(0,80);}
 function getTimer(){return time;}function wjUsable(){return live&&stage!=null&&wpOpen;}
 function epInt(v,min,max){return typeof v==='number'&&Number.isFinite(v)&&Number.isInteger(v)&&v>=min&&v<=max;}
 function ndNonce(){return nonce===2147483647?0:++nonce;}
 function ndReset(){if(onCancel)onCancel('next');}function rpCancel(){if(onCancel)onCancel('policy');}function epCancel(){if(onCancel)onCancel('endpoints');}function wjCancelDetail(){if(onCancel)onCancel('details');}
 function trace(x){events.push({trace:x});}function addEventListener(t,f){listeners.add(f);}function removeEventListener(t,f){listeners.delete(f);}
 function GameEvent(type,name,args){return {type,name,args};}GameEvent.CALL='call';GameEvent.REGISTER='register';
 function dispatchEvent(e){events.push(e);if(onEvent)onEvent(e);}
''' + lower(action_helpers()) + lower(source) + r'''
 rsInit();
 function reply(extra={}){const p=rsPending;rsReceive({schemaVersion:1,requestId:p.token,kind:p.kind,owner:p.owner,bindingGeneration:p.generation,success:true,reason:'',checkpointLoadSerial:1,checkpointRevision:p.kind==='read'?3:4,...draftDefaults,applied:p.kind==='apply',...extra});}
 function input(code,value='down'){const e={handled:false,details:{code,value},stopImmediatePropagation(){}};const owned=rsHandleInput(e);return {owned,handled:e.handled};}
 return {OpenTravelerRunPreferences,ApplyTravelerRunPreferences,rsValues,rsPayload,rsFrame,rsReceive,rsAdjust,rsNavigate,rsActivate,rsBack,rsClose,rsDraw,rsRowClick,rsApplyClick,reply,input,events,
  hook(f){onEvent=f;},cancelHook(f){onCancel=f;},time(t){time=t;},closeMap(){wpOpen=false;},owner(x){wjOwner=x;},generation(x){wjGeneration=x;},details(x){wpDetails=x;},nonce(x){nonce=x;},
  state(){return {active:rsActive,pending:rsPending,draft:rsDraft?{...rsDraft}:null,read:rsReadRequest,module:rsModule,index:rsIndex,message:rsMessage,revision:rsRevision,load:rsLoad,cancellation:rsCancellation};},
  module(n){rsModule=n;rsIndex=0;},index(n){rsIndex=n;},controls(){return {panel:rsPanel,rows:rsRows,help:rsHelp,footer:rsFooter,entry:rsEntry,apply:rsApplyButton,back:rsBackButton};}
 };
}
function opened(){const d=driver();assert.equal(d.OpenTravelerRunPreferences(),true);d.rsFrame(null);d.reply();return d;}
function uiCalls(d,name){return d.events.filter(e=>e.name===name);}
let passed=0,failed=0;function test(name,fn){try{fn();passed++;console.log('PASS '+name);}catch(e){failed++;console.log('FAIL '+name+' '+e.stack);}}
''' + TESTS

TESTS=r'''
test('Open only queues explicit native read until later owned frame',()=>{const d=driver();assert.equal(d.OpenTravelerRunPreferences(),true);assert.equal(uiCalls(d,'OnPlannerReadRunPreferences').length,0);d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerReadRunPreferences').length,1);d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerReadRunPreferences').length,1);d.reply();assert.deepEqual(d.state().draft,draftDefaults);});
test('all eleven values are strict copies and canonical unsigned payload',()=>{const d=opened();const p=d.rsPayload(draftDefaults);assert.equal(p,'1|5|0|0|0|1|1|1|0|0|0');const c=d.rsValues(draftDefaults);c.levelMargin=10;assert.equal(draftDefaults.levelMargin,5);for(const patch of [{respectLevels:1},{levelMargin:'5'},{levelMargin:NaN},{levelMargin:101},{fastTravelMode:3},{fastTravelThresholdMetres:1000001},{ordinaryTravelMode:4},{informationScope:2},{manualOrdering:'false'},{allowMeditation:null}])assert.equal(d.rsValues({...draftDefaults,...patch}),null);});
test('threshold mode requires explicit positive distance before Apply',()=>{const d=opened();d.module(1);d.rsAdjust(1);assert.equal(d.state().draft.fastTravelMode,1);assert.equal(d.ApplyTravelerRunPreferences(),false);d.index(1);d.rsAdjust(1);assert.equal(d.state().draft.fastTravelThresholdMetres,100);assert.equal(d.ApplyTravelerRunPreferences(),true);});
test('draft browsing never emits writes until explicit queued Apply',()=>{const d=opened();d.module(0);d.rsAdjust(1);assert.equal(d.state().draft.respectLevels,false);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);assert.equal(d.ApplyTravelerRunPreferences(),true);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);d.rsFrame(null);const args=uiCalls(d,'OnPlannerApplyRunPreferences')[0].args;assert.equal(args.length,7);assert.equal(args[3],51);assert.equal(args[4],1);assert.equal(args[5],3);assert.equal(args[6],'0|5|0|0|0|1|1|1|0|0|0');});
test('successful Apply consumes native read authority and cannot auto-reapply',()=>{const d=opened();d.ApplyTravelerRunPreferences();d.rsFrame(null);d.reply();assert.equal(d.state().message,'runSettingsSaved');assert.equal(d.state().revision,4);assert.equal(d.state().read,0);assert.equal(d.ApplyTravelerRunPreferences(),false);assert.equal(d.rsAdjust(1),false);assert.equal(uiCalls(d,'OnPlannerReadRunPreferences').length,1);});
test('Cancel discards staged changes and later frame sends only matching cancel',()=>{const d=opened();d.module(0);d.rsAdjust(1);d.rsClose();assert.equal(d.state().draft,null);assert.equal(uiCalls(d,'OnPlannerCancelRunPreferences').length,0);d.rsFrame(null);assert.deepEqual(uiCalls(d,'OnPlannerCancelRunPreferences')[0].args,[51,'journal-browser:1',1]);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);});
test('close before queued Apply cannot dispatch an unobserved write',()=>{const d=opened();d.ApplyTravelerRunPreferences();d.rsClose();d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);});
test('foreign and predispatch cached replies cannot replace live draft',()=>{const d=driver();d.OpenTravelerRunPreferences();d.reply();assert.equal(d.state().draft,null);d.rsFrame(null);d.reply({requestId:999});assert.ok(d.state().pending);d.reply({owner:'foreign'});assert.ok(d.state().pending);d.reply();assert.deepEqual(d.state().draft,draftDefaults);});
test('invalid matching schema/types or apply CAS hide old draft with no replay',()=>{for(const patch of [{schemaVersion:2},{applied:true},{applied:'false'},{success:'true'},{levelMargin:'5'},{reason:'bad'},{checkpointLoadSerial:0},{checkpointRevision:4.5}]){const d=driver();d.OpenTravelerRunPreferences();d.rsFrame(null);d.reply(patch);assert.equal(d.state().draft,null);assert.equal(d.state().message,'runSettingsFailed');}for(const patch of [{checkpointRevision:3},{checkpointRevision:5},{checkpointLoadSerial:2},{applied:false}]){const d=opened();d.ApplyTravelerRunPreferences();d.rsFrame(null);d.reply(patch);assert.equal(d.state().draft,null);assert.equal(d.ApplyTravelerRunPreferences(),false);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,1);}});
test('native failure never reports Saved or automatically retries',()=>{const d=opened();d.ApplyTravelerRunPreferences();d.rsFrame(null);d.reply({success:false,reason:'stale_revision',applied:false});assert.equal(d.state().message,'runSettingsFailed');assert.equal(d.state().draft,null);d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,1);});
test('native receive publication never dispatches a recursive native call',()=>{const d=driver();d.OpenTravelerRunPreferences();d.hook(e=>{if(e.name==='OnPlannerReadRunPreferences'){const count=d.events.length;d.reply();assert.equal(d.events.slice(count).filter(x=>x.type==='call').length,0);}});d.rsFrame(null);assert.ok(d.state().draft);});
test('late response getter starts newer settings intent without old commit',()=>{const d=opened();d.OpenTravelerRunPreferences();d.rsFrame(null);const p=d.state().pending;const data={schemaVersion:1,requestId:p.token,kind:'read',owner:p.owner,bindingGeneration:p.generation,success:true,reason:'',checkpointLoadSerial:1,checkpointRevision:3,...draftDefaults};Object.defineProperty(data,'allowMeditation',{get(){d.OpenTravelerRunPreferences();return true;}});d.rsReceive(data);assert.ok(d.state().pending);assert.ok(d.state().pending.token>p.token);assert.equal(d.state().draft,null);});
test('cancel callback newer explicit open owns its frame continuation',()=>{const d=opened();d.rsClose();let fired=false;d.hook(e=>{if(e.name==='OnPlannerCancelRunPreferences'&&!fired){fired=true;d.OpenTravelerRunPreferences();}});d.rsFrame(null);assert.ok(d.state().pending);assert.equal(uiCalls(d,'OnPlannerReadRunPreferences').length,2);});
test('context and clock failure cancels without adopting new owner/save',()=>{for(const f of [d=>d.owner('journal-browser:2'),d=>d.generation(2),d=>d.closeMap(),d=>d.time(99),d=>d.time(5101)]){const d=driver();d.OpenTravelerRunPreferences();f(d);d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerReadRunPreferences').length,0);assert.equal(d.state().draft,null);}});
test('focused module activation holds once; unrelated keys never Apply',()=>{const d=opened();d.module(0);d.input(13);d.input(13);assert.equal(d.state().draft.respectLevels,false);d.input(13,'up');d.input(13);assert.equal(d.state().draft.respectLevels,true);d.input(88);d.input(138);d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);d.rsApplyClick({stopImmediatePropagation(){}});d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,1);const x=driver();x.details(true);assert.equal(x.input(67).owned,false);assert.equal(x.OpenTravelerRunPreferences(),false);x.details(false);x.closeMap();assert.equal(x.OpenTravelerRunPreferences(),false);});
test('keyboard and controller reach Apply after last setting without changing draft',()=>{for(const [down,up,enter] of [[40,38,13],[141,140,137]]){const d=opened();d.module(0);d.rsAdjust(1);d.index(5);const staged=d.state().draft;d.input(down);d.input(down,'up');d.rsDraw();assert.equal(d.controls().rows.some(x=>x.visible&&x.selected),false);assert.equal(d.controls().apply.selected,true);d.input(39);d.input(39,'up');assert.deepEqual(d.state().draft,staged);d.input(up);d.input(up,'up');d.rsDraw();assert.equal(d.controls().apply.selected,false);assert.equal(d.state().index,5);d.input(down);d.input(down,'up');d.input(enter);d.input(enter);d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,1);assert.equal(d.state().pending.kind,'apply');d.reply({...staged});d.rsDraw();d.input(enter,'up');d.input(enter);d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerReadRunPreferences').length,2);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,1);}});
test('Apply focus cannot bypass validation and Back cancels without a write',()=>{const d=opened();d.module(1);d.rsAdjust(1);d.index(3);d.rsNavigate(1);d.rsActivate();d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);d.rsBack();d.rsDraw();assert.equal(d.state().module,-1);assert.equal(d.controls().apply.selected,false);d.rsBack();assert.equal(d.state().active,false);});
test('module chooser reaches Apply and row click returns focus to fields',()=>{const d=opened();d.index(2);d.rsNavigate(1);d.rsDraw();assert.equal(d.controls().apply.selected,true);d.rsRowClick({currentTarget:d.controls().rows[0],stopImmediatePropagation(){}});d.rsDraw();assert.equal(d.state().module,0);assert.equal(d.controls().apply.selected,false);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);});
test('native global keys and triggers pass while settings active and inactive',()=>{for(const active of [false,true]){const d=active?opened():driver();for(const key of [67,70,78,88,69,87,83,150,151,138,145,146])for(const value of ['down','up']){const r=d.input(key,value);assert.equal(r.owned,false);assert.equal(r.handled,false);}assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);if(!active)assert.equal(d.state().pending,null);}});
test('entry and Apply are native row click actions without shortcut hints',()=>{const d=opened();d.rsDraw();assert.equal(d.controls().entry.ndPlainAction,true);assert.equal(d.controls().entry.key,undefined);assert.equal(d.controls().apply.ndPlainAction,true);assert.equal(d.controls().apply.pad,undefined);assert.ok(d.controls().apply.ndActionWidth<=388);});
test('focused modules expose every actual field with four bounded rows',()=>{const d=opened();d.rsDraw();assert.equal(d.controls().rows.filter(x=>x.visible).length,3);d.module(0);d.rsDraw();assert.equal(d.controls().rows.filter(x=>x.visible).length,4);d.index(4);d.rsDraw();assert.equal(d.controls().rows.filter(x=>x.visible).length,2);assert.ok(d.controls().help.text.includes('runSettingsDormant'));d.module(1);d.rsDraw();assert.equal(d.controls().rows.filter(x=>x.visible).length,4);assert.ok(d.controls().help.text.includes('runSettingsDormant'));d.module(2);d.rsDraw();assert.equal(d.controls().rows.filter(x=>x.visible).length,1);});
test('unknown write keeps Apply unavailable until explicit fresh read',()=>{const d=opened();d.ApplyTravelerRunPreferences();d.rsFrame(null);d.time(5101);d.rsFrame(null);assert.equal(d.state().draft,null);assert.equal(d.ApplyTravelerRunPreferences(),false);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,1);});
test('read-only maximum revision remains inspectable but cannot mutate',()=>{const d=driver();d.OpenTravelerRunPreferences();d.rsFrame(null);d.reply({checkpointRevision:2147483647});assert.ok(d.state().draft);assert.equal(d.ApplyTravelerRunPreferences(),false);});
if(failed)process.exit(1);console.log(passed+' actual run-settings AS cases passed');
'''

def run(source):return C.execute(program(source))
def pipeline(source):
 spec=importlib.util.spec_from_file_location('run_preferences_native_pipeline',ROOT/'test-run-preferences-bridge.py');native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
 base=program(source).split('let passed=0,failed=0;function test',1)[0].replace("const assert=require('node:assert/strict');",'')
 native.TESTS=base+r'''
function boundUI(){const d=driver();d.hook(e=>{const handlers={OnPlannerReadRunPreferences,OnPlannerApplyRunPreferences,OnPlannerCancelRunPreferences};if(handlers[e.name]){preferencePublishHook=()=>d.rsReceive(publications.at(-1).data);handlers[e.name](...e.args);}});return d;}
test('actual WS read -> staged UI -> Apply preserves selected order and native fields',()=>{setup();const order=members(),before=savedFields(),d=boundUI();d.OpenTravelerRunPreferences();d.rsFrame(null);assert.ok(d.state().draft);const revision=d.state().revision;assert.equal(d.state().draft.levelMargin,5);d.module(0);d.rsAdjust(1);assert.deepEqual(savedFields(),before);d.index(5);d.input(40);d.input(40,'up');d.input(13);d.input(13,'up');d.rsFrame(null);assert.equal(d.state().message,'runSettingsSaved');assert.equal(travelerPlannerCheckpointPreferences.respectLevels,false);assert.equal(travelerPlannerCheckpointRevision,revision+1);assert.deepEqual(members(),order);assert.equal(travelerRunPreferencesReadReady,false);});
test('actual WS schema0 read does not create a manual list and preference Apply remains separate',()=>{twoGoals();loadStart(true);const d=boundUI();d.OpenTravelerRunPreferences();d.rsFrame(null);assert.equal(d.state().revision,0);assert.equal(travelerPlannerCheckpointManualInitialized,false);d.module(0);d.rsAdjust(1);d.ApplyTravelerRunPreferences();d.rsFrame(null);assert.equal(d.state().message,'runSettingsSaved');assert.equal(travelerPlannerCheckpointManualInitialized,false);assert.deepEqual(members(),[]);});
test('actual native checkpoint change after Read rejects Apply without overwriting newer list',()=>{setup();const d=boundUI();d.OpenTravelerRunPreferences();d.rsFrame(null);remove('q','b');const before=savedFields();d.ApplyTravelerRunPreferences();d.rsFrame(null);assert.deepEqual(savedFields(),before);assert.equal(d.state().draft,null);assert.equal(d.state().message,'runSettingsFailed');});
test('actual Cancel invalidates read authority without changing checkpoint fields',()=>{setup();const before=savedFields(),d=boundUI();d.OpenTravelerRunPreferences();d.rsFrame(null);assert.equal(travelerRunPreferencesReadReady,true);d.rsClose();d.rsFrame(null);assert.equal(travelerRunPreferencesReadReady,false);assert.deepEqual(savedFields(),before);});
test('actual native facts boundary cancels pending write and UI remains uncertain without retry',()=>{setup();const before=savedFields(),d=boundUI();d.OpenTravelerRunPreferences();d.rsFrame(null);factReadHook=()=>{factReadHook=null;d.rsClose();cancelPrefs(travelerRunPreferencesLastRequest);};d.ApplyTravelerRunPreferences();d.rsFrame(null);assert.deepEqual(savedFields(),before);assert.equal(d.state().draft,null);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,1);});
if(failed)process.exit(1);console.log(passed+' actual native WS -> run-settings UI cases passed');
'''
 return native.run(native.SOURCE.read_text())
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 r=pipeline(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  edits=[('eager native read', 'rsReceipt("opened","explicit_read");','rsFrame(null);rsReceipt("opened","explicit_read");'),('apply CAS revision ignored','revision!==intent.revision+1','false'),('matching invalid type admitted','!epInt(item,0,maximum)','false'),('held module replay','down && rsHeld[key]!==true','down'),('late getter overwrites new request','if(rsPending!==intent || !rsCurrent()) return;','if(!rsCurrent()) return;'),('failed Apply claims success','if(!success)','if(false)'),('queued write after close','rsActive=false;rsApplyFocused=false;rsPending=null;','rsActive=true;'),('Apply focus unreachable','rsApplyFocused=true;','rsApplyFocused=false;'),('global active catchall','if(!back && !activate && !previous && !next && !left && !right) return false;','if(false) return false;')]
  for label,before,after in edits:
   assert before in source;result=run(source.replace(before,after));assert result.returncode and 'FAIL ' in result.stdout and 'SyntaxError' not in result.stderr,label;print('PASS mutation detects '+label)
 print('SOURCE SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest())
if __name__=='__main__':main()

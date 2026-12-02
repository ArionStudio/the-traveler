"""Actual private composed AS3 handlers/CF methods; native boundaries are mocks.
No Windows/Flash/physical controller proof is implied by source execution.
"""
from pathlib import Path
import importlib.util,json,re,subprocess,hashlib
P=Path(__file__).resolve().parent;ROOT=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe')
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
UI=load('ui',ROOT/'test-manual-selection-ui.py');C=load('compose',P/'compose.py')
def program(source):
 methods=C.C.R.methods(source)
 names=[n for n in methods if n.startswith('cf')]+['wpHandleInput','wpClose','wmHandleInput','wmNativeReservedInput','wmQueue','wmFenceCurrent','wmMoveCurrent','wmStartMove','wmMoveTarget','wmCommitMove','wmCancelMove','rsHandleInput','rsNavigate','rsAdjust','rsActivate','rsBack','rsCurrent','wmHideShortcut']
 funcs=[]
 for n in names:
  m=methods[n];a=m.index('(');b=m.index(')',a);args=re.sub(r':\s*\w+', '',m[a+1:b]);body=UI.lowered(m[m.index('{')+1:m.rfind('}')]);body=re.sub(r'\s+as\s+Rectangle','',body);body=re.sub(r':\s*Rectangle(?=[\s=;])','',body);funcs.append(n+':function('+args+'){with(this){'+body+'}}')
 codes=sorted(set(re.findall(r'KeyCode\.(\w+)',source)))
 return 'const KeyCode='+json.dumps({n:n for n in codes})+';\nconst METHODS={'+','.join(funcs)+'};\n'+BOUNDARY+TESTS
BOUNDARY=r'''
const assert=require('assert');const trace=()=>{};const int=x=>x|0;const InputValue={KEY_DOWN:'down',KEY_UP:'up'};const EInputDeviceType={IDT_Switch2_Mouser:99};const NavigationCode={GAMEPAD_A:'A'};const InputManager={getInstance(){return {gamepadType:0}}};const MouseEvent={MOUSE_DOWN:'down',MOUSE_MOVE:'move',MOUSE_UP:'up'};const Event={MOUSE_LEAVE:'leave'};
function widget(name){return {name,visible:true,enabled:true,x:10,y:30,width:120,height:30,scaleX:1,textField:{x:1,textWidth:80},tfObjective:{visible:true,scrollV:1},mcBackground:{visible:true,height:36},mcPinIcon:{visible:true},mcTrackIndicator:{visible:true},mcSelection:{visible:true},addEventListener(){},removeEventListener(){},validateNow(){},getBounds(){return {x:this.x,y:this.y,width:this.width,height:this.height}},updateDataFromStage(){}};}
function input(key,value='down'){return {details:{code:KeyCode[key],value},handled:false,stopImmediatePropagation(){this.stopped=true;}};}
function setup(){
 const row=(id,quest='quest:q')=>({questId:quest,id:'journal:'+id,title:id,resolved:true,proseFresh:true,available:true,hasPin:true,state:'active',questState:'active'});
 const data=[row('a'),row('b')];const view={owner:'owner',bindingGeneration:1,bindingEpoch:1,known:{fresh:true,requestId:2,context:'catalogue'},selectedFresh:true,runtimeEpoch:1,revision:1,initialized:true,metadataFresh:true,selectedCount:2,selected:data};
 const d={...METHODS,cfZone:'rows',cfAction:'',cfStamp:null,cfHeld:{},cfFrame:null,cfSettingsConfirm:null,cfReceipts:0,
  wpMouseReady:true,wjOwner:'owner',wjGeneration:1,wjLive:true,wpOpen:true,wpReady:true,stage:widget('stage'),m_blockNavigation:false,m_loadingState:false,m_userPinPanelShown:false,LAYER_HUB:'hub',wpDetails:false,wpIndex:0,wpData:data,wpFocusMessage:'',wpRequestPending:false,wpTrackerVisible:true,wmTab:'known',wmAdapter:{getView(){return view}},
  wmMove:null,wmQueued:null,wmPendingCommand:null,wmDiscardConfirm:false,wmConfirmHeld:false,wmMoveHeld:false,wmBeginHeld:false,wmDragStage:null,wmSuppressClick:false,wmSelectedQuest:'',wmSelectedId:'',wjDetailWanted:false,wjWantFocus:false,wjRenderWanted:false,
  rsActive:false,rsSerial:0,rsReadRequest:1,rsLoad:1,rsRevision:1,rsModule:-1,rsIndex:0,rsPending:null,rsDraft:{value:0},rsModules:[[0,1],[2,3],[4]],rsOwner:'owner',rsGeneration:1,rsHeld:{},rsRenderWanted:false,rsMessage:'',rsDirty:false,
  rsFields:['level','requiredLevel','fastTravelMode','fastTravelThresholdMetres','travelMode'],rsDraft:{level:false,requiredLevel:0,fastTravelMode:0,fastTravelThresholdMetres:0,travelMode:0},
  wmKnownButton:widget('known'),wmSelectedButton:widget('selected'),rsEntry:widget('settings'),wmMemberButton:widget('member'),wmBeginButton:widget('begin'),wmUpButton:widget('up'),wmDownButton:widget('down'),ndNextButton:widget('next'),ndFollowButton:widget('follow'),rsApplyButton:widget('apply'),rsBackButton:widget('back'),rsFooter:widget('settingsFooter'),wpPanel:widget('panel'),wpInfo:widget('body'),wpConfirmHint:widget('confirm'),wpBackHint:widget('back'),wpSelectHint:widget('select'),mcHubMapQuestTracker:widget('tracker'),wpRows:[widget('row0'),widget('row1')],rsRows:[widget('rs0'),widget('rs1')],calls:[],view,
  IsLayer(){return true;},wjUsable(){return this.wjLive&&this.wpOpen&&this.wpReady&&!this.m_loadingState&&!this.m_blockNavigation&&!this.m_userPinPanelShown;},wpText(k){return 'localized:'+k},wpMakeRow(){return widget('frame')},wpMakeHint(parent,pad,key,label){return widget('confirmHint')},ndLayoutActions(items){this.calls.push(['layout',items.filter(x=>x.visible).map(x=>x.name)])},ptPaneClosed(){this.calls.push(['paneClosed'])},wjClose(){this.calls.push(['journalClose']);this.wjLive=false},
  wpDraw(){this.draws=(this.draws||0)+1;this.cfDraw();},wpDrawPreservingScroll(){this.wpDraw()},wmReceipt(stage,reason){this.calls.push(['receipt',stage,reason])},rsReceipt(stage,reason){this.calls.push(['rsReceipt',stage,reason])},wjCancelDetail(){this.calls.push(['cancelDetail'])},wmCanAdd(){return this.view.initialized&&this.view.selectedFresh;},
  wpConfirm(){this.calls.push(['details']);this.wpDetails=true;this.wmMemberButton.visible=this.wmBeginButton.visible=this.wmUpButton.visible=this.wmDownButton.visible=false;this.ndFollowButton.visible=true;},
  wmSwitch(tab){this.calls.push(['switch',tab]);this.wmTab=tab;},OpenTravelerRunPreferences(){this.calls.push(['settingsOpen']);this.rsActive=true;this.rsSerial++;},ApplyTravelerRunPreferences(){this.calls.push(['apply']);this.rsPending={kind:'apply'};},rsClose(){this.calls.push(['settingsClose']);this.rsActive=false;},RequestTravelerNextDestination(){this.calls.push(['next']);},RequestTravelerObjectiveFollow(){this.calls.push(['follow']);},
  ndHandleInput(){if(this.cancelHook){const f=this.cancelHook;this.cancelHook=null;f();}return false;}
 };
 d.wpPanel.addChild=()=>{};d.wmUpButton.visible=false;d.ndFollowButton.visible=false;
 return d;
}
function press(d,key){const a=input(key);d.wpHandleInput(a);d.wpHandleInput(input(key,'up'));return a;}
function enter(d){press(d,'PAD_DIGIT_RIGHT');assert.equal(d.cfZone,'actions');}
function focus(d,id){enter(d);for(let i=0;i<14&&d.cfAction!==id;i++)press(d,'PAD_DIGIT_DOWN');assert.equal(d.cfAction,id);}
let passed=0;function check(name,fn){fn();passed++;console.log('PASS',name)}
'''
TESTS=r'''
check('native reserved/global keys never become owned actions',()=>{for(const key of ['N','P','F','G','C','PAD_LEFT_SHOULDER','PAD_RIGHT_SHOULDER','PAD_LEFT_TRIGGER','PAD_RIGHT_TRIGGER','PAD_LEFT_THUMB','PAD_RIGHT_THUMB','PAGE_UP','PAGE_DOWN']){const d=setup();enter(d);const e=press(d,key);assert.equal(e.handled,false,key);assert.equal(d.wpOpen,false,key);assert.equal(d.wmQueued,null,key);assert.equal(d.cfZone,'rows');}});
check('closed/loading/blocked/foreign-layer own pane never navigates',()=>{for(const patch of [{wpOpen:false},{m_loadingState:true},{m_blockNavigation:true},{m_userPinPanelShown:true},{wjLive:false}]){const d=setup();Object.assign(d,patch);const e=press(d,'PAD_DIGIT_RIGHT');assert.equal(e.handled,false);assert.equal(d.cfZone,'rows');}});
check('unknown and old context X Y comma shortcuts propagate without mutation',()=>{for(const key of ['X','Y','COMMA','PERIOD']){const d=setup();const e=press(d,key);assert.equal(e.handled,false);assert.equal(d.wmQueued,null);assert.equal(d.wmMove,null);}});
check('Right enters visible actions with native selected-frame and A exact action label',()=>{const d=setup();enter(d);assert.equal(d.cfFrame.visible,true);assert.equal(d.cfFrame.selected,true);assert.equal(d.cfFrame.mouseEnabled,false);assert.equal(d.wpRows[0].selected,false);d.cfAdjustHints();assert.equal(d.wpConfirmHint.label,'localized:manualKnown');assert.equal(d.wpConfirmHint.visible,true);});
check('focused action confirm hint is visual only and restores original mouse Details',()=>{const d=setup();focus(d,'member');d.cfAdjustHints();assert.equal(d.wpConfirmHint.label,'localized:manualAdd');assert.equal(d.wpConfirmHint.clickable,false);assert.equal(d.wpConfirmHint.mouseEnabled,false);d.cfMouseReset({});assert.equal(d.wpConfirmHint.clickable,true);assert.equal(d.wpConfirmHint.label,'localized:details');});
check('Known and Your list reachable through directions plus A only',()=>{const d=setup();focus(d,'selected');press(d,'PAD_A_CROSS');assert.equal(d.wmTab,'selected');focus(d,'known');press(d,'PAD_A_CROSS');assert.equal(d.wmTab,'known');assert.equal(d.cfZone,'rows');});
check('keyboard directions and Enter mirror controller standard workflow',()=>{const d=setup();press(d,'RIGHT');press(d,'DOWN');press(d,'ENTER');assert.equal(d.wmTab,'selected');});
check('Back and Left leave action focus without closing map or pane',()=>{for(const key of ['PAD_B_CIRCLE','PAD_DIGIT_LEFT']){const d=setup();enter(d);press(d,key);assert.equal(d.cfZone,'rows');assert.equal(d.wpOpen,true);assert.equal(d.calls.filter(x=>x[0]==='journalClose').length,0);}});
check('row A preserves actual existing details confirmation',()=>{const d=setup();press(d,'PAD_A_CROSS');assert.equal(d.wpDetails,true);assert.equal(d.calls.filter(x=>x[0]==='details').length,1);});
check('visible Add Remove use existing actual manual command guard',()=>{const d=setup();focus(d,'member');press(d,'PAD_A_CROSS');assert.equal(d.wmQueued.action,'add');assert.equal(d.wmQueued.id,'journal:a');const r=setup();r.wmTab='selected';focus(r,'member');press(r,'PAD_A_CROSS');assert.equal(r.wmQueued.action,'remove');});
check('uninitialized empty selected begins only explicit selected A action',()=>{const d=setup();d.wmTab='selected';d.view.initialized=false;d.view.selectedCount=0;d.wpData=[];d.wmMemberButton.visible=d.wmDownButton.visible=false;focus(d,'begin');press(d,'PAD_A_CROSS');assert.deepEqual(d.wmQueued,{action:'begin',discard:false});});
check('retained discard needs second distinct confirm press release',()=>{const d=setup();d.wmTab='selected';d.view.initialized=false;focus(d,'begin');const a=input('PAD_A_CROSS');d.wpHandleInput(a);assert.equal(d.wmDiscardConfirm,true);d.wpHandleInput(input('PAD_A_CROSS'));assert.equal(d.wmQueued,null);d.wpHandleInput(input('PAD_A_CROSS','up'));press(d,'PAD_A_CROSS');assert.deepEqual(d.wmQueued,{action:'begin',discard:true});});
check('discard second-confirm footer names actual destructive intent instead of Details',()=>{const d=setup();d.wmDiscardConfirm=true;d.cfAdjustHints();assert.equal(d.wpConfirmHint.label,'localized:manualDiscard');assert.equal(d.wpConfirmHint.clickable,false);});
check('Move action delegates actual staged direction target and CAS commit',()=>{const d=setup();d.wmTab='selected';focus(d,'begin');press(d,'PAD_A_CROSS');assert.equal(d.wmMove.origin,0);press(d,'PAD_DIGIT_DOWN');assert.equal(d.wmMove.target,1);press(d,'PAD_A_CROSS');assert.equal(d.wmQueued.action,'move');assert.equal(d.wmQueued.target,1);assert.equal(d.wmQueued.moveFence.revision,1);});
check('staged move rejects changed CAS revision without commit',()=>{const d=setup();d.wmTab='selected';focus(d,'begin');press(d,'PAD_A_CROSS');d.view.revision++;press(d,'PAD_DIGIT_DOWN');assert.equal(d.wmMove,null);assert.equal(d.wmQueued,null);});
check('Settings entry then Apply accessible via native standard navigation',()=>{const d=setup();focus(d,'settings');press(d,'PAD_A_CROSS');assert.equal(d.rsActive,true);d.rsIndex=2;press(d,'PAD_DIGIT_DOWN');assert.equal(d.cfAction,'settingsApply');press(d,'PAD_A_CROSS');assert.equal(d.calls.filter(x=>x[0]==='apply').length,1);});
check('Settings field Right still changes value and does not move action focus',()=>{const d=setup();d.rsActive=true;d.rsModule=0;d.rsIndex=0;press(d,'PAD_DIGIT_RIGHT');assert.equal(d.rsDraft.level,true);assert.equal(d.cfZone,'rows');});
check('Settings action Back and Edit delegate existing semantics',()=>{const d=setup();d.rsActive=true;focus(d,'settingsBack');press(d,'PAD_A_CROSS');assert.equal(d.rsActive,false);const e=setup();e.rsActive=true;e.rsReadRequest=0;focus(e,'settingsApply');press(e,'PAD_A_CROSS');assert.equal(e.calls.filter(x=>x[0]==='settingsOpen').length,1);});
check('ordinary Settings Back release never closes the outer owned Planner',()=>{const d=setup();d.rsActive=true;press(d,'PAD_B_CIRCLE');assert.equal(d.rsActive,false);assert.equal(d.wpOpen,true);press(d,'PAD_B_CIRCLE');assert.equal(d.wpOpen,false);});
check('Next and explicit details Follow never submit from navigation alone',()=>{const d=setup();focus(d,'next');assert.equal(d.calls.filter(x=>x[0]==='next').length,0);press(d,'PAD_A_CROSS');assert.equal(d.calls.filter(x=>x[0]==='next').length,1);const f=setup();press(f,'PAD_A_CROSS');focus(f,'follow');assert.equal(f.calls.filter(x=>x[0]==='follow').length,0);press(f,'PAD_A_CROSS');assert.equal(f.calls.filter(x=>x[0]==='follow').length,1);});
check('held A cannot run action twice or fall through to details',()=>{const d=setup();focus(d,'next');d.wpHandleInput(input('PAD_A_CROSS'));d.wpHandleInput(input('PAD_A_CROSS'));assert.equal(d.calls.filter(x=>x[0]==='next').length,1);assert.equal(d.wpDetails,false);d.wpHandleInput(input('PAD_A_CROSS','up'));assert.equal(d.cfHeld['$PAD_A_CROSS'],undefined);});
check('stale row catalogue CAS generation invalidate action before confirm',()=>{for(const change of [d=>d.wpIndex++,d=>d.view.known.requestId++,d=>d.view.revision++,d=>d.wjGeneration++,d=>d.view.selectedFresh=false]){const d=setup();focus(d,'member');change(d);press(d,'PAD_A_CROSS');assert.equal(d.wmQueued,null);assert.equal(d.wpDetails,false);}});
check('redraw invalidation cannot let old action confirm fall through to details',()=>{const d=setup();focus(d,'member');d.view.revision++;d.cfDraw();assert.equal(d.cfZone,'stale');press(d,'PAD_A_CROSS');assert.equal(d.wmQueued,null);assert.equal(d.wpDetails,false);assert.equal(d.cfZone,'rows');});
check('hidden or disabled action never receives confirm',()=>{const d=setup();focus(d,'member');d.wmMemberButton.visible=false;press(d,'PAD_A_CROSS');assert.equal(d.wmQueued,null);const e=setup();e.wmBeginButton.enabled=false;assert.ok(!e.cfActions().some(x=>x.key==='begin'));});
check('cancel boundary reentry preserves newer action focus without old input',()=>{const d=setup();focus(d,'member');d.cancelHook=()=>{d.wjGeneration++;d.cfReset(false);d.cfEnterActions();d.cfAction='selected';};press(d,'PAD_A_CROSS');assert.equal(d.wmQueued,null);assert.equal(d.cfAction,'selected');assert.equal(d.cfZone,'actions');});
check('mouse reset hides focus but leaves held confirm protected',()=>{const d=setup();enter(d);d.cfHeld['$PAD_A_CROSS']=true;d.cfMouseReset({});assert.equal(d.cfZone,'rows');assert.equal(d.cfFrame.visible,false);d.wpHandleInput(input('PAD_A_CROSS'));assert.equal(d.wpDetails,false);});
console.log(JSON.stringify({checks:passed,nativeRuntime:false}));
'''
if __name__=='__main__':
 source=(P/'MapMenu.as').read_text();r=subprocess.run(['node','-e',program(source)],capture_output=True,text=True)
 if r.returncode:raise SystemExit(r.stdout+r.stderr)
 mutants=[('entry hook removed',source.replace('if(cfHandleInput(event)) return true;','')),
 ('old X Y re-enabled',source.replace(' || !cfStandardCode(d.code)','')),
 ('stale scope accepted',source.replace(C.C.R.methods(source)['cfCurrent'],'private function cfCurrent(stamp:Object):Boolean {return true;}')),
 ('held confirm unlatched',source.replace('if(cfHeld[held]===true)','if(false)')),
 ('native move CAS bypassed',source.replace('wmFenceCurrent(wmMove)','true')),
 ('cancel reentry fence removed',source.replace('if(!cfCurrent(before) || cfStamp!==priorStamp || cfZone!==priorZone)','if(false)')),
 ('redraw stale action falls through',source.replace('cfReset(false);cfZone="stale";','cfReset(false);')),
 ('discard confirmation remains Details',source.replace('wpConfirmHint.label=wpText("manualDiscard");','wpConfirmHint.label=wpText("details");')),
 ('action-labelled hint remains mouse Details',source.replace('wpConfirmHint.clickable=wpConfirmHint.mouseEnabled=wpConfirmHint.mouseChildren=false;','wpConfirmHint.clickable=wpConfirmHint.mouseEnabled=wpConfirmHint.mouseChildren=true;')),
 ('settings Back release falls through',source.replace('if(up && rsHeld[held]===true)','if(false)')),
 ('hidden action retained',source.replace('button!=null && button.visible && button["enabled"]!==false','button!=null'))]
 for name,mutant in mutants:
  if mutant==source:raise AssertionError('Mutation did not touch source '+name)
  result=subprocess.run(['node','-e',program(mutant)],capture_output=True,text=True)
  if result.returncode==0:raise AssertionError('Mutation survived '+name)
 print(r.stdout);print(str(len(mutants))+' mutants rejected')
 (P/'tests.json').write_text(json.dumps({'passed':json.loads(r.stdout.splitlines()[-1]),'mutantsRejected':len(mutants),'sourceSHA256':hashlib.sha256(source.encode()).hexdigest(),'actualComposedHandlers':True,'nativeRenderingAndControllerVerified':False},indent=2))

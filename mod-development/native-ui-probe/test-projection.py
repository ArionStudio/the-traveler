"""Execute planner AS3 state, text composition and layout logic with native display objects and translation resolution stubbed. This is not an engine rendering test."""
from pathlib import Path
import re, subprocess, tempfile
source = (Path(__file__).resolve().parent / 'source/PlannerMapSlice.as.inc').read_text()
def extract(name, text_source=source):
    match = re.search(r'private function '+name+r'\([^\n]+', text_source)
    assert match, name
    start = text_source.index('{', match.start())
    depth = 1; pos = start + 1
    while depth:
        depth += (text_source[pos] == '{') - (text_source[pos] == '}')
        pos += 1
    text = text_source[match.start():pos]
    text = text.replace('private function ', 'function ')
    text = re.sub(r':(?:void|Boolean|String|Number|Object|Array|int|uint|Sprite|Rectangle|TextField|MovieClip|InputFeedbackButton|InputManager|TextFormat|Event|MouseEvent|InputEvent|InputDetails)(?=[\s,)=\{])', '', text)
    text = re.sub(r'\s+as\s+(?:Array|TextField|MovieClip|InputFeedbackButton|InputManager|TextFormat|Event|MouseEvent|InputEvent|InputDetails)', '', text)
    return text
body = '\n'.join(extract(name) for name in ['wpReceiveSnapshot','wpNativeQuestChanged','wpFocusResult','wpScrollDetails','wpRequestData','wpRequestTick','wpDrawPreservingScroll','wpShow','wpInit','wpEnsurePanel','wpRebuildData','wpUpdatePlacement','wpActivateMouse','wpClose','wpStatus','wpLayoutHints','wpUpdateLanguage','wpRowOver','wpRowClick','wpOpenDetailsClick','wpBackClick','wpConfirm','wpDrawDetailHeaders','wpDrawDetailContext','wpFocusSelected','wpHandleInput'])

localization = (Path(__file__).resolve().parent / 'source/PlannerMapLocalization.as.inc').read_text()
body += '\n' + extract('wpLanguage', localization) + '\n' + extract('wpText', localization)
body += '\n' + extract('wpDraw').replace('function wpDraw()', 'function wpRenderForTest()')
body += '\n' + extract('wpSetText').replace('function wpSetText(', 'function wpFormatTextForTest(')
preamble = r'''
const assert = require('node:assert/strict');
const NavigationCode={GAMEPAD_R1:'r1',DPAD_UP:'up',DPAD_UP_DOWN:'updown',GAMEPAD_A:'a',GAMEPAD_B:'b'};
const Event={ENTER_FRAME:'frame'};
class Sprite {constructor(){this.children=[];}addChild(child){this.children.push(child);}}
var newRows=0,newHints=0;function wpMakeRow(){newRows++;return eventTarget(row());}
function wpMakeHint(parent,pad,key,label,scale=0.75){newHints++;return eventTarget(button(label));}
function wpToggleClick(){} function wpNativeTrackerInput(){} function wpStopMouse(){}
function addChild(child){} function addEventListener(){}
var mcQTButtons={btnChangeObj:eventTarget({y:0}),btnChangeQuest:eventTarget({}),mcBackground:{getBounds(){return {right:800,bottom:80};}}};
const MouseEvent={MOUSE_OVER:'over',CLICK:'click',MOUSE_WHEEL:'wheel'}; const ButtonEvent={CLICK:'click'}; const GestureEventEx={GESTURE_TAP:'tap'};
var wpMouseReady=false;
function eventTarget(target){target.listeners=[];target.addEventListener=function(...args){this.listeners.push(args);};return target;}
const uint = value => Number(value) >>> 0;
const int = value => Number(value) | 0;
const CoreComponent={gameLanguage:'PL',isArabicAligmentMode:false};
const CommonUtils={getLocalization:key=>CoreComponent.gameLanguage+':'+key};
const InputManager={getInstance:()=>({isGamepad:()=>false,isMouse:()=>false,gamepadType:0})};
const InputValue={KEY_DOWN:'down',KEY_UP:'up'};
const EInputDeviceType={IDT_Switch2_Mouser:99};
const KeyCode=Object.fromEntries(['P','PAD_RIGHT_SHOULDER','G','PAD_RIGHT_TRIGGER','PAD_RIGHT_STICK_DOWN','F','PAD_LEFT_TRIGGER','ESCAPE','PAD_B_CIRCLE','ENTER','E','PAD_A_CROSS','UP','W','PAD_DIGIT_UP','DOWN','S','PAD_DIGIT_DOWN'].map(key=>[key,key]));
function input(code,value='down'){return {details:{code,value},handled:false,stopImmediatePropagation(){this.stopped=true;}};}
function mouse(target){return {currentTarget:target,stopImmediatePropagation(){this.stopped=true;}};}
var wpData, wpInfo, wpQuest, wpQuestTag, wpHasSnapshot, wpIndex, wpDetails, wpFocusMessage, wpSnapshotSignature, wpOpen, wpReady, wpPanel, wpLastRequest;
var wpTrackerVisible, mcHubMapQuestTracker, m_blockNavigation=false, m_loadingState=false, m_userPinPanelShown=false, LAYER_HUB=1;
var hubLayer=true; function IsLayer(value){return hubLayer;}
var wpRows, wpFooter, wpEntry, wpUpHint, wpSelectHint, wpConfirmHint, wpBackHint, wpHintState, wpLanguageState;
function button(label=""){return {label,visible:true,scaleX:0.75,updateDataFromStage(){},getViewWidth(){return this.label.length*8+20;}};}
function row(){
 const tf={scrollV:1,width:388,height:32,htmlText:'',defaultTextFormat:{size:18,font:'$NormalFont'},setTextFormat(format){this.appliedFormat=format;},
  get textHeight(){
   const size=this.defaultTextFormat.size||18;
   const widthInCharacters=Math.max(1,Math.floor(this.width/(size*0.5)));
   const lines=String(this.htmlText).split(/<br\s*\/?\s*>/i).reduce((count,line)=>count+Math.max(1,Math.ceil(line.replace(/<[^>]+>/g,'').length/widthInCharacters)),0);
   return lines*(size+2);
  },
  get maxScrollV(){return Math.max(1,Math.ceil((this.textHeight-this.height)/(this.defaultTextFormat.size+2))+1);}
 };
 return {visible:true,tfObjective:tf,mcBackground:{height:32,x:420,transform:{colorTransform:{alphaMultiplier:0.95,alphaOffset:0}}},mcSelection:{},mcPinIcon:{},mcTrackIndicator:{},setData(data){this.text=data.objectiveName;},validateNow(){}};
}
function wpSetText(...args){wpFormatTextForTest(...args);}
function updateQTButtons(){}
var events, draws, requests, wpRequestPending, wpRequestAttempts, wpFirstRequest, wpRequestFailed;
var wpRequestId,wpAcceptedRequestId,wpMinimumRequestId;
function wpDraw(){ draws++; wpRenderForTest(); wpInfo.tfObjective.scrollV = 1; }
function getTimer(){ return 2000; }
function GameEvent(type,name,args){return {type,name,args};}
GameEvent.CALL='call';GameEvent.REGISTER='register';
function dispatchEvent(event){requests++;events.push(event);}
function reset(){
 newRows=0;newHints=0;wpMouseReady=false;hubLayer=true;m_blockNavigation=false;m_loadingState=false;m_userPinPanelShown=false;
 CoreComponent.gameLanguage='PL';CoreComponent.isArabicAligmentMode=false;wpHintState='';wpLanguageState='';wpRows=[row(),row(),row(),row()];wpFooter=row();wpEntry=button();wpUpHint=button();wpSelectHint=button();wpConfirmHint=button();wpBackHint=button();
 wpData=[]; wpInfo=row(); wpQuest=null; wpQuestTag=0; wpHasSnapshot=false; wpIndex=0; wpDetails=false; wpFocusMessage=''; wpSnapshotSignature=''; wpOpen=true; wpReady=true; wpPanel={}; events=[];draws=0; requests=0; wpRequestPending=false;wpRequestAttempts=0;wpFirstRequest=-1;wpRequestFailed=false;wpLastRequest=-1000;wpRequestId=1;wpAcceptedRequestId=0;wpMinimumRequestId=1;mcHubMapQuestTracker={visible:true};wpTrackerVisible=true;eventTarget(wpInfo);eventTarget(wpFooter);eventTarget(wpConfirmHint);eventTarget(wpBackHint);
}
function snapshot(questTag=1,objectives=[],description='Quest description',questName='A quest') {return {questTag,questName,description,objectives,requestId:wpRequestId};}
function objective(tag,state='active',hasPin=true){return {tag,state,hasPin,title:'Objective '+tag};}
const failures=[];var testCount=0;
function test(name,fn){testCount++;try{reset();fn();console.log('PASS',name);}catch(error){failures.push(name);console.log('FAIL',name,error.message);}}
'''
tests = '''
test('delayed snapshot cannot replace a newer accepted journal state',()=>{
 const old=snapshot(1,[objective(1,'active')]);wpReceiveSnapshot(old);
 wpRequestId=2;wpReceiveSnapshot(snapshot(1,[objective(1,'completed'),objective(2)]));
 const before=draws;wpReceiveSnapshot(old);
 assert.equal(wpData.find(x=>x.tag===1).state,'completed');assert.equal(draws,before);
});
test('unissued and uncorrelated snapshots cannot publish journal state',()=>{
 const before=draws;
 wpReceiveSnapshot({...snapshot(1,[objective(1)]),requestId:100});
 const legacy=snapshot(1,[objective(1)]);delete legacy.requestId;wpReceiveSnapshot(legacy);
 assert.equal(wpHasSnapshot,false);assert.equal(draws,before);
});
test('close and reopen rejects callbacks from the previous opening',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));const old=snapshot(1,[objective(1,'completed')]);
 wpClose();wpShow();const before=draws;wpReceiveSnapshot(old);
 assert.equal(wpData[0].state,'active');assert.equal(draws,before);
 wpRequestTick(2000);wpReceiveSnapshot(snapshot(1,[objective(1,'completed')]));
 assert.equal(wpData[0].state,'completed');assert.equal(wpAcceptedRequestId,wpRequestId);
});
test('late focus callback cannot mark a completed objective as located',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpDetails=true;
 const response={plannerRequestId:wpRequestId,plannerQuestTag:1,plannerObjectiveTag:1};
 wpReceiveSnapshot(snapshot(1,[objective(1,'completed')]));wpFocusResult(response,true);
 assert.equal(wpFocusMessage,'');
});
test('stale focus result from previous opening cannot change status',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));
 const response={plannerRequestId:wpRequestId,plannerQuestTag:1,plannerObjectiveTag:1};
 wpClose();wpShow();wpRequestTick(2000);wpReceiveSnapshot(snapshot(1,[objective(1)]));
 wpFocusResult(response,true);assert.equal(wpFocusMessage,'');
});
test('reopening never claims the previously focused location is still shown',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpFocusMessage='focusShown';wpClose();wpShow();
 assert.equal(wpFocusMessage,'');
});
test('first real request starts at one and accepts only its correlated response',()=>{
 wpRequestId=0;wpAcceptedRequestId=0;wpMinimumRequestId=1;
 wpReceiveSnapshot({...snapshot(1,[objective(1)]),requestId:0});assert.equal(wpHasSnapshot,false);
 wpRequestTick(0);assert.equal(wpRequestId,1);assert.deepEqual(events[0].args,[1]);
 wpReceiveSnapshot(snapshot(1,[objective(1)]));assert.equal(wpHasSnapshot,true);assert.equal(wpAcceptedRequestId,1);
});
test('fresh older-save snapshot can restore an active objective with the same IDs',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1,'completed'),objective(2)],'Later journal'));
 wpIndex=1;wpDetails=true;wpRequestId++;
 wpReceiveSnapshot(snapshot(1,[objective(1)],'Earlier journal'));
 assert.equal(wpData.length,1);assert.equal(wpData[0].state,'active');assert.equal(wpQuest.description,'Earlier journal');
 assert.equal(wpDetails,true);assert.equal(wpFocusMessage,'');
});
test('uncorrelated response cannot clear a script timeout',()=>{
 wpRequestTick(0);wpRequestTick(1000);wpRequestTick(2000);wpRequestTick(3000);assert.equal(wpRequestFailed,true);
 wpReceiveSnapshot({...snapshot(1,[objective(1)]),requestId:0});assert.equal(wpRequestFailed,true);assert.equal(wpHasSnapshot,false);
});
test('cached goal cannot focus before the reopened panel gets a fresh snapshot',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpClose();wpShow();const before=events.length;
 wpFocusSelected();assert.equal(events.length,before);
 wpRequestTick(2000);wpReceiveSnapshot(snapshot(1,[objective(1)]));wpFocusSelected();
 assert.equal(events[events.length-1].name,'OnPlannerFocusObjective');
});
test('empty snapshot remains safe and hides details',()=>{
 wpReceiveSnapshot(snapshot(0)); assert.equal(wpData.length,0);assert.equal(wpQuestTag,0);assert.equal(wpDetails,false);assert.equal(wpHasSnapshot,true);
});
test('active objectives precede revealed history',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1,'completed'),objective(2,'active'),objective(3,'failed'),objective(4,'active')]));assert.deepEqual(wpData.map(x=>x.tag),[2,4,1,3]);
});
test('completed selected objective keeps selection details and scroll',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)]));wpIndex=0;wpDetails=true;wpFocusMessage='Focus okay';wpInfo.tfObjective.scrollV=7;
 wpReceiveSnapshot(snapshot(1,[objective(1,'completed'),objective(2)])); assert.equal(wpIndex,1);assert.equal(wpData[wpIndex].tag,1);assert.equal(wpDetails,true);assert.equal(wpInfo.tfObjective.scrollV,7);assert.equal(wpFocusMessage,'');
});
test('different quest clears previous selection and details even equal display name',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)]));wpIndex=1;wpDetails=true;
 wpReceiveSnapshot(snapshot(2,[objective(1),objective(2)]));assert.equal(wpIndex,0);assert.equal(wpDetails,false);assert.equal(wpQuestTag,2);
});
test('selected objective removal clears details and resets selection',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)]));wpIndex=1;wpDetails=true;
 wpReceiveSnapshot(snapshot(1,[objective(1)]));assert.equal(wpIndex,0);assert.equal(wpDetails,false);
});
test('identical poll preserves details and scroll without redraw',()=>{
 const data=snapshot(1,[objective(1)]);wpReceiveSnapshot(data);const before=draws;wpDetails=true;wpInfo.tfObjective.scrollV=7;
 wpReceiveSnapshot(data);assert.equal(draws,before);assert.equal(wpDetails,true);assert.equal(wpInfo.tfObjective.scrollV,7);
});
test('description change preserves selection and scroll',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpDetails=true;wpInfo.tfObjective.scrollV=7;
 wpReceiveSnapshot(snapshot(1,[objective(1)],'New description'));assert.equal(wpQuest.description,'New description');assert.equal(wpDetails,true);assert.equal(wpInfo.tfObjective.scrollV,7);
});
test('native same-quest refresh preserves detail scroll',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpDetails=true;wpInfo.tfObjective.scrollV=7;
 wpNativeQuestChanged({questName:'A quest'});assert.equal(wpDetails,true);assert.equal(wpInfo.tfObjective.scrollV,7);assert.equal(requests,0);assert.equal(wpRequestPending,true);
});
test('stale focus result from different quest ignored',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpDetails=true;const before=draws;
 wpFocusResult({plannerRequestId:wpRequestId,plannerQuestTag:2,plannerObjectiveTag:1},true);assert.equal(draws,before);assert.equal(wpFocusMessage,'');
});
test('current focus result preserves detail scroll',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpDetails=true;wpInfo.tfObjective.scrollV=7;
 wpFocusResult({plannerRequestId:wpRequestId,plannerQuestTag:1,plannerObjectiveTag:1},true);assert.equal(wpFocusMessage,'focusShown');assert.equal(wpInfo.tfObjective.scrollV,7);
});
test('binding callback only queues a request until frame tick',()=>{
 wpNativeQuestChanged({questName:'A quest'});assert.equal(requests,0);assert.equal(wpRequestPending,true);
 wpRequestTick(0);assert.equal(requests,1);assert.equal(wpRequestPending,false);
 wpRequestTick(500);assert.equal(requests,1);
});
test('missing event stops loading after three requests and backs off',()=>{
 wpRequestData();wpRequestTick(0);wpRequestTick(1000);wpRequestTick(2000);assert.equal(requests,3);assert.equal(wpRequestFailed,false);
 wpDetails=true;wpInfo.tfObjective.scrollV=7;wpRequestTick(3000);assert.equal(wpRequestFailed,true);assert.equal(requests,3);assert.equal(wpInfo.tfObjective.scrollV,7);
 for(let now=3100;now<12000;now+=100){wpRequestData();wpRequestTick(now);}assert.equal(requests,3);
 wpRequestTick(12000);assert.equal(requests,4);assert.equal(wpRequestFailed,true);
});
test('response clears timeout even identical data and resumes bounded polling',()=>{
 const data=snapshot(1,[objective(1)]);wpReceiveSnapshot(data);wpDetails=true;wpInfo.tfObjective.scrollV=7;
 wpRequestFailed=true;wpRequestAttempts=4;wpLastRequest=12000;const before=draws;
 wpReceiveSnapshot(data);assert.equal(wpRequestFailed,false);assert.equal(wpRequestAttempts,0);assert.equal(draws,before+1);assert.equal(wpInfo.tfObjective.scrollV,7);
 wpRequestTick(12016);assert.equal(requests,0);wpRequestTick(13000);assert.equal(requests,1);
});
test('closed planner never sends deferred or periodic requests',()=>{
 wpRequestData();wpOpen=false;wpRequestTick(3000);assert.equal(requests,0);
});
test('reopening retries from next frame after previous missing event',()=>{
 wpOpen=false;wpRequestFailed=true;wpRequestAttempts=4;wpFirstRequest=0;
 wpShow();assert.equal(wpRequestFailed,false);assert.equal(wpRequestAttempts,0);assert.equal(wpRequestPending,true);assert.equal(requests,0);
 wpRequestTick(2000);assert.equal(requests,1);assert.equal(wpFirstRequest,2000);
});
test('closing clears pending request and restores native tracker',()=>{
 wpRequestData();mcHubMapQuestTracker.visible=false;wpClose();assert.equal(wpRequestPending,false);assert.equal(wpOpen,false);assert.equal(mcHubMapQuestTracker.visible,true);wpRequestTick(5000);assert.equal(requests,0);
});
test('native locale renders loading and all controls before first snapshot',()=>{
 wpDraw();assert.equal(wpHasSnapshot,false);assert.equal(wpInfo.text,'PL:the_traveler_planner_readingJournal');assert.equal(wpEntry.label,'PL:the_traveler_planner_planner');assert.equal(wpConfirmHint.label,'PL:the_traveler_planner_details');assert.equal(wpSelectHint.label,'PL:the_traveler_planner_select');assert.equal(wpBackHint.label,'PL:the_traveler_planner_map');
 CoreComponent.gameLanguage='EN';wpUpdateLanguage();assert.equal(wpInfo.text,'EN:the_traveler_planner_readingJournal');assert.equal(wpEntry.label,'EN:the_traveler_planner_planner');assert.equal(wpConfirmHint.label,'EN:the_traveler_planner_details');
});
test('language change preserves cached selection scroll and translates focus key',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)]));wpIndex=1;wpDetails=true;wpFocusResult({plannerRequestId:wpRequestId,plannerQuestTag:1,plannerObjectiveTag:2},true);wpInfo.tfObjective.scrollV=7;
 CoreComponent.gameLanguage='EN';wpUpdateLanguage();assert.equal(wpIndex,1);assert.equal(wpDetails,true);assert.equal(wpInfo.tfObjective.scrollV,7);assert.equal(wpFocusMessage,'focusShown');assert.ok(wpRows[1].text.includes('EN:the_traveler_planner_focusShown'));assert.equal(wpSelectHint.label,'EN:the_traveler_planner_scroll');assert.equal(wpBackHint.label,'EN:the_traveler_planner_list');assert.equal(requests,0);
});
test('missing-script error follows game locale without a snapshot',()=>{
 wpRequestTick(0);wpRequestTick(1000);wpRequestTick(2000);wpRequestTick(3000);assert.equal(wpInfo.text,'PL:the_traveler_planner_scriptUnavailable');
 CoreComponent.gameLanguage='EN';wpUpdateLanguage();assert.equal(wpInfo.text,'EN:the_traveler_planner_scriptUnavailable');assert.equal(wpHasSnapshot,false);
});
test('empty quest history and missing pin use native keys',()=>{
 wpReceiveSnapshot(snapshot(0));assert.equal(wpInfo.text,'PL:the_traveler_planner_noTrackedQuest');
 wpReceiveSnapshot(snapshot(1));assert.equal(wpInfo.text,'PL:the_traveler_planner_noRevealedObjectives');
 wpReceiveSnapshot(snapshot(1,[objective(1,'active',false)]));wpDetails=true;wpDraw();assert.ok(wpRows[1].text.includes('PL:the_traveler_planner_noPin'));assert.ok(wpRows[1].text.includes('PL:the_traveler_planner_active'));
 assert.equal(wpStatus(objective(2,'completed')),'PL:the_traveler_planner_completed');assert.equal(wpStatus(objective(3,'failed')),'PL:the_traveler_planner_failed');
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpDetails=true;wpFocusResult({plannerRequestId:wpRequestId,plannerQuestTag:1,plannerObjectiveTag:1},false);assert.equal(wpFocusMessage,'pinOutsideRegion');assert.ok(wpRows[1].text.includes('PL:the_traveler_planner_pinOutsideRegion'));
});
test('Arabic mode follows native right alignment while descriptions remain bounded',()=>{
 const target={setData(){},validateNow(){},tfObjective:{defaultTextFormat:{},textHeight:2000,setTextFormat(format){this.appliedFormat=format;}},mcBackground:{x:420,transform:{colorTransform:{}}},mcSelection:{},mcPinIcon:{},mcTrackIndicator:{}};
 CoreComponent.isArabicAligmentMode=true;wpDetails=true;wpFormatTextForTest(target,'Description',false,true);assert.equal(target.tfObjective.appliedFormat.align,'right');assert.equal(target.tfObjective.height,320);
 CoreComponent.isArabicAligmentMode=false;wpFormatTextForTest(target,'Description',false,true);assert.equal(target.tfObjective.appliedFormat.align,'left');
});
test('long native mission context follows selected goal and status in a scrollable body',()=>{
 const description=Array.from({length:18},(_,i)=>'Journal paragraph '+i+'. '+('A long revealed account of the quest. '.repeat(6))).join('<br><br>');
 const objectives=Array.from({length:7},(_,i)=>objective(i+1));
 wpReceiveSnapshot(snapshot(1,objectives,description,'Long quest title'));wpIndex=4;wpDetails=true;wpFocusMessage='focusShown';wpDraw();
 assert.equal(wpRows[0].text,'Objective 5');assert.equal(wpRows[0].tfObjective.appliedFormat.size,22);assert.equal(wpRows[0].tfObjective.textColor,0xF6C34B);
 assert.equal(wpRows[1].tfObjective.appliedFormat.size,16);assert.ok(wpRows[1].text.includes('PL:the_traveler_planner_focusShown'));assert.equal(wpRows[2].visible,true);assert.equal(wpRows[2].text,'Long quest title');assert.equal(wpRows[2].tfObjective.appliedFormat.size,18);assert.equal(wpRows[2].tfObjective.textColor,0xBDAA82);assert.equal(wpRows[3].visible,false);
 assert.ok(wpInfo.text.startsWith(description));assert.equal(wpInfo.tfObjective.height,320);assert.ok(wpInfo.tfObjective.maxScrollV>1);
 assert.equal(wpSelectHint.visible,true);assert.equal(wpSelectHint.label,'PL:the_traveler_planner_scroll');assert.equal(wpConfirmHint.visible,false);
 const blocks=[wpRows[0],wpRows[1],wpRows[2],wpInfo,wpFooter];for(let i=0;i<blocks.length-1;i++)assert.ok(blocks[i].y+blocks[i].mcBackground.height<=blocks[i+1].y);
 for(const block of blocks.slice(0,4)){assert.equal(block.mcBackground.width,420);assert.equal(block.tfObjective.width,388);assert.equal(block.mcBackground.alpha,1);}
});
test('short native description and fallback keep only List in detail footer',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)],'No entry'));wpDetails=true;wpDraw();assert.equal(wpInfo.text,'No entry');assert.equal(wpInfo.tfObjective.maxScrollV,1);
 assert.equal(wpUpHint.visible,false);assert.equal(wpSelectHint.visible,false);assert.equal(wpConfirmHint.visible,false);assert.equal(wpBackHint.visible,true);assert.equal(wpBackHint.label,'PL:the_traveler_planner_list');
 wpReceiveSnapshot(snapshot(1,[objective(1)],''));assert.equal(wpInfo.text,'');assert.equal(wpInfo.visible,false);assert.equal(wpRows[2].text,'A quest');assert.equal(wpSelectHint.visible,false);assert.equal(wpRows[0].text,'Objective 1');
});
test('completion keeps long detail body scroll and fixed headers',()=>{
 const description=('Revealed journal details with a long history. '.repeat(80));
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)],description,'Quest title'));wpDetails=true;wpFocusMessage='focusShown';wpDraw();wpInfo.tfObjective.scrollV=7;
 wpReceiveSnapshot(snapshot(1,[objective(1,'completed'),objective(2)],description+' Next paragraph.','Quest title'));
 assert.equal(wpData[wpIndex].tag,1);assert.equal(wpDetails,true);assert.equal(wpInfo.tfObjective.scrollV,7);assert.equal(wpRows[0].text,'Objective 1');assert.equal(wpRows[1].text,'PL:the_traveler_planner_completed');assert.equal(wpRows[0].tfObjective.scrollV,1);
});
test('returning to list restores paged native row style',()=>{
 wpReceiveSnapshot(snapshot(1,Array.from({length:7},(_,i)=>objective(i+1))));wpIndex=4;wpDetails=true;wpDraw();wpDetails=false;wpDraw();
 assert.equal(wpRows[0].text,'5. Objective 5');assert.equal(wpRows[1].text,'6. Objective 6');assert.equal(wpRows[2].text,'7. Objective 7');assert.equal(wpRows[3].visible,false);
 for(const target of wpRows.slice(0,3)){assert.equal(target.tfObjective.appliedFormat.size,20);assert.equal(target.mcBackground.alpha,0.95);}
 assert.equal(wpSelectHint.visible,true);assert.equal(wpSelectHint.label,'PL:the_traveler_planner_select');assert.equal(wpConfirmHint.visible,true);
});
test('hover previews selected goal and mission prose without camera focus or details',()=>{
 const prose='Native quest context available in the journal.';
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)],prose,'Quest context'));const beforeEvents=events.length;
 wpRowOver(mouse(wpRows[1]));assert.equal(wpIndex,1);assert.equal(wpDetails,false);assert.equal(events.length,beforeEvents);assert.ok(wpInfo.text.startsWith('Objective 2<br>'));assert.ok(wpInfo.text.includes('Quest context'));assert.ok(wpInfo.text.includes(prose));assert.ok(wpInfo.tfObjective.height<=132);assert.equal(wpRows[0].visible,true);assert.equal(wpRows[1].visible,true);
});
test('row click focuses active goal while compact list stays open',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)]));wpRowClick(mouse(wpRows[1]));assert.equal(wpIndex,1);assert.equal(wpDetails,false);assert.equal(wpOpen,true);
 assert.equal(events.length,1);assert.equal(events[0].name,'OnPlannerFocusObjective');assert.deepEqual(events[0].args,[1,2,wpRequestId]);assert.equal(wpRows[0].visible,true);
 wpFocusResult({plannerRequestId:wpRequestId,plannerQuestTag:1,plannerObjectiveTag:2},true);assert.equal(wpDetails,false);assert.ok(wpInfo.text.includes('PL:the_traveler_planner_focusShown'));
});
test('mouse details and Back actions preserve selected row',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)]));wpRowOver(mouse(wpRows[1]));wpOpenDetailsClick(mouse(wpConfirmHint));assert.equal(wpDetails,true);assert.equal(wpRows[0].text,'Objective 2');assert.equal(events[0].name,'OnPlannerFocusObjective');
 wpBackClick(mouse(wpBackHint));assert.equal(wpDetails,false);assert.equal(wpIndex,1);assert.equal(wpOpen,true);assert.equal(wpRows[1].selected,true);
 wpBackClick(mouse(wpBackHint));assert.equal(wpOpen,false);
});
test('keyboard details scrolling and Back preserve selected goal and fixed headers',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1),objective(2)],'A detailed native journal account. '.repeat(100)));wpHandleInput(input(KeyCode.DOWN));assert.equal(wpIndex,1);assert.equal(events.length,0);
 wpHandleInput(input(KeyCode.ENTER));assert.equal(wpDetails,true);assert.equal(events[0].name,'OnPlannerFocusObjective');const headerScroll=wpRows[0].tfObjective.scrollV;
 wpHandleInput(input(KeyCode.DOWN));assert.equal(wpInfo.tfObjective.scrollV,2);assert.equal(wpRows[0].tfObjective.scrollV,headerScroll);assert.equal(wpIndex,1);
 wpHandleInput(input(KeyCode.ESCAPE,'up'));assert.equal(wpDetails,false);assert.equal(wpIndex,1);assert.equal(wpOpen,true);
});
test('completed and unmapped goals never dispatch focus',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1,'completed'),objective(2,'active',false)]));
 wpRowClick(mouse(wpRows[0]));assert.equal(wpDetails,false);assert.equal(events.length,0);wpOpenDetailsClick(mouse(wpConfirmHint));assert.equal(wpDetails,true);assert.equal(events.length,0);
 wpBackClick(mouse(wpBackHint));wpRowClick(mouse(wpRows[1]));assert.equal(events.length,0);wpOpenDetailsClick(mouse(wpConfirmHint));assert.equal(events.length,0);
});
test('related goals preserve revealed snapshot order without future or dependency inference',()=>{
 const sourceGoals=[objective(30,'completed'),objective(40),objective(50,'failed'),objective(20)];
 wpReceiveSnapshot(snapshot(1,sourceGoals,'Native context','Quest context'));wpIndex=1;wpDetails=true;wpQuest.objectives.push(objective(99,'inactive'));wpDraw();
 assert.equal(wpRows[0].text,'Objective 20');assert.ok(wpInfo.text.indexOf('Objective 30')<wpInfo.text.indexOf('Objective 40'));assert.ok(wpInfo.text.indexOf('Objective 40')<wpInfo.text.indexOf('Objective 50'));assert.ok(!wpInfo.text.includes('Objective 20'));assert.ok(!wpInfo.text.includes('Objective 99'));assert.ok(wpInfo.text.includes('PL:the_traveler_planner_completed'));assert.ok(wpInfo.text.includes('PL:the_traveler_planner_failed'));
});
test('empty row slots cannot corrupt selection or dispatch focus',()=>{
 wpReceiveSnapshot(snapshot(1,[objective(1)]));wpRowOver(mouse(wpRows[3]));assert.equal(wpIndex,0);wpRowClick(mouse(wpRows[3]));assert.equal(wpIndex,0);assert.equal(events.length,0);
});
test('footer overflow works without querying the native maxScrollV getter',()=>{
 Object.defineProperty(wpInfo.tfObjective,'maxScrollV',{get(){throw new Error('Forbidden native scroll-cache getter');}});
 wpDraw();assert.equal(wpSelectHint.visible,true);
 wpReceiveSnapshot(snapshot(1,[objective(1)],'Short journal text'));wpDetails=true;wpDraw();assert.equal(wpSelectHint.visible,false);assert.equal(wpUpHint.visible,false);assert.equal(wpBackHint.visible,true);
 wpReceiveSnapshot(snapshot(1,[objective(1)],'Long revealed journal account. '.repeat(100)));assert.equal(wpSelectHint.visible,true);assert.equal(wpUpHint.visible,true);assert.equal(wpBackHint.visible,true);assert.equal(wpInfo.tfObjective.height,320);
});

test('guarded planner opening leaves pointer bindings dormant',()=>{
 const guards=[()=>wpReady=false,()=>hubLayer=false,()=>m_blockNavigation=true,()=>m_loadingState=true,()=>m_userPinPanelShown=true];
 for(const guard of guards){reset();guard();wpShow();assert.equal(wpMouseReady,false);for(const target of [wpInfo,wpConfirmHint,wpBackHint])assert.equal(target.listeners.length,0);assert.equal(draws,0);}
});
test('first permitted opening enables actual wheel and native footer handlers before drawing',()=>{
 const original=wpDraw; let observed=false;
 wpDraw=function(){assert.equal(wpMouseReady,true);assert.equal(wpInfo.mouseEnabled,true);assert.equal(wpFooter.mouseChildren,true);assert.equal(wpInfo.listeners[0][0],'wheel');assert.equal(wpInfo.listeners[0][1],wpScrollDetails);
  for(const [target,handler] of [[wpConfirmHint,wpOpenDetailsClick],[wpBackHint,wpBackClick]]){assert.equal(target.clickable,true);assert.equal(target.mouseEnabled,true);assert.equal(target.mouseChildren,true);assert.deepEqual(target.listeners.map(x=>x[0]),['click','tap']);for(const registration of target.listeners){assert.equal(registration[1],handler);assert.equal(registration[4],true);}}
  observed=true;original();};
 try{wpShow();assert.equal(observed,true);assert.equal(wpPanel.visible,true);}finally{wpDraw=original;}
});
test('reopening does not duplicate native pointer subscriptions',()=>{
 wpShow();wpClose();wpShow();wpActivateMouse();assert.equal(wpInfo.listeners.length,1);assert.equal(wpConfirmHint.listeners.length,2);assert.equal(wpBackHint.listeners.length,2);assert.equal(wpMouseReady,true);
});

test('closed and compact views never query native overflow metrics',()=>{
 const originalInfo=wpInfo;
 const hostile={visible:true,tfObjective:{get textHeight(){throw new Error('Premature native textHeight query');},get height(){throw new Error('Premature native height query');}}};
 wpInfo=hostile;wpOpen=false;wpDetails=false;wpLayoutHints(true);assert.equal(wpSelectHint.visible,true);
 wpDetails=true;wpLayoutHints(true);assert.equal(wpSelectHint.visible,false);
 wpOpen=true;wpDetails=false;wpLayoutHints(true);assert.equal(wpSelectHint.visible,true);
 wpDetails=true;wpInfo.visible=false;wpLayoutHints(true);assert.equal(wpSelectHint.visible,false);
 wpInfo=originalInfo;
});
test('open detail overflow measures the native body and controls Scroll visibility',()=>{
 let measurements=0;
 wpOpen=true;wpDetails=true;wpInfo={visible:true,tfObjective:{get textHeight(){measurements++;return 60;},height:80}};
 wpLayoutHints(true);assert.equal(measurements,1);assert.equal(wpSelectHint.visible,false);assert.equal(wpBackHint.visible,true);
 wpInfo.tfObjective.height=40;wpLayoutHints(true);assert.equal(measurements,2);assert.equal(wpSelectHint.visible,true);assert.equal(wpUpHint.visible,true);
});

function uncreatePanel(){wpOpen=false;wpPanel=null;wpInfo=null;wpFooter=null;wpRows=[];wpUpHint=null;wpSelectHint=null;wpConfirmHint=null;wpBackHint=null;wpReady=false;}
test('actual map init creates only native entry and no expanded clips or text',()=>{
 uncreatePanel();const originalDraw=wpDraw;wpDraw=function(){throw new Error('Premature expanded draw');};
 try{wpInit();assert.equal(newHints,1);assert.equal(newRows,0);assert.equal(wpPanel,null);assert.equal(wpInfo,null);assert.equal(wpFooter,null);assert.equal(wpReady,true);assert.equal(events[0].name,'map.planner.snapshot');assert.equal(wpMouseReady,false);
  wpUpdatePlacement({});assert.equal(newRows,0);assert.equal(wpEntry.visible,true);wpDrawPreservingScroll();
 }finally{wpDraw=originalDraw;}
});
test('snapshot while panel is uncreated preserves data without native body reads',()=>{
 uncreatePanel();wpReady=true;wpEntry=button();const originalDraw=wpDraw;wpDraw=wpRenderForTest;
 try{wpReceiveSnapshot(snapshot(7,[objective(1),objective(2)],'Long cached journal prose. '.repeat(100),'Cached quest'));assert.equal(wpQuestTag,7);assert.equal(wpData.length,2);assert.equal(wpPanel,null);assert.equal(newRows,0);wpNativeQuestChanged({questName:'Cached quest'});wpUpdatePlacement({});assert.equal(wpPanel,null);assert.equal(wpHasSnapshot,true);}finally{wpDraw=originalDraw;}
});
test('first guarded opening constructs once and renders the cached journal',()=>{
 uncreatePanel();wpReady=true;wpEntry=button();wpQuest=snapshot(7,[objective(1)],'Cached native mission prose','Cached quest');wpQuestTag=7;wpHasSnapshot=true;wpData=wpQuest.objectives;
 m_loadingState=true;wpShow();assert.equal(wpPanel,null);assert.equal(newRows,0);
 m_loadingState=false;wpShow();assert.equal(newRows,6);assert.equal(newHints,4);assert.equal(wpRows.length,4);assert.ok(wpInfo.text.includes('Cached native mission prose'));assert.equal(wpMouseReady,true);
 const panel=wpPanel;wpClose();wpShow();assert.equal(wpPanel,panel);assert.equal(newRows,6);assert.equal(newHints,4);assert.equal(wpConfirmHint.listeners.length,2);
});

test('uncreated panel ignores closed input focus wheel and close callbacks',()=>{
 uncreatePanel();wpReady=true;wpEntry=button();wpQuestTag=7;wpData=[objective(1)];wpQuest=snapshot(7,wpData);wpHasSnapshot=true;
 for(const key of [KeyCode.UP,KeyCode.DOWN,KeyCode.ENTER,KeyCode.ESCAPE,KeyCode.F,KeyCode.G])assert.equal(wpHandleInput(input(key)),false);
 wpFocusResult({plannerRequestId:wpRequestId,plannerQuestTag:7,plannerObjectiveTag:1},true);wpScrollDetails({delta:1,stopImmediatePropagation(){throw new Error('Closed wheel consumed');}});wpClose();wpDrawPreservingScroll();
 assert.equal(wpPanel,null);assert.equal(wpInfo,null);assert.equal(wpDetails,false);assert.equal(wpFocusMessage,'');assert.equal(newRows,0);assert.equal(events.length,0);
});
test('uncreated panel follows native locale and device entry without constructing clips',()=>{
 uncreatePanel();wpInit();wpUpdatePlacement({});assert.equal(wpEntry.label,'PL:the_traveler_planner_planner');
 CoreComponent.gameLanguage='EN';wpUpdatePlacement({});assert.equal(wpEntry.label,'EN:the_traveler_planner_planner');assert.equal(wpInfo,null);assert.equal(newRows,0);
});

test('detail helpers preserve native row coordinates status feedback and context order',()=>{
 const goals=[objective(1,'completed'),objective(2),objective(3,'failed')];wpReceiveSnapshot(snapshot(1,goals,'Mission prose','Mission title'));wpDetails=true;wpFocusMessage='focusShown';wpRequestFailed=true;
 const target=wpData[0];const end=wpDrawDetailHeaders(target,30);
 assert.equal(wpRows[0].y,30);assert.equal(wpRows[0].text,'Objective 2');assert.equal(wpRows[1].y,wpRows[0].y+wpRows[0].mcBackground.height+4);assert.equal(wpRows[2].y,wpRows[1].y+wpRows[1].mcBackground.height+6);assert.equal(end,wpRows[2].y+wpRows[2].mcBackground.height+6);
 assert.ok(wpRows[1].text.includes('PL:the_traveler_planner_focusShown'));assert.ok(wpRows[1].text.includes('PL:the_traveler_planner_scriptUnavailable'));
 const context=wpDrawDetailContext(target);assert.equal(context,'Mission prose<br><br>· Objective 1 · PL:the_traveler_planner_completed<br><br>· Objective 3 · PL:the_traveler_planner_failed');
});
test('compact preview never enters newly separated detail methods',()=>{
 const h=wpDrawDetailHeaders,c=wpDrawDetailContext;wpDrawDetailHeaders=wpDrawDetailContext=function(){throw new Error('Detail helper invoked from list');};
 try{wpReceiveSnapshot(snapshot(1,[objective(1)],'Native mission prose'));wpDetails=false;wpDraw();assert.ok(wpInfo.text.includes('Native mission prose'));}finally{wpDrawDetailHeaders=h;wpDrawDetailContext=c;}
});

test('formatter typed font fallbacks and overrides match all original values',()=>{
 for(const body of [false,true])for(const fontSize of [0,-1,16,18,22]){
  const target=row();wpFormatTextForTest(target,'Native text',false,body,420,fontSize);assert.equal(target.tfObjective.appliedFormat.size,fontSize>0?fontSize:(body?18:20));
 }
});
test('formatter typed color fallbacks and explicit overrides preserve priority',()=>{
 for(const body of [false,true])for(const selected of [false,true])for(const color of [-1,-2,0,0xF6C34B,0xC5C0B5,0xBDAA82]){
  const target=row();wpFormatTextForTest(target,'Native text',selected,body,420,0,color);assert.equal(target.tfObjective.textColor,color>=0?uint(color):(selected?0xF6C34B:(body?0xC5C0B5:0xEEE9DF)));
 }
});
test('typed heightCap preserves detail list row defaults positive caps and content bounds',()=>{
 for(const details of [false,true])for(const body of [false,true])for(const heightLimit of [0,-1,60,84,108,320])for(const textHeight of [12,2000]){
  wpDetails=details;const target=row();Object.defineProperty(target.tfObjective,'textHeight',{get(){return textHeight;}});
  wpFormatTextForTest(target,'Native text',false,body,420,0,-1,heightLimit);
  const limit=heightLimit>0?heightLimit:(body?(details?320:132):90);assert.equal(target.tfObjective.height,Math.min(textHeight+6,limit));
 }
});
if(failures.length){console.log('FAILED',failures.length,'of',testCount);process.exitCode=1;}else{console.log(testCount+' checks passed');}
'''
with tempfile.TemporaryDirectory(prefix='traveler-projection-') as folder:
    path = Path(folder) / 'projection.cjs'
    path.write_text(preamble + body + tests)
    result = subprocess.run(['node', str(path)], text=True, capture_output=True)
print(result.stdout + result.stderr)
raise SystemExit(result.returncode)

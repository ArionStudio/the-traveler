#!/usr/bin/env python3
"""Actual composed Details/input/layout methods with native TextField boundaries."""
import argparse,importlib.util,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('details_scroll_compose',HERE/'compose.py')
C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
BASE=Path('/tmp/witcher-audit/route-library-branch-plans-20261009-v1/MapMenu.as')
def lower(source):
    source=source.replace('this.','').replace('private function','function').replace('private var','var')
    source=re.sub(r'(var\s+\w+):(int|Object);',lambda m:m[1]+'='+('0' if m[2]=='int' else 'null')+';',source)
    source=re.sub(r'\s+as\s+(?:TextField|MovieClip|InputFeedbackButton|Sprite)\b','',source)
    source=re.sub(r':(?:TextField|MovieClip|InputFeedbackButton|Sprite|InputEvent|InputDetails|InputManager|Object|int|Boolean|String|void|Number|Event|MouseEvent)(?=[\s,)=;{])','',source)
    return source
PROGRAM=r'''
const assert=require('assert');const int=v=>v|0;let passed=0;
function test(name,fn){try{fn();passed++;}catch(e){console.error('FAIL '+name);throw e;}}
const KeyCode={ENTER:13,PAD_A_CROSS:100,ESCAPE:27,PAD_B_CIRCLE:101,UP:38,PAD_DIGIT_UP:102,DOWN:40,PAD_DIGIT_DOWN:103,LEFT:37,RIGHT:39,N:78,F:70,P:80,C:67,PAD_LEFT_TRIGGER:104,PAD_RIGHT_TRIGGER:105,G:71,PAD_RIGHT_STICK_DOWN:106};
const InputValue={KEY_DOWN:'down',KEY_UP:'up'};const EInputDeviceType={IDT_Switch2_Mouser:99};
const MouseEvent={MOUSE_WHEEL:'wheel',MOUSE_OVER:'over',CLICK:'click'},ButtonEvent={CLICK:'button'},GestureEventEx={GESTURE_TAP:'tap'};
const NavigationCode={DPAD_UP:'up',DPAD_UP_DOWN:'updown',GAMEPAD_A:'a',GAMEPAD_B:'b'};
function setup(){let version=1,usable=true,body='Long native quest description',native=[],widths=[],gamepad=false,hook=null;
function field(){let scroll=1;return {htmlText:'',textHeight:800,height:200,numLines:50,maxScrollV:41,get scrollV(){return scroll},set scrollV(v){scroll=Math.max(1,Math.min(this.maxScrollV,Math.floor(v)))},get bottomScrollV(){return Math.min(this.numLines,scroll+9)}};}
function widget(){return {tfObjective:field(),mcBackground:{x:420,height:40},visible:true,mouseEnabled:false,mouseChildren:true,enabled:true,scaleX:1,label:'',listeners:[],addEventListener(...a){this.listeners.push(a)},validateNow(){},updateDataFromStage(){},getViewWidth(){widths.push(this.label);return Math.max(50,this.label.length*8)},addChild(){}};}
class Sprite {constructor(){this.visible=true;this.children=[];}addChild(v){this.children.push(v);}addEventListener(){}}
let wpPanel=null,wpInfo=null,wpFooter=null,wpUpHint=null,wpSelectHint=null,wpConfirmHint=null,wpBackHint=null,wpRows=[],wpEntry=widget(),wpReady=true,wpOpen=true,wpDetails=true,wpIndex=0,wpData=[{questId:'quest:a',id:'journal:a',title:'A',state:'active'}],wpQuest={questName:'Quest',description:''},wpFocusMessage='',wpRequestFailed=false,wpHasSnapshot=true,wpHintState='',wmMove=null,wmDiscardConfirm=false,rsActive=false,coActive=false,cfZone='rows',m_blockNavigation=false,m_loadingState=false,m_userPinPanelShown=false,LAYER_HUB=1;
let wpRowOver=()=>{},wpRowClick=()=>{},wpOpenDetailsClick=()=>{},wpBackClick=()=>{};
const InputManager={getInstance(){return {isGamepad(){return gamepad},gamepadType:0,isMouse(){return !gamepad}}}};
function addChild(){}function wpMakeRow(){return widget();}function wpMakeHint(parent,pad,key,label){let b=widget();b.label=label;b.clickable=false;b.mouseEnabled=b.mouseChildren=false;return b;}
function wpText(key){return key==='scroll'?'Scroll':key;}function wjUsable(){return usable;}function wpLanguage(){return 'EN';}function wmRefreshHints(){}function wmRefreshPlannerEntry(){}function updateQTButtons(){}function cfAdjustHints(){if(cfZone==='actions')wpSelectHint.label='Select';}
function cfCapture(){if(hook){const h=hook;hook=null;h();}return {version,details:wpDetails,index:wpIndex,questId:wpData[wpIndex].questId,id:wpData[wpIndex].id};}
function cfCurrent(stamp){return stamp!=null&&stamp.version===version&&stamp.details===wpDetails&&stamp.index===wpIndex&&stamp.questId===wpData[wpIndex].questId&&stamp.id===wpData[wpIndex].id;}
function wjSelectCurrent(){}function wpSetText(row,html){row.tfObjective.htmlText=html;row.tfObjective.scrollV=1;}
function wmSetListRow(){}function wpStatus(){return 'Active';}function wpDrawDetailHeaders(item,offset){return offset+100;}function wpDrawDetailContext(){return body;}function wmInfo(s){return s;}function wmInfoHeight(){return 0;}function wmDraw(){}function cfDraw(){}
function IsLayer(){return true;}function wmNativeReservedInput(code){return [KeyCode.N,KeyCode.P,KeyCode.C,KeyCode.F,KeyCode.PAD_LEFT_TRIGGER,KeyCode.PAD_RIGHT_TRIGGER].includes(code);}
function wpClose(){wpOpen=false;native.push('close');}function cfHandleInput(e){if(cfZone!=='actions')return false;e.handled=true;native.push('action-navigation');return true;}function wmHandleInput(){return false;}function wpConfirm(){native.push('details');}
METHODS
wpEnsurePanel();wpDraw();
return {dsDraw,dsScroll,dsWheel,dsUpClick,dsDownClick,wpDraw,wpDrawPreservingScroll,wpHandleInput,wpLayoutHints,dsCurrent,dsCapture,field:()=>wpInfo.tfObjective,info:()=>wpInfo,up:()=>wpUpHint,down:()=>wpSelectHint,stamp:()=>dsStamp,line:()=>dsLine,native,widths,
 change(){version++},hide(){usable=false},list(){wpDetails=false;wpDraw()},actions(){cfZone='actions';wpLayoutHints(true)},body(v){body=v},hook(f){hook=f},gamepad(v){gamepad=v;wpLayoutHints(true)},state(){return {open:wpOpen,details:wpDetails}}};}
function event(delta=1){return {delta,stopped:false,stopImmediatePropagation(){this.stopped=true}};}
function key(code,value='down'){return {details:{code,value},handled:false,stopImmediatePropagation(){this.stopped=true}};}
test('native wheel scrolls prose and clamps oversized wheel steps',()=>{const d=setup(),e=event(-100);d.dsWheel(e);assert.equal(e.stopped,true);assert.equal(d.field().scrollV,13);d.dsWheel(event(100));assert.equal(d.field().scrollV,1);assert.deepEqual(d.native,[])});
test('existing native Up/Down hint clicks perform bounded prose scrolling',()=>{const d=setup();assert.ok(d.up().clickable&&d.down().clickable);d.dsDownClick(event());assert.equal(d.field().scrollV,2);d.dsUpClick(event());assert.equal(d.field().scrollV,1);});
test('actual on-demand panel construction registers wheel and native click/tap callbacks once',()=>{const d=setup();const wheel=d.info().listeners.filter(x=>x[0]===MouseEvent.MOUSE_WHEEL);assert.equal(wheel.length,1);wheel[0][1](event(-3));assert.equal(d.field().scrollV,4);for(const type of [ButtonEvent.CLICK,GestureEventEx.GESTURE_TAP]){const down=d.down().listeners.filter(x=>x[0]===type);assert.equal(down.length,1);down[0][1](event());}assert.equal(d.field().scrollV,6);});
test('keyboard and controller arrows use actual owned input handler',()=>{for(const code of [KeyCode.DOWN,KeyCode.PAD_DIGIT_DOWN]){const d=setup(),e=key(code);assert.equal(d.wpHandleInput(e),true);assert.equal(d.field().scrollV,2);assert.equal(e.handled,true);d.wpHandleInput(key(KeyCode.UP));assert.equal(d.field().scrollV,1);}});
test('scroll position survives redraw and body headers remain separate',()=>{const d=setup();d.dsScroll(9);d.wpDraw();assert.equal(d.field().scrollV,10);d.wpDrawPreservingScroll();assert.equal(d.field().scrollV,10);});
test('changed body and selected snapshot reset position',()=>{for(const mutate of [d=>d.body('New current native prose'),d=>d.change()]){const d=setup();d.dsScroll(9);mutate(d);d.wpDraw();assert.equal(d.field().scrollV,1);}});
test('line range is measured before native footer width/layout',()=>{const d=setup();d.dsScroll(9);assert.ok(d.down().label.includes('10–19 / 50'));assert.ok(d.widths.some(s=>s.includes('10–19 / 50')));});
test('short body disables scroll clicks without exposing false overflow',()=>{const d=setup();d.field().maxScrollV=1;d.field().numLines=5;d.wpLayoutHints(true);assert.equal(d.up().clickable,false);assert.equal(d.down().clickable,false);d.dsDownClick(event());assert.equal(d.field().scrollV,1);});
test('mouse wheel over owned nonoverflow body stays off native map',()=>{const d=setup();d.field().maxScrollV=1;const e=event(-3);d.dsWheel(e);assert.equal(e.stopped,true);assert.equal(d.field().scrollV,1);});
test('inactive and list wheel are passed without native or prose changes',()=>{for(const mutate of [d=>d.hide(),d=>d.list()]){const d=setup();mutate(d);const e=event(-3);d.dsWheel(e);assert.equal(e.stopped,false);assert.equal(d.field().scrollV,1);}});
test('stale selected context cannot scroll or click the earlier body',()=>{const d=setup();d.change();const e=event(-3);d.dsWheel(e);d.dsDownClick(event());assert.equal(e.stopped,false);assert.equal(d.field().scrollV,1);});
test('reserved native letters and triggers propagate through actual handler',()=>{for(const code of [KeyCode.N,KeyCode.P,KeyCode.C,KeyCode.F,KeyCode.PAD_LEFT_TRIGGER,KeyCode.PAD_RIGHT_TRIGGER]){const d=setup(),e=key(code);assert.equal(d.wpHandleInput(e),false);assert.equal(e.handled,false);assert.equal(d.field().scrollV,1);assert.equal(d.state().open,false)}});
test('action focus preserves action navigation instead of scrolling body',()=>{const d=setup();d.actions();assert.equal(d.down().label,'Select');d.wpHandleInput(key(KeyCode.DOWN));assert.equal(d.field().scrollV,1);assert.deepEqual(d.native,['action-navigation']);});
test('gamepad retains original combined scroll hint and hides extra Up glyph',()=>{const d=setup();d.gamepad(true);assert.equal(d.up().visible,false);assert.ok(d.down().visible);assert.ok(d.down().label.startsWith('Scroll'));});
test('fresh nested redraw supersedes an older capture',()=>{const d=setup();let saved;d.dsScroll(9);d.hook(()=>{d.body('Newer prose');d.wpDraw();saved=d.stamp();});d.dsDraw();assert.equal(d.stamp(),saved);assert.equal(d.field().htmlText,'Newer prose<br><br>incompleteMission');assert.equal(d.line(),1);assert.ok(d.dsCurrent(d.stamp()));});
test('a body getter cannot replace the newer stamp while scrolling',()=>{const d=setup();let maximum=41;Object.defineProperty(d.field(),'maxScrollV',{get(){const old=d.field();Object.defineProperty(old,'maxScrollV',{value:maximum,writable:true,configurable:true});d.change();d.wpDraw();return maximum;},configurable:true});assert.equal(d.dsScroll(9),false);assert.equal(d.field().scrollV,1);assert.ok(d.dsCurrent(d.stamp()));});
test('direct scroll work stays bounded to twelve lines',()=>{const d=setup();d.dsScroll(100);assert.equal(d.field().scrollV,13);});
test('nonfinite wheel is ignored and native calls remain absent',()=>{const d=setup(),e=event(NaN);d.dsWheel(e);assert.equal(e.stopped,false);assert.deepEqual(d.native,[]);});
console.log(passed+' actual composed Details cases passed');
'''
def run(source):
    methods=C.R.methods(source)
    selected=[name for name in methods if name.startswith('ds')]+['wpEnsurePanel','wpDraw','wpDrawPreservingScroll','wpLayoutHints','wpHandleInput']
    fields='\n'.join(re.findall(r'private var ds(?:Stamp|Line|Serial):[^;]+;',source))
    code=PROGRAM.replace('METHODS',lower(fields+'\n'+'\n'.join(methods[n] for n in selected)))
    return subprocess.run(['node','-e',code],capture_output=True,text=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,default=BASE);p.add_argument('--mutations',action='store_true');p.add_argument('--emitted',type=Path);a=p.parse_args()
    original=a.baseline.read_text();source,changed=C.compose(original);r=run(source)
    print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    before=C.R.methods(original);after=C.R.methods(source)
    assert changed==['wpEnsurePanel','wpDraw','wpLayoutHints','wpHandleInput']
    for name in before:
        if name not in changed:assert before[name]==after[name],name
    assert after['wpSetText']==before['wpSetText'];assert after['wmNativeReservedInput']==before['wmNativeReservedInput']
    print('PASS formatter, reserved bindings, routes and unlisted methods exact')
    if a.emitted:
        emitted=run(a.emitted.read_text());print(emitted.stdout,end='');print(emitted.stderr,end='');assert emitted.returncode==0
    if a.mutations:
        variants=[('wheel direction','event.delta>0 ? -Math.min(12,event.delta) : Math.min(12,-event.delta)','event.delta>0 ? Math.min(12,event.delta) : -Math.min(12,-event.delta)'),('redraw restore','stamp.field.scrollV=dsLine;','stamp.field.scrollV=1;'),('range layout','dsHints();\n            var left:Number','var left:Number'),('newer capture','var serial:int=++dsSerial;','var serial:int=dsSerial;'),('bounded step','Math.max(-12,Math.min(12,direction))','direction'),('native callback registration','dsInit();','')]
        for name,old,new in variants:
            assert old in source,name;r=run(source.replace(old,new));assert r.returncode and 'AssertionError'in r.stderr and 'SyntaxError'not in r.stderr,(name,r.stdout,r.stderr);print('Killed '+name)
if __name__=='__main__':main()

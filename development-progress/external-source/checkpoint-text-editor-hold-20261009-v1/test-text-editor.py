#!/usr/bin/env python3
"""Exercise actual modal input/cancellation; Flash rendering needs the native test."""
from pathlib import Path
import importlib.util,re,subprocess
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('editor_syntax',ROOT/'test-run-preferences-ui.py');B=importlib.util.module_from_spec(s);s.loader.exec_module(B)
source=(ROOT/'source/PlannerTextEditor.as.inc').read_text()
source=re.sub(r':(?:TextEvent|KeyboardEvent)(?=[\s,)=;{])','',source)
source=B.lower(source).replace('int.MAX_VALUE','2147483647').replace(' as String','')
pre=r'''
const assert=require('node:assert/strict');let passed=0;
function driver(){
let alive=true,result=[],traces=[],listeners=new Map(),events=[],ticks=0;function getTimer(){return ticks;}const delegate={modalInputHandler:null,addEventListener(){},removeEventListener(){}};const InputDelegate={getInstance(){return delegate;}};const ClipboardFormats={TEXT_FORMAT:'text'},Clipboard={generalClipboard:{getData(){return '日本語 < & %C10';}}};class InputDetails{constructor(type,code,value,nav,index,ctrl,alt,shift){Object.assign(this,{type,code,value,ctrlKey:ctrl,altKey:alt,shiftKey:shift});}};const GameEvent=class {static CALL='call';static REGISTER='register';constructor(type,name,args){Object.assign(this,{type,name,args});}};function dispatchEvent(e){events.push(e);if(e.name==='OnPlannerTextScope' && e.args[1])teScope({token:e.args[0],active:true});}
const Event={ENTER_FRAME:'frame',REMOVED_FROM_STAGE:'removed'},TextEvent={TEXT_INPUT:'text'},KeyboardEvent={KEY_DOWN:'keydown',KEY_UP:'keyup'},MouseEvent={CLICK:'click'};
class InputEvent{static INPUT='input';constructor(type,details){Object.assign(this,{type,details});}stopImmediatePropagation(){}};const InputValue={KEY_DOWN:'down',KEY_UP:'up',KEY_HOLD:'hold'},KeyCode={ENTER:13,ESCAPE:27,TAB:9,BACKSPACE:8,DELETE:46,LEFT:37,RIGHT:39,HOME:36,END:35,PAD_A_CROSS:137,PAD_B_CIRCLE:139};
class Sprite {constructor(){this.children=[];this.graphics={beginFill(){},endFill(){},drawRect(){},lineStyle(){}};}addChild(c){c.parent=this;this.children.push(c);}removeChild(c){this.children.splice(this.children.indexOf(c),1);c.parent=null;}addEventListener(){}removeEventListener(){}}
class MovieClip extends Sprite{};class TextField extends Sprite{constructor(){super();this.text='';this.selectionBeginIndex=this.selectionEndIndex=0;}replaceText(a,b,v){this.text=this.text.slice(0,a)+v+this.text.slice(b);}get length(){return this.text.length;}setSelection(a,b){this.selectionBeginIndex=a;this.selectionEndIndex=b;}}
const root=new Sprite(),oldFocus={id:'previous'},stage={focus:oldFocus,addEventListener(t,f,c){listeners.set(t+':'+c,f);},removeEventListener(t,f,c){listeners.delete(t+':'+c);}};
function addChild(x){root.addChild(x);}function addEventListener(t,f){listeners.set(t,f);}function removeEventListener(t,f){listeners.delete(t);}function trace(s){traces.push(s);}
'''
tail=r'''
function open(value='',multiline=false,max=96){const opened=teOpen('Title',value,max,multiline,{},v=>result.push(v),()=>alive,'Apply','Cancel');if(opened)teFrame({});return opened;}
function key(code,value,modifiers={}){const e={details:{code,value,...modifiers},handled:false,stopImmediatePropagation(){}};return teHandle(e);}
function press(code,mods={}){key(code,'down',mods);key(code,'up',mods);}
return {open,key,press,frame(){teFrame({});},set(v){teField.text=v;},finish:teFinish,close:teClose,removed(){teRemoved.call(root,{target:root});},stale(){alive=false;},text(value,a=0,b=0){teField.setSelection(a,b);let prevented=false;teText({text:value,preventDefault(){prevented=true;}});return prevented;},result,traces,listeners,events,delegate,field(){return teField;},raw(code,charCode,mods={}){teKeyboard({type:'keydown',keyCode:code,charCode,...mods,preventDefault(){},stopImmediatePropagation(){}});},scope:teScope,state(){return {active:teContext!=null,focus:stage.focus,oldFocus,zone:teZone,children:root.children.length};}};
}
function test(name,fn){fn();passed++;console.log('PASS '+name);}
test('opening Enter release cannot commit; later complete press commits on frame',()=>{const d=driver();assert.ok(d.open('Original'));d.key(13,'up');d.frame();assert.ok(d.state().active);d.set('Updated');d.press(13);assert.deepEqual(d.result,[]);d.frame();assert.deepEqual(d.result,['Updated']);assert.equal(d.state().children,0);assert.equal(d.state().focus,d.state().oldFocus);});
test('typing reserved map letters is owned only while editor is open',()=>{const d=driver();assert.equal(d.key(78,'down'),false);d.open();for(const key of [67,70,78,80,88,89,188,190]){assert.equal(d.key(key,'down'),true);assert.equal(d.key(key,'up'),true);}d.close();assert.equal(d.key(78,'down'),false);assert.equal(d.listeners.size,0);});
test('cancel keeps previous draft and clears listeners',()=>{const d=driver();d.open('Old');d.set('New');d.press(27);d.frame();assert.deepEqual(d.result,[]);assert.equal(d.state().active,false);assert.equal(d.listeners.size,0);});
test('context change drops queued accept before callback',()=>{const d=driver();d.open();d.set('New');d.press(13);d.stale();d.frame();assert.deepEqual(d.result,[]);assert.equal(d.state().active,false);});
test('modal cannot open for stale context or over-limit existing value',()=>{const d=driver();assert.equal(d.open('x'.repeat(97)),false);d.stale();assert.equal(d.open(),false);assert.equal(d.state().children,0);});
test('whole Unicode insertion is accepted and over-limit insertion rejected without truncation',()=>{const d=driver();d.open('日本');assert.equal(d.text('語',2,2),false);assert.equal(d.text('x'.repeat(95),2,2),true);assert.equal(d.text('x'.repeat(96),0,2),false);d.set('日本語');d.press(13);d.frame();assert.deepEqual(d.result,['日本語']);});
test('single-line paste rejects line breaks, note permits them',()=>{const a=driver();a.open();assert.equal(a.text('a\nb'),true);const b=driver();b.open('',true,2048);assert.equal(b.text('a\nb'),false);});
test('note Enter leaves editor open; Tab then Enter accepts full note',()=>{const d=driver();d.open('',true,2048);d.set('Line one');d.field().setSelection(8,8);d.press(13);d.set(d.field().text+'Line two');d.frame();assert.ok(d.state().active);d.press(9);assert.equal(d.state().zone,1);d.press(13);d.frame();assert.deepEqual(d.result,['Line one\nLine two']);});
test('opening Enter holds cannot fill a note and new Enter inserts exactly once',()=>{const d=driver();d.open('',true,2048);for(let i=0;i<2200;i++)d.key(13,'hold');assert.equal(d.field().text,'');d.key(13,'up');d.key(65,'hold');assert.equal(d.field().text,'');d.press(65);d.key(13,'down');for(let i=0;i<20;i++)d.key(13,'hold');d.key(13,'down');d.key(13,'up');d.press(66);assert.equal(d.field().text,'a\nb');assert.equal(d.traces.filter(t=>t.includes('inherited_hold_ignored')).length,1);});
test('owned character holds repeat while stale holds after release do not',()=>{const d=driver();d.open();d.key(65,'down');d.key(65,'hold');d.key(65,'hold');d.key(65,'up');d.key(65,'hold');assert.equal(d.field().text,'aaa');});
test('rejection diagnostics are bounded and contain counts only',()=>{const d=driver();d.open('x'.repeat(96));for(let i=0;i<20;i++)d.press(65);assert.equal(d.traces.filter(t=>t.includes('length_or_line_rejected')).length,3);assert.ok(d.traces.every(t=>!t.includes('x'.repeat(96))));});
test('Tab to Cancel discards text, third Tab returns to editor',()=>{const d=driver();d.open();d.press(9);d.press(9);d.press(13);d.frame();assert.deepEqual(d.result,[]);const e=driver();e.open();e.press(9);e.press(9);e.press(9);assert.equal(e.state().zone,0);});
test('programmatic excessive change cannot be accepted',()=>{const d=driver();d.open();d.set('x'.repeat(97));d.finish(true);d.frame();assert.deepEqual(d.result,[]);assert.ok(d.state().active);});
test('unload discards input and focus/listeners are released',()=>{const d=driver();d.open();d.removed();assert.equal(d.state().active,false);assert.equal(d.listeners.size,0);assert.equal(d.state().children,0);});
test('diagnostics contain event and limits, never typed text',()=>{const d=driver();d.open();d.set('Private note');d.press(13);d.frame();assert.ok(d.traces.every(x=>!x.includes('Private note')));});
test('actual native key translation inserts reserved letters without dispatching menu input',()=>{const d=driver();d.open();for(const k of [70,78,71])d.press(k,{shiftKey:true});d.press(32);for(const k of [84,69,83,84])d.press(k);assert.equal(d.field().text,'FNG test');d.press(13);d.frame();assert.deepEqual(d.result,['FNG test']);assert.equal(d.delegate.modalInputHandler,null);assert.deepEqual(d.events.filter(e=>e.name==='OnPlannerTextScope').map(e=>e.args[1]),[true,false]);});
test('raw native characters preserve non-ASCII and clipboard keeps literal text',()=>{const d=driver();d.open();d.raw(65,261);assert.equal(d.field().text,'ą');d.press(86,{ctrlKey:true});assert.equal(d.field().text,'ą日本語 < & %C10');d.press(65,{ctrlKey:true});d.press(66);assert.equal(d.field().text,'b');});
test('deletion respects selected text and Unicode surrogate pairs',()=>{const d=driver();d.open('a😀b');d.field().setSelection(3,3);d.press(8);assert.equal(d.field().text,'ab');d.field().setSelection(0,2);d.press(46);assert.equal(d.field().text,'');});
test('stale native scope ack cannot activate current editor',()=>{const d=driver();d.open();d.scope({token:99,active:false});assert.ok(d.state().active);d.close();assert.equal(d.delegate.modalInputHandler,null);});
test('opening key release reaches native pressed-key bookkeeping without accepting',()=>{const d=driver();d.open();let stopped=false,prevented=false;const rawUp=d.listeners.get('keyup:true');assert.ok(rawUp);rawUp({type:'keyup',keyCode:13,charCode:0,preventDefault(){prevented=true;},stopImmediatePropagation(){stopped=true;}});assert.equal(stopped,false,'InputDelegate must receive release to clear KEY_PRESSED');assert.equal(prevented,true);d.key(13,'up');d.frame();assert.ok(d.state().active);d.press(13);d.frame();assert.deepEqual(d.result,['']);});
test('repeated fields share one native binding and use fresh scope tokens',()=>{const d=driver();for(let i=0;i<4;i++){assert.ok(d.open());d.press(27);d.frame();}assert.equal(d.events.filter(e=>e.type==='register').length,1);assert.deepEqual(d.events.filter(e=>e.name==='OnPlannerTextScope' && e.args[1]).map(e=>e.args[0]),[1,2,3,4]);});
console.log(passed+' actual text-editor controller cases passed; native text input not simulated');
'''
r=subprocess.run(['node','-e',pre+source+tail],capture_output=True,text=True)
print(r.stdout,end='');print(r.stderr,end='')
if r.returncode:raise SystemExit(r.returncode)
guarded='if(teContext.ready && teZone==0 && (down || (hold && teHeld[key]===true)) && (code!=KeyCode.ENTER || fresh))teEditKey(event.details);'
assert source.count(guarded)==1
old_behavior=source.replace(guarded,'if(teContext.ready && teZone==0 && !up)teEditKey(event.details);')
mutation_probe=r"""
const d=driver();d.open('',true,2048);
for(let i=0;i<2200;i++)d.key(13,'hold');
assert.equal(d.field().text,'','inherited Enter must not fill a new note');
"""
mutation=subprocess.run(['node','-e',pre+old_behavior+tail[:tail.index('function test(')]+mutation_probe],capture_output=True,text=True)
assert mutation.returncode!=0 and 'inherited Enter must not fill a new note' in mutation.stderr, mutation.stderr
print('PASS previous inherited-HOLD behavior rejected by regression')

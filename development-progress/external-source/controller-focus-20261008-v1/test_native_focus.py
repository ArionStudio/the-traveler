#!/usr/bin/env python3
"""Private behavioral probe: execute actual native AS3 methods under syntax-only JS lowering.
No native renderer, focus geometry, registered menu, or physical controller proof.
"""
from pathlib import Path
import re, json, subprocess, hashlib
ROOT = Path('/tmp/witcher-feasibility-current/redkit/r4data/gameplay/gui_new/actionscript')
FOCUS = ROOT/'scaleform/clik/managers/FocusHandler.as'
BUTTON = ROOT/'scaleform/clik/controls/Button.as'
WS = Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts/game/gui/menus/commonMenu.ws')

def body(path, name):
    text = path.read_text()
    found = re.search(r'function\s+' + name + r'\s*\(', text)
    start = text.index('{', found.end())
    level = 1; i = start+1
    # Remove comments before brace matching; these methods have no braces in string literals.
    clean = re.sub(r'/\*.*?\*/|//[^\n]*', '', text[start+1:], flags=re.S)
    for i, c in enumerate(clean):
        if c == '{': level += 1
        elif c == '}':
            level -= 1
            if level == 0: return clean[:i]
    raise ValueError('Unterminated method')

def lower(b):
    b = re.sub(r'\bvar\s+(\w+)\s*:\s*\w+', r'var \1', b)
    b = re.sub(r'(\w+(?:\.\w+\(\))?)\s+as\s+(\w+)', r'cast(\1,\2)', b)
    b = re.sub(r'(\w+)\s+is\s+(\w+)', r'\1 instanceof \2', b)
    return b

JS = r'''
const assert = require('assert'); let checks=0;
function ok(c,label){assert(c,label);checks++;}
class Sprite {constructor(){this.tabEnabled=true;this.focused=0;this.parent=null;}dispatchEvent(e){return true;}}
const InteractiveObject=Sprite;
class UIComponent extends Sprite {constructor(){super();this.focusable=true;this.focusTarget=null;}}
class TextField extends Sprite {}
class InputEvent {constructor(details){this.details=details;this.handled=false;}clone(){return new InputEvent({...this.details});}isDefaultPrevented(){return !!this.prevented;}}
class FocusHandlerEvent {constructor(...args){this.args=args;}} FocusHandlerEvent.FOCUS_OUT='out';FocusHandlerEvent.FOCUS_IN='in';
const cast=(v,t)=>v instanceof t?v:null;
const CLIK={disableNullFocusMoves:false},Extensions={isScaleform:false,numControllers:1},Event={ENTER_FRAME:'frame'};
const NavigationCode={ENTER:'enter',LEFT:'left',RIGHT:'right',UP:'up',DOWN:'down'},InputValue={KEY_UP:'up',KEY_DOWN:'down',KEY_HOLD:'hold'},FocusMode={DEFAULT:'default',HORIZONTAL:'horizontal',VERTICAL:'vertical',LOOP:'loop'};
let finds=0, next=null;
const FocusManager={getControllerFocusGroup:()=>0,findFocus:()=>{finds++;return next;},getControllerMaskByFocusGroup:()=>1};
function manager(){return {current:null,system:null,preventStageFocusChanges:false,_stage:new Sprite(),
 getActualFocusDisplayObject(){return this.system;},getCurrentFocusDisplayObject(){return this.current;},getSystemFocus(){return this.system;},
 setCurrentFocusDisplayObject(i,v){this.current=v;},setSystemFocus(v){this.system=v;},handleTextFieldInput(){return false;},clearFocusPrevention(){},
 setFocus:SET_FOCUS,handleInput:HANDLE_INPUT};}
Sprite.prototype.addEventListener=function(){};
function ev(nav,value='down'){return new InputEvent({navEquivalent:nav,value,controllerIndex:0,code:999});}
const m=manager(), hint=new UIComponent();hint.focusable=false;
m.setFocus(hint);ok(m.current===null,'native nonfocusable hint rejects focus');
const plain=new Sprite();m.setFocus(plain);ok(m.current===plain,'generic display object can be explicitly focused');
m.setFocus(null);m.handleInput(ev('down'));ok(finds===0,'no focus does not bootstrap navigation');
ok(m.current===null,'lost focus stays lost');
m.system=new Sprite();m.handleInput(ev('down'));ok(finds===0,'non-UI system object does not bootstrap CLIK navigation');
m.system=null;const button=new UIComponent();m.setFocus(button);ok(m.current===button&&button.focused===1,'explicit UI button acquires native focus');
next=new UIComponent();m.handleInput(ev('down'));ok(finds===1&&m.current===next,'navigation works after explicit focus');
const count=finds;m.handleInput(ev('down','up'));ok(finds===count,'key release does not change focus');
next.dispatchEvent=function(e){e.handled=true;return true;};m.handleInput(ev('down'));ok(finds===count,'consumed native navigation never reaches default findFocus');
next.dispatchEvent=function(){return false;};m.handleInput(ev('down'));ok(finds===count,'prevented native event never changes focus');
const alias=new UIComponent(),target=new UIComponent();alias.focusTarget=target;m.setFocus(alias);ok(m.current===target,'focusTarget resolves to registered target');
target.focusable=false;m.setFocus(alias);ok(m.current===null,'nonfocusable target cannot gain focus via proxy');
const owner={_pressedByKeyboard:false,presses:0,releases:0,handlePress(){this.presses++;this._pressedByKeyboard=true;},handleRelease(){this.releases++;this._pressedByKeyboard=false;},handleInput:BUTTON_INPUT};
let e=ev('enter');owner.handleInput(e);ok(e.handled&&owner.presses===1,'native focused Enter/A equivalent presses button');
e=ev('enter','up');owner.handleInput(e);ok(e.handled&&owner.releases===1,'native release completes activation');
e=ev('enter','up');owner.handleInput(e);ok(!e.handled&&owner.releases===1,'release without press cannot activate');
e=ev('right');owner.handleInput(e);ok(!e.handled&&owner.presses===1,'direction alone cannot activate button');
e=ev('R1');owner.handleInput(e);ok(!e.handled,'native shoulder shortcut is not a button activation');
e=ev('enter');e.prevented=true;owner.handleInput(e);ok(!e.handled&&owner.presses===1,'prevented Enter cannot activate');
for(const state of ['GlobalMap','FastTravel','Objectives'])ok(HAX(state)===state,'known native map state supported');
ok(HAX('TravelerPlanner')==='','unknown Planner state cannot use native state routing unchanged');
console.log(JSON.stringify({checks,sourceExecution:true,nativeRuntime:false}));
'''

def fn(args,b): return 'function('+args+'){with(this){'+lower(b)+'}}'
program = JS.replace('SET_FOCUS',fn('focus,focusGroupIdx=0,mouseChange=false',body(FOCUS,'setFocus'))).replace('HANDLE_INPUT',fn('event',body(FOCUS,'handleInput'))).replace('BUTTON_INPUT',fn('event',body(BUTTON,'handleInput'))).replace('HAX','hax')
program = 'function hax(stateName){'+body(WS,'HaxGetPanelStateName')+'}\n'+program
if __name__=='__main__':
    result=subprocess.run(['node','-e',program],capture_output=True,text=True)
    if result.returncode: raise SystemExit(result.stderr)
    mutants = [
        ('nonfocusable hint accepted', 'if ( focusComponent.focusable == false)', 'if ( false)'),
        ('lost focus bootstraps map navigation', 'if (focusedElement == null) { return; }', 'if (focusedElement == null) { focusedElement = _stage; }'),
        ('native consumed input reaches focus traversal', 'if (!ok || newEvent.handled) { return; }', 'if (false) { return; }'),
        ('prevented input activates button', 'if (event.isDefaultPrevented()) { return; }', 'if (false) { return; }'),
    ]
    for label, before, after in mutants:
        if before not in program: raise AssertionError('Mutation seam missing: '+label)
        mutant=subprocess.run(['node','-e',program.replace(before,after,1)],capture_output=True,text=True)
        if mutant.returncode == 0: raise AssertionError('Surviving mutation: '+label)
    print(result.stdout.strip()+'; '+str(len(mutants))+' mutation controls rejected')
    Path(__file__).with_name('source-execution.json').write_text(json.dumps({'result':json.loads(result.stdout),'mutationControlsRejected':len(mutants),'sources':[{ 'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [FOCUS,BUTTON,WS]],'lowering':'comments/type annotations removed; AS casts preserve instanceof semantics; dispatch/focus lookup/display geometry mocked; actual source method bodies unchanged'},indent=2)+'\n')

#!/usr/bin/env python3
"""Exercise the actual authored pane and emitted WS through mocked native clips."""
from pathlib import Path
import importlib.util, json, re, subprocess, tempfile

ROOT = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P = load('authored_pages', ROOT / 'test-authored-catalogue-pages.py')
G = load('journal_glue', ROOT / 'test-journal-browser-glue.py')


def lower(source):
    source = G.as_js(source)
    source = re.sub(r':\s*(MovieClip|Sprite|InputEvent|InputDetails)(?=[\s,)=;{])', '', source)
    source = re.sub(r'(\w+(?:\[\w+\])?)\s+as\s+MovieClip', r'\1', source)
    return source


BOUNDARIES = r'''
let ticks=1000,hold=false,live=true,wjOwner='owner',wjGeneration=1,nonce=0,emitted=[],heldResponse=null;
let wpOpen=true,wpDetails=false,rsActive=false,coActive=false,cpView=null,scView=null,piPreview=null,wmMove=null,wmDiscardConfirm=false,wmPendingCommand=null,wmQueued=null;
let wjDetailWanted=false,wjWantFocus=false,wjRenderWanted=false,m_loadingState=false;
const LAYER_HUB='hub';let layer=LAYER_HUB;
function wjUsable(){return wpOpen&&live&&layer===LAYER_HUB&&!m_loadingState;}
function wjCancelDetail(){}function cfReset(){}
const getTimer=()=>ticks,IsLayer=x=>x===layer;
function wjNextNonce(){return ++nonce;}
function wjInteger(x,min){return typeof x==='number'&&Number.isFinite(x)&&Number.isInteger(x)&&x>=min&&x<=2147483647;}
const Event={ENTER_FRAME:'frame'},MouseEvent={CLICK:'click'};
function Sprite(){this.children=[];this.visible=true;this.x=0;this.y=0;this.scaleX=this.scaleY=1;}
Sprite.prototype.addChild=function(c){this.children.push(c);c.parent=this;return c;};
function clip(){const c=new Sprite();c.mcBackground={height:36};c.mcSelection={visible:false};c.tfObjective={visible:true,textWidth:120};c.validateNow=()=>{};c.addEventListener=()=>{};return c;}
let wpPanel=clip(),wmActions=clip();wpPanel.x=1100;wpPanel.y=120;wmActions.y=500;
let root=new Sprite();function addChild(c){return root.addChild(c);}
const wpMakeRow=clip;
let language='EN';function wpText(k){return language+':'+k;}
const wmEscape=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function wmSubstitute(k,a,b,c){return language+':'+k+':'+a+'-'+b+'/'+c;}
function wpSetText(c,text,selected,body,width,size,color,max){c.text=text;c.mcSelection.visible=selected;c.mcBackground.height=Math.min(max||108,36+Math.ceil(text.length/45)*20);}
function ndMakeAction(parent,key){const c=clip();c.key=key;parent.addChild(c);return c;}
function ndSetAction(c,key){c.key=key;c.label=wpText(key);c.ndActionWidth=Math.min(388,Math.max(88,c.label.length*8+36));}
function ndLayoutActions(buttons,row){let x=16,y=18;for(const c of buttons){if(!c.visible)continue;if(x>16&&x+c.ndActionWidth>404){x=16;y+=34;}c.x=x;c.y=y;x+=c.ndActionWidth+12;}row.mcBackground.height=y+18;}
const int=x=>x|0,StringNative=String;
function GameEvent(type,name,args){this.type=type;this.name=name;this.args=args;}GameEvent.REGISTER='register';GameEvent.CALL='call';
function dispatchEvent(event){if(event.type===GameEvent.REGISTER)return;assert.equal(event.type,GameEvent.CALL);assert.equal(event.name,'OnPlannerRequestAuthoredCatalogue','Pane may only request static metadata');emitted.push(event);OnPlannerRequestAuthoredCatalogue(...event.args);heldResponse=publications.at(-1);if(!hold)acReceive(heldResponse);}
const KeyCode={ESCAPE:27,ENTER:13,LEFT:37,UP:38,RIGHT:39,DOWN:40,PAD_B_CIRCLE:100,PAD_A_CROSS:101,PAD_DIGIT_LEFT:102,PAD_DIGIT_UP:103,PAD_DIGIT_RIGHT:104,PAD_DIGIT_DOWN:105,G:71};
const InputValue={KEY_DOWN:'down',KEY_UP:'up'};
function wmNativeReservedInput(code){return code===71;}
function event(code,value=InputValue.KEY_DOWN){return {details:{code,value},handled:false,stopImmediatePropagation(){this.stopped=true;}};}
function click(target){return {currentTarget:target,stopImmediatePropagation(){this.stopped=true;}};}
'''

TESTS = r'''
let passed=0;
function reset(){acClose();acInit();ticks+=100;live=true;wpOpen=true;wpDetails=rsActive=coActive=false;cpView=scView=piPreview=wmMove=wmPendingCommand=wmQueued=null;wmDiscardConfirm=false;wjOwner='owner';wjGeneration=1;hold=false;language='EN';lang='EN';layer=LAYER_HUB;emitted=[];heldResponse=null;root=new Sprite();wpPanel=clip();wmActions=clip();wmActions.y=500;wpPanel.x=1100;wpPanel.y=120;acPanel=null;acEntry=null;acFrame();}
function checkTest(name,fn){reset();fn();passed++;}
function ready(){acOpen();acFrame();assert.equal(acCurrent(),true);assert.equal(acData.length,16);assert.equal(acTotal,452);assert.equal(acPending,null);assert.equal(wpPanel.visible,false);}
function press(code){const a=event(code);assert.equal(acHandleInput(a),true);assert.equal(a.handled,true);const b=event(code,InputValue.KEY_UP);assert.equal(acHandleInput(b),true);acFrame();}
checkTest('actual WS quest page reaches separate clips without mutating native itinerary',()=>{ready();assert.equal(emitted.length,1);assert.equal(acPanel.visible,true);assert.equal(acData[0].title,'EN:'+expected.records[0].native.titleStringId);assert.equal(acData[0].key,expected.records[0].key);assert.ok(!Object.hasOwn(acData[0],'nativeQuestId'));assert.equal(acHeader.text,'EN:authoredCatalogue');});
checkTest('open quest back restores exact quest offset and row',()=>{ready();acActivate('next');acFrame();acIndex=3;acOpenQuest();acFrame();assert.equal(acQuest,expected.records[19].key);assert.equal(acData.length,expected.records[19].checkpoints.length);acBack();acFrame();assert.equal(acQuest,'');assert.equal(acOffset,16);assert.equal(acIndex,3);});
checkTest('native standard keyboard and controller input support both rows and actions',()=>{for(const keys of [[KeyCode.DOWN,KeyCode.RIGHT,KeyCode.ENTER,KeyCode.LEFT,KeyCode.ESCAPE],[KeyCode.PAD_DIGIT_DOWN,KeyCode.PAD_DIGIT_RIGHT,KeyCode.PAD_A_CROSS,KeyCode.PAD_DIGIT_LEFT,KeyCode.PAD_B_CIRCLE]]){reset();ready();press(keys[0]);assert.equal(acIndex,1);press(keys[1]);assert.equal(acFocus,0);press(keys[2]);assert.equal(acOffset,16);press(keys[3]);assert.equal(acFocus,-1);press(keys[4]);assert.equal(acActive,false);assert.equal(acPanel.visible,false);assert.equal(wpPanel.visible,true);}});
checkTest('repeated key-down never repeats a page request and release is consumed after close',()=>{ready();acFocus=0;const n=emitted.length;acHandleInput(event(KeyCode.ENTER));acFrame();acHandleInput(event(KeyCode.ENTER));acFrame();assert.equal(emitted.length,n+1);acClose();assert.equal(acHandleInput(event(KeyCode.ENTER,InputValue.KEY_UP)),true);});
checkTest('mouse row selection and page actions use actual visible keys',()=>{ready();acClick(click(acRows[2]));assert.equal(acIndex,2);acDraw();const next=acButtons.find(b=>b.acKey==='next');acClick(click(next));acFrame();assert.equal(acOffset,16);assert.equal(acIndex,0);});
checkTest('late callback cannot repopulate closed or newly reopened pane',()=>{hold=true;acOpen();acFrame();const old=heldResponse;acClose();acReceive(old);assert.equal(acActive,false);hold=false;acOpen();acFrame();const fresh=acData.map(r=>r.key);acReceive(old);assert.deepEqual(acData.map(r=>r.key),fresh);});
checkTest('owner generation layer and load changes cancel stale pane before input or receipt',()=>{for(const change of [()=>wjOwner='other',()=>wjGeneration++,()=>layer='universe',()=>m_loadingState=true]){reset();ready();const old=heldResponse;change();acFrame();assert.equal(acActive,false);acReceive(old);assert.deepEqual(acData,[]);m_loadingState=false;}});
checkTest('callbacks with wrong correlation leave the active pending request intact',()=>{hold=true;acOpen();acFrame();const pending=acPending;for(const patch of [{requestId:pending.token+1},{context:'foreign'},{requestId:String(pending.token)}]){acReceive({...heldResponse,...patch});assert.equal(acPending,pending);}acReceive(heldResponse);assert.equal(acPending,null);assert.equal(acData.length,16);});
checkTest('matching malformed native pages fail atomically without partial rows',()=>{for(const patch of [{total:453},{rows:heldResponse?.rows}, {success:'true'},{scope:'activated_quests_revealed_objectives'},{hasMore:false},{rows:[{key:'fake'}]}]){reset();hold=true;acOpen();acFrame();const data=structuredClone(heldResponse);if(patch.rows===undefined)patch.rows=data.rows.slice(0,15);acReceive({...data,...patch});assert.equal(acError,true);assert.deepEqual(acData,[]);assert.equal(acTotal,0);}});
checkTest('unknown availability and blocked routing are checked on every row',()=>{for(const patch of [{progress:'completed'},{availability:'active'},{routeEligible:true},{runtimeBindingAvailable:true},{titleAvailable:'true'},{titleStringId:'1'}]){reset();hold=true;acOpen();acFrame();const data=structuredClone(heldResponse);Object.assign(data.rows[0],patch);acReceive(data);assert.equal(acError,true);assert.deepEqual(acData,[]);}});
checkTest('language switch cancels stale title page and native localization is reread',()=>{ready();const old=heldResponse;language='JP';lang='JP';hold=true;acFrame();assert.deepEqual(acData,[]);acReceive(old);assert.notEqual(acPending,null);acReceive(heldResponse);assert.ok(acData[0].title.startsWith('JP:'));acDraw();assert.equal(acHeader.text,'JP:authoredCatalogue');});
checkTest('timeout exposes explicit retry with new correlation and no automatic repeat',()=>{hold=true;acOpen();acFrame();const old=heldResponse,n=emitted.length;ticks+=8001;acFrame();acFrame();assert.equal(acError,true);assert.equal(emitted.length,n);assert.ok(acVisibleActions().includes('retry'));acActivate('retry');hold=false;acFrame();assert.equal(acError,false);assert.notEqual(heldResponse.requestId,old.requestId);});
checkTest('existing exclusive panes and mutations prevent opening catalogue',()=>{for(const change of [()=>wpDetails=true,()=>rsActive=true,()=>coActive=true,()=>cpView={},()=>piPreview={},()=>scView={},()=>wmMove={},()=>wmPendingCommand={},()=>wmQueued={}]){reset();change();acOpen();assert.equal(acActive,false);assert.equal(emitted.length,0);}});
checkTest('reserved native input remains available and zero rows cannot open an objective',()=>{ready();assert.equal(acHandleInput(event(KeyCode.G)),false);acQuest=expected.records.find(q=>q.checkpoints.length===0)?.key??expected.records[0].key;acData=[];acOpenQuest();assert.equal(acPending,null);});
checkTest('pane clips stay below info and visible buttons wrap without overlap',()=>{ready();acIndex=15;acDraw();let bottom=acInfo.y+acInfo.mcBackground.height;for(const r of acRows){if(!r.visible)continue;assert.ok(r.y>=bottom);bottom=r.y+r.mcBackground.height;}assert.ok(acActionsRow.y>=bottom);assert.ok(acPanel.y+acActionsRow.y+acActionsRow.mcBackground.height<=1000);const bs=acButtons.filter(b=>b.visible);for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++)assert.ok(bs[i].y!==bs[j].y || bs[i].x+bs[i].ndActionWidth<=bs[j].x || bs[j].x+bs[j].ndActionWidth<=bs[i].x);});
console.log(JSON.stringify({checks:passed,actualWSRoundTrip:true,nativeClipsMocked:true,engineRenderingVerified:false}));
'''


def run(fragment):
    js = P.PREAMBLE.replace('INDEX', json.dumps(P.INDEX, ensure_ascii=False)) + P.transpile(P.SOURCE.read_text(encoding='utf-8-sig'))
    js += BOUNDARIES + lower(fragment) + TESTS
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'ui.cjs'
        path.write_text(js)
        return subprocess.run(['node', str(path)], capture_output=True, text=True)


if __name__ == '__main__':
    source = (ROOT / 'source/PlannerAuthoredCatalogue.as.inc').read_text()
    result = run(source)
    print(result.stdout, end='')
    if result.returncode:
        print(result.stderr)
        raise SystemExit(result.returncode)
    for name, old, new in [
        ('foreign response', 'data.requestId!==intent.token || data.context!==intent.context', 'false'),
        ('stale owner', 'wjOwner===acOwner && wjGeneration===acGeneration', 'true'),
        ('inferred routing', 'row.routeEligible!==false', 'false'),
        ('held input', 'if(acHeld[key]===true)', 'if(false)'),
    ]:
        assert old in source
        if run(source.replace(old, new)).returncode == 0:
            raise AssertionError('Mutation survived: ' + name)
    print('Rejected 4 callback/input mutations.')

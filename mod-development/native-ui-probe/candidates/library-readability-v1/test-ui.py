#!/usr/bin/env python3
"""Actual composed Library display handlers with explicit Flash boundaries."""
import argparse,importlib.util,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
s=importlib.util.spec_from_file_location('readability_compose',HERE/'compose.py');C=importlib.util.module_from_spec(s);s.loader.exec_module(C)
BASE=Path('/tmp/witcher-audit/run-preferences-copy60-20261009-v6/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as')
def lower(text):
    text=re.sub(r'\bprivate\s+','',text)
    text=re.sub(r':\s*(?:Boolean|Number|int|String|Object|Array|void|Sprite|TextField|TextFormat|MouseEvent)(?=[\s,)=;{])','',text)
    return re.sub(r'\s+as\s+TextField','',text)
PRE=r'''
const assert=require('node:assert/strict');let passed=0,failed=0;
function test(n,f){reset();try{f();passed++;console.log('PASS',n);}catch(e){failed++;console.error('FAIL',n,e.stack);}}
const MouseEvent={MOUSE_WHEEL:'wheel'};function DataProvider(rows){return rows;}const int=Math.trunc;
function TextFormat(font,size,color){this.font=font;this.size=size;this.color=color;}
let measurements=0,children=[],topHook=null,closeHook=null,localizationHook=null;
function TextField(){this.defaultTextFormat=null;this.scrollV=1;this.maxScrollV=30;this.embedFonts=false;this.addEventListener=()=>{};this._text='';}
Object.defineProperties(TextField.prototype,{text:{get(){return this._text},set(v){this._text=v}},textWidth:{get(){measurements++;return Array.from(this._text).reduce((n,c)=>n+(c.codePointAt(0)>127?20:8),0)}}});
function Sprite(){this.parent=null;this.graphics={beginFill(){},drawRect(){},endFill(){},lineStyle(){}};this.addChild=function(c){c.parent=this};}
const CommonUtils={toUpperCaseSafe:t=>t.toUpperCase(),getLocalization:k=>{if(localizationHook)localizationHook(k);return k.replace('the_traveler_library_readability_','');}};
let lbSerial,lbRead,lbHead,lbActive,lbPending,lbEntry,visible,teContext,previousContainers,menuListModule,events,lbCancels,lbDraft,lbDetailView;
function lbGroupTargets(){return [];}
function lbText(k){return k;}function lbPlain(t){return t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function mgNode(id,label,children=null){return {id,label,listTitle:label,subElements:children==null?[]:children};}
function lbTop(){if(topHook)topHook();return previousContainers.at(-1)||null;}
function storeCurrentMenuState(data){previousContainers.push(data);}
function setListData(rows){menuListModule.mcList.dataProvider=rows;}
function handleNavigateBack(){previousContainers.pop();return true;}
function addChild(c){children.push(c);c.parent={removeChild(panel){children=children.filter(x=>x!==panel);panel.parent=null;if(closeHook)closeHook();}};}
function reset(){measurements=0;children=[];topHook=closeHook=localizationHook=null;lbSerial=7;lbRead=6;lbHead='1:1:3:2';lbActive=visible=true;lbPending=teContext=null;lbDraft=lbDetailView=null;lbEntry={travelerLibrary:true};previousContainers=[lbEntry];events=[];lbCancels=[];lhPanel=lhField=lhView=null;lhBody='';menuListModule={mcList:{dataProvider:[],getRenderers(){return [{textField:{width:160,defaultTextFormat:new TextFormat('$NormalFont',24,0),embedFonts:true}}]}}};}
'''
CASES=r'''
test('known long paragraphs get short About labels with exact full plain text retained',()=>{const body='Names group saves. Choices and ancestry are not inferred.';const n=lbNode('grouping',body);assert.equal(n.label,'about_groups');assert.equal(n.libraryFullLabel,body);assert.equal(n.libraryAction,'help');});
test('long save/group label fits observed renderer metrics with a complete accessible child',()=>{const text='A very long run name with a date 2026-10-09';const children=[];const n=lbNode('run',text,children);const meter=new TextField();meter.text=n.label;assert.ok(meter.textWidth<=152);assert.ok(n.label.endsWith('…'));assert.equal(children[0].libraryFullLabel,text);assert.equal(children[0].libraryAction,'help');assert.equal(n.libraryFullLabel,text);});
test('Unicode clipping keeps complete surrogate pairs and bounded binary search',()=>{const raw='😀'.repeat(2000);const fitted=lhFit(raw);assert.ok(fitted.length<raw.length);assert.ok(!/[\uD800-\uDBFF]…$/.test(fitted));assert.ok(measurements<=14);});
test('actual details retains native save display/date and whole fields without duplicate helper',()=>{lbDraft={title:'A full saved title',displayName:'Novigrad / 2026-10-09 18:32',runName:'R'.repeat(120),branchName:'B',note:'<note>\nline two',groupAction:'preserve',originalRunId:'',filename:'save',metadataMismatch:false};lbDetailView=lbEntry;lbDetail();const rows=menuListModule.mcList.dataProvider;assert.equal(rows[0].libraryFullLabel,lbDraft.title+'\n'+lbDraft.displayName);const run=rows.find(x=>x.id==='library.field.runName');assert.equal(run.subElements.filter(x=>x.libraryAction==='help').length,1);assert.equal(run.subElements[0].libraryFullLabel,'runName: '+lbDraft.runName);assert.equal(run.subElements.find(x=>x.libraryAction==='text').libraryField,'runName');});
test('long ASCII row width uses logarithmic bounded measurements',()=>{lhFit('A'.repeat(4096));assert.ok(measurements<=14);});
test('actual Library selection opens read-only wrapped panel through existing menu navigation',()=>{const n=lbNode('plan.scope','Copies order, settings and deferrals only.');n.inert=true;assert.equal(lbSelect(n),true);assert.equal(lbTop(),n);lhFrame();assert.equal(lhField.text,n.libraryFullLabel);assert.equal(lhField.wordWrap,true);assert.equal(lhField.multiline,true);assert.equal(lhField.type,'dynamic');assert.equal(teContext,null);assert.equal(events.length,0);assert.equal(children.length,1);lbSelect(menuListModule.mcList.dataProvider.find(x=>x.libraryAction==='help_back'));assert.equal(lbTop(),lbEntry);assert.equal(children.length,0);});
test('both scroll rows use existing selection while pointer wheel changes only text scroll',()=>{const n=lhHelp('note','Full text','line\n'.repeat(100));lbSelect(n);lhFrame();const row=menuListModule.mcList.dataProvider.find(x=>x.libraryScroll===1);lbSelect(row);assert.equal(lhField.scrollV,4);lhWheel({delta:1,stopImmediatePropagation(){}});assert.equal(lhField.scrollV,1);assert.equal(lbRead,6);assert.equal(lbHead,'1:1:3:2');assert.equal(events.length,0);});
test('old rendered help cannot open after a changed registry/read',()=>{const n=lhHelp('old','Full','Body');lbRead++;assert.equal(lbSelect(n),true);assert.equal(lhView,null);assert.equal(previousContainers.length,1);assert.equal(children.length,0);});
test('direct stale help rejects its original read/head',()=>{const n=lhHelp('old','Full','Body');lbRead++;assert.equal(lhOpen(n),false);assert.equal(lhView,null);});
test('getter queues newer read before opening, preserving pending without a panel',()=>{const n=lhHelp('new','Full','Body');Object.defineProperty(n,'libraryFullLabel',{get(){lbSerial++;lbPending={kind:'read',token:lbSerial};return 'Body';}});assert.equal(lhOpen(n),false);assert.equal(lbPending.token,8);assert.equal(lhView,null);assert.equal(children.length,0);assert.equal(previousContainers.length,1);});
test('localization getter queues newer read before action rows publish',()=>{const n=lhHelp('new','Full','Body');const prior=menuListModule.mcList.dataProvider;localizationHook=()=>{localizationHook=null;lbSerial++;lbPending={kind:'read',token:lbSerial};};assert.equal(lhOpen(n),false);assert.equal(lbPending.token,8);assert.equal(menuListModule.mcList.dataProvider,prior);});
test('old-panel removal callback opens newer same-scope help without outer overwrite',()=>{const prior=lhHelp('prior','Prior','Prior');lhOpen(prior);lhFrame();const outer=lhHelp('outer','Outer','Outer'),newer=lhHelp('newer','Newer','Newer');closeHook=()=>{closeHook=null;assert.equal(lhOpen(newer),true);};assert.equal(lhOpen(outer),false);assert.equal(lhView,newer);assert.equal(lbTop(),newer);assert.equal(lhBody,'Newer');});
test('Back removal callback cannot pop newer same-scope help',()=>{const prior=lhHelp('prior','Prior','Prior');lhOpen(prior);lhFrame();const back=menuListModule.mcList.dataProvider.find(x=>x.libraryAction==='help_back'),newer=lhHelp('newer','Newer','Newer');closeHook=()=>{closeHook=null;assert.equal(lhOpen(newer),true);};lbSelect(back);assert.equal(lhView,newer);assert.equal(lbTop(),newer);});
test('old same-read action rows cannot close or scroll another About panel',()=>{const prior=lhHelp('prior','Prior','Prior');lhOpen(prior);lhFrame();const rows=menuListModule.mcList.dataProvider;const newer=lhHelp('newer','Newer','Newer');lhOpen(newer);lhFrame();lbSelect(rows.find(x=>x.libraryScroll===1));assert.equal(lhField.scrollV,1);lbSelect(rows.find(x=>x.libraryAction==='help_back'));assert.equal(lhView,newer);assert.equal(lbTop(),newer);});
test('last top getter retires help before scroll instead of touching a null field',()=>{const n=lhHelp('note','Full','Body');lhOpen(n);lhFrame();const old=lhField;topHook=()=>{topHook=null;lhClose();};lhScroll(1);assert.equal(old.scrollV,1);assert.equal(children.length,0);});
test('leaving About or hiding menu removes panel without native calls or gameplay focus',()=>{const n=lhHelp('h','Full','Body');lhOpen(n);lhFrame();visible=false;lhFrame();assert.equal(children.length,0);assert.equal(lhView,null);assert.equal(events.length,0);});
test('full text uses TextField.text, preserves angle brackets/newlines and escapes menu labels',()=>{const body='A <b>title</b>\n& notes';const n=lhHelp('full','<full>',body);assert.equal(n.label,'&lt;full&gt;');lhOpen(n);lhFrame();assert.equal(lhField.text,body);assert.equal(lhField.htmlText,undefined);});
if(failed)process.exit(1);console.log(passed+' actual Library display cases');
'''
def run(fragment=None,source_override=None):
    source,changes=C.compose(BASE.read_text());source=source_override or source;methods=C.J.methods(source,r'\w+',None)
    code=PRE+lower(fragment or (HERE/'PlannerLibraryReadability.as.inc').read_text())+lower(methods['lbNode']+methods['lbSelect']+methods['lbDetail'])+CASES
    with tempfile.TemporaryDirectory(prefix='library-readability-')as d:
        p=Path(d)/'test.cjs';p.write_text(code);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mutations',action='store_true');parser.add_argument('--readback',type=Path);args=parser.parse_args()
    if args.readback:
        exported=args.readback.read_text();owned=C.J.methods(exported,r'\w+',None);fragment='var lhPanel,lhField,lhView=null,lhBody="";'+''.join(body for n,body in owned.items()if n.startswith('lh'));r=run(fragment,exported)
    else:r=run()
    print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    source,changes=C.compose(BASE.read_text());before=C.J.methods(BASE.read_text(),r'\w+',None);after=C.J.methods(source,r'\w+',None)
    assert all(after[n]==body for n,body in before.items()if n not in changes)
    assert all(after[n]==before[n]for n in ['handleNavigateBack','lbRequest','lbReceive','rcQueue','rcSelect','lbPlanSelect','lbKeyboard','teInput'])
    assert not re.search(r'\bdispatchEvent|\bSaveGame|\bLoadGame|\.focus\s*=|REGISTER', (HERE/'PlannerLibraryReadability.as.inc').read_text())
    print('PASS renderer/input/native write handlers preserved, no new native/focus calls')
    if args.mutations:
        original=(HERE/'PlannerLibraryReadability.as.inc').read_text()
        for name,old,new in [('stale source','ownRead!==read || ownHead!==head','false'),('close reentry','current!==data || lhView!=null','false'),('back reentry','current!==view || lhView!=null','false'),('row publication','current!==data || lhView!==data || lbSerial!==serial || lbRead!==read || lbHead!==head || !lbActive || lbPending!=null','false'),('wrap','field.multiline=field.wordWrap=true','field.multiline=field.wordWrap=false'),('bound work','Math.ceil((low+high)/2)','low+1'),('scroll retirement','lhView!==view || lhField!==field','false')]:
            assert old in original;out=run(original.replace(old,new));assert out.returncode and 'FAIL'in out.stderr and 'SyntaxError'not in out.stderr,name;print('PASS mutant',name)
if __name__=='__main__':main()

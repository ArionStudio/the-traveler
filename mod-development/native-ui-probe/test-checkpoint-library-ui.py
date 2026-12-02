#!/usr/bin/env python3
"""Actual composed main-menu handlers plus real native library pipeline."""
from pathlib import Path
import importlib.util,re,subprocess,tempfile,argparse
ROOT=Path(__file__).resolve().parent
def module(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=module('library_menu_base',ROOT/'test-management-ui.py');N=module('library_native',ROOT/'test-checkpoint-library.py');C=module('library_compose',ROOT/'compose-checkpoint-library.py')
SOURCE=ROOT/'source/PlannerCheckpointLibrary.as.inc'
BASE=Path('/tmp/witcher-audit/main-menu-management-v3/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as')
PRE=r'''
const assert=require('node:assert/strict');let previousContainers,previousEntries,previousSelections,menuListModule,visible,events,listeners,now,passed=0,rootData,clockHook,publishHook,nativeEnabled;
const InputManager={getInstance(){return {isGamepad(){return true;}};}};let teContext=null;function teClose(){}
const CommonUtils={getLocalization:k=>k},IGMActionType_MenuHolder=2,IGMActionType_Load=4;const ACTION_USE='use',ACTION_CLOSE='close',NavigationCode={GAMEPAD_A:'a',GAMEPAD_B:'b'},KeyCode={E:69},Event={ENTER_FRAME:'frame'};const mcInputFeedbackModule={appendButton(){},removeButton(){}};
let mcOptionListModule=null,mcInputBackground=null,mcSaveSlotListModule=null,mcGameMappingModule=null,mcGammaModule=null,mcKeyBindModule=null,mcInstalledDLCModule=null,mcHelpModule=null,mcUIRescaleModule=null,mcBlackBackground=null,mcSwitchHoldMode=null;
const _panelMode=false,_isMainMenu=true,_platform=0,PlatformType={PLATFORM_SWITCH2:17},ACTION_DOWNLOAD='download',ACTION_X='x',ACTION_SCROLL='scroll';
function SetCloudSaveVisibility(){}function closeMenu(){}
let libraryTraces=[];function trace(line){libraryTraces.push(line);}
const int=Number;function DataProvider(rows){return rows.slice();}function getTimer(){if(clockHook)clockHook();return now;}
function GameEvent(type,name,args){Object.assign(this,{type,name,args});}GameEvent.CALL='call';GameEvent.REGISTER='register';
function dispatchEvent(e){events.push(e);if(nativeEnabled && e.type==='call' && e.name.startsWith('OnPlannerLibrary'))globalThis[e.name](...e.args);}
function addEventListener(t,cb){listeners[t]=cb;}
function setListData(rows,index=0){menuListModule.mcList.dataProvider=rows;menuListModule.mcList.selectedIndex=index;}
function storeCurrentMenuState(data,panel){previousEntries.push(menuListModule.mcList.dataProvider);previousSelections.push(menuListModule.mcList.selectedIndex);previousContainers.push(data);}
function handleNavigateBack(){setListData(previousEntries.pop(),previousSelections.pop());previousContainers.pop();}
function handleEntrySelected(param1){if(lbSelect(param1))return true;if(mgSelect(param1))return true;if(param1.type===IGMActionType_Load)dispatchEvent(new GameEvent(GameEvent.CALL,'OnShowLoadGameMenu',[]));return true;}
function reset(){previousContainers=[];previousEntries=[];previousSelections=[];menuListModule={mcList:{dataProvider:[],selectedIndex:0}};events=[];listeners={};visible=true;now=100;mgSerial=mgRead=0;mgPending=mgEntry=null;mgRows=[];mgActive=false;lbSerial=lbRead=0;lbPending=lbEntry=lbDraft=lbDetailView=lbRender=null;lbHead='';lbRows=[];lbDetached=[];lbCancels=[];lbActive=false;clockHook=publishHook=null;nativeEnabled=false;rootData=[{id:'load',type:4,tag:3},{id:'continue',type:11}];mgEntry=mgNode('home','Planner');previousContainers=[mgEntry];mgActive=true;lbInit();mgHome();}
function open(){handleEntrySelected(lbEntry);lbFrame({});}
function response(rows=null){return {schemaVersion:1,kind:'read',requestId:lbPending.token,success:true,reason:'',applied:false,durabilityVerified:false,byteIdentityVerified:false,historyAvailable:false,head:'1:0:0:0',revision:0,rows:rows||[{index:0,filename:'a.sav',saveType:'manual',slot:-1,displayName:'First',associationAssigned:false,metadataMismatch:false,runName:'',branchName:'',title:'',note:''},{index:1,filename:'b.sav',saveType:'manual',slot:-1,displayName:'Second',associationAssigned:true,metadataMismatch:false,runName:'Run',branchName:'Branch',title:'Checkpoint',note:'日本語 notes'}],detached:[]};}
function ready(){open();lbReceive(response());}
function row(){const unassigned=menuListModule.mcList.dataProvider.find(r=>r.id.endsWith('unassigned'));lbSelect(unassigned);lbSelect(menuListModule.mcList.dataProvider[0]);}
function control(action){return menuListModule.mcList.dataProvider.find(r=>r.libraryAction===action);}
function editField(field){const node=menuListModule.mcList.dataProvider.find(r=>r.id.endsWith('field.'+field));lbSelect(node);lbSelect(control('text'));lbFrame({});}
function textReply(text){const r=lbPending;lbReceive({schemaVersion:1,requestId:r.token,kind:'text',readRequestId:r.read,head:r.head,success:true,reason:'',applied:false,durabilityVerified:false,byteIdentityVerified:false,historyAvailable:false,field:r.field,text});}
function test(name,fn){reset();try{fn();passed++;}catch(e){console.error('FAIL',name);throw e;}}
'''
CASES=r'''
test('native HTML list renderer receives literal escaped labels without changing metadata',()=>{ready();lbRows[1].runName='<Run & name>';lbRows[1].branchName='<b>Branch</b>';lbRows[1].title='<i>Title</i>';lbRows[1].note='A & B <script>';lbHome();const run=menuListModule.mcList.dataProvider.find(r=>r.runName===lbRows[1].runName);assert.equal(run.label,'&lt;Run &amp; name&gt;');lbSelect(run);lbSelect(menuListModule.mcList.dataProvider[0]);assert.equal(menuListModule.mcList.dataProvider[0].label,'&lt;i&gt;Title&lt;/i&gt;');lbSelect(menuListModule.mcList.dataProvider[0]);assert.equal(lbDraft.note,'A & B <script>');const note=menuListModule.mcList.dataProvider.find(r=>r.id.endsWith('field.note'));assert.ok(note.label.includes('A &amp; B &lt;script&gt;'));assert.equal(lbPlain('&lt;'), '&amp;lt;');});
test('bounded UI receipts expose structural stages, never names or notes',()=>{libraryTraces=[];ready();assert.equal(libraryTraces.length,2);for(const line of libraryTraces){assert.ok(line.startsWith('TRAVELER_LIBRARY_UI|stage='));assert.ok(!/a\.sav|First|Branch|notes/.test(line));}});
test('real management home has library row and retained shared settings',()=>{assert.equal(menuListModule.mcList.dataProvider.length,2);assert.equal(menuListModule.mcList.dataProvider[1],lbEntry);assert.equal(lbEntry.travelerLibrary,true);assert.equal(lbEntry.unavailable,undefined);});
test('mouse/controller native row selection queues only later-frame Read',()=>{lbSelect(lbEntry);assert.equal(events.filter(e=>e.type==='call').length,0);lbFrame({});assert.deepEqual(events.at(-1).args,[1]);assert.equal(events.at(-1).name,'OnPlannerLibraryRead');lbFrame({});assert.equal(events.filter(e=>e.name==='OnPlannerLibraryRead').length,1);});
test('native Run to Branch to Save browsing, Unassigned and honest history',()=>{ready();const rows=menuListModule.mcList.dataProvider;const run=rows.find(r=>r.runName==='Run');lbSelect(run);assert.equal(menuListModule.mcList.dataProvider[0].branchName,'Branch');lbSelect(menuListModule.mcList.dataProvider[0]);assert.equal(menuListModule.mcList.dataProvider[0].libraryRow.filename,'b.sav');lbSelect(menuListModule.mcList.dataProvider[0]);assert.ok(menuListModule.mcList.dataProvider.at(-1).label.endsWith('history_unavailable'));assert.ok(!events.some(e=>/LoadGame|SaveGame/.test(e.name)));});
test('native keyboard draft reply changes owned draft only and emits no immediate native event',()=>{ready();row();editField('runName');const calls=events.length;textReply('My explicit run');assert.equal(lbDraft.runName,'My explicit run');assert.equal(events.length,calls);lbFrame({});assert.equal(lbTop(),lbDetailView);assert.equal(lbRead,1);});
test('partial run/branch cannot write, paired explicit draft applies exact metadata once',()=>{ready();row();lbDraft.runName='Run';lbSelect(control('apply'));assert.equal(lbPending,null);lbDraft.branchName='Branch';lbSelect(control('apply'));lbFrame({});const e=events.at(-1);assert.equal(e.name,'OnPlannerLibraryApply');assert.deepEqual(e.args.slice(0,4),[2,1,'1:0:0:0',0]);assert.ok(e.args[4].includes('a.sav'));lbFrame({});assert.equal(events.filter(e=>e.name==='OnPlannerLibraryApply').length,1);});
test('stale row/control stamp cannot edit newly refreshed read or a different save',()=>{ready();const old=lbRows[0];row();const oldApply=control('apply');lbHomeBoundary();lbRequest('read');lbFrame({});lbReceive(response());lbSelect({...lbNode('stale','stale'),libraryRow:old});assert.equal(lbDraft,null);row();lbDraft.runName='New';lbDraft.branchName='New';lbSelect(oldApply);assert.equal(lbPending,null);});
test('Back or timeout clears authority, ignores late replies and never auto-retries',()=>{open();const d=response();handleNavigateBack();const old=menuListModule.mcList.dataProvider;lbReceive(d);lbFrame({});assert.equal(lbActive,false);assert.equal(menuListModule.mcList.dataProvider,old);lbFrame({});assert.equal(events.at(-1).name,'OnPlannerLibraryCancel');reset();open();now+=30001;lbFrame({});assert.equal(lbRead,0);assert.equal(lbPending,null);assert.equal(events.filter(e=>e.name==='OnPlannerLibraryRead').length,1);});
test('matching native getter may not clobber newer read',()=>{open();const d=response();let token=0;Object.defineProperty(d,'rows',{get(){lbPending=null;lbRequest('read');token=lbPending.token;return []}});lbReceive(d);assert.equal(lbPending.token,token);assert.equal(lbRead,0);});
test('clock callback request construction preserves newer queued intent',()=>{lbSelect(lbEntry);lbPending=null;let newer=0;clockHook=()=>{clockHook=null;lbRequest('read');newer=lbPending.token;};assert.equal(lbRequest('read'),false);assert.equal(lbPending.token,newer);});
test('malformed/duplicate/growing rows rejected before authority commit',()=>{for(const kind of ['duplicate','grow','fakehistory']){reset();open();const d=response();if(kind==='duplicate')d.rows[1]=d.rows[0];if(kind==='fakehistory')d.historyAvailable=true;if(kind==='grow')Object.defineProperty(d.rows[0],'note',{get(){d.rows.push(d.rows[1]);return ''}});lbReceive(d);assert.equal(lbRead,0);assert.ok(lbPending);}});
test('unresolved registry unavailable is a message, not an empty library',()=>{open();const d=response();d.success=false;d.reason='registry_unavailable';d.rows=[];lbReceive(d);assert.equal(lbRows.length,0);assert.equal(lbRead,0);assert.ok(menuListModule.mcList.dataProvider[0].label.endsWith('unavailable'));});
test('uncertain mutation consumes draft/read, requires explicit Read and never repeats',()=>{ready();row();lbDraft.runName='a';lbDraft.branchName='b';lbSelect(control('apply'));lbFrame({});const r=lbPending;lbReceive({schemaVersion:1,requestId:r.token,readRequestId:r.read,kind:'apply',success:false,reason:'commit_readback_failed_uncertain',applied:false,durabilityVerified:false,byteIdentityVerified:false,historyAvailable:false});assert.equal(lbDraft,null);assert.equal(lbRead,0);assert.equal(lbPending,null);lbFrame({});assert.equal(events.filter(e=>e.name==='OnPlannerLibraryApply').length,1);});
test('library delegates Load Game to exact original native menu entry only on explicit click',()=>{ready();const load=menuListModule.mcList.dataProvider.find(r=>r.libraryLoad);assert.equal(load.libraryLoad,rootData[0]);lbSelect(load);assert.equal(events.at(-1).name,'OnShowLoadGameMenu');assert.equal(lbActive,false);assert.ok(!events.some(e=>e.name==='LoadGameInit'));});
test('actual native Back dispatch stays off native publication callback stack',()=>{ready();row();editField('runName');const calls=events.length;textReply('New draft');assert.equal(events.length,calls);assert.ok(lbRender);lbFrame({});assert.equal(lbTop(),lbDetailView);assert.ok(events.some(e=>e.name==='OnNavigatedBack'));});
console.log(passed+' actual library UI cases passed');
'''
def composed(fragment):
    text,changed=C.compose(BASE.read_text(),fragment);methods=C.R.methods(text)
    management=(ROOT/'source/PlannerManagement.as.inc').read_text()
    before=C.R.methods(management)
    for name in ['mgInit','mgHome','mgCancel']:management=management.replace(before[name],methods[name])
    return management,changed

def syntax(s):
    s=re.sub(r':\s*(?:Function|TextFormat)(?=[\s,)=;{])','',s)
    return M.M.syntax(re.sub(r"(\w+) is Number",r'typeof \1=="number"',s))
def back():
    body=C.R.methods(BASE.read_text())["handleNavigateBack"].replace("this.", "").replace(":DataProvider", "").replace(":uint", "")
    return syntax(body)
def run(fragment):
    mg,_=composed(fragment)
    return subprocess.run(['node','-e',PRE+syntax(mg)+syntax(fragment)+back()+CASES],capture_output=True,text=True,timeout=30)
def pipeline(fragment):
    mg,_=composed(fragment);native=N.lower(N.SOURCE.read_text());pre=N.PRE.replace('passed=0','nativePassed=0').replace('function reset(){','function nativeReset(){').replace('function read(token=1)','function nativeRead(token=1)').replace('function test(name,fn)','function nativeTest(name,fn)').replace('passed++;','nativePassed++;')
    ui=PRE.replace("const assert=require('node:assert/strict');",'').replace('passed=0','uiPassed=0').replace('passed++;','uiPassed++;')
    # Actual transpiled WS functions are invoked directly, never a fake response.
    ui=ui.replace("globalThis[e.name](...e.args)","eval(e.name)(...e.args)")
    cases=r'''
reset();nativeReset();nativeEnabled=true;m_flashValueStorage.SetFlashObject=function(k,v){publications.push(v.data);lbReceive(v.data);};
open();assert.equal(lbRead,1);assert.equal(lbRows.length,2);row();editField('runName');completeKeyboard();lbFrame({});assert.equal(lbDraft.runName,keyboardText);editField('branchName');keyboardText='Explicit branch';completeKeyboard();lbFrame({});assert.equal(lbDraft.branchName,'Explicit branch');lbSelect(control('apply'));lbFrame({});assert.equal(values.get('head'),'1:1:1:1');assert.equal(lbRead,0);assert.equal(lbPending,null);assert.ok(lbRender && lbRender.kind==='reread');lbFrame({});assert.ok(lbPending && lbPending.kind==='read');lbFrame({});assert.ok(lbRead>0);assert.equal(lbRows[0].runName,'日本語 multiline\n');assert.equal(lbRows[0].branchName,'Explicit branch');assert.equal(saves.length,2);
console.log('1 actual native WS to management library pipeline passed');
'''
    with tempfile.TemporaryDirectory(prefix='traveler-library-pipeline-')as d:
        p=Path(d)/'test.cjs';p.write_text(pre+native+ui+syntax(mg)+syntax(fragment)+back()+cases);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def emitted(path):
    text=path.read_text();methods=C.R.methods(text)
    fields='\n'.join(re.findall(r'private var (?:lb|mg)[^;]+;',text))
    bodies='\n'.join(body for name,body in methods.items()if name.startswith(('lb','mg')))
    exported=(fields+'\n'+bodies).replace('this.','')
    exported=re.sub(r':\s*\*','',exported)
    native_back=back()
    return subprocess.run(['node','-e',PRE+syntax(exported)+native_back+CASES],capture_output=True,text=True,timeout=30)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');p.add_argument('--emitted',type=Path);a=p.parse_args();s=SOURCE.read_text();r=run(s);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    r=pipeline(s);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    if a.emitted:
        r=emitted(a.emitted);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    if a.mutations:
        for name,before,after in [('literal HTML labels lost','lbPlain(label)','label'),('duplicate input replay','if(request.sent===true)return;',''),('construction supersession lost','lbSerial!=token || lbPending!=null || ',''),('stale matching publication','lbPending!==request || !lbActive || request.view!==lbTop()','false'),('false history acceptance','history!==false','false'),('growing array accepted','supplied.length!=length || ',''),('stale controls accepted','data.libraryRead!==lbRead || data.libraryHead!==lbHead','false')]:
            assert before in s,name;r=run(s.replace(before,after));assert r.returncode and 'FAIL'in r.stderr and 'SyntaxError'not in r.stderr,(name,r.stderr);print('PASS mutant',name)
if __name__=='__main__':main()

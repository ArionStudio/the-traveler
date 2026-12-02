from pathlib import Path
import re,subprocess,json,hashlib
HERE=Path(__file__).resolve().parent
WS=HERE/'planner_native_tab.ws';AS=HERE/'PlannerNativeTab.as.inc'
TOP=Path('/tmp/witcher-feasibility-current/redkit/r4data/gameplay/gui_new/actionscript/red/game/witcher3/menus/common_menu/TopBarNew.as')
NATIVE=Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts/game/gui/menus/commonMenu.ws')

def body(source,name):
 m=re.search(r'(?:function|event)\s+'+name+r'\s*\(',source);start=source.index('{',m.end());level=1;i=start+1
 while level:
  level+=(source[i]=='{')-(source[i]=='}');i+=1
 return source[start+1:i-1]

def ws(s):
 s=re.sub(r'//[^\n]*','',s)
 s=re.sub(r'var (\w+)\s*:\s*(\w+)\s*;',lambda m:'var '+m[1]+' = '+('false'if m[2]=='bool'else '0'if m[2]=='int'else 'null')+';',s)
 s=re.sub(r'\(CR4MapMenu\)\s*(GetSubMenu\(\))',r'castMap(\1)',s)
 s=re.sub(r'\(CR4CommonMenu\)\s*(gui\.GetRootMenu\(\)|GetParentMenu\(\))',r'castRoot(\1)',s)
 return s

def as3(s):
 s=re.sub(r'//[^\n]*','',s)
 s=re.sub(r'var (\w+)\s*:\s*(int|Boolean|Object|MenuHubTabListItem|String)(?=[\s=;])',r'var \1',s)
 s=re.sub(r'\s+as\s+MenuHubTabListItem','',s)
 s=re.sub(r'\((value\.\w+) is int\)',r'Number.isInteger(\1)',s)
 s=re.sub(r'\((value\.\w+) is Boolean\)',r'(typeof \1==="boolean")',s)
 return s

def function(args,b):return 'function('+args+'){with(this){'+b+'}}'
NAMES={'TravelerHasPlannerDestination':'','DefineMenuStructure':'','TravelerPlannerDestinationSerial':'','TravelerPlannerDestinationActive':'','TravelerPlannerDestinationCurrent':'mapMenu,game,serial','OnRequestMenu':'MenuName,MenuState','OnPlannerReadDestination':'requestId','TravelerPublishPlannerDestination':'requestId','TravelerReleasePlannerDestination':'mapMenu,game,serial,requestId','OnPlannerReleaseDestination':'requestId,intentSerial'}
ANAMES={'ptInit':'','ptReceive':'value','ptFrame':'event','ptDispose':'','ptPaneClosed':''}

def program(wsource,asource):
 functions={n:function(args,ws(body(wsource,n)))for n,args in NAMES.items()}
 afunctions={n:function(args,as3(body(asource,n)))for n,args in ANAMES.items()}
 code=r'''
const assert=require('assert');const uint=x=>x>>>0;let checks=0;
function check(v,label){assert(v,label);checks++;}
class RootFixture{} class MapFixture{}
const castMap=x=>x instanceof MapFixture?x:null;const castRoot=x=>x instanceof RootFixture?x:null;
class Rows extends Array{Size(){return this.length;}}
const TOP_METHODS;
const GameEvent=function(type,name,args){Object.assign(this,{type,name,args});};GameEvent.CALL='call';GameEvent.REGISTER='register';const Event={ENTER_FRAME:'frame'};
let theGame;
function setup(){
 const calls=[],base=[{MenuName:'InventoryMenu',MenuState:'CharacterInventory',Visible:true,Enabled:true},{MenuName:'MapMenu',MenuState:'GlobalMap',Visible:true,Enabled:true},{MenuName:'JournalQuestMenu',MenuState:'',Visible:true,Enabled:true}];
 const root=Object.assign(new RootFixture(),{travelerPlannerTabSerial:0,travelerPlannerTabActive:false,initFromRadialMenu:false,m_lastMenuName:"",m_had_meditation:false,m_menuData:new Rows(...base),actualChild:null,hook:null,
 GetSubMenu(){return this.actualChild;},DefineMenuItem(name,label,parent,state,icon){this.m_menuData.push({MenuName:name,MenuLabel:label,ParentMenu:parent,MenuState:state,MenuIcon:icon,Visible:true,Enabled:true});},
 CallSetSelectedTab(name,state){calls.push(['tab',name,state]);if(this.tabHook){const hook=this.tabHook;this.tabHook=null;hook();}}, ...ROOT_METHODS});
 const gui={root,GetRootMenu(){return this.root;}};const game={gui,GetGuiManager(){return this.gui;}};theGame=game;
 const ui={ptDisposed:false,ptQueryNeeded:true,ptRead:0,ptPendingRead:0,ptSerial:0,ptActive:false,ptQueued:false,ptOpened:false,ptStarted:0,ptReleaseSerial:0,wpReady:true,wpOpen:false,m_loadingState:false,m_blockNavigation:false,m_userPinPanelShown:false,LAYER_HUB:'hub',time:100,shown:0,closed:0,
 IsLayer(){return true;},getTimer(){return this.time;},wpShow(){this.shown++;this.wpOpen=true;},wpClose(){this.ptPaneClosed();this.closed++;this.wpOpen=false;},addEventListener(){},removeEventListener(){},...AS_METHODS};
 const storage={hook:null,CreateTempFlashObject(){const value={};return {value,SetMemberFlashInt(k,v){value[k]=v;},SetMemberFlashBool(k,v){value[k]=v;}};},SetFlashObject(name,obj){calls.push(['publish',name,{...obj.value}]);ui.ptReceive(obj.value);}};
 const mapMenu=Object.assign(new MapFixture(),{travelerPlannerTabReadRequest:0,m_configUICalled:true,GetParentMenu(){return root;},GetMenuFlashValueStorage(){if(storage.hook)storage.hook();return storage;},...MAP_METHODS});root.actualChild=mapMenu;
 ui.dispatchEvent=e=>{calls.push(['event',e.type,e.name]);if(e.type==='call')e.name==='OnPlannerReadDestination'?mapMenu.OnPlannerReadDestination(e.args[0]):mapMenu.OnPlannerReleaseDestination(e.args[0],e.args[1]);};
 root.stockDefine=function(){this.m_menuData=new Rows(...base.map(x=>({...x})));};
 root.stockRequest=function(name,state){calls.push(['stock',name,state,hax(state)]);if((this.initFromRadialMenu&&name!=='MeditationClockMenu')||(this.m_lastMenuName==='MeditationClockMenu'&&this.m_had_meditation))return;this.CallSetSelectedTab(name,state);if(this.hook){const hook=this.hook;this.hook=null;hook();}};
 root.wrappedMethod=root.stockDefine;root.DefineMenuStructure();root.wrappedMethod=root.stockRequest;
 return {root,ui,game,gui,mapMenu,storage,calls,base};
}
function request(c,name='MapMenu',state='TravelerPlanner'){c.root.OnRequestMenu(name,state);}
let c=setup();check(c.root.m_menuData.length===4,'one new tab appended');check(JSON.stringify(c.root.m_menuData.slice(0,3))===JSON.stringify(c.base),'original native tab order and values unchanged');
c.root.wrappedMethod=c.root.stockDefine;c.root.DefineMenuStructure();c.root.wrappedMethod=c.root.stockRequest;check(c.root.m_menuData.length===4,'structure rebuild never duplicates private tab');
request(c);check(c.calls.find(x=>x[0]==='stock')[2]==='GlobalMap','private state translated before stock request');check(!c.calls.some(x=>x[0]==='stock'&&x[2]==='TravelerPlanner'),'native whitelist never receives private state');check(c.ui.shown===0,'native publication only queues');c.ui.ptFrame({});check(c.ui.shown===0,'initial correlated query never opens on callback stack');c.ui.ptFrame({});check(c.ui.shown===1,'later frame opens original Planner pane');
request(c,'MapMenu','GlobalMap');check(c.ui.closed===0,'returning map tab queues close');c.ui.ptFrame({});check(c.ui.closed===1&&!c.ui.wpOpen,'returning native map closes only owned pane');check(c.calls.filter(x=>x[0]==='stock').every(x=>x[2]==='GlobalMap'),'all map native states remain native GlobalMap');
c=setup();c.ui.wpOpen=true;request(c,'MapMenu','GlobalMap');c.ui.ptFrame({});c.ui.ptFrame({});check(c.ui.closed===0&&c.ui.wpOpen,'initial inactive state leaves mouse-opened inline pane intact');
c=setup();request(c,'InventoryMenu','TravelerPlanner');check(c.calls.find(x=>x[0]==='stock')[2]==='TravelerPlanner','unknown state for foreign menu retains stock behavior');
c=setup();c.root.m_menuData.pop();request(c);check(c.calls.find(x=>x[0]==='stock')[2]==='GlobalMap'&&!c.root.travelerPlannerTabActive,'unregistered owned discriminator cannot enter native whitelist');
c=setup();c.root.hook=()=>request(c,'JournalQuestMenu','');request(c);check(c.root.travelerPlannerTabSerial===2&&!c.root.travelerPlannerTabActive,'reentrant newer request owns final intent');check(!c.calls.some(x=>x[0]==='tab'&&x[2]==='TravelerPlanner'),'old continuation cannot select private tab after newer intent');
c=setup();c.gui.root={};request(c);check(!c.calls.some(x=>x[0]==='publish'),'foreign root prevents publication');
c=setup();request(c);c.ui.ptFrame({});c.ui.ptFrame({});const count=c.ui.shown;c.ui.ptReceive({schemaVersion:1,requestId:0,intentSerial:1,active:false});c.ui.ptFrame({});check(c.ui.closed===0&&c.ui.shown===count,'same serial contradictory state rejected');
c=setup();c.ui.ptReceive({schemaVersion:1,requestId:42,intentSerial:3,active:true});check(!c.ui.ptQueued,'uncorrelated positive query reply rejected');
c=setup();request(c);c.ui.m_loadingState=true;c.ui.ptFrame({});c.ui.ptFrame({});check(c.ui.shown===0&&c.ui.ptQueued,'loading waits without repeated native query');c.ui.time=10200;c.ui.ptFrame({});check(!c.ui.ptQueued&&c.ui.shown===0,'bounded delayed-open expiry');
c=setup();c.root.travelerPlannerTabSerial=2147483647;request(c);check(c.calls.find(x=>x[0]==='stock')[2]==='GlobalMap'&&!c.root.travelerPlannerTabActive,'serial exhaustion preserves valid native map state without wrapping');
c=setup();request(c);c.storage.hook=()=>{c.root.travelerPlannerTabSerial++;c.root.travelerPlannerTabActive=false;};const before=c.calls.filter(x=>x[0]==='publish').length;c.mapMenu.TravelerPublishPlannerDestination(0);check(c.calls.filter(x=>x[0]==='publish').length===before,'publisher rejects changed intent after storage getter');
c=setup();request(c);c.ui.ptDispose();c.ui.ptFrame({});check(c.ui.shown===0,'closing disposes queued opening');
c=setup();request(c,'MapMenu','UnknownForeignState');check(c.calls.find(x=>x[0]==='stock')[2]==='UnknownForeignState','unknown native state preserves stock arguments');
c=setup();request(c);const serial=c.root.travelerPlannerTabSerial;c.root.initFromRadialMenu=true;request(c);check(c.root.travelerPlannerTabSerial===serial&&c.root.travelerPlannerTabActive,'stock radial early refusal leaves existing own intent unchanged');
c=setup();c.root.m_lastMenuName='MeditationClockMenu';c.root.m_had_meditation=true;request(c);check(c.root.travelerPlannerTabSerial===0&&!c.root.travelerPlannerTabActive,'stock meditation refusal cannot open Planner');
c=setup();request(c);c.ui.ptDispose();c.ui.ptReceive({schemaVersion:1,requestId:0,intentSerial:7,active:true});check(!c.ui.ptQueued,'disposed pane rejects late native destination');
c=setup();request(c);c.ui.ptPendingRead=2;c.storage.hook=()=>{c.storage.hook=null;c.mapMenu.OnPlannerReadDestination(2);};c.mapMenu.OnPlannerReadDestination(1);check(c.calls.filter(x=>x[0]==='publish').at(-1)[2].requestId===2,'older publisher cannot overwrite newer correlated read');
c=setup();c.ui.ptReceive({schemaVersion:1,requestId:0,intentSerial:1.5,active:true});check(!c.ui.ptQueued,'non-integer incoming intent cannot become current');
c=setup();c.root.actualChild=null;request(c);check(c.calls.filter(x=>x[0]==='tab').at(-1)[2]==='GlobalMap','async stock initially selects native map state');c.root.actualChild=c.mapMenu;c.ui.ptFrame({});check(c.calls.filter(x=>x[0]==='tab').at(-1)[2]==='TravelerPlanner','configured read corrects async tab selection');c.ui.ptFrame({});check(c.ui.shown===1,'async allocated MapMenu opens only on later owned frame');
c=setup();c.root.actualChild={};request(c);check(!c.calls.some(x=>x[0]==='publish'),'native downcast prevents publishing through foreign submenu');c.root.actualChild=c.mapMenu;c.ui.ptFrame({});c.ui.ptFrame({});check(c.ui.shown===1,'later exact native map allocation can service queued read');
c=setup();c.root.actualChild=null;request(c);request(c,'MapMenu','GlobalMap');c.root.actualChild=c.mapMenu;c.ui.ptFrame({});c.ui.ptFrame({});check(c.ui.shown===0&&!c.ui.wpOpen,'later native map request supersedes earlier async Planner intent');
c=setup();request(c);const published=c.calls.filter(x=>x[0]==='publish').length;c.root.tabHook=()=>request(c,'MapMenu','GlobalMap');c.mapMenu.TravelerPublishPlannerDestination(0);check(c.calls.filter(x=>x[0]==='publish').slice(published).every(x=>x[2].active===false),'tab correction reentry cannot publish old active intent');
c=setup();request(c);c.ui.ptFrame({});c.ui.ptFrame({});c.ui.wpClose();check(c.root.travelerPlannerTabActive,'Back only queues release until later frame');c.ui.ptFrame({});check(!c.root.travelerPlannerTabActive&&c.calls.filter(x=>x[0]==='tab').at(-1)[2]==='GlobalMap','ordinary Back returns top bar to original map without native state reset');check(c.calls.filter(x=>x[0]==='stock').length===1,'Back does not rerequest/reset native map');
c=setup();request(c);c.ui.ptFrame({});c.ui.ptFrame({});c.ui.wpClose();request(c,'JournalQuestMenu','');request(c,'MapMenu','GlobalMap');request(c);const latest=c.root.travelerPlannerTabSerial;c.ui.ptFrame({});c.ui.ptFrame({});check(c.root.travelerPlannerTabSerial===latest&&c.root.travelerPlannerTabActive&&c.ui.wpOpen,'old queued Back cannot cancel rapid newer Planner destination');
c=setup();request(c,'MapMenu','GlobalMap');c.ui.ptFrame({});c.ui.ptFrame({});c.ui.wpOpen=true;c.ui.wpClose();c.ui.ptFrame({});check(!c.calls.some(x=>x[0]==='event'&&x[2]==='OnPlannerReleaseDestination'),'closing inline mouse pane cannot release unrelated destination');
const buttons=[{data:{id:80,state:'CharacterInventory',subItems:[]}}, {data:{id:77,state:'GlobalMap',subItems:[]}}, {data:{id:81,state:'',subItems:[]}}, {data:{id:77,state:'TravelerPlanner',subItems:[]}}];
const requested=[];const bar={mcTabButtons:buttons,cachedSelectedId:0,forceButtonUpdate(){},doRequestMenu(id,state){requested.push([id,state]);},...topMethods};
bar.mcTabList={selectedIndex:0,dataProvider:buttons,validateNow(){},getSelectedRenderer(){return buttons[this.selectedIndex];},moveDown(){this.selectedIndex=(this.selectedIndex+1)%buttons.length;},moveUp(){this.selectedIndex=(this.selectedIndex+buttons.length-1)%buttons.length;}};
bar.setSelectedTab({id:77,state:'TravelerPlanner'});check(bar.mcTabList.selectedIndex===3&&buttons[3].selected&&!buttons[1].selected,'actual native tab selection distinguishes same MapMenu id by state');
bar.setSelectedTab({id:77,state:'GlobalMap'});bar.selectNextTabItem();check(requested.at(-1)[0]===81,'original native next tab remains Journal');bar.selectNextTabItem();check(requested.at(-1)[0]===77&&requested.at(-1)[1]==='TravelerPlanner','actual native next-tab traversal reaches private MapMenu state without binding changes');
bar.selectPrevTabItem();check(requested.at(-1)[0]===81,'original native Journal remains before appended Planner');bar.selectPrevTabItem();check(requested.at(-1)[0]===77&&requested.at(-1)[1]==='GlobalMap','actual native prior-tab traversal returns original map state');
console.log(JSON.stringify({checks,nativeCompilation:false,nativeRuntime:false}));
'''
 code=code.replace('const TOP_METHODS;', 'const topMethods={'+','.join(n+':'+function(args,as3(body(TOP.read_text(),n)))for n,args in [('setSelectedTab','data'),('selectNextTabItem',''),('selectPrevTabItem','')])+'};')
 root_names=[n for n in NAMES if n not in ['OnPlannerReadDestination','TravelerPublishPlannerDestination','OnPlannerReleaseDestination']]
 code=code.replace('...ROOT_METHODS',','.join(n+':'+functions[n]for n in root_names)).replace('...MAP_METHODS',','.join(n+':'+functions[n]for n in ['OnPlannerReadDestination','TravelerPublishPlannerDestination','OnPlannerReleaseDestination'])).replace('...AS_METHODS',','.join(n+':'+afunctions[n]for n in ANAMES))
 return 'function hax(stateName){'+body(NATIVE.read_text(),'HaxGetPanelStateName')+'}\n'+code

if __name__=='__main__':
 p=program(WS.read_text(),AS.read_text());r=subprocess.run(['node','-e',p],capture_output=True,text=True)
 if r.returncode:raise SystemExit(r.stderr)
 mutants=[('async allocation never corrects display tab',WS.read_text().replace("root.CallSetSelectedTab('MapMenu', \"TravelerPlanner\");",''),AS.read_text()),
 ('custom state reaches native whitelist',WS.read_text().replace('if (own) wrappedMethod(MenuName, "GlobalMap");','if (own) wrappedMethod(MenuName, MenuState);'),AS.read_text()),
 ('callback opens synchronously',WS.read_text(),AS.read_text().replace('ptSerial=serial;ptActive=active;','wpShow();ptSerial=serial;ptActive=active;')),
 ('inactive destination closes inline pane',WS.read_text(),AS.read_text().replace('if(ptOpened){ptOpened=false;wpClose();}','{ptOpened=false;wpClose();}')),
 ('old root continuation ignores serial',WS.read_text().replace('serial == travelerPlannerTabSerial','true').replace('serial != travelerPlannerTabSerial','false'),AS.read_text()),
 ('older read overwrites newer binding',WS.read_text().replace('(requestId == 0 || requestId == travelerPlannerTabReadRequest) && ',' '),AS.read_text())]
 for label,w,a in mutants:
  result=subprocess.run(['node','-e',program(w,a)],capture_output=True,text=True)
  if result.returncode==0:raise AssertionError('Mutation survived: '+label)
 print(r.stdout.strip()+'; '+str(len(mutants))+' mutants rejected');(HERE/'tests.json').write_text(json.dumps({'result':json.loads(r.stdout),'mutantsRejected':len(mutants),'wsSHA256':hashlib.sha256(WS.read_bytes()).hexdigest(),'asSHA256':hashlib.sha256(AS.read_bytes()).hexdigest()},indent=2)+'\n')

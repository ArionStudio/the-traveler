#!/usr/bin/env python3
"""Actual owned AS3 glue/browser + WS owner/collector/details with native UI boundaries.
Private baseline composition is checked separately; these tests are not native rendering.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parent
FRAGMENT=ROOT/'source/PlannerJournalBrowser.as.inc'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


COMPOSER=load('journal_browser_composer',ROOT/'compose-journal-browser.py')
BROWSER=load('journal_browser_test',ROOT/'test-journal-browser.py')
DETAIL=load('journal_detail_test',ROOT/'test-objective-details.py')


def as_js(source):
    source=re.sub(r'/\*.*?\*/','',source,flags=re.S)
    source=re.sub(r'\b(?:private|public)\s+','',source)
    source=source.replace('var tag : uint = array[i];','var tag = uint(array[i]);')
    source=re.sub(r':\s*(?:TravelerJournalBrowser|void|Boolean|String|Number|Object|Array|int|uint|Event)(?=[\s,)=;{])','',source)
    source=source.replace('var pinArray : Vector.<Object> = new Vector.<Object>();','var pinArray = [];')
    source=re.sub(r'(\w+(?:\.\w+)*)\s+is\s+Array',r'Array.isArray(\1)',source)
    source=re.sub(r'(\w+(?:\.\w+)*)\s+as\s+Array',r'(Array.isArray(\1) ? \1 : null)',source)
    return source


def native_pin_method(candidate):
    start=candidate.index('public function tryShowingAPinFromList(data:Object)')
    end=candidate.index('{',start);depth=1;end+=1
    while depth:
        depth+=(candidate[end]=='{')-(candidate[end]=='}');end+=1
    return as_js(candidate[start:end])


BOUNDARIES=r'''
let nativeUi=null,bindingHooks={},initialCatalogue=null,holdOwner=false,holdCatalogue=false,holdDetails=false;
function uint(x){return x>>>0;}
function TravelerJournalBrowser(){return makeBrowser();}
const Event={ENTER_FRAME:'frame',REMOVED_FROM_STAGE:'removed'};
const GameEvent=function(type,name,args){this.type=type;this.name=name;this.args=args;};GameEvent.CALL='call';GameEvent.REGISTER='register';
function Point(x,y){this.x=x;this.y=y;}
const baseGetMenuFlash=GetMenuFlash;
GetMenuFlash=function(){return {GetMemberFlashFunction(name){assert.equal(name,'ConfigureTravelerJournalBrowser');return {InvokeSelfThreeArgs(seed,owner,generation){configureCalls.push({seed,owner,generation});if(nativeUi)nativeUi.configure(seed,owner,generation);}};}};};
const basePublish=storage.SetFlashObject.bind(storage);
GetMenuFlashValueStorage=function(){return {...storage,SetFlashObject(name,value){basePublish(name,value);const data=publications.at(-1).data;if(name==='map.show.pin.from.list'&&nativeUi)nativeUi.pin(data);else if(bindingHooks[name])bindingHooks[name](data);}};};
'''


FACTORY_BEFORE=r'''
function makeGlue(){
 let stage={},wpOpen=false,wpReady=true,m_loadingState=false,m_blockNavigation=false,m_userPinPanelShown=false,layer='hub';
 const LAYER_HUB='hub';let now=1000,events=[],listeners={},draws=0,centers=[],nativePins=0,tooltips=[],nativeTracker=true,uiReceipts=[];
 let wpData=[],wpQuest=null,wpQuestTag=0,wpHasSnapshot=false,wpIndex=0,wpDetails=false,wpPanel=null,wpInfo=null,
 wpTrackerVisible=false,wpRequestPending=false,wpRequestFailed=false,wpRequestAttempts=0,wpFirstRequest=-1,wpLastRequest=0,
 wpMinimumRequestId=1,wpRequestId=0,wpFocusMessage='',mcHubMapQuestTracker={visible:true};
 let mcHubMap={m_playerWorldPosX:0,disableAltHighlights(){nativePins++;},setAltHighlightsByTag(){},
 getPinPositionByTag(tag){return {success:true,x:tag===4294967295?12:14,y:9};},showOnlyTooltipByPosition(x,y){tooltips.push([x,y]);},
 showOnlyTooltipByData(d){tooltips.push(d);},hideOnlyTooltip(){}};
 function getTimer(){return now;}
 function trace(line){uiReceipts.push(line);}
 function IsLayer(value){return layer===value;}
 function addEventListener(name,fn){listeners[name]=fn;}
 function removeEventListener(name,fn){if(listeners[name]===fn)delete listeners[name];}
 function wpEnsurePanel(){wpPanel={visible:false};wpInfo={tfObjective:{scrollV:1}};}
 function wpActivateMouse(){}
 function wpDraw(){draws++;wjSelectCurrent();}
 function wpDrawPreservingScroll(){if(wpPanel)wpDraw();}
 function wpStatus(item){return item.state;}
 function wpFocusResult(){}
 function centerOnWorldPosition(p){centers.push([p.x,p.y]);}
 function dispatchEvent(event){
  events.push(event);
  if(event.type===GameEvent.REGISTER){bindingHooks[event.name]=event.args[0];if(event.name==='map.planner.journal.catalogue'&&initialCatalogue)event.args[0](initialCatalogue);return;}
  if(event.name==='OnPlannerOpenJournalBrowser'){if(!holdOwner)OnPlannerOpenJournalBrowser(...event.args);}
  else if(event.name==='OnPlannerCloseJournalBrowser')OnPlannerCloseJournalBrowser(...event.args);
  else if(event.name==='OnPlannerCancelJournalBrowserRequest')OnPlannerCancelJournalBrowserRequest(...event.args);
  else if(event.name==='OnPlannerRequestJournalCatalogue'){if(!holdCatalogue)OnPlannerRequestJournalCatalogue(...event.args);}
  else if(event.name==='OnPlannerRequestObjectiveDetails'){if(!holdDetails)OnPlannerRequestObjectiveDetails(...event.args);}
  else if(event.name==='OnPlannerFocusCatalogueObjective'){if(!holdDetails)OnPlannerFocusCatalogueObjective(...event.args);}
  else throw Error('Unexpected native event '+event.name);
 }
'''


FACTORY_AFTER=r'''
 return {init:wjInit,open:wpShow,close:wpClose,destroy:wjDestroy,configure:ConfigureTravelerJournalBrowser,
 frame(){if(listeners.frame)listeners.frame({});wpRequestTick(now);},advance(ms){now+=ms;},clock(value){now=value;},
 receive:wjReceiveCatalogue,receiveDetails:wjReceiveDetails,pin:tryShowingAPinFromList,confirm:wpConfirm,
 select(index){wpIndex=index;wpDraw();},invalidate:wjInvalidate,trackedChanged:wpNativeQuestChanged,
 boundary(key,value){if(key==='loading')m_loadingState=value;if(key==='blocked')m_blockNavigation=value;if(key==='userpin')m_userPinPanelShown=value;if(key==='stage')stage=value;if(key==='layer')layer=value;},
 state(){return {view:wjBrowser.getView(),data:wpData.map(x=>({...x})),quest:wpQuest,index:wpIndex,open:wpOpen,details:wpDetails,
 events:events.slice(),receipts:uiReceipts.slice(),listeners:Object.keys(listeners),centers:centers.slice(),nativePins,draws,requestFailed:wpRequestFailed,
 focusIntent:wjFocusIntent,detailRequest:wjDetailRequest,detailContext:wjDetailContext,selectedPair:{questId:wjSelectedQuest,id:wjSelectedObjective},
 focusFeedback:wjFocusFeedback,seed:wjPendingSeed,generation:wjGeneration,owner:wjOwner,clockFailed:wjClockFailed,
 trackerVisible:mcHubMapQuestTracker.visible,detailWanted:wjDetailWanted,refreshWanted:wjRefreshWanted};},
 related(){return wpDrawDetailContext(wpData[wpIndex]);},requestFocus:wpFocusSelected,
 refresh(owner=wjOwner,generation=wjGeneration){RefreshTravelerJournalBrowser(owner,generation);}};
}
function fixture(){nativeUi=null;bindingHooks={};initialCatalogue=null;holdOwner=holdCatalogue=holdDetails=false;reset();locale='PL';
 const q1=catalogueQuest('first',[catalogueGoal('a',JS_Active,[pin('pin-high')])]);
 const q2=catalogueQuest('second',[catalogueGoal('b',JS_Active,[pin('pin-low')])]);
 q2.children.unshift(group([description('second-prose')]));tracked=q1;const g=makeGlue();nativeUi=g;g.init();return {g,q1,q2};}
function opened(){const f=fixture();f.g.open();f.g.frame();f.g.frame();f.g.frame();f.g.frame();return f;}
function events(g,name){return g.state().events.filter(x=>x.name===name);}
function ownedPin(g,extra={}){const s=g.state();return {travelerDetailRequestId:s.detailRequest,travelerDetailContext:s.detailContext,travelerDetailQuestId:s.view.selectedQuestId,travelerDetailObjectiveId:s.view.selectedId,array:[17],fallbackData:{tracked:false},...extra};}
'''


TESTS=r'''
let gluePassed=0,glueFailed=0;
function check(name,fn){try{fn();gluePassed++;console.log('PASS',name);}catch(e){glueFailed++;console.log('FAIL',name,e.stack);}}
check('init accepts no cached catalogue and issues no query or native focus',()=>{const {g}=fixture();assert.equal(g.state().data.length,0);g.frame();assert.equal(events(g,'OnPlannerOpenJournalBrowser').length,0);assert.equal(events(g,'OnPlannerRequestJournalCatalogue').length,0);assert.equal(g.state().centers.length,0);});
check('explicit open uses direct native owner before deferred catalogue and preview detail',()=>{const {g}=opened();assert.equal(g.state().owner,'journal-browser:1');assert.equal(g.state().view.fresh,true);assert.equal(g.state().data.length,2);assert.equal(g.state().data[1].questId,'quest:second');assert.equal(events(g,'OnPlannerOpenJournalBrowser').length,1);assert.equal(events(g,'OnPlannerFocusCatalogueObjective').length,0);assert.equal(g.state().centers.length,0);});
check('browsing untracked parent shows own localized quest prose without tracking change',()=>{const {g,q1}=opened();g.select(1);g.frame();g.frame();assert.equal(g.state().quest.questName,'PL:title-second');assert.equal(g.state().quest.description,'PL:second-prose<br>');assert.equal(tracked,q1);assert.equal(g.state().centers.length,0);assert.equal(g.state().view.canNavigate,false);});
check('explicit Confirm requests untracked native focus once and preserves tracked quest',()=>{const {g,q1}=opened();g.select(1);g.frame();g.frame();g.confirm();g.frame();g.frame();assert.equal(events(g,'OnPlannerFocusCatalogueObjective').length,1);assert.equal(g.state().centers.length,1);assert.equal(g.state().focusFeedback,'focusShown');assert.equal(g.state().view.details.focusSubmitted,true);assert.equal(g.state().view.nativeFocusVerified,false);assert.equal(tracked,q1);});
check('same focus envelope cannot center twice before or after details publication',()=>{const {g}=opened();g.select(1);g.frame();g.frame();holdDetails=true;g.confirm();g.frame();const p=ownedPin(g);g.pin(p);g.pin(p);assert.equal(g.state().centers.length,1);holdDetails=false;const s=g.state();OnPlannerFocusCatalogueObjective(s.view.selectedQuestId,s.view.selectedId,s.detailRequest,s.detailContext);g.pin(p);assert.equal(g.state().centers.length,1);});
check('stale owned pin veto runs before stock highlight and centering mutations',()=>{const {g}=opened();holdDetails=true;g.confirm();g.frame();const p=ownedPin(g);g.select(1);const before=g.state();g.pin(p);assert.equal(g.state().centers.length,before.centers.length);assert.equal(g.state().nativePins,before.nativePins);});
check('wrong primitive IDs contexts parentpairs and unbounded pin arrays cannot center',()=>{const {g}=opened();holdDetails=true;g.confirm();g.frame();for(const patch of [{travelerDetailRequestId:'3'},{travelerDetailRequestId:999},{travelerDetailContext:'foreign'},{travelerDetailQuestId:'quest:second'},{travelerDetailObjectiveId:'journal:b'},{array:[]},{array:new Array(129).fill(17)},{array:[NaN]},{array:['17']},{array:[2147483648]}])g.pin(ownedPin(g,patch));assert.equal(g.state().centers.length,0);});
check('normal native pin channel remains available independently of Planner',()=>{const {g}=fixture();g.pin({array:[17]});assert.equal(g.state().centers.length,1);assert.equal(g.state().open,false);});
check('loading blocked interior no-stage and closed states veto owned focus',()=>{for(const [key,val] of [['loading',true],['blocked',true],['userpin',true],['layer','interior'],['stage',null]]){const {g}=opened();holdDetails=true;g.confirm();g.frame();const p=ownedPin(g);g.boundary(key,val);g.pin(p);assert.equal(g.state().centers.length,0);}const {g}=opened();holdDetails=true;g.confirm();g.frame();const p=ownedPin(g);g.close();g.pin(p);assert.equal(g.state().centers.length,0);});
check('close restores tracker and removes requests; reopening preserves selection with new native generation',()=>{const {g}=opened();g.select(1);g.frame();g.frame();const oldGeneration=g.state().generation;g.close();assert.equal(g.state().trackerVisible,true);assert.equal(travelerJournalBrowserActive,false);g.open();g.frame();g.frame();g.frame();g.frame();assert.ok(g.state().generation>oldGeneration);assert.equal(g.state().view.selectedId,'journal:b');assert.equal(g.state().index,1);});
check('foreign configure seed and invalid primitives cannot open data controller',()=>{const {g}=fixture();holdOwner=true;g.open();g.frame();const seed=g.state().seed;for(const args of [['old','journal-browser:1',1],[seed,{},1],[seed,'journal-browser:0',1],[seed,'journal-browser:1','1']]){g.configure(...args);assert.equal(g.state().view.fresh,false);}assert.equal(g.state().data.length,0);});
check('open performs one catalogue read and elapsed time never polls or retries it',()=>{const {g}=opened();const before=events(g,'OnPlannerRequestJournalCatalogue').length;for(let i=0;i<120;i++){g.advance(1000);g.frame();}assert.equal(events(g,'OnPlannerRequestJournalCatalogue').length,before);g.close();g.advance(5000);g.frame();assert.equal(events(g,'OnPlannerRequestJournalCatalogue').length,before);});
check('explicit refresh is owner-generation fenced and preserves selected qualified parent',()=>{const {g}=opened();g.select(1);g.frame();g.frame();const before=events(g,'OnPlannerRequestJournalCatalogue').length;for(const args of [['foreign',g.state().generation],[g.state().owner,g.state().generation-1],[{},g.state().generation],[g.state().owner,String(g.state().generation)]])g.refresh(...args);g.frame();assert.equal(events(g,'OnPlannerRequestJournalCatalogue').length,before);g.refresh();g.frame();g.frame();g.frame();g.frame();assert.equal(events(g,'OnPlannerRequestJournalCatalogue').length,before+1);assert.equal(g.state().view.selectedId,'journal:b');assert.equal(g.state().quest.questName,'PL:title-second');});
check('native journal change hides stale catalogue without automatically querying',()=>{const {g}=opened();g.select(1);g.frame();g.frame();const before=events(g,'OnPlannerRequestJournalCatalogue').length;g.trackedChanged({questName:'Different'});g.frame();assert.equal(g.state().view.fresh,false);assert.equal(g.state().data.length,0);g.advance(30000);g.frame();assert.equal(events(g,'OnPlannerRequestJournalCatalogue').length,before);g.refresh();g.frame();g.frame();g.frame();g.frame();assert.equal(g.state().view.selectedId,'journal:b');assert.equal(g.state().quest.questName,'PL:title-second');});
check('map invalidation cancels stale focus and does not query until one explicit refresh',()=>{const {g}=opened();holdDetails=true;g.confirm();g.frame();const p=ownedPin(g);const before=events(g,'OnPlannerRequestJournalCatalogue').length;g.invalidate();g.frame();g.pin(p);assert.equal(g.state().data.length,0);assert.equal(g.state().centers.length,0);g.advance(30000);g.frame();assert.equal(events(g,'OnPlannerRequestJournalCatalogue').length,before);holdDetails=false;g.refresh();g.refresh();g.frame();g.frame();g.frame();g.frame();assert.equal(events(g,'OnPlannerRequestJournalCatalogue').length,before+1);g.pin(p);assert.equal(g.state().centers.length,0);assert.equal(g.state().view.fresh,true);});
check('catalogue failure hides old status and never fabricates completion',()=>{const {g}=opened();holdCatalogue=true;g.refresh();g.frame();g.frame();const req=events(g,'OnPlannerRequestJournalCatalogue').at(-1).args;g.receive({schemaVersion:1,requestId:req[0],context:req[1],scope:'activated_quests_revealed_objectives',dependencyCoverage:'unknown',eligibilityMeaning:'native_active_only',maxQuests:256,maxObjectives:4096,complete:false,reason:'journal_changed',quests:[],objectives:[]});g.frame();assert.equal(g.state().view.fresh,false);assert.equal(g.state().data.length,0);assert.equal(g.state().requestFailed,true);});
check('lost owner response times out and remains failed until explicit reopening',()=>{const {g}=fixture();holdOwner=true;g.open();g.frame();g.advance(3000);g.frame();assert.equal(g.state().requestFailed,true);assert.equal(events(g,'OnPlannerOpenJournalBrowser').length,1);g.advance(60000);g.frame();g.frame();assert.equal(events(g,'OnPlannerOpenJournalBrowser').length,1);g.close();g.open();g.frame();assert.equal(events(g,'OnPlannerOpenJournalBrowser').length,2);});
check('backward and negative clocks fail closed until explicit reopening',()=>{for(const bad of [999,-1]){const {g}=opened();g.clock(bad);g.frame();assert.equal(g.state().clockFailed,true);assert.equal(g.state().view.fresh,false);const count=g.state().events.length;g.clock(15000);g.frame();assert.equal(g.state().events.length,count);}});
check('destroy removes only owned frame listeners and old callbacks cannot render',()=>{const {g}=opened();g.destroy();const before=g.state().draws;g.receive(publications.find(x=>x.event==='map.planner.journal.catalogue').data);g.frame();assert.equal(g.state().draws,before);assert.deepEqual(g.state().listeners,[]);});
check('completed and pinless rows remain readable and never request focus',()=>{for(const mode of ['completed','pinless']){const {g,q2}=opened();const goal=q2.children.find(x=>x.kind==='CJournalQuestPhase')?.children[0]||q2.children.at(-1).children[0];if(mode==='completed')statuses.set(goal,JS_Success);else goal.children=[];g.refresh();g.frame();g.frame();g.frame();g.frame();g.select(1);g.frame();g.frame();g.confirm();g.frame();g.frame();assert.equal(events(g,'OnPlannerFocusCatalogueObjective').length,0);assert.equal(g.state().view.details.id,'journal:b');}});
check('actual native STORY tag passes collector browser details and focus unchanged',()=>{const {g}=fixture();questFixtures=[];entries.clear();const qtag="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476",otag="Follow Ciri's clues | 目标: étape";const q=catalogueQuest(qtag,[catalogueGoal(otag,JS_Active,[pin('pin-high')])]);q.children.unshift(group([description('actual native prose')]));tracked=q;g.open();g.frame();g.frame();g.frame();g.frame();assert.equal(g.state().view.selectedQuestId,'quest:'+qtag);assert.equal(g.state().view.selectedId,'journal:'+otag);assert.equal(g.state().view.details.questId,'quest:'+qtag);g.confirm();g.frame();g.frame();const request=events(g,'OnPlannerFocusCatalogueObjective').at(-1).args;assert.equal(request[0],'quest:'+qtag);assert.equal(request[1],'journal:'+otag);assert.equal(g.state().centers.length,1);assert.equal(tracked,q);});
check('opaque pipe-containing parent pairs cannot collide or reuse another mission prose',()=>{const {g}=fixture();questFixtures=[];entries.clear();const q1=catalogueQuest('A|journal:B',[catalogueGoal('C')]),q2=catalogueQuest('A',[catalogueGoal('B|journal:C')]);q1.children.unshift(group([description('ONE-PROSE')]));q2.children.unshift(group([description('TWO-PROSE')]));tracked=q1;g.open();g.frame();g.frame();g.frame();g.frame();assert.equal(g.state().quest.description,'PL:ONE-PROSE<br>');g.select(1);g.frame();g.frame();assert.equal(g.state().view.selectedQuestId,'quest:A');assert.equal(g.state().view.selectedId,'journal:B|journal:C');assert.equal(g.state().quest.description,'PL:TWO-PROSE<br>');assert.equal(tracked,q1);});
check('structural receipts correlate open query draw detail focus stale and close without native text',()=>{const {g}=opened();g.confirm();g.frame();g.frame();g.pin(ownedPin(g));g.close();const receipts=g.state().receipts;for(const stage of ['open_dispatch','configure_accepted','catalogue_dispatch','catalogue_receive','catalogue_accepted','draw_rows','details_dispatch','details_receive','details_accepted','focus_dispatch','focus_ack','focus_rejected','close'])assert.ok(receipts.some(line=>line.includes('|stage='+stage+'|')),stage);assert.ok(receipts.every(line=>line.startsWith('TRAVELER_JOURNAL_UI|')&&line.length<=512&&!/[\r\n\t\x00]/.test(line)));assert.ok(receipts.every(line=>!line.includes('title-')&&!line.includes('second-prose')&&!line.includes('quest:first')&&!line.includes('journal:a')));assert.ok(receipts.some(line=>line.includes('|reason=stale_or_invalid|')));});
check('receipt quota cannot be reset by foreign callbacks or idle frames and native failure text never leaks',()=>{const {g}=opened();holdDetails=true;g.confirm();g.frame();const st=g.state();g.receiveDetails({schemaVersion:1,requestId:st.detailRequest,context:st.detailContext,questId:st.view.selectedQuestId,id:st.view.selectedId,success:false,reason:'SECRET native quest tag/prose'});for(let i=0;i<200;i++)g.receive({requestId:2147483447+i,context:'foreign'});const receipts=g.state().receipts;const same=receipts.filter(line=>line.includes('|request='+st.detailRequest+'|'));assert.ok(same.length<=16);assert.ok(receipts.every(line=>!line.includes('SECRET')&&!line.includes('native_quest_tag')));const count=receipts.length;for(let i=0;i<100;i++){g.advance(1000);g.frame();}assert.equal(g.state().receipts.length,count);});
check('full known catalogue beyond64 retains late selected parent without itinerary additions',()=>{const {g,q1}=fixture();for(let i=0;i<100;i++){const n=catalogueGoal('extra'+i);n.parent=q1;q1.children[0].children.push(n);}g.open();g.frame();g.frame();g.frame();g.frame();assert.equal(g.state().data.length,102);g.select(101);g.frame();g.frame();assert.equal(g.state().view.selectedId,'journal:b');assert.equal(g.state().view.itineraryChanged,false);});
if(glueFailed)process.exit(1);console.log(JSON.stringify({gluePassed,glueFailed,nativeRuntime:false,nativeRendering:false}));
'''


def program(base,fragment):
    candidate,_,_=COMPOSER.compose(base,fragment)
    methods=COMPOSER.methods(candidate)
    selected=['wpShow','wpClose','wpConfirm','wpRequestData','wpRequestTick','wpNativeQuestChanged','wpFocusSelected','wpDrawDetailContext']
    return (DETAIL.PREAMBLE+DETAIL.transpile(DETAIL.OWNER_SOURCE.read_text())+DETAIL.transpile(DETAIL.SOURCE.read_text())+
            DETAIL.CAT.transpile(DETAIL.CAT.SOURCE.read_text())+BROWSER.transpile(BROWSER.SOURCE.read_text())+BOUNDARIES+
            FACTORY_BEFORE+as_js(fragment)+'\n'+'\n'.join(as_js(methods[name]) for name in selected)+native_pin_method(candidate)+FACTORY_AFTER+TESTS)


def run(base,fragment):
    with tempfile.TemporaryDirectory(prefix='traveler-journal-glue-') as directory:
        path=Path(directory)/'test.js';path.write_text(program(base,fragment))
        return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=40)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--mutations',action='store_true')
    args=parser.parse_args();base=args.baseline.read_text();fragment=FRAGMENT.read_text()
    result=run(base,fragment);print(result.stdout,end='')
    if result.returncode:print(result.stderr);raise SystemExit(result.returncode)
    candidate,unchanged,changed=COMPOSER.compose(base,fragment)
    assert 'wpSetText' in unchanged and 'wpEnsurePanel' in unchanged and 'wpHandleInput' in unchanged
    assert COMPOSER.methods(base,COMPOSER.ROUTE_METHODS,None)==COMPOSER.methods(candidate,COMPOSER.ROUTE_METHODS,None)
    assert 'for (var i:int=0; i<4; i++)' in COMPOSER.methods(candidate)['wpEnsurePanel']
    assert candidate.index('if(data && data.hasOwnProperty("travelerDetailRequestId")')<candidate.index('mcHubMap.disableAltHighlights();',candidate.index('public function tryShowingAPinFromList'))
    for malformed in [base+fragment,base.replace('public function tryShowingAPinFromList(data:Object)','public function renamedPinMethod(data:Object)')]:
        try:COMPOSER.compose(malformed,fragment)
        except ValueError:pass
        else:raise AssertionError('Invalid baseline accepted')
    locales=json.loads((ROOT/'source/planner-browser-locales.json').read_text());existing=json.loads((ROOT/'source/planner-locales.json').read_text())
    assert set(locales)==set(existing)
    assert all(set(copy)=={'noKnownObjectives','incompleteMission','dataUnavailable'} and all(isinstance(t,str) and t for t in copy.values()) for copy in locales.values())
    if args.mutations:
        mutations={
            'replay consumed focus':('wjFocusIntent = false;\n            wjFocusFeedback = located','wjFocusIntent = true;\n            wjFocusFeedback = located'),
            'ignore response parent pair':('data.travelerDetailQuestId !== wjDetailQuest || data.travelerDetailObjectiveId !== wjDetailObjective','false'),
            'skip loading map gate':('return wjLive && stage != null && wpOpen && wpReady && IsLayer(LAYER_HUB) && !m_loadingState','return wjLive && stage != null && wpOpen && wpReady && IsLayer(LAYER_HUB)'),
            'lose per-row parent context':('questName:item.questTitle','questName:wpData[0].questTitle'),
            'poll whole catalogue every frame':('wjLastTick = now;','wjLastTick = now;\n            wjRefreshWanted = true;'),
            'collide opaque parent pairs':('item.questId !== wjSelectedQuest || item.id !== wjSelectedObjective','item.questId + "|" + item.id !== wjSelectedQuest + "|" + wjSelectedObjective'),
            'drop upfront structural receipts':('trace("TRAVELER_JOURNAL_UI|stage="','if(false) trace("TRAVELER_JOURNAL_UI|stage="'),
            'remove receipt quota':('if(wjDiagnosticCount >= 16) return;','if(false) return;'),
        }
        for name,(before,after) in mutations.items():
            assert before in fragment,name;result=run(base,fragment.replace(before,after,1))
            assert result.returncode and 'FAIL ' in result.stdout and 'SyntaxError' not in result.stderr,name
            print('PASS mutation detects',name)
    print('PASS composition, native formatter/four-row/input preservation, localization coverage')


if __name__=='__main__':main()

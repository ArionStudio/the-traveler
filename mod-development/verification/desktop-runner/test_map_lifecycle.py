"""Execute actual helper + session WS with native menu/health boundary fixtures.
No native UI, scheduling, compiler or rendered pixels are proven by this test.
"""
from pathlib import Path
import re,subprocess,unittest
import test_session as session

SOURCE=Path(__file__).with_name('traveler_test_map_lifecycle.ws')


def transpile(source):
    start=source.index('@addMethod(CR4MapMenu)');end=source.index('@addMethod(CR4Game)',start)
    getter=source[start:end];source=source[:start]+source[end:]
    getter=session.BASE.transpile(getter)
    getter=re.sub(r':\s*bool(?=[\s,)\{])','',getter)
    getter=getter.replace('function TravelerTestMapConfigured()', 'function nativeMapConfigured(map)')
    getter=getter.replace('{\n    return', '{\n    const m_configUICalled=map.configured,m_menuState=map.state;\n    return',1)
    source=re.sub(r'\((CR4CommonMenu|CR4MapMenu)\)([\w.]+\([^()]*\))',r'cast("\1",\2)',source)
    source=source.replace("(CR4OverlayPopup)popupRef", 'cast("CR4OverlayPopup",popupRef)')
    program=session.transpile(session.SOURCE.read_text()+'\n'+source)
    program=re.sub(r':\s*CR4GuiManager(?=[\s,)\{])','',program)
    program=re.sub(r'\b(\d+\.\d+)f\b',r'\1',program)
    program=program.replace('traveler_test_end};','traveler_test_end,TravelerTestMapOpen,TravelerTestMapStatus,TravelerTestMapClose,traveler_test_map_open,traveler_test_map_status,traveler_test_map_close};')
    # Native boundary fixture simulates invalidated object handles; no production helper.
    program=program.replace('return {TravelerTestBegin','function nativeInvalidateSavedMenuHandles(){travelerTestMapRoot=null;travelerTestMapObject=null;}\nreturn {nativeInvalidateSavedMenuHandles,TravelerTestBegin')
    return getter+'\n'+program

BOUNDARIES=r'''
const EIAB_OpenMap=1;
class WSArray extends Array{Size(){return this.length;}Clear(){this.length=0;}}
function cast(kind,value){return value?.kind===kind?value:null;}
let gui,root,anyMenu,popups,popupObjects,onPopupVisible,onPopupAlpha,onPopupList,allowMap,dialog,onRequest,onHide,onRootRead,onConfigured,rootReads;
function newPopup(name,visible=true,alpha=1,kind=name==='OverlayPopup'?'CR4OverlayPopup':'CR4Popup'){return {kind,name,visible,alpha,flash:true,GetPopupName(){return this.name;},GetPopupFlash(){const p=this;return this.flash?{GetVisible(){if(onPopupVisible)onPopupVisible();return p.visible;},GetAlpha(){if(onPopupAlpha)onPopupAlpha();return p.alpha;}}:null;}};}
function GetGuiManager(){return gui;}
function IsDialogOrCutscenePlaying(){return dialog;}
function RequestMenuWithBackground(menu,background){assert.equal(menu,'MapMenu');assert.equal(background,'CommonMenu');assert.equal(root,null);assert.equal(anyMenu,false);calls.push(['RequestMenuWithBackground',menu,background]);if(onRequest)onRequest();}
function newMap(){return {kind:'CR4MapMenu',name:'MapMenu',configured:false,state:'None',child:null,
 GetMenuName(){return this.name;},GetSubMenu(){return this.child;},
 TravelerTestMapConfigured(){if(onConfigured){const f=onConfigured;onConfigured=null;f();}return nativeMapConfigured(this);},
 HideMenu(){calls.push(['HideMenu',this]);if(onHide)onHide();}};}
function newRoot(map=newMap()){return {kind:'CR4CommonMenu',name:'CommonMenu',child:map,GetMenuName(){return this.name;},GetSubMenu(){return this.child;}};}
function allocate(configured=true){root=newRoot();root.child.configured=configured;root.child.state=configured?'GlobalMap':'None';anyMenu=true;return root;}
const baseReset=reset;
reset=()=>{baseReset();root=null;anyMenu=false;popups=[];popupObjects={};onPopupVisible=null;onPopupAlpha=null;onPopupList=null;allowMap=true;dialog=false;onRequest=null;onHide=null;onRootRead=null;onConfigured=null;rootReads=0;
 gui={GetRootMenu(){rootReads++;if(onRootRead)onRootRead(rootReads);return root;},IsAnyMenu(){return anyMenu;},GetPopupList(out){if(onPopupList)onPopupList();out.push(...popups);},GetPopup(name){if(!popups.includes(name))return null;if(Object.hasOwn(popupObjects,name))return popupObjects[name];return popupObjects[name]=newPopup(name);},IsModalPopupShown(){return popups.includes('MessagePopup')||popups.includes('TutorialPopup');}};
 thePlayer.IsActionAllowed=()=>allowMap;};
function begin(){theGame.TravelerTestBegin(1);calls=[];logs=[];}
function open(){theGame.TravelerTestMapOpen(10);}
function claim(){open();allocate();theGame.TravelerTestMapStatus(10,11);}
function report(){return receipt();}
'''

CASES=[
('accepted request is not configured or ready',r'''begin();open();assert.deepEqual(calls,[['RequestMenuWithBackground','MapMenu','CommonMenu']]);assert.equal(report().phase,'requested');assert.equal(report().request_accepted,'true');assert.equal(report().configured,'false');assert.equal(report().ready,'false');assert.equal(report().render_verified,'false');assert.equal(report().keyboard_verified,'false');'''),
('no-session cannot open from foreign pause and lock',r'''pauseReasons.add(OWN);saveLocks.add(99);open();assert.equal(report().reason,'owned_lock_unavailable');assert.deepEqual(calls,[]);'''),
('invalid and repeated open never resubmit',r'''begin();theGame.TravelerTestMapOpen(0);assert.equal(report().reason,'invalid_request');open();open();assert.equal(report().reason,'stale_request');assert.equal(calls.length,1);theGame.TravelerTestMapOpen(12);assert.equal(report().reason,'transition_pending');assert.equal(calls.length,1);'''),
('existing map commonmenu foreignroot or inconsistent menu rejected',r'''for(const variant of ['map','common','foreign','flag','rootonly']){reset();begin();if(variant==='map')allocate();if(variant==='common'){root=newRoot(null);anyMenu=true;}if(variant==='foreign'){root={kind:'other'};anyMenu=true;}if(variant==='flag')anyMenu=true;if(variant==='rootonly')root=newRoot(null);open();assert.equal(report().reason,'existing_menu');assert.deepEqual(calls,[]);}'''),
('popups action dialog and health guards prevent transition',r'''for(const change of [()=>popups=['TutorialPopup'],()=>allowMap=false,()=>dialog=true,()=>fading=true,()=>thePlayer.alive=false,()=>loadStatus=LOAD_Loading,()=>pauseReasons.clear(),()=>saveLocks.clear(),()=>world=setWorld('other')]){reset();begin();change();open();assert.equal(report().phase,'rejected');assert.deepEqual(calls,[]);}'''),
('pending and allocated configured status distinguished',r'''begin();open();theGame.TravelerTestMapStatus(10,11);assert.equal(report().phase,'pending');allocate(false);theGame.TravelerTestMapStatus(10,12);assert.equal(report().phase,'allocated');root.child.configured=true;root.child.state='GlobalMap';theGame.TravelerTestMapStatus(10,13);assert.equal(report().phase,'configured');assert.equal(report().configured,'true');assert.equal(report().ready,'false');'''),
('getter reads actual inherited configuration and state',r'''const m=newMap();assert.equal(nativeMapConfigured(m),false);m.configured=true;assert.equal(nativeMapConfigured(m),false);m.state='GlobalMap';assert.equal(nativeMapConfigured(m),true);m.configured=false;assert.equal(nativeMapConfigured(m),false);'''),
('foreign token status and close cannot claim or close',r'''begin();claim();let before=calls.length;theGame.TravelerTestMapStatus(9,12);assert.equal(report().reason,'foreign_transition');theGame.TravelerTestMapClose(9,13);assert.equal(report().reason,'foreign_transition');assert.equal(calls.length,before);'''),
('close requires prior explicit handle claim',r'''begin();open();allocate();theGame.TravelerTestMapClose(10,11);assert.equal(report().reason,'owned_root_unavailable');assert.equal(calls.length,1);'''),
('unconfigured map cannot close',r'''begin();open();allocate(false);theGame.TravelerTestMapStatus(10,11);theGame.TravelerTestMapClose(10,12);assert.equal(report().reason,'map_not_configured');assert.equal(calls.length,1);'''),
('normal close exact owned map never root generic close',r'''begin();claim();let exact=root.child;onHide=()=>{root=null;anyMenu=false;};theGame.TravelerTestMapClose(10,12);assert.deepEqual(calls.map(x=>x[0]),['RequestMenuWithBackground','HideMenu']);assert.equal(calls[1][1],exact);assert.equal(report().phase,'closing');assert.equal(report().ready,'false');theGame.TravelerTestMapStatus(10,13);assert.equal(report().phase,'closed');assert.equal(pauseReasons.has(OWN),true);assert.equal(saveLocks.has(71),true);theGame.TravelerTestMapOpen(14);assert.equal(calls.filter(x=>x[0]==='RequestMenuWithBackground').length,2);'''),
('repeat close no native replay while closing',r'''begin();claim();theGame.TravelerTestMapClose(10,12);theGame.TravelerTestMapClose(10,13);assert.equal(report().reason,'close_pending');assert.equal(calls.filter(x=>x[0]==='HideMenu').length,1);'''),
('same name replacement root or map rejected',r'''for(const change of [()=>root=newRoot(),()=>{root.child=newMap();root.child.configured=true;root.child.state='GlobalMap';}]){reset();begin();claim();change();const before=calls.length;theGame.TravelerTestMapClose(10,12);assert.equal(report().phase,'rejected');assert.equal(calls.length,before);theGame.TravelerTestMapStatus(10,13);assert.equal(report().phase,'rejected');}'''),
('nested or foreign child never claimed',r'''for(const change of [()=>root.child={kind:'other'},()=>root.child.child={kind:'other'},()=>root.name='other',()=>root.child.name='other']){reset();begin();open();allocate();change();theGame.TravelerTestMapStatus(10,11);assert.equal(report().phase,'rejected');theGame.TravelerTestMapClose(10,12);assert.equal(report().phase,'rejected');assert.equal(calls.length,1);}'''),
('replaced GUI world or session lock rejected',r'''for(const change of [()=>gui={...gui},()=>world=setWorld(),()=>theGame.TravelerTestEnd(2)]){reset();begin();claim();change();let n=calls.length;theGame.TravelerTestMapClose(10,12);assert.equal(report().phase,'rejected');assert.equal(calls.length,n);theGame.TravelerTestMapStatus(10,13);assert.equal(report().phase,'rejected');}'''),
('close with popup or health loss refuses mutation',r'''for(const change of [()=>popups=['other'],()=>thePlayer.alive=false,()=>pauseReasons.clear(),()=>saveLocks.clear(),()=>fading=true]){reset();begin();claim();change();let n=calls.length;theGame.TravelerTestMapClose(10,12);assert.equal(report().phase,'rejected');assert.equal(calls.length,n);}'''),
('reentrant open during native request cannot duplicate',r'''begin();onRequest=()=>theGame.TravelerTestMapOpen(12);open();assert.equal(calls.length,1);assert.equal(report().phase,'unknown');assert.equal(report().reason,'context_changed_during_request');'''),
('reentrant context change during open getter rejected',r'''begin();onRootRead=n=>{if(n===1)theGame.TravelerTestEnd(2);};open();assert.equal(report().phase,'rejected');assert.ok(!calls.some(x=>x[0]==='RequestMenuWithBackground'));'''),
('status native getter newer request blocks stale commit',r'''begin();open();allocate();onConfigured=()=>theGame.TravelerTestMapStatus(10,12);theGame.TravelerTestMapStatus(10,11);assert.equal(report().reason,'context_changed');theGame.TravelerTestMapClose(10,13);assert.equal(report().phase,'closing');'''),
('close getter replacing map cannot hide stale object',r'''begin();claim();onConfigured=()=>root.child=newMap();theGame.TravelerTestMapClose(10,12);assert.equal(report().phase,'rejected');assert.equal(calls.filter(x=>x[0]==='HideMenu').length,0);'''),
('reentrant close is rejected before duplicate HideMenu',r'''begin();claim();onHide=()=>theGame.TravelerTestMapClose(10,13);theGame.TravelerTestMapClose(10,12);assert.equal(calls.filter(x=>x[0]==='HideMenu').length,1);'''),
('closing status never adopts foreign menu or clears pending',r'''begin();claim();theGame.TravelerTestMapClose(10,12);root={kind:'foreign'};theGame.TravelerTestMapStatus(10,13);assert.equal(report().reason,'root_mismatch');root=null;anyMenu=false;theGame.TravelerTestMapStatus(10,14);assert.equal(report().phase,'closed');'''),
('status root absent then appears before commit cannot clear ownership',r'''begin();claim();theGame.TravelerTestMapClose(10,12);root=null;anyMenu=false;let n=0;onRootRead=()=>{if(++n===3)allocate();};theGame.TravelerTestMapStatus(10,13);assert.equal(report().phase,'rejected');theGame.TravelerTestMapOpen(14);assert.equal(report().reason,'transition_pending');'''),
('popup appearing during final open root reads prevents submission',r'''begin();onRootRead=n=>{if(n===1)popups=['ForeignPopup'];};open();assert.equal(report().reason,'popup_present');assert.equal(calls.length,0);'''),
('popup appearing after initial close scan prevents hide',r'''begin();claim();rootReads=0;onRootRead=n=>{if(n===2)popups=['ForeignPopup'];};theGame.TravelerTestMapClose(10,12);assert.equal(report().reason,'popup_present');assert.equal(calls.filter(x=>x[0]==='HideMenu').length,0);'''),
('manual disappearance is rejected instead of initial pending',r'''begin();claim();root=null;anyMenu=false;theGame.TravelerTestMapStatus(10,12);assert.equal(report().reason,'owned_root_disappeared');theGame.TravelerTestMapOpen(13);assert.equal(report().reason,'transition_pending');assert.equal(calls.length,1);'''),
('invalidated saved handles cannot adopt replacement same-name menu',r'''begin();claim();theGame.nativeInvalidateSavedMenuHandles();allocate();theGame.TravelerTestMapStatus(10,12);assert.equal(report().reason,'root_replaced');theGame.TravelerTestMapClose(10,13);assert.equal(report().reason,'owned_root_unavailable');assert.equal(calls.filter(x=>x[0]==='HideMenu').length,0);'''),
('claimed child disappearance remains unavailable unless own close pending',r'''begin();claim();root.child=null;theGame.TravelerTestMapStatus(10,12);assert.equal(report().reason,'owned_map_disappeared');'''),
('diagnostics bounded correlated no health or render overclaim',r'''begin();open();allocate();theGame.traveler_test_map_status(10,11);theGame.traveler_test_map_close(10,12);for(const line of logs){assert.ok(line.length<500);assert.ok(!/[\r\n]/.test(line));assert.match(line,/\|ready=false\|render_verified=false\|keyboard_verified=false$/);}assert.equal(report().request_token,'12');assert.equal(report().map_token,'10');assert.equal(report().source_token,'native-map-lifecycle-v1');'''),
('persistent typed OverlayPopup does not prevent stock map open or close',r'''begin();popups=['OverlayPopup'];open();assert.equal(report().phase,'requested');allocate();theGame.TravelerTestMapStatus(10,11);theGame.TravelerTestMapClose(10,12);assert.equal(report().phase,'closing');assert.deepEqual(calls.map(x=>x[0]),['RequestMenuWithBackground','HideMenu']);assert.ok(logs.some(x=>x.includes('category=overlay')&&x.includes('blocking=false')));'''),
('unknown hidden and transparent popup stays blocking without modal-state proof',r'''for(const visible of [false,true]){reset();begin();popups=['OtherPopup'];popupObjects.OtherPopup=newPopup('OtherPopup',visible,0);open();assert.equal(report().phase,'rejected');assert.equal(report().reason,'popup_present');assert.deepEqual(calls,[]);}'''),
('stock modal API blocks independently of names snapshot',r'''begin();gui.IsModalPopupShown=()=>true;open();assert.equal(report().reason,'popup_present');assert.deepEqual(calls,[]);'''),
('stock Message and Tutorial modal existence remain blocking even hidden',r'''for(const name of ['MessagePopup','TutorialPopup']){reset();begin();popups=[name];popupObjects[name]=newPopup(name,false,0);open();assert.equal(report().reason,'popup_present');assert.deepEqual(calls,[]);}'''),
('unknown popup state missing instance flash invalid alpha or wrong name fails closed',r'''for(const change of [()=>popupObjects.OtherPopup=null,()=>popupObjects.OtherPopup.flash=false,()=>popupObjects.OtherPopup.alpha=NaN,()=>popupObjects.OtherPopup.alpha=-1,()=>popupObjects.OtherPopup.alpha=101,()=>popupObjects.OtherPopup.name='OtherName']){reset();begin();popups=['OtherPopup'];popupObjects.OtherPopup=newPopup('OtherPopup',false);change();open();assert.equal(report().phase,'rejected');assert.deepEqual(calls,[]);assert.ok(report().reason.startsWith('popup_state_'));}'''),
('OverlayPopup exception requires exact native subtype not name alone',r'''begin();popups=['OverlayPopup'];popupObjects.OverlayPopup=newPopup('OverlayPopup',true,1,'CR4Popup');open();assert.equal(report().reason,'popup_state_unavailable');assert.deepEqual(calls,[]);'''),
('popup membership bound rejects before native instance reads',r'''begin();popups=Array.from({length:33},(_,i)=>'Hidden'+i);open();assert.equal(report().reason,'popup_list_bound');assert.deepEqual(calls,[]);assert.equal(Object.keys(popupObjects).length,0);'''),
('popup introduced by final modal getter is caught before commit',r'''begin();popups=['OverlayPopup'];let reads=0;gui.IsModalPopupShown=()=>{if(++reads===4)popups.push('ForeignPopup');return false;};open();assert.equal(report().phase,'rejected');assert.equal(report().reason,'popup_state_changed');assert.deepEqual(calls,[]);'''),
('popup introduced during visibility read fails final membership check',r'''begin();popups=['OverlayPopup'];onPopupVisible=()=>{onPopupVisible=null;popups.push('ForeignPopup');};open();assert.equal(report().reason,'popup_state_changed');assert.deepEqual(calls,[]);'''),
('late visible popup after initial scan is caught before close dispatch',r'''begin();popups=['OverlayPopup'];claim();rootReads=0;onRootRead=n=>{if(n===2)popups.push('OtherPopup');};theGame.TravelerTestMapClose(10,12);assert.equal(report().reason,'popup_present');assert.equal(calls.filter(x=>x[0]==='HideMenu').length,0);'''),
('popup visibility getter ending session cannot bypass caller commit fence',r'''begin();popups=['OverlayPopup'];onPopupVisible=()=>{onPopupVisible=null;theGame.TravelerTestEnd(2);};open();assert.equal(report().phase,'rejected');assert.ok(!calls.some(x=>x[0]==='RequestMenuWithBackground'));'''),
('no-game command all receipts false with own correlation',r'''let s=theGame;theGame=null;s.traveler_test_map_open(10);assert.equal(report().reason,'no_game');s.traveler_test_map_status(10,11);assert.equal(report().request_token,'11');s.traveler_test_map_close(10,12);assert.equal(report().request_token,'12');assert.equal(report().ready,'false');assert.deepEqual(calls,[]);'''),
]


class MapLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=session.PREAMBLE+transpile(SOURCE.read_text())+'\n'+BOUNDARIES
    def run_case(self,code,program=None):
        script=(self.program if program is None else program)+'\nreset();'+code
        result=subprocess.run(['node','-e',script],text=True,capture_output=True)
        if result.returncode and "SyntaxError" in result.stderr:
            raise RuntimeError("Translator/native mutant syntax is not behavioral evidence: "+result.stderr)
        self.assertEqual(result.returncode,0,result.stderr)
    def test_mutation_existing_menu_guard_detected(self):
        source=SOURCE.read_text().replace('gui.IsAnyMenu() || gui.GetRootMenu()', 'false')
        program=session.PREAMBLE+transpile(source)+'\n'+BOUNDARIES
        with self.assertRaises(AssertionError):self.run_case(CASES[3][1],program)
    def test_mutation_exact_owned_map_guard_detected(self):
        source=SOURCE.read_text().replace('mapMenu != travelerTestMapObject || ','')
        program=session.PREAMBLE+transpile(source)+'\n'+BOUNDARIES
        with self.assertRaises(AssertionError):self.run_case(CASES[12][1],program)
    def test_mutation_missing_claim_latch_is_detected(self):
        source=SOURCE.read_text().replace('travelerTestMapClaimed && root != travelerTestMapRoot','travelerTestMapRoot && root != travelerTestMapRoot').replace('travelerTestMapClaimed && mapMenu != travelerTestMapObject','travelerTestMapObject && mapMenu != travelerTestMapObject')
        program=session.PREAMBLE+transpile(source)+'\n'+BOUNDARIES
        code=next(code for name,code in CASES if name.startswith('invalidated saved handles'))
        with self.assertRaises(AssertionError):self.run_case(code,program)

    def test_mutation_popup_name_only_exception_is_detected(self):
        source=SOURCE.read_text().replace('if (category == "overlay" && !overlayRef) reason = "popup_state_unavailable";', 'if (false) reason = "popup_state_unavailable";')
        program=session.PREAMBLE+transpile(source)+'\n'+BOUNDARIES
        code=next(code for name,code in CASES if name.startswith('OverlayPopup exception'))
        with self.assertRaises(AssertionError):self.run_case(code,program)

    def test_mutation_hidden_unknown_popup_allow_is_detected(self):
        source=SOURCE.read_text().replace('else if (category == "overlay")','else if (category == "overlay" || !visible)')
        program=session.PREAMBLE+transpile(source)+'\n'+BOUNDARIES
        code=next(code for name,code in CASES if name.startswith('unknown hidden'))
        with self.assertRaises(AssertionError):self.run_case(code,program)

    def test_mutation_stock_modal_guard_is_detected(self):
        source=SOURCE.read_text().replace('if (gui.IsModalPopupShown())','if (false)')
        program=session.PREAMBLE+transpile(source)+'\n'+BOUNDARIES
        code=next(code for name,code in CASES if name.startswith('stock modal API'))
        with self.assertRaises(AssertionError):self.run_case(code,program)

    def test_mutation_final_close_scan_is_detected(self):
        source=SOURCE.read_text().replace('reason = TravelerTestMapPopupReason(gui, request_token, "close_final");','reason = "";')
        program=session.PREAMBLE+transpile(source)+'\n'+BOUNDARIES
        code=next(code for name,code in CASES if name.startswith('late visible popup'))
        with self.assertRaises(AssertionError):self.run_case(code,program)

    def test_mutation_ready_overclaim_detected(self):
        source=SOURCE.read_text().replace('|ready=false|render_verified=false|keyboard_verified=false','|ready=true|render_verified=false|keyboard_verified=false')
        program=session.PREAMBLE+transpile(source)+'\n'+BOUNDARIES
        with self.assertRaises(AssertionError):self.run_case(CASES[0][1],program)

for index,(name,code) in enumerate(CASES):
    def method(self,code=code):self.run_case(code)
    method.__doc__=name;setattr(MapLifecycleTests,f'test_case_{index:02d}',method)

if __name__=='__main__':unittest.main()

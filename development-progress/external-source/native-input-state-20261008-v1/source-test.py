"""Actual WS observation with existing session/map decision code and mocked natives.
This does not prove native compilation, mouse capture or rendered input.
"""
import re, subprocess, unittest
from pathlib import Path
import test_map_lifecycle as maps

SOURCE=Path(__file__).with_name('traveler_input_state.ws')

def program(source=None):
    source=SOURCE.read_text() if source is None else source
    code=maps.transpile(maps.SOURCE.read_text()+'\n'+source)
    code=re.sub(r':\s*CInputManager(?=[\s,)\{])','',code)
    code=re.sub(r':\s*CR4Game(?=[\s,)\{])','',code)
    code=code.replace('traveler_test_map_close};','traveler_test_map_close,TravelerInputState,traveler_probe_input_state};')
    return maps.session.PREAMBLE+code+maps.BOUNDARIES+r'''
let theInput,activePause,gameActive,readHook;
function IsActive(){return gameActive;}
function IsActivelyPaused(){return activePause;}
const previousReset=reset;
reset=()=>{previousReset();gameActive=true;activePause=false;readHook=null;
theInput={context:'EMPTY_CONTEXT',device:'keyboardmouse',pc:true,pad:false,mouse:true,
 GetContext(){return this.context;},GetLastUsedDeviceName(){return this.device;},
 LastUsedPCInput(){return this.pc;},LastUsedGamepad(){return this.pad;},
 IsMousePresent(){if(readHook)readHook();return this.mouse;}};
gui.mouseCursorRequestStack=1;};
function diagnostic(){theGame.traveler_probe_input_state(101,10);return receipt();}
function protectedMap(){begin();claim();root.m_contextInputBlocked=false;calls=[];logs=[];}
'''

CASES=[
 ('exact paused map snapshot performs no native writes',r'''protectedMap();const r=diagnostic();assert.equal(r.success,'true');assert.equal(r.game_active,'true');assert.equal(r.active_pause,'false');assert.equal(r.input_context,'EMPTY_CONTEXT');assert.equal(r.device,'keyboardmouse');assert.equal(r.cursor_requests,'1');assert.deepEqual(calls,[]);assert.ok(pauseReasons.has(OWN));assert.ok(saveLocks.has(71));assert.equal(r.input_verified,'false');assert.equal(r.cursor_verified,'false');assert.equal(r.mutation,'false');'''),
 ('game inactive/device/pause/block flags retained without corrective writes',r'''protectedMap();gameActive=false;activePause=true;theInput.pc=false;theInput.pad=true;theInput.mouse=false;theInput.device='ps5';root.m_contextInputBlocked=true;gui.mouseCursorRequestStack=0;const r=diagnostic();assert.equal(r.success,'true');assert.equal(r.game_active,'false');assert.equal(r.active_pause,'true');assert.equal(r.pc_input,'false');assert.equal(r.gamepad_input,'true');assert.equal(r.mouse_present,'false');assert.equal(r.context_blocked,'true');assert.equal(r.cursor_requests,'0');assert.deepEqual(calls,[]);'''),
 ('invalid tokens refuse reads',r'''protectedMap();readHook=()=>{throw Error('must not read');};for(const pair of [[0,10],[101,0],[-1,10]]){theGame.TravelerInputState(...pair);assert.equal(receipt().reason,'invalid_request');}assert.deepEqual(calls,[]);'''),
 ('unclaimed foreign and stale map refused',r'''begin();open();allocate();diagnostic();assert.equal(receipt().reason,'map_not_owned');theGame.TravelerTestMapStatus(10,11);theGame.TravelerInputState(101,11);assert.equal(receipt().reason,'map_not_owned');'''),
 ('same name replacement root and map cannot be observed as owned',r'''for(const change of [()=>root=newRoot(),()=>{root.child=newMap();root.child.configured=true;root.child.state='GlobalMap';}]){reset();protectedMap();change();assert.equal(diagnostic().success,'false');assert.deepEqual(calls,[]);}'''),
 ('missing input and unconfigured map fail closed',r'''protectedMap();theInput=null;assert.equal(diagnostic().reason,'input_unavailable');reset();protectedMap();root.child.configured=false;assert.equal(diagnostic().reason,'map_not_configured');'''),
 ('lost pause/lock/death/closeprepared not reported healthy',r'''for(const change of [()=>pauseReasons.clear(),()=>saveLocks.clear(),()=>thePlayer.alive=false,()=>theGame.TravelerTestPrepareClose(102)]){reset();protectedMap();change();calls=[];assert.equal(diagnostic().success,'false');assert.deepEqual(calls,[]);}'''),
 ('late input getter replacing map rejects rather than emitting old flags',r'''protectedMap();readHook=()=>{root=newRoot();};assert.equal(diagnostic().reason,'context_changed');assert.deepEqual(calls,[]);'''),
 ('late input getter closing map retires observation',r'''protectedMap();readHook=()=>{readHook=null;theGame.TravelerTestMapClose(10,12);};assert.equal(diagnostic().success,'false');assert.equal(calls.filter(x=>x[0]==='HideMenu').length,1);'''),
 ('late root getter replaces input object fails final fence',r'''protectedMap();onRootRead=n=>{if(n===rootReads)theInput={...theInput};};assert.equal(diagnostic().reason,'context_changed');assert.deepEqual(calls,[]);'''),
 ('arbitrary names only emit redacted label and bounded length',r'''protectedMap();theInput.context='bad|success=true\r\n';theInput.device='z'.repeat(10000);const r=diagnostic();assert.equal(r.input_context,'other');assert.equal(r.device,'other');assert.equal(r.device_length,'10000');assert.equal(r.success,'true');assert.ok(logs.at(-1).length<800);assert.deepEqual(calls,[]);'''),
 ('no-game retains correlation and no native writes',r'''protectedMap();let old=theGame;theGame=null;old.traveler_probe_input_state(101,10);assert.equal(receipt().reason,'no_game');assert.equal(receipt().request_token,'101');assert.equal(receipt().map_token,'10');assert.deepEqual(calls,[]);'''),
 ('late native input getter replacing game rejects observation',r'''protectedMap();let old=theGame;readHook=()=>{theGame={};};old.traveler_probe_input_state(101,10);assert.equal(receipt().reason,'context_changed');assert.equal(receipt().success,'false');assert.deepEqual(calls,[]);'''),
]

class InputStateTests(unittest.TestCase):
    def check(self,code,source=None):
        result=subprocess.run(['node','-e',program(source)+'\nreset();'+code],capture_output=True,text=True,timeout=10)
        if 'SyntaxError' in result.stderr:raise RuntimeError(result.stderr)
        self.assertEqual(result.returncode,0,result.stderr)
    def test_native_import_signatures_and_receiver_types(self):
        root=Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts')
        engine=(root/'engine/game.ws').read_text();inp=(root/'game/inputManager.ws').read_text();gui=(root/'game/gui/r4guimanager.ws').read_text();common=(root/'game/gui/menus/commonMenu.ws').read_text()
        for name in ['IsActive','IsActivelyPaused']:self.assertRegex(engine,rf'import final function {name}\(\s*\)\s*:\s*bool')
        for name,result in [('GetContext','name'),('GetLastUsedDeviceName','name'),('LastUsedPCInput','bool'),('LastUsedGamepad','bool')]:self.assertRegex(inp,rf'import final function {name}\(\s*\)\s*:\s*{result}')
        self.assertIn('function IsMousePresent() : bool',inp)
        self.assertRegex(gui,r'public var mouseCursorRequestStack\s*:\s*int')
        self.assertRegex(common,r'public var m_contextInputBlocked\s*:\s*bool')
        self.assertIn('var input : CInputManager;',SOURCE.read_text())
        self.assertNotRegex(SOURCE.read_text(),r'\b(?:Pause|Unpause|ToggleInput|MoveMouseTo|ClearIgnoredInput|RequestMouseCursor|HideMenu|ReleaseNoSaveLock|SetContext)\s*\(')
    def test_missing_final_map_fence_mutant(self):
        src=SOURCE.read_text().replace('currentRoot != root || currentMap != mapMenu || ','')
        with self.assertRaises(AssertionError):self.check(CASES[7][1],src)
    def test_missing_claim_guard_mutant(self):
        src=SOURCE.read_text().replace(' || !travelerTestMapClaimed','')
        with self.assertRaises(AssertionError):self.check(CASES[3][1],src)
    def test_raw_context_log_mutant(self):
        src=SOURCE.read_text().replace('contextName = TravelerInputStateLabel(contextName);','')
        with self.assertRaises(AssertionError):self.check(CASES[10][1],src)
    def test_missing_game_guard_mutant(self):
        src=SOURCE.read_text().replace('theGame != observedGame || ','')
        with self.assertRaises(AssertionError):self.check(CASES[12][1],src)

for i,(name,code) in enumerate(CASES):
    def test(self,code=code):self.check(code)
    test.__doc__=name;setattr(InputStateTests,'test_case_%02d'%i,test)

if __name__=='__main__':unittest.main()

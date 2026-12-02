#!/usr/bin/env python3
"""Execute actual preference bridge/core WS with native boundary fixtures.
No native compiler, GUI, native disk persistence or transport proof.
"""
import importlib.util,re,subprocess,sys,tempfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_run_preferences_bridge.ws'
spec=importlib.util.spec_from_file_location('preferences_checkpoint',ROOT/'test-checkpoint-state.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)

def transpile(source):
    for match in reversed(list(re.finditer(r'@addMethod\(CR4MapMenu\)\s*(?:function|event)\s+\w+[^\{]+\{',source))):
        start=match.end();end=start;depth=1
        while depth:
            depth+=(source[end]=='{')-(source[end]=='}');end+=1
        source=source[:start]+re.sub(r'\bthis\b','mapFixture',source[start:end])+source[end:]
    source=source.replace('(CR4Menu)menu.GetSubMenu()','menu.GetSubMenu()')
    return C.transpile(source)

FIXTURE=r'''
var m_menuState='GlobalMap',m_configUICalled=true;
let preferencePublishHook,preferenceBuildHook,preferenceReadHook;
const preferencesBaseReset=reset,preferenceStorageBase=GetMenuFlashValueStorage;
GetMenuFlashValueStorage=function(){const s=preferenceStorageBase();return {CreateTempFlashObject(){if(preferenceBuildHook){let h=preferenceBuildHook;preferenceBuildHook=null;h();}return s.CreateTempFlashObject();},SetFlashObject(k,v){s.SetFlashObject(k,v);if(preferencePublishHook){let h=preferencePublishHook;preferencePublishHook=null;h();}}};};
reset=function(){preferencesBaseReset();travelerRunPreferencesLastRequest=travelerRunPreferencesReadRequest=travelerRunPreferencesReadLoad=travelerRunPreferencesReadRevision=travelerRunPreferencesGeneration=0;travelerRunPreferencesReadReady=travelerRunPreferencesActive=false;travelerRunPreferencesOwner='';m_menuState='GlobalMap';m_configUICalled=true;preferenceBuildHook=preferencePublishHook=preferenceReadHook=null;
 Object.assign(mapFixture,{TravelerRunPreferencesIntentCurrent,TravelerRunPreferencesNativeCurrent,TravelerRunPreferencesReserve,TravelerRunPreferencesPublish});
 Object.assign(gameFixture,{TravelerPlannerCheckpointApplyPreferencesFromMap,TravelerPlannerCheckpointRead(){if(preferenceReadHook){let h=preferenceReadHook;preferenceReadHook=null;h();}return TravelerPlannerCheckpointRead();}});
};
const defaults='1|5|0|0|0|1|1|1|0|0|0';
function setup(){twoGoals();initialize();add();add('q','b');}
function readPrefs(id=1){OnPlannerReadRunPreferences(id,travelerJournalBrowserOwner,travelerJournalBrowserGeneration);return publications.filter(x=>x.event==='map.planner.run.preferences').at(-1)?.data;}
function applyPrefs(payload='0|8|1|2500|3|0|0|0|1|1|1',id=2,read=1,load=travelerPlannerCheckpointLoadSerial,rev=travelerPlannerCheckpointRevision){OnPlannerApplyRunPreferences(id,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,read,load,rev,payload);return publications.filter(x=>x.event==='map.planner.run.preferences').at(-1)?.data;}
function cancelPrefs(id=travelerRunPreferencesLastRequest){OnPlannerCancelRunPreferences(id,travelerJournalBrowserOwner,travelerJournalBrowserGeneration);}
'''
TESTS=r'''
test('canonical eleven fields preserve exact declared defaults',()=>{let r=traveler_planner_preferences_parse(defaults);assert.equal(r.valid,true);assert.deepEqual(r.preferences,traveler_planner_run_preferences_default());});
test('invalid payload types/ranges fail closed without changes',()=>{for(const payload of ['',defaults+'|0','|'+defaults,defaults+'|','01|5|0|0|0|1|1|1|0|0|0','2|5|0|0|0|1|1|1|0|0|0','1|-5|0|0|0|1|1|1|0|0|0','1|5.0|0|0|0|1|1|1|0|0|0','1|101|0|0|0|1|1|1|0|0|0','1|5|1|0|0|1|1|1|0|0|0','1|5|0|1000001|0|1|1|1|0|0|0','1|5|0|0|4|1|1|1|0|0|0','1|5|0|0|0|1|1|1|0|2|0',defaults.replace('5',' 5'),defaults.replace('5','５')])assert.equal(traveler_planner_preferences_parse(payload).valid,false,payload);});
test('read returns all typed preferences without initializing natural list',()=>{twoGoals();loadStart(true);let before=savedFields();let d=readPrefs();assert.equal(d.success,true);assert.equal(d.kind,'read');assert.equal(d.requestId,1);assert.equal(d.applied,false);assert.equal(d.levelMargin,5);assert.equal(d.respectLevels,true);assert.equal(d.checkpointRevision,0);assert.deepEqual(savedFields(),before);assert.equal(travelerRunPreferencesActive,false);assert.equal(travelerRunPreferencesReadReady,true);});
test('explicit apply changes only preferences/revision and preserves selected order and association',()=>{setup();associated();let order=members(),before=savedFields(),d=readPrefs();let result=applyPrefs();assert.equal(result.success,true);assert.equal(result.applied,true);assert.equal(result.kind,'apply');assert.equal(result.levelMargin,8);assert.equal(result.fastTravelThresholdMetres,2500);assert.equal(result.allowMeditation,false);assert.equal(travelerPlannerCheckpointRevision,before.travelerPlannerCheckpointRevision+1);assert.deepEqual(members(),order);let after=savedFields();delete before.travelerPlannerCheckpointPreferences;delete after.travelerPlannerCheckpointPreferences;delete before.travelerPlannerCheckpointRevision;delete after.travelerPlannerCheckpointRevision;assert.deepEqual(after,before);});
test('replayed apply or newer apply without fresh read cannot change saved state',()=>{setup();readPrefs();applyPrefs();let after=savedFields(),n=publications.length;applyPrefs(defaults,2);assert.equal(publications.length,n);applyPrefs(defaults,3);assert.equal(publications.at(-1).data.reason,'read_snapshot_mismatch');assert.deepEqual(savedFields(),after);});
test('cancelled draft and foreign read nonce cannot write',()=>{for(const mode of ['cancel','nonce']){reset();setup();readPrefs();let before=savedFields();if(mode==='cancel')cancelPrefs(1);applyPrefs(defaults,2,mode==='nonce'?99:1);assert.deepEqual(savedFields(),before);assert.equal(publications.at(-1).data.success,false);}});
test('old generation read authority cannot be reused in reopened browser',()=>{setup();readPrefs();const before=savedFields();travelerJournalBrowserGeneration++;applyPrefs();assert.deepEqual(savedFields(),before);assert.equal(publications.at(-1).data.reason,'read_snapshot_mismatch');});
test('changed checkpoint revision rejects draft rather than overwriting newer selection',()=>{setup();const d=readPrefs();remove('q','b');const before=savedFields();applyPrefs(defaults,2,1,d.checkpointLoadSerial,d.checkpointRevision);assert.deepEqual(savedFields(),before);assert.equal(publications.at(-1).data.reason,'stale_checkpoint');});
test('invalid preferences leave exact saved fields unchanged and consume draft',()=>{setup();readPrefs();let before=savedFields();applyPrefs('1|5|1|0|0|1|1|1|0|0|0');assert.equal(publications.at(-1).data.reason,'invalid_preferences');assert.equal(travelerRunPreferencesReadReady,false);assert.deepEqual(savedFields(),before);});
test('foreign binding no current map or missing player cannot publish or apply',()=>{for(const mode of ['owner','generation','map','player']){reset();setup();let before=savedFields();if(mode==='map')guiFixture.GetRootMenu=()=>null;if(mode==='player')thePlayer=null;OnPlannerReadRunPreferences(1,mode==='owner'?'foreign':travelerJournalBrowserOwner,travelerJournalBrowserGeneration+(mode==='generation'?1:0));assert.equal(publications.length,0);assert.deepEqual(savedFields(),before);}});
test('cancellation at final native facts read prevents commit',()=>{setup();readPrefs();const before=savedFields();factReadHook=()=>{factReadHook=null;cancelPrefs(2);};applyPrefs();assert.deepEqual(savedFields(),before);assert.equal(publications.length,1);});
test('checkpoint load during final facts read prevents commit',()=>{setup();readPrefs();let before=savedFields();factReadHook=()=>{factReadHook=null;OnGameStarting(true);};applyPrefs();assert.deepEqual(savedFields(),before);assert.equal(publications.length,1);});
test('new read during old native fact query survives and old apply cannot commit',()=>{setup();readPrefs();const before=savedFields();factReadHook=()=>{factReadHook=null;readPrefs(3);};applyPrefs();assert.deepEqual(savedFields(),before);assert.equal(travelerRunPreferencesReadRequest,3);assert.equal(travelerRunPreferencesReadReady,true);assert.equal(publications.at(-1).data.requestId,3);});
test('new read during old read getter cannot be overwritten',()=>{setup();preferenceReadHook=()=>readPrefs(2);readPrefs(1);assert.equal(travelerRunPreferencesReadRequest,2);assert.equal(publications.length,1);assert.equal(publications[0].data.requestId,2);});
test('publication callback newer read remains active without trailing cleanup',()=>{setup();preferencePublishHook=()=>readPrefs(2);readPrefs(1);assert.equal(travelerRunPreferencesReadRequest,2);assert.equal(travelerRunPreferencesReadReady,true);assert.equal(publications.length,2);});
test('Flash construction cancellation suppresses stale publish',()=>{setup();preferenceBuildHook=()=>cancelPrefs(1);readPrefs(1);assert.equal(publications.length,0);assert.equal(travelerRunPreferencesReadReady,false);});
if(failed)process.exit(1);console.log(passed+' actual run-preference bridge/core cases passed');
'''
def run(source):
    cp=C.SOURCE.read_text();original=C.MANUAL.SOURCE.read_text()
    for name in re.findall(r'@wrapMethod\(CR4GuiManager\)\s*function\s+(TravelerManual\w+|OnGameStart)\(',cp):original=re.sub(r'function\s+'+name+r'\(', 'function '+('stock_'+name if name=='OnGameStart' else 'wrapped_'+name)+'(',original)
    fields=re.findall(r'@addField\(CR4Game\)\s*private saved var (\w+)\s*:',cp)
    program=C.PREAMBLE+C.MANUAL.NATIVE.transpile(C.MANUAL.NATIVE.OWNER_SOURCE.read_text())+C.MANUAL.NATIVE.transpile(C.MANUAL.NATIVE.SOURCE.read_text())+C.MANUAL.transpile(original)+C.MANUAL.transpile(C.MANUAL.PROBE.read_text())+C.transpile(cp)+'\nconst SAVED_FIELDS='+repr(fields)+';\n'+transpile(source)+FIXTURE+TESTS
    with tempfile.TemporaryDirectory(prefix='traveler-run-preferences-') as d:
        p=Path(d)/'test.cjs';p.write_text(program);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)

def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='')
    if r.returncode:return r.returncode
    if '--mutations' in sys.argv:
        mutations={'cancel ignored':('travelerRunPreferencesActive = false;\n        travelerRunPreferencesReadReady = false;','travelerRunPreferencesReadReady = false;'),
        'draft not consumed':('    travelerRunPreferencesReadReady = false;\n    parsed =','    parsed ='),
        'read generation ignored':('generation != travelerRunPreferencesReadGeneration || ',''),
        'read nonce ignored':('readRequestId != travelerRunPreferencesReadRequest','false'),
        'checkpoint fence ignored':('!TravelerPlannerCheckpointCurrent(loadSerial, revision)','false'),
        'map intent fence ignored':('!menu.TravelerRunPreferencesNativeCurrent(token, this)','false'),
        'invalid field coerced':('values[0] > 1 ||',''),
        'read overwrites newer request':('if (!TravelerRunPreferencesNativeCurrent(requestId, game) || !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) return false;\n    if (checkpoint.success)','if (checkpoint.success)')}
        for name,(a,b) in mutations.items():
            assert a in source,name;r=run(source.replace(a,b));assert r.returncode and ('FAIL ' in r.stdout or 'FAIL ' in r.stderr) and 'SyntaxError' not in r.stderr,name
        print(str(len(mutations))+' behavioral mutations rejected')
    print('Source SHA256 '+hashlib.sha256(source.encode()).hexdigest());return 0
if __name__=='__main__':raise SystemExit(main())

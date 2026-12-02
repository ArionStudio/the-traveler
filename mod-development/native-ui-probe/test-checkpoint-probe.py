#!/usr/bin/env python3
"""Actual probe/session/checkpoint/shared WS decisions with native read boundaries.
No REDkit, save/profile files, or Windows calls. Native compilation is separate.
"""
import hashlib
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('checkpoint_fixture',ROOT/'test-checkpoint-state.py')
CHECKPOINT=importlib.util.module_from_spec(spec);spec.loader.exec_module(CHECKPOINT)
PROBE=ROOT.parent/'verification/probes/traveler_checkpoint_probe.ws'
SESSION=ROOT.parent/'verification/desktop-runner/traveler_test_session.ws'
SHARED=ROOT/'source/planner_shared_preferences.ws'


def lower(source):
    source=source.replace('TravelerSharedPreferenceRead','TravelerPlannerSharedPreferenceRead')
    source=re.sub(r'optional (request_token)\s*:\s*int',r'\1 : int = 0',source)
    source=source.replace('(CInGameConfigWrapper)','').replace('exec function ','function ')
    source=source.replace('CreateNoSaveLock("TheTravelerVerificationSession", lock, true, false);','lock = CreateNoSaveLock("TheTravelerVerificationSession", true, false);')
    return re.sub(r':\s*CInGameConfigWrapper(?=[\s,)\{])','',CHECKPOINT.transpile(source)).replace('NULL','null')

PREAMBLE=CHECKPOINT.PREAMBLE+r'''
const LOAD_NotInitialized=0,LOAD_Initializing=1,LOAD_Loading=2,LOAD_Error=3,LOAD_MissingContent=4,LOAD_Complete=5;
let loadStatus,fading,blackscreen,blackRequested,pauseReasons,saveLocks,configValues,configReads,configHook,probeEffects;
function GetWorld(){return gameFixture.GetWorld();}
function GetLoadGameProgress(){return loadStatus;}
function IsFading(){return fading;}
function IsBlackscreen(){return blackscreen;}
function HasBlackscreenRequested(){return blackRequested;}
function IsPausedForReason(reason){return pauseReasons.has(reason);}
function IsPaused(){return pauseReasons.size>0;}
function IsGameTimePaused(){return pauseReasons.size>0;}
function AreSavesLocked(){return saveLocks.size>0;}
function Pause(reason){probeEffects.push(['Pause',reason]);pauseReasons.add(reason);}
function Unpause(reason){probeEffects.push(['Unpause',reason]);pauseReasons.delete(reason);}
function CreateNoSaveLock(reason,unique,allow){assert.equal(unique,true);assert.equal(allow,false);probeEffects.push(['CreateNoSaveLock']);saveLocks.add(71);return 71;}
function ReleaseNoSaveLock(id){probeEffects.push(['ReleaseNoSaveLock']);saveLocks.delete(id);}
const probeBaseReset=reset;
reset=function(){probeBaseReset();loadStatus=LOAD_Complete;fading=blackscreen=blackRequested=false;pauseReasons=new Set();saveLocks=new Set();configValues=new Map();configReads=0;configHook=null;probeEffects=[];
 travelerTestClosePrepared=travelerTestLockOwned=travelerTestPauseOwned=false;travelerTestLockHandle=-1;travelerTestLockWorld=travelerTestPauseWorld=null;travelerCheckpointProbeSessionToken=travelerCheckpointProbeLastRequest=travelerCheckpointProbeBeginSerial=0;
 Object.assign(worldFixture,{GetDepotPath(){return 'levels/novigrad/novigrad.w2w';}});Object.assign(thePlayer,{alive:true,IsAlive(){return this.alive;},GetCurrentStateName(){return 'Exploration';}});
 Object.assign(guiFixture,{TravelerCheckpointProbeSelectionMatches});
 Object.assign(gameFixture,{TravelerTestSafetyError,TravelerTestLiveSafetyError,TravelerTestBegin,TravelerTestReport,TravelerTestEnd,TravelerTestPrepareClose,TravelerCheckpointProbeSafety,TravelerCheckpointProbeRead,GetInGameConfigWrapper(){return {GetRawConfigValueByStr(group,key){assert.equal(group,'the_traveler_shared');configReads++;if(configHook)configHook(key);return configValues.get(key)||'';},SetRawConfigValueByStr(){throw Error('PROFILE WRITE');}};},SaveUserSettings(){throw Error('PROFILE FLUSH');}});
};
function protectedStart(){twoGoals();loadStart(true);traveler_test_begin(900);assert.equal(travelerCheckpointProbeSessionToken,900);probeEffects=[];}
function inspect(token=901,session=900){traveler_checkpoint_probe(session,token);return Object.fromEntries(diagnostics.at(-1).split('|').slice(1).map(x=>{const i=x.indexOf('=');return[x.slice(0,i),x.slice(i+1)];}));}
function unchanged(before){assert.deepEqual(savedFields(),before);assert.deepEqual(probeEffects,[]);assert.ok(saveLocks.has(71));assert.ok(pauseReasons.has('TheTravelerVerificationSession'));}
'''
TESTS=r'''
test('protected fresh read checks all13 native shared keys without initializing values',()=>{protectedStart();const before=savedFields(),r=inspect();assert.equal(r.result,'ok');assert.equal(r.checkpoint_schema,'0');assert.equal(r.initialized,'false');assert.equal(r.selection_matches,'true');assert.equal(r.shared_keys_read,'13');assert.equal(r.shared_available,'13');assert.equal(r.shared_defaulted,'13');assert.equal(r.shared_stored_valid,'0');assert.equal(configValues.size,0);unchanged(before);});
test('actual accepted list capture and run preferences match native in-memory reads',()=>{protectedStart();assert.equal(begin(),'');assert.equal(add(),'');assert.equal(add('q','b'),'');assert.equal(move('q','a',1),'');let p=prefs();p.levelMargin=11;p.informationScope=1;assert.equal(setPrefs(p),'');const before=savedFields();configValues.set('world_route_mode','always');const r=inspect();assert.equal(r.result,'ok');assert.equal(r.count,'2');assert.equal(r.selected_count,'2');assert.equal(r.selection_matches,'true');assert.equal(r.level_margin,'11');assert.equal(r.information_scope,'1');assert.equal(r.shared_stored_valid,'1');unchanged(before);});
test('native source restore reports new load generation and exact earlier membership',()=>{protectedStart();begin();add();const old=savedFields();add('q','b');nativeReload(old);const r=inspect();assert.equal(r.result,'ok');assert.equal(r.load,'2');assert.equal(r.count,'1');assert.equal(r.selection_matches,'true');assert.equal(r.restoration_proof,'false');});
test('only exact current positive Begin token authorizes the probe',()=>{protectedStart();let request=901;for(const token of [0,-1,899]){const reads=configReads;assert.equal(inspect(request++,token).result,'session_token_mismatch');assert.equal(configReads,reads);}traveler_test_begin(950);assert.equal(inspect(960,900).result,'session_token_mismatch');assert.equal(inspect(961,950).result,'ok');});
test('manual noarg Begin never becomes an authorization token',()=>{twoGoals();loadStart(true);traveler_test_begin();assert.equal(travelerCheckpointProbeSessionToken,0);assert.equal(inspect().result,'session_token_mismatch');});
test('probe nonce rejects replay and nonpositive requests without native reads',()=>{protectedStart();inspect();for(const id of [901,900,0,-1]){const reads=configReads;assert.equal(inspect(id).result,'invalid_request');assert.equal(configReads,reads);}assert.equal(inspect(902).result,'ok');});
test('unsafe loading player fade protection and world losses fail closed',()=>{for(const change of [()=>loadStatus=LOAD_Loading,()=>thePlayer.alive=false,()=>fading=true,()=>blackscreen=true,()=>blackRequested=true,()=>saveLocks.clear(),()=>pauseReasons.clear(),()=>worldFixture={}]){reset();protectedStart();change();assert.notEqual(inspect().result,'ok');assert.equal(configReads,0);assert.deepEqual(probeEffects,[]);}});
test('armed normal close never reads or unlocks checkpoint probe',()=>{protectedStart();traveler_test_prepare_close(970);probeEffects=[];const reads=configReads;assert.equal(inspect(971).result,'test_session_unsafe');assert.equal(configReads,reads);assert.ok(travelerTestClosePrepared);assert.ok(saveLocks.has(71));assert.ok(pauseReasons.size);assert.deepEqual(probeEffects,[]);});
test('unprotected or foreign pause/save locks never grant introspection',()=>{twoGoals();loadStart(true);pauseReasons.add('user');saveLocks.add(99);assert.equal(inspect().result,'session_token_mismatch');assert.equal(configReads,0);assert.deepEqual(probeEffects,[]);});
test('malformed checkpoint and mismatched transient membership return bounded rejection',()=>{protectedStart();begin();add();travelerManualSelectionPairs[0].objectiveId='journal:b';assert.equal(inspect().result,'checkpoint_selection_mismatch');assert.equal(configReads,0);travelerPlannerCheckpointSchema=99;assert.equal(inspect(902).result,'unsupported_schema');});
test('config missing or invalid native entries remain truthful counts with no repair',()=>{protectedStart();configValues.set('route_detail_view','BAD\n|prose');const before=savedFields(),r=inspect();assert.equal(r.result,'ok');assert.equal(r.shared_defaulted,'13');assert.equal(r.shared_stored_valid,'0');assert.equal(configValues.get('route_detail_view'),'BAD\n|prose');unchanged(before);});
test('protection loss during shared read stops further queries and preserves saved candidate',()=>{protectedStart();const before=savedFields();configHook=()=>pauseReasons.clear();const r=inspect();assert.notEqual(r.result,'ok');assert.equal(configReads,1);assert.equal(r.shared_keys_read,'1');assert.deepEqual(savedFields(),before);assert.deepEqual(probeEffects,[]);assert.ok(saveLocks.has(71));});
test('checkpoint load changes during profile read reject old generation',()=>{protectedStart();configHook=()=>{configHook=null;OnGameStarting(true);};assert.equal(inspect().result,'context_changed');});
test('foreign GUI or store CAS change during shared reads rejects final publication',()=>{for(const changed of ['gui','revision']){reset();protectedStart();configHook=()=>{configHook=null;if(changed==='gui')gameFixture.GetGuiManager=()=>({});else travelerManualSelectionRevision++;};assert.notEqual(inspect().result,'ok');}});
test('final native GUI getter cannot report healthy after protected world replacement',()=>{protectedStart();const before=savedFields(),original=gameFixture.GetGuiManager;gameFixture.GetGuiManager=function(){if(configReads===13)worldFixture={};return original.call(this);};assert.equal(inspect().result,'protected_world_changed');assert.deepEqual(savedFields(),before);assert.deepEqual(probeEffects,[]);});
test('final native world getter cannot publish after close or ownership mutation',()=>{for(const boundary of ['close','worldmeta']){reset();protectedStart();let finalGuiRead=false;const guiOriginal=gameFixture.GetGuiManager;gameFixture.GetGuiManager=function(){if(configReads===13)finalGuiRead=true;return guiOriginal.call(this);};const original=gameFixture.GetWorld;gameFixture.GetWorld=function(){if(finalGuiRead){if(boundary==='close')travelerTestClosePrepared=true;else travelerTestLockWorld={};}return original.call(this);};assert.equal(inspect().result,'session_changed');assert.deepEqual(probeEffects,[]);}});
test('Begin serial exhaustion preserves source session acquisition but forbids probe ownership',()=>{twoGoals();loadStart(true);travelerCheckpointProbeBeginSerial=2147483647;traveler_test_begin(900);assert.equal(travelerCheckpointProbeSessionToken,0);assert.equal(inspect().result,'session_token_mismatch');assert.ok(saveLocks.has(71));});
test('receipt omits native IDs stored invalid config and user association prose',()=>{protectedStart();begin();add();associated('SECRET\n|run','SECRET branch');const r=inspect();assert.equal(r.result,'ok');const text=diagnostics.at(-1);assert.ok(text.length<800);assert.ok(!/[\r\n]/.test(text));assert.ok(!text.includes('SECRET')&&!text.includes('quest:')&&!text.includes('journal:'));assert.equal(r.disk_durability,'unverified');});
if(failed)process.exit(1);console.log(passed+' actual checkpoint probe cases passed');
'''


def run(source):
    original=CHECKPOINT.MANUAL.SOURCE.read_text()
    checkpoint=CHECKPOINT.SOURCE.read_text()
    names=re.findall(r'@wrapMethod\(CR4GuiManager\)\s*function\s+(TravelerManual\w+|OnGameStart)\(',checkpoint)
    for name in names:original=re.sub(r'function\s+'+name+r'\(', 'function '+('stock_'+name if name=='OnGameStart' else 'wrapped_'+name)+'(',original)
    fields=re.findall(r'@addField\(CR4Game\)\s*private saved var (\w+)\s*:',checkpoint)
    session=SESSION.read_text().replace('function TravelerTestBegin(', 'function wrapped_TravelerTestBegin(')
    base=CHECKPOINT.MANUAL
    code=PREAMBLE+base.NATIVE.transpile(base.NATIVE.OWNER_SOURCE.read_text())+base.NATIVE.transpile(base.NATIVE.SOURCE.read_text())+base.transpile(original)+base.transpile(base.PROBE.read_text())+CHECKPOINT.transpile(checkpoint)+lower(session)+lower(SHARED.read_text())+lower(source)+'\nconst SAVED_FIELDS='+repr(fields)+';\n'+TESTS
    with tempfile.TemporaryDirectory(prefix='checkpoint-probe-') as folder:
        path=Path(folder)/'test.cjs';path.write_text(code)
        return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=30)


def main():
    source=PROBE.read_text()
    assert not re.search(r'\b(?:SaveGame|LoadGame|ReleaseNoSaveLock|Unpause|SaveUserSettings|SetRawConfigValueByStr|TravelerApplySharedPreference|TravelerPlannerCheckpointSetPreferences|TravelerPlannerCheckpointAssociate|TravelerManualSelectionAdd|TravelerManualSelectionRemove)\s*\(',source)
    assert not re.search(r'\bsaved\s+var\b',source)
    result=run(source);print(result.stdout,end='');print(result.stderr,end='')
    if result.returncode:return result.returncode
    if '--mutations' in sys.argv:
        changes={
            'accept foreign session':('sessionToken != travelerCheckpointProbeSessionToken','false'),
            'skip save/pause protection':('if (!AreSavesLocked() || !IsPausedForReason("TheTravelerVerificationSession"))','if (false)'),
            'allow replay':('requestToken <= travelerCheckpointProbeLastRequest','false'),
            'ignore final checkpoint CAS':('!TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)','false'),
            'ignore final GUI identity':('GetGuiManager() != gui','false'),
            'ignore final protected world':('GetWorld() != protectedWorld','false'),
            'claim disk persistence':('disk_durability=unverified','disk_durability=verified'),
        }
        for label,(before,after) in changes.items():
            assert before in source;result=run(source.replace(before,after));assert result.returncode and 'FAIL ' in result.stderr and 'SyntaxError' not in result.stderr,label
        print(str(len(changes))+' behavioral mutation controls rejected')
    print('Source SHA256 '+hashlib.sha256(source.encode()).hexdigest())
    return 0
if __name__=='__main__':raise SystemExit(main())

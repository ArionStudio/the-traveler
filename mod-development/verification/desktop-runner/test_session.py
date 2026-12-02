"""Execute actual verification WitcherScript with native API effects stubbed.
This proves owned pause/save-lock decisions, not REDkit scheduling/input/rendering.
"""
from pathlib import Path
import importlib.util
import re
import subprocess
import tempfile
import sys

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'traveler_test_session.ws'
spec=importlib.util.spec_from_file_location('adapter_syntax',ROOT.parents[1]/'native-ui-probe/test-journal-adapter.py')
BASE=importlib.util.module_from_spec(spec);spec.loader.exec_module(BASE)

def transpile(source):
    source=re.sub(r'@add(?:Field|Method)\(CR4Game\)', '', source)
    source=source.replace('private var ', 'var ').replace('exec function ', 'function ')
    # Native optional int parameters default to zero; syntax-only JS adaptation.
    source=re.sub(r'optional (request_token)\s*:\s*int',r'\1 : int = 0',source)
    source=BASE.transpile(source).replace('NULL','null')
    source=re.sub(r':\s*bool(?=[\s,)\{])','',source)
    # Native out parameter adaptation only; preserve decision logic and arguments.
    source=source.replace('CreateNoSaveLock("TheTravelerVerificationSession", lock, true, false);','lock = CreateNoSaveLock("TheTravelerVerificationSession", true, false);')
    return 'function makeSession(){'+source+'''\nreturn {TravelerTestBegin,TravelerTestPrepareClose,TravelerTestReport,TravelerTestEnd,traveler_test_prepare_close,traveler_test_begin,traveler_test_status,traveler_test_end};}\n'''

PREAMBLE=r'''
'use strict';
const assert=require('node:assert/strict');
const LOAD_NotInitialized=0,LOAD_Initializing=1,LOAD_Loading=2,LOAD_Error=3,LOAD_MissingContent=4,LOAD_Complete=5;
const OWN='TheTravelerVerificationSession';
const StrLen=x=>x.length,NameToString=x=>x;
let theGame,thePlayer,world,loadStatus,fading,blackscreen,blackRequested,pauseReasons,saveLocks,calls,logs,failPause,failCreate,onRelease;
function GetWorld(){return world;}
function GetLoadGameProgress(){return loadStatus;}
function IsFading(){return fading;}
function IsBlackscreen(){return blackscreen;}
function HasBlackscreenRequested(){return blackRequested;}
function IsPausedForReason(reason){return pauseReasons.has(reason);}
function IsPaused(){return pauseReasons.size>0;}
function IsGameTimePaused(){return pauseReasons.size>0;}
function AreSavesLocked(){return saveLocks.size>0;}
function Pause(reason){assert.equal(reason,OWN);calls.push(['Pause',reason]);if(!failPause)pauseReasons.add(reason);}
function Unpause(reason){assert.equal(reason,OWN);calls.push(['Unpause',reason]);pauseReasons.delete(reason);}
function CreateNoSaveLock(reason,unique,allowCheckpoints){assert.equal(reason,OWN);assert.equal(unique,true);assert.equal(allowCheckpoints,false);calls.push(['CreateNoSaveLock',reason,unique,allowCheckpoints]);if(failCreate)return -1;saveLocks.add(71);return 71;}
function ReleaseNoSaveLock(handle){assert.equal(handle,71);calls.push(['ReleaseNoSaveLock',handle]);saveLocks.delete(handle);if(onRelease){const f=onRelease;onRelease=null;f();}}
function LogChannel(channel,text){assert.equal(channel,'TheTravelerProbe');assert.ok(!/[\r\n]/.test(text));logs.push(text);}
function receipt(){return Object.fromEntries(logs.at(-1).split('|').slice(1).map(x=>{const i=x.indexOf('=');return [x.slice(0,i),x.slice(i+1)];}));}
function setWorld(path='levels\\novigrad\\novigrad.w2w'){return {GetDepotPath(){return path;}};}
function reset(){world=setWorld();loadStatus=LOAD_Complete;fading=false;blackscreen=false;blackRequested=false;pauseReasons=new Set();saveLocks=new Set();calls=[];logs=[];failPause=false;failCreate=false;onRelease=null;thePlayer={alive:true,state:'Exploration',IsAlive(){return this.alive;},GetCurrentStateName(){return this.state;}};theGame=makeSession();}
let passed=0,failed=0;
function test(name,fn){reset();try{fn();passed++;console.log('PASS '+name);}catch(e){failed++;console.error('FAIL '+name+': '+e.stack);}}
'''

TESTS=r'''
test('healthy begin acquires own pause before save lock and reports strict schema ready',()=>{theGame.traveler_test_begin();assert.deepEqual(calls.map(x=>x[0]),['Pause','CreateNoSaveLock']);const r=receipt();assert.equal(r.ready_schema,'2');assert.equal(r.ready,'true');for(const key of ['alive','pause_owned','pause_active','saves_locked','game_paused','game_time_paused'])assert.equal(r[key],'true');for(const key of ['loading','fading','blackscreen','blackscreen_requested'])assert.equal(r[key],'false');});
test('repeated begin is idempotent for both acquisitions',()=>{theGame.TravelerTestBegin();theGame.TravelerTestBegin();assert.equal(calls.filter(x=>x[0]==='Pause').length,1);assert.equal(calls.filter(x=>x[0]==='CreateNoSaveLock').length,1);assert.equal(receipt().ready,'true');});
test('end releases own lock and pause exactly once',()=>{theGame.TravelerTestBegin();theGame.TravelerTestEnd();theGame.TravelerTestEnd();assert.deepEqual(calls.map(x=>x[0]),['Pause','CreateNoSaveLock','ReleaseNoSaveLock','Unpause']);assert.equal(receipt().pause_owned,'false');assert.equal(receipt().ready,'false');assert.equal(pauseReasons.size,0);assert.equal(saveLocks.size,0);});
test('existing user/menu pause and foreign save lock survive begin/end',()=>{pauseReasons.add('menus');pauseReasons.add('user');saveLocks.add(99);theGame.TravelerTestBegin();theGame.TravelerTestEnd();assert.deepEqual([...pauseReasons],['menus','user']);assert.deepEqual([...saveLocks],[99]);});
test('preexisting own-named foreign pause is rejected and never released',()=>{pauseReasons.add(OWN);theGame.TravelerTestBegin();assert.equal(receipt().error,'11');assert.equal(receipt().ready,'false');assert.equal(receipt().pause_owned,'false');assert.deepEqual(calls,[]);theGame.TravelerTestEnd();assert.ok(pauseReasons.has(OWN));assert.deepEqual(calls,[]);});
test('failed pause acquisition creates no save lock and remains not ready',()=>{failPause=true;theGame.TravelerTestBegin();assert.equal(receipt().error,'12');assert.equal(receipt().ready,'false');assert.deepEqual(calls.map(x=>x[0]),['Pause']);theGame.TravelerTestEnd();assert.deepEqual(calls.map(x=>x[0]),['Pause']);assert.equal(receipt().pause_owned,'false');});
test('failed pause never releases a subsequently foreign reason',()=>{failPause=true;theGame.TravelerTestBegin();pauseReasons.add(OWN);theGame.TravelerTestEnd();assert.ok(pauseReasons.has(OWN));assert.deepEqual(calls.map(x=>x[0]),['Pause']);});
test('save lock failure retains owned pause evidence and explicit cleanup works',()=>{failCreate=true;theGame.TravelerTestBegin();assert.equal(receipt().error,'7');assert.equal(receipt().pause_owned,'true');assert.equal(receipt().ready,'false');theGame.TravelerTestEnd();assert.deepEqual(calls.map(x=>x[0]),['Pause','CreateNoSaveLock','Unpause']);});
test('same-world end still cleans up an unsafe/dead player',()=>{theGame.TravelerTestBegin();thePlayer.alive=false;thePlayer.state='Unconscious';theGame.TravelerTestEnd();assert.equal(receipt().error,'0');assert.equal(receipt().alive,'false');assert.equal(receipt().ready,'false');assert.equal(pauseReasons.size,0);assert.equal(saveLocks.size,0);});
test('dead or unconscious initial player cannot acquire anything',()=>{for(const change of [()=>thePlayer.alive=false,()=>thePlayer.state='Unconscious']){reset();change();theGame.TravelerTestBegin();assert.equal(receipt().error,'9');assert.equal(receipt().ready,'false');assert.deepEqual(calls,[]);}});
test('dead/unconscious status invalidates ready despite present pointers and lock',()=>{theGame.TravelerTestBegin();thePlayer.state='Unconscious';theGame.traveler_test_status();assert.equal(receipt().error,'9');assert.equal(receipt().ready,'false');assert.equal(receipt().player_state,'Unconscious');assert.equal(receipt().lock_owned,'true');});
test('loading states are diagnosed and rejected before acquisition',()=>{for(const status of [LOAD_Initializing,LOAD_Loading,LOAD_Error,LOAD_MissingContent]){reset();loadStatus=status;theGame.TravelerTestBegin();assert.equal(receipt().error,'10');assert.equal(receipt().load_status,String(status));assert.equal(receipt().ready,'false');assert.deepEqual(calls,[]);}});
test('normal not-initialized load status is not guessed unsafe',()=>{loadStatus=LOAD_NotInitialized;theGame.TravelerTestBegin();assert.equal(receipt().ready,'true');assert.equal(receipt().loading,'false');});
test('fade blackscreen and pending blackscreen reject initial acquisition',()=>{for(const kind of ['fade','black','pending']){reset();if(kind==='fade')fading=true;if(kind==='black')blackscreen=true;if(kind==='pending')blackRequested=true;theGame.TravelerTestBegin();assert.equal(receipt().error,'10');assert.equal(receipt().ready,'false');assert.deepEqual(calls,[]);}});
test('transition after acquiring lock invalidates ready while preserving cleanup ownership',()=>{theGame.TravelerTestBegin();blackRequested=true;theGame.traveler_test_status();assert.equal(receipt().error,'10');assert.equal(receipt().blackscreen_requested,'true');assert.equal(receipt().ready,'false');assert.equal(receipt().pause_owned,'true');});
test('missing player/world produces explicit errors without acquiring state',()=>{thePlayer=null;theGame.TravelerTestBegin();assert.equal(receipt().error,'2');assert.deepEqual(calls,[]);reset();world=null;theGame.TravelerTestBegin();assert.equal(receipt().error,'3');assert.deepEqual(calls,[]);});
test('empty/overlong world path prevents acquisition',()=>{for(const path of ['', 'x'.repeat(1025)]){reset();world=setWorld(path);theGame.TravelerTestBegin();assert.equal(receipt().error,'8');assert.equal(receipt().ready,'false');assert.deepEqual(calls,[]);}});
test('changed world begin never reacquires or releases previous native state',()=>{theGame.TravelerTestBegin();world=setWorld('levels\\other.w2w');theGame.TravelerTestBegin();assert.equal(receipt().error,'4');assert.equal(receipt().ready,'false');assert.deepEqual(calls.map(x=>x[0]),['Pause','CreateNoSaveLock']);});
test('changed/null world end is conservative and retains ownership evidence',()=>{for(const replacement of [setWorld('other'),null]){reset();theGame.TravelerTestBegin();world=replacement;theGame.TravelerTestEnd();assert.equal(receipt().error,'4');assert.equal(receipt().pause_owned,'true');assert.equal(receipt().lock_owned,'true');assert.deepEqual(calls.map(x=>x[0]),['Pause','CreateNoSaveLock']);}});
test('missing owned reason invalidates ready and never silently reacquires it',()=>{theGame.TravelerTestBegin();pauseReasons.delete(OWN);theGame.TravelerTestBegin();assert.equal(receipt().error,'13');assert.equal(receipt().ready,'false');assert.equal(calls.filter(x=>x[0]==='Pause').length,1);});
test('native save lock loss invalidates status',()=>{theGame.TravelerTestBegin();saveLocks.clear();theGame.traveler_test_status();assert.equal(receipt().error,'6');assert.equal(receipt().ready,'false');});
test('status before begin cannot claim ready from foreign locks/pauses',()=>{pauseReasons.add('menus');saveLocks.add(99);theGame.traveler_test_status();assert.equal(receipt().error,'5');assert.equal(receipt().ready,'false');assert.equal(receipt().game_paused,'true');assert.equal(receipt().pause_owned,'false');});
test('reentrant end during native release does not double release either resource',()=>{theGame.TravelerTestBegin();onRelease=()=>theGame.TravelerTestEnd();theGame.TravelerTestEnd();assert.equal(calls.filter(x=>x[0]==='ReleaseNoSaveLock').length,1);assert.equal(calls.filter(x=>x[0]==='Unpause').length,1);});
test('no-game receipt includes the complete stricter schema',()=>{const session=theGame;theGame=null;for(const operation of ['begin','status','end']){session['traveler_test_'+operation]();const r=receipt();assert.equal(r.ready_schema,'2');assert.equal(r.error,'1');assert.equal(r.ready,'false');for(const field of ['alive','loading','fading','blackscreen','blackscreen_requested','pause_owned','pause_active'])assert.ok(field in r);}});
test('receipt diagnostics bound world/state strings',()=>{thePlayer.state='x'.repeat(65);theGame.TravelerTestBegin();assert.equal(receipt().player_state,'invalid');world=setWorld('x'.repeat(1025));theGame.traveler_test_status();assert.equal(receipt().world_path,'invalid');});
test('manual noarg receipt retains zero token and fixed version identity',()=>{theGame.traveler_test_begin();assert.equal(receipt().request_token,'0');assert.equal(receipt().source_token,'test-session-paused-v2');});
test('each explicit operation echoes its fresh token rather than cached begin token',()=>{for(const [operation,token] of [['begin',101],['status',102],['end',103]]){theGame['traveler_test_'+operation](token);assert.equal(receipt().operation,operation);assert.equal(receipt().request_token,String(token));assert.equal(receipt().source_token,'test-session-paused-v2');}});
test('no-game errors preserve explicit request correlation',()=>{const session=theGame;theGame=null;for(const [operation,token] of [['begin',201],['status',202],['end',203]]){session['traveler_test_'+operation](token);assert.equal(receipt().request_token,String(token));assert.equal(receipt().source_token,'test-session-paused-v2');assert.equal(receipt().error,'1');}});
test('health and conservative end errors retain correlation',()=>{theGame.traveler_test_begin(301);thePlayer.alive=false;theGame.traveler_test_status(302);assert.equal(receipt().request_token,'302');assert.equal(receipt().error,'9');world=setWorld('other');theGame.traveler_test_end(303);assert.equal(receipt().request_token,'303');assert.equal(receipt().error,'4');});
test('prepare close keeps owned pause and save lock while gameplay is alive',()=>{theGame.traveler_test_begin(401);calls=[];theGame.traveler_test_prepare_close(402);let r=receipt();assert.equal(r.operation,'prepare_close');assert.equal(r.source_token,'test-session-close-guard-v3');assert.equal(r.request_token,'402');assert.equal(r.closing_schema,'1');assert.equal(r.close_prepared,'true');assert.equal(r.error,'0');assert.equal(r.ready,'true');assert.equal(r.lock_owned,'true');assert.equal(r.saves_locked,'true');assert.equal(r.pause_owned,'true');assert.equal(r.pause_active,'true');assert.deepEqual(calls,[]);assert.ok(world&&thePlayer);});
test('protected close prevents the reproduced live autosave window through unload',()=>{let autosaves=0;const tick=()=>{if(world&&saveLocks.size===0)autosaves++;};theGame.TravelerTestBegin();theGame.TravelerTestPrepareClose(501);tick();assert.equal(autosaves,0);assert.ok(saveLocks.has(71));assert.ok(pauseReasons.has(OWN));world=null;thePlayer=null;tick();assert.equal(autosaves,0);assert.ok(saveLocks.has(71));assert.ok(pauseReasons.has(OWN));assert.ok(!calls.some(x=>x[0]==='ReleaseNoSaveLock'||x[0]==='Unpause'));/* Native process destruction, not script cleanup, owns final disposal. */saveLocks.clear();pauseReasons.clear();tick();assert.equal(autosaves,0);});
test('manual end still explicitly releases protection in a live ordinary session',()=>{theGame.TravelerTestBegin();theGame.TravelerTestEnd();assert.ok(world);assert.equal(saveLocks.size,0);assert.equal(pauseReasons.size,0);});
test('armed close rejects end begin status and repeated preparation without unlocking',()=>{theGame.TravelerTestBegin();theGame.TravelerTestPrepareClose(601);calls=[];for(const method of ['traveler_test_end','traveler_test_begin','traveler_test_status','traveler_test_prepare_close']){theGame[method](602);assert.equal(receipt().error,'14');assert.equal(receipt().close_prepared,'true');assert.equal(receipt().lock_owned,'true');assert.equal(receipt().pause_owned,'true');}assert.deepEqual(calls,[]);assert.ok(saveLocks.has(71));assert.ok(pauseReasons.has(OWN));});
test('prepare close refuses foreign locks lost protection health or changed world',()=>{for(const change of [()=>saveLocks.clear(),()=>pauseReasons.clear(),()=>thePlayer.alive=false,()=>loadStatus=LOAD_Loading,()=>world=setWorld('other')]){reset();theGame.TravelerTestBegin();change();calls=[];theGame.TravelerTestPrepareClose(701);assert.notEqual(receipt().error,'0');assert.equal(receipt().close_prepared,'false');assert.deepEqual(calls,[]);}reset();saveLocks.add(99);pauseReasons.add('user');theGame.TravelerTestPrepareClose(702);assert.equal(receipt().error,'5');assert.equal(receipt().close_prepared,'false');assert.ok(saveLocks.has(99));assert.ok(pauseReasons.has('user'));});
test('no-game protected-close error remains exactly correlated and unarmed',()=>{const session=theGame;theGame=null;session.traveler_test_prepare_close(801);assert.equal(receipt().error,'1');assert.equal(receipt().source_token,'test-session-close-guard-v3');assert.equal(receipt().request_token,'801');assert.equal(receipt().close_prepared,'false');assert.deepEqual(calls,[]);});
if(failed)process.exit(1);console.log(passed+' owned session tests passed');
'''

def run(source):
    with tempfile.TemporaryDirectory(prefix='traveler-session-') as directory:
        path=Path(directory)/'test.js';path.write_text(PREAMBLE+transpile(source)+TESTS)
        return subprocess.run(['node',str(path)],text=True,capture_output=True,timeout=30)

def main():
    source=SOURCE.read_text();assert not re.search(r'\bsaved\s+var\b',source)
    result=run(source);print(result.stdout,end='');print(result.stderr,end='')
    if result.returncode:raise SystemExit(result.returncode)
    if '--mutations' in sys.argv:
        mutants={
          'unconscious accepted':(" || thePlayer.GetCurrentStateName() == 'Unconscious'",''),
          'foreign pause adopted':('!travelerTestPauseOwned && IsPausedForReason("TheTravelerVerificationSession")','false'),
          'foreign user pause removed':('Unpause("TheTravelerVerificationSession");','Unpause("menus");'),
          'world mismatch cleanup accepted':('if ((travelerTestLockOwned && (!world || travelerTestLockWorld != world)) || (travelerTestPauseOwned && (!world || travelerTestPauseWorld != world)))','if (false)'),
          'close unlocks before teardown':('if (error == 0) travelerTestClosePrepared = true;','if (error == 0) { travelerTestClosePrepared = true; ReleaseNoSaveLock(travelerTestLockHandle); Unpause("TheTravelerVerificationSession"); }'),
          'armed close permits end unlock':('if (travelerTestClosePrepared)\n    {\n        TravelerTestReport("end", 14, false, request_token);','if (false)\n    {\n        TravelerTestReport("end", 14, false, request_token);'),
        }
        for name,(before,after) in mutants.items():
            assert before in source,name
            result=run(source.replace(before,after))
            assert result.returncode!=0 and 'FAIL ' in result.stderr and 'SyntaxError' not in result.stderr,name
        print(str(len(mutants))+' session mutation regressions rejected')

if __name__=='__main__':main()

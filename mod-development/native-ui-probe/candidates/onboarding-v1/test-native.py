"""Actual setup/native preset helpers, with explicit game/UI/clock boundaries."""
from pathlib import Path
import importlib.util,re,subprocess,argparse
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
s=importlib.util.spec_from_file_location('setup_native_fixture',ROOT/'test-settings-presets.py');T=importlib.util.module_from_spec(s);s.loader.exec_module(T)
SOURCE=HERE/'planner_onboarding.ws'
BASE=Path('/tmp/witcher-audit/run-preferences-copy60-20261009-v6/source/planner_settings_presets.ws')
def lower(source):
 for name in ['OnGameStarting','OnAfterLoadingScreenGameStart','OnTick']:
  source=source.replace('@wrapMethod(CR4Game)\nfunction '+name,'@addMethod(CR4Game)\nfunction Setup'+name)
 source=source.replace('(CR4Player)','')
 source=source.replace('TravelerLibraryParseHead(head, bank, serial, count)','parseHead(head,v=>bank=v,v=>serial=v,v=>count=v)').replace('TravelerLibraryStorageDecode(raw, decoded)','decode(raw,v=>decoded=v)')
 return T.lower(source)
BOUNDARY=r'''
let thePlayer,world={},conditions,popups,menus,requested,stockCalls,live;
function wrappedMethod(){stockCalls++;}
function GetGuiManager(){return gui;}function GetWorld(){return world;}
function IsPaused(){return conditions.paused;}function IsActive(){return conditions.active;}
function IsBlackscreenOrFading(){return conditions.fading;}function IsLoadingScreenVideoPlaying(){return conditions.loading;}
function IsDialogOrCutscenePlaying(){return conditions.dialog;}
function RequestMenu(name){requested.push(name);}
const oldReset=reset;
reset=function(){oldReset();travelerSetupAfterLoad=false;travelerSetupNewGame=false;travelerSetupOpenedLoad=0;travelerSetupRunCompleted=false;travelerSetupRead=0;travelerSetupMode=travelerSetupMarker='';travelerSetupSnapshot=TravelerPresetSnapshot();stockCalls=0;requested=[];popups=[];menus=false;conditions={paused:false,active:true,fading:false,loading:false,dialog:false};thePlayer={IsInCombat(){return conditions.combat===true;},IsAlive(){return conditions.dead!==true;}};Object.assign(gui,{GetPopupList(rows){rows.push(...popups);},IsAnyMenu(){return menus;}});Object.assign(gameFixture,{TravelerSetupMode,TravelerSetupRecommendedRun,TravelerSetupCompleteRun});Object.assign(menuFixture,{TravelerPresetIntent,TravelerSetupCurrent});values.set('the_traveler_run_copies/head','1:0:0:0');values.set('the_traveler_run_copies/ready0','1:0:0:0');};
function setupRead(token=travelerPresetRequest+1){travelerSetupAfterLoad=true;OnPlannerSetupRead(token);return publications.at(-1);}
function startSetup(change={}){const d=publications.at(-1);OnPlannerSetupStart(d.requestId+1,d.requestId,d.loadSerial,d.checkpointRevision,change.run||d.run,change.shared||d.shared);return publications.at(-1);}
'''
CASES=r'''
test('load hooks retain stock behavior and request only after final load gate',()=>{SetupOnGameStarting(true);assert.equal(stockCalls,1);SetupOnTick();assert.deepEqual(requested,[]);SetupOnAfterLoadingScreenGameStart();SetupOnTick();assert.deepEqual(requested,['IngameMenu']);SetupOnTick();assert.equal(requested.length,1);assert.equal(writes.length,0);});
test('combat paused fading video cutscene popup and existing menu defer automatic entry',()=>{travelerSetupAfterLoad=true;for(const key of ['combat','paused','fading','loading','dialog','dead']){conditions[key]=true;SetupOnTick();conditions[key]=false;}conditions.active=false;SetupOnTick();conditions.active=true;popups=['tutorial'];SetupOnTick();popups=[];menus=true;SetupOnTick();menus=false;assert.equal(requested.length,0);SetupOnTick();assert.equal(requested.length,1);});
test('ordinary existing load never guesses new-run identity',()=>{values.set('the_traveler_shared/onboarding_completed','true');SetupOnGameStarting(true);SetupOnAfterLoadingScreenGameStart();SetupOnTick();assert.equal(requested.length,0);assert.equal(TravelerSetupMode(),'');});
test('genuine new game offers short run-only setup and reserves once',()=>{values.set('the_traveler_shared/onboarding_completed','true');SetupOnGameStarting(false);SetupOnAfterLoadingScreenGameStart();assert.equal(TravelerSetupMode(),'new_run');SetupOnTick();SetupOnTick();assert.equal(requested.length,1);});
test('read is pure preserves existing preferences and unassigned membership',()=>{travelerPlannerCheckpointRunKey=travelerPlannerCheckpointBranchKey='';travelerPlannerCheckpointPreferences.levelMargin=22;const before=cp();const d=setupRead();assert.equal(d.mode,'first');assert.equal(d.associationAssigned,false);assert.equal(d.run.split('|')[1],'22');assert.deepEqual(cp(),before);assert.equal(writes.length,0);});
test('new game recommendations do not overwrite before explicit Start',()=>{travelerSetupNewGame=true;travelerPlannerCheckpointPreferences.levelMargin=22;const d=setupRead();assert.equal(d.run.split('|')[1],'5');assert.equal(travelerPlannerCheckpointPreferences.levelMargin,22);});
test('first Start applies explicit edited draft then completion last',()=>{const d=setupRead();const before=cp();const r=startSetup({run:d.run.replace('|5|','|8|')});assert.equal(r.success,true);assert.equal(r.diskDurabilityVerified,false);assert.equal(travelerPlannerCheckpointPreferences.levelMargin,8);assert.equal(travelerPlannerCheckpointRevision,before.revision+1);assert.deepEqual(travelerPlannerCheckpointStops,before.stops);assert.equal(travelerPlannerCheckpointRunKey,before.run);assert.equal(writes.at(-1)[1],'onboarding_completed');assert.equal(travelerSetupRunCompleted,true);});
test('short new-run Start preserves entire shared scope and metadata',()=>{values.set('the_traveler_shared/onboarding_completed','true');values.set('the_traveler_shared/world_route_mode','always');values.set('the_traveler_shared/world_route_remembered_mode','always');travelerSetupNewGame=true;setupRead();assert.equal(startSetup().success,true);assert.equal(writes.length,0);assert.equal(flushes,0);assert.equal(travelerSetupRunCompleted,true);assert.equal(TravelerSetupMode(),'');});
test('short setup rejects attempted shared scope change before write',()=>{values.set('the_traveler_shared/onboarding_completed','true');travelerSetupNewGame=true;const d=setupRead();assert.equal(startSetup({shared:d.shared.replace('4:true','5:false')}).success,false);assert.equal(writes.length,0);assert.equal(travelerSetupRunCompleted,false);});
test('Back consumes exact read without completion or profile write',()=>{const d=setupRead();OnPlannerSetupCancel(d.requestId);startSetup();assert.equal(writes.length,0);assert.equal(travelerSetupRunCompleted,false);});
test('old read cannot apply after newer setup read',()=>{const a=setupRead();setupRead(a.requestId+1);OnPlannerSetupStart(a.requestId+2,a.requestId,a.loadSerial,a.checkpointRevision,a.run,a.shared);assert.equal(writes.length,0);});
test('changed checkpoint and malformed draft never set marker',()=>{setupRead();travelerPlannerCheckpointRevision++;assert.equal(startSetup().success,false);assert.equal(writes.length,0);reset();setupRead();assert.equal(startSetup({run:'bad'}).success,false);assert.equal(writes.length,0);});
test('owner loss during shared setter cannot mark setup complete',()=>{const d=setupRead();writeHook=()=>currentMenu=null;startSetup({shared:d.shared.replace('4:true','5:false')});assert.equal(values.has('the_traveler_shared/onboarding_completed'),false);assert.equal(travelerSetupRunCompleted,false);});
test('completion flush failure retains uncertainty and burns read',()=>{setupRead();flushHook=()=>{if(values.get('the_traveler_shared/onboarding_completed')==='true')currentMenu=null;};startSetup();assert.equal(travelerSetupRunCompleted,false);assert.equal(publications.at(-1).kind,'setup_read');const before=writes.length;startSetup();assert.equal(writes.length,before);});
test('newer native request in read getter wins old setup',()=>{readHook=(g,k)=>{if(k==='head'){readHook=null;OnPlannerPresetRead(2);}};setupRead(1);assert.equal(travelerSetupRead,0);assert.equal(travelerPresetRequest,2);assert.ok(publications.every(x=>x.event!=='planner.setup'));});
test('completion marker final native getter drift rejects stale overwrite',()=>{setupRead();let changed=false;gui.GetRootMenu=()=>{if(travelerPlannerCheckpointRevision===5 && !changed){changed=true;values.set('the_traveler_shared/onboarding_completed','foreign');}return currentMenu;};startSetup();assert.equal(values.get('the_traveler_shared/onboarding_completed'),'foreign');assert.equal(travelerSetupRunCompleted,false);});
test('lost completion owner cannot write marker even if later getters recover',()=>{setupRead();let reads=0;gui.GetRootMenu=()=>{if(travelerPlannerCheckpointRevision===5 && ++reads===4)return null;return currentMenu;};startSetup();assert.ok(reads>=4);assert.equal(values.has('the_traveler_shared/onboarding_completed'),false);assert.equal(travelerSetupRunCompleted,false);});
console.log(passed+' actual setup WS cases');
'''
def run(source):
 code=T.PRE+T.sources(BASE.read_text(encoding='utf-8-sig'))+lower(source)+BOUNDARY+CASES
 return subprocess.run(['node','-e',code],capture_output=True,text=True,timeout=30)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');args=p.parse_args();s=SOURCE.read_text();r=run(s);print(r.stdout,end='');print(r.stderr,end='');assert not r.returncode
 if args.mutations:
  for name,a,b in [('new game only','travelerSetupNewGame = !restored;','travelerSetupNewGame = true;'),('one open per load','travelerSetupOpenedLoad = load;','travelerSetupOpenedLoad = 0;'),('completion only after success','if (reason == "" && !game.TravelerSetupCompleteRun','if (!game.TravelerSetupCompleteRun'),('new run scope','shared != snapshot.currentShared','false'),('explicit read CAS','read != travelerSetupRead','false'),('completion owner failure retained','reason != "" || actual != marker','actual != marker')]:
   assert a in s;r=run(s.replace(a,b));assert r.returncode and 'FAIL' in r.stderr and 'SyntaxError' not in r.stderr,name;print('PASS mutant',name)

#!/usr/bin/env python3
"""Execute the actual copied-runtime-only WS decisions with native boundary mocks.
Does not prove callbacks, filesystem isolation, native serialization or save IO.
"""
from pathlib import Path
import importlib.util,re,subprocess,tempfile,sys,hashlib
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'traveler_isolated_persistence.ws'
spec=importlib.util.spec_from_file_location('persistence_checkpoint_syntax',ROOT.parents[1]/'native-ui-probe/test-checkpoint-state.py')
BASE=importlib.util.module_from_spec(spec);spec.loader.exec_module(BASE)

def transpile(source):
    source=re.sub(r'var (\w+) : TravelerPlannerCheckpointOverview;',r'var \1 : TravelerPlannerCheckpointOverview = TravelerPlannerCheckpointOverview();',source)
    source=source.replace('exec function','function')
    source=source.replace('out saves : array<SSavegameInfo>','saves : array<SSavegameInfo>')
    source=re.sub(r'var (\w+) : array<SSavegameInfo>;',r'var \1 : array<SSavegameInfo> = [];',source)
    source=re.sub(r':\s*array<SSavegameInfo>(?=[\s,)\{])','',source)
    source=re.sub(r'var (\w+) : SSavegameInfo;',r'var \1 : SSavegameInfo = SSavegameInfo();',source)
    source=source.replace('CreateNoSaveLock("TheTravelerVerificationSession", lock, true, false);','lock = CreateNoSaveLock("TheTravelerVerificationSession", true, false);')
    source=re.sub(r'GetSaveInSlot\(SGT_Manual, (slot|travelerPersistenceSlot), info\)',r'readSlot(SGT_Manual, \1, value => info = value)',source)
    lowered=BASE.transpile(source)
    lowered=re.sub(r':\s*(?:ESaveGameType|SSavegameInfo|TravelerPlannerCheckpointOverview)(?=[\s,)\{])','',lowered)
    return lowered

PREAMBLE=r'''
'use strict';const assert=require('node:assert/strict');
Object.defineProperty(Array.prototype,'Size',{value:function(){return this.length;}});
Object.defineProperty(Array.prototype,'Clear',{value:function(){this.length=0;}});
Object.defineProperty(Array.prototype,'PushBack',{value:function(value){this.push(structuredClone(value));}});
const SGT_Manual=1,SGT_AutoSave=2;
let gameFixture,theGame,thePlayer,worldFixture,guiFixture,journalFixture,checkpoint,slots,slotMap,pauseActive,locks,calls,logs,safetyReason,hook,saveHook,loadHook,createFailed,liveSafety,listFailed;
var travelerTestClosePrepared,travelerTestLockOwned,travelerTestLockHandle,travelerTestLockWorld,travelerTestPauseOwned,travelerTestPauseWorld,travelerCheckpointProbeSessionToken;
function SSavegameInfo(){return {filename:'',slotType:0,slotIndex:0,comboStatus:0};}
function TravelerPlannerDeferredSnapshot(){return {success:false,reason:'',schemaVersion:1,loadSerial:0,checkpointRevision:0,deferralRevision:0,runKey:'',branchKey:'',records:[],visitHistory:[]};}
function TravelerPlannerCheckpointOverview(){return {success:false,reason:'',associationAssigned:false,initialized:false,runName:'',branchName:'',checkpointTitle:'',checkpointNote:'',loadSerial:0,checkpointRevision:0,stopCount:0,nativeSavePhase:0,nativeSaveRevision:0};}
var travelerPersistenceBeforeDeferrals,travelerPersistenceBeforeMetadata;
let metadataState,metadataReadHook;
function TravelerPlannerCheckpointOverviewRead(){if(metadataReadHook)metadataReadHook();return {...structuredClone(metadataState),loadSerial:checkpoint.loadSerial,checkpointRevision:checkpoint.revision};}
let deferralState,deferralReadHook;
function TravelerPlannerReadDeferrals(load,revision){if(deferralReadHook)deferralReadHook();if(load!==checkpoint.loadSerial||revision!==checkpoint.revision)return {...TravelerPlannerDeferredSnapshot(),reason:'stale_checkpoint'};return {...structuredClone(deferralState),loadSerial:load,checkpointRevision:revision};}
function TravelerPlannerCheckpointState(){return {success:false,schema:0,revision:0,loadSerial:0,initialized:false,runKey:'',branchKey:'',stops:[],preferences:{}};}
const StrLen=x=>x.length,StrMid=(x,n,l)=>x.substr(n,l),StrFindFirst=(x,y)=>x.indexOf(y);
function GetWorld(){if(hook)hook('world');return worldFixture;}
function GetGuiManager(){if(hook)hook('gui');return guiFixture;}
function GetJournalManager(){if(hook)hook('journal');return journalFixture;}
function TravelerCheckpointProbeSafety(token){return token===77?safetyReason:'session_token_mismatch';}
function TravelerTestLiveSafetyError(){return liveSafety;}
function TravelerPlannerCheckpointRead(){if(hook)hook('checkpoint');return structuredClone(checkpoint);}
function TravelerPlannerCheckpointCurrent(load,revision){if(hook)hook('current');return checkpoint.success&&checkpoint.loadSerial===load&&checkpoint.revision===revision;}
function IsPausedForReason(reason){assert.equal(reason,'TheTravelerVerificationSession');return pauseActive;}
function AreSavesLocked(){return locks.size>0;}
function GetNumSaveSlots(type){assert.equal(type,SGT_Manual);return slots;}
function ListSavedGames(saves,type){assert.equal(type,SGT_Manual);if(hook)hook('list');if(listFailed)return false;saves.splice(0,saves.length,...structuredClone([...slotMap.values()]));return true;}
function readSlot(type,slot,out){assert.equal(type,SGT_Manual);if(hook)hook('slot');const v=slotMap.get(slot);if(v)out(structuredClone(v));return !!v;}
function ReleaseNoSaveLock(id){calls.push(['release',id]);locks.delete(id);if(hook)hook('release');}
function CreateNoSaveLock(reason,unique,allow){assert.equal(reason,'TheTravelerVerificationSession');assert.equal(unique,true);assert.equal(allow,false);calls.push(['relock']);if(createFailed)return -1;locks.add(81);return 81;}
function SaveGame(type,slot){calls.push(['save',type,slot]);if(saveHook)saveHook();}
function LoadGameInit(info,death){calls.push(['load',structuredClone(info),death]);if(loadHook)loadHook();}
function LogChannel(channel,text){assert.equal(channel,'TheTravelerProbe');assert.ok(!/[\r\n]/.test(text));logs.push(text);}
function wrapped_OnSaveStarted(type){calls.push(['stock_start',type]);}
function wrapped_OnSaveCompleted(type,ok){calls.push(['stock_complete',type,ok]);}
function receipt(){return Object.fromEntries(logs.at(-1).split('|').slice(1).map(v=>{const n=v.indexOf('=');return [v.slice(0,n),v.slice(n+1)];}));}
function reset(){worldFixture={};guiFixture={TravelerCheckpointProbeSelectionMatches(stops,initialized){return initialized&&JSON.stringify(stops)===JSON.stringify(checkpoint.stops);}};journalFixture={};gameFixture=theGame={};thePlayer={};slots=32;slotMap=new Map();pauseActive=true;locks=new Set([71]);calls=[];logs=[];safetyReason='';hook=saveHook=loadHook=null;createFailed=false;liveSafety=0;listFailed=false;travelerPersistenceBaseline=[];
travelerTestClosePrepared=false;travelerTestLockOwned=travelerTestPauseOwned=true;travelerTestLockHandle=71;travelerTestLockWorld=travelerTestPauseWorld=worldFixture;travelerCheckpointProbeSessionToken=77;
travelerPersistenceToken=travelerPersistenceSession=travelerPersistencePhase=travelerPersistenceSlot=0;travelerPersistenceOperation=travelerPersistenceProof=travelerPersistenceReason='';travelerPersistenceWorld=travelerPersistenceGui=travelerPersistenceJournal=null;travelerPersistenceBefore=TravelerPlannerCheckpointState();travelerPersistenceCreated=SSavegameInfo();travelerPersistenceRelocking=false;travelerPersistenceBeforeDeferrals=TravelerPlannerDeferredSnapshot();metadataReadHook=null;travelerPersistenceBeforeMetadata=TravelerPlannerCheckpointOverview();metadataState={...TravelerPlannerCheckpointOverview(),success:true,initialized:true,stopCount:1,checkpointTitle:'Ciri / checkpoints',checkpointNote:'日本語 note\nNot attached to other saves'};deferralReadHook=null;deferralState={...TravelerPlannerDeferredSnapshot(),success:true,deferralRevision:2,runKey:'',branchKey:'',records:[{questId:"quest:STORY - Ciri's footsteps",objectiveId:'journal:Velen|goal',condition:'next_level',level:20,regionId:'',visitSerial:0}],visitHistory:[{regionId:'recorded-native-region',visitSerial:4}]};
checkpoint={success:true,schema:1,revision:3,loadSerial:1,initialized:true,runKey:'',branchKey:'',stops:[{questId:"quest:STORY - Ciri's footsteps",objectiveId:'journal:Velen|goal'}],preferences:{respectLevels:true,levelMargin:5,fastTravelMode:0,fastTravelThresholdMetres:0,ordinaryTravelMode:0,allowBoatShortcuts:true,preserveDestination:true,allowMeditation:true,includeRevealedLocations:false,informationScope:0,manualOrdering:false}};
Object.assign(gameFixture,{TravelerPersistenceArm,TravelerPersistenceSave,TravelerPersistenceLoad,TravelerPersistenceVerify,TravelerPersistenceFail,TravelerPersistenceReceipt,TravelerPersistenceAbort,TravelerPersistenceStatus});}
function arm(){TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),-1);assert.equal(receipt().stage,'armed');}
function complete(){OnSaveStarted(SGT_Manual);slotMap.set(4,{filename:'ManualSave_owned',slotType:SGT_Manual,slotIndex:4,comboStatus:0});OnSaveCompleted(SGT_Manual,true);}
let passed=0,failed=0;function test(name,fn){reset();try{fn();passed++;console.log('PASS '+name);}catch(e){failed++;console.error('FAIL '+name+': '+e.stack);}}
'''
TESTS=r'''
test('native list may include autosave even when manual filter is requested',()=>{slotMap.set(11,{filename:'AutoSave_11eed1_7ea49800_4ee2eca',slotType:SGT_AutoSave,slotIndex:11});slots=1;arm();assert.equal(travelerPersistenceBaseline.length,0);assert.deepEqual(calls,[]);assert.equal(slotMap.size,1);});
test('mixed native types preserve exact manual baseline and created manual delta',()=>{slotMap.set(11,{filename:'autosave',slotType:SGT_AutoSave,slotIndex:11});slotMap.set(12,{filename:'prior_manual',slotType:SGT_Manual,slotIndex:-1});arm();assert.deepEqual(travelerPersistenceBaseline.map(v=>v.filename),['prior_manual']);TravelerPersistenceSave(201);complete();assert.equal(travelerPersistencePhase,4);assert.equal(slotMap.get(11).filename,'autosave');assert.equal(calls.filter(v=>v[0]==='save').length,1);});
test('phase zero rejection echoes validated attempted authority without arming or saving',()=>{listFailed=true;TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),-1);const r=receipt();assert.equal(r.stage,'arm_rejected');assert.equal(r.phase,'0');assert.equal(r.operation,'a'.repeat(32));assert.equal(r.external_proof,'b'.repeat(64));assert.equal(r.session,'77');assert.equal(r.save_submitted,'false');assert.equal(travelerPersistencePhase,0);assert.equal(travelerPersistenceToken,0);assert.equal(travelerPersistenceOperation,'');assert.deepEqual(calls,[]);});
test('rejected second Arm cannot report phase zero or overwrite retained authority',()=>{arm();TravelerPersistenceArm(77,202,'c'.repeat(32),'d'.repeat(64),-1);const r=receipt();assert.equal(r.stage,'arm_rejected');assert.equal(r.phase,'1');assert.equal(r.operation,'a'.repeat(32));assert.equal(r.external_proof,'b'.repeat(64));assert.equal(r.save_submitted,undefined);assert.equal(travelerPersistenceToken,201);assert.deepEqual(calls,[]);});
test('arm only consumes native reads and records exact checkpoint, no save',()=>{arm();assert.deepEqual(calls,[]);assert.deepEqual(travelerPersistenceBefore.stops,checkpoint.stops);});
test('invalid authorization or unsafe protected session never arms',()=>{for(const f of [()=>TravelerPersistenceArm(77,0,'a'.repeat(32),'b'.repeat(64),-1),()=>TravelerPersistenceArm(77,201,'x'.repeat(32),'b'.repeat(64),-1),()=>TravelerPersistenceArm(78,201,'a'.repeat(32),'b'.repeat(64),-1)]){reset();f();assert.equal(travelerPersistencePhase,0);assert.deepEqual(calls,[]);}});
test('only stock allocator and available finite capacity may arm',()=>{for(const change of [()=>slots=0,()=>slots=-2,()=>{slots=1;slotMap.set(4,{filename:'existing',slotType:SGT_Manual,slotIndex:4});}]){reset();change();TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),-1);assert.equal(travelerPersistencePhase,0);assert.deepEqual(calls,[]);}for(const slot of [0,4,256,-2]){reset();TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),slot);assert.equal(travelerPersistencePhase,0);assert.deepEqual(calls,[]);}});
test('stock unlimited capacity still uses new allocator sentinel',()=>{slots=-1;arm();assert.equal(travelerPersistenceSlot,-1);assert.deepEqual(calls,[]);});
test('one Save releases only own lock while keeping pause',()=>{arm();locks.add(99);TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,0);assert.ok(locks.has(99));assert.equal(pauseActive,true);assert.equal(travelerTestLockOwned,true);assert.equal(receipt().reason,'foreign_save_lock');});
test('successful save callback ordering restores own lock before stock completion',()=>{arm();TravelerPersistenceSave(201);assert.deepEqual(calls,[['release',71],['save',SGT_Manual,-1]]);assert.equal(pauseActive,true);complete();assert.equal(travelerPersistencePhase,4);assert.equal(travelerTestLockOwned,true);assert.ok(calls.findIndex(v=>v[0]==='relock')<calls.findIndex(v=>v[0]==='stock_complete'));assert.equal(receipt().created_filename,'ManualSave_owned');});
test('save reentry before release and native save callback cannot resubmit',()=>{arm();hook=kind=>{if(kind==='list')TravelerPersistenceSave(201);};saveHook=()=>TravelerPersistenceSave(201);TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,1);});
test('native list change after arm fails before releasing protection',()=>{arm();slotMap.set(4,{filename:'foreign',slotType:SGT_Manual,slotIndex:4});TravelerPersistenceSave(201);assert.deepEqual(calls,[]);assert.equal(travelerPersistencePhase,9);});
test('world or checkpoint change before save fails closed',()=>{for(const change of [()=>worldFixture={},()=>checkpoint.revision++]){reset();arm();change();TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,0);}});
test('owned pause loss before save blocks release and SaveGame',()=>{arm();pauseActive=false;TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,0);assert.equal(receipt().reason,'pause_missing');});
test('release reentry invalidating close cannot reach SaveGame',()=>{arm();hook=kind=>{if(kind==='release')travelerTestClosePrepared=true;};TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,0);assert.equal(travelerPersistencePhase,9);assert.equal(pauseActive,true);});
test('completion before start or foreign callback burns trial and relocks',()=>{for(const [cb,reason] of [[()=>OnSaveCompleted(SGT_Manual,true),'completion_before_start'],[()=>OnSaveStarted(SGT_AutoSave),'foreign_save_started']]){reset();arm();TravelerPersistenceSave(201);cb();assert.equal(travelerPersistencePhase,9);assert.equal(receipt().reason,reason);assert.equal(travelerTestLockOwned,true);TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,1);}});
test('duplicate started and failed save cannot report success or replay',()=>{for(const cb of [()=>OnSaveStarted(SGT_Manual),()=>OnSaveCompleted(SGT_Manual,false)]){reset();arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);cb();assert.equal(travelerPersistencePhase,9);assert.equal(travelerTestLockOwned,true);}});
test('missing or malformed created save cannot authorize load',()=>{for(const bad of [null,{filename:'foreign|log',slotType:SGT_Manual,slotIndex:4},{filename:'manual',slotType:SGT_AutoSave,slotIndex:4},{filename:'manual',slotType:SGT_AutoSave,slotIndex:3}]){reset();arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);if(bad)slotMap.set(4,bad);OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,9);TravelerPersistenceLoad(201,'manual');assert.equal(calls.filter(v=>v[0]==='load').length,0);}});
test('failed relock cannot claim protected save completion',()=>{arm();TravelerPersistenceSave(201);createFailed=true;complete();assert.equal(travelerPersistencePhase,9);assert.equal(receipt().reason,'relock_failed');assert.equal(pauseActive,true);});
test('native created save loads once with exact native info and no death flag',()=>{arm();TravelerPersistenceSave(201);complete();loadHook=()=>TravelerPersistenceLoad(201,'ManualSave_owned');TravelerPersistenceLoad(201,'ManualSave_owned');TravelerPersistenceLoad(201,'ManualSave_owned');const writes=calls.filter(v=>v[0]==='load');assert.equal(writes.length,1);assert.deepEqual(writes[0],[ 'load',slotMap.get(4),false]);assert.equal(pauseActive,true);});
test('changed created filename or native slot identity cannot load',()=>{arm();TravelerPersistenceSave(201);complete();slotMap.set(4,{filename:'changed',slotType:SGT_Manual,slotIndex:4});TravelerPersistenceLoad(201,'ManualSave_owned');assert.equal(calls.filter(v=>v[0]==='load').length,0);assert.equal(travelerPersistencePhase,9);});
test('restored exact order/preferences require a newer load serial',()=>{arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');TravelerPersistenceVerify(201);assert.equal(receipt().reason,'restored_checkpoint_mismatch');checkpoint.loadSerial++;TravelerPersistenceVerify(201);assert.equal(receipt().stage,'restoration_matched');assert.equal(travelerPersistencePhase,6);});
test('older checkpoint order or any run preference mismatch cannot pass',()=>{for(const change of [()=>checkpoint.revision--,()=>checkpoint.stops[0].objectiveId='journal:other',()=>checkpoint.preferences.allowBoatShortcuts=false]){reset();arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');checkpoint.loadSerial++;change();TravelerPersistenceVerify(201);assert.notEqual(receipt().stage,'restoration_matched');}});
test('restored saved fields alone do not certify unapplied manual GUI state',()=>{arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');checkpoint.loadSerial++;guiFixture.TravelerCheckpointProbeSelectionMatches=()=>false;TravelerPersistenceVerify(201);assert.equal(receipt().reason,'restored_manual_selection_mismatch');});
test('lost unsaved memo is reported without loading or synthetic proof',()=>{TravelerPersistenceVerify(201);assert.equal(receipt().reason,'load_memo_missing');assert.deepEqual(calls,[]);});
test('explicit abort reconciles lost completion by relocking but never saving again',()=>{arm();TravelerPersistenceSave(201);traveler_isolated_persistence_abort(201);assert.equal(receipt().reason,'save_completion_unknown');assert.equal(travelerTestLockOwned,true);OnSaveStarted(SGT_Manual);OnSaveCompleted(SGT_Manual,true);TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,1);assert.equal(travelerPersistencePhase,9);});
test('receipt structural bounded, filesystem authority is explicitly external',()=>{arm();TravelerPersistenceSave(201);complete();assert.ok(logs.every(v=>v.length<650&&!v.includes('journal:')&&!v.includes('quest:')));assert.equal(receipt().native_filesystem_verified,'false');assert.equal(calls.filter(v=>v[0]==='stock_start').length,1);assert.equal(calls.filter(v=>v[0]==='stock_complete').length,1);});

test('complete native baseline is bounded unique and list failures stop before Save',()=>{for(const setup of [()=>listFailed=true,()=>slotMap.set(4,{filename:'bad|name',slotType:SGT_Manual,slotIndex:4}),()=>{slotMap.set(1,{filename:'same',slotType:SGT_Manual,slotIndex:-1});slotMap.set(2,{filename:'same',slotType:SGT_Manual,slotIndex:-1});},()=>{slots=-1;for(let i=0;i<256;i++)slotMap.set(i,{filename:'old'+i,slotType:SGT_Manual,slotIndex:i});}]){reset();setup();TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),-1);assert.equal(travelerPersistencePhase,0);assert.deepEqual(calls,[]);}});
test('new native slot index is opaque including negative and repeated metadata',()=>{slotMap.set(1,{filename:'existing',slotType:SGT_Manual,slotIndex:-1,comboStatus:0});arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);slotMap.set(2,{filename:'new_native',slotType:SGT_Manual,slotIndex:-1,comboStatus:0});OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,4);assert.equal(travelerPersistenceSlot,-1);TravelerPersistenceLoad(201,'new_native');assert.deepEqual(calls.find(v=>v[0]==='load'),['load',slotMap.get(2),false]);});
test('completion preserves all old identities and requires exactly one new filename',()=>{for(const change of [()=>slotMap.delete(1),()=>{slotMap.get(1).slotIndex=8;},()=>slotMap.set(3,{filename:'second_new',slotType:SGT_Manual,slotIndex:3})]){reset();slotMap.set(1,{filename:'old',slotType:SGT_Manual,slotIndex:1});arm();TravelerPersistenceSave(201);OnSaveStarted(SGT_Manual);slotMap.set(2,{filename:'new',slotType:SGT_Manual,slotIndex:2});change();OnSaveCompleted(SGT_Manual,true);assert.equal(travelerPersistencePhase,9);assert.equal(travelerTestLockOwned,true);assert.equal(receipt().reason,'created_save_delta');}});
test('reordering native enumeration is harmless but duplicate created filename is rejected',()=>{slotMap.set(1,{filename:'old1',slotType:SGT_Manual,slotIndex:1});slotMap.set(2,{filename:'old2',slotType:SGT_Manual,slotIndex:2});arm();const old=slotMap.get(1);slotMap.delete(1);slotMap.set(1,old);TravelerPersistenceSave(201);assert.equal(calls.filter(v=>v[0]==='save').length,1);OnSaveStarted(SGT_Manual);slotMap.set(3,{filename:'new',slotType:SGT_Manual,slotIndex:3});slotMap.set(4,{filename:'new',slotType:SGT_Manual,slotIndex:4});OnSaveCompleted(SGT_Manual,true);assert.equal(receipt().reason,'native_list_duplicate');});


test('restored exact deferred rules/history and revision are required, not only stops',()=>{for(const change of [()=>deferralState.deferralRevision--,()=>deferralState.records=[],()=>deferralState.records[0].questId='quest:wrong',()=>deferralState.records[0].objectiveId='journal:wrong',()=>deferralState.records[0].condition='manual',()=>deferralState.records[0].level++,()=>deferralState.records[0].regionId='other',()=>deferralState.records[0].visitSerial++,()=>deferralState.visitHistory=[],()=>deferralState.visitHistory[0].regionId='other',()=>deferralState.visitHistory[0].visitSerial++,()=>deferralState.runKey='other',()=>deferralState.branchKey='other']){reset();arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');checkpoint.loadSerial++;change();TravelerPersistenceVerify(201);assert.equal(receipt().reason,'restored_deferrals_mismatch');assert.notEqual(receipt().stage,'restoration_matched');}});
test('deferred metadata read failure prevents arm with no Save/lock effects',()=>{deferralState.success=false;deferralState.reason='unsupported_deferral_state';TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),-1);assert.equal(travelerPersistencePhase,0);assert.equal(receipt().reason,'unsupported_deferral_state');assert.deepEqual(calls,[]);});
test('late deferred read checkpoint change cannot arm or certify Verify',()=>{deferralReadHook=()=>checkpoint.revision++;TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),-1);assert.equal(travelerPersistencePhase,0);assert.deepEqual(calls,[]);reset();arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');checkpoint.loadSerial++;deferralReadHook=()=>checkpoint.revision++;TravelerPersistenceVerify(201);assert.notEqual(receipt().stage,'restoration_matched');});

test('named checkpoint title/note/grouping flags restored exactly under new load',()=>{arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');checkpoint.loadSerial++;metadataState.nativeSavePhase=2;metadataState.nativeSaveRevision=3;TravelerPersistenceVerify(201);assert.equal(receipt().stage,'restoration_matched');assert.equal(receipt().metadata_verified,'true');assert.equal(receipt().native_filesystem_verified,'false');});
test('every named metadata field mismatch rejects restoration with no second Save',()=>{for(const change of [()=>metadataState.runName='Run A',()=>metadataState.branchName='Branch B',()=>metadataState.checkpointTitle='Changed',()=>metadataState.checkpointNote='別の note',()=>metadataState.associationAssigned=true,()=>metadataState.initialized=false,()=>metadataState.stopCount++]){reset();arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');checkpoint.loadSerial++;change();TravelerPersistenceVerify(201);assert.equal(receipt().reason,'restored_metadata_mismatch');assert.notEqual(receipt().stage,'restoration_matched');assert.equal(calls.filter(v=>v[0]==='save').length,1);}});
test('failed overview cannot Arm or claim metadata restoration',()=>{metadataState.success=false;metadataState.reason='unsupported_label_schema';TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),-1);assert.equal(travelerPersistencePhase,0);assert.deepEqual(calls,[]);reset();arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');checkpoint.loadSerial++;metadataState.success=false;metadataState.reason='invalid_labels';TravelerPersistenceVerify(201);assert.equal(receipt().reason,'invalid_labels');assert.notEqual(receipt().stage,'restoration_matched');});
test('overview getter checkpoint reentry rejects capture and certification',()=>{metadataReadHook=()=>checkpoint.revision++;TravelerPersistenceArm(77,201,'a'.repeat(32),'b'.repeat(64),-1);assert.equal(travelerPersistencePhase,0);assert.deepEqual(calls,[]);reset();arm();TravelerPersistenceSave(201);complete();TravelerPersistenceLoad(201,'ManualSave_owned');checkpoint.loadSerial++;metadataReadHook=()=>checkpoint.revision++;TravelerPersistenceVerify(201);assert.equal(receipt().reason,'restored_metadata_context_changed');assert.notEqual(receipt().stage,'restoration_matched');});
if(failed)process.exit(1);console.log(passed+' actual persistence WS tests passed');
'''

def run(source):
    with tempfile.TemporaryDirectory(prefix='traveler-persistence-ws-') as d:
        p=Path(d)/'test.cjs';p.write_text(PREAMBLE+transpile(source)+TESTS)
        return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='')
    if r.returncode:return r.returncode
    if '--mutations' in sys.argv:
        mutations={
            'manual type filter omitted':('if (listed[i].slotType != SGT_Manual) continue;', ''),
            'rejected attempted authority lost':('else TravelerPersistenceArmRejected(sessionToken, token, operationId, externalProof, reason);', 'else TravelerPersistenceReceipt("arm_rejected", token, reason);'),
            'save replay':('if (travelerPersistencePhase != 1 || token != travelerPersistenceToken)', 'if (token != travelerPersistenceToken)'),
            'changed baseline allowed':('saves.Size() != travelerPersistenceBaseline.Size() || !TravelerPersistenceBaselineCurrent(saves)','false'),
            'pause loss ignored':('if (!IsPausedForReason("TheTravelerVerificationSession"))','if (false)'),
            'wrong callback type':('if (type != SGT_Manual) TravelerPersistenceFail','if (false) TravelerPersistenceFail'),
            'completion ordering ignored':('if (travelerPersistencePhase != 3) reason','if (false) reason'),
            'deferred metadata ignored':('!traveler_persistence_deferrals_equal(deferrals, travelerPersistenceBeforeDeferrals)', 'false'),
            'deferred revision ignored':('a.deferralRevision != b.deferralRevision', 'false'),
            'visit history ignored':('a.visitHistory[i].regionId != b.visitHistory[i].regionId || a.visitHistory[i].visitSerial != b.visitHistory[i].visitSerial', 'false'),
            'named metadata ignored':('!traveler_persistence_metadata_equal(metadata, travelerPersistenceBeforeMetadata)', 'false'),
            'note ignored':('a.checkpointNote == b.checkpointNote', 'true'),
            'metadata context ignored':('metadata.loadSerial != checkpoint.loadSerial || metadata.checkpointRevision != checkpoint.revision', 'false'),
            'order ignored':('checkpoint.stops[i].objectiveId != travelerPersistenceBefore.stops[i].objectiveId','false'),
        }
        # Native pause-loss mutation has its own protected scenario appended.
        for name,(before,after) in mutations.items():
            assert before in source,name
            mutated=source.replace(before,after)
            if name=='pause loss ignored':
                mutated=mutated.replace('reason = TravelerPersistenceSafety(token, false);','reason = TravelerPersistenceSafety(token, false);',1)
            result=run(mutated)
            assert result.returncode and 'FAIL ' in result.stderr and 'SyntaxError' not in result.stderr,name
        print(str(len(mutations))+' persistence WS mutations rejected')
    print('Source SHA256 '+hashlib.sha256(source.encode()).hexdigest());return 0
if __name__=='__main__':raise SystemExit(main())

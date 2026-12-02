#!/usr/bin/env python3
"""Actual preset AS menu decisions; native controls/text rendering are boundaries."""
from pathlib import Path
import argparse, importlib.util, json, subprocess
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('preset_management_ui',ROOT/'test-management-ui.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
SOURCE=ROOT/'source/PlannerSettingsPresets.as.inc'
FIXTURE=r'''
const int=x=>Number(x)|0;
let teContext=null,gamepad=false,editor=null;
const InputManager={getInstance(){return {isGamepad(){return gamepad;}};}};
function TextFormat(){}
function teClose(){teContext=null;editor=null;}
function teOpen(title,value,max,multi,format,accept,current){editor={accept,current};teContext={};return true;}
function lbText(k){return 'native_'+k;}
function lbPlain(v){return v.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
const managementReset=reset;
reset=function(){managementReset();psSerial=psRead=0;psHead='';psPending=psEntry=psCurrent=psDraft=psRender=null;psActive=false;psRows=[];psCancels=[];gamepad=false;teClose();psInit();};
const shared=Object.entries(SCHEMA.fields).filter(([k])=>k!=='onboarding_completed').map(([k,v])=>v.default.length+':'+v.default).join('');
const run='1|5|0|0|0|1|1|1|0|0|0';
function snapshot(patch={}){return {schemaVersion:1,requestId:psPending.token,kind:psPending.kind,success:true,applied:false,reason:'',durabilityVerified:false,runSourcesAvailable:false,head:'1:0:1:1',currentRun:run,currentShared:shared,load:7,checkpointRevision:4,rows:[{id:'preset:1',label:'My preset',run,shared}],...patch};}
function presetOpen(patch={}){ready();psEntry=psNode('home',psText('title'));psSelect(psEntry);psFrame({});psReceive(snapshot(patch));}
function rows(){return menuListModule.mcList.dataProvider;}
function select(action){const row=rows().find(x=>x.action===action);assert.ok(row,'missing action '+action);psSelect(row);return row;}
function frame(){psFrame({});}
function calls(name){return events.filter(e=>e.name===name);}
function openPreset(){presetOpen();select('open');}
'''
CASES=r'''
test('native menu entry only queues read and no new keyboard/controller bindings',()=>{ready();psEntry=psNode('home',psText('title'));psSelect(psEntry);assert.equal(calls('OnPlannerPresetRead').length,0);frame();assert.equal(calls('OnPlannerPresetRead').length,1);assert.ok(events.every(e=>!e.name||!e.name.includes('LoadGame')));assert.equal(Object.hasOwn(psEntry,'key'),false);});
test('preset names are escaped and run copy availability is honest',()=>{presetOpen({rows:[{id:'preset:1',label:'<b>日本語 &',run,shared}]});assert.ok(rows().some(r=>r.label==='&lt;b&gt;日本語 &amp;'));assert.ok(rows().some(r=>r.label.endsWith('copy_unavailable')&&r.action===''));});
test('opening and previewing all scope fields is read-only',()=>{openPreset();select('preview_run');assert.equal(rows().length,11);handleNavigateBack();select('preview_shared');assert.equal(rows().length,12);assert.equal(calls('OnPlannerPresetCommit').length,0);});
test('run Apply requires scope confirmation then dispatches exactly once',()=>{openPreset();select('apply_run_confirm');assert.ok(rows()[0].label.endsWith('apply_run_confirm'));assert.equal(rows().length,13);assert.equal(calls('OnPlannerPresetCommit').length,0);select('apply_run');assert.equal(calls('OnPlannerPresetCommit').length,0);frame();frame();assert.equal(calls('OnPlannerPresetCommit').length,1);assert.deepEqual(calls('OnPlannerPresetCommit')[0].args,[2,1,'1:0:1:1','apply_run','preset:1','My preset',true]);});
test('Back from confirmation never applies and keeps current target draft',()=>{openPreset();select('apply_shared_confirm');handleNavigateBack();frame();assert.equal(calls('OnPlannerPresetCommit').length,0);assert.equal(psDraft.id,'preset:1');});
test('main menu shared-only template cannot offer run Apply',()=>{presetOpen({currentRun:'',rows:[{id:'preset:1',label:'Shared',run:'',shared}]});select('open');assert.equal(rows().some(r=>r.action==='apply_run_confirm'),false);select('apply_shared_confirm');assert.equal(rows().length,14);});
test('keyboard naming edits only the snapshot draft until explicit Save',()=>{presetOpen();select('new');select('name');assert.ok(editor.current());editor.accept('New name');teClose();frame();assert.equal(psDraft.label,'New name');assert.equal(calls('OnPlannerPresetCommit').length,0);select('save_confirm');select('save');frame();assert.deepEqual(calls('OnPlannerPresetCommit')[0].args,[2,1,'1:0:1:1','save','','New name',true]);});
test('late keyboard callback cannot rename a different preset or view',()=>{openPreset();select('name');const old=editor;handleNavigateBack();assert.equal(old.current(),false);old.accept('Wrong');assert.equal(psDraft.label,'My preset');teClose();frame();assert.equal(calls('OnPlannerPresetCommit').length,0);});
test('controller native text reply preserves read authority and still needs Save',()=>{presetOpen();select('new');gamepad=true;select('name');frame();assert.deepEqual(calls('OnPlannerPresetEdit')[0].args,[2,1,'1:0:1:1','']);psReceive(snapshot({text:'Controller name'}));frame();assert.equal(psRead,1);assert.equal(psDraft.label,'Controller name');assert.equal(calls('OnPlannerPresetCommit').length,0);select('save_confirm');select('save');frame();assert.equal(calls('OnPlannerPresetCommit')[0].args[0],3);});
test('rename/delete always refer to immutable preset ID and require confirmation',()=>{openPreset();psDraft.label='Renamed';psDetail();select('rename_confirm');select('rename');frame();assert.equal(calls('OnPlannerPresetCommit')[0].args[4],'preset:1');assert.equal(calls('OnPlannerPresetCommit')[0].args[5],'Renamed');reset();openPreset();select('delete_confirm');assert.equal(calls('OnPlannerPresetCommit').length,0);select('delete');frame();assert.equal(calls('OnPlannerPresetCommit')[0].args[3],'delete');});
test('successful apply consumes UI draft and refreshes only on later frame',()=>{openPreset();select('apply_run_confirm');select('apply_run');frame();psReceive(snapshot({applied:true}));assert.equal(psRead,0);assert.equal(psDraft,null);assert.equal(calls('OnPlannerPresetRead').length,1);frame();assert.equal(calls('OnPlannerPresetRead').length,1);frame();assert.equal(calls('OnPlannerPresetRead').length,2);assert.equal(calls('OnPlannerPresetCommit').length,1);});
test('duplicate-name failure offers a fresh read without silent overwrite/retry',()=>{openPreset();select('delete_confirm');select('delete');frame();psReceive(snapshot({success:false,reason:'duplicate_name'}));assert.ok(rows()[0].label.endsWith('duplicate_name'));frame();assert.equal(calls('OnPlannerPresetCommit').length,1);assert.equal(rows()[1].action,'retry');});
test('Back during in-flight operation rejects late replies and queues matching cancel',()=>{openPreset();select('delete_confirm');select('delete');frame();const result=snapshot({applied:true});handleNavigateBack();const old=rows();psReceive(result);assert.equal(rows(),old);frame();frame();assert.equal(calls('OnPlannerPresetCancel').at(-1).args[0],2);assert.equal(psRead,0);});
test('foreign, malformed or duplicate preset replies cannot install authority',()=>{for(const change of [{requestId:99},{currentRun:'2|5|0|0|0|1|1|1|0|0|0'},{currentShared:'1:x'},{rows:[{id:'preset:1',label:'a',run,shared},{id:'preset:1',label:'b',run,shared}]}]){reset();ready();psEntry=psNode('home','Presets');psSelect(psEntry);frame();psReceive(snapshot(change));assert.equal(psRead,0);assert.ok(psPending);}});
test('late envelope getter cannot replace newer UI intent',()=>{ready();psEntry=psNode('home','Presets');psSelect(psEntry);frame();const result=snapshot();Object.defineProperty(result,'rows',{get(){psCancel();return [];}});psReceive(result);assert.equal(psRead,0);assert.equal(psActive,false);});
test('closing parent management discards preset state without writes',()=>{openPreset();psCancel();frame();assert.equal(psDraft,null);assert.equal(psRead,0);assert.equal(calls('OnPlannerPresetCommit').length,0);assert.equal(calls('OnPlannerPresetCancel').length,1);});
console.log(passed+' actual preset AS cases passed; native rendering/input not simulated');
'''
def run(source):
    code='const SCHEMA='+json.dumps(M.SCHEMA)+';'+M.PRE+M.M.syntax(M.SOURCE.read_text())+M.M.syntax(source)+FIXTURE+CASES
    return subprocess.run(['node','-e',code],capture_output=True,text=True,timeout=30)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    if a.mutations:
        for label,before,after in [('view fence','request.view!==psTop() ||',''),('replay','if(request.sent===true)return;',''),('row identity','seen[id] ||',''),('scope confirmation','if(psRequest(action))','if(psRequest("apply_shared"))')]:
            assert before in source;r=run(source.replace(before,after));assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,label;print('PASS mutation '+label)
if __name__=='__main__':main()

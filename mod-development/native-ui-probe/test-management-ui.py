#!/usr/bin/env python3
"""Actual management AS over native menu-stack/list boundaries, no AVM2 claim."""
from pathlib import Path
import importlib.util,json,subprocess,argparse
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('mg_syntax',ROOT/'test-minimap-guidance.py');M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
SOURCE=ROOT/'source/PlannerManagement.as.inc'
SCHEMA=json.loads((ROOT/'source/planner-shared-settings-schema.json').read_text())
PRE=r'''
const assert=require('node:assert/strict');let previousContainers,previousEntries,previousSelections,menuListModule,visible,events,listeners,now,passed=0;
const CommonUtils={getLocalization:k=>k};const IGMActionType_MenuHolder=2,ACTION_USE='use',ACTION_CLOSE='close';const NavigationCode={GAMEPAD_A:'a',GAMEPAD_B:'b'},KeyCode={E:69};const Event={ENTER_FRAME:'frame'};const mcInputFeedbackModule={appendButton(){}};
function DataProvider(rows){return rows.slice();}function getTimer(){return now;}
function GameEvent(type,name,args){Object.assign(this,{type,name,args});}GameEvent.CALL='call';GameEvent.REGISTER='register';
function dispatchEvent(e){events.push(e);}function addEventListener(type,cb){listeners[type]=cb;}
function setListData(rows,index=0){menuListModule.mcList.dataProvider=rows;menuListModule.mcList.selectedIndex=index;}
function storeCurrentMenuState(data,panel){previousEntries.push(menuListModule.mcList.dataProvider);previousSelections.push(menuListModule.mcList.selectedIndex);previousContainers.push(data);}
function handleNavigateBack(){setListData(previousEntries.pop(),previousSelections.pop());previousContainers.pop();}
function reset(){previousContainers=[];previousEntries=[];previousSelections=[];menuListModule={mcList:{dataProvider:[],selectedIndex:0}};events=[];listeners={};visible=true;now=100;mgSerial=mgRead=0;mgPending=mgEntry=null;mgRows=[];mgActive=false;mgInit();}
function open(){const stock=[{id:'continue',tag:7,type:11},{id:'load',tag:3,type:4}];setListData(mgAppend(stock));mgSelect(mgEntry);mgFrame({});return stock;}
function response(){return {schemaVersion:1,kind:'shared_preferences',requestId:mgPending.token,success:true,archiveAvailable:false,rows:Object.entries(SCHEMA.fields).filter(([k])=>!['onboarding_completed','world_route_remembered_mode'].includes(k)).map(([key,d])=>({key,value:d.default,stored:d.default}))};}
function ready(){open();mgReceive(response());}
function choose(){const shared=menuListModule.mcList.dataProvider[0];mgSelect(shared);const field=menuListModule.mcList.dataProvider.find(x=>x.id.endsWith('map_planner_enabled'));mgSelect(field);const value=menuListModule.mcList.dataProvider[0];mgSelect(value);mgFrame({});return value;}
function test(n,f){reset();try{f();passed++;}catch(e){console.error('FAIL',n);throw e;}}
'''
CASES=r'''
test('native menu rows and tags retained in order without load/input calls',()=>{const source=[{id:'load',tag:91,type:4}],out=mgAppend(source);assert.equal(source.length,1);assert.equal(out.length,2);assert.equal(out[0],source[0]);assert.equal(out[0].tag,91);assert.ok(events.every(e=>e.type==='register'));});
test('foreign duplicate ID never overwritten or duplicated',()=>{const source=[{id:'traveler.management.home',foreign:true}];const out=mgAppend(source);assert.equal(out.length,1);assert.equal(out[0],source[0]);});
test('open uses stock list stack and only later frame requests native read',()=>{setListData(mgAppend([]));assert.equal(mgSelect(mgEntry),true);assert.equal(previousContainers[0],mgEntry);assert.ok(!events.some(e=>e.type==='call'));mgFrame({});assert.equal(events.at(-1).name,'OnPlannerManagementRead');mgFrame({});assert.equal(events.filter(e=>e.name==='OnPlannerManagementRead').length,1);});
test('response exposes shared settings and explicit unavailable archive',()=>{ready();const rows=menuListModule.mcList.dataProvider;assert.equal(rows.length,2);assert.equal(rows[0].subElements.length,10);assert.equal(rows[1].unavailable,true);assert.ok(rows[1].label.endsWith('archive_unavailable'));assert.equal(mgOptions('world_route_mode').length,0);});
test('opening preferences and backing out never writes',()=>{ready();mgSelect(menuListModule.mcList.dataProvider[0]);handleNavigateBack();mgFrame({});assert.ok(!events.some(e=>e.name==='OnPlannerManagementApply'));});
test('selecting exact choice emits once with read correlation',()=>{ready();choose();const e=events.at(-1);assert.equal(e.name,'OnPlannerManagementApply');assert.deepEqual(e.args,[2,1,'map_planner_enabled','false']);mgFrame({});assert.equal(events.filter(x=>x.name==='OnPlannerManagementApply').length,1);});
test('successful Apply returns home and rereads without load or second write',()=>{ready();choose();mgReceive({schemaVersion:1,kind:'apply_shared_preference',requestId:2,readRequestId:1,key:'map_planner_enabled',success:true,durabilityVerified:false});assert.equal(mgTop(),mgEntry);mgFrame({});assert.equal(events.at(-1).name,'OnPlannerManagementRead');assert.equal(events.at(-1).args[0],3);});
test('late response after Back cannot replace native menu',()=>{open();const d=response();handleNavigateBack();const before=menuListModule.mcList.dataProvider;mgReceive(d);mgFrame({});assert.equal(menuListModule.mcList.dataProvider,before);assert.equal(mgActive,false);assert.equal(events.at(-1).name,'OnPlannerManagementCancel');});
test('back during mutation cancels UI request and rejects late result',()=>{ready();choose();handleNavigateBack();const old=menuListModule.mcList.dataProvider;mgReceive({schemaVersion:1,kind:'apply_shared_preference',requestId:2,readRequestId:1,key:'map_planner_enabled',success:true,durabilityVerified:false});assert.equal(menuListModule.mcList.dataProvider,old);mgFrame({});assert.equal(mgPending,null);assert.equal(mgRead,0);assert.equal(events.at(-1).name,'OnPlannerManagementCancel');});
test('malformed duplicate fields never present accepted draft',()=>{open();const d=response();d.rows[1]=d.rows[0];mgReceive(d);assert.equal(mgRead,0);assert.notEqual(mgPending,null);});
test('timeout cancels exact token without retry and offers explicit read retry',()=>{open();now+=5001;mgFrame({});assert.equal(mgPending,null);assert.equal(events.at(-1).name,'OnPlannerManagementCancel');mgFrame({});assert.equal(events.filter(e=>e.name==='OnPlannerManagementRead').length,1);const retry=menuListModule.mcList.dataProvider[1];assert.equal(retry.retry,true);mgSelect(retry);mgFrame({});assert.equal(events.filter(e=>e.name==='OnPlannerManagementRead').length,2);});
test('unrelated native entries remain outside owned action handler',()=>{assert.equal(mgSelect({id:'native',tag:3,type:4}),false);assert.equal(mgSerial,0);});
test('matching Apply getter cannot retire or navigate over a newer read',()=>{ready();choose();let fresh=0,reads=0;const view=mgTop();const data={schemaVersion:1,kind:'apply_shared_preference',requestId:2,readRequestId:1,key:'map_planner_enabled',get success(){reads++;mgCancel();mgRequest('read');fresh=mgPending.token;return true;},durabilityVerified:false};mgReceive(data);assert.equal(reads,1);assert.equal(mgPending.token,fresh);assert.equal(fresh,3);assert.equal(mgTop(),view);assert.equal(mgPending.sent,false);});
console.log(passed+' management AS cases passed');
'''
def run(s):return subprocess.run(['node','-e','const SCHEMA='+json.dumps(SCHEMA)+';'+PRE+M.syntax(s)+CASES],capture_output=True,text=True,timeout=30)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();s=SOURCE.read_text();r=run(s);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  for name,before,after in [('native rows dropped','nativeEntries.concat()','[]'),('view ownership removed','request.view!==mgTop() ||',''),('duplicate read repeated','if(request.sent===true)return;',''),('archive fabricated','unavailable.unavailable=true','unavailable.unavailable=false'),('late response intent fence removed','if(mgPending!==request || !mgActive || request.view!==mgTop())return;','')]:
   assert before in s;r=run(s.replace(before,after));assert r.returncode and 'FAIL' in r.stderr and 'SyntaxError' not in r.stderr,name
   print('PASS mutant',name)
if __name__=='__main__':main()

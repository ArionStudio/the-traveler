#!/usr/bin/env python3
"""Execute actual pre-load management WS at mocked native boundaries."""
import re,subprocess,tempfile,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_management.ws'
def transpile(text):
 text=re.sub(r'//[^\n]*','',text)
 text=re.sub(r'@\w+\([^\n]+\)\s*','',text)
 text=re.sub(r'struct TravelerSharedPreferenceRead\s*\{[^}]+\}','',text)
 text=re.sub(r'var result\s*:\s*TravelerSharedPreferenceRead;', 'var result={available:false,storedValueValid:false,usedDefault:false,value:"",storedValue:"",reason:""};',text)
 text=re.sub(r'\bprivate\s+','',text).replace('event ','function ')
 text=re.sub(r'\((?:CInGameConfigWrapper|CR4Menu)\)','',text)
 text=re.sub(r'\bthis\b','menuFixture',text)
 text=re.sub(r'var ([\w, ]+)\s*:\s*array<string>;',r'var \1=[];',text)
 text=re.sub(r'var ([\w, ]+)\s*:\s*int;',lambda m:'var '+','.join(v.strip()+'=0' for v in m[1].split(','))+';',text)
 text=re.sub(r'var ([\w, ]+)\s*:\s*bool;',lambda m:'var '+','.join(v.strip()+'=false' for v in m[1].split(','))+';',text)
 text=re.sub(r'var ([\w, ]+)\s*:\s*\w+;',r'var \1;',text)
 text=re.sub(r':\s*(?:int|bool|string|void|CR4Game|CInGameConfigWrapper|TravelerSharedPreferenceRead)(?=[\s,)\{])','',text)
 text=text.replace('.Size()', '.length').replace('.Clear()', '.splice(0)').replace('.PushBack(', '.push(')
 return text
BASE=(ROOT/'source/planner_shared_preferences.ws').read_text().split('// This explicit diagnostic')[0]
FIXTURE=r'''
const assert=require('node:assert/strict');const StrLen=s=>s.length;
let theGame,values,writes,flushed,publications,menuFixture={},currentMenu,cfg,gui,readHook,writeHook,flushHook,storageHook,passed=0;
let m_flashValueStorage;
function reset(){values=new Map();writes=[];flushed=0;publications=[];readHook=writeHook=flushHook=storageHook=null;currentMenu=menuFixture;travelerManagementRequest=travelerManagementReadRequest=0;travelerManagementActive=false;travelerManagementStored=[];
 cfg={GetRawConfigValueByStr(g,k){const v=values.get(k)||'';if(readHook)readHook(k);return v;},SetRawConfigValueByStr(g,k,v){writes.push([g,k,v]);values.set(k,v);if(writeHook)writeHook(k);}};
 gui={GetRootMenu(){return currentMenu;}};theGame={GetInGameConfigWrapper(){return cfg;},GetGuiManager(){return gui;},SaveUserSettings(){flushed++;if(flushHook)flushHook();}};
 m_flashValueStorage={CreateTempFlashObject(){if(storageHook)storageHook();return {data:{},SetMemberFlashString(k,v){this.data[k]=v;},SetMemberFlashBool(k,v){this.data[k]=v;},SetMemberFlashInt(k,v){this.data[k]=v;},SetMemberFlashArray(k,v){this.data[k]=v.data;}};},CreateTempFlashArray(){return {data:[],PushBackFlashObject(v){this.data.push(v.data);}};},SetFlashObject(k,v){publications.push(v.data);}};
}
function test(n,f){reset();try{f();passed++;}catch(e){console.error('FAIL',n);throw e;}}
function read(){OnPlannerManagementRead(1);assert.equal(publications.at(-1)?.success,true);}
'''
CASES=r'''
test('pre-load read requires no player/world and never mutates',()=>{read();const d=publications[0];assert.equal(d.rows.length,11);assert.equal(d.archiveAvailable,false);assert.equal(d.archiveReason,'independent_registry_unavailable');assert.equal(d.rows.find(r=>r.key==='minimap_lookahead_visits').value,'5');assert.deepEqual(writes,[]);assert.equal(flushed,0);});
test('hidden lifecycle fields excluded',()=>{read();const keys=publications[0].rows.map(r=>r.key);assert.equal(new Set(keys).size,11);assert.ok(!keys.includes('onboarding_completed'));assert.ok(!keys.includes('world_route_remembered_mode'));assert.equal(TravelerManagementKey(-1),'');assert.equal(TravelerManagementKey(11),'');});
test('exact menu chain accepts child of native root',()=>{currentMenu={GetSubMenu(){return menuFixture;}};read();});
test('foreign menu and absent game cannot browse',()=>{currentMenu={GetSubMenu(){return null;}};OnPlannerManagementRead(1);assert.equal(publications.length,0);theGame=null;OnPlannerManagementRead(2);assert.equal(publications.length,0);});
test('explicit change single namespace/write/flush keeps unrelated prefs',()=>{values.set('world_route_mode','always');read();OnPlannerManagementApply(2,1,'minimap_lookahead_visits','8');assert.deepEqual(writes,[['the_traveler_shared','minimap_lookahead_visits','8']]);assert.equal(flushed,1);assert.equal(values.get('world_route_mode'),'always');assert.equal(publications.at(-1).success,true);assert.equal(publications.at(-1).durabilityVerified,false);});
test('same request/reused read cannot replay mutation',()=>{read();OnPlannerManagementApply(2,1,'map_planner_enabled','false');OnPlannerManagementApply(2,1,'map_planner_enabled','true');OnPlannerManagementApply(3,1,'minimap_lookahead_visits','8');assert.equal(writes.length,1);});
test('stale profile value is not overwritten',()=>{read();values.set('map_planner_enabled','false');OnPlannerManagementApply(2,1,'map_planner_enabled','true');assert.equal(writes.length,0);assert.equal(publications.at(-1).reason,'stale_preference');});
test('cancelled pane cannot apply',()=>{read();OnPlannerManagementCancel(1);OnPlannerManagementApply(2,1,'map_planner_enabled','false');assert.equal(writes.length,0);});
test('run/hidden/paired mode fields and invalid values cannot write',()=>{read();for(const [k,v] of [['runName','x'],['onboarding_completed','true'],['world_route_remembered_mode','always'],['world_route_mode','always'],['minimap_lookahead_visits','21'],['map_planner_enabled','1']])OnPlannerManagementApply(2,1,k,v);assert.equal(writes.length,0);assert.equal(travelerManagementRequest,1);});
test('close in CAS native getter prevents write',()=>{read();readHook=()=>currentMenu=null;OnPlannerManagementApply(2,1,'map_planner_enabled','false');assert.equal(writes.length,0);assert.equal(publications.length,1);});
test('new read during old CAS cannot be overwritten by old Apply',()=>{read();readHook=()=>{readHook=null;OnPlannerManagementRead(3);};OnPlannerManagementApply(2,1,'map_planner_enabled','false');assert.equal(writes.length,0);assert.equal(travelerManagementReadRequest,3);});
test('write-time owner loss prevents flush and successful receipt',()=>{read();writeHook=()=>currentMenu=null;OnPlannerManagementApply(2,1,'map_planner_enabled','false');assert.equal(writes.length,1);assert.equal(flushed,0);assert.equal(publications.length,1);});
test('flush-time context loss never reports durable success',()=>{read();flushHook=()=>currentMenu=null;OnPlannerManagementApply(2,1,'map_planner_enabled','false');assert.equal(flushed,1);assert.equal(publications.length,1);});
test('read serialization reentry cannot install old snapshot',()=>{storageHook=()=>{storageHook=null;OnPlannerManagementRead(2);};OnPlannerManagementRead(1);assert.equal(publications.length,1);assert.equal(publications[0].requestId,2);assert.equal(travelerManagementReadRequest,2);});
test('late final config-owner getter newer read prevents old setter',()=>{read();let count=0;const getter=theGame.GetInGameConfigWrapper;theGame.GetInGameConfigWrapper=function(){if(++count===7){theGame.GetInGameConfigWrapper=getter;OnPlannerManagementRead(3);}return cfg;};OnPlannerManagementApply(2,1,'map_planner_enabled','false');assert.equal(writes.length,0);assert.equal(flushed,0);assert.equal(travelerManagementReadRequest,3);assert.equal(publications.at(-1).requestId,3);});
console.log(passed+' management WS cases passed');
'''
def run(source):
 with tempfile.TemporaryDirectory(prefix='traveler-management-')as d:
  p=Path(d)/'test.cjs';p.write_text(FIXTURE+transpile(BASE)+transpile(source)+CASES)
  return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  for name,before,after in [('stale read','if (actual != expected) return "stale_preference";',''),('no context fence','if (!TravelerManagementCurrent(game, config, requestId)) return "context_changed";',''),('replay','travelerManagementReadRequest = 0;\n    travelerManagementStored.Clear();\n    game = theGame;','game = theGame;'),('archive fabricated','envelope.SetMemberFlashBool("archiveAvailable", false);','envelope.SetMemberFlashBool("archiveAvailable", true);'),('final native request fence removed','return ownerCurrent && menu == this && depth < 8 && theGame == game && travelerManagementActive && requestId == travelerManagementRequest;','return ownerCurrent && menu == this && depth < 8 && theGame == game && travelerManagementActive;')]:
   assert before in source;result=run(source.replace(before,after));assert result.returncode!=0 and 'FAIL' in result.stderr and 'SyntaxError' not in result.stderr,name
   print('PASS mutant',name)
if __name__=='__main__':main()

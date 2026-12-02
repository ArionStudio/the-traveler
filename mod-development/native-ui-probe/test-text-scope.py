#!/usr/bin/env python3
"""Exercise the actual native modal lock methods with menu/Flash boundaries."""
from pathlib import Path
import re,subprocess
src=(Path(__file__).parent/'source/planner_text_scope.ws').read_text()
src=re.sub(r'@(?:addField|addMethod|wrapMethod)\(CR4(?:MenuBase|CommonMenu)\)','',src)
src=src.replace('public function','function').replace('private var','var').replace('(CR4Menu)menu.GetSubMenu()','menu.GetSubMenu()')
src=re.sub(r':\s*\w+(?=[\s,)\{;])','',src).replace('event ','function ').replace('NULL','null').replace('this','self').replace('(CR4CommonMenu)menu','menu.common ? menu : null')
fixture=r'''
const assert=require('node:assert/strict');let self,root,theGame,m_configUICalled,locked,hub,changes,replies,closed,hasStorage,child;function GetLastChild(){return child;}
function reset(){travelerTextRoot=null;travelerTextScopeToken=travelerTextScopeLatest=0;self={GetSubMenu(){return null;},TravelerOwnsTextScope};child=self;locked=hub=false;changes=[];replies=[];closed=0;hasStorage=true;m_configUICalled=true;root={common:true,GetSubMenu(){return self;},IsLockedInMenu(){return locked;},IsLockedInHub(){return hub;},SetLockedInMenu(v){locked=v;changes.push(v);}};theGame={GetGuiManager(){return {GetRootMenu(){return root;}};}};}
function GetMenuFlashValueStorage(){if(!hasStorage)return null;return {CreateTempFlashObject(){return {SetMemberFlashInt(k,v){this[k]=v;},SetMemberFlashBool(k,v){this[k]=v;}};},SetFlashObject(k,v){replies.push(v);}};}
function LogChannel(){}function wrappedMethod(){closed++;}
let count=0;function test(name,f){reset();f();count++;console.log('PASS '+name);}
test('visible editor owns a lock and releases it on matching token',()=>{OnPlannerTextScope(1,true);assert.equal(locked,true);assert.equal(replies[0].active,true);OnPlannerTextScope(1,false);assert.equal(locked,false);assert.deepEqual(changes,[true,false]);});
test('wrong or replayed release cannot unlock newer edit',()=>{OnPlannerTextScope(1,true);OnPlannerTextScope(1,false);OnPlannerTextScope(2,true);OnPlannerTextScope(1,false);assert.equal(locked,true);assert.equal(travelerTextScopeToken,2);});
test('preexisting menu lock is preserved and editor refused',()=>{locked=true;OnPlannerTextScope(1,true);assert.equal(replies[0].active,false);OnClosingMenu();assert.equal(locked,true);assert.deepEqual(changes,[]);});
test('preexisting hub lock is preserved and editor refused',()=>{hub=true;OnPlannerTextScope(1,true);assert.equal(replies[0].active,false);assert.deepEqual(changes,[]);});
test('closing editor releases before original close and is idempotent',()=>{OnPlannerTextScope(1,true);OnClosingMenu();OnClosingMenu();assert.equal(locked,false);assert.equal(closed,2);assert.deepEqual(changes,[true,false]);});
test('non-current or unconfigured menu cannot acquire lock',()=>{root.GetSubMenu=()=>null;OnPlannerTextScope(1,true);assert.equal(replies[0].active,false);assert.deepEqual(changes,[]);reset();m_configUICalled=false;OnPlannerTextScope(1,true);assert.equal(replies[0].active,false);});
test('main-menu modal is authorized without a common hub lock',()=>{self.common=false;root=self;OnPlannerTextScope(1,true);assert.equal(replies[0].active,true);assert.equal(travelerTextScopeToken,1);OnPlannerTextScope(1,false);assert.equal(travelerTextScopeToken,0);assert.deepEqual(changes,[]);});
test('publication unavailable releases lock immediately',()=>{hasStorage=false;OnPlannerTextScope(1,true);assert.equal(locked,false);assert.equal(travelerTextScopeToken,0);});
test('menu traversal is bounded and no ownership is guessed',()=>{root.GetSubMenu=()=>root;OnPlannerTextScope(1,true);assert.equal(replies[0].active,false);assert.deepEqual(changes,[]);});
test('duplicate open does not disturb active owner',()=>{OnPlannerTextScope(1,true);OnPlannerTextScope(2,true);assert.equal(travelerTextScopeToken,1);assert.deepEqual(changes,[true]);});
test('direct hub tab and close requests stay blocked for current text owner',()=>{OnPlannerTextScope(1,true);self=root;OnRequestMenu('MeditationClockMenu','');OnHideChildMenu();assert.equal(closed,0);OnPlannerTextScope(1,false);OnRequestMenu('MeditationClockMenu','');OnHideChildMenu();assert.equal(closed,2);});
test('unowned child never blocks native tab or close requests',()=>{self=root;OnRequestMenu('MeditationClockMenu','');assert.equal(closed,1);child=null;OnHideChildMenu();assert.equal(closed,2);});
console.log(count+' native text-scope method cases passed; engine linkage verified separately');
'''
r=subprocess.run(['node','-e',src+fixture],capture_output=True,text=True);print(r.stdout,end='');print(r.stderr,end='');raise SystemExit(r.returncode)

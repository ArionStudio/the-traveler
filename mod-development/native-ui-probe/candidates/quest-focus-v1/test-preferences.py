#!/usr/bin/env python3
"""Actual checkpoint/read/apply and run-settings controls, plus legacy menu payloads."""
import importlib.util,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=load('focus_pref_bridge',ROOT/'test-run-preferences-bridge.py');U=load('focus_pref_ui',ROOT/'test-run-preferences-ui.py');C=load('focus_compose',HERE/'compose.py')
def native():
 B.C.SOURCE=HERE/'planner_checkpoint_state.ws'
 # Existing run-group validation is an unrelated native boundary in this focused preference harness.
 B.C.PREAMBLE+='\nfunction TravelerPlannerGroupReset(){} function TravelerPlannerGroupValidate(){return "";}\n'
 B.TESTS=B.TESTS.replace("defaults+'|0',",'').replace("if(failed)process.exit(1);",r'''
 test('legacy eleven defaults to nearby; twelfth field accepts only zero or one',()=>{for(const mode of [0,1])assert.equal(traveler_planner_preferences_parse(defaults+'|'+mode).preferences.questFocusMode,mode);assert.equal(traveler_planner_preferences_parse(defaults).preferences.questFocusMode,0);for(const mode of ['2','-1','01','1.0','true'])assert.equal(traveler_planner_preferences_parse(defaults+'|'+mode).valid,false);});
 test('focus preference read/apply updates only preference and one checkpoint revision',()=>{setup();const before=savedFields();readPrefs();const reply=applyPrefs(defaults+'|1');assert.equal(reply.success,true);assert.equal(reply.questFocusMode,1);assert.equal(travelerPlannerCheckpointPreferences.questFocusMode,1);assert.deepEqual(travelerPlannerCheckpointStops,before.travelerPlannerCheckpointStops);const next=readPrefs(3);assert.equal(next.questFocusMode,1);assert.equal(TravelerPresetRunPack(travelerPlannerCheckpointPreferences),defaults+'|1');});
 test('preset branch-copy and persistence serialization retain focus without false equality',()=>{const a=traveler_planner_preferences_parse(defaults+'|0').preferences,b=traveler_planner_preferences_parse(defaults+'|1').preferences;assert.equal(TravelerBranchPreferencesPack(a),defaults+'|0');assert.equal(TravelerBranchPreferencesPack(b),defaults+'|1');assert.equal(traveler_planner_preferences_parse(TravelerPresetRunPack(b)).preferences.questFocusMode,1);assert.equal(traveler_persistence_preferences_equal(a,b),false);assert.equal(traveler_persistence_preferences_equal(b,{...b}),true);});
 test('stale focus Apply cannot alter current preference or restore old ordering',()=>{setup();readPrefs();travelerPlannerCheckpointRevision++;const before=savedFields();applyPrefs(defaults+'|1');assert.deepEqual(savedFields(),before);assert.equal(travelerPlannerCheckpointPreferences.questFocusMode,0);});
 if(failed)process.exit(1);
 ''')
 pack=(HERE/'planner_settings_presets.ws').read_text().split('function TravelerPresetRunPack',1)[1].split('// New-run callers',1)[0];pack='function TravelerPresetRunPack'+pack
 branch=(HERE/'planner_branch_plans.ws').read_text().split('function TravelerBranchBool',1)[1].split('function TravelerBranchPlanValid',1)[0]
 equality=(HERE/'traveler_isolated_persistence.ws').read_text().split('function traveler_persistence_preferences_equal',1)[1].split('function traveler_persistence_ascii',1)[0]
 return B.run((HERE/'planner_run_preferences_bridge.ws').read_text()+'\n'+pack+'\nfunction TravelerBranchBool'+branch+'\nfunction traveler_persistence_preferences_equal'+equality)
def ui():
 source=(ROOT/'source/PlannerRunPreferences.as.inc').read_text();methods=C.J.methods((HERE/'MapMenu.as').read_text(),r'\w+',None)
 for n in ['rsInit','rsValues','rsAdjust','rsLabels','rsDraw']:
  before=C.J.methods(source,r'\w+',None)[n];source=source.replace(before,methods[n])
 program=U.program(source).replace('manualOrdering:false};','manualOrdering:false,questFocusMode:0};').replace("'1|5|0|0|0|1|1|1|0|0|0'","'1|5|0|0|0|1|1|1|0|0|0|0'").replace("'0|5|0|0|0|1|1|1|0|0|0'","'0|5|0|0|0|1|1|1|0|0|0|0'")
 program=program.replace('d.index(5);','d.index(6);').replace('d.state().index,5','d.state().index,6').replace('rows.filter(x=>x.visible).length,2','rows.filter(x=>x.visible).length,3')
 program=program.replace('if(failed)process.exit(1);',r'''
 test('quest focus control edits twelfth run field and queues only explicit Apply',()=>{const d=opened();d.module(0);d.index(6);assert.equal(d.rsAdjust(1),true);assert.equal(d.state().draft.questFocusMode,1);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').length,0);assert.equal(d.ApplyTravelerRunPreferences(),true);d.rsFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyRunPreferences').at(-1).args[6].split('|')[11],'1');});
 test('focus draft rejects invalid mode and preserves exact boolean manual field',()=>{const d=opened();for(const value of [-1,2,'1',NaN])assert.equal(d.rsValues({...draftDefaults,questFocusMode:value}),null);assert.equal(d.rsValues({...draftDefaults,questFocusMode:1,manualOrdering:true}).manualOrdering,true);});
 if(failed)process.exit(1);
 ''')
 return U.C.execute(program)
def menu():
 methods=C.J.methods((HERE/'IngameMenu.as').read_text(),r'\w+',None)
 return U.C.execute('const assert=require("node:assert/strict");const int=x=>Number(x)|0;'+U.lower(methods['psRun'])+r'''
 const legacy='1|5|0|0|0|1|1|1|0|0|0';assert.deepEqual(psRun(legacy),psRun(legacy+'|0'));assert.equal(psRun(legacy+'|1')[11],'1');for(const mode of ['2','-1','01','1.0','true'])assert.equal(psRun(legacy+'|'+mode),null);console.log('PASS menu preset/copy/onboarding parser legacy11 and focus12');
 ''')
def onboarding():
 O=load('focus_onboarding',ROOT/'candidates/onboarding-v1/test-ui.py')
 full=(HERE/'IngameMenu.as').read_text();O.C.compose=lambda _: (full,[])
 methods=C.J.methods(full,r'\w+',None)
 source=O.SOURCE.read_text().split('        private function boText',1)[0]+'\n'.join(value for key,value in methods.items() if key.startswith('bo'))
 O.BOUNDARY=O.BOUNDARY.replace("const run='1|5|0|0|0|1|1|1|0|0|0'","const run='1|5|0|0|0|1|1|1|0|0|0|0'")
 O.CASES=O.CASES.replace('length:11','length:12')+r'''
 test('built-in styles explicitly reset focus to nearby in twelve-field draft',()=>{begin();for(const action of ['more','freely']){boDraft.run[11]='1';select(action);assert.equal(boDraft.run.length,12);assert.equal(boDraft.run[11],'0');}});
 test('focus choice stays draft-only until Start and preserves exact twelve-field value',()=>{begin();boSelect(rows().find(x=>x.module===0));boSelect(rows().find(x=>x.id.endsWith('run11')));boSelect(rows().find(x=>x.value==='1'));assert.equal(boDraft.run[11],'1');assert.equal(calls('OnPlannerSetupStart').length,0);handleNavigateBack();select('start');frame();assert.equal(calls('OnPlannerSetupStart')[0].args[4].split('|')[11],'1');});
 console.log('PASS two quest focus onboarding cases');
 '''
 return O.run(source)
if __name__=='__main__':
 for result in [native(),ui(),menu(),onboarding()]:print(result.stdout,end='');print(result.stderr,end='');assert result.returncode==0

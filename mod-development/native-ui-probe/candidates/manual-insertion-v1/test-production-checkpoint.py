#!/usr/bin/env python3
"""Run Insert against exact frozen60 checkpoint/group source, without a save.

This supplements the frozen candidate tests. Native annotation linkage and disk
serialization still require official WCC and save/reload verification.
"""
import hashlib
import importlib.util
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = Path('/tmp/witcher-audit/run-preferences-copy60-20261009-v6/source')
s = importlib.util.spec_from_file_location('insertion_production_tests', HERE/'test-insertion.py')
T = importlib.util.module_from_spec(s)
s.loader.exec_module(T)


def function(source, name):
    match = re.search(r'function\s+'+re.escape(name)+r'\s*\(', source)
    if not match:
        raise ValueError('Missing production method '+name)
    start = source.index('{', match.end())
    end, depth = start+1, 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[match.start():end]


def program():
    cp = (BASE/'planner_checkpoint_state.ws').read_text(encoding='utf-8-sig')
    expected = '3be8f194c75e1c3afdb596068da6d9e2f6542a3a95209d82678b763dba820da9'
    if hashlib.sha256(cp.encode()).hexdigest() != expected:
        raise ValueError('Frozen60 checkpoint changed')
    group = (BASE/'planner_loaded_branch.ws').read_text(encoding='utf-8-sig')
    library = (BASE/'planner_checkpoint_library.ws').read_text(encoding='utf-8-sig')
    code = T.native_program()
    old = T.CP.transpile(T.CP.SOURCE.read_text())
    assert code.count(old) == 1
    code = code.replace(old, T.CP.transpile(cp), 1)
    group_code = '\n'.join(function(group, n) for n in ['TravelerPlannerGroupReset', 'TravelerPlannerGroupValidate'])
    lib_code = '\n'.join(function(library, n) for n in ['TravelerLibraryUnsigned', 'TravelerLibraryGroupNumber'])
    # These two production methods use no native getters or setters. Keep their
    # actual bodies, rather than stubbing the current60 validation as success.
    return code + T.CP.transpile(group_code) + T.M.transpile(lib_code) + r'''
var travelerPlannerGroupSchema=0,travelerPlannerGroupRegistryRevision=0;
var travelerPlannerGroupRunId='',travelerPlannerGroupBranchId='',travelerPlannerGroupWitness='';
function StringToInt(text,fallback){const value=Number(text);return Number.isInteger(value)?value:fallback;}
const productionResetBase=reset;
reset=function(){productionResetBase();TravelerPlannerGroupReset();};
'''


CASES = r'''
test('current60 valid loaded group identity survives explicit insertion capture',()=>{
  insertSetup();
  travelerPlannerGroupSchema=1;travelerPlannerGroupRunId='planner-run:1';
  travelerPlannerGroupBranchId='planner-branch:2';travelerPlannerGroupWitness='exact metadata witness';
  travelerPlannerGroupRegistryRevision=2;travelerPlannerCheckpointRunKey='Run';travelerPlannerCheckpointBranchKey='Branch';
  const before=travelerPlannerCheckpointRevision;
  assert.equal(inserted().mutationApplied,true);
  assert.equal(travelerPlannerCheckpointRevision,before+1);
  assert.equal(TravelerPlannerCheckpointRead().success,true);
  assert.deepEqual(Array.from(travelerPlannerCheckpointStops,x=>x.objectiveId),['journal:a','journal:b','journal:c']);
  assert.equal(travelerPlannerGroupRunId,'planner-run:1');
  assert.equal(travelerPlannerGroupBranchId,'planner-branch:2');
  assert.equal(travelerPlannerGroupWitness,'exact metadata witness');
});
test('current60 invalid loaded identity reports capture failure after truthful transient insert',()=>{
  insertSetup();travelerPlannerGroupRunId='planner-run:99';
  const before=travelerPlannerCheckpointRevision,saved=travelerPlannerCheckpointStops.map(x=>x.objectiveId);
  assert.equal(inserted().mutationApplied,true);
  assert.equal(members().length,3);
  assert.equal(travelerPlannerCheckpointRevision,before);
  assert.deepEqual(travelerPlannerCheckpointStops.map(x=>x.objectiveId),saved);
  assert.ok(diagnostics.some(x=>x.includes('stage=capture_insert')&&x.includes('reason=uninitialized_group_identity')));
});
test('current60 new-game boundary clears saved loaded group before later insert',()=>{
  insertSetup();travelerPlannerGroupSchema=1;travelerPlannerGroupRunId='planner-run:1';
  travelerPlannerGroupBranchId='planner-branch:2';travelerPlannerGroupWitness='prior';travelerPlannerGroupRegistryRevision=2;
  loadStart(false);
  assert.equal(travelerPlannerGroupSchema,0);assert.equal(travelerPlannerGroupRunId,'');
  assert.equal(travelerPlannerGroupBranchId,'');assert.equal(travelerPlannerGroupWitness,'');
  begin();add();insertCatalogue(41);
  assert.equal(inserted(51,'q','b',0).mutationApplied,true);
  assert.equal(TravelerPlannerCheckpointRead().success,true);
});
if(failed)process.exit(1);console.log(passed+' exact frozen60 checkpoint/group insertion cases');
'''


if __name__ == '__main__':
    result = T.execute(program()+T.NATIVE_CASES.replace("if(failed)process.exit(1);console.log(passed+' actual native insertion cases');", '')+CASES)
    print(result.stdout, end='')
    print(result.stderr, end='')
    raise SystemExit(result.returncode)

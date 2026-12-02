#!/usr/bin/env python3
"""Execute frozen production checkpoint/identity/deferral getters plus new exporter.
Native serialization, annotations and log transport remain separate runtime gates.
"""
from pathlib import Path
import importlib.util,json,re,subprocess,tempfile,sys
ROOT=Path(__file__).resolve().parent;HERE=ROOT/'candidates/checkpoint-snapshot-export-v1'
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=load('snapshot_branch_fixture',ROOT/'test-branch-working-plans.py');P=load('snapshot_protected_fixture',ROOT/'test-checkpoint-probe.py');M=load('snapshot_compare',HERE/'compare-snapshots.py')
SOURCE=HERE/'traveler_checkpoint_snapshot.ws';BASE=Path('/tmp/witcher-audit/route-library-branch-plans-20261009-v1/source')
def body(source,name):
 a=source.index('function '+name+'(');b=source.index('{',a)+1;depth=1
 while depth:depth+=(source[b]=='{')-(source[b]=='}');b+=1
 return source[a:b]
FIXTURE=r'''
const snapshotResetBase=reset,snapshotSafetyOriginal=TravelerCheckpointProbeSafety;
reset=function(){TravelerCheckpointProbeSafety=snapshotSafetyOriginal;snapshotResetBase();travelerSnapshotLastRequest=travelerSnapshotBusyRequest=0;
 Object.assign(gameFixture,{TravelerCheckpointSnapshotCurrent,TravelerCheckpointSnapshotExport,TravelerPlannerCheckpointOverviewRead});};
function healthy(){protectedStart();travelerPlannerCheckpointSaveLoad=travelerPlannerCheckpointSavePhase=travelerPlannerCheckpointSaveRevision=0;begin();add();add('q','b');associated('Run | name','Branch: name');travelerPlannerCheckpointLabelSchema=1;travelerPlannerCheckpointTitle='title:😀';travelerPlannerCheckpointNote='notes\nline|x:%C00;=';travelerPlannerCheckpointNewGamePlus=false;}
function exported(request=901,session=900){const i=diagnostics.length;traveler_checkpoint_snapshot(session,request);return diagnostics.slice(i).filter(s=>s.startsWith('TRAVELER_CHECKPOINT_SNAPSHOT_'));}
function end(rows){return rows.find(s=>s.startsWith('TRAVELER_CHECKPOINT_SNAPSHOT_END')&&s.includes('|request=901|'));}
function chunkCount(rows){return rows.filter(s=>s.startsWith('TRAVELER_CHECKPOINT_SNAPSHOT_CHUNK')).length;}
const originalLog=LogChannel;let snapshotLogHook=null;
LogChannel=function(channel,text){originalLog(channel,text);if(snapshotLogHook)snapshotLogHook(text);};
'''
CASES=r'''
test('full exact production checkpoint content exports without planner/config/lock writes',()=>{healthy();assert.equal(inMap(()=>defer()),'');travelerPlannerCheckpointPreferences.levelMargin=9;const before=savedFields(),membersBefore=members(),effectsBefore=JSON.stringify(probeEffects),writesBefore=writes.length;const rows=exported();assert.ok(end(rows).includes('|result=ok|'));assert.ok(chunkCount(rows)>20);assert.deepEqual(savedFields(),before);assert.deepEqual(members(),membersBefore);assert.equal(JSON.stringify(probeEffects),effectsBefore);assert.equal(writes.length,writesBefore);assert.ok(saveLocks.has(71));assert.ok(pauseReasons.has('TheTravelerVerificationSession'));console.log('SNAPSHOT_SAMPLE='+JSON.stringify(rows));});
test('foreign session and unowned protection produce no chunks',()=>{healthy();for(const change of [()=>travelerCheckpointProbeSessionToken=999,()=>saveLocks.clear(),()=>pauseReasons.clear(),()=>travelerTestClosePrepared=true]){reset();healthy();change();const rows=exported();assert.equal(chunkCount(rows),0);assert.ok(!end(rows).includes('|result=ok|'));}});
test('replayed/nonpositive request never reads native state',()=>{healthy();exported();let reads=0;factReadHook=()=>reads++;for(const id of [901,900,0,-1]){const rows=exported(id);assert.equal(chunkCount(rows),0);assert.equal(reads,0);}});
test('checkpoint corruption cannot emit successful chunks',()=>{healthy();travelerPlannerCheckpointSchema=99;const rows=exported();assert.equal(chunkCount(rows),0);assert.ok(end(rows).includes('|result=unsupported_schema|'));});
test('transient live selection mismatch blocks export',()=>{healthy();travelerManualSelectionPairs[0].objectiveId='journal:foreign';assert.equal(chunkCount(exported()),0);});
test('newer read during actual production getter retires outer nonce and clears owned busy state',()=>{healthy();const get=gameFixture.GetWorld;let once=true;gameFixture.GetWorld=function(){const w=get();if(once){once=false;exported(902);}return w;};const rows=exported();assert.ok(!end(rows).includes('|result=ok|'));assert.equal(chunkCount(rows),0);assert.equal(travelerSnapshotLastRequest,902);assert.equal(travelerSnapshotBusyRequest,0);assert.ok(exported(903).at(-1).includes('|result=ok|'));});
test('checkpoint or deferral version change after last safety prevents publication',()=>{for(const which of ['checkpoint','deferral','close']){reset();healthy();let n=0;const old=TravelerCheckpointProbeSafety;TravelerCheckpointProbeSafety=function(t){const value=old(t);if(++n===2){if(which==='checkpoint')travelerPlannerCheckpointRevision++;else if(which==='deferral')travelerPlannerDeferredRevision++;else travelerTestClosePrepared=true;}return value;};assert.equal(chunkCount(exported()),0);}});
test('final safety replacement of world or GUI blocks export',()=>{for(const which of ['world','gui']){reset();healthy();let n=0;const old=TravelerCheckpointProbeSafety;TravelerCheckpointProbeSafety=function(t){const value=old(t);if(++n===2){if(which==='world')worldFixture={};else guiFixture={};}return value;};assert.equal(chunkCount(exported()),0);}});
test('reentry from chunk publication cannot finish old snapshot successfully',()=>{healthy();snapshotLogHook=text=>{if(text.startsWith('TRAVELER_CHECKPOINT_SNAPSHOT_CHUNK')){snapshotLogHook=null;exported(902);}};const rows=exported();assert.ok(!end(rows).includes('|result=ok|'));assert.equal(chunkCount(rows),1);assert.equal(travelerSnapshotBusyRequest,0);});
test('persisted region history read preserves exact data without a synthetic visit producer',()=>{healthy();travelerPlannerDeferredSchema=1;travelerPlannerDeferredRevision=1;travelerPlannerDeferredVisits.PushBack({regionId:'native:region|opaque',visitSerial:7});const before=savedFields();const rows=exported();assert.ok(end(rows).includes('|result=ok|'));assert.deepEqual(savedFields(),before);});
test('valid maximum UTF16 field containing surrogate pair exports whole',()=>{healthy();const id='journal:'+('x'.repeat(1022))+'😀';travelerPlannerCheckpointStops[0].objectiveId=id;travelerManualSelectionPairs[0].objectiveId=id;const rows=exported();assert.ok(end(rows).includes('|result=ok|'));assert.ok(rows.some(s=>s.includes('|data=v1:1032:'+id)));});
test('loaded scoped IDs export from production getter without fabricating fresh registry match',()=>{healthy();gameFixture.GetInGameConfigWrapper=()=>cfg;gameFixture.SaveUserSettings=()=>flushes++;makeGroups();assert.equal(attach().applied,true);gameFixture.SaveUserSettings=()=>{throw Error('PROFILE FLUSH');};const before=savedFields();const rows=exported();assert.ok(end(rows).includes('|result=ok|'));assert.ok(rows.some(s=>s.includes('planner-run:1')));assert.deepEqual(savedFields(),before);assert.ok(end(rows).includes('|fresh_registry_match=false|'));});
test('whole UTF16 identity fields and delimiter/control metadata are not split',()=>{healthy();const id='journal:'+('x'.repeat(1023))+'😀';travelerPlannerCheckpointStops[0].objectiveId=id;travelerManualSelectionPairs[0].objectiveId=id;assert.equal(chunkCount(exported()),0);});
test('missing game reports no_game without method access',()=>{healthy();theGame=null;const rows=exported();assert.equal(chunkCount(rows),0);assert.ok(rows.at(-1).includes('|result=no_game|'));});
if(failed)process.exit(1);console.log(passed+' actual snapshot-export WS cases passed');
'''
def program(source):
 identity=(B.HERE/'planner_loaded_branch.ws').read_text();plans=(B.HERE/'planner_branch_plans.ws').read_text();overview=(BASE/'planner_checkpoint_overview.ws').read_text()
 support=P.PREAMBLE[len(P.CHECKPOINT.PREAMBLE):]
 return B.program(identity,plans).replace('function StrChar(n){return String.fromCharCode(n);}', 'function StrChar(n){return String.fromCharCode(Math.max(32,n));}')+P.lower((BASE/'traveler_test_session.ws').read_text().replace('function TravelerTestBegin(', 'function wrapped_TravelerTestBegin('))+P.lower((BASE/'traveler_checkpoint_probe.ws').read_text())+P.lower((BASE/'planner_shared_preferences.ws').read_text())+P.lower(overview.split('function traveler_planner_checkpoint_labels_valid')[0]+'@addMethod(CR4Game)\n'+body(overview,'TravelerPlannerCheckpointOverviewRead'))+support+P.lower(source.replace("var registry : TravelerLibrarySnapshot;","var registry = newSnapshot();"))+FIXTURE+CASES

def run(source):
 with tempfile.TemporaryDirectory(prefix='snapshot-export-')as d:
  p=Path(d)/'run.cjs';p.write_text(program(source));return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
 source=SOURCE.read_text();assert not re.search(r'\b(SaveGame|LoadGame\w*|SaveUserSettings|SetRawConfigValueByStr|UnlockSaving|ReleaseNoSaveLock|Unpause|TravelerManualSelectionAdd|TravelerManualSelectionRemove)\s*\(',source);assert 'saved var'not in source
 r=run(source);print('\n'.join(v for v in r.stdout.splitlines()if not v.startswith('SNAPSHOT_SAMPLE=')));print(r.stderr);assert r.returncode==0
 sample=json.loads(next(s.split('=',1)[1]for s in r.stdout.splitlines()if s.startswith('SNAPSHOT_SAMPLE=')))
 raw=('\n'.join(sample)+'\n').encode();parsed=M.parse(raw,900,901);assert parsed['savedContent']['stops'][0]['objectiveId']=='journal:a';assert parsed['savedContent']['checkpointNote']=='notes\nline|x:%C00;=';print('PASS actual native getter/exporter→UTF16 parser pipeline')
 if '--mutations'in sys.argv:
  changes=[('missing safety','reason = TravelerCheckpointProbeSafety(sessionToken);','reason = "";'),('missing replay','requestToken <= travelerSnapshotLastRequest','false'),('missing version fence',' && travelerPlannerDeferredRevision == deferred.deferralRevision',''),('missing busy retirement','if (travelerSnapshotBusyRequest == requestToken) travelerSnapshotBusyRequest = 0;',''),('missing chunk fence','if (!TravelerCheckpointSnapshotCurrent(sessionToken, requestToken, checkpoint, deferred, loaded)) reason = "context_changed";','if (false) reason = "context_changed";')]
  for label,old,new in changes:
   assert old in source;r=run(source.replace(old,new));assert r.returncode and 'FAIL'in r.stderr and 'SyntaxError'not in r.stderr,(label,r.stderr);print('PASS mutant '+label)
 return 0
if __name__=='__main__':raise SystemExit(main())

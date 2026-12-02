#!/usr/bin/env python3
"""Reconcile archived native Save/cold-load and exact snapshots; no native calls."""
from pathlib import Path
import hashlib,importlib.util,json,sys,re
BASE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
BEFORE=BASE/'cold-branch58-b97e4078aa73425e8bb6db834fb20d11'
AFTER=BASE/'cold-controls60-b3cafbe0bb044287876fcdfff6f4075a'
HERE=Path(__file__).resolve().parent
PARSER=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe/candidates/checkpoint-snapshot-export-v1/compare-snapshots.py')
PACKAGE=Path('/tmp/witcher-audit/created-save-list-ready-v8')
sha=lambda raw:hashlib.sha256(raw).hexdigest()
pins={}
def raw(p):
 b=p.read_bytes();pins[str(p)]={'bytes':len(b),'sha256':sha(b)};return b
def js(p):return json.loads(raw(p))
spec=importlib.util.spec_from_file_location('snapshot_read_review',PARSER);parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser);raw(PARSER)
a=parser.parse(raw(BEFORE/'lifecycle/checkpoint-snapshot-310001.log'),110001,310001)
b=parser.parse(raw(AFTER/'lifecycle/checkpoint-snapshot-313001.log'),113001,313001)
assert a==js(BEFORE/'lifecycle/checkpoint-snapshot-310001.recovered.json')
assert b==js(AFTER/'lifecycle/checkpoint-snapshot-313001.snapshot.json')
comparison=parser.compare(a,b);assert comparison==js(AFTER/'checkpoint-comparison-310001-313001.json')
assert len(a['fields'])==len(b['fields'])==31 and a['fields']==b['fields']
context=js(AFTER/'lifecycle/created-save-load-context.json');selection=context['selection'];saved=selection['createdSave']
assert selection['brokerPhase']=='unknown' and selection['nativeMemoPhase']==9 and selection['nativeAcceptedPhase4'] is False
assert selection['nativeReceipt']['stage']=='uncertain' and selection['nativeReceipt']['reason']=='created_save_delta'
assert selection['previousIdentity']['pid']==28620
for row in selection['ownedFiles']:
 if row['name'].startswith(selection['createdNativeName']+'.'):
  data=raw(BEFORE/'save210001-files'/row['name']);assert len(data)==row['bytes'] and sha(data)==row['sha256']
  got=[r for r in context['profile']['files']if r['path']=='gamesaves/'+row['name']];assert len(got)==1 and got[0]['regular'] is True and got[0]['reparsePoint'] is False and got[0]['sha256']==row['sha256'] and got[0]['bytes']==row['bytes']
log=raw(BEFORE/'save210001-native.log');assert sha(log)==selection['evidence']['nativeLogSHA256']
markers=[b'|request=210001|',b'|stage=save_submitted|phase=2|',b'|stage=save_started|phase=3|',("Saving session dump to '"+selection['createdNativeName']+"'").encode(),b'|stage=save_native_completed_waiting_list|phase=7|',b'OnSaveCompleted SGT_Manual true',b'|stage=uncertain|phase=9|reason=created_save_delta|']
positions=[];start=0
for marker in markers:
 at=log.find(marker,start);assert at>=0,marker;positions.append(at);start=at+len(marker)
# Re-run the approved historical validation with only archived evidence.
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner');sys.path.insert(0,str(PACKAGE))
import bootstrap_chain
modules=bootstrap_chain.load_private_modules(PACKAGE)
manifest=modules['isolated_persistence'].profile.validated_manifest(context['manifest'])
target=modules['created_save_chain'].validate_selection(selection,manifest,context['spec'],context['profile'])
loaded=js(AFTER/'loaded-controls60-result.json')['result'];attachment=js(AFTER/'lifecycle/isolated-relaunch-attachment.json')
modules['isolated_relaunch'].validate_recorded_relaunch_attachment(manifest,context['spec'],context['owner'],context['proof'],context['profile'],attachment,loaded['session'])
assert target==loaded['loadedSavePath'] and loaded['nativeLoadVerified'] is True and loaded['session']['pid']==5240
assert loaded['createdSaveSelectionSHA256']==modules['isolated_persistence'].digest(context)
filename=js(AFTER/'lifecycle/1791567364350409067-0063-nativeFilename.json');assert filename['filenameDialogTitle']=='Load a game' and filename['filenameValueSet'] is True and filename['filenameValue'].replace('\\','/')==target
before_load=js(AFTER/'lifecycle/1791567358056776848-0057-created-save-before-load.json');assert before_load['sha256']==saved['sha256'] and before_load['path']==target
# Pin all previously loaded/intermediary evidence actually checked by validators.
for d in [selection['priorEvidence'],selection['originalSelection']['priorEvidence']]:
 for pin in d.values():
  data=raw(Path(pin['path']));assert len(data)==pin['bytes'] and sha(data)==pin['sha256']
report={'schemaVersion':1,'kind':'scoped_native_checkpoint_save_cold_load_restoration','evidenceSource':'independently reconciled archived native logs, exact save bytes, validated selection history and recorded cold attachment','testedSavedContentRestored':True,'fieldCount':31,'wireFieldsEqual':True,'savedContentEqual':True,'orderedStopsEqual':True,'changedFields':[],'saveRequest':210001,'saveProcessPID':28620,'originalSavePhase':9,'originalSaveReason':'created_save_delta','originalSaveBrokerVerified':False,'originalRecordsModified':False,'saveBytes':saved['bytes'],'saveSHA256':saved['sha256'],'saveFilename':saved['name'],'loadProcessPID':5240,'loadProcessStartedUtc':loaded['session']['startedUtc'],'loadPath':target,'nativeExactFilenameLoadVerified':True,'historicalSelectionAndCurrentRecordedAttachmentValidated':True,'beforeSnapshotRequest':310001,'afterSnapshotRequest':313001,'beforeCodec':a['storageCodec'],'afterCodec':b['storageCodec'],'parserDiskDurabilityFlag':False,'parserFlagReason':'The parser reads memory snapshots only; this composite separately links native Save and exact disk-file cold load.','testedCoverage':{'orderedStops':2,'preferenceFields':11,'runAndBranchLabels':True,'checkpointTitle':True,'checkpointNote':'existing two-line CR sample only','manualDeferrals':1,'checkpointRevision':6,'deferralRevision':1,'emptyVisitHistoryRestored':True,'unassignedLoadedIdentityRestored':True},'unverifiedCoverage':['general text codec including whitespace, LF, tab and Unicode','nonempty visit history','next-level and region deferral return lifecycle','assigned immutable run/branch identity','independent main/pause library or preset/config disk persistence','NG+ isolation and all required management features'],'scope':'One owned native Save and exact-file cold-process load restored the tested checkpoint contents. Original phase9 uncertainty and memory-parser flags remain unchanged.','nativeControlsOrStorageAcceptanceClaimed':False,'fullProductPersistenceVerified':False,'evidencePins':pins}
# Only create append-only composite evidence; never rewrite input receipts.
with (HERE/'report.json').open('x')as f:json.dump(report,f,indent=2);f.write('\n')
print(json.dumps({k:report[k]for k in ['testedSavedContentRestored','fieldCount','saveSHA256','loadProcessPID','originalSavePhase','fullProductPersistenceVerified']}))

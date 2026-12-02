"""Actual Save210001 bytes plus explicit test-only intermediary close boundary."""
import copy,json,sys,tempfile,unittest,hashlib
from pathlib import Path
from datetime import datetime,timezone
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;RUNNER=HERE.parents[1]
PACKAGE=Path(sys.argv.pop(1)) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else Path('/tmp/witcher-audit/created-save-list-ready-v3')
sys.path[:0]=[str(PACKAGE),str(RUNNER)]
import bootstrap_chain
modules=bootstrap_chain.load_private_modules(PACKAGE)
load=modules['created_save_load'];chain=modules['created_save_chain'];cold=modules['isolated_relaunch']
inter=modules['created_save_intermediary'];cache=modules['created_save_operation']
BASE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
SAVE=BASE/'cold-branch58-b97e4078aa73425e8bb6db834fb20d11'
OLD=BASE/'cold-session-3a253ff1ec90457fb419f37db3b4c297'
MIDDLE=BASE/'cold-storage59-a69f7b2b1df04394b1692de9aafde8f0'
def digest(v):return load.p.digest(v)
class Provenance(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.directory=Path(cls.temp.name)
  cls.state=json.loads((SAVE/'lifecycle/isolated-persistence-state.json').read_text());cls.raw=(SAVE/'save210001-native.log').read_bytes()
  cls.original_sources={p:p.read_bytes()for p in (SAVE/'lifecycle/isolated-persistence-state.json',SAVE/'lifecycle/isolated-persistence-210001-save.json',SAVE/'save210001-native.log',SAVE/'save210001-post-inspection.json')}
  cls.selection_path=cls.directory/'original.json'
  cls.prior=load.prepare_observed(SAVE/'lifecycle/isolated-persistence-state.json',SAVE/'lifecycle/isolated-persistence-210001-save.json',SAVE/'save210001-native.log',SAVE/'save210001-post-inspection.json',SAVE/'save210001-files',cls.selection_path)
  context=json.loads((SAVE/'lifecycle'/load.CONTEXT).read_bytes());cls.m=load.p.profile.validated_manifest(context['manifest']);del context
  cls.loaded=json.loads((MIDDLE/'loaded59-result.json').read_bytes())
  # Explicit offline test fixture, NOT a claim the live59 process is closed.
  closed=copy.deepcopy(cls.loaded['result']['session']);closed['state']='closed'
  cls.restart_path=cls.directory/'test-only-59-close.json'
  cls.restart=dict(closedSession=closed,closeResult=dict(state='closed',cleanCloseVerified=True,smokeVerified=False))
  cls.restart_path.write_text(json.dumps(cls.restart))
  cls.value=inter.prepare_intermediary(cls.selection_path,SAVE/'cold-restart-inputs.json',MIDDLE,MIDDLE/'loaded59-result.json',cls.restart_path,cls.m,cls.directory/'intermediary.json')
  cls.history=inter._history(cls.value,cls.m)
  prior,closed,result,target,spec=cls.history
  normal=cold.close_evidence(cls.m,closed,result,dict(ok=True,editorProcesses=[]),observed_at=datetime.now(timezone.utc))
  cls.next_spec=dict(previousProcess=normal['previousProcess'],closedSession=closed,normalClose=normal,profileFiles=spec['profileFiles'])
  obs=Path(cls.loaded['observationDirectory']);cls.current=json.loads((obs/'owned-profile-current.json').read_bytes())
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def test_actual210001_created_save_without_rewriting_unknown(self):
  self.assertEqual(self.prior['createdSave']['sha256'],'c1cfcaf0e43afced70a80cc576422d11c628d301345eb3f5a0ab37175dbf7b58')
  self.assertEqual(self.prior['createdSave']['bytes'],852100);self.assertEqual(self.prior['previousIdentity']['pid'],28620)
  self.assertEqual(self.prior['nativeMemoPhase'],9);self.assertEqual(self.prior['brokerPhase'],'unknown')
  for k in ('nativeAcceptedPhase4','inProcessLoadAuthorized','checkpointRestorationVerified','diskDurabilityVerified'):self.assertIs(self.prior[k],False)
  for path,raw in self.original_sources.items():self.assertEqual(path.read_bytes(),raw)
 def test_legacy208001_original_callback_order_remains_accepted(self):
  state=json.loads((OLD/'lifecycle/isolated-persistence-state.json').read_bytes())
  name,native=load.observed_receipts((OLD/'persistence-save208001-native.log').read_bytes(),state)
  self.assertEqual(name,'ManualSave_11eed1_7ea4a000_3f37cba');self.assertEqual(native['phase'],'9')
 def test_new_callback_missing_wait_wrong_order_wrong_lock_and_extra_receipt_reject(self):
  lines=self.raw.splitlines(keepends=True);wait=next(l for l in lines if b'stage=save_native_completed_waiting_list' in l)
  complete=next(l for l in lines if b'[Script_Savegame] OnSaveCompleted' in l)
  variants=[self.raw.replace(wait,b''),self.raw+wait,self.raw.replace(wait,wait.replace(b'lock_owned=true',b'lock_owned=false')),
   self.raw.replace(wait,b'').replace(complete,complete+wait),self.raw.replace(b'OnSaveCompleted SGT_Manual true',b'OnSaveCompleted SGT_Manual false')]
  for raw in variants:
   with self.subTest(delta=hashlib.sha256(raw).hexdigest()),self.assertRaises(ValueError):load.observed_receipts(raw,self.state)
 def test_foreign_session_or_loading_or_death_after_completion_reject(self):
  for extra in (b'TRAVELER_TEST|operation=status\n',b'TRAVELER_PERSISTENCE|request=9\n',b"NoSave lock 'LoadingScreen'.\n",b'ProcessUnconscious\n'):
   with self.subTest(extra=extra),self.assertRaises(ValueError):load.observed_receipts(self.raw+extra,self.state)
 def test_exact_intermediary_keeps_original_owner_and_never_claims_selected_load(self):
  target=load.validate_selection(self.value,self.m,self.next_spec,self.current)
  self.assertTrue(target.endswith('ManualSave_11eed1_7ea4a000_4883023.sav'))
  self.assertEqual(self.value['previousIdentity']['pid'],28620);self.assertEqual(self.next_spec['previousProcess']['pid'],28860)
  self.assertIs(self.value['createdSavePreviouslyLoaded'],False);self.assertIs(self.value['intermediaryBaselineLoadVerified'],True)
 def test_actual59_normal_close_bridge_without_any_validation_mock(self):
  value=inter.prepare_intermediary(self.selection_path,SAVE/'cold-restart-inputs.json',MIDDLE,
   MIDDLE/'loaded59-result.json',MIDDLE/'cold-restart-inputs.json',self.m,self.directory/'actual59-intermediary.json')
  prior,closed,result,target,spec=inter._history(value,self.m)
  self.assertEqual(prior['previousIdentity']['pid'],28620);self.assertEqual(closed['pid'],28860)
  self.assertEqual(closed['state'],'closed');self.assertIs(result['cleanCloseVerified'],True)
  self.assertTrue(target.endswith(self.prior['createdSave']['name']));self.assertIs(value['createdSavePreviouslyLoaded'],False)
 def test_original_selection_cannot_silently_use_intermediary_identity(self):
  with self.assertRaises(ValueError):load.validate_selection(self.prior,self.m,self.next_spec,self.current)
 def test_all_historical_pins_are_validated_and_rehashed(self):
  for key in self.value['priorEvidence']:
   value=copy.deepcopy(self.value);value['priorEvidence'][key]['sha256']='f'*64
   with self.subTest(key=key),self.assertRaises(ValueError):inter._history(value,self.m)
 def test_actual_historical_attachment_getter_is_not_mocked(self):
  actual=cold.validate_recorded_relaunch_attachment
  with patch.object(cold,'validate_recorded_relaunch_attachment',wraps=actual)as record:
   inter._history(self.value,self.m)
  self.assertEqual(record.call_count,1)
 def test_changed_original_and_middle_session_close_or_fake_selected_load_reject(self):
  actual=inter._read_pin
  mutations=[('originalRestart',lambda v:v['closedSession'].update(pid=999)),('restart',lambda v:v['closeResult'].update(cleanCloseVerified=False)),
   ('loaded',lambda v:v['result'].update(nativeLoadVerified=False)),('loaded',lambda v:v['result'].update(loadedSavePath='C:/foreign.sav')),
   ('loaded',lambda v:v['result']['session'].update(createdSaveLoadSHA256='f'*64)),('attachment',lambda v:v.update(createdUtc='2099-01-01T00:00:00Z'))]
  for key,mutation in mutations:
   def read(pin):
    v,raw=actual(pin)
    if pin==self.value['priorEvidence'][key]:mutation(v)
    return v,raw
   with self.subTest(key=key),patch.object(inter,'_read_pin',side_effect=read),self.assertRaises(ValueError):inter._history(self.value,self.m)
 def test_future_launch_identity_close_and_whole_selection_are_exact(self):
  for kind in ('process','close','session','invented'):
   value=copy.deepcopy(self.value);spec=copy.deepcopy(self.next_spec)
   if kind=='process':spec['previousProcess']['pid']+=1
   elif kind=='close':spec['normalClose']['resultSHA256']='f'*64
   elif kind=='session':spec['closedSession']['state']='project_open'
   else:value['createdSavePreviouslyLoaded']=True
   with self.subTest(kind=kind),self.assertRaises(ValueError):load.validate_selection(value,self.m,spec,self.current)
 def test_current_save_hash_membership_and_spec_inventory_are_exact(self):
  for kind in ('hash','missing','extra','spec'):
   current=copy.deepcopy(self.current);spec=copy.deepcopy(self.next_spec)
   rows=spec['profileFiles']if kind=='spec'else current['files']
   row=next(r for r in rows if r['path'].endswith(self.prior['createdSave']['name']))
   if kind in ('hash','spec'):row['sha256']='f'*64
   elif kind=='missing':rows.remove(row)
   else:rows.append(dict(path='gamesaves/foreign.sav',bytes=1,sha256='f'*64,regular=True,reparsePoint=False))
   with self.subTest(kind=kind),self.assertRaises(ValueError):load.validate_selection(self.value,self.m,spec,current)
 def test_cache_uses_same_history_and_detects_late_pin_mutation(self):
  operation=cache.HistorySnapshot(self.value,self.m)
  self.assertEqual(load.validate_selection(self.value,self.m,self.next_spec,self.current,operation=operation),self.history[3])
  raw=self.restart_path.read_bytes()
  try:
   self.restart_path.write_bytes(raw+b' ')
   with self.assertRaises(ValueError):operation.verify(self.value,self.m)
  finally:self.restart_path.write_bytes(raw)
 def test_publication_create_new_and_small_evidence_bound(self):
  output=self.directory/'intermediary.json'
  with self.assertRaises(FileExistsError):inter.prepare_intermediary(self.selection_path,SAVE/'cold-restart-inputs.json',MIDDLE,MIDDLE/'loaded59-result.json',self.restart_path,self.m,output)
  value=copy.deepcopy(self.value);value['priorEvidence']['loaded']['bytes']=inter.MAX_EVIDENCE+1
  with self.assertRaises(ValueError):inter._history(value,self.m)
 def test_unmodified_executor_and_other_methods_are_exact(self):
  old=json.loads((PACKAGE/'manifest.json').read_text())['sourceBaseline']
  for name in ('created_save_loader.py','lifecycle.py','isolated_relaunch.py','isolated_cold_prepare.py'):
   self.assertEqual(hashlib.sha256((PACKAGE/name).read_bytes()).hexdigest(),old[name])
if __name__=='__main__':unittest.main()

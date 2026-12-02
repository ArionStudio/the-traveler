#!/usr/bin/env python3
import sys,copy,json,tempfile,unittest,importlib.util,subprocess,os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT)]
import created_save_load as c
import lifecycle
import isolated_profile as profile
import test_isolated_profile as f
import compose
ACTUAL=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/cold-session-3a253ff1ec90457fb419f37db3b4c297')
class Provenance(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.state=json.loads((ACTUAL/'lifecycle/isolated-persistence-state.json').read_text());self.raw=(ACTUAL/'persistence-save208001-native.log').read_bytes()
 def prepare(self):
  return c.prepare_observed(ACTUAL/'lifecycle/isolated-persistence-state.json',ACTUAL/'lifecycle/isolated-persistence-208001-save.json',ACTUAL/'persistence-save208001-native.log',ACTUAL/'persistence-save208001-post-inspection.json',ACTUAL/'persistence-save208001-files',Path(self.temp.name)/'descriptor.json')
 def test_actual208001_full_provenance_preserves_unknown_and_never_claims_phase4(self):
  before=(ACTUAL/'lifecycle/isolated-persistence-state.json').read_bytes();value=self.prepare()
  self.assertEqual(value['kind'],'observed_created_save');self.assertEqual(value['createdSave']['bytes'],848601)
  self.assertEqual(value['createdSave']['sha256'],'6c9ecdf1698fc0727eb3164517490c63efd499971e3241fff831736b36d3d93e')
  self.assertFalse(value['nativeAcceptedPhase4']);self.assertFalse(value['inProcessLoadAuthorized']);self.assertFalse(value['diskDurabilityVerified'])
  self.assertEqual((ACTUAL/'lifecycle/isolated-persistence-state.json').read_bytes(),before)
 def test_duplicate_success_filename_or_foreign_callback_reject(self):
  for extra in (b'[Script_Savegame] OnSaveCompleted SGT_Manual true\n',b"[Session] Saving session dump to 'ManualSave_foreign'\n",b'TRAVELER_PERSISTENCE|request=9\n',b'TRAVELER_TEST|operation=begin\n'):
   with self.subTest(extra=extra),self.assertRaises(ValueError):c.observed_receipts(self.raw+extra,self.state)
 def test_wrong_success_or_reason_or_missing_byte_cursor_reject(self):
  for raw in (self.raw.replace(b'OnSaveCompleted SGT_Manual true',b'OnSaveCompleted SGT_Manual false'),self.raw.replace(b'reason=created_save_delta',b'reason=native_save_failed')):
   with self.assertRaises(ValueError):c.observed_receipts(raw,self.state)
  state=copy.deepcopy(self.state);state['logCursor']={'generation':0}
  with self.assertRaises(ValueError):c.observed_receipts(self.raw,state)
 def test_changed_cold_file_or_prior_process_or_fake_phase4_reject(self):
  value=self.prepare();m=f.fixture();m['operationId']=value['operationId'];m['saveRoot']=value['saveRoot'];value['manifestSHA256']=profile.fingerprint(m)
  rows=[dict(path='gamesaves/'+r['name'],bytes=r['bytes'],sha256=r['sha256'],regular=True,reparsePoint=False)for r in value['ownedFiles']]
  spec=dict(previousProcess=value['previousIdentity'],profileFiles=rows,closedSession={'state':'closed'},normalClose={'cleanCloseVerified':True,'forcedTermination':False});current=dict(files=rows)
  self.assertTrue(c.validate_selection(value,m,spec,current).endswith(value['createdSave']['name']))
  for mutated in ('file','process','phase'):
   v=copy.deepcopy(value);s=copy.deepcopy(spec);o=copy.deepcopy(current)
   if mutated=='file':o['files'][-1]['sha256']='f'*64
   elif mutated=='process':s['previousProcess']['pid']+=1
   else:v['nativeAcceptedPhase4']=True
   with self.assertRaises(ValueError):c.validate_selection(v,m,s,o)
 def test_exact_filename_evidence_rejects_baseline_and_prefix_collision(self):
  tail=['[Engine] Game started',"NoSave unlock 'LoadingScreen'. Lock count: 0"]
  self.assertTrue(c.load_evidence(['[GameSave] C:/owned/ManualSave_x.sav']+tail,'ManualSave_x.sav'))
  for name in ('AutoSave_baseline.sav','ManualSave_x.sav.bak','OtherManualSave_x.sav'):
   self.assertFalse(c.load_evidence(['[GameSave] '+name]+tail,'ManualSave_x.sav'))

class Loader(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  staged=compose.compose(Path(self.temp.name)/'staged')
  spec=importlib.util.spec_from_file_location('actual_created_loader',staged/'created_save_loader.py');self.module=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.module)
  self.life=self.module.CreatedSaveLifecycle.__new__(self.module.CreatedSaveLifecycle);self.life.exclusive=True
  self.life.directory=Path(self.temp.name);self.life.session=dict(pid=1,startedUtc='2026-10-09T10:00:00Z',state='project_open',fixture=lifecycle.FIXTURE,createdSaveLoadSHA256='a'*64)
  self.main=dict(pid=1,startedUtc=self.life.session['startedUtc'],hwnd=2,rect=[0,0,100,100],title='traveler_automation - The Witcher 3 REDkit',enabled=True)
  self.actions=[];self.target='C:/owned/gamesaves/ManualSave_x.sav';self.name='ManualSave_x.sav'
  self.lines=['[GameSave] '+self.target,'[Engine] Game started',"NoSave unlock 'LoadingScreen'. Lock count: 0"]
  self.life.runner=SimpleNamespace(sftp=SimpleNamespace(stat=lambda path:self.actions.append(('stat',path))))
  self.life.remote_io=lambda fun,*a:fun(*a);self.life.capture_window=lambda main:{};self.life.inspect=lambda main:[]
  self.life._project_transition_focus=lambda main:main;self.life.discover_load_button=lambda *a:(1,2)
  self.life.log=SimpleNamespace(generation=0,checkpoint=lambda:None,read=lambda:self.lines)
  self.life.persist=lambda:None;self.life.mutate=lambda *a,**k:self.actions.append((a,k));self.life.open_file=lambda window,path:self.actions.append(('open',path));self.life.file_dialog=lambda title:{'title':title}
  self.life.record=lambda *a:None;self.life.deadline=100;self.life.load_hard_deadline=1000;self.life.load_idle_seconds=10
  def wait(check):
   result=check({'windows':[self.main]})
   if not result:raise lifecycle.LifecycleError('fixture load evidence did not match')
   return result
  self.life.wait=wait
  self.guard=patch.object(self.module,'load_target',side_effect=lambda life,refresh=False:(self.actions.append(('refresh',refresh))or(self.target,self.name)));self.guard.start();self.addCleanup(self.guard.stop)
 def test_staged_default_loader_rejects_bound_selection_without_wrapper(self):
  staged=Path(self.temp.name)/'staged'
  code='from lifecycle import Lifecycle,LifecycleError; c=Lifecycle.__new__(Lifecycle); c.session={"createdSaveLoadSHA256":"a"*64};\ntry:c._load_fixture({},"test")\nexcept LifecycleError as e:assert "baseline fallback forbidden" in str(e)\nelse:raise AssertionError("baseline fallback accepted")'
  result=subprocess.run([sys.executable,'-c',code],cwd=staged,env={**os.environ,'PYTHONPATH':str(ROOT)},capture_output=True,text=True)
  self.assertEqual(result.returncode,0,result.stderr)
 def test_actual_loader_opens_only_selected_file_and_keeps_baseline_contract(self):
  result=self.life._load_fixture(self.main,'test')
  self.assertEqual([row for row in self.actions if row[0]=='open'],[('open',self.target)])
  self.assertEqual(self.life.session['fixture'],lifecycle.FIXTURE)
  self.assertEqual(result['loadedSavePath'],self.target);self.assertTrue(result['nativeLoadVerified']);self.assertFalse(result['checkpointRestorationVerified']);self.assertFalse(result['diskDurabilityVerified'])
  self.assertLess(self.actions.index(('refresh',True)),next(i for i,r in enumerate(self.actions)if isinstance(r[0],tuple)and r[0][0]=='click'))
 def test_baseline_native_receipt_does_not_finish_selected_load_or_allow_replay(self):
  self.lines[0]='[GameSave] '+lifecycle.FIXTURE
  with self.assertRaises(lifecycle.LifecycleError):self.life._load_fixture(self.main,'test')
  self.assertEqual(self.life.session['state'],'fixture_load_started');before=len(self.actions)
  with self.assertRaises(lifecycle.LifecycleError):self.life._load_fixture(self.main,'test')
  self.assertEqual(len(self.actions),before)
 def test_final_inventory_failure_stops_before_load_click(self):
  def reject(life,refresh=False):
   if refresh:raise ValueError('created hash changed')
   return self.target,self.name
  self.module.load_target=reject
  with self.assertRaisesRegex(ValueError,'hash changed'):self.life._load_fixture(self.main,'test')
  self.assertFalse(any(isinstance(r[0],tuple)for r in self.actions));self.assertEqual(self.life.session['state'],'project_open')
if __name__=='__main__':unittest.main()

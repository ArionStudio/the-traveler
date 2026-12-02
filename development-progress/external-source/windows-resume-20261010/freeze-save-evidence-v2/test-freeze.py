"""Fake-SFTP tests; real v12 validation runs in a fresh local interpreter."""
import importlib.util,io,json,stat,sys,time,types,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;V12=Path('/mnt/data/user/agent-state/the-traveler/created-save-success-v12')
sys.path[:0]=[str(V12),'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner']
import test_success
spec=importlib.util.spec_from_file_location('freeze_save',HERE/'freeze.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
class SFTP:
 def __init__(self,rows):self.rows=rows;self.calls=[];self.after_read=None
 def listdir_attr(self,path):
  self.calls.append(('list',path));return [types.SimpleNamespace(filename=n,st_size=len(b),st_mtime=1,st_mode=stat.S_IFREG|0o600)for n,b in self.rows.items()]
 def lstat(self,path):
  self.calls.append(('stat',path));b=self.rows[path.rsplit('/',1)[-1]];return types.SimpleNamespace(st_size=len(b),st_mtime=1,st_mode=stat.S_IFREG|0o600)
 def open(self,path,mode):
  if mode!='rb':raise AssertionError('Remote write requested')
  self.calls.append(('read',path));return io.BytesIO(self.rows[path.rsplit('/',1)[-1]])
class Freeze(unittest.TestCase):
 def setUp(self):
  self.fixture=test_success.Success();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups);q=self.fixture
  self.cycle=q.root/'cycle';self.cycle.mkdir();self.life_dir=self.cycle/'lifecycle';self.life_dir.mkdir()
  self.life=types.SimpleNamespace(directory=self.life_dir,deadline=time.monotonic()+30)
  self.life.remote_io=lambda fn,*args:fn(*args);self.life.remaining=lambda:self.life.deadline-time.monotonic()
  self.sftp=SFTP({'baseline.sav':b'old','ManualSave_new.sav':b'new checkpoint','ManualSave_new.json':b'{}'})
  self.life.runner=types.SimpleNamespace(sftp=self.sftp)
  self.broker=types.SimpleNamespace(life=self.life,path=self.life_dir/'isolated-persistence-state.json',state=q.state,_cold_authority=lambda:None)
  self.patchers=[patch.object(f,'LIFECYCLE',self.life_dir),patch.object(f,'OPERATION',q.m['operationId']),patch.object(f,'SOURCE_ROOT',q.m['saveRoot'])]
  for p in self.patchers:p.start();self.addCleanup(p.stop)
  self.before=self.cycle/'state-before-save.json';self.before.write_text(json.dumps(q.before));self.broker.path.write_text(json.dumps(q.state))
  self.reservation=self.life_dir/'isolated-persistence-123-save.json';self.reservation.write_text(json.dumps(q.reservation))
  for name,obj in [('100-0001-typekeys',q.typed),('200-0002-key',q.entered),('300-0003-isolated-persistence-observation',q.inspection),('400-0004-isolated-persistence-result',q.result)]:
   (self.life_dir/(name+'.json')).write_text(json.dumps(obj))
  self.out=self.cycle/('successful-save-'+'e'*32)
 def runfreeze(self):return f.freeze_after_save(self.life,self.broker,self.fixture.result,before_save_path=self.before,output_dir=self.out,archive_id='e'*32)
 def test_complete_freeze_all_owned_files_and_real_v12_selection(self):
  deadline=self.life.deadline;result=self.runfreeze();self.assertTrue(result['complete']);self.assertEqual(self.life.deadline,deadline)
  self.assertEqual(len(list((self.out/'files').iterdir())),3);self.assertTrue((self.out/'selection.json').is_file());self.assertFalse(result['inputDispatched']);self.assertFalse(result['windowsWritesPerformed'])
  self.assertEqual((self.out/'native.log').read_bytes(),self.fixture.raw)
 def test_uuid_directory_or_existing_archive_rejected(self):
  self.out.mkdir()
  with self.assertRaises(FileExistsError):self.runfreeze()
  self.assertEqual(self.sftp.calls,[])
 def test_load_reservation_blocks_all_remote_reads(self):
  (self.life_dir/'isolated-persistence-123-load.json').write_text('{}')
  with self.assertRaises(ValueError):self.runfreeze()
  self.assertEqual(self.sftp.calls,[])
 def test_wrong_enter_id_blocks_reads(self):
  path=self.life_dir/'200-0002-key.json';v=json.loads(path.read_text());v['id']='f'*32;path.write_text(json.dumps(v))
  with self.assertRaises(ValueError):self.runfreeze()
  self.assertEqual(self.sftp.calls,[])
 def test_changed_download_retains_failed_archive(self):
  self.sftp.rows['ManualSave_new.sav']=b'bad checkpoint'
  with self.assertRaises(ValueError):self.runfreeze()
  self.assertTrue((self.out/'failure.json').is_file());self.assertFalse((self.out/'receipt.json').exists())
 def test_extra_owned_file_rejected(self):
  self.sftp.rows['foreign.sav']=b'extra'
  with self.assertRaises(ValueError):self.runfreeze()
  self.assertFalse((self.out/'receipt.json').exists())
 def test_raw_bom_preserved_with_recomputed_real_snapshot(self):
  q=self.fixture;q.raw=b'\xef\xbb\xbf'+q.raw;q.before['logCursor']['offset']+=3;q.before['logCursor']['head']=test_success.sha(q.raw[:128]);q.inspection['nativeLogSnapshot']=q.snapshot(q.raw)
  self.before.write_text(json.dumps(q.before));self.broker.path.write_text(json.dumps(q.state));(self.life_dir/'300-0003-isolated-persistence-observation.json').write_text(json.dumps(q.inspection))
  self.runfreeze();self.assertEqual((self.out/'native.log').read_bytes(),q.raw)
 def test_before_save_requires_real_armed_state_and_no_reservation(self):
  self.reservation.unlink();self.broker.state=self.fixture.before;self.broker.path.write_text(json.dumps(self.fixture.before));path=self.cycle/'new-before.json'
  self.assertEqual(Path(f.freeze_before_save(self.broker,path)).read_bytes(),self.broker.path.read_bytes());self.assertEqual(self.sftp.calls,[])
  self.reservation.write_text('{}')
  with self.assertRaises(ValueError):f.freeze_before_save(self.broker,self.cycle/'too-late.json')
 def test_changed_validator_rejected_before_remote_reads(self):
  with patch.object(f,'VALIDATOR_SHA256','f'*64),self.assertRaises(ValueError):self.runfreeze()
  self.assertEqual(self.sftp.calls,[])
class Target(unittest.TestCase):
 def test_exact_new_target_and_unchanged_read_only_validator(self):
  import hashlib
  self.assertEqual(str(f.LIFECYCLE),'/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/cold67-intel-7b8794aee225465d984cfc1eb3d4b97d/lifecycle')
  self.assertEqual(f.OPERATION,'568ae3db125749a98cd6387147e5eaf9')
  self.assertEqual(hashlib.sha256((HERE/'validate-archive.py').read_bytes()).hexdigest(),f.VALIDATOR_SHA256)
  self.assertEqual(Path(f.persistence.__file__).resolve(),V12/'isolated_persistence.py')
 def test_helper_diff_is_only_lifecycle_path(self):
  old=(HERE.with_name('freeze-save-evidence-v1')/'freeze.py').read_text()
  self.assertEqual(old.replace('cold66-intel-dda120d6187a44049089c4e3dc9c2815','cold67-intel-7b8794aee225465d984cfc1eb3d4b97d'),(HERE/'freeze.py').read_text())
 def test_old_lifecycle_rejected_before_authority_or_remote_reads(self):
  old=types.SimpleNamespace(life=types.SimpleNamespace(directory=HERE.parent/'cold66-intel-dda120d6187a44049089c4e3dc9c2815/lifecycle'),path=HERE.parent/'cold66-intel-dda120d6187a44049089c4e3dc9c2815/lifecycle/isolated-persistence-state.json')
  with self.assertRaisesRegex(ValueError,'Exact current Intel lifecycle'):f._state(old)
if __name__=='__main__':unittest.main()

"""Offline immutable cache and live-boundary regressions over actual cold58 bytes."""
import copy,json,sys,tempfile,unittest,shutil
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
PACKAGE=Path(sys.argv[1])if len(sys.argv)>1 else Path('/tmp/witcher-audit/created-save-operation-cache-20261009-v1')
if len(sys.argv)>1:del sys.argv[1]
HERE=Path(__file__).resolve().parent;RUNNER=HERE.parents[1]
sys.path[:0]=[str(PACKAGE),str(RUNNER)]
from bootstrap_chain import load_private_modules
mods=load_private_modules(PACKAGE);load=mods['created_save_load'];chain=mods['created_save_chain'];op=mods['created_save_operation']
SOURCE=Path('/tmp/witcher-audit/created-save-cache-real-benchmark/session')
class Cache(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
  for name in ('created-save-load-context.json','session.json','isolated-relaunch-attachment.json'):shutil.copy2(SOURCE/name,cls.root/name)
  cls.life=SimpleNamespace(directory=cls.root,session=json.loads((cls.root/'session.json').read_text()))
  cls.target=load.load_target(cls.life)
  cls.snapshot=cls.life._created_save_operation
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def setUp(self):
  self.life=SimpleNamespace(directory=self.root,session=copy.deepcopy(self.__class__.life.session),_created_save_operation=self.snapshot)
 def test_repeated_context_and_history_do_not_revalidate_full_manifest(self):
  original=load.p.profile.validate_manifest
  def checked(manifest):
   if type(manifest)is not load.p.profile.ValidatedManifest:raise AssertionError('duplicate full manifest validation')
   return original(manifest)
  with patch.object(load.p.profile,'validate_manifest',side_effect=checked):
   self.assertEqual(load.load_target(self.life),self.target)
 def test_cached_snapshots_are_immutable_and_return_independent_metadata(self):
  with self.assertRaises(TypeError):self.snapshot._context_digest='f'*64
  with self.assertRaises(TypeError):self.snapshot._history._selection_digest='f'*64
  first,_=op.context(self.life);first['spec']['previousProcess']['pid']=999
  second,_=op.context(self.life);self.assertNotEqual(second['spec']['previousProcess']['pid'],999)
  with self.assertRaises(TypeError):second['manifest']['operationId']='foreign'
 def test_same_length_context_mutation_rejects_even_with_restored_mtime(self):
  path=self.root/load.CONTEXT;raw=path.read_bytes();before=path.stat()
  changed=raw.replace(b'"schemaVersion": 1',b'"schemaVersion": 2',1);self.assertNotEqual(changed,raw)
  try:
   path.write_bytes(changed)
   import os;os.utime(path,ns=(before.st_atime_ns,before.st_mtime_ns))
   with self.assertRaisesRegex(ValueError,'context changed'):load.load_target(self.life)
  finally:path.write_bytes(raw)
 def test_historical_evidence_mutation_rejects_after_cache_acceptance(self):
  value,_=op.context(self.life);selection=value['selection'];old=chain._raw
  def changed(path,limit):
   raw=old(path,limit)
   if str(path)==selection['priorEvidence']['loaded']['path']:return raw.replace(b'"nativeLoadVerified": true',b'"nativeLoadVerified":false',1)
   return raw
  with patch.object(chain,'_raw',side_effect=changed),self.assertRaisesRegex(ValueError,'Historical evidence changed'):load.load_target(self.life)
 def test_current_session_and_attachment_remain_uncached(self):
  for name in ('session.json','isolated-relaunch-attachment.json'):
   path=self.root/name;raw=path.read_bytes();v=json.loads(raw)
   if name=='session.json':v['pid']+=1
   else:v['owner']['pid']+=1
   try:
    path.write_text(json.dumps(v))
    with self.subTest(name=name),self.assertRaises(ValueError):load.load_target(self.life)
   finally:path.write_bytes(raw)
 def test_changed_current_owned_save_inventory_still_rejects(self):
  value,_=op.context(self.life);current=copy.deepcopy(value['profile'])
  next(row for row in current['files']if row['path'].endswith(value['selection']['createdSave']['name']))['sha256']='f'*64
  with self.assertRaises(ValueError):op._selection(self.life,value['selection'],value['manifest'],value['spec'],current)
 def test_expired_live_lease_stops_before_native_inspection(self):
  from datetime import timedelta
  self.life.exclusive=True;self.life.not_after=load.p.utc_now()-timedelta(seconds=1)
  with patch.object(load.p,'read_json',side_effect=AssertionError('input after expired lease')),self.assertRaisesRegex(ValueError,'lease required'):load.load_target(self.life,refresh=True)
 def test_native_read_reentry_changes_session_rejected_before_record(self):
  from datetime import timedelta
  value,_=op.context(self.life);self.life.exclusive=True;self.life.not_after=load.p.utc_now()+timedelta(minutes=2)
  self.life.record=lambda*args:(_ for _ in ()).throw(AssertionError('record after foreign session'))
  def read(*args):
   self.life.session['pid']+=1
   return copy.deepcopy(value['profile'])
  with patch.object(load.p,'read_json',side_effect=read),patch.object(load.p,'cold_profile_script',return_value='readonly'),patch.object(load.p,'validate_cold_profile'),patch.object(load.p,'inspect_saves',return_value={'files':value['selection']['personalFiles']}),self.assertRaisesRegex(ValueError,'Cold session changed'):
   load.load_target(self.life,refresh=True)
 def test_cutoff_crossing_during_native_inspection_rejects_before_record(self):
  from datetime import timedelta
  value,_=op.context(self.life);self.life.exclusive=True;self.life.not_after=load.p.utc_now()+timedelta(minutes=2)
  self.life.record=lambda*args:(_ for _ in ()).throw(AssertionError('record after cutoff'))
  def read(*args):
   self.life.not_after=load.p.utc_now()-timedelta(seconds=1)
   return copy.deepcopy(value['profile'])
  with patch.object(load.p,'read_json',side_effect=read),patch.object(load.p,'cold_profile_script',return_value='readonly'),patch.object(load.p,'validate_cold_profile'),patch.object(load.p,'inspect_saves',return_value={'files':value['selection']['personalFiles']}),self.assertRaisesRegex(ValueError,'expired during inspection'):
   load.load_target(self.life,refresh=True)
 def test_foreign_cache_type_or_authority_rejects(self):
  self.life._created_save_operation=SimpleNamespace(read=lambda*args:None)
  with self.assertRaises(ValueError):load.load_target(self.life)
  value,_=op.context(self.__class__.life);selection=copy.deepcopy(value['selection']);selection['token']+=1
  with self.assertRaises(ValueError):self.snapshot._history.verify(selection,value['manifest'])
if __name__=='__main__':unittest.main()

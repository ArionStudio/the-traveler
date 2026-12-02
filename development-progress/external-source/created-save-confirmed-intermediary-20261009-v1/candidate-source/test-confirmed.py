"""Actual60 selected load and explicit offline-only close fixture; no native close claim."""
import copy, hashlib, json, sys, tempfile, unittest
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;RUNNER=HERE.parents[1]
PACKAGE=Path(sys.argv.pop(1))if len(sys.argv)>1 and not sys.argv[1].startswith('-')else Path('/tmp/witcher-audit/created-save-list-ready-v8')
sys.path[:0]=[str(PACKAGE),str(RUNNER)]
import bootstrap_chain
mods=bootstrap_chain.load_private_modules(PACKAGE);load=mods['created_save_load'];chain=mods['created_save_chain'];cache=mods['created_save_operation'];cold=mods['isolated_relaunch']
D=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/cold-complete60-6dd2b08ec0d7411fa3be22bb9a88ad59')
LOADED=D/'lifecycle/1791565615921924693-0112-isolated-start-complete.json'
class Confirmed(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
  cls.context=json.loads((D/'lifecycle'/load.CONTEXT).read_bytes());cls.m=load.p.profile.validated_manifest(cls.context['manifest'])
  cls.loaded=json.loads(LOADED.read_bytes());closed=copy.deepcopy(cls.loaded['session']);closed['state']='closed'
  # The live60 process is not declared closed. This file exists only in this
  # temporary test directory, and no production selection is published.
  cls.restart_path=cls.root/'TEST_ONLY_NOT_NATIVE_CLOSE.json';cls.restart=dict(closedSession=closed,closeResult=dict(state='closed',cleanCloseVerified=True,smokeVerified=False))
  cls.restart_path.write_text(json.dumps(cls.restart))
  cls.output=cls.root/'TEST_ONLY_SELECTION.json';cls.value=chain.prepare_chain(D/'lifecycle',LOADED,cls.restart_path,cls.output)
  normal=cold.close_evidence(cls.m,closed,cls.restart['closeResult'],dict(ok=True,editorProcesses=[]),observed_at=datetime.now(timezone.utc))
  cls.next_spec=dict(previousProcess=normal['previousProcess'],closedSession=closed,normalClose=normal,profileFiles=cls.context['spec']['profileFiles'])
  cls.current=cls.context['profile'];cls.target=cls.m['saveRoot']+'/'+cls.value['createdSave']['name']
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def test_actual60_selected_load_retains_original_save_and_intermediary(self):
  self.assertEqual(load.validate_selection(self.value,self.m,self.next_spec,self.current),self.target)
  self.assertEqual(self.value['previousIdentity']['pid'],28620)
  self.assertEqual(self.value['originalSelection'],self.context['selection'])
  self.assertEqual(self.value['originalSelection']['originalSelection']['previousIdentity']['pid'],28620)
  self.assertIs(self.value['createdSavePreviouslyLoaded'],True);self.assertIs(self.value['originalSelection']['createdSavePreviouslyLoaded'],False)
  self.assertEqual(self.value['nativeMemoPhase'],9);self.assertIs(self.value['nativeAcceptedPhase4'],False)
  self.assertIs(self.value['diskDurabilityVerified'],False);self.assertIs(self.value['checkpointRestorationVerified'],False)
  self.assertEqual(self.value['createdSave']['sha256'],'c1cfcaf0e43afced70a80cc576422d11c628d301345eb3f5a0ab37175dbf7b58')
 def test_actual_recorded_attachment_and_intermediary_validators_execute(self):
  i=mods['created_save_intermediary'];real=cold.validate_recorded_relaunch_attachment
  with patch.object(cold,'validate_recorded_relaunch_attachment',wraps=real)as observed:
   chain._history(self.value,self.m)
  self.assertEqual(observed.call_count,2)
 def test_cache_rehashes_all_thirteen_outer_and_nested_files(self):
  snapshot=cache.HistorySnapshot(self.value,self.m);pins=json.loads(snapshot._pins_json);self.assertEqual(len(pins),13)
  self.assertEqual(snapshot.verify(self.value,self.m)[3],self.target)
  raw=chain._raw
  for key,pin in pins.items():
   def changed(path,limit):
    b=raw(path,limit);return b+b' ' if str(path)==pin['path'] else b
   with self.subTest(key=key),patch.object(chain,'_raw',side_effect=changed),self.assertRaises(ValueError):snapshot.verify(self.value,self.m)
  self.assertEqual(len(snapshot._created_utc),2)
 def test_false_load_filename_or_close_reject(self):
  actual=chain._read_pin
  for field in ('native','target','close'):
   def read(pin):
    value,raw=actual(pin)
    if pin==self.value['priorEvidence']['loaded']:
     if field=='native':value['nativeLoadVerified']=False
     elif field=='target':value['loadedSavePath']='C:/foreign.sav'
    if field=='close' and pin==self.value['priorEvidence']['restart']:value['closeResult']['cleanCloseVerified']=False
    return value,raw
   with self.subTest(field=field),patch.object(chain,'_read_pin',side_effect=read),self.assertRaises(ValueError):chain._history(self.value,self.m)
 def test_new_close_inventory_and_selection_cannot_rebind(self):
  operation=cache.HistorySnapshot(self.value,self.m)
  for kind in ('owner','closed','force','hash','missing','added'):
   spec=copy.deepcopy(self.next_spec);current=copy.deepcopy(self.current);value=copy.deepcopy(self.value)
   if kind=='owner':spec['previousProcess']['pid']+=1
   elif kind=='closed':spec['closedSession']['state']='fixture_loaded'
   elif kind=='force':spec['normalClose']['forcedTermination']=True
   elif kind=='hash':next(r for r in current['files']if r['path'].endswith(self.value['createdSave']['name']))['sha256']='f'*64
   elif kind=='missing':current['files']=[r for r in current['files']if not r['path'].endswith(self.value['createdSave']['name'])]
   else:value['invented']=True
   with self.subTest(kind=kind),self.assertRaises(ValueError):load.validate_selection(value,self.m,spec,current,operation=operation)
 def test_publication_is_create_new_and_second_nested_extension_rejected(self):
  with self.assertRaises(FileExistsError):chain.prepare_chain(D/'lifecycle',LOADED,self.restart_path,self.output)
  value=copy.deepcopy(self.value);value['originalSelection']['kind']='previously_loaded_created_save'
  with self.assertRaises(ValueError):chain._prior_target(value['originalSelection'],self.m,self.context['spec'],self.current)
 def test_future_date_is_checked_for_both_cached_attachments(self):
  snapshot=cache.HistorySnapshot(self.value,self.m)
  earlier=min(load.p.profile.utc(v)for v in snapshot._created_utc)
  with patch.object(load.p,'utc_now',return_value=earlier.replace(year=earlier.year-1)),self.assertRaises(ValueError):snapshot.verify(self.value,self.m)
 def test_only_two_private_modules_change_and_frozen_v7_remains_exact(self):
  old=json.loads((Path('/tmp/witcher-audit/created-save-list-ready-v7')/'manifest.json').read_bytes());current=json.loads((PACKAGE/'manifest.json').read_bytes())
  changed=[n for n,pin in old['files'].items()if current['files'][n]!=pin]
  self.assertEqual(set(changed),{'created_save_chain.py','created_save_operation.py'})
  for n,pin in old['files'].items():self.assertEqual(hashlib.sha256((Path('/tmp/witcher-audit/created-save-list-ready-v7')/n).read_bytes()).hexdigest(),pin)
if __name__=='__main__':unittest.main()

"""Actual Save history plus all1024 exact ten-overlay subsets; no Windows."""
from pathlib import Path
import copy,hashlib,importlib.util,itertools,json,sys,unittest,tempfile
HERE=Path(__file__).resolve().parent;RUNNER=HERE.parents[1]
PACKAGE=Path(sys.argv.pop(1))if len(sys.argv)>1 and not sys.argv[1].startswith('-')else Path('/tmp/witcher-audit/created-save-list-ready-v7')
sys.path[:0]=[str(PACKAGE),str(RUNNER)]
import bootstrap_chain
mods=bootstrap_chain.load_private_modules(PACKAGE);r=mods['isolated_relaunch'];c=mods['isolated_cold_prepare']
import test_isolated_relaunch as fixtures
import test_isolated_cold_prepare as coordinator

def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
compose=module(HERE/'compose-overlays.py','exact_overlay_composer')
saved=sys.argv[:];sys.argv=[sys.argv[0],str(PACKAGE)]
try:prior=module(HERE/'test-created-save-ready.py','actual_save_history_tests')
finally:sys.argv=saved
class IntegratedHistory(prior.Provenance):
 def test_unmodified_executor_and_other_methods_are_exact(self):
  # Replace only the old "relaunch byte-identical" assertion: the approved two
  # overlay seams now differ. All other methods and all other modules stay exact.
  m=json.loads((PACKAGE/'manifest.json').read_bytes())
  for name,expected in m['parentFiles'].items():
   raw=(PACKAGE/name).read_bytes()
   if name=='isolated_relaunch.py':
    text=raw.decode();self.assertEqual(text.count(compose.NEW_CONSTANT),1);self.assertEqual(text.count(compose.NEW_GUARD),1)
    raw=text.replace(compose.NEW_CONSTANT,compose.OLD_CONSTANT).replace(compose.NEW_GUARD,compose.OLD_GUARD).encode()
   elif name=='bootstrap_chain.py':
    raw=raw.replace(b"'isolated_relaunch','isolated_persistence','created_save_load'",b"'isolated_relaunch','created_save_load'")
   self.assertEqual(hashlib.sha256(raw).hexdigest(),expected,name)
  for name in ('save210001-selection.json','save210001-intermediary-selection.json'):
   self.assertEqual((PACKAGE/name).read_bytes(),(compose.BASE/name).read_bytes())
class ExactOverlays(unittest.TestCase):
 def setUp(self):
  self.f=fixtures.RelaunchTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
  self.rows=[self.f.row(name)for name in r.ALL_OVERLAYS]
 def test_actual_prepare_all1024_subsets_allows_only_complete_ordered_pairs(self):
  allowed=[set(),set(r.OVERLAYS),set(r.OVERLAYS+r.LIBRARY_OVERLAYS),set(r.BASE_OVERLAYS),set(r.EIGHT_OVERLAYS),set(r.ALL_OVERLAYS)]
  counts={};tested=0
  for bits in itertools.product((False,True),repeat=10):
   rows=[row for flag,row in zip(bits,self.rows)if flag];tested+=1
   if {row['path']for row in rows}in allowed:
    spec=self.f.prepare(overlays=rows);self.assertEqual(spec['runtimeOverlays'],r.file_rows(rows));counts[len(rows)]=counts.get(len(rows),0)+1
   else:
    with self.assertRaises(ValueError):self.f.prepare(overlays=rows)
  self.assertEqual(tested,1024);self.assertEqual(counts,{0:1,2:1,4:1,6:1,8:1,10:1})
 def test_duplicate_case_foreign_reparse_invalidbytes_and_hash_reject(self):
  for delta in ({'path':self.rows[8]['path'].upper()},{'path':self.rows[0]['path']},{'path':'bin/config/base/foreign.ini'},
   {'bytes':True},{'bytes':-1},{'sha256':'bad'},{'regular':False},{'reparsePoint':True}):
   rows=copy.deepcopy(self.rows);rows[8].update(delta)
   with self.subTest(delta=delta),self.assertRaises(ValueError):self.f.prepare(overlays=rows)
 def test_config_inventory_carries_exact_new_hashes_and_does_not_mutate_manifest(self):
  before=copy.deepcopy(self.f.m);initial=copy.deepcopy(self.f.initial);rows=copy.deepcopy(self.rows);rows[8]['sha256']='f'*64
  spec=self.f.prepare(overlays=rows)
  self.assertIn(rows[8],spec['configFiles']);self.assertEqual(self.f.m,before);self.assertEqual(self.f.initial,initial)
  self.assertIs(spec['wholeRuntimeUnchangedVerified'],False);self.assertIs(spec['freshNativeSettingsReadVerified'],False);self.assertIs(spec['saveTrialAuthorized'],False)
 def test_actual_observer_reads_exact_ten_known_paths_plus_separate_probe(self):
  source=c.observe_overlay_script(self.f.m);self.assertEqual(source.count('$rows+=ReadFile '),10)
  for path in r.ALL_OVERLAYS:self.assertIn("ReadFile '"+self.f.m['runtimeRoot']+'/'+path+"' '"+path+"'",source)
  for forbidden in ('Copy-Item','Set-Content','Remove-Item','Start-Process','SaveGame','LoadGame'):self.assertNotIn(forbidden,source)
 def test_actual_cold_coordinator_transports_ten_rows_and_launches_once(self):
  case=coordinator.Tests();case.setUp();self.addCleanup(case.doCleanups);case.overlay['overlays']=copy.deepcopy(self.rows)
  case.launch();spec=c.load_small(case.root/'spec.json')
  self.assertEqual(spec['runtimeOverlays'],r.file_rows(self.rows));self.assertEqual([a for a,_ in case.runner.calls].count('launchIsolatedAgain'),1)
 def test_partial_new_pair_rejected_before_upload_or_launch(self):
  case=coordinator.Tests();case.setUp();self.addCleanup(case.doCleanups);case.overlay['overlays']=copy.deepcopy(self.rows[:9])
  with self.assertRaises(ValueError):case.launch()
  case.upload.assert_not_called();self.assertNotIn('launchIsolatedAgain',[a for a,_ in case.runner.calls])
 def test_actual_fresh_native_read_collector_uses_pinned_ten_overlay_guard(self):
  p=mods['isolated_persistence']
  self.assertIs(mods['created_save_load'].p,p)
  source=p._native_read_functions()
  self.assertIn('$rows.Count -notin @(0,2,4,6,8,10)',source)
  for path in r.RUN_COPY_OVERLAYS:self.assertIn("'"+path+"'",source)
  for forbidden in ('Start-Process','SendInput','Stop-Process','Register-ScheduledTask'):
   self.assertNotIn(forbidden,source)
 def test_collector_rejects_changed_worker_before_returning_any_native_functions(self):
  from unittest.mock import patch
  p=mods['isolated_persistence']
  with tempfile.TemporaryDirectory()as d:
   fake=Path(d)/'isolated_persistence.py';worker=Path(d)/'worker.ps1'
   raw=(PACKAGE/'worker.ps1').read_bytes();worker.write_bytes(raw.replace(b'function RelaunchOverlays',b'function RelaunchOverlayX',1))
   with patch.object(p,'__file__',str(fake)),self.assertRaisesRegex(Exception,'Pinned native read-only worker changed'):p._native_read_functions()
   worker.write_bytes(raw+b' ')
   with patch.object(p,'__file__',str(fake)),self.assertRaisesRegex(Exception,'Pinned native read-only worker changed'):p._native_read_functions()
if __name__=='__main__':unittest.main()

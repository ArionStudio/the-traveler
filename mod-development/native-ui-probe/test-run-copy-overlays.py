#!/usr/bin/env python3
"""Run real private relaunch/coordinator Python guards; no remote transport."""
from pathlib import Path
import copy,importlib.util,itertools,sys,tempfile,unittest
from unittest.mock import patch
UI=Path(__file__).resolve().parent;RUNNER=UI.parent/'verification/desktop-runner';sys.path.insert(0,str(RUNNER))
import test_isolated_relaunch as fixtures
import test_isolated_cold_prepare as coordinator
import isolated_profile as p

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
SOURCE=Path('/tmp/witcher-audit/branch-plans-eight-overlays-v1')
G=load('run_copy_overlay_generator',UI/'candidates/run-preferences-copy-v1/prepare-ten-overlays.py')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.out=Path(cls.temp.name)/'variant';cls.receipt=G.prepare(SOURCE,cls.out)
  cls.r=load('branch_overlay_private_relaunch',cls.out/'isolated_relaunch.py')
  with patch.dict(sys.modules,{'isolated_relaunch':cls.r}):cls.c=load('branch_overlay_private_cold',cls.out/'isolated_cold_prepare.py')
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def setUp(self):
  self.fpatch=patch.object(fixtures,'r',self.r);self.fpatch.start();self.addCleanup(self.fpatch.stop)
  self.fixture=fixtures.RelaunchTests();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
  self.rows=[self.fixture.row(name)for name in self.r.ALL_OVERLAYS]
 def test_exact_legacy_and_eight_sets_preserve_proof_and_no_extra_authority(self):
  before=copy.deepcopy(self.fixture.m);initial=copy.deepcopy(self.fixture.initial)
  for n in (0,2,4,6,8,10):
   s=self.fixture.prepare(overlays=self.rows[:n]);self.assertEqual(s['runtimeOverlays'],self.r.file_rows(self.rows[:n]))
   for row in self.rows[:n]:self.assertIn(row,s['configFiles'])
   for key in ('wholeRuntimeUnchangedVerified','freshNativeSettingsReadVerified','saveTrialAuthorized'):self.assertIs(s[key],False)
  self.assertEqual(self.fixture.m,before);self.assertEqual(self.fixture.initial,initial)
 def test_all_1024_subsets_allow_only_complete_ordered_pairs(self):
  allowed=[set(),set(self.r.OVERLAYS),set(self.r.OVERLAYS+self.r.LIBRARY_OVERLAYS),set(self.r.BASE_OVERLAYS),set(self.r.EIGHT_OVERLAYS),set(self.r.ALL_OVERLAYS)]
  for n in range(11):
   for rows in itertools.combinations(self.rows,n):
    if {row['path']for row in rows}in allowed:self.assertEqual(len(self.fixture.prepare(overlays=list(rows))['runtimeOverlays']),n)
    else:
     with self.assertRaises(ValueError):self.fixture.prepare(overlays=list(rows))
 def test_branch_pair_alias_duplicate_foreign_reparse_types_rejected(self):
  for i in (8,9):
   for change in ({'path':self.rows[i]['path'].upper()},{'path':self.rows[0]['path']},{'path':'bin/config/base/foreign.ini'},{'bytes':True},{'bytes':-1},{'regular':False},{'reparsePoint':True},{'sha256':'bad'}):
    rows=copy.deepcopy(self.rows);rows[i].update(change)
    with self.assertRaises(ValueError):self.fixture.prepare(overlays=rows)
 def test_branch_contents_change_spec_hash_and_exact_config_pin(self):
  a=self.fixture.prepare(overlays=self.rows);rows=copy.deepcopy(self.rows);rows[8]['sha256']=p.sha(b'changed')
  b=self.fixture.prepare(overlays=rows);self.assertNotEqual(p.sha(self.r.raw_bytes(a)),p.sha(self.r.raw_bytes(b)));self.assertIn(rows[8],b['configFiles'])
 def test_fresh_observation_includes_exact_eight_fixed_files_read_only(self):
  text=self.c.observe_overlay_script(self.fixture.m);self.assertEqual(text.count('$rows+=ReadFile '),10)
  for name in self.r.ALL_OVERLAYS:self.assertIn("ReadFile '"+self.fixture.m['runtimeRoot']+'/'+name+"' '"+name+"'",text)
  for token in ('Copy-Item','Set-Content','Remove-Item','Start-Process','SaveGame','LoadGame'):self.assertNotIn(token,text)
 def case(self):
  for mod,key,value in [(coordinator,'r',self.r),(coordinator,'c',self.c)]:
   x=patch.object(mod,key,value);x.start();self.addCleanup(x.stop)
  case=coordinator.Tests();case.setUp();self.addCleanup(case.doCleanups);return case
 def test_actual_cold_coordinator_builds_one_ten_overlay_launch(self):
  case=self.case();case.overlay['overlays']=copy.deepcopy(self.rows);case.launch()
  s=self.c.load_small(case.root/'spec.json');self.assertEqual(s['runtimeOverlays'],self.r.file_rows(self.rows));self.assertEqual([a for a,_ in case.runner.calls].count('launchIsolatedAgain'),1)
 def test_nine_and_substituted_eight_reject_before_upload_or_launch(self):
  for rows in (self.rows[:9],self.rows[:6]+self.rows[8:]):
   case=self.case();case.overlay['overlays']=copy.deepcopy(rows)
   with self.assertRaises(ValueError):case.launch()
   case.upload.assert_not_called();self.assertNotIn('launchIsolatedAgain',[a for a,_ in case.runner.calls])
 def test_generator_pins_baseline_and_leaves_originals_exact(self):
  for name,h in G.PINS.items():self.assertEqual(__import__("hashlib").sha256((SOURCE/name).read_bytes()).hexdigest(),h)
  self.assertEqual((self.out/'isolated_cold_prepare.py').read_bytes(),(SOURCE/'isolated_cold_prepare.py').read_bytes())
  with tempfile.TemporaryDirectory()as d:
   fake=Path(d)/'source';fake.mkdir()
   for name in G.PINS:(fake/name).write_bytes((SOURCE/name).read_bytes())
   (fake/'worker.ps1').write_bytes(b'changed')
   with self.assertRaises(ValueError):G.prepare(fake,Path(d)/'out')
   self.assertFalse((Path(d)/'out').exists())
 def test_only_native_overlay_function_changes(self):
  old=(SOURCE/'worker.ps1').read_text();new=(self.out/'worker.ps1').read_text()
  def split(s):a=s.index('function RelaunchOverlays($spec){');b=s.index('function RelaunchConfig(',a);return s[:a],s[a:b],s[b:]
  a,b,c=split(old);x,y,z=split(new);self.assertEqual(a,x);self.assertEqual(c,z)
  self.assertIn('$rows.Count -notin @(0,2,4,6,8,10)',y);self.assertIn('elseif($rows.Count -eq 10){@($shared+$library+$presets+$branchPlans+$runCopies)}',y)
  self.assertIn('RelaunchSameFiles $rows $pinned',y);self.assertIn('RelaunchSameFiles $pinned $rows',y)
  for name in self.r.ALL_OVERLAYS:self.assertIn("'"+name+"'",y)
if __name__=='__main__':unittest.main()

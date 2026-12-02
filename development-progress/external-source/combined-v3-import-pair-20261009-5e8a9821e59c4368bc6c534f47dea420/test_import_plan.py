"""Execute actual importer preconditions with transport disabled."""
from pathlib import Path
import datetime,importlib.util,json,shutil,sys,tempfile,types,unittest
from unittest.mock import patch
PAIR=Path(__file__).resolve().parent
PLAN=json.loads((PAIR/'import-pair-plan.json').read_text())
class ImportPlanChecks(unittest.TestCase):
 def setup_case(self,row):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);out=Path(tmp.name);build=Path(row['build'])
  for file in ['import-candidate.py','protected-baseline.json','panel_'+row['kind']+'.candidate.swf']:shutil.copyfile(build/file,out/file)
  fake=types.ModuleType('remote');fake.ps=lambda x:(_ for _ in ()).throw(AssertionError('Unexpected remote call'));fake.read=lambda x:(_ for _ in ()).throw(AssertionError('Unexpected remote read'));fake.TARGET='mock-target'
  name='isolated_import_'+row['kind'];spec=importlib.util.spec_from_file_location(name,out/'import-candidate.py');m=importlib.util.module_from_spec(spec)
  with patch.dict(sys.modules,{'remote':fake}):spec.loader.exec_module(m)
  future=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=1)).isoformat()
  return out,m,['--not-after',future,'--protected-baseline',str(out/'protected-baseline.json')]
 def test_both_candidates_changed_source_rejects_before_transport(self):
  for row in PLAN['imports']:
   with self.subTest(kind=row['kind']):
    out,m,args=self.setup_case(row);(out/('panel_'+row['kind']+'.candidate.swf')).write_bytes(b'changed')
    with self.assertRaisesRegex(RuntimeError,'source hash changed'):m.main(args)
 def test_both_reject_expired_cutoff_before_transport(self):
  for row in PLAN['imports']:
   with self.subTest(kind=row['kind']):
    out,m,args=self.setup_case(row);args[1]='2020-01-01T00:00:00Z'
    with self.assertRaisesRegex(RuntimeError,'deadline reached'):m.main(args)
 def test_both_reject_nonexact_protected_paths_before_transport(self):
  for row in PLAN['imports']:
   with self.subTest(kind=row['kind']):
    out,m,args=self.setup_case(row);(out/'protected-baseline.json').write_text('{}')
    with self.assertRaisesRegex(RuntimeError,'fixed original/clone'):m.main(args)
 def test_both_existing_reservation_refuse_replay_before_transport(self):
  for row in PLAN['imports']:
   with self.subTest(kind=row['kind']):
    out,m,args=self.setup_case(row);(out/'native-import-plan.json').write_text('{}')
    with self.assertRaisesRegex(RuntimeError,'already planned'):m.main(args)
 def test_both_live_baseline_mismatch_refuses_upload_or_tool(self):
  for row in PLAN['imports']:
   with self.subTest(kind=row['kind']):
    out,m,args=self.setup_case(row);calls=[]
    def observed(script):
     calls.append(script)
     if len(calls)==1:return '0'
     return '{}'
    with patch.object(m,'ps',side_effect=observed),patch.object(m.subprocess,'run',side_effect=AssertionError('No upload/tool permitted')):
     with self.assertRaisesRegex(RuntimeError,'baseline changed'):m.main(args)
    self.assertEqual(len(calls),2);self.assertTrue((out/'native-import-plan.json').exists())
 def test_both_private_paths_protected_hashes_and_unique_names_are_exact(self):
  names=[]
  for row in PLAN['imports']:
   out,m,args=self.setup_case(row);names.append(m.NAME)
   self.assertTrue(m.REMOTE.endswith(m.NAME));self.assertIn('/manual-candidates/',m.OUTPUT)
   self.assertEqual(m.protected_baseline(out/'protected-baseline.json'),PLAN['protectedBaselines'])
   self.assertEqual(m.sha(out/('panel_'+row['kind']+'.candidate.swf')),row['candidateSHA256'])
   self.assertEqual(len(m.PROTECTED),5);self.assertIn('/worldmap/panel_worldmap.redswf',m.CLONE_RESOURCE)
  self.assertEqual(len(set(names)),2)
if __name__=='__main__':unittest.main()

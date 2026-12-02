#!/usr/bin/env python3
import importlib.util,json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
import test_isolated_persistence as fixture
spec=importlib.util.spec_from_file_location('candidate_persistence',HERE/'isolated_persistence.py');candidate=importlib.util.module_from_spec(spec);spec.loader.exec_module(candidate)
class Files(unittest.TestCase):
 def test_exact_native_metadata_sidecar_accepted(self):
  before=[fixture.row('fixture.sav')];after=before+[fixture.row('ManualSave_new.sav',b'save'),fixture.row('ManualSave_new.json',b'{}'),fixture.row('ManualSave_new.png',b'png')]
  self.assertEqual(candidate.created_save(before,after,'ManualSave_new'),after[1])
  with self.assertRaises(fixture.lifecycle.LifecycleError):fixture.p.created_save(before,after,'ManualSave_new')
 def test_foreign_or_oversized_sidecar_still_rejects(self):
  before=[fixture.row('fixture.sav')];after=before+[fixture.row('ManualSave_new.sav',b'save')]
  for extra in [fixture.row('ManualSave_OTHER.json',b'{}'),fixture.row('ManualSave_new.json',b'x'*65537),fixture.row('ManualSave_new.json',b''),fixture.row('ManualSave_new.sav.bak')]:
   with self.subTest(extra=extra['name']),self.assertRaises(fixture.lifecycle.LifecycleError):candidate.created_save(before,after+[extra],'ManualSave_new')
 def test_existing_file_integrity_still_required(self):
  before=[fixture.row('fixture.sav')];after=[fixture.row('fixture.sav',b'changed'),fixture.row('ManualSave_new.sav',b'save'),fixture.row('ManualSave_new.json',b'{}')]
  with self.assertRaises(fixture.lifecycle.LifecycleError):candidate.created_save(before,after,'ManualSave_new')
 def test_actual_downloaded208001_exact_owned_delta(self):
  evidence=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/cold-session-3a253ff1ec90457fb419f37db3b4c297')
  state=json.loads((evidence/'lifecycle/isolated-persistence-state.json').read_text());observed=json.loads((evidence/'persistence-save208001-post-inspection.json').read_text())
  actual=candidate.created_save(state['ownedBeforeRows'],observed['owned']['files'],'ManualSave_11eed1_7ea4a000_3f37cba')
  self.assertEqual(actual['bytes'],848601);self.assertEqual(actual['sha256'],'6c9ecdf1698fc0727eb3164517490c63efd499971e3241fff831736b36d3d93e')
if __name__=='__main__':unittest.main()

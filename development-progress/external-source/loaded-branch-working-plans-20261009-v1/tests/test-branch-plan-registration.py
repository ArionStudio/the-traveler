#!/usr/bin/env python3
import importlib.util,tempfile,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('library_registration',ROOT/'candidates/branch-working-plans-v1/prepare-registration.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
class Registration(unittest.TestCase):
 def test_closed_two_bank_templates(self):
  s=R.validate_templates();self.assertEqual(len(s['fields']),131);self.assertEqual(s['fields']['head']['default'],'1:0:0:0');self.assertEqual(s['fields']['bank1_63']['default'],'unused')
 def test_preserve_actual_other_config_registration_bytes(self):
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'candidate';before=b'\xef\xbb\xbfhidden.xml;the_traveler_shared.xml;';r=R.stage(out,dx11=before,dx12=before)
   self.assertEqual(len(r['files']),4);self.assertFalse(r['registryColdDurabilityVerified']);self.assertFalse(r['nativeSaveBytesWritten']);self.assertEqual(r['fields'],131)
   self.assertEqual((out/'bin/config/r4game/user_config_matrix/pc/dx11filelist.txt').read_bytes(),before+b'the_traveler_branch_plans.xml;')
   self.assertEqual(json.loads((out/'registration.json').read_text())['registryRecordsBound'],16)
 def test_existing_profile_or_output_never_overwritten(self):
  with tempfile.TemporaryDirectory()as d:
   before=b'gameplay.xml;';out=Path(d)/'owned';out.mkdir();(out/'personal').write_text('untouched')
   with self.assertRaises(ValueError):R.stage(out,dx11=before,dx12=before)
   self.assertEqual((out/'personal').read_text(),'untouched')
 def test_missing_or_unsafe_discovery_rejected_before_staging(self):
  for before in [None,b'../foreign.xml;',b'not xml',b'the_traveler_branch_plans.xml;the_traveler_branch_plans.xml;']:
   with tempfile.TemporaryDirectory()as d:
    out=Path(d)/'candidate'
    with self.assertRaises(ValueError):R.stage(out,dx11=before,dx12=before)
    self.assertFalse(out.exists())
 def test_exact_existing_registration_not_duplicated(self):
  with tempfile.TemporaryDirectory()as d:
   before=b'hidden.xml;the_traveler_branch_plans.xml;';out=Path(d)/'candidate';R.stage(out,dx11=before,dx12=before)
   self.assertEqual((out/'bin/config/r4game/user_config_matrix/pc/dx12filelist.txt').read_bytes(),before)
if __name__=='__main__':unittest.main()

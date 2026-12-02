#!/usr/bin/env python3
import hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('headers',ROOT/'prepare-world-route-bundle-headers.py');g=importlib.util.module_from_spec(sp);sp.loader.exec_module(g)
class Tests(unittest.TestCase):
 def test_fresh_operation_exact_hashes_and_one_shot(self):
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'op';m=g.prepare(out,'a'*32)
   self.assertEqual(set(m['hashes']),{'inspect-headers.ps1','test-native.ps1'})
   for f,h in m['hashes'].items():self.assertEqual(hashlib.sha256((out/f).read_bytes()).hexdigest(),h)
   with self.assertRaises(FileExistsError):g.prepare(out,'a'*32)
 def test_invalid_id_creates_no_artifact(self):
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'op'
   for x in ('','A'*32,'../x',1):
    with self.assertRaises(ValueError):g.prepare(out,x)
    self.assertFalse(out.exists())
 def test_literal_fixed_sources_bounds_hidden_membership_and_no_whole_read(self):
  for s in ('Min([long]672,[long]$f.Length)','FileMode]::Open','FileShare]::Read','$n-$at','Get-ChildItem -LiteralPath $folder -Force','$readBytes+=672','1048576','32768','1024','4096','CreateNew'):
   self.assertIn(s,g.HELPERS+g.INSPECT)
  self.assertLess(g.INSPECT.index('$readBytes+=672'),g.INSPECT.index('ObserveHeader $i.FullName'))
  for s in ('Get-FileHash','ReadAllBytes','Start-Process','wcc_lite'):self.assertNotIn(s,g.HELPERS+g.INSPECT)
 def test_native_test_executes_actual_observer_with_large_declared_table(self):
  self.assertIn('SetLength([long]7680309920)',g.NATIVE);self.assertIn('__HELPERS__',g.NATIVE);self.assertIn('ObserveHeader $file',g.NATIVE);self.assertIn('67108800',g.NATIVE);self.assertIn('__FIXTURE_SHA__',g.NATIVE)
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'op';g.prepare(out,'a'*32);s=(out/'test-native.ps1').read_text();self.assertNotIn('__FIXTURE_SHA__',s);self.assertIn('function ObserveHeader',s)
if __name__=='__main__':unittest.main()

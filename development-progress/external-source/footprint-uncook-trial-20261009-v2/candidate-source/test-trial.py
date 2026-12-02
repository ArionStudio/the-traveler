#!/usr/bin/env python3
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('footprint_trial',HERE/'prepare.py');P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
HOST=Path('/tmp/traveler-status-host/bin/Debug/net10.0/status-host.dll')
DOTNET=Path('/home/user/.local/share/sage-toolkit/dotnet/dotnet')
class Trial(unittest.TestCase):
 def test_actual_usage_proves_input_output_semantics_and_options(self):
  raw=P.USAGE.read_bytes();d=P.grounding(raw);self.assertEqual(len(d['hits']),3)
  bad=json.loads(raw);bad['hits']=[h for h in bad['hits'] if h['byteOffset']!=80480450]
  with self.assertRaises(ValueError):P.grounding(json.dumps(bad).encode())
  bad=json.loads(raw);bad['sha256']='0'*64
  with self.assertRaises(ValueError):P.grounding(json.dumps(bad).encode())
 def test_exact_two_inputs_runner_pins_and_one_shot_plan(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'trial';plan=P.prepare(out)
   for n,h in json.loads((out/'sha256-manifest.json').read_text()).items():self.assertEqual(P.sha((out/n).read_bytes()),h)
   base=P.load('trialbase',P.SOURCE/'prepare.py')
   self.assertEqual((out/'run-tool.ps1').read_text().replace(plan['root'],base.BASELINE).encode(),base.RUNNER.read_bytes())
   self.assertEqual(len(list((out/'original-inputs').rglob('*.xbm'))),2)
   self.assertFalse((out/'unbundled').exists());self.assertFalse((out/'bundled-empty').exists())
   text=(out/'uncook-trial.ps1').read_text()
   self.assertIn("-indir='+$root+'/bundled-empty/ -outdir='+$root+'/unbundled/ -uncookonly -uncookext=xbm -imgfmt=tga",text)
   self.assertNotIn('-targetdir=',text);self.assertNotIn('-infile=',text)
   self.assertLess(text.index("NewJSON ($root+'/trial-started.json')"),text.index('[IO.File]::Copy('))
   for field in ('nativeUpperMipAuthenticityVerified','nativeTextureContentVerified','nativeResourceParserVerified','nativeCookVerified','nativeRenderVerified'):self.assertFalse(plan[field])
   with self.assertRaises(ValueError):P.prepare(out)
 def test_actual_powershell_parser_inventory_and_publication(self):
  if not HOST.exists():self.skipTest('Local PowerShell SDK host unavailable')
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'trial';P.prepare(out)
   result=subprocess.run([str(DOTNET),str(HOST),str(HERE/'test-native-helpers.ps1'),'-Script',str(out/'uncook-trial.ps1'),'-TestRoot',str(Path(d)/'owned-test')],capture_output=True,text=True,timeout=25)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('PASS 12 actual PowerShell helper checks',result.stdout)
   fixture=subprocess.run([str(DOTNET),str(HOST),str(HERE/'test-ps5-array.ps1'),'-Script',str(out/'uncook-trial.ps1'),'-ExpectedSHA256',P.sha((out/'uncook-trial.ps1').read_bytes())],capture_output=True,text=True,timeout=15)
   self.assertEqual(fixture.returncode,0,fixture.stdout+fixture.stderr);self.assertIn('original omission rejected',fixture.stdout)
 def test_only_private_resources_may_be_written(self):
  for forbidden in ('Remove-Item','Stop-Process','Start-Process','editor.exe','SaveGame','texture.cache'):
   self.assertNotIn(forbidden,P.SCRIPT)
  self.assertIn('$f.Flush()}finally{$f.Dispose()};Deadline}',P.SCRIPT)
  self.assertIn('if($queue.Count+$dirs -ge 16)',P.SCRIPT)
  self.assertIn('EnumerateFileSystemEntries($at).GetEnumerator()',P.SCRIPT)
  self.assertIn('finally{$iterator.Dispose()}',P.SCRIPT)
  self.assertNotIn('Get-ChildItem',P.SCRIPT)
  self.assertIn('if(++$entries -gt 19)',P.SCRIPT)
  self.assertIn('function NewJSON([string]$path,$value){Deadline;NoReparse $path;',P.SCRIPT)
  self.assertIn('$files.Count -ge 4',P.SCRIPT)
if __name__=='__main__':unittest.main()

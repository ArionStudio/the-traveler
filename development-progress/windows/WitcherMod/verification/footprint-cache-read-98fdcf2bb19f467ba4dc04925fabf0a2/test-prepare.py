#!/usr/bin/env python3
import hashlib,importlib.util,json,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prepare_cache',HERE/'prepare.py');P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
class Preparation(unittest.TestCase):
 def test_exact_owned_package_pins_native_inputs_and_all_outputs(self):
  with tempfile.TemporaryDirectory()as d:
   output=Path(d)/'package';plan=P.prepare(output);pins=json.loads((output/'sha256-manifest.json').read_text())
   self.assertEqual(plan['sourceKeys'],['569c9fec','4838523b']);self.assertEqual(plan['limits']['selectedEntries'],2)
   for name,digest in pins.items():self.assertEqual(hashlib.sha256((output/name).read_bytes()).hexdigest(),digest)
   self.assertEqual(len(list((output/'inputs').glob('*.xbm'))),2)
   source=(output/'read-cache.ps1').read_text();self.assertNotIn('@ROOT@',source);self.assertIn('::Read($paths[$index],$deadline,$remaining)',source)
   for forbidden in ('Copy-Item','Move-Item','Remove-Item','Start-Process','Get-ChildItem','Get-Content','ReadAllBytes'):
    self.assertNotIn(forbidden,source)
   self.assertNotIn('EnumerateFileSystemEntries($at)',source);self.assertIn("$path=$content+'/texture.cache'",source);self.assertNotIn('$queue',source);self.assertEqual(plan['sourceCache'],P.CONTENT+'/texture.cache');self.assertEqual(plan['limits']['cacheFiles'],1);self.assertIn('CreateNew',source)
   self.assertIn("$part.outputPath='payloads/'+$name",source);self.assertIn('Selected output changed before publication',source)
   with self.assertRaises(ValueError):P.prepare(output)
 def test_actual_powershell_csharp_fixture_and_generated_syntax(self):
  dotnet=Path('/home/user/.local/share/sage-toolkit/dotnet/dotnet');host=Path('/tmp/traveler-status-host/bin/Debug/net10.0/status-host.dll')
  if not host.exists():self.skipTest('PowerShell SDK host not installed')
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);plan=P.prepare(root/'package');package=root/'package'
   result=subprocess.run([str(dotnet),str(host),str(package/'test-native.ps1'),'-Reader',str(package/'TextureCacheReader.cs'),'-ExpectedSHA256',plan['readerSHA256'],'-Fixture',str(package/'synthetic.cache'),'-TestRoot',str(root/'native-fixture')],capture_output=True,text=True,timeout=20)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('PASS 10 actual C# cache fixture checks',result.stdout)
   scoped=subprocess.run([str(dotnet),str(host),str(package/'test-source-path.ps1'),'-Script',str(package/'read-cache.ps1'),'-TestRoot',str(root/'source-path-fixture')],capture_output=True,text=True,timeout=15)
   self.assertEqual(scoped.returncode,0,scoped.stdout+scoped.stderr);self.assertIn('PASS actual fixed-path helper',scoped.stdout)
   syntax=root/'syntax.ps1';syntax.write_text("param([string]$Script)\n$tokens=$null;$errors=$null;[void][Management.Automation.Language.Parser]::ParseFile($Script,[ref]$tokens,[ref]$errors);if($errors.Count){throw ($errors|Out-String)};'PASS generated PS syntax'\n")
   result=subprocess.run([str(dotnet),str(host),str(syntax),'-Script',str(package/'read-cache.ps1')],capture_output=True,text=True,timeout=10)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('PASS generated PS syntax',result.stdout)
if __name__=='__main__':unittest.main()

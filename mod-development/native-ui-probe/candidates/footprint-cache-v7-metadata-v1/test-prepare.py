import hashlib,importlib.util,json,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('metadata_prep',HERE/'prepare.py');p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p)
class Preparation(unittest.TestCase):
 def test_owned_package_and_exact_observed_source(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d)/'package';plan=p.prepare(root);pins=json.loads((root/'sha256-manifest.json').read_text())
   for name,h in pins.items():self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(),h)
   self.assertEqual(plan['expectedFooterSHA256'],p.FOOTER);self.assertEqual(plan['limits']['compressedPayloadBytes'],0)
   script=(root/'observe-metadata.ps1').read_text()
   for v in ('Copy-Item','Move-Item','Remove-Item','Start-Process','Get-ChildItem','ReadAllBytes','payloads'):
    self.assertNotIn(v,script)
   self.assertIn('::Observe($path,$deadline,134217728,31255704789',script);self.assertIn('CreateNew',script)
   with self.assertRaises(ValueError):p.prepare(root)
 def test_actual_ps_csharp_observer_and_syntax(self):
  host=Path('/tmp/traveler-status-host/bin/Debug/net10.0/status-host.dll');dotnet=Path('/home/user/.local/share/sage-toolkit/dotnet/dotnet')
  if not host.exists():self.skipTest('Local PowerShell host unavailable')
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);plan=p.prepare(root/'package');pkg=root/'package'
   r=subprocess.run([str(dotnet),str(host),str(pkg/'test-native.ps1'),'-Reader',str(pkg/'TextureCacheMetadata.cs'),'-ExpectedSHA256',plan['readerSHA256'],'-Fixture',str(pkg/'synthetic-v7.cache'),'-TestRoot',str(root/'fixture')],capture_output=True,text=True,timeout=20)
   self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('PASS 11 actual metadata observer checks',r.stdout)
   check=root/'syntax.ps1';check.write_text("param([string]$Script)\n$t=$null;$e=$null;[void][Management.Automation.Language.Parser]::ParseFile($Script,[ref]$t,[ref]$e);if($e.Count){throw($e|Out-String)};'PASS syntax'")
   r=subprocess.run([str(dotnet),str(host),str(check),'-Script',str(pkg/'observe-metadata.ps1')],capture_output=True,text=True,timeout=10)
   self.assertEqual(r.returncode,0,r.stdout+r.stderr)
if __name__=='__main__':unittest.main()

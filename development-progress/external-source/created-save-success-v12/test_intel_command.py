"""Offline exact command-contract and private import checks; no native actions."""
import hashlib,json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
sys.path.insert(0,str(REPO));sys.path.insert(0,str(HERE))
import bootstrap_chain
modules=bootstrap_chain.load_private_modules(HERE)
p=modules['isolated_profile']
NORMAL='-forceshadercacheusage'
INTEL=NORMAL+' -useGpuByVendorId=3'
EXE='C:/WitcherMod/verification/desktop-runner-v1/runtime/'+'a'*32+'/bin/x64_RedKit/editor.exe'
M={'executable':EXE}
def engine(args):return "[Engine] Engine running with command line parameters '"+args+"'\n"
def memory(args,exe=EXE):return '[Memory] Memory: CMD: "'+exe+'" '+args+'\n'
class IntelCommand(unittest.TestCase):
 def test_exact_normal_and_intel_engine_memory_and_both(self):
  for args in [NORMAL,INTEL]:
   for log in [engine(args),memory(args),engine(args)+memory(args)]:
    with self.subTest(log=log):p.require_native_editor_command(M,log)
 def test_extra_missing_reordered_wrong_vendor_arguments_rejected(self):
  for args in ['',NORMAL+' -foo',INTEL+' -foo',NORMAL+' -useGpuByVendorId=2',NORMAL+' -useGpuByVendorId=8086','-useGpuByVendorId=3 '+NORMAL,INTEL+' -useGpuByVendorId=3',NORMAL+' -useGpuByVendorId=3x',NORMAL+' -useGpuByVendorId=3;']:
   for render in [engine,memory]:
    with self.subTest(args=args,render=render.__name__),self.assertRaises(ValueError):p.require_native_editor_command(M,render(args))
 def test_conflicting_allowed_commands_rejected(self):
  for log in [engine(NORMAL)+engine(INTEL),memory(NORMAL)+memory(INTEL),engine(INTEL)+memory(NORMAL)]:
   with self.subTest(log=log),self.assertRaises(ValueError):p.require_native_editor_command(M,log)
 def test_foreign_and_wcc_and_malformed_memory_still_rejected(self):
  for log in [memory(INTEL,EXE.replace('editor.exe','wcc_lite.exe')),memory(INTEL,EXE.replace('runtime/','foreign/')),'[Memory] Memory: CMD: editor.exe '+INTEL]:
   with self.subTest(log=log),self.assertRaises(ValueError):p.require_native_editor_command(M,log)
 def test_private_module_shared_by_all_consumers(self):
  self.assertEqual(Path(p.__file__).resolve(),HERE/'isolated_profile.py')
  self.assertIs(modules['isolated_relaunch'].p,p)
  self.assertIs(modules['isolated_persistence'].profile,p)
  self.assertIs(sys.modules['isolated_bootstrap'].profile,p)
  self.assertIs(sys.modules['isolated_launch'].profile,p)
 def test_worker_read_broker_and_manifest_pins(self):
  m=json.loads((HERE/'manifest.json').read_text())
  for name,expected in m['files'].items():self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),expected,name)
  source=modules['isolated_persistence']._native_read_functions()
  self.assertIn('function RelaunchSameFiles',source)
  self.assertNotIn('Start-Process',source)
 def test_exact_worker_delta_preserves_other_launches_and_guards(self):
  parent=HERE.with_name('created-save-list-client-clock-v10-2')
  old=(parent/'worker.ps1').read_text();new=(HERE/'worker.ps1').read_text()
  needle="$process=Start-Process -FilePath $spec.executable -ArgumentList '-forceshadercacheusage' -WorkingDirectory (Split-Path $spec.executable) -PassThru"
  self.assertEqual(old.count(needle),1)
  self.assertEqual(new,old.replace(needle,needle.replace("'-forceshadercacheusage'","'"+INTEL+"'")))
if __name__=='__main__':unittest.main()

import json,subprocess,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;RUNNER=HERE.parents[1]
PACKAGE=Path(sys.argv[1])if len(sys.argv)>1 else Path('/tmp/witcher-audit/created-save-chain-20261009-v4')
if len(sys.argv)>1:del sys.argv[1]
class Bootstrap(unittest.TestCase):
 def run_code(self,code):
  pre=f'import sys;sys.path[:0]=[{str(PACKAGE)!r},{str(RUNNER)!r}]\n'
  result=subprocess.run([sys.executable,'-c',pre+code],capture_output=True,text=True,cwd='/tmp')
  self.assertEqual(result.returncode,0,result.stdout+result.stderr)
 def test_actual_wrong_order_reproduces_shared_relaunch_selection(self):
  self.run_code("import isolated_cold_prepare,created_save_load\nassert not hasattr(created_save_load.cold,'validate_recorded_relaunch_attachment')\n")
 def test_fresh_bootstrap_pins_six_actual_modules_before_coordinator_path_change(self):
  self.run_code("from bootstrap_chain import load_private_modules\nm=load_private_modules()\nassert len(m)==6\nassert hasattr(m['isolated_relaunch'],'validate_recorded_relaunch_attachment')\nassert m['isolated_cold_prepare'].cold is m['isolated_relaunch']\nassert m['created_save_load'].cold is m['isolated_relaunch']\n")
 def test_preimported_shared_module_rejects_without_reloading(self):
  self.run_code(f"sys.path.insert(0,{str(RUNNER)!r})\nimport isolated_relaunch as old\nsys.path.insert(0,{str(PACKAGE)!r})\nfrom bootstrap_chain import load_private_modules\ntry:load_private_modules()\nexcept ValueError as e:assert 'Foreign module already imported' in str(e)\nelse:raise AssertionError('foreign import adopted')\nassert sys.modules['isolated_relaunch'] is old\n")
if __name__=='__main__':unittest.main()

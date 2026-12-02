#!/usr/bin/env python3
"""Source ownership checks plus optional actual PowerShell-hosted regressions."""
from pathlib import Path
import argparse,importlib.util,re,subprocess,tempfile,unittest
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('bounded_status_prepare',HERE/'prepare.py');P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
class Source(unittest.TestCase):
 def test_exact_diff_is_added_helper_and_only_status_action(self):
  before=P.WORKER.read_text();after=P.compose(before);helper=(HERE/'ReadStatusRowsBounded.ps1.inc').read_text()+'\n'
  old=re.search(r"^     'status'.+$",before,re.M)[0];new=re.search(r"^     'status'.+$",after,re.M)[0]
  self.assertEqual(after.replace(helper,'').replace(new,old),before)
 def test_all_native_status_calls_are_inside_collector(self):
  after=P.compose(P.WORKER.read_text());action=re.search(r"^     'status'.+$",after,re.M)[0]
  self.assertNotIn('[TravelerDesktop]',action);self.assertNotIn('[Diagnostics.Process]',action);self.assertIn('$snapshot.foreground',action)
 def test_bounded_helper_does_not_inject_or_write_or_stop_processes(self):
  helper=(HERE/'ReadStatusRowsBounded.ps1.inc').read_text()
  for token in ['Stop-Process','Start-Process','SendInput','FocusTarget','WriteJson','.Stop()','[IO.File]']:self.assertNotIn(token,helper)
  self.assertIn('$clock.ElapsedMilliseconds -ge 2000',helper)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--dotnet',type=Path);ap.add_argument('--host',type=Path);ap.add_argument('--mutations',action='store_true');a=ap.parse_args()
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Source));assert r.wasSuccessful()
 if a.host:
  assert a.dotnet
  with tempfile.TemporaryDirectory(prefix='traveler-bounded-status-')as d:
   worker=Path(d)/'worker.ps1';source=P.compose(P.WORKER.read_text());worker.write_text(source)
   base=[str(a.dotnet),str(a.host)]
   def execute(test):
    return subprocess.run(base+[str(test),'-Worker',str(worker)],capture_output=True,text=True,timeout=12)
   for test in [HERE/'test-bounded-status.ps1',P.WORKER.parent/'test_worker_status.ps1']:
    result=execute(test);print(result.stdout,end='');print(result.stderr,end='');assert result.returncode==0
   if a.mutations:
    old='$script:statusCollection.shell.Dispose();$script:statusCollection=$null'
    bad='return @($script:statusCollection.shell.EndInvoke($script:statusCollection.pending))[0]'
    assert old in source;worker.write_text(source.replace(old,bad,1));result=execute(HERE/'test-bounded-status.ps1')
    assert result.returncode and 'Late result must be discarded' in result.stderr,(result.stdout,result.stderr);print('PASS late cached snapshot mutation rejected')
if __name__=='__main__':main()

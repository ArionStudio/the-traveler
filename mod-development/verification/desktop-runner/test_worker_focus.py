"""Execute actual Activate C# control flow with syntax lowering and Win32 mocks.

PowerShell FocusTarget is covered by the companion extracted native fixture.
Neither test sends input or establishes actual OS focus behavior.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unittest

from test_worker_input import body

WORKER = Path(__file__).with_name('worker.ps1')
BASE = Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/focus-repair/worker.before.ps1')


def program():
    code = body(WORKER.read_text(), 'Activate')
    code = code.replace('ActivationReport r=new ActivationReport()', 'let r=new ActivationReport()')
    code = code.replace('IntPtr foreground=', 'let foreground=').replace('uint pid;', 'let pid;')
    code = code.replace('out pid', 'v=>pid=v').replace('Marshal.GetLastWin32Error()', 'GetLastWin32Error()')
    return '''const assert=require('assert');
class ActivationReport {constructor(){Object.assign(this,{AttachAttempted:false,AttachReturned:false,BringReturned:false,ForegroundReturned:false,DetachAttempted:false,DetachReturned:false,AttachError:null,BringError:null,DetachError:null,WaitMs:0,Outcome:'pending'});}}
function handle(v){return {v,ToInt64(){return v;}};}
function run(options={}){
 const events=[];let foreground=handle(options.initial??10),lastError=0;
 const e={GetCurrentThreadId(){return 1;},GetForegroundWindow(){events.push('observe');return foreground;},
  GetWindowThreadProcessId(h,set){set(h.v===99?900:100);return h.v===99?9:(options.fgThread??2);},
  AttachThreadInput(a,b,attach){events.push(attach?'attach':'detach');lastError=attach?41:43;return attach?options.attach!==false:options.detach!==false;},
  BringWindowToTop(h){events.push('bring');lastError=42;return options.bring!==false;},
  SetForegroundWindow(h){events.push('foreground');if(options.moves!==false)foreground=h;return options.foreground!==false;},
  GetLastWin32Error(){events.push('last_error');return lastError;}};
 function Activate(h){with(e){CODE}}
 return {report:Activate(handle(99)),events};
}
'''.replace('CODE', code)


class Tests(unittest.TestCase):
    def execute(self, assertions):
        result = subprocess.run(['node', '-e', program()+assertions], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_success_records_and_detaches(self):
        self.execute("const {report:r,events:e}=run();assert.equal(r.Target,99);assert.equal(r.ForegroundBefore,10);assert.equal(r.ForegroundAfterCalls,99);assert.equal(r.TargetPid,900);assert.deepEqual(e,['observe','attach','bring','foreground','observe','detach']);assert(r.AttachReturned&&r.BringReturned&&r.ForegroundReturned&&r.DetachReturned);assert.equal(r.Outcome,'pending');")

    def test_attach_failure_continues_without_detach(self):
        self.execute("const {report:r,events:e}=run({attach:false});assert.equal(r.AttachError,41);assert(!r.DetachAttempted);assert(e.includes('foreground'));assert(!e.includes('detach'));")

    def test_bring_failure_retains_error_and_other_calls(self):
        self.execute("const {report:r}=run({bring:false});assert.equal(r.BringError,42);assert.equal(r.BringReturned,false);assert(r.ForegroundReturned&&r.DetachReturned);")

    def test_foreground_failure_has_no_invented_last_error(self):
        self.execute("const {report:r,events:e}=run({foreground:false,moves:false});assert(!r.ForegroundReturned);assert.equal(r.ForegroundAfterCalls,10);assert(!('ForegroundError'in r));assert(!e.includes('last_error'));assert(r.DetachReturned);")

    def test_boolean_false_can_still_observe_target(self):
        self.execute("const {report:r}=run({foreground:false});assert(!r.ForegroundReturned);assert.equal(r.ForegroundAfterCalls,99);")

    def test_detach_failure_records_documented_error(self):
        self.execute("const {report:r}=run({detach:false});assert(r.DetachAttempted);assert(!r.DetachReturned);assert.equal(r.DetachError,43);")

    def test_same_thread_or_zero_never_attach(self):
        self.execute("for(const fgThread of[0,1]){const {report:r,events:e}=run({fgThread});assert(!r.AttachAttempted&&!r.DetachAttempted);assert(!e.includes('attach'));assert(e.includes('foreground'));}")

    def test_per_job_reset_and_error_publication_are_present(self):
        code=WORKER.read_text()
        self.assertEqual(code.count('$script:focusDiagnostics=$null'),1)
        self.assertEqual(code.count('$result.focusDiagnostics=$script:focusDiagnostics'),1)
        reset=code.index('$script:focusDiagnostics=$null')
        publication=code.index('$result.focusDiagnostics=$script:focusDiagnostics')
        self.assertLess(reset,code.index('$job=Get-Content',reset))
        self.assertLess(code.index('}catch{$result.error=$_.Exception.Message}',reset),publication)
        self.assertLess(publication,code.index('WriteJson $out $result',publication))


if __name__=='__main__':unittest.main()

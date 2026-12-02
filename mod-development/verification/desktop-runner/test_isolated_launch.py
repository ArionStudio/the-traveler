"""Execute local adoption/one-shot launch gates; never start Windows here."""
from datetime import timedelta
import json
from pathlib import Path
import tempfile
import unittest

import isolated_launch as launch
import isolated_bootstrap as bootstrap
import isolated_profile as profile
import test_isolated_bootstrap as bootstrap_tests
from test_isolated_profile import NOW
from client import SubmissionUncertain


class Runner:
    def __init__(self): self.calls=[]; self.failure=None
    def request(self, action, **data):
        self.calls.append((action,data))
        if self.failure: raise self.failure
        return dict(id='b'*32,ok=True,elapsedMs=1,launchedPid=42,
                    startedUtc=NOW.isoformat(),executable=profile.BASE+'/runtime/'+'a'*32+'/bin/x64_RedKit/editor.exe',
                    operationId='a'*32,welcomeOnly=True,gameplayAuthorized=False,
                    saveTrialAuthorized=False,launchReservationCreated=True)
    def result(self, request_id): self.calls.append(('result',request_id)); return self.request('receipt')


class LaunchTests(unittest.TestCase):
    def setUp(self):
        self.case=bootstrap_tests.Coordinator('test_prepares_real_script_spec_and_fixed_ownership_without_execution'); self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.directory=self.case.directory; self.case.native_outputs()
        bootstrap.adopt_copy(self.directory,now=NOW)
        self.runner=Runner(); self.evidence=Path(self.case.temp.name)/'launch'

    def request(self, **changes):
        return launch.build_request(self.directory,editor_present=False,exclusive=True,now=NOW,**changes)

    def test_exact_adopted_copy_builds_small_fixed_welcome_only_request(self):
        r=self.request(); self.assertEqual(r['operationId'],'a'*32)
        self.assertLess(len(json.dumps(r)),4096); self.assertNotIn('executable',r)
        self.assertTrue(r['exclusiveDesktop']); self.assertEqual(r['filesVerified'],7)
        for key,name in [('copyReceiptSHA256','copy.receipt.json'),('sourceInventorySHA256','runtime-inventory.json'),('copyReadbackSHA256','runtime-readback.json'),('specSHA256','spec.json')]:
            self.assertEqual(r[key],profile.sha((self.directory/name).read_bytes()))

    def test_changed_native_artifacts_rejected_before_submission(self):
        for name in ['runtime-inventory.json','runtime-readback.json','copy.receipt.json','manifest.json','verified-copy.json']:
            old=(self.directory/name).read_bytes()
            if name in ('manifest.json','verified-copy.json'):
                changed=json.loads(old);changed['runtimeRoot']=profile.BASE+'/runtime/'+'e'*32
                (self.directory/name).write_text(json.dumps(changed))
            else:(self.directory/name).write_bytes(old+b' ')
            with self.assertRaises(ValueError,msg=name):self.request()
            (self.directory/name).write_bytes(old)

    def test_expired_or_missing_exclusive_or_editor_present_never_launches(self):
        for args in [dict(editor_present=True,exclusive=True,now=NOW),dict(editor_present=False,exclusive=False,now=NOW),dict(editor_present=False,exclusive=True,now=NOW+timedelta(hours=3))]:
            with self.assertRaises(ValueError):launch.build_request(self.directory,**args)

    def test_one_shot_persistent_reservation_before_dispatch(self):
        control=launch.IsolatedWelcome(self.runner,self.directory,self.evidence)
        result=control.launch(exclusive=True,now=NOW)
        self.assertEqual(result['phase'],'launched_welcome_pending');self.assertFalse(result['gameplayAuthorized'])
        self.assertEqual(self.runner.calls[0][0],'launchIsolated')
        with self.assertRaises(FileExistsError):control.launch(exclusive=True,now=NOW)
        self.assertEqual(len(self.runner.calls),1)

    def test_submission_unknown_retains_id_and_never_replays(self):
        self.runner.failure=SubmissionUncertain('c'*32)
        control=launch.IsolatedWelcome(self.runner,self.directory,self.evidence)
        with self.assertRaises(SubmissionUncertain):control.launch(exclusive=True,now=NOW)
        attempt=json.loads((self.evidence/'launch-attempt.json').read_text())
        self.assertEqual(attempt['phase'],'reserved'); result=json.loads((self.evidence/'launch-unknown.json').read_text())
        self.assertEqual(result['requestId'],'c'*32)
        with self.assertRaises(FileExistsError):control.launch(exclusive=True,now=NOW)
        self.assertEqual(len(self.runner.calls),1)

    def test_wrong_worker_process_or_gameplay_claim_never_accepted(self):
        request=self.request(); reply=self.runner.request('fixture')
        for patch in [dict(operationId='d'*32),dict(executable=profile.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe'),dict(launchedPid=0),dict(welcomeOnly=False),dict(gameplayAuthorized=True),dict(saveTrialAuthorized=True),dict(launchReservationCreated=False)]:
            with self.assertRaises(ValueError):launch.accept_launch(request,{**reply,**patch})

    def test_recovery_only_reads_original_id_without_new_launch(self):
        self.runner.failure=SubmissionUncertain('c'*32)
        control=launch.IsolatedWelcome(self.runner,self.directory,self.evidence)
        with self.assertRaises(SubmissionUncertain):control.launch(exclusive=True,now=NOW)
        self.runner.failure=None
        with self.assertRaises(ValueError):control.recover('d'*32)
        before=len(self.runner.calls)
        self.runner.result=lambda token:dict(self.runner.request('receipt'),id=token)
        result=control.recover('c'*32)
        self.assertEqual(result['requestId'],'c'*32)
        self.assertEqual(self.runner.calls[before][0],'receipt')
        self.assertEqual(sum(action=='launchIsolated'for action,_ in self.runner.calls),1)

    def test_recovery_rejects_foreign_receipt_and_does_not_submit(self):
        self.runner.failure=SubmissionUncertain('c'*32)
        control=launch.IsolatedWelcome(self.runner,self.directory,self.evidence)
        with self.assertRaises(SubmissionUncertain):control.launch(exclusive=True,now=NOW)
        self.runner.failure=None
        with self.assertRaises(ValueError):control.recover('c'*32)
        self.assertFalse((self.evidence/'launch-recovered.json').exists())
        self.assertEqual(sum(action=='launchIsolated'for action,_ in self.runner.calls),1)

    def test_readonly_welcome_observation_exact_owner_without_focus_or_gameplay(self):
        request=self.request(); result=launch.accept_launch(request,self.runner.request('fixture'))
        window=dict(pid=42,startedUtc=NOW.isoformat(),hwnd=7,title='Welcome',enabled=True,minimized=False,rect=[0,0,100,100])
        status=dict(editorProcesses=[dict(pid=42,startedUtc=NOW.isoformat())],windows=[window])
        observed=launch.observe_welcome(result,status)
        self.assertTrue(observed['welcomeObserved']);self.assertFalse(observed['nativePathsVerified'])
        for patch in [dict(pid=43),dict(startedUtc='2026-10-08T10:00:00Z'),dict(title='Personal - The Witcher 3 REDkit'),dict(enabled=False),dict(minimized=True)]:
            self.assertFalse(launch.observe_welcome(result,{**status,'windows':[{**window,**patch}]})['welcomeObserved'])

    def test_worker_has_separate_immutable_launch_reservation_and_fixed_flags(self):
        source=(Path(__file__).parent/'worker.ps1').read_text()
        self.assertIn("'launchIsolated'",source)
        body=source.split('function LaunchIsolated',1)[1].split('function Menus',1)[0]
        for text in ['welcome.launch.started.json','FileMode]::CreateNew','exclusiveDesktop','AssertDeadline','Copy artifact hash mismatch','TheTraveler-Verification-','profile','Start-Process','-forceshadercacheusage','gameplayAuthorized=$false']:
            self.assertIn(text,body)
        self.assertLess(body.index('FileMode]::CreateNew'),body.index('$p=Start-Process'))
        self.assertNotRegex(body,r'\$job\.executable\b'); self.assertNotIn('$job.arguments',body)


if __name__=='__main__':unittest.main()

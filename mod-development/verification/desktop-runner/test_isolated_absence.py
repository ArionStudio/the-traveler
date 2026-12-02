"""Observed absence is explicitly distinct from normal close/native crash."""
import copy
from datetime import timedelta
from pathlib import Path
import unittest
import test_isolated_relaunch as fixtures
import isolated_relaunch as r


class AbsenceTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.LoadAttachedTests('test_historical_schema2_reconstructs_project_open_after_copy_deadline')
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.receipt=self.evidence()

    def evidence(self,**kwargs):
        f=self.f;options=dict(attachment=f.binding,observed_at=f.clock);options.update(kwargs)
        return r.absent_evidence(f.m,f.stored,dict(ok=True,editorProcesses=[]),**options)

    def spec(self,receipt=None):
        f=self.f
        return r.prepare_spec(f.m,f.initial,f.stored,receipt or self.receipt,
            dict(f.inventory,observedAtUtc=f.clock.isoformat()),overlays=f.overlays,project_probe=f.probe,
            attempt_id='d'*32,exclusive=True,not_after='2026-10-08T17:00:00Z',now=f.clock)

    def test_receipt_keeps_interrupted_session_and_unverified_cause(self):
        before=r.digest(self.f.stored);s=self.spec()
        self.assertEqual(s['priorTermination'],'observed_absent')
        self.assertEqual(s['previousSession'],self.f.stored)
        self.assertEqual(s['observedAbsentSHA256'],r.digest(self.receipt))
        self.assertEqual(s['observedAbsent'],self.receipt)
        for field in('closedSession','normalClose','normalCloseSHA256','nativeCrash','nativeCrashSHA256'):
            self.assertNotIn(field,s)
        self.assertEqual(self.receipt['cause'],'unverified')
        self.assertFalse(self.receipt['cleanCloseVerified']);self.assertFalse(self.receipt['nativeCrashVerified'])
        self.assertFalse(self.receipt['forcedTermination']);self.assertNotIn('wer',self.receipt)
        self.assertEqual(r.digest(self.f.stored),before)
        self.assertEqual(self.f.calls,[])

    def test_fresh_absence_requires_actual_empty_editor_array(self):
        f=self.f
        for status in [dict(ok=False,editorProcesses=[]),dict(ok=True),dict(ok=True,editorProcesses=[{'pid':f.owner['pid']}]),dict(ok=True,editorProcesses=None)]:
            with self.assertRaises(ValueError):r.absent_evidence(f.m,f.stored,status,attachment=f.binding,observed_at=f.clock)

    def test_prior_owned_attachment_process_manifest_hashes_and_flags_must_match(self):
        f=self.f
        for change in [dict(schemaVersion=True),dict(owner=dict(f.owner,pid=999)),dict(proofSHA256='0'*64),
                       dict(manifestSHA256='0'*64),dict(relaunchSpecSHA256='0'*64),dict(requireProtectionHeld=False),
                       dict(saveTrialAuthorized=True),dict(initialProofSHA256='nohash'),dict(createdUtc='2026-10-08T11:59:00Z')]:
            with self.subTest(change=change),self.assertRaises(ValueError):self.evidence(attachment=dict(f.binding,**change))

    def test_no_normal_close_state_or_foreign_personal_process_can_be_relabelled(self):
        f=self.f
        for change in [dict(state='closed'),dict(project='C:/personal.w3edit'),dict(isolatedOperationId='b'*32),
                       dict(isolatedSaveRoot='C:/personal'),dict(isolatedSaveTrialAuthorized=True),dict(isolatedRequireProtectionHeld=False)]:
            with self.subTest(change=change),self.assertRaises(Exception):
                r.absent_evidence(f.m,dict(f.stored,**change),dict(ok=True,editorProcesses=[]),attachment=f.binding,observed_at=f.clock)

    def test_receipt_cannot_claim_verified_crash_clean_close_forcing_or_known_cause(self):
        for change in [dict(cleanCloseVerified=True),dict(nativeCrashVerified=True),dict(forcedTermination=True),
                       dict(cause='gpu_crash'),dict(previousSessionSHA256='0'*64),dict(editorAbsentObserved=False),
                       dict(extra='unexpected'),dict(wer={'guessed':True})]:
            with self.subTest(change=change),self.assertRaises(ValueError):self.spec(dict(self.receipt,**change))

    def test_absence_freshness_at_boundary_and_future_or_stale_refusal(self):
        f=self.f
        r.validate_absent_receipt(f.m,f.stored,self.receipt,now=f.clock+timedelta(seconds=120))
        for now in [f.clock+timedelta(seconds=121),f.clock-timedelta(seconds=1)]:
            with self.assertRaises(ValueError):r.validate_absent_receipt(f.m,f.stored,self.receipt,now=now)

    def test_changed_full_interrupted_state_requires_new_actual_receipt(self):
        f=self.f
        with self.assertRaises(ValueError):r.validate_absent_receipt(f.m,dict(f.stored,state='fixture_load_started'),self.receipt,now=f.clock)

    def test_profile_runtime_and_probe_inventory_guards_are_not_relaxed(self):
        f=self.f;old=f.inventory
        for change in [dict(complete=False),dict(editorAbsent=False),dict(ancestorsVerified=False),dict(profileRoot='C:/personal')]:
            f.inventory=dict(old,**change)
            with self.assertRaises(ValueError):self.spec()
        f.inventory=old;f.overlays=[f.row('bin/foreign.ini')]
        with self.assertRaises(ValueError):self.spec()

    def test_new_attempt_retains_existing_one_shot_launch_and_no_replay(self):
        f=self.f;s=self.spec();runner=fixtures.Runner(s);directory=Path(f.temp.name)/'absent-attempt'
        actual_request=runner.request
        def request(action,**data):return dict(actual_request(action,**data),launchedPid=789)
        runner.request=request
        command=r.ColdRelaunch(runner,directory)
        command.launch(s,now=f.clock)
        with self.assertRaises(FileExistsError):command.launch(s,now=f.clock)
        self.assertEqual([action for action,_ in runner.calls],['launchIsolatedAgain'])

    def test_builder_only_uses_matching_historical_initial_proof(self):
        f=self.f;changed=copy.deepcopy(f.binding);changed['initialProofSHA256']='0'*64
        receipt=self.evidence(attachment=changed)
        with self.assertRaisesRegex(ValueError,'historical initial proof'):self.spec(receipt)

    def force(self):
        f=self.f
        return dict(pid=f.stored['pid'],startUtc=f.stored['startedUtc'],executable=f.stored['isolatedExecutable'],
                    forced=True,exited=True,observedAtUtc=f.clock.isoformat())

    def test_authorized_force_preserves_exact_receipt_and_interrupted_session(self):
        force=self.force();receipt=self.evidence(force_termination=force);s=self.spec(receipt)
        self.assertTrue(receipt['forcedTermination']);self.assertEqual(receipt['cause'],'authorized_termination')
        self.assertEqual(receipt['forceTerminationReceipt'],force);self.assertEqual(receipt['forceTerminationSHA256'],r.digest(force))
        self.assertFalse(receipt['cleanCloseVerified']);self.assertFalse(receipt['nativeCrashVerified'])
        self.assertEqual(s['previousSession'],self.f.stored);self.assertNotIn('normalClose',s)
        r.validate_absent_receipt(self.f.m,self.f.stored,receipt,now=self.f.clock)

    def test_force_requires_exact_identity_typed_flags_and_process_time(self):
        force=self.force()
        for change in [dict(pid=True),dict(pid=999),dict(startUtc='2026-10-08T11:59:00Z'),dict(executable='C:/personal/editor.exe'),
                       dict(forced=1),dict(forced=False),dict(exited=1),dict(exited=False),dict(extra='unexpected'),
                       dict(observedAtUtc='2026-10-08T11:59:00Z'),dict(observedAtUtc=(self.f.clock+timedelta(seconds=1)).isoformat())]:
            with self.subTest(change=change),self.assertRaises(ValueError):self.evidence(force_termination=dict(force,**change))
        for missing in force:
            invalid=dict(force);del invalid[missing]
            with self.assertRaises(ValueError):self.evidence(force_termination=invalid)

    def test_force_receipt_cannot_be_toggled_forged_or_adopted_for_changed_session(self):
        receipt=self.evidence(force_termination=self.force())
        for change in [dict(cause='unverified'),dict(forcedTermination=False),dict(forceTerminationSHA256='0'*64),
                       dict(forceTerminationReceipt=None),dict(cleanCloseVerified=True),dict(nativeCrashVerified=True)]:
            with self.subTest(change=change),self.assertRaises(ValueError):self.spec(dict(receipt,**change))
        with self.assertRaises(ValueError):r.validate_absent_receipt(self.f.m,dict(self.f.stored,state='fixture_load_started'),receipt,now=self.f.clock)

    def test_default_absence_has_no_force_fields_and_requires_fresh_absence_even_when_forced(self):
        self.assertNotIn('forceTerminationReceipt',self.receipt);self.assertNotIn('forceTerminationSHA256',self.receipt)
        f=self.f
        with self.assertRaises(ValueError):r.absent_evidence(f.m,f.stored,dict(ok=True,editorProcesses=[{'pid':f.stored['pid']}]),
             attachment=f.binding,observed_at=f.clock,force_termination=self.force())


if __name__=='__main__':unittest.main()

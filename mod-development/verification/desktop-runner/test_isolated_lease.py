"""Actual schema2 lease renewal behavior, no Windows actions."""
from datetime import timedelta
import copy
import json
import unittest
from unittest.mock import patch

import isolated_lease as lease
import isolated_relaunch as r
import isolated_profile as p
import test_isolated_relaunch as fixtures
import lifecycle


class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.LoadAttachedTests('test_historical_schema2_reconstructs_project_open_after_copy_deadline')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        f=self.fixture
        self.life=f.load();f.calls.clear()
        self.window=dict(pid=f.owner['pid'],startedUtc=f.owner['startedUtc'],hwnd=42,
            title='traveler_automation - The Witcher 3 REDkit',enabled=True,minimized=False)
        f.status['windows']=[self.window];f.status['foreground']=999
        self.metadata=self.enterContext(patch.object(lease,'_inspect_process',return_value=copy.deepcopy(f.process)))
        self.end='2026-10-08T16:00:00Z';self.id='e'*32

    def renew(self,**kwargs):
        f=self.fixture
        opts=dict(exclusive=True,not_after=self.end,renewal_id=self.id);opts.update(kwargs)
        return lease.renew_cold_session_lease(self.life,f.m,f.spec,f.owner,f.proof,f.observation,**opts)

    def test_explicit_renewal_after_old_expiry_only_changes_deadline_preserves_pending_state(self):
        f=self.fixture;before=copy.deepcopy(self.life.session)
        attachment=(f.directory/'isolated-relaunch-attachment.json').read_bytes()
        f.clock=p.utc('2026-10-08T15:05:00Z')
        life,receipt=self.renew()
        self.assertIs(life,self.life);self.assertEqual(receipt['priorSession'],before)
        self.assertEqual(life.session,dict(before,notAfterUtc=self.end))
        self.assertEqual(receipt['priorSessionSHA256'],r.digest(before))
        self.assertEqual((f.directory/'isolated-relaunch-attachment.json').read_bytes(),attachment)
        self.assertEqual(life.session['unknownInspectRequest'],'f'*32)
        self.assertEqual([a for a,_ in f.calls],['status'])
        self.assertFalse(receipt['inputPerformed']);self.assertFalse(receipt['isolationEvidenceRenewed'])
        self.assertFalse(receipt['saveTrialAuthorized']);self.assertTrue(receipt['requireProtectionHeld'])
        self.assertEqual(life.not_after,p.utc(self.end))

    def test_reconstruct_requires_explicit_pinned_renewal_after_original_cutoff(self):
        f=self.fixture;f.clock=p.utc('2026-10-08T15:05:00Z');_,receipt=self.renew()
        with self.assertRaisesRegex(ValueError,'authorization expired'):f.load(not_after=self.end)
        restored=f.load(not_after=self.end,desktop_renewal=receipt)
        self.assertEqual(restored.session,self.life.session);self.assertEqual(restored.not_after,p.utc(self.end))
        self.assertEqual(restored.log.path,f.m['runtimeRoot']+'/bin/editor.log')

    def test_foreign_second_editor_or_changed_pid_start_blocks_without_session_write(self):
        f=self.fixture;before=(f.directory/'session.json').read_bytes()
        for rows in [[],f.status['editorProcesses']*2,[dict(pid=999,startedUtc=f.owner['startedUtc'])],
                     [dict(pid=f.owner['pid'],startedUtc='2026-10-08T12:02:00Z')]]:
            f.status['editorProcesses']=rows
            with self.assertRaisesRegex(ValueError,'sole exact'):self.renew()
            self.assertEqual((f.directory/'session.json').read_bytes(),before)
        self.assertFalse((f.directory/'desktop-renewals').exists())

    def test_actual_copied_executable_path_hash_and_process_identity_are_required(self):
        f=self.fixture
        for key,val in [('pid',999),('executable',p.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe'),
                        ('executableSHA256','0'*64),('startedUtc','2026-10-08T12:02:00Z')]:
            self.metadata.return_value=dict(f.process,**{key:val})
            with self.assertRaisesRegex(ValueError,'executable/process'):self.renew()
        self.assertEqual(f.calls,[]);self.assertFalse((f.directory/'desktop-renewals').exists())

    def test_welcome_personal_project_minimized_and_blocked_windows_fail_closed(self):
        f=self.fixture
        for changes in [dict(title='Welcome'),dict(title='personal - The Witcher 3 REDkit'),dict(enabled=False),dict(minimized=True)]:
            f.status['windows']=[dict(self.window,**changes)]
            with self.assertRaises((ValueError,lifecycle.LifecycleError)):self.renew()
        self.assertFalse((f.directory/'desktop-renewals').exists())

    def test_expiry_during_status_or_concurrent_session_progress_never_overwrites(self):
        f=self.fixture;before=(f.directory/'session.json').read_bytes()
        f.on_status=lambda:setattr(f,'clock',p.utc(self.end))
        with self.assertRaisesRegex(ValueError,'expired'):self.renew()
        self.assertEqual((f.directory/'session.json').read_bytes(),before)
        f.clock=p.utc('2026-10-08T14:30:00Z')
        def change():
            value=dict(self.life.session,state='fixture_load_started')
            (f.directory/'session.json').write_text(json.dumps(value))
        f.on_status=change
        with self.assertRaisesRegex(ValueError,'advanced'):self.renew()
        self.assertEqual(json.loads((f.directory/'session.json').read_text())['state'],'fixture_load_started')
        self.assertFalse((f.directory/'desktop-renewals').exists())

    def test_explicit_consent_later_cutoff_and_single_extension_required(self):
        for opts in [dict(exclusive=False),dict(not_after='2026-10-08T14:00:00Z'),dict(not_after='2026-10-08T15:00:00Z')]:
            with self.assertRaises(ValueError):self.renew(**opts)
        self.renew()
        with self.assertRaises((ValueError,FileExistsError)):self.renew(renewal_id='d'*32,not_after='2026-10-08T17:00:00Z')

    def test_shorter_reconstruction_cannot_bypass_immutable_one_renewal_latch(self):
        f=self.fixture;_,receipt=self.renew()
        shorter=f.load(not_after='2026-10-08T14:59:00Z',desktop_renewal=receipt)
        self.life=shorter
        with self.assertRaisesRegex(FileExistsError,'already attempted'):
            self.renew(renewal_id='d'*32,not_after='2026-10-08T17:00:00Z')
        self.assertEqual(len(list((f.directory/'desktop-renewals').iterdir())),1)

    def test_receipt_tampering_or_missing_immutable_file_cannot_extend_loader(self):
        f=self.fixture;_,receipt=self.renew();f.clock=p.utc('2026-10-08T15:05:00Z')
        for changes in [dict(inputPerformed=True),dict(requireProtectionHeld=False),dict(saveTrialAuthorized=True),
                        dict(notAfterUtc='2026-10-08T19:00:00Z'),dict(process=dict(f.process,pid=999))]:
            with self.assertRaises(ValueError):f.load(not_after=self.end,desktop_renewal=dict(receipt,**changes))
        path=f.directory/'desktop-renewals'/f'{self.id}.json';path.unlink()
        with self.assertRaises(FileNotFoundError):f.load(not_after=self.end,desktop_renewal=receipt)

    def test_publication_callback_cannot_overwrite_newer_pending_state(self):
        f=self.fixture;real=lease.bootstrap.atomic_new
        def publish(path,value):
            real(path,value)
            self.life.session['state']='fixture_load_started';self.life.persist()
        with patch.object(lease.bootstrap,'atomic_new',side_effect=publish):
            with self.assertRaisesRegex(ValueError,'advanced during renewal evidence'):self.renew()
        self.assertEqual(json.loads((f.directory/'session.json').read_text())['state'],'fixture_load_started')
        self.assertEqual(self.life.not_after,p.utc(f.spec['notAfterUtc']))
        self.assertTrue((f.directory/'desktop-renewals'/f'{self.id}.json').exists())

    def test_cutoff_crossing_immutable_publication_cannot_commit_extended_session(self):
        f=self.fixture;before=(f.directory/'session.json').read_bytes();real=lease.bootstrap.atomic_new
        def publish(path,value):
            real(path,value);f.clock=p.utc(self.end)
        with patch.object(lease.bootstrap,'atomic_new',side_effect=publish):
            with self.assertRaisesRegex(ValueError,'expired during evidence'):self.renew()
        self.assertEqual((f.directory/'session.json').read_bytes(),before)
        self.assertEqual(self.life.not_after,p.utc(f.spec['notAfterUtc']))
        self.assertTrue((f.directory/'desktop-renewals'/f'{self.id}.json').exists())

    def test_failed_session_write_retains_unknown_receipt_and_cannot_repeat_same_id(self):
        f=self.fixture
        previous_session=self.life.session;previous_cutoff=self.life.not_after
        def failed_write():
            self.life.session['notAfterUtc']=self.end
            raise OSError('disk failure')
        with patch.object(self.life,'persist',side_effect=failed_write):
            with self.assertRaisesRegex(OSError,'disk failure'):self.renew()
        self.assertIs(self.life.session,previous_session)
        self.assertEqual(self.life.not_after,previous_cutoff)
        f.clock=p.utc('2026-10-08T15:05:00Z')
        with patch.object(lifecycle,'utc_now',return_value=f.clock):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'authorization has expired'):
                self.life.request('key',key='ENTER')
        self.assertTrue((f.directory/'desktop-renewals'/f'{self.id}.json').exists())
        self.assertEqual(json.loads((f.directory/'session.json').read_text()),f.stored)
        calls=len(f.calls)
        with self.assertRaises(FileExistsError):self.renew()
        self.assertEqual(len(f.calls),calls)

    def test_readonly_inspection_unknown_never_publishes_or_retries(self):
        f=self.fixture;self.metadata.side_effect=OSError('transport unknown')
        with self.assertRaisesRegex(OSError,'unknown'):self.renew()
        self.assertEqual(self.metadata.call_count,1);self.assertEqual(f.calls,[])
        self.assertEqual(self.life.session,f.stored);self.assertIsNone(self.life.deadline)


if __name__=='__main__':unittest.main()

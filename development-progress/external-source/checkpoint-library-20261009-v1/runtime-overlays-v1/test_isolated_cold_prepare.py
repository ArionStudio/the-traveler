"""Execute the cold coordinator locally; mock only Windows transport/native IO."""
from contextlib import ExitStack, redirect_stdout
from datetime import timedelta
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import isolated_cold_prepare as c
import isolated_relaunch as r
import isolated_profile as p
import test_isolated_profile as f
from client import SubmissionUncertain


class Runner:
    def __init__(self, case):
        self.case=case;self.calls=[];self.live=False;self.error=None;self.status_patch={};self.on_status=None

    def request(self, action, **args):
        self.calls.append((action,args))
        case=self.case
        if action=='status':
            if self.on_status:self.on_status()
            process=dict(pid=456,startedUtc='2026-10-08T12:01:00Z')
            return dict(ok=True,editorProcesses=[process]if self.live else [],
                windows=[dict(process,hwnd=99,title='Welcome',enabled=True,minimized=False)]if self.live else [],
                **self.status_patch)
        if action=='inspectIsolatedRelaunch':return dict(case.inventory,ok=True)
        if action=='launchIsolatedAgain':
            if self.error:raise self.error
            self.live=True
            spec=c.load_small(case.root/'spec.json')
            return dict(ok=True,id='c'*32,operationId=case.m['operationId'],attemptId=spec['attemptId'],
                relaunchSpecSHA256=p.sha(r.raw_bytes(spec)),launchedPid=456,startedUtc='2026-10-08T12:01:00Z',
                executable=spec['executable'],profileInventoryVerified=True,criticalRuntimeVerified=True,
                configInventoryVerified=True,projectProbeVerified=True,launchReservationCreated=True,
                welcomeOnly=True,gameplayAuthorized=False,saveTrialAuthorized=False)
        if action=='inspectIsolatedRelaunchCurrent':
            owner=c.load_small(case.root/'launched.json');spec=c.load_small(case.root/'spec.json')
            return dict(case.inventory,ok=True,attemptId=spec['attemptId'],
                relaunchSpecSHA256=p.sha(r.raw_bytes(spec)),process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')},
                criticalRuntimeVerified=True,configInventoryVerified=True,projectProbeVerified=True)
        raise AssertionError('Unexpected action '+action)


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'attempt';self.now=f.NOW+timedelta(minutes=2)
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        for obj,name in [(c,'now_utc'),(c.initial,'fresh_time'),(r,'now_utc'),(c.lifecycle,'utc_now')]:
            self.stack.enter_context(patch.object(obj,name,side_effect=lambda:self.now))
        self.m=p.validated_manifest(f.fixture());self.proof=f.proof(f.fixture())
        old=f.observed(self.m)
        self.session=dict(state='closed',project=p.PROJECT,pid=old['pid'],startedUtc=old['startedUtc'],
            isolatedExecutable=old['executable'],isolatedExecutableSHA256=old['executableSHA256'],
            isolatedOperationId=self.m['operationId'],isolatedManifestSHA256=p.fingerprint(self.m),isolatedSaveRoot=self.m['saveRoot'])
        self.close=dict(state='closed',cleanCloseVerified=True)
        self.inventory=dict(operationId=self.m['operationId'],profileRoot=self.m['profileRoot'],complete=True,
            ancestorsVerified=True,editorAbsent=True,observedAtUtc=self.now.isoformat(),directories=['gamesaves'],
            files=[dict(path='gamesaves/explicit.sav',sha256=p.sha(b'save'),bytes=4,regular=True,reparsePoint=False)])
        self.overlay=dict(overlays=[],projectProbe=dict(path=r.PROBE,present=False),editorAbsent=True)
        self.baseline=dict(sha256='a'*64,path='/tmp/explicit-snapshot.json',actualCachedBytesVerified=True)
        self.expected={'manual.sav':p.sha(b'save')}
        self.personal=dict(schemaVersion=1,source=c.save_snapshot.SOURCE,files=[dict(name='manual.sav',sha256=p.sha(b'save'),bytes=4,mtimeTicks=1)])
        self.runner=Runner(self)
        self.snapshot_mock=self.stack.enter_context(patch.object(c.initial,'personal_snapshot_expected',return_value=(self.expected,self.baseline)))
        self.inspect=self.stack.enter_context(patch.object(c.persistence,'inspect_saves',side_effect=lambda *_:self.personal))
        self.stage=self.stack.enter_context(patch.object(c.initial,'stage_directory'))
        self.upload=self.stack.enter_context(patch.object(c.initial,'upload_new'))
        self.read=self.stack.enter_context(patch.object(c.persistence,'read_json',side_effect=self.native_read))
        self.raw=f.native_log(self.m).encode()
        self.logread=self.stack.enter_context(patch.object(c.persistence,'native_log_snapshot',return_value=(self.raw,dict(rawSHA256=p.sha(self.raw)))))
        self.attached=[]
        self.live_lifecycle=object()
        self.real_attach=r.attach_relaunched
        self.attach=self.stack.enter_context(patch.object(r,'attach_relaunched',side_effect=self.attach_call))
        self.loader=self.stack.enter_context(patch.object(c.bridge,'open_project_and_load',return_value=dict(state='fixture_loaded')))

    def native_read(self,life,script):
        if '$rows=@()'in script:return self.overlay
        owner=c.load_small(self.root/'launched.json')
        return dict(process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')},
            log=dict(path=self.m['runtimeRoot']+'/bin/editor.log',bytes=len(self.raw),modifiedUtc=self.now.isoformat()))

    def attach_call(self,*args,**kwargs):
        self.attached.append((args,kwargs));Path(args[1]).mkdir()
        c.bootstrap.atomic_new(Path(args[1])/'session.json',{'state':'launched'})
        return self.live_lifecycle

    def launch(self,**args):
        values=dict(attempt_id='b'*32,exclusive=True,cutoff='2026-10-08T15:00:00Z');values.update(args)
        return c.launch_attempt(self.runner,self.root,self.m,self.proof,self.session,self.close,Path('/tmp/snapshot'),**values)

    def observe(self,**args):
        values=dict(exclusive=True,cutoff='2026-10-08T15:00:00Z',observation_id='d'*32);values.update(args)
        return c.observe_and_load(self.runner,self.root,self.m,Path('/tmp/snapshot'),**values)

    def absence_setup(self):
        self.session = dict(self.session, state='project_open', fixture=self.m['fixturePath'],
            isolatedProofSHA256='1'*64, isolatedRelaunchSpecSHA256='2'*64,
            isolatedRelaunchAttemptId='e'*32, isolatedSaveTrialAuthorized=False, isolatedRequireProtectionHeld=True)
        self.stack.enter_context(patch.object(c.lifecycle,'FIXTURE',self.m['fixturePath']))
        old = f.observed(self.m)
        attachment = dict(schemaVersion=2, owner=dict(old, operationId=self.m['operationId'],
            manifestSHA256=p.fingerprint(self.m), relaunchAttemptId='e'*32),
            createdUtc=self.now.isoformat(), manifestSHA256=p.fingerprint(self.m),
            proofSHA256='1'*64, relaunchSpecSHA256='2'*64, profileReceiptSHA256='3'*64,
            initialProofSHA256=r.digest(self.proof), saveTrialAuthorized=False, requireProtectionHeld=True,
            settingsEvidencePolicy='initial_native_paths_plus_exact_current_title_and_profile_ancestry')
        self.absence = r.absent_evidence(self.m, self.session, dict(ok=True,editorProcesses=[]),
            attachment=attachment, observed_at=self.now)

    def absence_launch(self, **args):
        values=dict(attempt_id='b'*32,exclusive=True,cutoff='2026-10-08T15:00:00Z',absence_evidence=self.absence)
        values.update(args)
        return c.launch_attempt(self.runner,self.root,self.m,self.proof,self.session,None,Path('/tmp/snapshot'),**values)

    def test_observed_absence_real_builder_spec_preserves_unknown_cause(self):
        self.absence_setup();before=r.digest(self.session);self.absence_launch()
        spec=c.load_small(self.root/'spec.json')
        self.assertEqual(spec['priorTermination'],'observed_absent')
        self.assertEqual(spec['previousSession'],self.session)
        self.assertEqual(spec['observedAbsent'],self.absence)
        self.assertEqual(spec['observedAbsentSHA256'],r.digest(self.absence))
        self.assertEqual(spec['observedAbsent']['cause'],'unverified')
        self.assertFalse(spec['observedAbsent']['nativeCrashVerified'])
        self.assertFalse(spec['observedAbsent']['cleanCloseVerified'])
        for key in ('normalClose','closedSession','nativeCrash'):
            self.assertNotIn(key,spec)
        self.assertEqual(c.load_small(self.root/'observed-absence.json'),self.absence)
        self.assertEqual(r.digest(self.session),before)
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)
        self.assertEqual(self.inspect.call_count,2)

    def test_absence_cycle_forwards_exact_gate_and_returns_live_schema2(self):
        self.absence_setup();gate=lambda life:None
        result,life=c.run_cycle(self.runner,self.root,self.m,self.proof,self.session,None,Path('/tmp/snapshot'),
            attempt_id='b'*32,exclusive=True,cutoff='2026-10-08T15:00:00Z',observation_id='d'*32,
            absence_evidence=self.absence,before_fixture_load=gate)
        self.assertIs(life,self.live_lifecycle)
        self.assertIs(self.loader.call_args.kwargs['before_fixture_load'],gate)
        self.assertFalse(result['saveTrialAuthorized'])
        self.assertEqual(self.session['state'],'project_open')

    def test_absence_tamper_expiry_and_mixed_receipts_fail_before_io(self):
        self.absence_setup()
        original=dict(self.absence)
        for change in ({'cause':'gpu_crash'},{'cleanCloseVerified':True},{'attachmentSHA256':'f'*64}):
            self.absence={**original,**change}
            with self.assertRaises(ValueError):self.absence_launch()
            self.assertFalse(self.root.exists());self.assertFalse(self.runner.calls)
        self.absence=original
        self.crash_setup()
        with self.assertRaises(ValueError):self.absence_launch(crash_evidence=self.crash)
        self.assertFalse(self.runner.calls)
        self.absence_setup();self.now+=timedelta(seconds=121)
        with self.assertRaises(ValueError):self.absence_launch()
        self.assertFalse(self.runner.calls)

    def test_absence_live_editor_blocks_before_inventory_and_launch(self):
        self.absence_setup();self.runner.live=True
        with self.assertRaises(ValueError):self.absence_launch()
        self.assertEqual([action for action,_ in self.runner.calls],['status'])
        self.upload.assert_not_called();self.inspect.assert_not_called()

    def test_absence_uncertain_launch_is_not_replayed(self):
        self.absence_setup();self.runner.error=SubmissionUncertain('c'*32)
        with self.assertRaises(SubmissionUncertain):self.absence_launch()
        with self.assertRaises(FileExistsError):self.absence_launch()
        self.assertEqual([action for action,_ in self.runner.calls].count('launchIsolatedAgain'),1)

    def crash_setup(self):
        self.session=dict(self.session,state='fixture_loaded',fixture=self.m['fixturePath'])
        self.stack.enter_context(patch.object(c.lifecycle,'FIXTURE',self.m['fixturePath']))
        event=str(int((self.now.timestamp()+11644473600)*10000000))
        text='\r\n'.join(['EventType=APPCRASH','EventTime='+event,
            'AppSessionGuid=0000007b-0001-0058-8fe0-5c393557dd01',
            'AppPath='+self.m['executable'].replace('/','\\'),
            'ReportIdentifier=7942477d-0e2a-4eff-a49a-e3eb2a4110eb',
            'Sig[20].Name=Exception Code','Sig[20].Value=c0000005',
            'Sig[21].Name=Exception Offset','Sig[21].Value=00000000041831cd'])
        self.crash=r.crash_evidence(self.m,self.session,{'ok':True,'editorProcesses':[]},
            wer_path=r.WER_ROOT+'AppCrash_editor.exe_fixture/Report.wer',
            wer_bytes=b'\xff\xfe'+text.encode('utf-16-le'),observed_at=self.now)

    def crash_launch(self):
        return c.launch_attempt(self.runner,self.root,self.m,self.proof,self.session,None,Path('/tmp/snapshot'),
            attempt_id='b'*32,exclusive=True,cutoff='2026-10-08T15:00:00Z',crash_evidence=self.crash)

    def test_actual_crash_builder_and_spec_preserve_original_session_not_normal_close(self):
        self.crash_setup();before=r.digest(self.session);self.crash_launch()
        spec=c.load_small(self.root/'spec.json')
        self.assertEqual(spec['priorTermination'],'native_crash')
        self.assertEqual(spec['previousSession'],self.session)
        self.assertEqual(spec['nativeCrashSHA256'],r.digest(self.crash))
        self.assertEqual(spec['nativeCrash'],self.crash)
        self.assertNotIn('normalClose',spec);self.assertNotIn('closedSession',spec)
        self.assertFalse((self.root/'normal-close.json').exists())
        self.assertEqual(c.load_small(self.root/'native-crash.json'),self.crash)
        self.assertEqual(r.digest(self.session),before)
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)

    def test_crash_cycle_returns_verified_attached_schema2_life_without_fake_close(self):
        self.crash_setup()
        result,life=c.run_cycle(self.runner,self.root,self.m,self.proof,self.session,None,Path('/tmp/snapshot'),
            attempt_id='b'*32,exclusive=True,cutoff='2026-10-08T15:00:00Z',observation_id='d'*32,crash_evidence=self.crash)
        self.assertIs(life,self.live_lifecycle);self.assertFalse(result['saveTrialAuthorized'])
        self.assertEqual(self.session['state'],'fixture_loaded')
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)

    def test_crash_and_normal_close_cannot_be_mixed_before_remote(self):
        self.crash_setup()
        with self.assertRaises(ValueError):self.launch(crash_evidence=self.crash)
        self.assertEqual(self.runner.calls,[]);self.assertFalse(self.root.exists())

    def test_crash_receipt_tamper_or_expiry_cannot_stage_or_launch(self):
        self.crash_setup();self.crash['cleanCloseVerified']=True
        with self.assertRaises(ValueError):self.crash_launch()
        self.assertEqual(self.runner.calls,[])
        self.crash['cleanCloseVerified']=False;self.now+=timedelta(seconds=121)
        with self.assertRaises(ValueError):self.crash_launch()
        self.assertEqual(self.runner.calls,[]);self.assertFalse(self.root.exists())

    def test_owned_rt_backup_is_inventoried_without_widening_scope(self):
        self.inventory['files'].append(dict(path='editoruser.settings.before-rt-experiment-20261008',
            sha256=p.sha(b'backup'),bytes=6,regular=True,reparsePoint=False))
        self.launch()
        rows=c.load_small(self.root/'spec.json')['profileFiles']
        self.assertTrue(any(row['path']=='editoruser.settings.before-rt-experiment-20261008'for row in rows))

    def test_real_launch_spec_renews_old_cutoff_and_preserves_immutable_manifest(self):
        result=self.launch();spec=c.load_small(self.root/'spec.json')
        self.assertEqual(spec['notAfterUtc'],'2026-10-08T15:00:00Z')
        self.assertEqual(self.m['notAfterUtc'],'2026-10-08T14:00:00Z')
        self.assertEqual(spec['previousProcess']['pid'],123)
        self.assertFalse(result['saveTrialAuthorized']);self.assertFalse(result['visualReviewed'])
        self.assertEqual(self.inspect.call_count,2)
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)
        self.stage.assert_called_once();self.upload.assert_called_once()

    def test_existing_local_attempt_never_repeats_transport_or_launch(self):
        self.launch();n=len(self.runner.calls)
        with self.assertRaises(FileExistsError):self.launch()
        self.assertEqual(len(self.runner.calls),n)

    def test_missing_cached_snapshot_fails_before_remote_call(self):
        self.snapshot_mock.side_effect=ValueError('cache hash changed')
        with self.assertRaises(ValueError):self.launch()
        self.assertEqual(self.runner.calls,[]);self.assertFalse(self.root.exists())

    def test_any_editor_blocks_profile_reads_and_launch(self):
        self.runner.live=True
        with self.assertRaises(ValueError):self.launch()
        self.inspect.assert_not_called();self.stage.assert_not_called()
        self.assertEqual([a for a,_ in self.runner.calls],['status'])

    def test_foreign_personal_save_before_launch_cannot_stage(self):
        self.personal['files'][0]['sha256']='b'*64
        with self.assertRaises(ValueError):self.launch()
        self.stage.assert_not_called()
        self.assertTrue(list(self.root.glob('failure-*.json')))

    def test_second_personal_check_after_inventory_fails_closed(self):
        good=self.personal;bad=dict(good,files=[])
        self.inspect.side_effect=[good,bad]
        with self.assertRaises(c.lifecycle.LifecycleError):self.launch()
        self.stage.assert_not_called()

    def test_wrong_closed_pid_or_unfinished_close_cannot_stage(self):
        self.session['isolatedOperationId']='f'*32
        with self.assertRaises(ValueError):self.launch()
        self.stage.assert_not_called()

    def test_bad_overlay_singleton_and_stale_profile_fail_real_spec_validation(self):
        self.overlay['overlays']=[dict(path=r.OVERLAYS[0],bytes=1,sha256=p.sha(b'x'),regular=True,reparsePoint=False)]
        with self.assertRaises(ValueError):self.launch()
        self.stage.assert_not_called()

    def test_stale_inventory_fails_after_personal_check_without_launch(self):
        self.inventory['observedAtUtc']='2026-10-08T11:59:00Z'
        with self.assertRaises(ValueError):self.launch()
        self.stage.assert_not_called()

    def test_remote_upload_uncertainty_reserves_attempt_without_launch(self):
        self.upload.side_effect=OSError('unknown rename')
        with self.assertRaises(OSError):self.launch()
        self.assertTrue((self.root/'spec-upload-attempt.json').exists())
        self.assertNotIn('launchIsolatedAgain',[a for a,_ in self.runner.calls])
        with self.assertRaises(FileExistsError):self.launch()

    def test_unknown_launch_cannot_be_observed_or_replayed(self):
        self.runner.error=SubmissionUncertain('e'*32)
        with self.assertRaises(SubmissionUncertain):self.launch()
        with self.assertRaises(ValueError):self.observe()
        with self.assertRaises(FileExistsError):self.launch()
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)

    def test_actual_observer_schema2_reaches_loader_without_launch_replay(self):
        self.launch();self.runner.calls=[]
        result=self.observe();proof=c.load_small(self.root/'observations'/('d'*32)/'proof.json')
        self.assertEqual(proof['schemaVersion'],2);self.assertTrue(proof['nativePathsVerified'])
        self.assertFalse(proof['freshNativeSettingsReadVerified']);self.assertFalse(result['saveTrialAuthorized'])
        self.assertFalse(result['automaticSessionBeginPerformed']);self.assertFalse(result['visualReviewed'])
        self.assertEqual(result['phase'],'fixture_loaded_visual_pending')
        self.assertNotIn('launchIsolatedAgain',[a for a,_ in self.runner.calls])
        self.assertEqual(self.inspect.call_count,4);self.attach.assert_called_once();self.loader.assert_called_once()

    def test_returned_live_lifecycle_is_exact_verified_attachment(self):
        self.launch()
        result,life=self.observe(return_lifecycle=True)
        self.assertIs(life,self.live_lifecycle)
        self.assertIs(self.loader.call_args.args[0],life)
        self.assertFalse(result['saveTrialAuthorized'])

    def test_observe_and_cycle_forward_exact_before_fixture_gate(self):
        gate=lambda life:None
        self.launch();self.observe(before_fixture_load=gate)
        self.assertIs(self.loader.call_args.kwargs['before_fixture_load'],gate)
        self.assertIs(self.loader.call_args.args[0],self.live_lifecycle)

    def test_cycle_forwarding_preserves_gate_rejection_without_replaying_launch(self):
        gate=lambda life:None
        self.loader.side_effect=ValueError('graphics reset')
        with self.assertRaisesRegex(ValueError,'graphics reset'):
            c.run_cycle(self.runner,self.root,self.m,self.proof,self.session,self.close,Path('/tmp/snapshot'),
                attempt_id='b'*32,exclusive=True,cutoff='2026-10-08T15:00:00Z',observation_id='d'*32,
                before_fixture_load=gate)
        self.assertIs(self.loader.call_args.kwargs['before_fixture_load'],gate)
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)
        self.assertTrue((self.root/'lifecycle').exists())

    def test_persistent_cycle_returns_same_lifecycle_with_only_one_launch(self):
        result,life=c.run_cycle(self.runner,self.root,self.m,self.proof,self.session,self.close,Path('/tmp/snapshot'),
            attempt_id='b'*32,exclusive=True,cutoff='2026-10-08T15:00:00Z',observation_id='d'*32)
        self.assertIs(life,self.live_lifecycle)
        self.assertEqual(result['phase'],'fixture_loaded_visual_pending')
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)

    def test_observation_cannot_extend_recorded_cutoff(self):
        self.launch();n=len(self.runner.calls)
        with self.assertRaises(ValueError):self.observe(cutoff='2026-10-08T16:00:00Z')
        self.assertEqual(len(self.runner.calls),n)

    def test_observation_must_use_exact_backed_personal_baseline(self):
        self.launch();self.baseline=dict(self.baseline,sha256='f'*64)
        self.snapshot_mock.return_value=(self.expected,self.baseline)
        with self.assertRaises(ValueError):self.observe()
        self.loader.assert_not_called()

    def test_confirmed_launch_owner_file_cannot_change_pid(self):
        self.launch();owner=c.load_small(self.root/'launched.json');owner['pid']=999
        (self.root/'launched.json').write_text(json.dumps(owner))
        with self.assertRaises(ValueError):self.observe()
        self.logread.assert_not_called()

    def test_process_exit_never_loads_or_launches_again(self):
        self.launch();self.runner.live=False
        with self.assertRaises(ValueError):self.observe()
        self.loader.assert_not_called()
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)

    def test_personal_change_after_raw_log_transfer_blocks_attach(self):
        self.launch();self.inspect.side_effect=[self.personal,dict(self.personal,files=[])]
        with self.assertRaises(c.lifecycle.LifecycleError):self.observe()
        self.attach.assert_not_called();self.loader.assert_not_called()

    def test_wrong_fresh_native_save_root_blocks_attach(self):
        self.launch();bad=self.raw.replace(self.m['saveRoot'].encode(),b'C:/Users/user/Documents/The Witcher 3/gamesaves')
        self.logread.return_value=(bad,{})
        with self.assertRaises(ValueError):self.observe()
        self.attach.assert_not_called()

    def test_existing_attachment_forbids_reseeding_even_failed_load(self):
        self.launch();self.loader.side_effect=RuntimeError('foreign foreground')
        with self.assertRaises(RuntimeError):self.observe()
        n=len(self.runner.calls)
        with self.assertRaises(FileExistsError):self.observe(observation_id='e'*32)
        self.assertEqual(len(self.runner.calls),n)
        self.assertEqual(self.loader.call_count,1)

    def test_actual_attachment_late_status_crossing_cutoff_never_seeds_session(self):
        self.launch()
        def late_attach(*args,**kwargs):
            self.assertNotIn('now',kwargs)
            self.runner.on_status=lambda:setattr(self,'now',f.NOW+timedelta(hours=4))
            return self.real_attach(*args,**kwargs)
        self.attach.side_effect=late_attach
        with patch.object(c.lifecycle,'FIXTURE',self.m['fixturePath']):
            with self.assertRaises(ValueError):self.observe()
        self.assertFalse((self.root/'lifecycle'/'session.json').exists())
        self.loader.assert_not_called()

    def test_readonly_observation_can_restart_in_new_id_without_launch_replay(self):
        self.launch();self.logread.side_effect=OSError('read transfer failed')
        with self.assertRaises(OSError):self.observe()
        self.logread.side_effect=None
        self.observe(observation_id='e'*32)
        self.assertEqual([a for a,_ in self.runner.calls].count('launchIsolatedAgain'),1)

    def test_fixed_overlay_script_has_only_read_apis_and_exact_scopes(self):
        text=c.observe_overlay_script(self.m)
        for token in ('Start-Process','Remove-Item','Set-Content','Copy-Item','SaveGame','LoadGame'):
            self.assertNotIn(token,text)
        self.assertIn('$ProgressPreference=',text)
        self.assertIn(r.PROBE,text)
        for path in r.ALL_OVERLAYS:self.assertIn(self.m['runtimeRoot']+'/'+path,text)
        self.assertEqual(text.count('$rows+=ReadFile '),4)

    def test_cli_rejects_expired_or_no_exclusive_before_transport(self):
        args=['launch','--copy-directory',self.temp.name,'--directory',str(self.root),'--personal-snapshot','/tmp/snap','--not-after','2026-10-08T11:00:00Z']
        with patch.object(c.client,'DesktopRunner')as transport:
            with self.assertRaises(ValueError):c.main(args)
            transport.assert_not_called()

    def test_cli_absence_evidence_is_loaded_and_forwarded_explicitly(self):
        self.absence_setup()
        files={name:Path(self.temp.name)/(name+'.json') for name in ('initial','session','absence')}
        for name,value in [('initial',self.proof),('session',self.session),('absence',self.absence)]:
            files[name].write_text(json.dumps(value))
        argv=['launch','--copy-directory',self.temp.name,'--directory',str(self.root),
            '--personal-snapshot','/tmp/snap','--initial-proof',str(files['initial']),
            '--previous-session',str(files['session']),'--absence-evidence',str(files['absence']),
            '--attempt-id','b'*32,'--not-after','2026-10-08T15:00:00Z','--exclusive-desktop']
        with patch.object(c.initial,'adopted_manifest',return_value=self.m),patch.object(c.client,'DesktopRunner')as transport,patch.object(c,'launch_attempt',return_value={'phase':'test'})as launch,redirect_stdout(io.StringIO()):
            c.main(argv)
            self.assertEqual(launch.call_args.kwargs['absence_evidence'],self.absence)
            self.assertIsNone(launch.call_args.args[5])
            with self.assertRaises(SystemExit):c.main(argv+['--close-result',str(files['absence'])])
            self.assertEqual(transport.call_count,1)

    def test_cli_observe_reuses_loaded_manifest_context_and_exact_arguments(self):
        self.launch()
        with patch.object(c.initial,'adopted_manifest',return_value=self.m),patch.object(c.client,'DesktopRunner')as transport,patch.object(c,'observe_and_load',return_value={'phase':'test'})as observe,redirect_stdout(io.StringIO()):
            transport.return_value.__enter__.return_value=self.runner
            c.main(['observe-and-load','--copy-directory',self.temp.name,'--directory',str(self.root),
                '--personal-snapshot','/tmp/snap','--not-after','2026-10-08T15:00:00Z','--exclusive-desktop'])
            self.assertIs(observe.call_args.args[2],self.m)
            self.assertTrue(observe.call_args.kwargs['exclusive'])


if __name__=='__main__':unittest.main()

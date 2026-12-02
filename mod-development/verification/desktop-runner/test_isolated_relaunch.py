"""Local relaunch protocol/state checks. Never start a Windows process here."""
from datetime import timedelta
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import isolated_relaunch as r
import isolated_profile as p
import test_isolated_profile as f
from client import SubmissionUncertain


class Runner:
    def __init__(self,spec):self.calls=[];self.failure=None;self.spec=spec
    def request(self,action,**data):
        self.calls.append((action,data))
        if self.failure:raise self.failure
        return dict(id='c'*32,ok=True,operationId=self.spec['operationId'],attemptId=self.spec['attemptId'],
            relaunchSpecSHA256=p.sha(r.raw_bytes(self.spec)),launchedPid=456,startedUtc='2026-10-08T12:01:00Z',
            executable=self.spec['executable'],profileInventoryVerified=True,criticalRuntimeVerified=True,
            configInventoryVerified=True,projectProbeVerified=True,launchReservationCreated=True,
            welcomeOnly=True,gameplayAuthorized=False,saveTrialAuthorized=False)


class RelaunchTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.m=f.fixture();self.initial=f.proof(self.m)
        old=f.observed(self.m)
        self.session=dict(state='closed',project=p.PROJECT,pid=old['pid'],startedUtc=old['startedUtc'],
            isolatedExecutable=old['executable'],isolatedExecutableSHA256=old['executableSHA256'],
            isolatedOperationId=self.m['operationId'],isolatedManifestSHA256=p.fingerprint(self.m),isolatedSaveRoot=self.m['saveRoot'])
        self.close=r.close_evidence(self.m,self.session,dict(state='closed',cleanCloseVerified=True),
            dict(ok=True,editorProcesses=[]),observed_at=f.NOW)
        self.inventory=dict(operationId=self.m['operationId'],profileRoot=self.m['profileRoot'],complete=True,
            ancestorsVerified=True,editorAbsent=True,observedAtUtc=f.NOW.isoformat(),directories=['gamesaves'],
            files=[self.row('gamesaves/explicit.sav',b'save'),self.row('editoruser.settings')])
        self.probe=dict(path=r.PROBE,present=False)
        self.overlays=[self.row(name)for name in r.OVERLAYS]
        self.spec=self.prepare()

    def row(self,name,data=b'x'):return dict(path=name,sha256=p.sha(data),bytes=len(data),regular=True,reparsePoint=False)
    def prepare(self,**patch):
        args=dict(overlays=self.overlays,project_probe=self.probe,attempt_id='b'*32,exclusive=True,
                  not_after='2026-10-08T15:00:00Z',now=f.NOW);args.update(patch)
        return r.prepare_spec(self.m,self.initial,self.session,self.close,self.inventory,**args)

    def test_prepare_preserves_copy_provenance_and_explicit_renewed_launch_deadline(self):
        s=self.spec;self.assertEqual(s['operationId'],'a'*32);self.assertEqual(s['attemptId'],'b'*32)
        self.assertEqual(s['notAfterUtc'],'2026-10-08T15:00:00Z');self.assertEqual(self.m['notAfterUtc'],'2026-10-08T14:00:00Z')
        self.assertFalse(s['wholeRuntimeUnchangedVerified']);self.assertFalse(s['freshNativeSettingsReadVerified']);self.assertFalse(s['saveTrialAuthorized'])
        self.assertEqual(s['profileFiles'],r.file_rows(self.inventory['files']))

    def test_existing_profile_allowed_only_exact_manifest_and_initial_native_proof(self):
        for key in ['settingsPathsVerified','nativePathsVerified','personalIntegrityVerified']:
            old=self.initial;self.initial={**old,key:False}
            with self.assertRaises(ValueError):self.prepare()
            self.initial=old
        old=self.session;self.session={**old,'isolatedSaveRoot':'C:/Users/user/Documents/The Witcher 3/gamesaves'}
        with self.assertRaises(ValueError):self.prepare()

    def test_wrong_close_process_or_force_or_unfinished_close_rejected(self):
        for patch in [dict(previousProcess={**self.close['previousProcess'],'pid':999}),dict(cleanCloseVerified=False),
                      dict(forcedTermination=True),dict(state='game_closed'),dict(editorAbsentObserved=False)]:
            old=self.close;self.close={**old,**patch}
            with self.assertRaises(ValueError):self.prepare()
            self.close=old

    def test_unbound_generic_normalclose_receipt_cannot_belong_to_any_pid(self):
        self.close=dict(state='closed',cleanCloseVerified=True)
        with self.assertRaises(ValueError):self.prepare()

    def test_close_evidence_requires_actual_absent_editor_observation(self):
        with self.assertRaises(ValueError):r.close_evidence(self.m,self.session,dict(state='closed',cleanCloseVerified=True),
            dict(ok=True,editorProcesses=[{'pid':123}]),observed_at=f.NOW)

    def test_profile_observation_freshness_complete_ancestry_and_scope_checked(self):
        for patch in [dict(observedAtUtc='2026-10-08T11:57:00Z'),dict(observedAtUtc='2026-10-08T12:00:01Z'),
                      dict(complete=False),dict(ancestorsVerified=False),dict(editorAbsent=False),dict(profileRoot='C:/elsewhere')]:
            old=self.inventory;self.inventory={**old,**patch}
            with self.assertRaises(ValueError):self.prepare()
            self.inventory=old

    def test_profile_pair_casefold_traversal_reparse_and_bytes_bounds(self):
        for rows in [[self.row('../personal.sav')],[self.row('gamesaves/x'),self.row('GAMESAVES/X')],
                     [{**self.row('x'),'reparsePoint':True}],[{**self.row('x'),'bytes':True}],
                     [{**self.row('x'),'bytes':256*1024**2+1}]]:
            with self.assertRaises(ValueError):r.file_rows(rows)
        with self.assertRaises(ValueError):r.file_rows([self.row('x')]*4097)

    def test_directory_parents_complete_and_file_directory_collisions_rejected(self):
        for dirs in [[],['gamesaves','GAMESAVES'],['gamesaves','gamesaves/explicit.sav']]:
            with self.assertRaises(ValueError):r.directories(dirs,self.inventory['files'])

    def test_only_explicit_shared_config_pair_overlays_allowed(self):
        for rows in [[self.row('bin/gameconf.cfg')],self.overlays[:1],[self.row('bin/config/base/foreign.ini'),self.overlays[1]]]:
            with self.assertRaises(ValueError):self.prepare(overlays=rows)
        self.assertEqual(self.prepare(overlays=[])['runtimeOverlays'],[])
        self.assertEqual(len(self.spec['configFiles']),3)

    def test_project_probe_is_separate_fixed_scope_and_hash(self):
        s=self.prepare(project_probe=dict(path=r.PROBE,present=True,sha256=p.sha(b'probe'),bytes=5))
        self.assertNotIn('traveler_isolated_persistence',json.dumps(s['configFiles']))
        for probe in [dict(path=r.PROBE.replace('traveler_automation','personal'),present=True),dict(path=r.PROBE,present='false'),
                      dict(path=r.PROBE,present=True,sha256=p.sha(b''),bytes=0)]:
            with self.assertRaises(ValueError):self.prepare(project_probe=probe)

    def test_artifact_prepare_pins_exact_raw_bytes_and_cannot_overwrite(self):
        args=(self.m,self.initial,self.session,self.close,self.inventory)
        kwargs=dict(overlays=self.overlays,project_probe=self.probe,attempt_id='b'*32,exclusive=True,not_after=self.spec['notAfterUtc'],now=f.NOW)
        result=r.prepare(self.temp.name,*args,**kwargs)
        self.assertEqual(result['specSHA256'],p.sha((Path(self.temp.name)/'spec.json').read_bytes()))
        with self.assertRaises(FileExistsError):r.prepare(self.temp.name,*args,**kwargs)

    def test_one_shot_launch_new_pid_and_unknown_no_replay(self):
        runner=Runner(self.spec);control=r.ColdRelaunch(runner,self.temp.name)
        owner=control.launch(self.spec,now=f.NOW);self.assertEqual(owner['pid'],456);self.assertFalse(owner['gameplayAuthorized'])
        with self.assertRaises(FileExistsError):control.launch(self.spec,now=f.NOW)
        self.assertEqual(len(runner.calls),1)
        self.assertEqual(runner.calls[0][0],'launchIsolatedAgain')

    def test_transport_unknown_retains_id_and_does_not_repeat_launch(self):
        runner=Runner(self.spec);runner.failure=SubmissionUncertain('d'*32);control=r.ColdRelaunch(runner,self.temp.name)
        with self.assertRaises(SubmissionUncertain):control.launch(self.spec,now=f.NOW)
        self.assertEqual(json.loads((Path(self.temp.name)/'launch-unknown.json').read_text())['requestId'],'d'*32)
        with self.assertRaises(FileExistsError):control.launch(self.spec,now=f.NOW)
        self.assertEqual(len(runner.calls),1)

    def test_wrong_native_receipt_or_old_process_cannot_be_accepted(self):
        reply=Runner(self.spec).request('fixture')
        for patch in [dict(profileInventoryVerified=False),dict(configInventoryVerified=False),dict(executable=p.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe'),
                      dict(attemptId='d'*32),dict(gameplayAuthorized=True),dict(saveTrialAuthorized=True),dict(relaunchSpecSHA256='f'*64),
                      dict(launchedPid=self.session['pid'],startedUtc=self.session['startedUtc'])]:
            with self.assertRaises(ValueError):r.accept_response(self.spec,{**reply,**patch})

    def fresh(self,text=None):
        owner=r.accept_response(self.spec,Runner(self.spec).request('fixture'));now=f.NOW+timedelta(minutes=2)
        process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')}
        text=f.native_log(self.m)if text is None else text
        log=dict(path=self.m['runtimeRoot']+'/bin/editor.log',pid=owner['pid'],startedUtc=owner['startedUtc'],
                 sha256=p.sha(text.encode()),readAfterLaunch=True,modifiedUtc=now.isoformat())
        observation=dict(self.inventory,process=process,observedAtUtc=now.isoformat(),attemptId=self.spec['attemptId'],relaunchSpecSHA256=p.sha(r.raw_bytes(self.spec)),criticalRuntimeVerified=True,configInventoryVerified=True,projectProbeVerified=True)
        proof=r.observe_relaunch(self.m,self.spec,owner,native_log=text,log_observation=log,profile_observation=observation,observed_at=now,welcome_only=True)
        return owner,process,now,proof

    def test_new_process_root_base_save_required_settings_silence_honest(self):
        text='\n'.join(f.native_log(self.m).splitlines()[:4])
        owner,process,now,proof=self.fresh(text)
        self.assertEqual(proof['settingsReadObservations']['profile.settings'],'fresh_read_unobserved')
        self.assertFalse(proof['freshNativeSettingsReadVerified']);self.assertTrue(proof['initialSettingsNativePathsVerified'])
        allowed=r.authorize_relaunch_play(self.m,self.spec,proof,process=process,now=now)
        self.assertTrue(allowed['gameplayAuthorized']);self.assertFalse(allowed['saveTrialAuthorized'])

    def test_welcome_memory_command_accepts_exact_owned_editor_before_engine_marker(self):
        text='\n'.join(f.native_log(self.m).splitlines()[1:])
        text+='\n[Memory] Memory: \t\tCMD: "'+self.m['executable']+'" -forceshadercacheusage\n'
        _,_,_,proof=self.fresh(text)
        self.assertTrue(proof['nativePathsVerified'])

    def test_welcome_memory_command_rejects_foreign_editor_wcc_and_flags(self):
        paths=[p.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe',self.m['executable'].replace('editor.exe','wcc_lite.exe')]
        base='\n'.join(f.native_log(self.m).splitlines()[1:])
        for command in ['"'+path+'" -forceshadercacheusage' for path in paths]+['"'+self.m['executable']+'" -foreign']:
            with self.subTest(command=command),self.assertRaises(ValueError):
                self.fresh(base+'\n[Memory] Memory: CMD: '+command)

    def test_conflicting_engine_marker_rejected_even_with_valid_memory_command(self):
        text=f.native_log(self.m).replace('-forceshadercacheusage','-foreign')
        text+='\n[Memory] Memory: CMD: "'+self.m['executable']+'" -forceshadercacheusage'
        with self.assertRaises(ValueError):self.fresh(text)

    def test_slow_welcome_observation_cannot_extend_attachment_deadline(self):
        owner,process,now,proof=self.fresh()
        observation=dict(self.inventory,process=process,observedAtUtc=now.isoformat(),
            attemptId=self.spec['attemptId'],relaunchSpecSHA256=p.sha(r.raw_bytes(self.spec)),
            criticalRuntimeVerified=True,configInventoryVerified=True,projectProbeVerified=True)
        runner=Runner(self.spec)
        cutoff=now+timedelta(seconds=5)
        with patch('lifecycle.FIXTURE',self.m['fixturePath']),\
             patch.object(r.launch,'observe_welcome',return_value={'welcomeObserved':True}),\
             patch.object(r,'now_utc',side_effect=[now,cutoff]),\
             self.assertRaisesRegex(ValueError,'cutoff expired during observation'):
            r.attach_relaunched(runner,self.temp.name,self.m,self.spec,owner,proof,observation,
                exclusive=True,not_after=cutoff)
        self.assertEqual([action for action,_ in runner.calls],['status'])
        self.assertFalse((Path(self.temp.name)/'session.json').exists())

    def test_explicit_initial_clock_does_not_freeze_post_status_time(self):
        owner,process,now,proof=self.fresh()
        observation=dict(self.inventory,process=process,observedAtUtc=now.isoformat(),
            attemptId=self.spec['attemptId'],relaunchSpecSHA256=p.sha(r.raw_bytes(self.spec)),
            criticalRuntimeVerified=True,configInventoryVerified=True,projectProbeVerified=True)
        cutoff=now+timedelta(seconds=5)
        with patch('lifecycle.FIXTURE',self.m['fixturePath']),\
             patch.object(r.launch,'observe_welcome',return_value={'welcomeObserved':True}),\
             patch.object(r,'now_utc',return_value=cutoff),\
             self.assertRaisesRegex(ValueError,'cutoff expired during observation'):
            r.attach_relaunched(Runner(self.spec),self.temp.name,self.m,self.spec,owner,proof,
                observation,exclusive=True,not_after=cutoff,now=now)
        self.assertFalse((Path(self.temp.name)/'session.json').exists())

    def test_conflicting_or_missing_new_process_native_paths_fail_closed(self):
        text=f.native_log(self.m)
        for bad in [text.replace(self.m['saveRoot'],'C:/Users/user/Documents/The Witcher 3/gamesaves'),
                    '\n'.join(text.splitlines()[1:]),text.replace(self.m['runtimeRoot'],p.OFFICIAL_ROOT),
                    text.replace(self.m['profileRoot']+'/profile.settings','C:/elsewhere/profile.settings')]:
            with self.assertRaises(ValueError):self.fresh(bad)

    def test_old_settings_proof_does_not_replace_fresh_current_process_config_observation(self):
        owner,process,now,proof=self.fresh()
        for patch in [dict(process={**process,'pid':123}),dict(nativePathsVerified=False),dict(currentRuntimeConfigVerified=False),
                      dict(observedAtUtc=(now-timedelta(seconds=121)).isoformat()),dict(freshNativeSettingsReadVerified=True)]:
            with self.assertRaises(ValueError):r.authorize_relaunch_play(self.m,self.spec,{**proof,**patch},process=process,now=now)

    def test_current_profile_other_attempt_cannot_be_borrowed_for_fresh_root_proof(self):
        owner=r.accept_response(self.spec,Runner(self.spec).request('fixture'));now=f.NOW+timedelta(minutes=2)
        process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')}
        text=f.native_log(self.m);log=dict(path=self.m['runtimeRoot']+'/bin/editor.log',pid=owner['pid'],startedUtc=owner['startedUtc'],sha256=p.sha(text.encode()),readAfterLaunch=True,modifiedUtc=now.isoformat())
        obs=dict(self.inventory,process=process,observedAtUtc=now.isoformat(),criticalRuntimeVerified=True,configInventoryVerified=True,attemptId='d'*32,relaunchSpecSHA256=p.sha(r.raw_bytes(self.spec)))
        with self.assertRaises(ValueError):r.observe_relaunch(self.m,self.spec,owner,native_log=text,log_observation=log,profile_observation=obs,observed_at=now,welcome_only=True)

    def test_proof_log_provenance_is_not_replaceable_after_raw_log_validation(self):
        owner,process,now,proof=self.fresh()
        for patch in [dict(path='C:/elsewhere/editor.log'),dict(pid=123),dict(sha256='e'*64),dict(readAfterLaunch=False)]:
            bad={**proof,'logObservation':{**proof['logObservation'],**patch}}
            with self.assertRaises(ValueError):r.authorize_relaunch_play(self.m,self.spec,bad,process=process,now=now)

    def test_large_profile_is_bounded_without_assuming_only_a_few_settings_files(self):
        rows=[self.row('cache/item'+str(i)+'.bin')for i in range(300)]
        result=r.file_rows(rows);self.assertEqual(len(result),300)
        self.assertEqual(r.directories(['cache'],result),['cache'])

    def test_current_runtime_configuration_claim_remains_narrow(self):
        owner,process,now,proof=self.fresh()
        self.assertFalse(proof['wholeRuntimeUnchangedVerified'])
        self.assertFalse(proof['freshNativeSettingsReadVerified'])
        self.assertFalse(r.authorize_relaunch_play(self.m,self.spec,proof,process=process,now=now)['diskDurabilityVerified'])

    def test_worker_separate_action_and_irreversible_reservation_before_native_launch(self):
        source=(Path(r.__file__).parent/'worker.ps1').read_text()
        start=source.index('function LaunchIsolatedAgain(');end=source.index('function InspectIsolatedRelaunch(',start);body=source[start:end]
        self.assertLess(body.index('[IO.FileMode]::CreateNew'),body.index('Start-Process'))
        self.assertEqual(body.count('Start-Process'),1)
        self.assertIn("'launchIsolatedAgain' {LaunchIsolatedAgain $job $result}",source)
        self.assertNotIn('Stop-Process',body);self.assertNotIn('Remove-Item',body)
        self.assertEqual(body.count('RelaunchProfile $spec'),2)
        self.assertEqual(body.count('RelaunchProbe $spec'),2)


class LoadAttachedTests(unittest.TestCase):
    row=RelaunchTests.row
    prepare=RelaunchTests.prepare
    fresh=RelaunchTests.fresh

    def setUp(self):
        RelaunchTests.setUp(self)
        self.owner,self.process,self.created,self.proof=self.fresh()
        self.observation=dict(self.inventory,process=self.process,observedAtUtc=self.created.isoformat(),
            attemptId=self.spec['attemptId'],relaunchSpecSHA256=p.sha(r.raw_bytes(self.spec)),
            criticalRuntimeVerified=True,configInventoryVerified=True,projectProbeVerified=True)
        self.clock=f.NOW+timedelta(hours=2,minutes=30)
        self.clock_patch=patch.object(r,'now_utc',side_effect=lambda:self.clock);self.clock_patch.start();self.addCleanup(self.clock_patch.stop)
        self.fixture_patch=patch('lifecycle.FIXTURE',self.m['fixturePath']);self.fixture_patch.start();self.addCleanup(self.fixture_patch.stop)
        self.calls=[];self.on_status=None
        case=self
        class StatusRunner:
            def request(inner,action,**args):
                case.calls.append((action,args))
                if case.on_status:case.on_status()
                return case.status
        self.runner=StatusRunner()
        self.status=dict(ok=True,editorProcesses=[dict(pid=self.owner['pid'],startedUtc=self.owner['startedUtc'])])
        binding=dict(schemaVersion=2,owner=self.owner,createdUtc=self.created.isoformat(),
            manifestSHA256=p.fingerprint(self.m),proofSHA256=r.digest(self.proof),
            relaunchSpecSHA256=p.sha(r.raw_bytes(self.spec)),profileReceiptSHA256=r.digest(self.observation),
            initialProofSHA256=self.spec['initialProofSHA256'],settingsEvidencePolicy=self.proof['settingsEvidencePolicy'],
            saveTrialAuthorized=False,requireProtectionHeld=True)
        self.directory=Path(self.temp.name)
        self.stored=dict(pid=self.owner['pid'],startedUtc=self.owner['startedUtc'],project=p.PROJECT,fixture=self.m['fixturePath'],state='project_open',
            isolatedOperationId=self.m['operationId'],isolatedExecutable=self.m['executable'],isolatedExecutableSHA256=self.owner['executableSHA256'],
            isolatedManifestSHA256=p.fingerprint(self.m),isolatedProofSHA256=r.digest(self.proof),isolatedSaveRoot=self.m['saveRoot'],
            isolatedSaveTrialAuthorized=False,isolatedRequireProtectionHeld=True,
            isolatedRelaunchAttemptId=self.spec['attemptId'],isolatedRelaunchSpecSHA256=p.sha(r.raw_bytes(self.spec)),
            notAfterUtc=self.spec['notAfterUtc'],startupFocusAttempted=True,unknownInspectRequest='f'*32)
        r.bootstrap.atomic_new(self.directory/'isolated-relaunch-attachment.json',binding)
        r.bootstrap.atomic_new(self.directory/'session.json',self.stored)
        self.binding=binding

    def load(self,**kwargs):
        options=dict(exclusive=True,not_after=self.spec['notAfterUtc']);options.update(kwargs)
        return r.load_attached_relaunched(self.runner,self.directory,self.m,self.spec,self.owner,self.proof,self.observation,**options)

    def replace(self,name,value):
        (self.directory/name).write_text(json.dumps(value))

    def test_historical_schema2_reconstructs_project_open_after_copy_deadline(self):
        life=self.load()
        self.assertEqual(life.session,self.stored)
        self.assertEqual(life.log.path,self.m['runtimeRoot']+'/bin/editor.log')
        self.assertTrue(life.exclusive)
        self.assertEqual(self.calls,[('status',{'timeout':15})])
        self.assertFalse(life.session['isolatedSaveTrialAuthorized'])
        self.assertEqual(self.binding['createdUtc'],self.created.isoformat())
        self.assertEqual([path.name for path in self.directory.glob('*attachment*')],['isolated-relaunch-attachment.json'])

    def test_historical_proof_is_not_required_fresh_now_or_redated(self):
        old=copy.deepcopy(self.proof);old_observation=copy.deepcopy(self.observation)
        self.load();self.assertEqual(self.proof,old);self.assertEqual(self.observation,old_observation)

    def test_absent_or_initial_schema_attachment_cannot_be_adopted(self):
        self.replace('isolated-relaunch-attachment.json',{**self.binding,'schemaVersion':1})
        with self.assertRaises(ValueError):self.load()
        self.assertEqual(self.calls,[])

    def test_equal_python_numeric_values_are_not_exact_json_types(self):
        for change in (dict(schemaVersion=2.0),dict(saveTrialAuthorized=0),dict(requireProtectionHeld=1)):
            self.replace('isolated-relaunch-attachment.json',{**self.binding,**change})
            with self.assertRaises(ValueError):self.load()
            self.assertEqual(self.calls,[])

    def test_exact_owner_proof_spec_profile_hashes_required_before_status(self):
        for key in ('manifestSHA256','proofSHA256','relaunchSpecSHA256','profileReceiptSHA256','initialProofSHA256'):
            with self.subTest(key=key):
                self.replace('isolated-relaunch-attachment.json',{**self.binding,key:'e'*64})
                with self.assertRaises(ValueError):self.load()
                self.assertEqual(self.calls,[])
        self.replace('isolated-relaunch-attachment.json',self.binding)

    def test_owner_or_saved_process_cannot_change(self):
        for change in (dict(pid=999),dict(isolatedRelaunchAttemptId='d'*32),dict(isolatedSaveTrialAuthorized=True),dict(isolatedRequireProtectionHeld=False)):
            with self.subTest(change=change):
                self.replace('session.json',{**self.stored,**change})
                with self.assertRaises(ValueError):self.load()
                self.assertEqual(self.calls,[])

    def test_existing_pending_load_reservation_and_state_are_preserved(self):
        self.stored['state']='fixture_load_started';self.replace('session.json',self.stored)
        r.bootstrap.atomic_new(self.directory/'isolated-resume-attempt.json',dict(phase='unknown',requestId='e'*32))
        before=(self.directory/'isolated-resume-attempt.json').read_bytes()
        life=self.load();self.assertEqual(life.session['state'],'fixture_load_started')
        self.assertEqual((self.directory/'isolated-resume-attempt.json').read_bytes(),before)
        self.assertEqual([name for name,_ in self.calls],['status'])

    def test_live_process_exit_replacement_or_second_editor_rejects(self):
        for rows in ([],[dict(pid=999,startedUtc=self.owner['startedUtc'])],
                     [dict(pid=self.owner['pid'],startedUtc='2026-10-08T12:02:00Z')],
                     [dict(pid=self.owner['pid'],startedUtc=self.owner['startedUtc']),dict(pid=999,startedUtc=self.owner['startedUtc'])]):
            with self.subTest(rows=rows):
                self.status['editorProcesses']=rows
                before=(self.directory/'session.json').read_bytes()
                with self.assertRaises(ValueError):self.load()
                self.assertEqual((self.directory/'session.json').read_bytes(),before)

    def test_expired_stored_or_requested_cutoff_never_calls_status(self):
        self.replace('session.json',{**self.stored,'notAfterUtc':self.clock.isoformat()})
        with self.assertRaises(ValueError):self.load()
        self.assertEqual(self.calls,[])

    def test_current_requested_cutoff_can_only_restrict_existing_authority(self):
        life=self.load(not_after='2026-10-08T14:45:00Z')
        self.assertEqual(life.session['notAfterUtc'],'2026-10-08T14:45:00Z')
        self.assertEqual(life.session['state'],'project_open')

    def test_requested_later_cutoff_cannot_extend_spec_or_stored_cutoff(self):
        life=self.load(not_after='2026-10-08T17:00:00Z')
        self.assertEqual(life.session['notAfterUtc'],self.stored['notAfterUtc'])

    def test_slow_status_crossing_cutoff_never_modifies_session(self):
        before=(self.directory/'session.json').read_bytes()
        self.on_status=lambda:setattr(self,'clock',p.utc(self.spec['notAfterUtc']))
        with self.assertRaisesRegex(ValueError,'expired during status'):self.load()
        self.assertEqual((self.directory/'session.json').read_bytes(),before)

    def test_concurrent_state_progress_during_status_is_not_overwritten(self):
        advanced={**self.stored,'state':'fixture_load_started'}
        self.on_status=lambda:self.replace('session.json',advanced)
        with self.assertRaisesRegex(ValueError,'changed during observation'):self.load()
        self.assertEqual(json.loads((self.directory/'session.json').read_text()),advanced)

    def test_constructor_reread_cannot_adopt_changed_owner_or_state(self):
        import lifecycle
        real=lifecycle.Lifecycle
        def changed(*args,**kwargs):
            self.replace('session.json',{**self.stored,'pid':999})
            return real(*args,**kwargs)
        with patch.object(lifecycle,'Lifecycle',side_effect=changed):
            with self.assertRaisesRegex(ValueError,'changed during lifecycle reconstruction'):self.load()
        self.assertEqual([name for name,_ in self.calls],['status'])

    def test_invalid_stored_context_rejected_without_reseed(self):
        before=dict(self.stored,project='personal.w3edit');self.replace('session.json',before)
        with self.assertRaises(Exception):self.load()
        self.assertEqual(json.loads((self.directory/'session.json').read_text()),before)
        self.assertEqual(self.calls,[])


class CrashRecoveryTests(unittest.TestCase):
    # Inherit existing normal-path regressions and run crash cases independently.
    def setUp(self):
        RelaunchTests.setUp(self)
        import lifecycle
        self.interrupted={**self.session,'state':'project_open','fixture':lifecycle.FIXTURE}
        self.wer_path=r.WER_ROOT+'AppCrash_editor.exe_fixture/Report.wer'
        event=f.NOW-timedelta(seconds=1)
        ticks=int((event-r.datetime(1601,1,1,tzinfo=r.timezone.utc)).total_seconds())*10000000
        self.fields={'EventType':'APPCRASH','EventTime':str(ticks),
            'AppSessionGuid':'0000007b-0001-0058-8fe0-5c393557dd01',
            'AppPath':self.m['executable'].replace('/','\\'),
            'ReportIdentifier':'7942477d-0e2a-4eff-a49a-e3eb2a4110eb',
            'Sig[6].Name':'Exception Code','Sig[6].Value':'c0000005',
            'Sig[7].Name':'Exception Offset','Sig[7].Value':'00000000041831cd'}
        self.raw=self.encode()
        self.crash=self.evidence()

    row=RelaunchTests.row
    prepare=RelaunchTests.prepare

    def encode(self, fields=None, encoding='utf-16-le'):
        text='\r\n'.join(k+'='+v for k,v in (fields or self.fields).items())+'\r\n'
        return (b'\xff\xfe' if encoding=='utf-16-le' else b'\xfe\xff' if encoding=='utf-16-be' else b'')+text.encode(encoding)

    def evidence(self, **kwargs):
        return r.crash_evidence(self.m,self.interrupted,dict(ok=True,editorProcesses=[]),
            wer_path=self.wer_path,wer_bytes=self.raw,observed_at=f.NOW,**kwargs)

    def crash_spec(self, crash=None):
        return r.prepare_spec(self.m,self.initial,self.interrupted,crash or self.crash,self.inventory,
            overlays=self.overlays,project_probe=self.probe,attempt_id='b'*32,exclusive=True,
            not_after='2026-10-08T15:00:00Z',now=f.NOW)

    def test_crash_branch_keeps_original_session_and_never_fabricates_normal_close(self):
        before=copy.deepcopy(self.interrupted);s=self.crash_spec()
        self.assertEqual(self.interrupted,before);self.assertEqual(s['previousSession'],before)
        self.assertEqual(s['priorTermination'],'native_crash');self.assertNotIn('normalClose',s);self.assertNotIn('closedSession',s)
        self.assertTrue(s['nativeCrash']['nativeCrashVerified']);self.assertFalse(s['nativeCrash']['cleanCloseVerified'])
        self.assertEqual(s['nativeCrashSHA256'],r.digest(self.crash));self.assertEqual(s['nativeCrash']['wer']['sha256'],p.sha(self.raw))
        self.assertNotIn('priorTermination',self.spec);self.assertIn('normalClose',self.spec)

    def test_crash_parser_supports_explicit_unicode_encodings_and_exact_raw_pin(self):
        for encoding in ('utf-16-le','utf-16-be','utf-8'):
            self.raw=self.encode(encoding=encoding);receipt=self.evidence()
            self.assertEqual(receipt['wer']['encoding'],encoding);self.assertEqual(receipt['wer']['bytes'],len(self.raw))
            self.assertEqual(receipt['wer']['sha256'],p.sha(self.raw))

    def test_crash_requires_absent_editor_and_original_not_closed_or_foreign_session(self):
        for status in [dict(ok=False,editorProcesses=[]),dict(ok=True,editorProcesses=[{'pid':123}]),dict(ok=True)]:
            with self.assertRaises(ValueError):r.crash_evidence(self.m,self.interrupted,status,wer_path=self.wer_path,wer_bytes=self.raw,observed_at=f.NOW)
        for delta in [dict(state='closed'),dict(isolatedOperationId='e'*32),dict(isolatedSaveRoot='C:/personal'),dict(isolatedManifestSHA256='f'*64)]:
            with self.assertRaises(Exception):r.crash_evidence(self.m,{**self.interrupted,**delta},dict(ok=True,editorProcesses=[]),wer_path=self.wer_path,wer_bytes=self.raw,observed_at=f.NOW)

    def test_wrong_native_pid_executable_event_type_and_time_rejected(self):
        variants=[dict(AppSessionGuid='00000964-0001-0058-8fe0-5c393557dd01'),dict(AppPath=p.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe'),
            dict(EventType='OTHER'),dict(EventTime='1'),dict(EventTime='9999999999999999999'),dict(ReportIdentifier='not-guid'),
            {'Sig[7].Value':'not-hex'}]
        for delta in variants:
            self.raw=self.encode({**self.fields,**delta})
            with self.subTest(delta=delta),self.assertRaises(ValueError):self.evidence()
        self.raw=self.encode();
        with self.assertRaises(ValueError):r.crash_evidence(self.m,self.interrupted,dict(ok=True,editorProcesses=[]),wer_path=self.wer_path,wer_bytes=self.raw,observed_at=f.NOW-timedelta(seconds=2))

    def test_crash_path_scope_and_bounded_unambiguous_report(self):
        for path in [r.WER_ROOT+'../Report.wer','C:/personal/Report.wer',r.WER_ROOT+'AppCrash_other.exe_x/Report.wer',r.WER_ROOT+'AppCrash_editor.exe_x/other.wer']:
            with self.assertRaises(ValueError):r.crash_evidence(self.m,self.interrupted,dict(ok=True,editorProcesses=[]),wer_path=path,wer_bytes=self.raw,observed_at=f.NOW)
        variants=[b'',b'x'*(r.MAX_WER_BYTES+1),b'\xff\xfe\x00',self.raw+'EventType=APPCRASH\r\n'.encode('utf-16-le'),
            self.encode({**self.fields,'Sig[8].Name':'Exception Code','Sig[8].Value':'c0000005'}),self.encode({**self.fields,'nul':'\x00'})]
        for raw in variants:
            self.raw=raw
            with self.subTest(length=len(raw)),self.assertRaises(ValueError):self.evidence()

    def test_crash_receipt_strict_flags_and_original_session_binding(self):
        for delta in [dict(cleanCloseVerified=True),dict(nativeCrashVerified=1),dict(editorAbsentObserved=1),dict(forcedTermination=True),
            dict(previousSessionSHA256='f'*64),dict(previousProcess={**self.crash['previousProcess'],'pid':999}),dict(extra='untrusted')]:
            with self.subTest(delta=delta),self.assertRaises(ValueError):self.crash_spec({**self.crash,**delta})
        with self.assertRaises(ValueError):r.validate_crash_receipt(self.m,{**self.interrupted,'state':'fixture_load_started'},self.crash,now=f.NOW)

    def test_crash_absence_freshness_does_not_reuse_an_old_or_future_receipt(self):
        r.validate_crash_receipt(self.m,self.interrupted,self.crash,now=f.NOW+timedelta(seconds=120))
        for now in [f.NOW+timedelta(seconds=121),f.NOW-timedelta(seconds=1)]:
            with self.assertRaises(ValueError):r.validate_crash_receipt(self.m,self.interrupted,self.crash,now=now)

    def test_crash_artifact_and_launch_have_same_one_shot_no_replay_contract(self):
        directory=Path(self.temp.name)/'crash';args=(self.m,self.initial,self.interrupted,self.crash,self.inventory)
        opts=dict(overlays=self.overlays,project_probe=self.probe,attempt_id='b'*32,exclusive=True,not_after=self.spec['notAfterUtc'],now=f.NOW)
        r.prepare(directory,*args,**opts)
        with self.assertRaises(FileExistsError):r.prepare(directory,*args,**opts)
        spec=json.loads((directory/'spec.json').read_text());runner=Runner(spec);runner.failure=SubmissionUncertain('d'*32)
        control=r.ColdRelaunch(runner,directory)
        with self.assertRaises(SubmissionUncertain):control.launch(spec,now=f.NOW)
        with self.assertRaises(FileExistsError):control.launch(spec,now=f.NOW)
        self.assertEqual(len(runner.calls),1)


if __name__=='__main__':unittest.main()

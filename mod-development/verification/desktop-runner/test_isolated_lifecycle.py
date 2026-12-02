"""Exercise copied-process attachment and one-shot orchestration locally."""
from contextlib import redirect_stderr
import io
import copy
import json
from pathlib import Path
import tempfile
import unittest
from datetime import timedelta
from unittest.mock import patch

import isolated_profile as p
import test_isolated_profile as fixtures
import lifecycle
import isolated_lifecycle as bridge


class Runner:
    def __init__(self, status): self.status=status; self.calls=[]
    def request(self, action, **data):
        self.calls.append((action,data)); return copy.deepcopy(self.status)


class FakeLifecycle(lifecycle.Lifecycle):
    def __init__(self,*args,**kwargs): super().__init__(*args,**kwargs); self.events=[]; self.fail=False
    def _acquire_startup_focus(self,w): self.events.append('focus'); return w
    def inspect(self,w): self.events.append('inspect'); return [{'name':'m_filePickerOpenProject'}]
    def click_control(self,w,c): self.events.append('browse')
    def file_dialog(self,title): self.events.append(title); return {'title':title}
    def open_file(self,w,path): self.events.append(path)
    def wait(self,check,**kw):
        if self.fail: raise lifecycle.LifecycleError('Unknown project outcome')
        return {'pid':123,'startedUtc':fixtures.observed(fixtures.fixture())['startedUtc'],
                'title':'traveler_automation - The Witcher 3 REDkit','enabled':True}
    def _project_transition_focus(self,w): self.events.append('project-focus'); return w
    def _load_fixture(self,w,kind):
        self.events.append(('existing-loader',lifecycle.FIXTURE,kind)); self.session['state']='fixture_loaded';self.persist()
        return {'nativeLoadVerified':True,'smokeVerified':False}


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.m=fixtures.fixture(); self.m['fixturePath']=lifecycle.FIXTURE
        self.proof=fixtures.proof(self.m); self.process=fixtures.observed(self.m)
        self.owner=dict(schemaVersion=1,phase='launched_welcome_pending',operationId=self.m['operationId'],
            requestId='b'*32,pid=123,startedUtc=self.process['startedUtc'],executable=self.m['executable'],
            executableSHA256=self.process['executableSHA256'],manifestSHA256=p.fingerprint(self.m),
            welcomeObserved=False,nativePathsVerified=False,gameplayAuthorized=False,saveTrialAuthorized=False)
        self.status={'ok':True,'editorProcesses':[{'pid':123,'startedUtc':self.process['startedUtc']}],
            'windows':[dict(pid=123,startedUtc=self.process['startedUtc'],title='Welcome',enabled=True,minimized=False,hwnd=42)]}
        self.spec=bridge.fixture_spec(self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW,attempt_id='c'*32)
        self.receipt=dict(schemaVersion=2,phase='fixture_verified',complete=True,operationId=self.m['operationId'],attemptId=self.spec['attemptId'],
            specSHA256=bridge.spec_bytes_sha(self.spec),executorSHA256=bridge.executor_sha(),
            manifestSHA256=p.fingerprint(self.m),proofSHA256=bridge.fingerprint(self.proof),
            process=self.process,source=self.m['fixturePath'],destination=bridge.fixture_destination(self.m),
            sourceSHA256=self.m['fixtureSHA256'],destinationSHA256=self.m['fixtureSHA256'],bytes=self.m['fixtureBytes'],
            sourceAncestorsVerified=True,destinationAncestorsVerified=True,destinationCreatedNew=True,
            welcomeBeforeAndAfter=True,executableVerified=True,completedUtc=fixtures.NOW.isoformat(),
            gameSaveInvoked=False,personalProfileCopied=False)
        self.runner=Runner(self.status)

    def attach(self,**kwargs):
        return bridge.attach(self.runner,self.temp.name,self.m,self.owner,self.proof,self.spec,self.receipt,
            exclusive=True,now=fixtures.NOW,lifecycle_factory=FakeLifecycle,**kwargs)

    def test_attach_injects_copied_log_preserves_exact_project_fixture_and_cutoff(self):
        c=self.attach(); self.assertEqual(c.log.path,self.m['runtimeRoot']+'/bin/editor.log')
        self.assertEqual(c.session['project'],lifecycle.PROJECT);self.assertEqual(c.session['fixture'],lifecycle.FIXTURE)
        self.assertEqual(c.session['state'],'launched');self.assertFalse(c.session['isolatedSaveTrialAuthorized'])
        self.assertEqual(c.session['isolatedManifestSHA256'],p.fingerprint(self.m))
        self.assertEqual(self.runner.calls[0][0],'status')

    def test_project_and_fixture_flow_uses_existing_loader_and_never_launch(self):
        c=self.attach(); result=bridge.open_project_and_load(c,timeout=600)
        self.assertEqual(c.events,['focus','inspect','browse',lifecycle.PROJECT_DIALOG,lifecycle.PROJECT,
                                  'project-focus',('existing-loader',lifecycle.FIXTURE,'isolated-start-complete')])
        self.assertTrue(result['nativeLoadVerified']);self.assertFalse(result['smokeVerified'])
        self.assertNotIn('launch',[a for a,_ in self.runner.calls])

    def test_project_gate_runs_after_focus_and_before_loader(self):
        c=self.attach()
        def gate(life):
            self.assertIs(life,c);self.assertEqual(life.session['state'],'project_open')
            self.assertEqual(life.events[-1],'project-focus');life.events.append('gate')
        bridge.open_project_and_load(c,before_fixture_load=gate)
        self.assertEqual(c.events[-2],'gate');self.assertEqual(c.events[-1][0],'existing-loader')

    def test_rejected_gate_remains_project_open_and_resume_cannot_omit_it(self):
        c=self.attach()
        def reject(life):raise ValueError('graphics reset')
        with self.assertRaisesRegex(ValueError,'graphics reset'):
            bridge.open_project_and_load(c,before_fixture_load=reject)
        self.assertEqual(c.session['state'],'project_open')
        self.assertTrue(json.loads((c.directory/'session.json').read_text())['beforeFixtureLoadRequired'])
        self.assertFalse(any(isinstance(event,tuple)and event[0]=='existing-loader' for event in c.events))
        main=c.wait(None)
        c.observe=lambda:dict(windows=[main])
        c._acquire_boundary_focus=lambda window,*args:window
        with self.assertRaisesRegex(lifecycle.LifecycleError,'must be supplied'):c.resume()
        with self.assertRaisesRegex(lifecycle.LifecycleError,'must be supplied'):bridge.resume_project(c)
        with self.assertRaisesRegex(ValueError,'graphics reset'):bridge.resume_project(c,before_fixture_load=reject)
        self.assertFalse((c.directory/'isolated-resume-attempt.json').exists())
        self.assertEqual(c.session['state'],'project_open')
        seen=[]
        bridge.resume_project(c,before_fixture_load=lambda life:seen.append(life))
        self.assertEqual(seen,[c]);self.assertEqual(c.events[-1][2],'resume-complete')
        self.assertTrue((c.directory/'isolated-resume-attempt.json').exists())

    def welcome_failure(self):
        c=self.attach();c.session['startupFocusAttempted']=True;c.persist()
        bridge.bootstrap.atomic_new(c.directory/'isolated-project-attempt.json',dict(phase='reserved',pid=c.session['pid'],startedUtc=c.session['startedUtc']))
        bridge.bootstrap.atomic_new(c.directory/'1-0001-focus.json',dict(id='f'*32,ok=False,error='Target did not become foreground'))
        self.status['foreground']=42
        return c

    def resume_welcome(self,c,**kwargs):
        opts=dict(focus_authorized=True,authorization_at=fixtures.NOW);opts.update(kwargs)
        with patch.object(bridge,'utc_now',return_value=fixtures.NOW),patch.object(lifecycle,'utc_now',return_value=fixtures.NOW):
            return bridge.resume_confirmed_welcome(c,**opts)

    def test_definitive_pre_browse_failure_resumes_same_welcome_without_focus_or_launch(self):
        c=self.welcome_failure();original=(c.directory/'isolated-project-attempt.json').read_bytes();seen=[]
        self.resume_welcome(c,before_fixture_load=lambda life:seen.append(life))
        self.assertEqual(seen,[c]);self.assertEqual(c.session['state'],'fixture_loaded')
        self.assertTrue(c.session['startupFocusAttempted'])
        self.assertNotIn('focus',c.events);self.assertEqual(c.events.count('browse'),1)
        self.assertEqual((c.directory/'isolated-project-attempt.json').read_bytes(),original)
        self.assertTrue((c.directory/'isolated-welcome-resume-attempt.json').exists())
        self.assertTrue((c.directory/'isolated-project-browse-attempt.json').exists())
        self.assertNotIn('launch',[a for a,_ in self.runner.calls])

    def test_foreign_foreground_blocks_without_refocus_or_resume_reservation(self):
        c=self.welcome_failure();self.status['foreground']=999
        with self.assertRaisesRegex(lifecycle.LifecycleError,'User-focused'):self.resume_welcome(c,attempt_focus=False)
        self.assertEqual(c.events,[]);self.assertFalse((c.directory/'isolated-welcome-resume-attempt.json').exists())
        self.status['foreground']=42;self.resume_welcome(c)
        self.assertEqual(c.events.count('browse'),1)

    def test_new_explicit_go_allows_one_focus_without_resetting_prior_failure(self):
        c=self.welcome_failure();self.status['foreground']=999;original=self.runner.request;bounds=[]
        def request(action,**data):
            result=original(action,**data)
            if action=='focus':
                bounds.append(data['notAfterUtc']);self.status['foreground']=42
                return dict(ok=True,id='d'*32,foreground=42)
            return result
        self.runner.request=request
        cutoff=c.not_after
        self.resume_welcome(c)
        self.assertEqual(bounds,[lifecycle.utc_text(fixtures.NOW+timedelta(seconds=30))])
        self.assertEqual(c.not_after,cutoff);self.assertTrue(c.session['startupFocusAttempted'])
        self.assertTrue(c.session['welcomeResumeFocusAttempted'])
        self.assertEqual(c.events.count('browse'),1)
        self.assertTrue((c.directory/'1-0001-focus.json').exists())

    def test_unknown_new_focus_is_reserved_once_and_never_replayed(self):
        from client import SubmissionUncertain
        c=self.welcome_failure();self.status['foreground']=999;original=self.runner.request
        def request(action,**data):
            result=original(action,**data)
            if action=='focus':raise SubmissionUncertain('d'*32)
            return result
        self.runner.request=request
        with self.assertRaisesRegex(lifecycle.LifecycleError,'outcome unknown'):self.resume_welcome(c)
        count=len(self.runner.calls)
        with self.assertRaisesRegex(lifecycle.LifecycleError,'unknown outcome'):self.resume_welcome(c)
        self.assertEqual(len(self.runner.calls),count);self.assertEqual(c.events,[])
        self.assertTrue((c.directory/'isolated-welcome-resume-attempt.json').exists())

    def test_new_focus_cannot_adopt_session_changed_during_request(self):
        c=self.welcome_failure();self.status['foreground']=999;original=self.runner.request
        def request(action,**data):
            result=original(action,**data)
            if action=='focus':
                self.status['foreground']=42
                c.session['state']='project_open';c.persist()
                return dict(ok=True,id='d'*32,foreground=42)
            return result
        self.runner.request=request
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Startup evidence changed'):
            self.resume_welcome(c)
        self.assertEqual(c.events,[])
        self.assertFalse((c.directory/'isolated-project-browse-attempt.json').exists())

    def test_two_definitive_authorized_focus_rejections_allow_manual_focus_resume(self):
        c=self.welcome_failure()
        bridge.bootstrap.atomic_new(c.directory/'2-0002-focus.json',dict(id='e'*32,ok=False,error='Target did not become foreground'))
        self.resume_welcome(c,attempt_focus=False)
        self.assertEqual(c.events.count('browse'),1)
        self.assertNotIn('focus',[a for a,_ in self.runner.calls])
        record=json.loads((c.directory/'isolated-welcome-resume-attempt.json').read_text())
        self.assertEqual(len(record['focusFailures']),2)

    def test_unknown_input_or_any_previous_browse_marker_cannot_replay(self):
        c=self.welcome_failure()
        unknown=c.directory/'2-0002-unknown-request.json';unknown.write_text(json.dumps(dict(action='click',id='a'*32)))
        with self.assertRaisesRegex(lifecycle.LifecycleError,'unknown outcome'):self.resume_welcome(c)
        self.assertEqual(c.events,[]);unknown.unlink()
        marker=c.directory/'isolated-project-browse-attempt.json';marker.write_text('{}')
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Browse already'):self.resume_welcome(c)
        self.assertEqual(c.events,[])

    def test_known_focus_success_or_different_failure_is_not_reclassified(self):
        c=self.welcome_failure();path=c.directory/'1-0001-focus.json'
        for data in [dict(ok=True,id='f'*32),dict(ok=False,id='f'*32,error='Unknown result')]:
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(lifecycle.LifecycleError,'definitive'):self.resume_welcome(c)
        self.assertEqual(c.events,[])

    def test_fresh_explicit_consent_and_original_exact_process_are_required(self):
        c=self.welcome_failure()
        for opts in [dict(focus_authorized=False),dict(authorization_at=fixtures.NOW-timedelta(seconds=31)),dict(authorization_at=fixtures.NOW+timedelta(seconds=1))]:
            with self.assertRaises(lifecycle.LifecycleError):self.resume_welcome(c,**opts)
        self.status['editorProcesses']*=2
        with self.assertRaisesRegex(lifecycle.LifecycleError,'sole exact'):self.resume_welcome(c)
        self.assertEqual(c.events,[])

    def test_resume_unknown_browse_outcome_retains_both_reservations_no_replay(self):
        c=self.welcome_failure()
        def click(window,control):
            c.events.append('browse');raise lifecycle.LifecycleError('Unknown click outcome')
        c.click_control=click
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Unknown click'):self.resume_welcome(c)
        count=len(c.events)
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Browse already'):self.resume_welcome(c)
        self.assertEqual(len(c.events),count);self.assertEqual(c.session['state'],'launched')
        self.assertTrue((c.directory/'isolated-welcome-resume-attempt.json').exists())

    def test_explicit_consent_expiring_in_slow_inspect_prevents_browse(self):
        c=self.welcome_failure();clock=[fixtures.NOW];original=c.inspect
        def inspect(window):
            controls=original(window);clock[0]+=timedelta(seconds=31);return controls
        c.inspect=inspect
        with patch.object(bridge,'utc_now',side_effect=lambda:clock[0]):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'Fresh explicit'):
                bridge.resume_confirmed_welcome(c,focus_authorized=True,authorization_at=fixtures.NOW)
        self.assertEqual(c.events,['inspect']);self.assertFalse((c.directory/'isolated-project-browse-attempt.json').exists())
        self.assertTrue((c.directory/'isolated-welcome-resume-attempt.json').exists())

    def test_welcome_changed_in_inspect_never_dispatches_stale_browse(self):
        c=self.welcome_failure();original=c.inspect
        def inspect(window):
            result=original(window);self.status['windows'][0]['title']='traveler_automation - The Witcher 3 REDkit';return result
        c.inspect=inspect
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Welcome changed'):self.resume_welcome(c)
        self.assertEqual(c.events,['inspect']);self.assertFalse((c.directory/'isolated-project-browse-attempt.json').exists())

    def test_browse_uses_worker_bound_consent_and_restores_longer_lease_on_failure(self):
        c=self.welcome_failure();original_cutoff=c.not_after;seen=[]
        def click(window,control):
            seen.append(c.not_after)
            raise lifecycle.LifecycleError('focus lost before input')
        c.click_control=click
        with self.assertRaisesRegex(lifecycle.LifecycleError,'focus lost'):self.resume_welcome(c)
        self.assertEqual(seen,[fixtures.NOW+timedelta(seconds=30)])
        self.assertEqual(c.not_after,original_cutoff)
        self.assertEqual(json.loads((c.directory/'session.json').read_text())['notAfterUtc'],lifecycle.utc_text(original_cutoff))

    def test_resume_gate_rejection_preserves_project_open_before_fixture(self):
        c=self.welcome_failure()
        def reject(life):raise ValueError('graphics rejected')
        with self.assertRaisesRegex(ValueError,'graphics rejected'):self.resume_welcome(c,before_fixture_load=reject)
        self.assertEqual(c.session['state'],'project_open');self.assertTrue(c.session['beforeFixtureLoadRequired'])
        self.assertFalse(any(isinstance(e,tuple)and e[0]=='existing-loader'for e in c.events))

    def test_unknown_project_outcome_retains_reservation_and_never_repeats_browse(self):
        c=self.attach();c.fail=True
        with self.assertRaises(lifecycle.LifecycleError):bridge.open_project_and_load(c,timeout=600)
        events=list(c.events)
        with self.assertRaises(FileExistsError):bridge.open_project_and_load(c,timeout=600)
        self.assertEqual(c.events,events);self.assertEqual(c.session['state'],'launched')

    def test_existing_session_cannot_be_overwritten_or_adopted_twice(self):
        self.attach()
        with self.assertRaises(FileExistsError):self.attach()

    def test_missing_exclusive_and_changed_owner_reject_before_worker_input(self):
        for field,val in [('pid',124),('startedUtc','2026-10-08T11:58:00Z'),('executable',p.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe'),('manifestSHA256','e'*64),('gameplayAuthorized',True)]:
            bad={**self.owner,field:val}
            with self.assertRaises(ValueError):bridge.fixture_spec(self.m,bad,self.proof,exclusive=True,now=fixtures.NOW)
        with self.assertRaises(ValueError):bridge.fixture_spec(self.m,self.owner,self.proof,exclusive=False,now=fixtures.NOW)
        self.assertEqual(self.runner.calls,[])

    def test_proof_stale_or_wrong_profile_never_attaches(self):
        for patchdata in [dict(observedAtUtc='2026-10-08T11:00:00Z'),dict(settingsPathsVerified=False),dict(nativePathsVerified=False)]:
            old=self.proof;self.proof={**old,**patchdata}
            with self.assertRaises(ValueError):self.attach()
            self.proof=old
        self.assertEqual(self.runner.calls,[])

    def test_fixture_receipt_hash_path_and_native_guards_fail_closed(self):
        for field,val in [('destination',p.BASE+'/baseline/extra.sav'),('sourceSHA256','e'*64),('specSHA256','e'*64),
                          ('proofSHA256','e'*64),('executorSHA256','e'*64),('bytes',True),
                          ('destinationCreatedNew',False),('sourceAncestorsVerified',False),('welcomeBeforeAndAfter',False),
                          ('gameSaveInvoked',True),('complete',False)]:
            bad={**self.receipt,field:val}
            with self.assertRaises(ValueError,msg=field):bridge.validate_fixture(self.m,self.owner,self.proof,self.spec,bad,now=fixtures.NOW)

    def test_status_replacement_foreign_extra_or_not_welcome_blocks_attachment(self):
        for patchdata in [dict(editorProcesses=[{'pid':124,'startedUtc':self.process['startedUtc']}]),dict(windows=[]),
                          dict(editorProcesses=self.status['editorProcesses']*2),
                          dict(windows=[{**self.status['windows'][0],'title':'traveler_automation - The Witcher 3 REDkit'}])]:
            self.runner.status={**self.status,**patchdata}
            with self.assertRaises(ValueError):self.attach()
        self.assertFalse((Path(self.temp.name)/'session.json').exists())

    def test_fixture_staging_requires_the_existing_loader_explicit_baseline(self):
        m={**self.m,'fixturePath':p.BASE+'/baseline/another.sav'}
        with self.assertRaises(ValueError):bridge.fixture_spec(m,self.owner,self.proof,exclusive=True,now=fixtures.NOW)

    def test_generated_fixture_artifacts_are_pinned_and_one_shot(self):
        d=Path(self.temp.name)/'stage'
        bridge.prepare_fixture(d,self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW,attempt_id=self.spec['attemptId'])
        self.assertEqual(json.loads((d/'fixture-spec.json').read_text()),self.spec)
        self.assertEqual(p.sha((d/'stage-fixture.ps1').read_bytes()),bridge.executor_sha())
        with self.assertRaises(FileExistsError):bridge.prepare_fixture(d,self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW)
        self.assertIn('TravelerCopyFS.New(destination)',bridge.NATIVE_STAGE)
        self.assertIn('Check(owner,deadline)',bridge.NATIVE_STAGE)

    def test_distinct_attempt_roots_preserve_prior_failed_preparation(self):
        old=Path(self.temp.name)/'old';new=Path(self.temp.name)/'new'
        first=bridge.prepare_fixture(old,self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW,attempt_id='c'*32)
        old_bytes={f.name:f.read_bytes() for f in old.iterdir()}
        second=bridge.prepare_fixture(new,self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW,attempt_id='d'*32)
        prefix=bridge.bootstrap.OPERATIONS+'/'+self.m['operationId']+'/fixture-attempts/'
        self.assertEqual(first['remoteDirectory'],prefix+'c'*32)
        self.assertEqual(second['remoteDirectory'],prefix+'d'*32)
        self.assertNotEqual(first['specSHA256'],second['specSHA256'])
        self.assertEqual({f.name:f.read_bytes() for f in old.iterdir()},old_bytes)
        self.assertEqual(first['command'][-4:],['-AttemptId','c'*32,'-ExpectedSpecSHA256',first['specSHA256']])
        self.assertEqual(bridge.fixture_destination(self.m),self.receipt['destination'])

    def test_invalid_or_copy_equal_attempt_ids_reject_before_local_write(self):
        for attempt in (self.m['operationId'],'','A'*32,'c'*31,'../foreign',True,123):
            with self.subTest(attempt=attempt),self.assertRaises(ValueError):
                bridge.prepare_fixture(Path(self.temp.name)/'untouched',self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW,attempt_id=attempt)
        self.assertFalse((Path(self.temp.name)/'untouched').exists())
        a=bridge.fixture_spec(self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW)
        b=bridge.fixture_spec(self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW)
        self.assertNotEqual(a['attemptId'],b['attemptId'])
        self.assertNotEqual(a['attemptId'],self.m['operationId'])

    def test_prior_schema_or_foreign_attempt_receipt_cannot_be_adopted(self):
        for value in ({**self.receipt,'schemaVersion':1},{**self.receipt,'attemptId':'d'*32}):
            with self.assertRaises(ValueError):bridge.validate_fixture(self.m,self.owner,self.proof,self.spec,value,now=fixtures.NOW)
        old={k:v for k,v in self.spec.items() if k!='attemptId'};old['schemaVersion']=1
        with self.assertRaises(ValueError):bridge.validate_fixture(self.m,self.owner,self.proof,old,self.receipt,now=fixtures.NOW)

    def test_native_attempt_scope_precedes_all_stage_effects_and_destination_remains_create_new(self):
        source=bridge._fixture_source
        self.assertIn('Stage(string op,string attempt,string specHash)',source)
        self.assertIn('S(spec,"attemptId")!=attempt',source)
        self.assertIn('"/fixture-attempts/"+attempt',source)
        self.assertLess(source.index('attempt==op'),source.index('NoReparse(root)'))
        self.assertLess(source.index('S(spec,"attemptId")!=attempt'),source.index('WriteBytes(started'))
        self.assertLess(source.index('Attributes(destination).HasValue'),source.index('WriteBytes(started'))
        self.assertIn('"operationId",op,"attemptId",attempt',source)
        self.assertIn('TravelerCopyFS.New(destination)',source)
        self.assertNotIn('Delete(',source)

    def test_native_stage_does_not_save_load_launch_or_overwrite_fixture(self):
        text=bridge.NATIVE_STAGE
        for term in ['SaveGame(', 'LoadGame(', 'Start-Process', 'FileMode.Create,', 'File.Copy(']:self.assertNotIn(term,text)
        self.assertIn('SpecialFolder.MyDocuments',text);self.assertIn('IsWindowVisible',text)
        self.assertIn('HashStream(readback,deadline)',text);self.assertIn('NoReparse(destination)',text)

    def test_cold_relaunch_is_design_only_never_authorized_by_existing_profile(self):
        plan=bridge.cold_relaunch_requirements(self.m)
        self.assertFalse(plan['implemented']);self.assertFalse(plan['launchAuthorized']);self.assertFalse(plan['saveTrialAuthorized'])
        self.assertTrue(plan['requiresSeparateWorkerAction']);self.assertIn('native_settings_read_paths',plan['unproven'])

    def test_fixture_receipt_time_cannot_predate_proof_or_claim_future_completion(self):
        for value in ['2026-10-08T11:59:59Z','2026-10-08T12:00:01Z','2026-10-08T12:02:00Z']:
            bad={**self.receipt,'completedUtc':value}
            with self.assertRaises(ValueError):bridge.validate_fixture(self.m,self.owner,self.proof,self.spec,bad,now=fixtures.NOW)

    def test_prepared_raw_spec_hash_matches_native_receipt_contract(self):
        d=Path(self.temp.name)/'prepared'
        result=bridge.prepare_fixture(d,self.m,self.owner,self.proof,exclusive=True,now=fixtures.NOW,attempt_id=self.spec['attemptId'])
        self.assertEqual(result['specSHA256'],bridge.spec_bytes_sha(self.spec))
        self.assertEqual(result['specSHA256'],p.sha((d/'fixture-spec.json').read_bytes()))
        self.assertFalse(result['nativeExecutionVerified'])

    def test_owned_welcome_disappearing_before_browse_never_sends_input(self):
        c=self.attach();self.runner.status['windows']=[]
        with self.assertRaises(lifecycle.LifecycleError):bridge.open_project_and_load(c,timeout=600)
        self.assertEqual(c.events,[])
        self.assertTrue((Path(self.temp.name)/'isolated-project-attempt.json').exists())

    def test_resume_reconstructs_exact_historical_binding_and_never_redates_welcome(self):
        c=self.attach();c.session['state']='project_open';c.persist()
        with patch.object(bridge,'utc_now',return_value=fixtures.NOW):
            restored=bridge.load_attached(self.runner,self.temp.name,self.m,self.owner,self.proof,self.spec,self.receipt,
                exclusive=True,not_after=self.m['notAfterUtc'])
        self.assertEqual(restored.log.path,self.m['runtimeRoot']+'/bin/editor.log')
        self.assertEqual(restored.session['state'],'project_open')
        saved=json.loads((Path(self.temp.name)/'isolated-attachment.json').read_text())
        self.assertEqual(saved['createdUtc'],fixtures.NOW.isoformat().replace('+00:00','Z'))
        self.assertEqual(saved['proofSHA256'],bridge.fingerprint(self.proof))
        self.assertFalse(saved['saveTrialAuthorized'])

    def test_changed_attachment_or_session_cannot_resume_other_editor(self):
        c=self.attach();path=Path(self.temp.name)/'session.json'
        original=path.read_bytes();value=json.loads(original);value['isolatedExecutable']=p.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe'
        path.write_text(json.dumps(value))
        with patch.object(bridge,'utc_now',return_value=fixtures.NOW):
            with self.assertRaises(ValueError):bridge.load_attached(self.runner,self.temp.name,self.m,self.owner,self.proof,self.spec,self.receipt,
                exclusive=True,not_after=self.m['notAfterUtc'])
        self.assertEqual([a for a,_ in self.runner.calls],['status'])

    def test_resume_has_separate_one_shot_reservation_and_pending_load_cannot_replay(self):
        c=self.attach();c.session['state']='project_open';c.persist()
        def resume(timeout,*,before_fixture_load):
            before_fixture_load(c)
            return dict(state='fixture_load_started',timeout=timeout)
        c.resume=resume
        self.assertEqual(bridge.resume_project(c,timeout=600)['state'],'fixture_load_started')
        with self.assertRaises(FileExistsError):bridge.resume_project(c,timeout=600)
        c.session['state']='fixture_load_started'
        with self.assertRaises(lifecycle.LifecycleError):bridge.resume_project(c,timeout=600)

    def test_public_attach_captures_one_manifest_then_reuses_nested_validation(self):
        with patch.object(p,'validate_manifest',wraps=p.validate_manifest) as validate:
            c=self.attach()
        ordinary=[call.args[0]for call in validate.call_args_list if type(call.args[0])is dict]
        self.assertEqual(len(ordinary),1)
        self.assertEqual(ordinary[0],self.m)
        self.assertEqual(c.session['isolatedManifestSHA256'],p.fingerprint(self.m))
        # A cached manifest cannot cache or excuse a changed receipt/CAS identity.
        context=p.validated_manifest(self.m);bad={**self.receipt,'attemptId':'d'*32}
        with self.assertRaises(ValueError):bridge.validate_fixture(context,self.owner,self.proof,self.spec,bad,now=fixtures.NOW)

    def test_cli_accepts_real_timeout_strings_and_rejects_invalid_durations(self):
        base=['start','--manifest','m.json','--evidence-dir',self.temp.name]
        self.assertEqual(bridge.parser().parse_args(base+['--timeout','600']).timeout,600)
        for value in ['nan','inf','-1','0','wrong']:
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):bridge.parser().parse_args(base+['--timeout',value])

    def test_cli_mutations_require_explicit_cutoff_and_desktop_lease_without_connecting(self):
        mpath=Path(self.temp.name)/'manifest.json';mpath.write_text(json.dumps(self.m))
        args=['start','--manifest',str(mpath),'--evidence-dir',self.temp.name]
        with patch.object(bridge,'DesktopRunner') as transport:
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):bridge.main(args)
            transport.assert_not_called()


if __name__=='__main__':unittest.main()

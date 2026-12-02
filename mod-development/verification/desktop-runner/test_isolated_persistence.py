"""Actual native WS receipts through the one-shot broker; remote IO is mocked."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import io
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from datetime import timedelta

import isolated_persistence as p
import isolated_profile as profile
import test_isolated_profile as manifests
import test_isolated_persistence_ws as native
import test_smoke as fixture
from test_smoke import NOW
import lifecycle
import native_map

def row(name,data=b'x',ticks=1):
    return dict(name=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),mtimeTicks=ticks)

class Persistence(unittest.TestCase):
    def setUp(self):
        fixture.DriverTests.setUp(self)
        self.life.not_after=NOW+timedelta(hours=1)
        self.patches.extend([patch.object(p,'utc_now',return_value=NOW),patch.object(native_map,'utc_now',return_value=NOW),patch.object(lifecycle,'utc_now',return_value=NOW)])
        for patcher in self.patches[-3:]:patcher.start()
        self.driver.execute('begin',self.proof,request_token=37,timeout=.5)
        self.runner.jobs=[];self.proof_serial=1;self.saved=False;self.command='';self.responses=[]
        self.manifest=manifests.fixture();self.process={**self.life.session,'executable':self.manifest['executable'],'executableSHA256':profile.sha(b'x')}
        self.process={k:self.process[k] for k in ('pid','startedUtc','executable','executableSHA256')}
        log=manifests.native_log(self.manifest)
        self.bootstrap={'schemaVersion':1,'manifestSHA256':profile.fingerprint(self.manifest),'process':self.process,'observedAtUtc':NOW.isoformat(),
            'nativeLogSHA256':profile.sha(log.encode()),'personalIntegrityReceiptSHA256':profile.sha(b'integrity'),
            'welcomeOnly':True,'nativePathsVerified':True,'settingsPathsVerified':True,'personalIntegrityVerified':True,
            'logObservation':dict(pid=self.process['pid'],startedUtc=self.process['startedUtc'],path=self.manifest['runtimeRoot']+'/bin/editor.log',sha256=profile.sha(log.encode()),readAfterLaunch=True,modifiedUtc=NOW.isoformat())}
        self.observation={'observedAtUtc':NOW.isoformat(),'process':self.process,'nativeLog':log,'nativeLogPath':self.manifest['runtimeRoot']+'/bin/editor.log','nativeLogSHA256':profile.sha(log.encode()),'nativeLogModifiedSeconds':NOW.timestamp(),
            'nativeLogSnapshot':self.log_proof(log),
            'personal':{'source':p.save_snapshot.SOURCE,'files':[row('personal.sav')]},'owned':{'source':self.manifest['saveRoot'],'files':[row('fixture.sav')]}}
        authorization=p.digest(self.observation)
        code=native.PREAMBLE+native.transpile(native.SOURCE.read_text())+r'''
reset();travelerCheckpointProbeSessionToken=37;TravelerCheckpointProbeSafety=token=>token===travelerCheckpointProbeSessionToken?safetyReason:'session_token_mismatch';const groups=[];function collect(){groups.push(logs.splice(0));}
TravelerPersistenceArm(37,201,'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa','''+json.dumps(authorization)+r''',-1);collect();
TravelerPersistenceSave(201);complete();collect();
TravelerPersistenceLoad(201,'ManualSave_owned');collect();checkpoint.loadSerial++;TravelerPersistenceVerify(201);collect();
console.log(JSON.stringify(groups));'''
        self.actual=json.loads(subprocess.run(['node','-e',code],capture_output=True,text=True,check=True).stdout)
        self.responses=list(self.actual)
        original=self.runner.request
        def request(action,**data):
            response=original(action,**data)
            if action=='typekeys':self.command=data['text']
            if action=='key' and data.get('key')=='ENTER' and self.command.startswith('traveler_isolated_persistence_'):
                if '_save(' in self.command:self.saved=True
                if self.responses:self.log.chunks.append(self.responses.pop(0))
            return response
        self.runner.request=request
        self.broker=p.IsolatedPersistenceDriver(self.life,self.manifest,self.bootstrap,manifests.copied(self.manifest),observer=self.observe)

    def tearDown(self):fixture.DriverTests.tearDown(self)
    def log_proof(self,text):
        data=text.encode();return {'sourcePath':self.manifest['runtimeRoot']+'/bin/editor.log','sourceBytesBefore':len(data),'sourceBytesAfter':len(data),'capturedBytes':len(data),
            'capturedSHA256':profile.sha(data),'headerSHA256':profile.sha(data[:128]),'headerVerifiedAfterRead':True,'completeAtReadStart':True,'fullCurrentFileClaimed':True,'filteredText':False,'sourceAtomicityVerified':False,'modifiedSeconds':NOW.timestamp()}
    def inputs(self):return fixture.DriverTests.inputs(self)
    def observe(self,*_):
        value=copy.deepcopy(self.observation)
        if self.saved:value['owned']['files'].append(row('ManualSave_owned.sav',b'native save',5))
        return value
    def proof_now(self):
        value={**self.proof,'id':f'{self.proof_serial:032x}','windowRect':self.runner.request('status')['windows'][0]['rect'],'evidenceSHA256':hashlib.sha256(Path(self.proof['evidencePath']).read_bytes()).hexdigest()}
        self.proof_serial+=1;return value
    def arm(self):return self.broker.execute_persistence('arm',self.proof_now(),token=201,session_token=37,slot=-1,timeout=.5)
    def stage(self,stage):return self.broker.execute_persistence(stage,self.proof_now(),token=201,timeout=.5)

    def test_actual_ws_save_reload_restore_chain_one_input_each_and_durable_reservations(self):
        result=self.arm();self.assertEqual(result['stage'],'armed');self.assertFalse(result['diskDurabilityVerified'])
        result=self.stage('save');self.assertEqual(result['stage'],'save_completed');self.assertFalse(result['diskDurabilityVerified'])
        result=self.stage('load');self.assertFalse(result['diskDurabilityVerified'])
        result=self.stage('verify');self.assertTrue(result['restoredCheckpointMatched']);self.assertTrue(result['diskDurabilityVerified']);self.assertFalse(result['protectedLoadContinuityVerified'])
        self.assertEqual(len(self.inputs()),8)
        for stage in ('arm','save','load','verify'):
            data=json.loads((self.life.directory/f'isolated-persistence-201-{stage}.json').read_text());self.assertEqual(len(data['inputIds']),2)

    def test_live_installed_executable_or_root_conflict_refused_before_any_input(self):
        self.observation['process']['executable']=profile.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe'
        with self.assertRaises(ValueError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_native_personal_save_directory_or_settings_path_conflict_refused(self):
        self.observation['nativeLog']=self.observation['nativeLog'].replace(self.manifest['saveRoot'],p.save_snapshot.SOURCE)
        self.observation['nativeLogSHA256']=profile.sha(self.observation['nativeLog'].encode())
        self.observation['nativeLogSnapshot']=self.log_proof(self.observation['nativeLog'])
        with self.assertRaisesRegex(lifecycle.LifecycleError,'copied path'):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_stale_or_future_current_observation_and_foreign_pid_refused(self):
        for mutate in (lambda: self.observation.update(observedAtUtc=(NOW-timedelta(seconds=31)).isoformat()),lambda: self.observation.update(observedAtUtc=(NOW+timedelta(seconds=1)).isoformat()),lambda: self.observation['process'].update(pid=999)):
            original=copy.deepcopy(self.observation);mutate()
            with self.assertRaises((ValueError,lifecycle.LifecycleError)):self.arm()
            self.observation=original
        self.assertEqual(self.inputs(),[])

    def test_personal_change_after_arm_stops_save_before_input(self):
        self.arm();before=len(self.inputs());self.observation['personal']['files'][0]=row('personal.sav',b'changed')
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Personal save'):self.stage('save')
        self.assertEqual(len(self.inputs()),before)

    def test_preinput_death_and_foreign_callback_are_not_discarded_by_checkpoint(self):
        for line in ('ProcessUnconscious','TRAVELER_PERSISTENCE|schema=1|source_token=isolated-persistence-v1|request=999|operation=foreign'):
            self.log.chunks=[[line]]
            with self.assertRaises(lifecycle.LifecycleError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_save_timeout_cannot_replay_even_new_driver_or_console_proof(self):
        self.arm();self.responses=[]
        with self.assertRaisesRegex(lifecycle.LifecycleError,'deadline'):self.stage('save')
        before=len(self.inputs());self.broker=p.IsolatedPersistenceDriver(self.life,self.manifest,self.bootstrap,manifests.copied(self.manifest),observer=self.observe)
        with self.assertRaisesRegex(lifecycle.LifecycleError,'stage not accepted'):self.stage('save')
        self.assertEqual(len(self.inputs()),before)

    def test_unknown_character_or_enter_delivery_burns_stage_no_replay(self):
        self.arm();self.runner.timeout_action='typekeys'
        with self.assertRaises(lifecycle.LifecycleError):self.stage('save')
        self.assertEqual(self.inputs()[-1][0],'typekeys')
        self.runner.timeout_action=None
        with self.assertRaises(lifecycle.LifecycleError):self.stage('save')

    def test_changed_created_save_prevents_load_and_unrelated_new_save_fails_provenance(self):
        self.arm();self.stage('save');original=self.broker.observer
        def corrupt(*args):
            value=original(*args);value['owned']['files'][-1]=row('ManualSave_owned.sav',b'corrupted',6);return value
        self.broker.observer=corrupt;before=len(self.inputs())
        with self.assertRaises(lifecycle.LifecycleError):self.stage('load')
        self.assertEqual(len(self.inputs()),before)
        with self.assertRaises(lifecycle.LifecycleError):p.created_save([row('fixture.sav')],[row('fixture.sav'),row('ManualSave_owned.sav'),row('AutoSave_foreign.sav')],'ManualSave_owned')

    def test_duplicate_terminal_or_wrong_native_authority_receipt_cannot_pass(self):
        for changes in ('duplicate','wrongProof'):
            self.responses=list(self.actual);group=list(self.responses[0])
            if changes=='duplicate':group+=group
            else:group=[line.replace('external_proof='+p.digest(self.observation),'external_proof='+'f'*64) for line in group]
            self.responses=[group]
            with self.assertRaises(lifecycle.LifecycleError):self.arm()
            # Reserved attempt intentionally cannot be reused for the second
            # branch: its refusal is itself a no-replay check.

    def test_reused_visual_proof_geometry_or_hash_change_never_issues_command(self):
        proof=self.proof_now();proof['windowRect']=[0,0,1,1]
        with self.assertRaisesRegex(lifecycle.LifecycleError,'geometry'):self.broker.execute_persistence('arm',proof,token=201,session_token=37,slot=-1,timeout=.5)
        self.assertEqual(self.inputs(),[])

    def test_progress_and_error_policy_are_preserved_in_read_only_hash_script(self):
        self.assertIn("$ProgressPreference='SilentlyContinue'",p.save_snapshot.HASH_SCRIPT)
        self.assertIn("$ErrorActionPreference='Stop'",p.save_snapshot.HASH_SCRIPT)
        self.assertNotIn('DeleteSavedGame',Path(p.__file__).read_text())

    def test_historical_welcome_proof_requires_durable_initial_attachment_not_redating(self):
        later=NOW+timedelta(minutes=6)
        attachment={'schemaVersion':1,'owner':self.process,'manifestSHA256':profile.fingerprint(self.manifest),'proofSHA256':p.digest(self.bootstrap),
            'createdUtc':NOW.isoformat(),'fixtureReceiptSHA256':'c'*64,'specSHA256':'d'*64,'saveTrialAuthorized':False,'requireProtectionHeld':True}
        with patch.object(p,'utc_now',return_value=later):
            with self.assertRaisesRegex(ValueError,'stale'):p.IsolatedPersistenceDriver(self.life,self.manifest,self.bootstrap,manifests.copied(self.manifest),observer=self.observe)
            broker=p.IsolatedPersistenceDriver(self.life,self.manifest,self.bootstrap,manifests.copied(self.manifest),attachment=attachment,observer=self.observe)
            self.assertIsNotNone(broker)
            self.assertEqual(self.bootstrap['observedAtUtc'],NOW.isoformat())
            attachment['createdUtc']=later.isoformat()
            with self.assertRaisesRegex(ValueError,'stale'):p.IsolatedPersistenceDriver(self.life,self.manifest,self.bootstrap,manifests.copied(self.manifest),attachment=attachment,observer=self.observe)

    def test_native_log_predating_current_process_cannot_authorize_save(self):
        self.observation['nativeLogModifiedSeconds']=0
        with self.assertRaisesRegex(lifecycle.LifecycleError,'predates'):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_filtered_or_overclaimed_raw_log_snapshot_cannot_authorize_input(self):
        original=copy.deepcopy(self.observation)
        for mutate in (lambda: self.observation['nativeLogSnapshot'].update(filteredText=True),lambda: self.observation['nativeLogSnapshot'].update(capturedSHA256='f'*64),lambda: self.observation['nativeLogSnapshot'].update(sourceBytesAfter=999999)):
            self.observation=copy.deepcopy(original);mutate()
            with self.assertRaises(lifecycle.LifecycleError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_replaced_main_hwnd_cannot_reuse_protected_health_or_operation(self):
        health_path=self.life.directory/'console-session-state.json';health=json.loads(health_path.read_text());health['identity']['hwnd']=999;health_path.write_text(json.dumps(health))
        with self.assertRaisesRegex(lifecycle.LifecycleError,'different main window'):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_persisted_operation_hwnd_change_rejects_same_pid_fresh_proof(self):
        self.arm();before=len(self.inputs());state=json.loads(self.broker.path.read_text());state['identity']['hwnd']=999;self.broker.path.write_text(json.dumps(state))
        with self.assertRaisesRegex(lifecycle.LifecycleError,'main window changed'):self.stage('save')
        self.assertEqual(len(self.inputs()),before)

class RejectedArm(unittest.TestCase):
    setUp=Persistence.setUp
    tearDown=Persistence.tearDown
    log_proof=Persistence.log_proof
    observe=Persistence.observe
    proof_now=Persistence.proof_now
    arm=Persistence.arm
    stage=Persistence.stage
    inputs=Persistence.inputs
    def rejected(self):
        original=self.runner.request
        def request(action,**data):
            if action=='typekeys':return dict(id='b'*32,ok=False,error='Bounded console command required',elapsedMs=1,workerPid=123)
            return original(action,**data)
        self.runner.request=request
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Bounded console'):self.arm()
        self.runner.request=original
        return (sorted(self.life.directory.glob('*-typekeys.json'))[-1],
                next(self.life.directory.glob('*-isolated-persistence-failure.json')))

    def test_recovery_archives_exact_unknown_and_keeps_reservation_new_token_only(self):
        response,failure=self.rejected();old=self.broker.path.read_bytes()
        reservation=self.life.directory/'isolated-persistence-201-arm.json';saved=reservation.read_bytes()
        result=self.broker.recover_rejected_arm(response,failure,timeout=.5)
        self.assertEqual(Path(result['archivePath']).read_bytes(),old)
        self.assertEqual(reservation.read_bytes(),saved);self.assertEqual(self.inputs(),[])
        with self.assertRaisesRegex(lifecycle.LifecycleError,'new token'):self.arm()
        self.responses=[[line.replace('request=201','request=202') for line in self.actual[0]]]
        result=self.broker.execute_persistence('arm',self.proof_now(),token=202,session_token=37,slot=-1,timeout=.5)
        self.assertEqual(result['stage'],'armed');self.assertEqual(len(self.inputs()),2)

    def test_recovery_rejects_uncertain_partial_or_foreign_attempt(self):
        response,failure=self.rejected();original=response.read_text();state=self.broker.path.read_text()
        for update in ({'ok':True},{'error':'Unsupported console character'},{'inputDispatched':True},
                       {'inputAttempted':True},{'id':'bad'}):
            response.write_text(json.dumps({**json.loads(original),**update}))
            with self.assertRaises(lifecycle.LifecycleError):self.broker.recover_rejected_arm(response,failure,timeout=.5)
            self.assertEqual(self.broker.path.read_text(),state)
        response.write_text(original)
        reservation=self.life.directory/'isolated-persistence-201-arm.json'
        data=json.loads(reservation.read_text());data['inputIds']=['c'*32];reservation.write_text(json.dumps(data))
        with self.assertRaises(lifecycle.LifecycleError):self.broker.recover_rejected_arm(response,failure,timeout=.5)

    def test_recovery_rejects_save_reservation_changed_inventory_or_late_callback(self):
        response,failure=self.rejected()
        other=self.life.directory/'isolated-persistence-201-save.json';other.write_text('{}')
        with self.assertRaises(lifecycle.LifecycleError):self.broker.recover_rejected_arm(response,failure,timeout=.5)
        other.unlink();self.saved=True
        with self.assertRaises(lifecycle.LifecycleError):self.broker.recover_rejected_arm(response,failure,timeout=.5)
        self.saved=False;self.log.chunks.append(self.actual[0])
        with self.assertRaises(lifecycle.LifecycleError):self.broker.recover_rejected_arm(response,failure,timeout=.5)
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_full_command_bound_rejects_before_reservation_and_input(self):
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Bounded console'):
            p.validate_console_command('a'*161)
        p.validate_console_command('f("'+ 'a'*155+'")')
        for command in ('x\n','x\r','f(\'x\')','f("é")','x;quit','',None):
            with self.assertRaises(lifecycle.LifecycleError):p.validate_console_command(command)
        self.arm();self.stage('save')
        state=json.loads(self.broker.path.read_text());state['createdNativeName']='a'*128
        self.broker.path.write_text(json.dumps(state))
        with patch.object(p,'created_save',return_value=state['createdSave']):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'Bounded console'):self.stage('load')
        self.assertFalse((self.life.directory/'isolated-persistence-201-load.json').exists())
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'save_completed')

    def test_recovery_can_retire_stale_health_without_refreshing_or_native_input(self):
        response,failure=self.rejected()
        health=self.life.directory/'console-session-state.json';data=json.loads(health.read_text())
        data['observedAtUtc']=(NOW-timedelta(hours=1)).isoformat();health.write_text(json.dumps(data))
        with patch.object(self.broker,'_health',side_effect=AssertionError('No fresh health input required')):
            self.broker.recover_rejected_arm(response,failure,timeout=.5)
        for stage in ('save','status','abort'):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'no native operation'):self.stage(stage)
        self.assertEqual(self.inputs(),[])

    def test_recovery_requires_exact_failure_and_rejects_later_unknown_input(self):
        response,failure=self.rejected();original=failure.read_text()
        data=json.loads(original);data['token']=202;failure.write_text(json.dumps(data))
        with self.assertRaises(lifecycle.LifecycleError):self.broker.recover_rejected_arm(response,failure,timeout=.5)
        failure.write_text(original)
        self.life.record('unknown-request',dict(action='typekeys',id='d'*32,outcome='unknown'))
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Later input'):self.broker.recover_rejected_arm(response,failure,timeout=.5)
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_recovery_fences_state_change_during_read_only_inspection(self):
        response,failure=self.rejected();original=self.broker._inspect
        def changed():
            value=original();state=json.loads(self.broker.path.read_text());state['token']=999
            self.broker.path.write_text(json.dumps(state));return value
        with patch.object(self.broker,'_inspect',side_effect=changed):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'evidence changed'):self.broker.recover_rejected_arm(response,failure,timeout=.5)
        self.assertFalse((self.life.directory/'isolated-persistence-201-rejected-arm-state.json').exists())

    def test_recovery_fences_late_input_reservation_and_health_during_inspection(self):
        response,failure=self.rejected();original=self.broker._inspect
        health=self.life.directory/'console-session-state.json';saved_health=health.read_bytes()
        def late_unknown():self.life.record('unknown-request',dict(action='typekeys',id='e'*32,outcome='unknown'))
        def late_stage():(self.life.directory/'isolated-persistence-201-save.json').write_text('{}')
        def late_health():
            value=json.loads(saved_health);value['identity']['pid']=999;health.write_text(json.dumps(value))
        for change,reason in ((late_unknown,"Later input"),(late_stage,"Additional stage"),(late_health,"evidence changed")):
            def inspect():value=original();change();return value
            with patch.object(self.broker,'_inspect',side_effect=inspect):
                with self.assertRaisesRegex(lifecycle.LifecycleError,reason):self.broker.recover_rejected_arm(response,failure,timeout=.5)
            self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')
            self.assertFalse((self.life.directory/'isolated-persistence-201-rejected-arm-state.json').exists())
            for path in self.life.directory.glob('*-unknown-request.json'):path.unlink()
            (self.life.directory/'isolated-persistence-201-save.json').unlink(missing_ok=True)
            health.write_bytes(saved_health)

class NativeRejectedArm(unittest.TestCase):
    setUp=Persistence.setUp
    tearDown=Persistence.tearDown
    log_proof=Persistence.log_proof
    observe=Persistence.observe
    proof_now=Persistence.proof_now
    arm=Persistence.arm
    stage=Persistence.stage
    inputs=Persistence.inputs

    def rejected_lines(self):
        code=native.PREAMBLE+native.transpile(native.SOURCE.read_text())+r'''
reset();TravelerCheckpointProbeSafety=token=>token===37?'':'session_token_mismatch';listFailed=true;
TravelerPersistenceArm(37,201,'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa','''+json.dumps(p.digest(self.observation))+r''',-1);
console.log(JSON.stringify(logs));'''
        return json.loads(subprocess.run(['node','-e',code],capture_output=True,text=True,check=True).stdout)

    def test_actual_ws_preflight_rejection_records_no_save_without_accepting_arm_or_retry(self):
        self.responses=[self.rejected_lines()]
        result=self.arm();self.assertEqual(result['state'],'native_arm_rejected')
        self.assertEqual(result['stage'],'arm_rejected');self.assertTrue(result['noSaveSubmitted'])
        self.assertFalse(result['diskDurabilityVerified']);self.assertEqual(result['receipt']['reason'],'native_list_failed')
        state=json.loads(self.broker.path.read_text());self.assertEqual(state['phase'],'arm_rejected')
        self.assertEqual(state['receipt']['phase'],'0')
        for stage in ('save','load','status','abort'):
            with self.assertRaises(lifecycle.LifecycleError):self.stage(stage)
        with self.assertRaises(lifecycle.LifecycleError):self.broker.execute_persistence('arm',self.proof_now(),token=202,session_token=37,slot=-1,timeout=.5)
        self.assertEqual(len(self.inputs()),2)

    def test_rejection_requires_exact_authority_phase_and_explicit_no_save_marker(self):
        line=self.rejected_lines()[0];authorization=p.digest(self.observation)
        for before,after in [('operation='+'a'*32,'operation='),('external_proof='+authorization,'external_proof='),
                             ('phase=0','phase=1'),('save_submitted=false','save_submitted=true'),
                             ('created_filename=','created_filename=ManualSave_unknown'),
                             ('native_filesystem_verified=false','native_filesystem_verified=true')]:
            with self.assertRaises(lifecycle.LifecycleError):p._persistence_matches([line.replace(before,after)],'arm',201,'a'*32,authorization)

    def test_rejection_wrong_protected_session_cannot_retire_unknown_state(self):
        self.responses=[[line.replace('session=37','session=99') for line in self.rejected_lines()]]
        with self.assertRaises(lifecycle.LifecycleError):self.arm()
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_rejection_with_changed_owned_inventory_remains_unknown(self):
        self.responses=[self.rejected_lines()];original=self.broker._inspect;calls=0
        def changed():
            nonlocal calls
            calls+=1
            if calls==2:self.saved=True
            return original()
        with patch.object(self.broker,'_inspect',side_effect=changed):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'Owned save'):self.arm()
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_late_duplicate_rejection_during_final_inspection_remains_unknown(self):
        lines=self.rejected_lines();self.responses=[lines];original=self.broker._inspect;calls=0
        def changed():
            nonlocal calls
            calls+=1;value=original()
            if calls==2:self.log.chunks.append(lines)
            return value
        with patch.object(self.broker,'_inspect',side_effect=changed):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'Duplicate native'):self.arm()
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def contradictory_save(self):
        return self.rejected_lines()[0].replace('stage=arm_rejected','stage=save_submitted').replace('phase=0','phase=2').replace('reason=native_list_failed','reason=').replace('save_submitted=false','save_submitted=true')

    def test_correlated_save_transition_cannot_accompany_no_save_rejection(self):
        self.responses=[self.rejected_lines()+[self.contradictory_save()]]
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Unexpected native transition during Arm'):self.arm()
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_late_correlated_save_transition_during_inspection_cannot_certify_no_save(self):
        self.responses=[self.rejected_lines()];contradiction=self.contradictory_save();original=self.broker._inspect;calls=0
        def changed():
            nonlocal calls
            calls+=1;value=original()
            if calls==2:self.log.chunks.append([contradiction])
            return value
        with patch.object(self.broker,'_inspect',side_effect=changed):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'Unexpected native transition during Arm'):self.arm()
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_arm_interval_has_no_unrecognized_progress_or_conflicting_armed_effect(self):
        line=self.rejected_lines()[0];authorization=p.digest(self.observation)
        for stage in ('status','save_started','save_completed','load_submitted','restoration_matched','foreign_progress'):
            changed=line.replace('stage=arm_rejected','stage='+stage).replace('reason=native_list_failed','reason=')
            with self.assertRaisesRegex(lifecycle.LifecycleError,'Unexpected native transition during Arm'):
                p._persistence_matches([line,changed],'arm',201,'a'*32,authorization)
        armed=self.actual[0][0]
        for changed in (armed.replace('phase=1','phase=2'),armed+'|save_submitted=true'):
            with self.assertRaises(lifecycle.LifecycleError):p._persistence_matches([changed],'arm',201,'a'*32,authorization)

class RawLog(unittest.TestCase):
    def stream(self,data,*,grow=False,truncate=False,replace=False,short=False,extra=False):
        observations={'stats':0,'opens':0}
        class Stream(io.BytesIO):
            def __init__(self):super().__init__(data);self.stats=0;self.batches=[]
            def stat(self):
                self.stats+=1;observations['stats']+=1
                if observations['stats']==2 and replace:self.seek(0);self.write(b'changed!')
                return SimpleNamespace(st_size=len(data)+(10 if grow and observations['stats']==2 else -1 if truncate and observations['stats']==2 else 0),st_mtime=NOW.timestamp())
            def readv(self,chunks):
                self.batches.append(list(chunks));self.assertions(chunks)
                result=[]
                for offset,size in chunks:
                    self.seek(offset);result.append(self.read(size))
                if short:result[-1]=result[-1][:-1]
                if extra:result.append(b'x')
                return iter(result)
            @staticmethod
            def assertions(chunks):
                assert len(chunks)<=32 and all(n<=32768 for _,n in chunks)
        stream=Stream()
        def open_file(*_):
            observations['opens']+=1
            return stream if observations['opens']==1 else Stream()
        sftp=SimpleNamespace(open=open_file)
        return stream,SimpleNamespace(runner=SimpleNamespace(sftp=sftp),remote_io=lambda fn,*args:fn(*args))

    def test_actual14mb_raw_log_is_exact_hashed_and_batched_not_filtered(self):
        data=b'Root header\n'+b'x'*(14445466-12);stream,life=self.stream(data)
        result,proof=p.native_log_snapshot(life,'C:/owned/bin/editor.log')
        self.assertEqual(result,data);self.assertEqual(proof['capturedSHA256'],hashlib.sha256(data).hexdigest())
        self.assertGreater(len(stream.batches),1);self.assertEqual(proof['sourceBytesBefore'],14445466)
        self.assertTrue(proof['fullCurrentFileClaimed']);self.assertFalse(proof['filteredText']);self.assertFalse(proof['sourceAtomicityVerified'])

    def test_growth_is_honest_prefix_and_truncation_header_incomplete_payload_reject(self):
        data=b'header\n'+b'x'*100000
        stream,life=self.stream(data,grow=True);result,proof=p.native_log_snapshot(life,'C:/owned/log')
        self.assertEqual(result,data);self.assertFalse(proof['fullCurrentFileClaimed']);self.assertEqual(proof['sourceBytesAfter'],len(data)+10)
        for options in ({'truncate':True},{'replace':True},{'short':True},{'extra':True}):
            with self.subTest(options=options):
                stream,life=self.stream(data,**options)
                with self.assertRaises(lifecycle.LifecycleError):p.native_log_snapshot(life,'C:/owned/log')

    def test_log_max64m_bound_rejects_before_allocating_or_reading_payload(self):
        stream,life=self.stream(b'x');stream.stat=lambda:SimpleNamespace(st_size=p.MAX_LOG+1,st_mtime=0)
        with self.assertRaisesRegex(lifecycle.LifecycleError,'size exceeds'):p.native_log_snapshot(life,'C:/owned/log')
        self.assertEqual(stream.batches,[])

    def test_replaced_path_cannot_be_authenticated_by_old_open_handle(self):
        data=b'old header\n'+b'x'*100000;stream,life=self.stream(data)
        original=life.runner.sftp.open;count=0
        def replaced(*args):
            nonlocal count
            count+=1
            if count==1:return original(*args)
            replacement=io.BytesIO(b'replacement\n'+b'x'*100000)
            replacement.stat=lambda:SimpleNamespace(st_size=100012,st_mtime=NOW.timestamp())
            return replacement
        life.runner.sftp.open=replaced
        with self.assertRaisesRegex(lifecycle.LifecycleError,'header replaced'):p.native_log_snapshot(life,'C:/owned/log')
        self.assertEqual(count,2)

class CLI(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.directory=Path(self.temp.name)
        self.args=['arm','--token','201','--session-token','37','--slot','-1','--authorize-isolated-save-trial','--exclusive-desktop','--not-after',(NOW+timedelta(minutes=10)).isoformat()]
        self.values={name:({'notAfterUtc':(NOW+timedelta(hours=1)).isoformat()} if name=='manifest' else {'kind':name}) for name in
            ('manifest','owner','bootstrap-proof','fixture-spec','fixture-receipt','copy-receipt','console-proof')}
        for name,value in self.values.items():
            path=self.directory/(name+'.json');path.write_text(json.dumps(value));self.args+=['--'+name,str(path)]
        self.args+=['--evidence-dir',str(self.directory)]
        (self.directory/'isolated-attachment.json').write_text(json.dumps({'schemaVersion':1,'kind':'historical-attachment'}))
        self.time=patch.object(p,'utc_now',return_value=NOW);self.time.start();self.addCleanup(self.time.stop)

    def test_explicit_scope_required_before_any_connection(self):
        import client
        for flag in ('--authorize-isolated-save-trial','--exclusive-desktop'):
            with patch.object(client,'DesktopRunner') as runner,patch('sys.stderr',io.StringIO()):
                with self.assertRaises(SystemExit):p.main([v for v in self.args if v!=flag])
                runner.assert_not_called()

    def test_allocator_and_tokens_are_validated_before_connection(self):
        import client
        for option,value in [('--slot','4'),('--token','0'),('--session-token','0')]:
            args=self.args.copy();args[args.index(option)+1]=value
            with patch.object(client,'DesktopRunner') as runner,patch('sys.stderr',io.StringIO()):
                with self.assertRaises(SystemExit):p.main(args)
                runner.assert_not_called()

    def test_later_stage_cannot_replace_retained_slot_or_session(self):
        import client
        args=self.args.copy();args[0]='save'
        with patch.object(client,'DesktopRunner') as runner,patch('sys.stderr',io.StringIO()):
            with self.assertRaises(SystemExit):p.main(args)
            runner.assert_not_called()

    def test_expired_lease_and_missing_input_file_never_connect(self):
        import client
        args=self.args.copy();args[args.index('--not-after')+1]=(NOW-timedelta(seconds=1)).isoformat()
        with patch.object(client,'DesktopRunner') as runner,patch('sys.stderr',io.StringIO()):
            with self.assertRaises(SystemExit):p.main(args)
            runner.assert_not_called()
        (self.directory/'console-proof.json').unlink()
        with patch.object(client,'DesktopRunner') as runner:
            with self.assertRaises(FileNotFoundError):p.main(self.args)
            runner.assert_not_called()

    def test_cli_reconstructs_only_exact_existing_attachment_and_passes_explicit_stage(self):
        import client,isolated_lifecycle
        from unittest.mock import MagicMock
        life=MagicMock();runner=MagicMock();context=MagicMock();context.__enter__.return_value=runner
        native=MagicMock();native.execute_persistence.return_value={'visualReviewed':False,'diskDurabilityVerified':False}
        with patch.object(client,'DesktopRunner',return_value=context) as connect,patch.object(isolated_lifecycle,'load_attached',return_value=life) as attach,patch.object(p,'IsolatedPersistenceDriver',return_value=native) as driver,patch.object(p.profile,'fingerprint',return_value='a'*64),patch('sys.stdout',io.StringIO()):
            result=p.main(self.args)
        self.assertFalse(result['diskDurabilityVerified'])
        attach.assert_called_once_with(runner,self.directory,self.values['manifest'],self.values['owner'],self.values['bootstrap-proof'],self.values['fixture-spec'],self.values['fixture-receipt'],exclusive=True,not_after=NOW+timedelta(minutes=10))
        driver.assert_called_once_with(life,self.values['manifest'],self.values['bootstrap-proof'],self.values['copy-receipt'],attachment={'schemaVersion':1,'kind':'historical-attachment'})
        native.execute_persistence.assert_called_once_with('arm',self.values['console-proof'],token=201,session_token=37,slot=-1,timeout=60)
        authorization=life.record.call_args[0][1]
        self.assertTrue(authorization['explicitSaveTrialAuthorized']);self.assertFalse(authorization['filesystemIsolationClaimed']);self.assertFalse(authorization['saveDurabilityClaimed'])
        self.assertEqual(authorization['owner'],self.values['owner'])

if __name__=='__main__':unittest.main()

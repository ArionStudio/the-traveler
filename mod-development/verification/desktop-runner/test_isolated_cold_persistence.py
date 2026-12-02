"""Schema2 broker uses real historical attachment validation; OS reads are mocked."""
import copy
import json
import re
import subprocess
from datetime import timedelta
from unittest.mock import patch
import unittest

import isolated_persistence as p
import isolated_relaunch as cold
import isolated_profile as profile
import lifecycle
import native_map
import smoke
import test_isolated_relaunch as relaunch_tests
import test_isolated_persistence as ordinary
from test_isolated_profile import NOW

class ColdPersistence(unittest.TestCase):
    inputs=ordinary.Persistence.inputs
    proof_now=ordinary.Persistence.proof_now
    log_proof=ordinary.Persistence.log_proof
    arm=ordinary.Persistence.arm
    stage=ordinary.Persistence.stage

    def setUp(self):
        ordinary.Persistence.setUp(self)
        prior=relaunch_tests.RelaunchTests();prior.setUp();self.addCleanup(prior.temp.cleanup)
        self.spec=copy.deepcopy(prior.spec)
        self.owner={**self.process,'operationId':self.manifest['operationId'],'relaunchAttemptId':self.spec['attemptId'],'manifestSHA256':profile.fingerprint(self.manifest)}
        self.created=NOW+timedelta(minutes=2);self.current=NOW+timedelta(hours=2,minutes=30)
        self.historical_profile=dict(prior.inventory,process=self.process,observedAtUtc=self.created.isoformat(),
            attemptId=self.spec['attemptId'],relaunchSpecSHA256=profile.sha(cold.raw_bytes(self.spec)),
            criticalRuntimeVerified=True,configInventoryVerified=True,projectProbeVerified=True)
        log='\n'.join(self.observation['nativeLog'].splitlines()[:4])
        self.cold_proof=cold.observe_relaunch(self.manifest,self.spec,self.owner,native_log=log,
            log_observation=dict(path=self.observation['nativeLogPath'],pid=self.owner['pid'],startedUtc=self.owner['startedUtc'],sha256=profile.sha(log.encode()),readAfterLaunch=True,modifiedUtc=self.created.isoformat()),
            profile_observation=self.historical_profile,observed_at=self.created,welcome_only=True)
        self.binding=dict(schemaVersion=2,owner=self.owner,createdUtc=self.created.isoformat(),manifestSHA256=profile.fingerprint(self.manifest),
            proofSHA256=cold.digest(self.cold_proof),relaunchSpecSHA256=profile.sha(cold.raw_bytes(self.spec)),profileReceiptSHA256=cold.digest(self.historical_profile),
            initialProofSHA256=self.spec['initialProofSHA256'],settingsEvidencePolicy=self.cold_proof['settingsEvidencePolicy'],saveTrialAuthorized=False,requireProtectionHeld=True)
        self.life.session.update(fixture=self.manifest['fixturePath'],isolatedOperationId=self.manifest['operationId'],isolatedExecutable=self.manifest['executable'],isolatedExecutableSHA256=self.process['executableSHA256'],
            isolatedManifestSHA256=profile.fingerprint(self.manifest),isolatedProofSHA256=cold.digest(self.cold_proof),isolatedSaveRoot=self.manifest['saveRoot'],isolatedSaveTrialAuthorized=False,isolatedRequireProtectionHeld=True,
            isolatedRelaunchAttemptId=self.spec['attemptId'],isolatedRelaunchSpecSHA256=profile.sha(cold.raw_bytes(self.spec)))
        self.life.not_after=profile.utc(self.spec['notAfterUtc']);self.life.persist()
        (self.life.directory/'isolated-relaunch-attachment.json').write_text(json.dumps(self.binding))
        for module in (p,cold,native_map,lifecycle,smoke):
            name='now_utc' if module is cold else 'utc_now';patcher=patch.object(module,name,side_effect=lambda:self.current);patcher.start();self.patches.append(patcher)
        patcher=patch.object(lifecycle,'FIXTURE',self.manifest['fixturePath']);patcher.start();self.patches.append(patcher)
        self.proof['observedAtUtc']=self.current.isoformat()
        health_path=self.life.directory/'console-session-state.json';health=json.loads(health_path.read_text());health['observedAtUtc']=self.current.isoformat();health_path.write_text(json.dumps(health))
        self.observation.update(observedAtUtc=self.current.isoformat(),nativeLog=log,nativeLogSHA256=profile.sha(log.encode()),nativeLogModifiedSeconds=self.current.timestamp())
        self.observation['nativeLogSnapshot']=self.log_proof(log)
        self.observation['coldProfile']=dict(self.historical_profile,observedAtUtc=self.current.isoformat(),freshNativeSettingsReadVerified=False,wholeRuntimeUnchangedVerified=False,saveTrialAuthorized=False)
        self.observation['owned']['files']=[ordinary.row('explicit.sav',b'save')]
        self.broker=self.construct()
        # Actual native receipt digest includes fresh cold profile evidence.
        native=ordinary.native
        code=native.PREAMBLE+native.transpile(native.SOURCE.read_text())+r'''
reset();travelerCheckpointProbeSessionToken=37;TravelerCheckpointProbeSafety=token=>token===37?safetyReason:'session_token_mismatch';const groups=[];function collect(){groups.push(logs.splice(0));}
TravelerPersistenceArm(37,201,'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa','''+json.dumps(p.digest(self.observation))+r''',-1);collect();
TravelerPersistenceSave(201);complete();collect();TravelerPersistenceLoad(201,'ManualSave_owned');collect();checkpoint.loadSerial++;TravelerPersistenceVerify(201);collect();console.log(JSON.stringify(groups));'''
        self.responses=json.loads(subprocess.run(['node','-e',code],capture_output=True,text=True,check=True).stdout)

    def observe(self,*_):
        value=ordinary.Persistence.observe(self)
        if self.saved:value['coldProfile']['files'].append(dict(path='gamesaves/ManualSave_owned.sav',bytes=len(b'native save'),sha256=profile.sha(b'native save'),regular=True,reparsePoint=False))
        return value

    def tearDown(self):ordinary.Persistence.tearDown(self)
    def construct(self,**overrides):
        args=dict(relaunch_spec=self.spec,owner=self.owner,profile_observation=self.historical_profile,
                  authorize_isolated_save_trial=True,observer=self.observe);args.update(overrides)
        return p.ColdIsolatedPersistenceDriver(self.life,self.manifest,self.cold_proof,ordinary.manifests.copied(self.manifest),**args)

    def test_actual_native_chain_after_expired_copy_deadline_keeps_historical_proofs(self):
        self.assertGreater(self.current,profile.utc(self.manifest['notAfterUtc']))
        ordinary.Persistence.test_actual_ws_save_reload_restore_chain_one_input_each_and_durable_reservations(self)
        self.assertEqual(json.loads((self.life.directory/'isolated-relaunch-attachment.json').read_text()),self.binding)
        self.assertFalse(self.life.session['isolatedSaveTrialAuthorized'])

    def test_explicit_trial_flag_required(self):
        with self.assertRaises(ValueError):self.construct(authorize_isolated_save_trial=False)
        self.assertEqual(self.inputs(),[])

    def test_mutated_or_foreign_attachment_and_session_rejected_before_input(self):
        path=self.life.directory/'isolated-relaunch-attachment.json';path.write_text(json.dumps({**self.binding,'proofSHA256':'f'*64}))
        with self.assertRaises(ValueError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_expired_current_lease_rejected_even_with_fresh_observation(self):
        self.current=self.life.not_after
        with self.assertRaises(lifecycle.LifecycleError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_stale_or_foreign_current_profile_and_changed_fixture_rejected(self):
        original=copy.deepcopy(self.observation['coldProfile'])
        for mutate in (lambda v:v.update(observedAtUtc=(self.current-timedelta(seconds=31)).isoformat()),lambda v:v.update(profileRoot=profile.OFFICIAL_ROOT),lambda v:v.update(configInventoryVerified=False),lambda v:v['files'][0].update(sha256='f'*64)):
            self.observation['coldProfile']=copy.deepcopy(original);mutate(self.observation['coldProfile'])
            with self.assertRaises((ValueError,lifecycle.LifecycleError)):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_silent_settings_allowed_only_with_exact_historical_provenance_conflicting_marker_rejected(self):
        self.observation['nativeLog']+="\n[Core] CreateFile failed to open 'C:/foreign/profile.settings' for reading"
        log=self.observation['nativeLog'];self.observation['nativeLogSHA256']=profile.sha(log.encode());self.observation['nativeLogSnapshot']=self.log_proof(log)
        with self.assertRaises(lifecycle.LifecycleError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_native_memory_command_current_paths_and_personal_membership_remain_strict(self):
        ordinary.Persistence.test_personal_change_after_arm_stops_save_before_input(self)

    def test_unknown_save_reservation_survives_new_broker(self):
        self.arm();self.responses=[]
        with self.assertRaises(lifecycle.LifecycleError):self.stage('save')
        before=len(self.inputs());self.broker=self.construct()
        with self.assertRaises(lifecycle.LifecycleError):self.stage('save')
        self.assertEqual(len(self.inputs()),before)

    def test_late_observer_mutation_of_disk_binding_blocks_input(self):
        original=self.broker.observer
        def mutate(*args):
            value=original(*args);self.binding['requireProtectionHeld']=False
            (self.life.directory/'isolated-relaunch-attachment.json').write_text(json.dumps(self.binding));return value
        self.broker.observer=mutate
        with self.assertRaises(ValueError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_live_session_diverges_from_disk_before_target_no_input(self):
        self.life.session['fixtureLoadAttempted']=True
        with self.assertRaises(lifecycle.LifecycleError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_foreign_current_gameplay_process_and_native_memory_command(self):
        log=self.observation['nativeLog'];log=log.replace(log.splitlines()[0], '[Memory] Memory:\tCMD: "'+self.manifest['executable']+'" -forceshadercacheusage')
        self.observation.update(nativeLog=log,nativeLogSHA256=profile.sha(log.encode()),nativeLogSnapshot=self.log_proof(log))
        self.assertIsInstance(p.validate_isolation(self.manifest,self.cold_proof,self.observation,self.life.session,self.current,cold_scope=self.spec),str)
        self.observation['process']['pid']=999
        with self.assertRaises(lifecycle.LifecycleError):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_current_lease_cannot_exceed_cold_spec_without_pinned_renewal(self):
        self.life.not_after+=timedelta(minutes=5);self.life.persist()
        with self.assertRaises(lifecycle.LifecycleError):self.construct()
        self.assertEqual(self.inputs(),[])

    def test_historical_inputs_are_owned_snapshots_and_disk_scope_is_still_checked(self):
        self.spec['saveRoot']='C:/foreign';self.owner['pid']=999
        self.assertEqual(self.broker.cold_spec['saveRoot'],self.manifest['saveRoot'])
        self.assertEqual(self.broker.cold_owner['pid'],self.process['pid'])
        self.broker._cold_authority()

    def test_real_pinned_desktop_renewal_is_only_later_lease_authority(self):
        prior=copy.deepcopy(self.life.session);end=self.life.not_after+timedelta(hours=1)
        window=self.runner.request('status')['windows'][0]
        receipt=dict(schemaVersion=1,kind='same_process_desktop_lease',renewalId='c'*32,exclusiveDesktop=True,
            isolationEvidenceRenewed=False,saveTrialAuthorized=False,requireProtectionHeld=True,launchPerformed=False,inputPerformed=False,pendingReservationsReset=False,
            operationId=self.manifest['operationId'],relaunchAttemptId=self.spec['attemptId'],process=self.process,
            manifestSHA256=profile.fingerprint(self.manifest),relaunchSpecSHA256=profile.sha(cold.raw_bytes(self.spec)),attachmentSHA256=cold.digest(self.binding),
            priorSession=prior,priorSessionSHA256=cold.digest(prior),projectWindow=window,observedAtUtc=self.current.isoformat(),notAfterUtc=end.isoformat())
        folder=self.life.directory/'desktop-renewals';folder.mkdir();(folder/(receipt['renewalId']+'.json')).write_text(json.dumps(receipt))
        self.life.not_after=end;self.life.persist();self.current=profile.utc(self.spec['notAfterUtc'])+timedelta(minutes=5)
        broker=self.construct(desktop_renewal=receipt);broker._cold_authority()
        receipt['saveTrialAuthorized']=True
        with self.assertRaises(ValueError):self.construct(desktop_renewal=receipt)
        self.assertEqual(self.inputs(),[])

    def test_fatal_postinput_tail_overrides_matching_native_receipt_and_burns_attempt(self):
        self.responses[0].append('ProcessUnconscious player_death')
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Unsafe'):self.arm()
        before=len(self.inputs())
        with self.assertRaises(lifecycle.LifecycleError):self.arm()
        self.assertEqual(len(self.inputs()),before)
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_postinspection_death_overrides_verify_success_without_durability_claim(self):
        self.arm();self.stage('save');self.stage('load')
        original=self.broker.observer;calls=0
        def observe(*args):
            nonlocal calls
            value=original(*args);calls+=1
            if calls==2:self.log.chunks.append(["NoSave lock 'player_death'"])
            return value
        self.broker.observer=observe
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Unsafe'):self.stage('verify')
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_explicit_load_loading_markers_do_not_become_fatal_death_markers(self):
        self.arm();self.stage('save')
        self.responses[0].append("NoSave lock 'LoadingScreen'")
        self.assertEqual(self.stage('load')['stage'],'load_submitted')
        self.log.chunks.append(["NoSave lock 'LoadingScreen'"])
        self.assertTrue(self.stage('verify')['diskDurabilityVerified'])

    def test_foreign_protected_session_receipt_after_arm_blocks_acceptance(self):
        self.responses[0].append(ordinary.fixture.native_line(operation='end',token=38,cleanup=True))
        with self.assertRaisesRegex(lifecycle.LifecycleError,'session'):self.arm()
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_intervening_protected_session_receipt_blocks_command_before_input(self):
        self.log.chunks.append([ordinary.fixture.native_line(operation='status',token=38)])
        with self.assertRaisesRegex(lifecycle.LifecycleError,'session'):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_current_profile_owned_save_disagreement_rejects_before_input(self):
        self.observation['coldProfile']['files'].append(dict(path='gamesaves/foreign.sav',bytes=1,sha256=profile.sha(b'x'),regular=True,reparsePoint=False))
        with self.assertRaisesRegex(lifecycle.LifecycleError,'disagree'):self.arm()
        self.assertEqual(self.inputs(),[])

    def test_fresh_profile_must_not_claim_native_settings_read_or_full_runtime_or_save_authority(self):
        for field in ('freshNativeSettingsReadVerified','wholeRuntimeUnchangedVerified','saveTrialAuthorized'):
            self.observation['coldProfile'][field]=True
            with self.assertRaises(lifecycle.LifecycleError):self.arm()
            self.observation['coldProfile'][field]=False
        self.assertEqual(self.inputs(),[])

    def test_read_only_collector_reuses_exact_native_guards_no_welcome_or_input(self):
        script=p.cold_profile_script(self.life,self.manifest,self.spec,self.owner)
        self.assertIn('RelaunchCritical $spec;RelaunchConfig $spec;RelaunchProbe $spec',script)
        self.assertIn('RelaunchTree $spec.profileRoot',script)
        for forbidden in ('AssertRelaunchWelcome','Start-Process','Set-','SaveGame','LoadGame','TravelerDesktop'):
            self.assertNotIn(forbidden,script)
        self.assertIn('AssertColdProcess',script);self.assertIn('AssertDeadline',script)

    def test_read_only_collector_contains_transitive_relaunch_guard_dependencies(self):
        script=p.cold_profile_script(self.life,self.manifest,self.spec,self.owner)
        defined=set(re.findall(r'^function (Relaunch\w+)\(',script,re.M))
        referenced=set(re.findall(r'\b(Relaunch\w+)\s+(?=\$|\()',script))
        self.assertIn('RelaunchOverlays',referenced)
        self.assertEqual(referenced-defined,set())

if __name__=='__main__':unittest.main()

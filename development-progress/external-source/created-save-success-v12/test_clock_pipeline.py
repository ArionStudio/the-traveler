import sys,json,unittest
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
REPO=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
sys.path.insert(0,str(REPO));sys.path.insert(0,str(HERE))
import bootstrap_chain
bootstrap_chain.load_private_modules(HERE)
import isolated_relaunch as r
import isolated_cold_prepare as c
import isolated_persistence as persistence
import test_isolated_relaunch as relaunch
import test_isolated_cold_prepare as coordinator
import test_isolated_cold_persistence as broker
import test_isolated_profile as f

class CoordinatorClock(coordinator.Tests):
    def setUp(self):
        super().setUp()
        self.inventory.update(id='e'*32,attemptId='b'*32)

    def test_live_absence_bridge_is_bound_to_actual_requested_attempt(self):
        self.absence_setup()
        raw=(self.now-timedelta(hours=2)).isoformat()
        self.inventory['observedAtUtc']=raw
        before=r.digest(self.absence)
        self.absence_launch()
        spec=c.load_small(self.root/'spec.json')
        self.assertEqual(spec['absenceClockObservation']['nativeObservedAtUtc'],raw)
        self.assertEqual(spec['absenceClockObservation']['requestId'],'e'*32)
        self.assertEqual(r.digest(spec['observedAbsent']),before)
        calls=[args for action,args in self.runner.calls if action=='inspectIsolatedRelaunch']
        self.assertEqual(len(calls),1)
        self.assertEqual(calls[0]['attemptId'],spec['attemptId'])
        self.assertEqual(spec['absenceClockObservation']['attemptId'],spec['attemptId'])
    def test_fixed_overlay_script_has_only_read_apis_and_exact_scopes(self):
        text=c.observe_overlay_script(self.m)
        for token in ('Start-Process','Remove-Item','Set-Content','Copy-Item','SaveGame','LoadGame'):self.assertNotIn(token,text)
        for path in r.ALL_OVERLAYS:self.assertIn(self.m['runtimeRoot']+'/'+path,text)
        self.assertEqual(text.count('$rows+=ReadFile '),len(r.ALL_OVERLAYS))

    def test_stale_inventory_fails_after_personal_check_without_launch(self):
        # Inventory is a live transport response; stale client capture, rather
        # than skewed remote UTC, must block the launch after later IO.
        calls=0
        def personal(*args):
            nonlocal calls
            calls+=1
            if calls==2:self.now+=timedelta(seconds=121)
            return self.personal
        self.inspect.side_effect=personal
        with self.assertRaisesRegex(ValueError,'client observation stale/future'):self.launch()
        self.stage.assert_not_called()
    def test_live_skewed_inventory_and_current_profile_reach_real_attachment(self):
        raw=(self.now-timedelta(hours=2)).isoformat();self.inventory['observedAtUtc']=raw
        self.launch();self.assertEqual(c.load_small(self.root/'spec.json')['profileObservedAtUtc'],raw)
        self.stack.enter_context(patch.object(c.lifecycle,'FIXTURE',self.m['fixturePath']))
        self.stack.enter_context(patch.object(c.lifecycle,'PROJECT',self.m['project']))
        self.attach.side_effect=self.real_attach
        self.observe()
        proof_path=next(self.root.rglob('proof.json'));proof=c.load_small(proof_path)
        profile=c.load_small(proof_path.parent/'owned-profile-current.json')
        self.assertEqual(profile['observedAtUtc'],raw);self.assertEqual(proof['profileClientObservation']['responseSHA256'],r.digest(profile))
        args,_=self.attached[0] if self.attached else (None,None)
        directory=self.root/'lifecycle';spec=c.load_small(self.root/'spec.json');owner=c.load_small(self.root/'launched.json')
        r._relaunch_attachment(directory,self.m,spec,owner,proof,profile)
        binding=c.load_small(directory/'isolated-relaunch-attachment.json');stored=c.load_small(directory/'session.json')
        r.validate_recorded_relaunch_attachment(self.m,spec,owner,proof,profile,binding,stored)
        proof['profileClientObservation']['receivedAtUtc']=(self.now-timedelta(seconds=121)).isoformat()
        with self.assertRaises(ValueError):r.validate_recorded_relaunch_attachment(self.m,spec,owner,proof,profile,binding,stored)

class ColdProfileClock(broker.ColdPersistence):
    def test_skewed_cold_profile_uses_exact_thirty_second_live_receipt(self):
        value=self.observation['coldProfile'];value['observedAtUtc']=(self.current-timedelta(hours=2)).isoformat();raw=value['observedAtUtc']
        obs=r.observe_profile_inventory(value,attempt_id=self.spec['attemptId'],received_at=self.current,request_started=99.,received_monotonic=100.,action='coldProfile',maximum_seconds=30)
        for current in [100.,129.]:
            with patch.object(r.time,'monotonic',return_value=current):persistence.validate_cold_profile(self.manifest,self.spec,value,self.process,self.current,client_observation=obs)
        self.assertEqual(value['observedAtUtc'],raw)
        for current in [99.,129.01]:
            with patch.object(r.time,'monotonic',return_value=current),self.assertRaises(Exception):persistence.validate_cold_profile(self.manifest,self.spec,value,self.process,self.current,client_observation=obs)
        with self.assertRaises(Exception):persistence.validate_cold_profile(self.manifest,self.spec,value,self.process,self.current,client_observation=obs.receipt())
        with self.assertRaises(Exception):persistence.validate_cold_profile(self.manifest,self.spec,value,self.process,self.current)

if __name__=='__main__':unittest.main()

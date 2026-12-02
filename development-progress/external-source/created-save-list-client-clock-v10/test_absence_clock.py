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
import isolated_persistence as p
import test_isolated_absence as old

class Bridge(old.AbsenceTests):
    def prepare_bridge(self,**change):
        f=self.f
        inventory=dict(f.inventory,id='e'*32,ok=True,attemptId='d'*32,observedAtUtc=(f.clock-timedelta(hours=2)).isoformat())
        inventory.update(change)
        observation=r.observe_profile_inventory(inventory,attempt_id='d'*32,received_at=f.clock,request_started=10.,received_monotonic=11.)
        with patch.object(r.time,'monotonic',return_value=11.):
            return r.prepare_spec(f.m,f.initial,f.stored,self.receipt,inventory,overlays=f.overlays,project_probe=f.probe,
                attempt_id='d'*32,exclusive=True,not_after='2026-10-08T17:00:00Z',now=f.clock,client_observation=observation)
    def test_bridge_preserves_original_clock_fields_and_exact_receipt(self):
        spec=self.prepare_bridge();bridge=spec['absenceClockObservation']
        self.assertEqual(spec['observedAbsent'],self.receipt)
        self.assertEqual(bridge['nativeObservedAtUtc'],spec['profileObservedAtUtc'])
        self.assertEqual(bridge['clientReceivedAtUtc'],self.f.clock.isoformat())
        self.assertEqual(bridge['requestId'],'e'*32);self.assertEqual(bridge['attemptId'],spec['attemptId'])
        self.assertEqual(bridge['clientRequestElapsedSeconds'],1.)
        self.assertNotEqual(bridge['nativeObservedAtUtc'],bridge['clientReceivedAtUtc'])
    def test_success_and_request_and_attempt_provenance_required(self):
        for change in [dict(id=None),dict(id='../escape'),dict(id='f'*31),dict(ok=False),dict(ok=1),dict(attemptId='f'*32)]:
            with self.subTest(change=change),self.assertRaises(ValueError):self.prepare_bridge(**change)
    def test_legacy_spec_unchanged_without_typed_live_observation(self):
        self.assertNotIn('absenceClockObservation',self.spec())
    def test_client_absence_plus_request_elapsed_keeps_original_120_bound(self):
        self.receipt=self.evidence(observed_at=self.f.clock-timedelta(seconds=120))
        with self.assertRaisesRegex(ValueError,'absence-to-inventory'):self.prepare_bridge()
        self.receipt=self.evidence(observed_at=self.f.clock-timedelta(seconds=119))
        self.prepare_bridge()
    def test_read_only_native_extraction_pin_tracks_exact_new_worker(self):
        source=p._native_read_functions()
        self.assertNotIn('function RelaunchClockObservation',source)
        self.assertIn('function RelaunchSameFiles',source)

if __name__=='__main__':unittest.main()

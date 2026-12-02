"""Offline current-controller clock-skew tests, no Windows transport calls."""
import sys,json
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch
from dataclasses import replace
import unittest
HERE=Path(__file__).resolve().parent
REPO=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
sys.path.insert(0,str(REPO));sys.path.insert(0,str(HERE))
import bootstrap_chain
modules=bootstrap_chain.load_private_modules(HERE)
import isolated_relaunch as r
import test_isolated_relaunch as original
import test_isolated_profile as f

class FreshnessTests(original.RelaunchTests):
    def envelope(self,**kw):
        options=dict(attempt_id='b'*32,received_at=f.NOW,request_started=99.0,received_monotonic=100.0);options.update(kw)
        return r.observe_profile_inventory(self.inventory,**options)
    def test_fresh_two_hour_clock_skew_preserves_worker_timestamp(self):
        self.inventory['observedAtUtc']=(f.NOW-timedelta(hours=2)).isoformat()
        before=json.loads(json.dumps(self.inventory));observation=self.envelope()
        with patch.object(r.time,'monotonic',return_value=101):spec=self.prepare(client_observation=observation)
        self.assertEqual(spec['profileObservedAtUtc'],before['observedAtUtc']);self.assertEqual(self.inventory,before)
        self.assertNotIn('client_observation',spec)
        with self.assertRaises(ValueError):self.prepare()
    def test_client_stale_future_negative_duration_and_monotonic_age_rejected(self):
        for received in [f.NOW-timedelta(seconds=121),f.NOW+timedelta(seconds=1)]:
            with patch.object(r.time,'monotonic',return_value=101),self.assertRaises(ValueError):self.prepare(client_observation=self.envelope(received_at=received))
        for started,received in [(101,100),(-1,100),(0,121),(float('nan'),100),(99,float('inf')),(True,100)]:
            with self.assertRaises(ValueError):self.envelope(request_started=started,received_monotonic=received)
        for current in [99,221,219.1,float('nan')]:
            with patch.object(r.time,'monotonic',return_value=current),self.assertRaises(ValueError):self.prepare(client_observation=self.envelope())
    def test_exact_120_second_bound_and_total_request_age(self):
        with patch.object(r.time,'monotonic',return_value=219):self.prepare(client_observation=self.envelope())
        with patch.object(r.time,'monotonic',return_value=219.01),self.assertRaises(ValueError):self.prepare(client_observation=self.envelope())
    def test_raw_response_attempt_and_typed_receipt_cannot_be_relabelled(self):
        observation=self.envelope()
        for invalid in [observation.receipt(),replace(observation,attempt_id='c'*32),replace(observation,response_sha256='f'*64)]:
            with patch.object(r.time,'monotonic',return_value=101),self.assertRaises(ValueError):self.prepare(client_observation=invalid)
        self.inventory['observedAtUtc']=(f.NOW-timedelta(hours=2)).isoformat()
        with patch.object(r.time,'monotonic',return_value=101),self.assertRaises(ValueError):self.prepare(client_observation=observation)
    def test_remote_json_cannot_self_assert_local_freshness(self):
        self.inventory['observedAtUtc']=(f.NOW-timedelta(hours=2)).isoformat()
        self.inventory['clientObservation']={'receivedAtUtc':f.NOW.isoformat()}
        with self.assertRaises(ValueError):self.prepare()

if __name__=='__main__':unittest.main()

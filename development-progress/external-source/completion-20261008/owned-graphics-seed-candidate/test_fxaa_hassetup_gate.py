import base64
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, '/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
import fxaa_hassetup_gate as combined
import isolated_persistence
spec = importlib.util.spec_from_file_location('low_fixtures', HERE/'test_low_preset_gate.py')
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)
BODY = (combined.low.BASE/'owned-hassetup-experiment/live-v1/editoruser.candidate').read_bytes()


def observed(body):
    return dict(path=combined.low.ROOT+'/editoruser.settings', bytes=len(body), data=base64.b64encode(body).decode())


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.life = fixtures.FakeLife(self.tmp.name)

    def get(self, body=BODY):
        with patch.object(isolated_persistence, 'read_json', return_value=observed(body)):
            return combined.low.gate(self.life)

    def verify(self, result):
        return combined.verify_observation(self.life.directory, result, dict(self.life.session))

    def test_actual_success_correlates_every_exact_byte(self):
        with patch.object(isolated_persistence, 'read_json', return_value=observed(BODY)):
            r = combined.gate(self.life)
        self.assertTrue(r['fxaaPersistedVerified'])
        self.assertTrue(r['hasSetupPersistedVerified'])
        self.assertEqual(r['settingsArtifactSHA256'], r['settingsSHA256'])
        self.assertFalse(r['crashCauseProven'])
        self.assertFalse(r['setupResetCauseProven'])
        self.assertFalse(r['completeInMemoryPresetVerified'])
        self.assertEqual(self.life.calls, ['status']*3)
        self.assertEqual(json.loads((self.life.directory/r['combinedReceiptArtifact']).read_text()), r)

    def test_newer_mtime_decoy_not_used(self):
        r = self.get()
        decoy = self.life.directory/'post-project-low-ffffffffffffffffffffffffffffffff.settings'
        decoy.write_bytes(b'[PostProcess]\nAAMode=5\n')
        os.utime(decoy, (4102444800, 4102444800))
        self.assertTrue(self.verify(r)['fxaaPersistedVerified'])

    def test_actual_fxAA_missing_rejects(self):
        with self.assertRaisesRegex(ValueError, 'FXAA'):
            self.verify(self.get(BODY.replace(b'AAMode=1', b'AAMode=5')))

    def test_actual_setup_marker_missing_rejects(self):
        with self.assertRaisesRegex(ValueError, 'HasSetup'):
            self.verify(self.get(BODY.replace(b'HasSetup=true\r\n', b'')))

    def test_modified_settings_rejects_even_with_old_receipt(self):
        r = self.get()
        (self.life.directory/r['settingsArtifact']).write_bytes(BODY+b';changed')
        with self.assertRaisesRegex(ValueError, 'hash and size'):
            self.verify(r)

    def test_changed_receipt_rejects(self):
        r = self.get()
        altered = dict(r, pid=999)
        (self.life.directory/r['receiptArtifact']).write_text(json.dumps(altered))
        with self.assertRaisesRegex(ValueError, 'differs'):
            self.verify(r)

    def test_artifact_name_and_traversal_reject(self):
        r = self.get()
        for name in ['../outside.settings', 'post-project-low-'+('b'*32)+'.settings']:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'artifact names'):
                self.verify(dict(r, settingsArtifact=name))

    def test_returned_observation_id_required(self):
        r = self.get()
        with self.assertRaisesRegex(ValueError, 'observation ID'):
            self.verify({k:v for k,v in r.items() if k!='observationId'})

    def test_symlink_evidence_reject(self):
        r = self.get()
        path = self.life.directory/r['settingsArtifact']
        path.unlink();path.symlink_to(HERE/'../owned-hassetup-experiment/live-v1/editoruser.candidate')
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            self.verify(r)

    def test_wrong_process_and_start_reject(self):
        r = self.get()
        for row in [dict(r,pid=True),dict(r,pid=999),dict(r,startedUtc='other')]:
            with self.subTest(row=row['pid']), self.assertRaisesRegex(ValueError, 'process binding'):
                self.verify(row)

    def test_low_heavy_input_withholds_combined_success(self):
        with patch.object(isolated_persistence, 'read_json', return_value=observed(BODY.replace(b'EnableRT=false',b'EnableRT=true'))):
            with self.assertRaises(ValueError):combined.gate(self.life)
        self.assertFalse(list(self.life.directory.glob('post-project-low-fxaa-hassetup-gate-*.json')))

    def test_final_owner_replacement_blocks_success(self):
        request = self.life.request
        def replace(action):
            status = request(action)
            if len(self.life.calls)==3:status['editorProcesses'][0]['pid']+=1
            return status
        self.life.request=replace
        with patch.object(isolated_persistence, 'read_json', return_value=observed(BODY)):
            with self.assertRaises(ValueError):combined.gate(self.life)
        self.assertFalse(list(self.life.directory.glob('post-project-low-fxaa-hassetup-gate-*.json')))

    def test_expiry_at_final_status_blocks_success(self):
        request = self.life.request
        def expire(action):
            status = request(action)
            if len(self.life.calls)==3:self.life.not_after=datetime(2000,1,1,tzinfo=timezone.utc)
            return status
        self.life.request=expire
        with patch.object(isolated_persistence, 'read_json', return_value=observed(BODY)):
            with self.assertRaisesRegex(ValueError,'UTC authorization'):combined.gate(self.life)
        self.assertFalse(list(self.life.directory.glob('post-project-low-fxaa-hassetup-gate-*.json')))


if __name__=='__main__':unittest.main()

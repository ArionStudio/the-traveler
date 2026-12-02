#!/usr/bin/env python3
"""Fresh WCC packaging against the actual mismatched 59b scripts. No execution."""
from pathlib import Path
import hashlib
import importlib.util
import json
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('fresh_wcc_bundle', ROOT / 'candidates/native-storage-codec-v2/prepare-wcc-bundle.py')
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
FAILED = Path('/tmp/witcher-audit/native-storage-codec59-20261009-b12bdad1fcdd4c05ba25496d4d03119c')
OPERATION = 'test-wcc-0123456789abcdef0123456789abcdef'


class Packaging(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='wcc-bundle-test-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.prior = self.base / 'prior'
        self.prior.mkdir()
        (self.prior / 'source').mkdir()
        self.source = b'\xef\xbb\xbffunction fixture() : bool { return true; }\n'
        (self.prior / 'source/fixture.ws').write_bytes(self.source)
        manifest = json.dumps({'fixture.ws': M.digest(self.source)}, indent=2).encode() + b'\n'
        (self.prior / 'native-staged-source-hashes.json').write_bytes(manifest)
        runner = (FAILED / 'run-tool.ps1').read_bytes()
        (self.prior / 'run-tool.ps1').write_bytes(runner)
        actual_manifest = M.digest((FAILED / 'native-staged-source-hashes.json').read_bytes())
        compile_script = (FAILED / 'compile.ps1').read_text().replace(actual_manifest, M.digest(manifest)).replace(' -ne 59', ' -ne 1')
        (self.prior / 'compile.ps1').write_text(compile_script)
        self.out = self.base / 'next'

    def test_actual_old_runner_reproduces_different_reservation_root(self):
        self.assertNotEqual(M.root_of((FAILED / 'compile.ps1').read_text()), M.root_of((FAILED / 'run-tool.ps1').read_text()))
        with self.assertRaisesRegex(ValueError, 'Stale operation root'):
            M.validate_runtime_roots((FAILED / 'run-tool.ps1').read_text(), M.root_of((FAILED / 'compile.ps1').read_text()))

    def test_rebinds_both_actual_scripts_and_repins_runner_before_copy(self):
        before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.prior.iterdir() if p.is_file()}
        result = M.prepare(self.prior, self.out, OPERATION)
        root = M.PREFIX + OPERATION
        for filename in ['compile.ps1', 'run-tool.ps1']:
            M.validate_runtime_roots((self.out / filename).read_text(), root)
        script = (self.out / 'compile.ps1').read_text()
        self.assertIn(result['runnerSHA256'], script)
        self.assertNotIn(M.digest((self.prior / 'run-tool.ps1').read_bytes()), script)
        self.assertEqual((self.out / 'source/fixture.ws').read_bytes(), self.source)
        self.assertEqual(before, {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.prior.iterdir() if p.is_file()})
        self.assertTrue(result['bothRuntimeRootsRebound'])
        self.assertFalse(result['nativeExecuted'])

    def test_foreign_literal_runtime_path_is_rejected_before_new_output(self):
        path = self.prior / 'compile.ps1'
        path.write_text(path.read_text() + "\n$foreign='C:/WitcherMod/verification/old-operation/logs'\n")
        with self.assertRaisesRegex(ValueError, 'Foreign absolute runtime root'):
            M.prepare(self.prior, self.out, OPERATION)
        self.assertFalse(self.out.exists())

    def test_wrong_runner_pin_rejects_before_output(self):
        path = self.prior / 'run-tool.ps1'
        path.write_text(path.read_text() + '\n# changed after compile pin\n')
        with self.assertRaisesRegex(ValueError, 'actual runner'):
            M.prepare(self.prior, self.out, OPERATION)
        self.assertFalse(self.out.exists())

    def test_missing_or_changed_source_rejects_before_output(self):
        path = self.prior / 'source/fixture.ws'
        path.write_bytes(self.source + b'changed')
        with self.assertRaisesRegex(ValueError, 'Pinned regular native source'):
            M.prepare(self.prior, self.out, OPERATION)
        self.assertFalse(self.out.exists())

    def test_extra_source_rejects_before_output(self):
        (self.prior / 'source/extra.ws').write_bytes(self.source)
        with self.assertRaisesRegex(ValueError, 'membership'):
            M.prepare(self.prior, self.out, OPERATION)
        self.assertFalse(self.out.exists())

    def test_existing_attempt_and_same_operation_reject_without_overwrite(self):
        M.prepare(self.prior, self.out, OPERATION)
        before = (self.out / 'run-tool.ps1').read_bytes()
        with self.assertRaisesRegex(ValueError, 'New local output'):
            M.prepare(self.prior, self.out, OPERATION)
        self.assertEqual((self.out / 'run-tool.ps1').read_bytes(), before)
        with self.assertRaisesRegex(ValueError, 'must not be reused'):
            M.prepare(self.out, self.base / 'same', OPERATION)
        self.assertFalse((self.base / 'same').exists())

    def test_wrong_membership_count_guard_rejects_before_output(self):
        path = self.prior / 'compile.ps1'
        path.write_text(path.read_text().replace('$actual.Count -ne 1', '$actual.Count -ne 2'))
        with self.assertRaisesRegex(ValueError, 'source count twice'):
            M.prepare(self.prior, self.out, OPERATION)
        self.assertFalse(self.out.exists())


if __name__ == '__main__':
    unittest.main()

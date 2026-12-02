import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('prepare_hassetup', HERE/'prepare_hassetup.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
FIXTURE = p.BASE/'cold-session-142e132500614c8f855029d23c755a27/lifecycle/post-project-low-cb8c16fb03ba49b69ed40ee57b266d83.settings'


class Tests(unittest.TestCase):
    def setUp(self):
        self.before = FIXTURE.read_bytes()

    def change(self, data=None, digest=None):
        data = self.before if data is None else data
        return p.candidate(data, p.sha(data) if digest is None else digest)

    def test_one_insertion_preserves_every_original_byte(self):
        after, evidence = self.change()
        self.assertEqual(after.replace(b'HasSetup=true\r\n', b'', 1), self.before)
        self.assertEqual(after.count(b'HasSetup=true'), 1)
        self.assertTrue(evidence['persistedLowSelectorsVerified'])

    def test_lf_and_bom_preserved(self):
        data = b'\xef\xbb\xbf' + self.before.replace(b'\r\n', b'\n')
        after, _ = self.change(data)
        self.assertEqual(after.replace(b'HasSetup=true\n', b'', 1), data)

    def test_hash_mismatch_rejects(self):
        with self.assertRaisesRegex(ValueError, 'hash'):
            self.change(digest='0'*64)

    def test_existing_marker_not_rewritten(self):
        for value in [b'true', b'false']:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'absent'):
                self.change(self.before.replace(b'[Hidden]\r\n', b'[Hidden]\r\nHasSetup='+value+b'\r\n'))

    def test_case_variant_marker_rejects(self):
        with self.assertRaisesRegex(ValueError, 'absent'):
            self.change(self.before.replace(b'[Hidden]\r\n', b'[Hidden]\r\nhassetup=false\r\n'))

    def test_ambiguous_sections_reject(self):
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            self.change(self.before+b'\r\n[hidden]\r\nfoo=bar\r\n')

    def test_default_inheritance_rejects(self):
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            self.change(b'[DEFAULT]\r\nx=y\r\n'+self.before)

    def test_fxAA_required(self):
        with self.assertRaisesRegex(ValueError, 'FXAA'):
            self.change(self.before.replace(b'AAMode=1', b'AAMode=5'))

    def test_rt_and_critical_missing_reject(self):
        for data in [self.before.replace(b'EnableRT=false', b'EnableRT=true'),
                     self.before.replace(b'GlobalOceanTesselationFactor=8', b'IgnoredOceanTesselationFactor=8')]:
            with self.subTest(data=p.sha(data)), self.assertRaisesRegex(ValueError, 'Low'):
                self.change(data)

    def test_bounds_and_nul_reject(self):
        for data in [b'', b'x'*65537, self.before+b'\x00']:
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                self.change(data)

    def test_plan_pins_script_and_cutoff(self):
        after, script, plan = p.prepare(self.before, p.sha(self.before), '2099-01-01T01:00:00Z', 'a'*32)
        self.assertEqual(plan['scriptSHA256'], p.sha(script.encode()))
        self.assertEqual(plan['candidateSHA256'], p.sha(after))
        self.assertFalse(plan['remoteOperationsPerformed'])
        self.assertFalse(plan['hypothesisProven'])
        self.assertNotIn('__', script)

    def test_invalid_id_and_cutoff_reject(self):
        for ident, cutoff in [('a'*31,'2099-01-01T01:00:00Z'),('a'*32,'2099-01-01T01:00:00+02:00')]:
            with self.assertRaises(ValueError):
                p.prepare(self.before,p.sha(self.before),cutoff,ident)

    def test_native_modes_are_guarded_and_default_read_only(self):
        _, script, _ = p.prepare(self.before, p.sha(self.before), '2099-01-01T01:00:00Z', 'b'*32)
        self.assertIn("$Mode='DryRun'", script)
        self.assertNotIn("user.settings'", script.replace("editoruser.settings'", ''))
        self.assertNotIn('dx12user.settings', script)
        self.assertIn("if($Mode -ne 'DryRun'){", script)
        self.assertEqual(script.count('[IO.File]::Replace('), 2)
        self.assertIn('Guard $(if($Mode', script)
        self.assertIn('Hash $backup) -cne $before', script)
        self.assertIn("throw 'apply already attempted or uncertain'", script)
        self.assertIn("throw 'rollback already attempted'", script)


if __name__ == '__main__':
    unittest.main()

"""Exact copied-runtime registration declarations. No transport or OS mutation."""
import copy
from pathlib import Path
import unittest

import isolated_relaunch as r
import isolated_cold_prepare as c
import test_isolated_relaunch as fixtures


class LibraryOverlayTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.RelaunchTests();self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.rows=[self.fixture.row(name,b'library')for name in r.OVERLAYS+r.LIBRARY_OVERLAYS]

    def test_four_exact_observed_files_enter_new_spec_without_mutating_manifest(self):
        original=copy.deepcopy(self.fixture.m);initial=copy.deepcopy(self.fixture.initial)
        spec=self.fixture.prepare(overlays=self.rows)
        self.assertEqual(spec['runtimeOverlays'],r.file_rows(self.rows))
        for row in self.rows:self.assertIn(row,spec['configFiles'])
        self.assertEqual(self.fixture.m,original);self.assertEqual(self.fixture.initial,initial)
        self.assertFalse(spec['wholeRuntimeUnchangedVerified'])
        self.assertFalse(spec['freshNativeSettingsReadVerified'])
        self.assertFalse(spec['saveTrialAuthorized'])

    def test_original_no_overlay_and_shared_pair_remain_accepted(self):
        self.assertEqual(self.fixture.prepare(overlays=[])['runtimeOverlays'],[])
        self.assertEqual(len(self.fixture.prepare()['runtimeOverlays']),2)

    def test_library_pair_alone_partial_pairs_foreign_and_aliases_rejected(self):
        invalid=[self.rows[2:],self.rows[:3],self.rows[:1],
                 [self.rows[0],self.rows[2]],
                 self.rows[:3]+[self.fixture.row('bin/config/base/foreign.ini')],
                 [{**self.rows[0],'path':self.rows[0]['path'].upper()}]+self.rows[1:]]
        for rows in invalid:
            with self.subTest(rows=rows),self.assertRaises(ValueError):self.fixture.prepare(overlays=rows)

    def test_duplicate_reparse_invalid_hash_and_boolean_size_rejected(self):
        for rows in [self.rows+[self.rows[0]],
                     self.rows[:3]+[{**self.rows[3],'reparsePoint':True}],
                     self.rows[:3]+[{**self.rows[3],'sha256':'invalid'}],
                     self.rows[:3]+[{**self.rows[3],'bytes':True}]]:
            with self.subTest(rows=rows),self.assertRaises(ValueError):self.fixture.prepare(overlays=rows)

    def test_observation_reads_six_fixed_files_and_probe_without_mutators(self):
        source=c.observe_overlay_script(self.fixture.m)
        self.assertEqual(source.count('$rows+=ReadFile '),8)
        for name in r.ALL_OVERLAYS:self.assertIn(self.fixture.m['runtimeRoot']+'/'+name,source)
        for token in ['Set-Content','Copy-Item','Start-Process','Remove-Item','SaveGame']:
            self.assertNotIn(token,source)

    def test_native_guard_checks_declaration_before_inventory_and_pins_overlay_rows(self):
        source=(Path(__file__).parent/'worker.ps1').read_text()
        start=source.index('function RelaunchOverlays(');end=source.index('function RelaunchCritical(',start)
        guard=source[start:end]
        for name in r.ALL_OVERLAYS:self.assertIn("'"+name+"'",guard)
        self.assertIn('$rows.Count -notin @(0,2,4,6,8)',guard)
        self.assertIn('RelaunchSameFiles $rows $pinned',guard)
        self.assertIn('RelaunchSameFiles $pinned $rows',guard)
        config=guard[guard.index('function RelaunchConfig('):]
        self.assertLess(config.index('RelaunchOverlays $spec'),config.index('RelaunchTree '))


if __name__=='__main__':unittest.main()

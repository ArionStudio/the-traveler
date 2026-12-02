"""Exact six-file preset registration authority; no Windows transport."""
import copy
import itertools
import json
from pathlib import Path
import unittest

import isolated_relaunch as r
import isolated_cold_prepare as c
import isolated_profile as p
import test_isolated_relaunch as fixtures
import test_isolated_cold_prepare as coordinator


class PresetOverlayTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.RelaunchTests();self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.rows=[self.fixture.row(name) for name in r.BASE_OVERLAYS]

    def test_exact_six_observed_rows_preserve_original_manifest_and_proof(self):
        original=copy.deepcopy(self.fixture.m);proof=copy.deepcopy(self.fixture.initial)
        spec=self.fixture.prepare(overlays=self.rows)
        self.assertEqual(spec['runtimeOverlays'],r.file_rows(self.rows))
        for row in self.rows:self.assertIn(row,spec['configFiles'])
        self.assertEqual(self.fixture.m,original);self.assertEqual(self.fixture.initial,proof)
        for key in ('wholeRuntimeUnchangedVerified','freshNativeSettingsReadVerified','saveTrialAuthorized'):
            self.assertIs(spec[key],False)

    def test_all_subsets_require_complete_shared_then_library_then_presets(self):
        allowed=[set(),set(r.OVERLAYS),set(r.OVERLAYS+r.LIBRARY_OVERLAYS),set(r.BASE_OVERLAYS)]
        for size in range(7):
            for rows in itertools.combinations(self.rows,size):
                with self.subTest(paths=[row['path'] for row in rows]):
                    if {row['path'] for row in rows} in allowed:
                        self.assertEqual(len(self.fixture.prepare(overlays=list(rows))['runtimeOverlays']),size)
                    else:
                        with self.assertRaises(ValueError):self.fixture.prepare(overlays=list(rows))

    def test_preset_alias_duplicate_foreign_and_metadata_mismatches_rejected(self):
        for index in (4,5):
            for change in ({'path':self.rows[index]['path'].upper()},
                           {'path':'bin/config/base/foreign.ini'},
                           {'path':self.rows[0]['path']},
                           {'reparsePoint':True},{'regular':False},{'bytes':True},
                           {'bytes':-1},{'sha256':'bad'}):
                rows=copy.deepcopy(self.rows);rows[index].update(change)
                with self.subTest(index=index,change=change),self.assertRaises(ValueError):
                    self.fixture.prepare(overlays=rows)

    def test_preset_hashes_are_exact_observations_and_bound_in_spec(self):
        a=self.fixture.prepare(overlays=self.rows)
        rows=copy.deepcopy(self.rows);rows[4]['sha256']=p.sha(b'new explicit contents')
        b=self.fixture.prepare(overlays=rows)
        self.assertNotEqual(p.sha(r.raw_bytes(a)),p.sha(r.raw_bytes(b)))
        self.assertIn(rows[4],b['configFiles'])

    def test_native_preset_paths_match_repository_registration_payloads(self):
        root=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe/config/settings-presets')
        expected={
            'bin/config/base/the_traveler_presets.ini':'be2222c60c5d6dac4f36954812dff8fdb4ae7abc59d6b1514f712b7ec93ee843',
            'bin/config/r4game/user_config_matrix/pc/the_traveler_presets.xml':'b3febadec044e60ee801de6cc8a794afb3c23aa917562d593bb4ac6ff0eda3b1',
        }
        self.assertEqual(tuple(expected),r.PRESET_OVERLAYS)
        for name,digest in expected.items():self.assertEqual(p.sha((root/name).read_bytes()),digest)

    def test_observation_reads_six_exact_paths_without_mutation(self):
        text=c.observe_overlay_script(self.fixture.m)
        self.assertEqual(text.count('$rows+=ReadFile '),8)
        for path in r.ALL_OVERLAYS:
            self.assertIn("ReadFile '"+self.fixture.m['runtimeRoot']+'/'+path+"' '"+path+"'",text)
        for token in ('Copy-Item','Set-Content','Remove-Item','Start-Process','SaveGame','LoadGame'):
            self.assertNotIn(token,text)

    def test_native_guard_pins_both_row_directions_and_requires_base_four(self):
        source=Path(__file__).with_name('worker.ps1').read_text()
        guard=source.split('function RelaunchOverlays($spec){',1)[1].split('function RelaunchConfig(',1)[0]
        self.assertIn('$rows.Count -notin @(0,2,4,6,8)',guard)
        self.assertIn('elseif($rows.Count -eq 6){@($shared+$library+$presets)}',guard)
        self.assertIn('elseif($rows.Count -eq 4){@($shared+$library)}',guard)
        for path in r.ALL_OVERLAYS:self.assertIn("'"+path+"'",guard)
        self.assertIn('RelaunchSameFiles $rows $pinned',guard)
        self.assertIn('RelaunchSameFiles $pinned $rows',guard)

    def test_real_cold_coordinator_carries_observed_six_into_single_launch_spec(self):
        case=coordinator.Tests();case.setUp();self.addCleanup(case.doCleanups)
        case.overlay['overlays']=copy.deepcopy(self.rows)
        case.launch()
        spec=c.load_small(case.root/'spec.json')
        self.assertEqual(spec['runtimeOverlays'],r.file_rows(self.rows))
        self.assertEqual([action for action,_ in case.runner.calls].count('launchIsolatedAgain'),1)

    def test_partial_preset_observation_rejected_before_launch_or_upload(self):
        case=coordinator.Tests();case.setUp();self.addCleanup(case.doCleanups)
        case.overlay['overlays']=copy.deepcopy(self.rows[:5])
        with self.assertRaises(ValueError):case.launch()
        self.assertNotIn('launchIsolatedAgain',[action for action,_ in case.runner.calls])
        case.upload.assert_not_called()


if __name__=='__main__':unittest.main()

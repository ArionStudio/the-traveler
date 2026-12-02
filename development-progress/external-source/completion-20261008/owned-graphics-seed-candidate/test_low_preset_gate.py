import base64
import configparser
from datetime import datetime, timezone
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, '/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
import low_preset_gate as gate


def low_settings():
    expected, _ = gate.expand_low(gate.XML.read_bytes())
    c = configparser.ConfigParser(interpolation=None)
    c.optionxform = str
    for (section, key), value in expected.items():
        if section not in c:
            c[section] = {}
        c[section][key] = value
    return c


def raw(c):
    s = io.StringIO()
    c.write(s)
    return s.getvalue().encode()


class FakeLife:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.session = dict(state='project_open', pid=12400, startedUtc='2026-10-08T16:02:24Z',
                            isolatedOperationId=gate.OPERATION, isolatedSaveRoot=gate.ROOT+'/gamesaves')
        self.not_after = datetime(2099, 1, 1, tzinfo=timezone.utc)
        self.calls = []
        self.replace_owner = False

    def remaining(self):
        return 30

    def request(self, action):
        self.calls.append(action)
        assert action == 'status'
        p = dict(self.session)
        if self.replace_owner and len(self.calls) > 1:
            p['pid'] += 1
        return dict(editorProcesses=[p])


class Tests(unittest.TestCase):
    def check(self, c):
        return gate.compare(gate.XML.read_bytes(), raw(c))

    def test_actual_xml_expands_specific_low_values(self):
        e, exceptions = gate.expand_low(gate.XML.read_bytes())
        self.assertEqual(len(e), 57)
        self.assertEqual(e['Rendering', 'GrassDensity'], '1400.0')
        self.assertEqual(e['Rendering', 'GlobalOceanTesselationFactor'], '8')
        self.assertEqual(e['Rendering/SpeedTree', 'GrassRingSize'], '2097152')
        self.assertEqual(e['Rendering/RT', 'EnableRT'], 'false')
        self.assertEqual(e['Rendering', 'SSREnabled'], 'false')
        self.assertFalse(exceptions)

    def test_complete_low_matches_without_runtime_claim(self):
        r = self.check(low_settings())
        self.assertTrue(r['persistedLowSelectorsVerified'])
        self.assertTrue(r['fullPersistedPresetVerified'])
        self.assertFalse(r['completeInMemoryPresetVerified'])

    def test_numeric_serialization(self):
        c = low_settings()
        c['Rendering']['GrassDensity'] = '1400'
        c['Rendering/SpeedTree']['FoliageShadowDistanceScale'] = '8.00f'
        self.assertTrue(self.check(c)['persistedLowSelectorsVerified'])

    def test_rt_high_contradiction_fails(self):
        c = low_settings()
        c['Rendering/RT']['EnableRT'] = 'true'
        self.assertFalse(self.check(c)['persistedLowSelectorsVerified'])

    def test_native_xml_disabled_ssao_exception_preserves_stock_difference(self):
        c = low_settings()
        c['PostProcess']['SSAOEnabled'] = '0'
        r = self.check(c)
        self.assertTrue(r['persistedLowSelectorsVerified'])
        self.assertFalse(r['fullPersistedPresetVerified'])
        self.assertFalse(r['completeInMemoryPresetVerified'])
        self.assertEqual(r['differences'],[dict(section='PostProcess',key='SSAOEnabled',expected='3',observed='0')])
        self.assertFalse(r['blockingDifferences'])
        self.assertEqual(r['exceptions'][0]['name'],'native_ssao_disabled')
        self.assertFalse(r['exceptions'][0]['performanceMeasured'])

    def test_other_ssao_values_remain_rejected(self):
        for actual in ('1','2','4','false','0.0'):
            c = low_settings();c['PostProcess']['SSAOEnabled'] = actual
            r = self.check(c)
            self.assertFalse(r['persistedLowSelectorsVerified'])
            self.assertFalse(r['exceptions'])

    def test_ssao_off_requires_exact_native_option_definition(self):
        c = low_settings();c['PostProcess']['SSAOEnabled'] = '0'
        xml = gate.XML.read_bytes().replace(
            b'<Option id="0" displayName="panel_mainmenu_option_value_off">',
            b'<Option id="0" displayName="unverified">')
        self.assertFalse(gate.compare(xml,raw(c))['persistedLowSelectorsVerified'])

    def test_ssao_exception_never_masks_another_mismatch(self):
        c = low_settings();c['PostProcess']['SSAOEnabled'] = '0'
        c['PostProcess']['SharpenAmount'] = '2'
        r = self.check(c)
        self.assertFalse(r['persistedLowSelectorsVerified'])
        self.assertEqual(len(r['exceptions']),1)
        self.assertEqual(r['blockingDifferences'][0]['key'],'SharpenAmount')

    def test_ssao_exception_never_masks_critical_or_missing(self):
        for pair in gate.CRITICAL:
            c = low_settings();c['PostProcess']['SSAOEnabled'] = '0'
            c[pair[0]][pair[1]] = 'wrong'
            self.assertFalse(self.check(c)['persistedLowSelectorsVerified'])
            del c[pair[0]][pair[1]]
            self.assertFalse(self.check(c)['persistedLowSelectorsVerified'])

    def test_actual_native_saved_low_with_ssao_off_is_eligible_only(self):
        p = gate.BASE/'cold-session-1415e1323ca8439db16531406cef2683/lifecycle/post-project-low-6864c8f305e343919525679d4efd447c.settings'
        r = gate.compare(gate.XML.read_bytes(),p.read_bytes())
        self.assertEqual(r['matchedCount'],47)
        self.assertTrue(r['persistedLowSelectorsVerified'])
        self.assertFalse(r['fullPersistedPresetVerified'])
        self.assertFalse(r['engineConfigGetterVerified'])
        self.assertEqual(len(r['differences']),1)
        self.assertEqual(r['exceptions'][0]['observed'],'0')

    def test_critical_missing_fails(self):
        c = low_settings()
        del c['Rendering']['GrassDensity']
        self.assertFalse(self.check(c)['persistedLowSelectorsVerified'])

    def test_inherited_missing_truthful(self):
        c = low_settings()
        del c['Rendering']['MaxTextureSize']
        r = self.check(c)
        self.assertTrue(r['persistedLowSelectorsVerified'])
        self.assertFalse(r['fullPersistedPresetVerified'])
        self.assertEqual(r['unobserved'][0]['key'], 'MaxTextureSize')

    def test_current_heavy_profile_rejects(self):
        p = gate.BASE/'cold-session-123fc8a09e40434491888b82f0be572a/read-only-graphics/post-project-editoruser.settings'
        r = gate.compare(gate.XML.read_bytes(), p.read_bytes())
        self.assertFalse(r['persistedLowSelectorsVerified'])
        self.assertTrue(any(x['key'] == 'GlobalOceanTesselationFactor' for x in r['differences']))

    def test_ini_default_cannot_supply_absent_critical_key(self):
        c = low_settings()
        del c['Rendering']['GrassDensity']
        c['DEFAULT']['GrassDensity'] = '1400'
        with self.assertRaisesRegex(ValueError, 'DEFAULT'):
            self.check(c)

    def test_duplicate_ini_rejects(self):
        with self.assertRaises(configparser.Error):
            gate.compare(gate.XML.read_bytes(), b'[Rendering]\nGrassDensity=1400\nGrassDensity=6000\n')

    def test_cyclic_virtual_xml_rejects(self):
        xml = gate.XML.read_bytes().replace(b'varId="GrassDensity"', b'varId="Virtual_GrassOptionVar"', 1)
        with self.assertRaises(ValueError):
            gate.expand_low(xml)

    def test_unknown_virtual_xml_rejects(self):
        xml = gate.XML.read_bytes().replace(b'varId="Virtual_WaterOptionVar"', b'varId="Virtual_Unknown"', 1)
        with self.assertRaises(ValueError):
            gate.expand_low(xml)

    def test_oversized_settings_rejects(self):
        with self.assertRaises(ValueError):
            gate.compare(gate.XML.read_bytes(), b' '*(gate.MAX_SETTINGS+1))

    def test_callback_actual_compare_and_unique_evidence(self):
        import isolated_persistence
        with tempfile.TemporaryDirectory() as d:
            life = FakeLife(d)
            body = raw(low_settings())
            observed = dict(path=gate.ROOT+'/editoruser.settings', bytes=len(body), data=base64.b64encode(body).decode())
            with patch.object(isolated_persistence, 'read_json', return_value=observed) as reader:
                r = gate.gate(life)
                script = reader.call_args.args[1]
                self.assertNotIn('WriteAll', script)
                self.assertNotIn('Set-Content', script)
                self.assertIn('65536', script)
            self.assertTrue(r['fixtureLoadAllowed'])
            self.assertEqual(life.calls, ['status', 'status'])
            self.assertEqual(len(list(Path(d).glob('*.json'))), 1)

    def test_owner_replacement_after_read_rejects_before_success(self):
        import isolated_persistence
        with tempfile.TemporaryDirectory() as d:
            life = FakeLife(d)
            life.replace_owner = True
            body = raw(low_settings())
            observed = dict(path=gate.ROOT+'/editoruser.settings', bytes=len(body), data=base64.b64encode(body).decode())
            with patch.object(isolated_persistence, 'read_json', return_value=observed):
                with self.assertRaises(ValueError):
                    gate.gate(life)
            self.assertFalse(list(Path(d).glob('*.json')))

    def test_expiration_during_read_cannot_authorize_or_publish(self):
        import isolated_persistence
        import lifecycle
        with tempfile.TemporaryDirectory() as d:
            life = FakeLife(d)
            body = raw(low_settings())
            def read(*args):
                life.not_after = datetime(2000, 1, 1, tzinfo=timezone.utc)
                return dict(path=gate.ROOT+'/editoruser.settings', bytes=len(body), data=base64.b64encode(body).decode())
            with patch.object(isolated_persistence, 'read_json', side_effect=read):
                with self.assertRaisesRegex(ValueError, 'UTC authorization'):
                    gate.gate(life)
            self.assertFalse(list(Path(d).iterdir()))

    def test_expired_initial_cutoff_prevents_native_read(self):
        with tempfile.TemporaryDirectory() as d:
            life = FakeLife(d)
            life.not_after = datetime(2000, 1, 1, tzinfo=timezone.utc)
            with self.assertRaisesRegex(ValueError, 'UTC authorization'):
                gate.gate(life)
            self.assertFalse(life.calls)

    def test_session_scope_rejects_before_native_io(self):
        with tempfile.TemporaryDirectory() as d:
            life = FakeLife(d)
            life.session['state'] = 'fixture_loaded'
            with self.assertRaises(ValueError):
                gate.gate(life)
            self.assertFalse(life.calls)


if __name__ == '__main__':
    unittest.main()

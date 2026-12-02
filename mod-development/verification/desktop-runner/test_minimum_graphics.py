"""Offline checks for minimum graphics; these do not prove engine application."""
import hashlib
import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import minimum_graphics as m
import minimum_graphics_gate as gate

ROOT = Path('/mnt/data/user/agent-state/the-traveler')
XML = ROOT/'completion-20261008/runtime-config-graphics/r4game__user_config_matrix__pc__graphics.xml'
PROFILE = ROOT/'windows-resume-20261010/cold71-authored-ac5b1c77a8dd406d9a0356745c2dc294/lifecycle/post-project-low-41afe154d2e84b1e89845a1802e3c435.settings'
PACKAGE = ROOT/'created-save-repeat-history-v16'


class MinimumGraphicsTests(unittest.TestCase):
    def test_native_low_and_disabled_options_have_valid_types(self):
        values = m.minimum_values(XML.read_bytes())
        for pair, value in {
            ('Rendering', 'GrassDensity'): '1400',
            ('Rendering', 'TextureDownscale'): '2',
            ('Rendering', 'MaxTextureSize'): '1024',
            ('PostProcess', 'AAMode'): '0',
            ('PostProcess', 'SSAOEnabled'): '0',
            ('PostProcess', 'SharpenAmount'): '0',
            ('Rendering/RT', 'EnableRT'): 'false',
            ('Rendering/RT/PathTracer', 'PTEnable'): 'false',
            ('Rendering/RT/PathTracer', 'PTHairQualityMode'): '0',
            ('PostProcess', 'AllowShafts'): 'false',
        }.items():
            self.assertTrue(m.equivalent(values[pair], value), pair)
        self.assertNotIn(('Viewport', 'Resolution'), values)
        self.assertNotIn(('Hidden', 'HasSetup'), values)

    def test_exact_native_definition_changes_are_rejected(self):
        with self.assertRaises(ValueError):
            m.minimum_values(XML.read_bytes().replace(b'GrassDensity', b'GrassXensity', 1))

    def test_real_profile_keeps_every_unrelated_section_byte_exact(self):
        raw = PROFILE.read_bytes()
        values = m.minimum_values(XML.read_bytes())
        cooked = m.patch_settings(raw, values)
        before, after = m.parse_settings(raw), m.parse_settings(cooked)
        for section in ('Input', 'Hidden', 'Localization', 'Viewport', 'ContentManager/Mods'):
            self.assertEqual(dict(before[section]), dict(after[section]))
            marker = ('['+section+']').encode()
            def block(data):
                return data.split(marker, 1)[1].split(b'\r\n[', 1)[0]
            self.assertEqual(block(raw), block(cooked))
        self.assertEqual(m.patch_settings(cooked, values), cooked)

    def test_partial_no_newline_profile_adds_required_values_without_joining(self):
        cooked = m.patch_settings(b'[Hidden]\nHasSetup=true\n[PostProcess]\nAAMode=1', {
            ('PostProcess', 'AAMode'): '0', ('PostProcess', 'AllowShafts'): 'false',
            ('Rendering', 'GrassDensity'): '1400'})
        parsed = m.parse_settings(cooked)
        self.assertEqual(parsed['Hidden']['HasSetup'], 'true')
        self.assertEqual(parsed['PostProcess']['AllowShafts'], 'false')
        self.assertEqual(parsed['Rendering']['GrassDensity'], '1400')

    def test_ambiguous_duplicate_and_inherited_ini_values_rejected(self):
        for raw in (b'[Rendering]\nGrassDensity=4\nGrassDensity=8\n',
                    b'[DEFAULT]\nAAMode=5\n[PostProcess]\n', b''):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                m.patch_settings(raw, {('PostProcess', 'AAMode'): '0'})

    def test_preparation_does_not_change_original_worker_or_loader(self):
        original = {name:hashlib.sha256(path.read_bytes()).hexdigest() for path in PACKAGE.glob('*') if path.is_file() for name in [path.name]}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'candidate'
            report = m.prepare(XML, PROFILE, PACKAGE, out)
            parent = (PACKAGE/'worker.ps1').read_bytes()
            worker = (out/'loader-nvidia/worker.ps1').read_bytes()
            self.assertEqual(worker.replace(m.NVIDIA_LAUNCH.encode(), m.INTEL_LAUNCH.encode()), parent)
            self.assertFalse(report['settingsApplied'])
            self.assertFalse(report['windowsFilesChanged'])
            self.assertFalse(report['nativeAdapterVerified'])
            for name, pin in original.items():
                self.assertEqual(hashlib.sha256((PACKAGE/name).read_bytes()).hexdigest(), pin)
            for name in original.keys()-{'worker.ps1', 'manifest.json', 'isolated_persistence.py'}:
                self.assertEqual((PACKAGE/name).read_bytes(), (out/'loader-nvidia'/name).read_bytes())
            original_inspector=(PACKAGE/'isolated_persistence.py').read_bytes()
            inspector=(out/'loader-nvidia/isolated_persistence.py').read_bytes()
            self.assertEqual(inspector.replace(m.digest(worker).encode(),m.WORKER_SHA256.encode()),original_inspector)
            for name in ('InputInteger','IsolatedNoReparse','IsolatedHash','RelaunchRelative','RelaunchJSON',
                         'RelaunchTree','RelaunchSameFiles','RelaunchOverlays','RelaunchConfig','RelaunchCritical','RelaunchProbe'):
                pattern=(r'^function '+name+r'\([^\n]*\)\{\n.*?(?=^function |\Z)').encode()
                self.assertEqual(re.search(pattern,parent,re.M|re.S)[0],re.search(pattern,worker,re.M|re.S)[0],name)
            with self.assertRaises(ValueError):
                m.prepare(XML, PROFILE, PACKAGE, out)

    def test_minimum_gate_binds_all_values_to_exact_observation_without_runtime_claims(self):
        helper=ROOT/'completion-20261008/owned-graphics-seed-candidate'
        sys.path.insert(0,str(helper))
        try:
            import low_preset_gate as low
            raw=m.patch_settings(PROFILE.read_bytes(),m.minimum_values(XML.read_bytes()))
            session={'pid':123,'startedUtc':'2026-10-11T00:00:00Z'}
            result=dict(m.compare_settings(XML.read_bytes(),raw),operationId=low.OPERATION,
                        pid=session['pid'],startedUtc=session['startedUtc'],
                        observationId='1'*32,settingsArtifact='post-project-minimum-'+('1'*32)+'.settings',
                        receiptArtifact='post-project-minimum-gate-'+('1'*32)+'.json',fixtureLoadAllowed=True)
            with tempfile.TemporaryDirectory() as tmp:
                directory=Path(tmp)
                def save(data,row):
                    (directory/row['settingsArtifact']).write_bytes(data)
                    (directory/row['receiptArtifact']).write_text(json.dumps(row))
                save(raw,result)
                reviewed=gate.verify_observation(directory,result,session,low)
                self.assertTrue(reviewed['minimumPersistedVerified'])
                self.assertFalse(reviewed['nativeAdapterVerified'])
                self.assertFalse(reviewed['completeInMemoryPresetVerified'])
                self.assertFalse(reviewed['fpsMeasured'])
                for bad_raw in (raw.replace(b'AAMode=0',b'AAMode=1'),
                                raw.replace(b'HasSetup=true',b'HasSetup=false'),
                                raw.replace(b'ScreenShadows=false',b'ScreenShadows=true'),
                                raw.replace(b'AllowShafts=false\r\n',b'')):
                    row=dict(result,settingsBytes=len(bad_raw),settingsSHA256=m.digest(bad_raw))
                    save(bad_raw,row)
                    with self.assertRaises(ValueError):gate.verify_observation(directory,row,session,low)
                save(raw,result)
                with self.assertRaises(ValueError):gate.verify_observation(directory,result,dict(session,pid=124),low)
                changed=copy.deepcopy(result);changed['settingsSHA256']='0'*64
                save(raw,changed)
                with self.assertRaises(ValueError):gate.verify_observation(directory,changed,session,low)
        finally:
            sys.path.remove(str(helper))


if __name__ == '__main__':
    unittest.main()

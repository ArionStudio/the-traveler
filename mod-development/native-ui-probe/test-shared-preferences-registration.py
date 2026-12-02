#!/usr/bin/env python3
"""Actual config staging/template tests; no native discovery/durability claim."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('registration',HERE/'prepare-shared-preferences-registration.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class Registration(unittest.TestCase):
    def test_defaults_exact_schema_and_no_run_fields(self):
        schema=r.validate_templates();self.assertEqual(len(schema['fields']),13)
        self.assertFalse(set(schema['fields'])&{'runKey','branchKey','manualInitialized','levelMargin','manual_stops'})

    def test_retains_all_other_native_and_mod_entries_exact(self):
        for original in [b'gameplay.xml;\r\nhud.xml;\n',b'\xef\xbb\xbfhidden.xml;',b'graphics.xml',b'']:
            actual=r.append_registration(original)
            self.assertTrue(actual.startswith(original))
            self.assertTrue(actual.endswith(b'the_traveler_shared.xml;'))
            self.assertEqual(r.append_registration(actual),actual)

    def test_invalid_or_duplicate_registration_never_stages(self):
        for value in [b'../foreign.xml;',b'the_traveler_shared.xml;the_traveler_shared.xml;',b'THE_TRAVELER_SHARED.xml;',b'foreign.xml\nhud.xml;',b'foreign.xml;\x00',b'foreign.ini;',b'foreign.xml:'+b'x'*20,b'x'*(r.LIMIT+1)]:
            with self.subTest(value=value[:70]),self.assertRaises(ValueError):r.append_registration(value)

    def test_stages_exact_scoped_files_and_hashes_without_source_edits(self):
        with tempfile.TemporaryDirectory()as t:
            directory=Path(t)/'stage';original11=b'gameplay.xml;';original12=b'hud.xml;'
            result=r.stage(directory,dx11=original11,dx12=original12)
            self.assertEqual(len(result['files']),4);self.assertFalse(result['nativeGroupRegistered'])
            self.assertFalse(result['profileFilesWritten']);self.assertFalse(result['checkpointFilesWritten'])
            self.assertTrue(result['coldRestartRequired'])
            for row in result['files']:
                data=(directory/row['path']).read_bytes()
                self.assertEqual(r.digest(data),row['sha256']);self.assertEqual(len(data),row['bytes'])
            self.assertEqual(result,json.loads((directory/'registration.json').read_text()))
            before=(directory/'registration.json').read_bytes()
            with self.assertRaises(ValueError):r.stage(directory,dx11=original11,dx12=original12)
            self.assertEqual((directory/'registration.json').read_bytes(),before)

    def test_invalid_input_fails_before_any_staged_files(self):
        with tempfile.TemporaryDirectory()as t:
            directory=Path(t)/'stage'
            with self.assertRaises(ValueError):r.stage(directory,dx11=b'good.xml;',dx12=b'../bad.xml;')
            self.assertFalse(directory.exists())

    def directory_observation(self):
        root='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit/bin/config'
        ini=root+'/r4game/ingameconfig.ini'
        return dict(names=[dict(FullName=ini)]+[dict(FullName=root+'/r4game/user_config_matrix/pc/'+n)for n in ['hidden.xml','gameplay.xml','input.xml','localization.xml']],
            configs=[dict(path=ini,content='[InGameConfig]\nMatrixPath="r4game\\user_config_matrix\\"')])

    def test_observed_directory_mode_never_invents_absent_filelists(self):
        data=json.dumps(self.directory_observation()).encode()
        with tempfile.TemporaryDirectory()as t:
            output=Path(t)/'stage';result=r.stage(output,directory_observation=data,directory_listing_complete=True)
            self.assertEqual(len(result['files']),2)
            self.assertEqual(result['discovery']['observationSHA256'],r.digest(data))
            self.assertFalse(result['discovery']['nativeAutomaticXMLDiscoveryVerified'])
            self.assertFalse(list(output.rglob('*filelist*')))
            self.assertEqual(result['fileListBeforeSHA256'],{})

    def test_directory_mode_requires_complete_actual_observation_not_an_assumption(self):
        data=json.dumps(self.directory_observation()).encode()
        with tempfile.TemporaryDirectory()as t:
            output=Path(t)/'stage'
            with self.assertRaises(ValueError):r.stage(output,directory_observation=data)
            self.assertFalse(output.exists())
            for change in ['known_filelist','missing_xml','wrong_matrix','outside_root','duplicate','bad_shape']:
                obs=self.directory_observation()
                if change=='known_filelist':obs['names'].append(dict(FullName=obs['names'][1]['FullName'].replace('hidden.xml','dx11filelist.txt')))
                elif change=='missing_xml':obs['names'].pop()
                elif change=='wrong_matrix':obs['configs'][0]['content']='[InGameConfig]\nMatrixPath="wrong"'
                elif change=='outside_root':obs['names'][0]['FullName']='C:/Users/user/Documents/user.settings'
                elif change=='duplicate':obs['names'].append(obs['names'][1])
                else:obs=[]
                with self.subTest(change=change),self.assertRaises(ValueError):r.stage(output,directory_observation=json.dumps(obs).encode(),directory_listing_complete=True)
                self.assertFalse(output.exists())

    def test_bounds_and_symlink_input_rejected(self):
        with tempfile.TemporaryDirectory()as t:
            source=Path(t)/'list';source.write_bytes(b'good.xml;');link=Path(t)/'link';link.symlink_to(source)
            with self.assertRaises(ValueError):r.read_list(link)
            with source.open('wb')as f:f.truncate(r.LIMIT+1)
            with self.assertRaises(ValueError):r.read_list(source)

if __name__=='__main__':unittest.main()

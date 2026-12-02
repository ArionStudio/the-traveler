"""Execute exact log extractor; observations never authorize gameplay."""
import unittest
import isolated_bootstrap_observation as o
from test_isolated_profile import fixture,observed,native_log,log_observation,NOW

class Observations(unittest.TestCase):
    def inspect(self,log=None,**changes):
        m=fixture();text=native_log(m)if log is None else log
        args=dict(process=observed(m),native_log=text,log_observation=log_observation(m,text),observed_at=NOW)
        args.update(changes);return o.inspect(m,**args)

    def test_actual_known_missing_file_pattern_is_path_evidence_not_read_success(self):
        result=self.inspect();self.assertTrue(result['strictPathEvidenceAvailable'])
        for value in result['settings'].values():
            self.assertEqual(value['status'],'matched_read_failure');self.assertFalse(value['successfulReadVerified'])
        for key in ['nativeBootstrapAuthorized','personalIntegrityVerified','gameplayAuthorized','saveTrialAuthorized','diskDurabilityVerified']:
            self.assertFalse(result[key])

    def test_silent_settings_reads_are_unknown_and_never_required_fake_failures(self):
        text='\n'.join(line for line in native_log(fixture()).splitlines()if 'CreateFile'not in line)
        result=self.inspect(text);self.assertTrue(result['nativePathsObserved']);self.assertFalse(result['strictPathEvidenceAvailable'])
        for value in result['settings'].values():
            self.assertEqual(value['status'],'unobserved');self.assertEqual(value['values'],[])
            self.assertEqual(value['reason'],'silent_success_or_no_read_unproved')

    def test_no_log_and_wcc_command_cannot_be_editor_evidence(self):
        for text in ['',native_log(fixture()).replace('-forceshadercacheusage','wcc_lite compilescripts')]:
            result=self.inspect(text);self.assertFalse(result['nativePathsObserved'])
            self.assertFalse(result['strictPathEvidenceAvailable'])

    def test_conflicting_personal_root_and_settings_are_explicitly_blocked(self):
        m=fixture();text=native_log(m)+"\n[Info][Engine] Save directory set to 'C:/Users/user/Documents/The Witcher 3/gamesaves'"
        result=self.inspect(text);self.assertEqual(result['paths']['Save directory set to']['status'],'conflicting')
        self.assertFalse(result['strictPathEvidenceAvailable'])
        result=self.inspect(native_log(m).replace(m['profileRoot']+'/profile.settings','C:/Users/user/Documents/The Witcher 3/profile.settings'))
        self.assertEqual(result['settings']['profile.settings']['status'],'conflicting')

    def test_stale_pid_log_hash_path_and_timestamp_fail_before_extraction(self):
        m=fixture();text=native_log(m);original=log_observation(m,text)
        for key,value in [('pid',124),('startedUtc','2026-10-08T11:58:00Z'),('readAfterLaunch',False),('sha256','0'*64),('path','C:/else/editor.log'),('modifiedUtc','2026-10-08T11:58:00Z')]:
            with self.subTest(key=key),self.assertRaises(ValueError):self.inspect(log_observation={**original,key:value})

    def test_bom_and_crlf_are_preserved_in_exact_native_log_hash(self):
        text='\ufeff'+native_log(fixture()).replace('\n','\r\n')
        result=self.inspect(text)
        self.assertEqual(result['nativeLogSHA256'],o.p.sha(text.encode('utf-8')))
        self.assertTrue(result['strictPathEvidenceAvailable'])

    def test_unknown_success_text_does_not_get_upgraded_to_verified_path(self):
        text='\n'.join(line for line in native_log(fixture()).splitlines()if 'CreateFile'not in line)+"\nLoaded editoruser.settings and profile.settings"
        result=self.inspect(text);self.assertFalse(result['settingsPathsObserved'])
        self.assertTrue(all(v['status']=='unobserved'for v in result['settings'].values()))

if __name__=='__main__':unittest.main()

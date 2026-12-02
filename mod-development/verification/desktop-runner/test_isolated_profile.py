"""Local manifest/copy/launch gates. No Windows or filesystem transfer."""
import copy
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import tempfile
import unittest

import isolated_profile as p

NOW = datetime(2026, 10, 8, 12, tzinfo=timezone.utc)
CONFIG = b'r4 {\r\n title "The Witcher 3"\r\n data "r4data"\r\n}\r\n'


def fixture():
    names = ['bin/gameconf.cfg', 'bin/x64_RedKit/editor.exe',
             'bin/x64_RedKit/native.dll', 'bin/x64_RedKit/D3D12_0/D3D12Core.dll',
             'bin/config/base/engine.ini', 'r4data/engine/textures/texturegroups.xml',
             'r4data/scripts/game/commonGame.ws']
    rows = [dict(path=n, bytes=len(CONFIG) if n=='bin/gameconf.cfg' else 1,
                 sha256=p.sha(CONFIG) if n=='bin/gameconf.cfg' else p.sha(b'x'),
                 regular=True, reparsePoint=False) for n in names]
    return p.make_manifest(operation_id='a'*32, inventory=rows, inventory_complete=True,
        gameconf=CONFIG, documents_root='C:/Users/user/Documents',
        fixture_path=p.BASE+'/baseline/gamesaves/explicit.sav', fixture_sha256=p.sha(b'save'),
        fixture_bytes=4, not_after='2026-10-08T14:00:00Z')


def copied(m):
    return dict(manifestSHA256=p.fingerprint(m), runtimeRoot=m['runtimeRoot'],
        files=[dict(path=r['path'], sha256=r['destinationSHA256'], bytes=r['destinationBytes'],
                    regular=True, reparsePoint=False) for r in m['files']], complete=True,
        sourceAncestorsVerified=True,runtimeAncestorsVerified=True,
        profileAncestorsVerified=True,destinationCreatedNew=True)


def observed(m):
    return dict(pid=123, startedUtc='2026-10-08T11:59:00Z', executable=m['executable'],
                executableSHA256=next(r['destinationSHA256'] for r in m['files'] if r['path'].lower().endswith('/editor.exe')))


def native_log(m):
    return '\n'.join(["[Info][Engine] Engine running with command line parameters '-forceshadercacheusage '",
        "[Info][Core] Root path: '"+m['runtimeRoot']+"/'",
        "[Info][Core] Base path: '"+m['runtimeRoot']+"/bin/'",
        "[Info][Engine] Save directory set to '"+m['saveRoot']+"/'",
        "[Error][Core] CreateFile failed to open '"+m['profileRoot']+"/editoruser.settings' for reading.",
        "[Error][Core] CreateFile failed to open '"+m['profileRoot']+"/profile.settings' for reading."])


def log_observation(m,text):
    return dict(pid=observed(m)['pid'],startedUtc=observed(m)['startedUtc'],
                path=m['runtimeRoot']+'/bin/editor.log',sha256=p.sha(text.encode()),
                modifiedUtc=NOW.isoformat(),readAfterLaunch=True)


def observe(m,text=None,**overrides):
    text=native_log(m) if text is None else text
    args=dict(process=observed(m),native_log=text,observed_at=NOW,welcome_only=True,
        personal_integrity_verified=True,personal_integrity_receipt_sha256=p.sha(b'integrity'),
        log_observation=log_observation(m,text))
    args.update(overrides)
    return p.observe_bootstrap(m,copied(m),**args)


def proof(m):
    return observe(m)


class Gates(unittest.TestCase):
    def test_unique_title_changes_only_copied_gameconf(self):
        m=fixture(); transformed=p.transformed_gameconf(m, CONFIG)
        self.assertEqual(transformed, CONFIG.replace(b'The Witcher 3', m['profileTitle'].encode()))
        self.assertEqual(m['saveRoot'],m['profileRoot']+'/gamesaves')
        self.assertNotIn('The Witcher 3/gamesaves',json.dumps(m))
        self.assertEqual(CONFIG,b'r4 {\r\n title "The Witcher 3"\r\n data "r4data"\r\n}\r\n')

    def test_copy_plan_preserves_all_source_hashes_and_directory_layout(self):
        m=fixture(); plan=p.copy_plan(m)
        self.assertEqual(len(plan['files']),len(m['files']))
        self.assertEqual(plan['sourceRoot'],p.OFFICIAL_ROOT)
        self.assertTrue(plan['requireDestinationAbsent'])
        self.assertEqual(plan['personalProfileCopies'],[])
        self.assertEqual([r['path'] for r in plan['files']],[r['path'] for r in m['files']])

    def test_reject_incomplete_inventory_and_missing_official_dependency_groups(self):
        m=fixture()
        for prefix in ('bin/x64_redkit/editor.exe','bin/x64_redkit/d3d12_0/','r4data/scripts/','r4data/engine/','bin/config/'):
            bad=copy.deepcopy(m); bad['files']=[r for r in bad['files'] if not r['path'].lower().startswith(prefix)]
            with self.assertRaises(ValueError): p.validate_manifest(bad)
        with self.assertRaises(ValueError): p.make_manifest(operation_id='a'*32,inventory=[],inventory_complete=False,gameconf=CONFIG,documents_root='C:/Users/user/Documents',fixture_path=p.BASE+'/baseline/a.sav',fixture_sha256=p.sha(b'x'),fixture_bytes=1,not_after='2026-10-08T14:00:00Z')

    def test_reject_traversal_alias_duplicate_and_reparse_inventory(self):
        for path in ('../escape','C:/escape','\\\\server\\share','bin/x:ads','bin/CON.dll','bin/a.','bin//a'):
            bad=fixture();bad['files'][0]['path']=path
            with self.assertRaises(ValueError):p.validate_manifest(bad)
        bad=fixture();bad['files'].append(copy.deepcopy(bad['files'][1]));bad['files'][-1]['path']=bad['files'][1]['path'].upper()
        with self.assertRaises(ValueError):p.validate_manifest(bad)
        bad=fixture();bad['files'][1]['reparsePoint']=True
        with self.assertRaises(ValueError):p.validate_manifest(bad)

    def test_no_personal_fixture_or_profile_override(self):
        for field,value in [('fixturePath','C:/Users/user/Documents/The Witcher 3/gamesaves/a.sav'),('runtimeRoot',p.OFFICIAL_ROOT),('profileTitle','The Witcher 3'),('saveRoot','C:/elsewhere'),('project',p.BASE+'/project/personal.w3edit')]:
            m=fixture();m[field]=value
            with self.assertRaises(ValueError):p.validate_manifest(m)

    def test_transformation_refuses_ambiguous_title_and_changed_source(self):
        m=fixture()
        with self.assertRaises(ValueError):p.transformed_gameconf(m,CONFIG+b' title "Other"\n')
        with self.assertRaises(ValueError):p.transformed_gameconf(m,CONFIG.replace(b'r4data',b'other'))

    def test_utf8_bom_and_other_gameconf_fields_preserved(self):
        source=b'\xef\xbb\xbf'+CONFIG
        changed=p.raw_transform(source,'TheTraveler-Verification-'+'a'*32)
        self.assertTrue(changed.startswith(b'\xef\xbb\xbf'))
        self.assertEqual(changed.replace(b'TheTraveler-Verification-'+b'a'*32,b'The Witcher 3'),source)

    def test_bootstrap_plan_only_no_game_permission(self):
        m=fixture();plan=p.bootstrap_plan(m,copied(m),editor_present=False,exclusive=True,now=NOW)
        self.assertEqual(plan['phase'],'welcome_only');self.assertFalse(plan['gameplayAuthorized'])
        self.assertEqual(plan['arguments'],['-forceshadercacheusage'])
        self.assertEqual(plan['workingDirectory'],m['runtimeRoot']+'/bin/x64_RedKit')
        with self.assertRaises(ValueError):p.authorize_play(m,None,process=observed(m),now=NOW)

    def test_copy_receipt_complete_exact_bytes_and_hashes(self):
        m=fixture()
        for change in ('hash','missing','reparse','extra','size','manifest'):
            r=copied(m)
            if change=='hash':r['files'][0]['sha256']='0'*64
            elif change=='missing':r['files'].pop()
            elif change=='extra':r['files'].append(dict(r['files'][0],path='bin/new.dll'))
            elif change=='reparse':r['files'][0]['reparsePoint']=True
            elif change=='size':r['files'][0]['bytes']+=1
            else:r['manifestSHA256']='0'*64
            with self.assertRaises(ValueError):p.bootstrap_plan(m,r,editor_present=False,exclusive=True,now=NOW)

    def test_fresh_copy_and_non_reparse_ancestor_observations_required(self):
        m=fixture()
        for key in ('sourceAncestorsVerified','runtimeAncestorsVerified','profileAncestorsVerified','destinationCreatedNew'):
            r=copied(m);r.pop(key)
            with self.assertRaises(ValueError):p.bootstrap_plan(m,r,editor_present=False,exclusive=True,now=NOW)

    def test_bootstrap_requires_absent_editor_exclusive_and_uncut_deadline(self):
        m=fixture()
        for args in (dict(editor_present=True,exclusive=True,now=NOW),dict(editor_present=False,exclusive=False,now=NOW),dict(editor_present=False,exclusive=True,now=NOW+timedelta(hours=2))):
            with self.assertRaises(ValueError):p.bootstrap_plan(m,copied(m),**args)

    def test_native_paths_and_settings_match_private_title(self):
        m=fixture();r=proof(m);authorized=p.authorize_play(m,r,process=observed(m),now=NOW)
        self.assertEqual(authorized['fixturePath'],m['fixturePath'])
        self.assertFalse(authorized['saveTrialAuthorized'])
        self.assertFalse(authorized['diskDurabilityVerified'])

    def test_personal_or_conflicting_native_path_rejected(self):
        m=fixture()
        for text in (native_log(m).replace(m['saveRoot'],'C:/Users/user/Documents/The Witcher 3/gamesaves'),native_log(m)+"\n[Info][Engine] Save directory set to 'C:/elsewhere/'",native_log(m).replace('editoruser.settings','wrong.settings')):
            with self.assertRaises(ValueError):observe(m,text)

    def test_unchanged_personal_evidence_and_welcome_only_are_required(self):
        m=fixture()
        for key in ('welcome_only','personal_integrity_verified'):
            with self.assertRaises(ValueError):observe(m,**{key:False})

    def test_old_pid_hash_manifest_or_capture_cannot_authorize_current_process(self):
        m=fixture();r=proof(m)
        for field,value in [('pid',124),('startedUtc','2026-10-08T11:58:00Z'),('executable',p.OFFICIAL_ROOT+'/bin/x64_RedKit/editor.exe'),('executableSHA256','0'*64)]:
            process=observed(m);process[field]=value
            with self.assertRaises(ValueError):p.authorize_play(m,r,process=process,now=NOW)
        with self.assertRaises(ValueError):p.authorize_play(m,r,process=observed(m),now=NOW+timedelta(seconds=121))
        bad=copy.deepcopy(m);bad['fixtureSHA256']='f'*64
        with self.assertRaises(ValueError):p.authorize_play(bad,r,process=observed(m),now=NOW)

    def test_reused_wcc_log_has_wrong_runtime_even_if_save_title_correct(self):
        m=fixture();text=native_log(m).replace(m['runtimeRoot'],'C:/tools/wcc')
        with self.assertRaises(ValueError):observe(m,text)

    def test_same_tree_wcc_command_or_missing_command_is_not_editor_proof(self):
        m=fixture()
        for text in (native_log(m).replace("parameters '-forceshadercacheusage '","parameters 'wcc_lite.exe compilescripts -forceshadercacheusage '"),'\n'.join(native_log(m).splitlines()[1:])):
            with self.assertRaises(ValueError):observe(m,text)

    def test_welcome_memory_command_accepts_only_exact_owned_editor(self):
        m=fixture();paths='\n'.join(native_log(m).splitlines()[1:])
        command='[Info][Memory] Memory: \t\tCMD: "'+m['executable'].replace('/','\\')+'" -forceshadercacheusage '
        text=command+'\n[Info][Memory] Memory: \t\tCMD: "C:\\browser\\chrome.exe" --renderer\n'+paths
        self.assertTrue(observe(m,text)['nativePathsVerified'])
        self.assertTrue(observe(m,native_log(m)+'\n'+command)['nativePathsVerified'])
        for bad in (
            command.replace(m['executable'].replace('/','\\'),'C:\\foreign\\editor.exe'),
            command.replace('editor.exe','wcc_lite.exe'),
            command.replace('-forceshadercacheusage','compilescripts -forceshadercacheusage'),
            command.replace('-forceshadercacheusage',''),
            command.replace('-forceshadercacheusage','-forceshadercacheusage -extra'),
            command.replace('"',''),
            command.replace('[Memory]','[Other]'),
        ):
            with self.subTest(command=bad),self.assertRaises(ValueError):observe(m,bad+'\n'+paths)
        for conflicting in ('[Info][Memory] Memory: CMD: "C:\\foreign\\editor.exe" -forceshadercacheusage',
                            "[Info][Engine] Engine running with command line parameters 'compilescripts '"):
            with self.subTest(conflicting=conflicting),self.assertRaises(ValueError):observe(m,text+'\n'+conflicting)

    def test_actual_copied_welcome_raw_log_memory_marker(self):
        captured=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/copied-cycle-v6/editor.raw.log')
        if not captured.exists():self.skipTest('Private native Welcome capture unavailable')
        raw=captured.read_text()
        self.assertNotIn('[Engine] Engine running with command line parameters',raw)
        runtime='C:\\WitcherMod\\verification\\desktop-runner-v1\\runtime\\568ae3db125749a98cd6387147e5eaf9'
        profile='C:\\Users\\user\\Documents\\TheTraveler-Verification-568ae3db125749a98cd6387147e5eaf9'
        self.assertIn('[Memory] Memory: \t\tCMD: "'+runtime+'\\bin\\x64_RedKit\\editor.exe" -forceshadercacheusage',raw)
        m=fixture();text=raw.replace(runtime,m['runtimeRoot'].replace('/','\\')).replace(profile,m['profileRoot'].replace('/','\\'))
        self.assertTrue(observe(m,text)['nativePathsVerified'])
        for bad in (text.replace('-forceshadercacheusage','-wrong'),text.replace('\\bin\\x64_RedKit\\editor.exe','\\bin\\x64_RedKit\\wcc_lite.exe')):
            with self.assertRaises(ValueError):observe(m,bad)

    def test_actual_large_raw_bootstrap_log_is_not_filtered_or_truncated(self):
        self.assertEqual(p.MAX_LOG_BYTES,64*1024*1024)
        m=fixture();text=native_log(m)+'\n'+'x'*(14445466-len(native_log(m).encode())-1)
        result=observe(m,text)
        self.assertEqual(len(text.encode()),14445466)
        self.assertEqual(result['nativeLogSHA256'],p.sha(text.encode()))
        wrong=log_observation(m,text);wrong['sha256']=p.sha(native_log(m).encode())
        with self.assertRaises(ValueError):observe(m,text,log_observation=wrong)

    def test_raw_log_bound_counts_utf8_bytes_and_accepts_exact_boundary(self):
        m=fixture();prefix=native_log(m)+'\n';available=p.MAX_LOG_BYTES-len(prefix.encode())
        text=prefix+'ż'*(available//2)+('x'if available%2 else '')
        self.assertEqual(len(text.encode()),p.MAX_LOG_BYTES)
        self.assertEqual(observe(m,text)['nativeLogSHA256'],p.sha(text.encode()))
        with self.assertRaises(ValueError):observe(m,text+'ż')

    def test_windows_separators_case_and_log_bounds(self):
        m=fixture();text=native_log(m).replace('/','\\').replace('\\editoruser.settings','\\\\editoruser.settings')
        r=observe(m,text)
        self.assertTrue(p.authorize_play(m,r,process=observed(m),now=NOW)['gameplayAuthorized'])
        with self.assertRaises(ValueError):observe(m,'x'*(p.MAX_LOG_BYTES+1))

    def test_same_runtime_old_log_wrong_process_path_or_hash_rejected(self):
        m=fixture()
        for field,value in [('modifiedUtc','2026-10-08T11:58:00Z'),('modifiedUtc','2026-10-08T12:01:00Z'),('pid',124),('path',p.OFFICIAL_ROOT+'/bin/editor.log'),('sha256','0'*64),('readAfterLaunch',False)]:
            log=log_observation(m,native_log(m));log[field]=value
            with self.assertRaises(ValueError):observe(m,log_observation=log)

    def test_no_transport_or_mutating_worker_action(self):
        m=fixture();json.dumps(proof(m));json.dumps(p.copy_plan(m))
        self.assertEqual(p.copy_plan(m)['executorImplemented'],False)
        self.assertTrue(p.copy_plan(m)['requiresOneShotReservation'])

    def test_inventory_cap_rejects_before_any_row_validation(self):
        self.assertEqual(p.MAX_INVENTORY_FILES,300000)
        with self.assertRaisesRegex(ValueError,'Bounded runtime inventory'):
            p.make_manifest(operation_id='a'*32,inventory=[None]*300001,inventory_complete=True,gameconf=CONFIG,
                documents_root='C:/Users/user/Documents',fixture_path=p.BASE+'/baseline/a.sav',
                fixture_sha256=p.sha(b'x'),fixture_bytes=1,not_after=NOW)

    def test_cli_reads_valid_manifest_above_old_32MiB_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'larger.json'
            with path.open('w') as stream:
                stream.write(json.dumps(fixture()))
                for _ in range(33):stream.write(' '*1024*1024)
            self.assertGreater(path.stat().st_size,32*1024*1024)
            output=io.StringIO()
            with redirect_stdout(output):p.main([str(path)])
            self.assertEqual(json.loads(output.getvalue())['manifestSHA256'],p.fingerprint(fixture()))

    def test_cli_explicit_256MiB_bound_fails_before_reading_sparse_input(self):
        self.assertEqual(p.MAX_MANIFEST_BYTES,256*1024*1024)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'oversized.json'
            with path.open('wb') as stream:stream.truncate(p.MAX_MANIFEST_BYTES+1)
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):p.main([str(path)])

    def test_cli_parses_actual_manifest_and_emits_reviewable_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'manifest.json';path.write_text(json.dumps(fixture()))
            output=io.StringIO()
            with redirect_stdout(output):p.main([str(path)])
            plan=json.loads(output.getvalue())
            self.assertEqual(plan['manifestSHA256'],p.fingerprint(fixture()))
            self.assertFalse(plan['executorImplemented'])

    def test_cli_rejects_changed_root_in_actual_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'manifest.json';m=fixture();m['runtimeRoot']=p.OFFICIAL_ROOT
            path.write_text(json.dumps(m))
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as error:p.main([str(path)])
            self.assertEqual(error.exception.code,2)


if __name__=='__main__':unittest.main()

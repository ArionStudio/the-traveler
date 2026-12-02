"""Actual snapshot/cache/source validation with temporary files and fake SSH/SFTP."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import save_snapshot as snapshot
import lifecycle as life


class Channel:
    def __init__(self,exit_code=0):self.exit_code=exit_code
    def settimeout(self,value):self.timeout=value
    def recv_exit_status(self):return self.exit_code
    def exit_status_ready(self):return True


class Stream(io.BytesIO):
    def __init__(self,data,exit_code=0):super().__init__(data);self.channel=Channel(exit_code)


class FakeSaves:
    def __init__(self):
        self.files={'SaveA.sav':b'actual save bytes','SaveA.png':b'PNG bytes','steam_autocloud.vdf':b'cloud metadata'}
        self.manifest_calls=0;self.downloads=[];self.commands=[];self.fail_file=None;self.change_after_first=None
        self.transform=None;self.stderr=b'';self.close_tracker=[];self.exit_code=0;self.raw_stdout=None
    def manifest(self):
        self.manifest_calls+=1
        if self.change_after_first and self.manifest_calls==2:self.change_after_first(self.files)
        value={'schemaVersion':1,'source':snapshot.SOURCE,'files':[
            {'name':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'mtimeTicks':123}
            for name,data in sorted(self.files.items())]}
        if self.transform:value=self.transform(value)
        return value
    def exec_command(self,command,timeout):
        self.commands.append(command)
        encoded=command.split('-EncodedCommand ',1)[1]
        assert base64.b64decode(encoded).decode('utf-16-le')==snapshot.HASH_SCRIPT
        data=json.dumps(self.manifest()).encode() if self.raw_stdout is None else self.raw_stdout
        return Stream(b''),Stream(data,self.exit_code),Stream(self.stderr)
    def open(self,path,mode):
        assert mode=='rb';assert path.startswith(snapshot.SOURCE+'/')
        name=path[len(snapshot.SOURCE)+1:];self.downloads.append(name)
        if name==self.fail_file:raise OSError('partial source read failure')
        return Stream(self.files[name])


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.remote=FakeSaves();self.cycle=self.root/'cycle';self.cycle.mkdir()
        self.life=SimpleNamespace(directory=self.cycle,save_cache_dir=self.root/'cache',runner=SimpleNamespace(ssh=self.remote,sftp=self.remote),
            remaining=lambda:30,remote_io=lambda fn,*args:fn(*args))
    def tearDown(self):self.temp.cleanup()
    def capture(self):return snapshot.capture(self.life)
    def next_cycle(self):
        self.cycle=self.root/('cycle'+str(self.remote.manifest_calls));self.cycle.mkdir();self.life.directory=self.cycle

    def test_complete_snapshot_includes_vdf_and_all_bytes_before_manifest(self):
        result=self.capture()
        self.assertTrue(result['complete']);self.assertEqual(result['fileCount'],3)
        self.assertEqual({row['name'] for row in result['files']},set(self.remote.files))
        for row in result['files']:self.assertEqual(Path(row['cachePath']).read_bytes(),self.remote.files[row['name']])
        self.assertEqual(self.remote.manifest_calls,2)
        self.assertEqual(json.loads(Path(result['manifestPath']).read_text())['complete'],True)
        self.assertFalse(result['windowsWritesPerformed'] or result['sourceAtomicityVerified'])

    def test_second_snapshot_hashes_source_but_downloads_zero_when_cache_verified(self):
        first=self.capture();self.next_cycle();self.remote.downloads=[]
        second=self.capture()
        self.assertEqual(self.remote.downloads,[]);self.assertEqual(second['downloadedBytes'],0)
        self.assertEqual(second['reusedFiles'],3);self.assertEqual(self.remote.manifest_calls,4)
        self.assertEqual([r['cachePath'] for r in first['files']],[r['cachePath'] for r in second['files']])

    def test_new_steam_file_downloaded_without_retrieving_existing_hashes(self):
        self.capture();self.remote.files['SteamNew.sav']=b'new steam save';self.next_cycle();self.remote.downloads=[]
        result=self.capture()
        self.assertEqual(self.remote.downloads,['SteamNew.sav']);self.assertEqual(result['fileCount'],4)

    def test_corrupt_cached_blob_is_not_overwritten_or_accepted(self):
        result=self.capture();path=Path(result['files'][0]['cachePath']);old=path.read_bytes();path.write_bytes(b'X'*len(old))
        self.next_cycle();self.remote.downloads=[]
        with self.assertRaisesRegex(life.LifecycleError,'Cached save hash mismatch'):self.capture()
        self.assertEqual(path.read_bytes(),b'X'*len(old));self.assertEqual(self.remote.downloads,[])
        self.assertFalse((self.cycle/'save-snapshot-before-launch.json').exists())

    def test_partial_download_failure_keeps_only_verified_blobs_and_no_complete_manifest(self):
        self.remote.fail_file='SaveA.sav'
        with self.assertRaises(OSError):self.capture()
        self.assertFalse((self.cycle/'save-snapshot-before-launch.json').exists())
        self.assertFalse(json.loads((self.cycle/'save-snapshot-attempt.json').read_text())['complete'])
        self.assertEqual(list((self.root/'cache').glob('.download-*')),[])

    def test_same_size_source_mutation_is_caught_by_download_hash(self):
        original=self.remote.open
        def changed(path,mode):
            if path.endswith('SaveA.sav'):self.remote.files['SaveA.sav']=b'X'*len(self.remote.files['SaveA.sav'])
            return original(path,mode)
        self.remote.open=changed
        with self.assertRaisesRegex(life.LifecycleError,'hash mismatch'):self.capture()
        self.assertFalse((self.cycle/'save-snapshot-before-launch.json').exists())

    def test_source_membership_or_digest_change_after_download_refuses_complete(self):
        self.remote.change_after_first=lambda files:files.update({'LaterSteam.vdf':b'late'})
        with self.assertRaisesRegex(life.LifecycleError,'source changed'):self.capture()
        self.assertFalse((self.cycle/'save-snapshot-before-launch.json').exists())

    def test_caps_invalid_identity_duplicates_and_paths_fail_before_download(self):
        original=self.remote.manifest()
        for transform in (
            lambda v:{**v,'source':'wrong'},lambda v:{**v,'schemaVersion':True},
            lambda v:{**v,'files':[]},lambda v:{**v,'files':v['files']*513},
            lambda v:{**v,'files':[dict(v['files'][0],name='../escape')]},
            lambda v:{**v,'files':[dict(v['files'][0],bytes=snapshot.MAX_FILE_BYTES+1)]},
            lambda v:{**v,'files':[dict(v['files'][0],mtimeTicks=None)]},
            lambda v:{**v,'files':[dict(v['files'][0],sha256='bad')]},
            lambda v:{**v,'files':[v['files'][0],dict(v['files'][0],name=v['files'][0]['name'].upper())]},
            lambda v:{**v,'files':[dict(v['files'][0],name=str(i),bytes=snapshot.MAX_FILE_BYTES) for i in range(5)]}):
            with self.subTest(transform=transform):
                self.remote.transform=transform;self.remote.downloads=[]
                with self.assertRaises(life.LifecycleError):self.capture()
                self.assertEqual(self.remote.downloads,[])
                (self.cycle/'save-snapshot-attempt.json').unlink()

    def test_existing_attempt_or_completed_cycle_is_never_rewritten(self):
        first=self.capture();path=Path(first['manifestPath']);data=path.read_bytes();before=len(self.remote.commands)
        with self.assertRaises(life.LifecycleError):self.capture()
        self.assertEqual(path.read_bytes(),data);self.assertEqual(len(self.remote.commands),before)

    def test_symlink_cache_blob_refused(self):
        result=self.capture();blob=Path(result['files'][0]['cachePath']);target=self.root/'outside';target.write_bytes(blob.read_bytes())
        blob.unlink();blob.symlink_to(target);self.next_cycle()
        with self.assertRaisesRegex(life.LifecycleError,'nonregular'):self.capture()

    def test_local_seed_validates_manifest_and_copies_without_mutable_hardlinks(self):
        archive=self.root/'archive';archive.mkdir();rows=[]
        for name,data in self.remote.files.items():
            (archive/name).write_bytes(data);rows.append({'name':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        manifest=archive/'manifest.json';manifest.write_text(json.dumps({'files':rows}))
        result=snapshot.seed(manifest,self.life.save_cache_dir)
        self.assertEqual(result['importedFiles'],3);self.assertFalse(result['windowsContacted'])
        (archive/'SaveA.sav').write_bytes(b'archive changed later')
        self.assertEqual(snapshot.blob_path(self.life.save_cache_dir,rows[0]['sha256']).read_bytes(),b'actual save bytes')
        self.remote.downloads=[];self.capture();self.assertEqual(self.remote.downloads,[])

    def test_seed_wrong_hash_cannot_create_valid_blob(self):
        archive=self.root/'archive';archive.mkdir();(archive/'one.sav').write_bytes(b'bad')
        manifest=archive/'manifest.json';manifest.write_text(json.dumps({'files':[{'name':'one.sav','bytes':3,'sha256':'0'*64}]}))
        with self.assertRaisesRegex(life.LifecycleError,'backup hash mismatch'):snapshot.seed(manifest,self.life.save_cache_dir)
        self.assertFalse(snapshot.blob_path(self.life.save_cache_dir,'0'*64).exists())

    def diagnostic(self):
        receipts=list(self.cycle.glob('save-hash-failure-*.json'))
        self.assertEqual(len(receipts),1)
        return json.loads(receipts[0].read_text())

    def test_progress_is_suppressed_before_module_use_without_suppressing_errors(self):
        self.capture()
        script=base64.b64decode(self.remote.commands[0].split('-EncodedCommand ',1)[1]).decode('utf-16-le')
        self.assertLess(script.index("$ProgressPreference='SilentlyContinue'"),script.index('Get-ChildItem'))
        self.assertIn("$ErrorActionPreference='Stop'",script)

    def test_any_stderr_including_native_progress_still_rejects_and_preserves_evidence(self):
        self.remote.stderr=b'#< CLIXML\r\n<Objs><Obj S="progress">Preparing modules for first use.</Obj></Objs>'
        with self.assertRaisesRegex(life.LifecycleError,'diagnostic:'):self.capture()
        receipt=self.diagnostic()
        self.assertEqual(receipt['exitCode'],0)
        self.assertEqual(Path(receipt['output']['stderr']['path']).read_bytes(),self.remote.stderr)
        self.assertEqual(json.loads(Path(receipt['output']['stdout']['path']).read_bytes())['source'],snapshot.SOURCE)
        self.assertEqual(receipt['collectorSourceSha256'],hashlib.sha256(Path(snapshot.__file__).read_bytes()).hexdigest())
        self.assertEqual(receipt['hashScriptUtf8Sha256'],hashlib.sha256(snapshot.HASH_SCRIPT.encode()).hexdigest())
        self.assertFalse(receipt['completeProcessOutputClaimed'] or receipt['windowsWritesPerformed'])
        self.assertFalse((self.cycle/'save-snapshot-before-launch.json').exists());self.assertEqual(self.remote.downloads,[])

    def test_nonzero_exit_remains_fatal_even_with_valid_stdout_and_empty_stderr(self):
        self.remote.exit_code=7
        with self.assertRaises(life.LifecycleError):self.capture()
        receipt=self.diagnostic();self.assertEqual(receipt['exitCode'],7)
        self.assertEqual(Path(receipt['output']['stderr']['path']).read_bytes(),b'')
        self.assertEqual(self.remote.downloads,[])

    def test_failure_diagnostic_output_is_bounded_and_reports_truncation(self):
        self.remote.raw_stdout=b'X'*(snapshot.MAX_MANIFEST_BYTES+100)
        self.remote.stderr=b'E'*(snapshot.MAX_DIAGNOSTIC_STDERR_BYTES+100)
        with self.assertRaises(life.LifecycleError):self.capture()
        receipt=self.diagnostic()
        for label,cap in (('stdout',snapshot.MAX_DIAGNOSTIC_STDOUT_BYTES),('stderr',snapshot.MAX_DIAGNOSTIC_STDERR_BYTES)):
            row=receipt['output'][label]
            self.assertEqual(Path(row['path']).stat().st_size,cap)
            self.assertTrue(row['retainedOutputTruncated']);self.assertGreater(row['observedBytes'],cap)

    def test_malformed_manifest_also_retains_successful_process_output(self):
        self.remote.raw_stdout=b'{"wrong":true}'
        with self.assertRaises(life.LifecycleError):self.capture()
        receipt=self.diagnostic();self.assertEqual(receipt['exitCode'],0)
        self.assertEqual(Path(receipt['output']['stdout']['path']).read_bytes(),self.remote.raw_stdout)


class LaunchBoundaryTests(unittest.TestCase):
    def setUp(self):
        import test_lifecycle as fixtures
        self.fixtures=fixtures;self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.runner=fixtures.FakeRunner();self.clock=fixtures.Clock()
        self.patches=[patch.object(life.time,'monotonic',self.clock.monotonic),patch.object(life.time,'sleep',self.clock.sleep)]
        for item in self.patches:item.start()
        self.controller=life.Lifecycle(self.runner,self.root/'cycle',exclusive_desktop=True,
            log=fixtures.FakeLog(self.runner),save_cache_dir=self.root/'cache')
    def tearDown(self):
        for item in reversed(self.patches):item.stop()
        self.temp.cleanup()

    def assert_withheld(self):
        self.assertFalse(any(action!='status' for action,_ in self.runner.jobs))
        self.assertIsNone(self.controller.session)
        self.assertFalse((self.controller.directory/'save-snapshot-before-launch.json').exists())

    def test_real_start_only_launches_after_complete_verified_backup_and_records_path(self):
        original=self.runner.request
        def checked(action,**data):
            if action=='launch':
                manifest=json.loads((self.controller.directory/'save-snapshot-before-launch.json').read_text())
                self.assertTrue(manifest['complete'])
                self.assertEqual({r['name'] for r in manifest['files']},set(self.runner.save_files.files))
                for row in manifest['files']:
                    self.assertEqual(snapshot.file_hash(Path(row['cachePath']),row['bytes']),row['sha256'])
            return original(action,**data)
        self.runner.request=checked
        result=self.controller.start()
        self.assertEqual(result['state'],'fixture_loaded')
        self.assertEqual(self.controller.session['saveSnapshot'],str(self.controller.directory/'save-snapshot-before-launch.json'))
        self.assertEqual(self.runner.save_files.manifest_calls,2)

    def test_partial_read_failure_prevents_launch_and_cannot_automatically_retry(self):
        self.runner.save_files.fail_file='SaveA.sav'
        with self.assertRaises(OSError):self.controller.start()
        self.assert_withheld();self.runner.save_files.fail_file=None
        calls=len(self.runner.save_files.commands)
        with self.assertRaises(FileExistsError):self.controller.start()
        self.assert_withheld();self.assertEqual(len(self.runner.save_files.commands),calls)

    def test_native_hash_error_preserves_debug_and_prevents_launch(self):
        self.runner.save_files.stderr=b'Get-FileHash: access denied'
        self.runner.save_files.exit_code=1
        with self.assertRaisesRegex(life.LifecycleError,'diagnostic:'):self.controller.start()
        self.assert_withheld()
        receipt=json.loads(next(self.controller.directory.glob('save-hash-failure-*.json')).read_text())
        self.assertEqual(receipt['exitCode'],1)
        self.assertEqual(Path(receipt['output']['stderr']['path']).read_bytes(),self.runner.save_files.stderr)

    def test_changed_source_or_caps_prevent_launch(self):
        cases=(lambda remote:setattr(remote,'change_after_first',lambda files:files.update({'new.vdf':b'new'})),
               lambda remote:setattr(remote,'transform',lambda v:{**v,'files':[]}))
        for index,alter in enumerate(cases):
            with self.subTest(index=index):
                self.runner.save_files=FakeSaves();self.runner.ssh=self.runner.save_files;alter(self.runner.save_files)
                self.controller.directory=self.root/('reject'+str(index));self.controller.directory.mkdir()
                self.runner.jobs=[]
                with self.assertRaises(life.LifecycleError):self.controller.start()
                self.assert_withheld()

    def test_verified_cache_corruption_prevents_launch(self):
        self.controller.deadline=30
        snapshot.capture(self.controller)
        row=self.runner.save_files.manifest()['files'][0];blob=snapshot.blob_path(self.root/'cache',row['sha256'])
        blob.write_bytes(b'X'*row['bytes'])
        self.controller.directory=self.root/'fresh';self.controller.directory.mkdir()
        with self.assertRaisesRegex(life.LifecycleError,'Cached save hash mismatch'):self.controller.start()
        self.assert_withheld()

    def test_editor_appearing_during_backup_prevents_duplicate_launch(self):
        original=self.runner.save_files.manifest
        def appeared():
            result=original()
            if self.runner.save_files.manifest_calls==2:self.runner.phase='loaded'
            return result
        self.runner.save_files.manifest=appeared
        with self.assertRaisesRegex(life.LifecycleError,'appeared during'):self.controller.start()
        self.assertFalse(any(action=='launch' for action,_ in self.runner.jobs))
        self.assertIsNone(self.controller.session)

    def test_deadline_expiring_during_hashing_prevents_launch(self):
        original=self.runner.save_files.manifest
        def slow():
            value=original();self.clock.now+=31;return value
        self.runner.save_files.manifest=slow
        with self.assertRaises(life.LifecycleError):self.controller.start(timeout=30)
        self.assert_withheld()


if __name__=='__main__':unittest.main()

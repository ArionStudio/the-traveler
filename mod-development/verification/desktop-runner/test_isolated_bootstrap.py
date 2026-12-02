"""Real local coordinator artifact gates. No Windows/110GB copies are executed."""
import base64
import copy
import gzip
from datetime import timedelta
import json
from pathlib import Path
import tempfile
import unittest

import isolated_bootstrap as b
import isolated_profile as p
from test_isolated_profile import CONFIG, NOW, fixture, copied


class Coordinator(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.directory=Path(self.temp.name)/'operation'
        self.plan=b.prepare_copy(self.directory,operation_id='a'*32,fixture_path=p.BASE+'/baseline/explicit.sav',
            fixture_sha256=p.sha(b'save'),fixture_bytes=4,not_after=NOW+timedelta(hours=2),now=NOW)

    def native_outputs(self):
        m=fixture()
        inventory=dict(schemaVersion=1,operationId='a'*32,sourceRoot=p.OFFICIAL_ROOT,
            documentsRoot=m['documentsRoot'],inventoryComplete=True,sourceAfterVerified=True,
            gameconfBase64=base64.b64encode(CONFIG).decode(),files=[dict(path=r['path'],sha256=r['sourceSHA256'],bytes=r['sourceBytes'],regular=True,reparsePoint=False)for r in m['files']])
        readback=copied(m);readback.pop('manifestSHA256');readback.update(schemaVersion=1,operationId='a'*32,personalProfileCopied=False,fixtureCopied=False)
        for name,value in [('runtime-inventory.json',inventory),('runtime-readback.json',readback)]:b.atomic_new(self.directory/name,value)
        receipt=dict(schemaVersion=1,operationId='a'*32,runtimeRoot=m['runtimeRoot'],phase='completed',complete=True,
            pid=123,startedUtc=(NOW-timedelta(minutes=5)).isoformat(),completedUtc=NOW.isoformat(),
            executorSHA256=p.sha(b.NATIVE_COPY.encode()),specSHA256=p.sha((self.directory/'spec.json').read_bytes()),filesCopied=len(m['files']),sourceBytes=sum(r['sourceBytes']for r in m['files']),
            inventorySHA256=p.sha((self.directory/'runtime-inventory.json').read_bytes()),readbackSHA256=p.sha((self.directory/'runtime-readback.json').read_bytes()),
            editorLaunched=False,fixtureCopied=False,personalProfileCopied=False,sourceAtomicityVerified=False)
        b.atomic_new(self.directory/'copy.receipt.json',receipt)
        return inventory,readback,receipt

    def rewrite(self,name,value):
        (self.directory/name).write_text(json.dumps(value))

    def test_prepares_real_script_spec_and_fixed_ownership_without_execution(self):
        self.assertEqual((self.directory/'copy-runtime.ps1').read_bytes(),b.NATIVE_COPY.encode())
        self.assertFalse(self.plan['partialCopyLaunchAuthorized']);self.assertFalse(self.plan['saveTrialAuthorized'])
        self.assertTrue(self.plan['fullCopyRequired']);self.assertNotIn(p.OFFICIAL_ROOT,self.plan['remoteScript'])
        self.assertFalse((self.directory/'copy.receipt.json').exists())

    def test_native_launch_pins_exact_prepared_spec_before_interpreting_it(self):
        args=self.plan['launchArguments']
        self.assertEqual(args[args.index('-ExpectedSpecSHA256')+1],p.sha((self.directory/'spec.json').read_bytes()))
        driver=b.NATIVE_COPY.split("'@ -ReferencedAssemblies",1)[1]
        guard=driver.index("if ($specHash -cne $ExpectedSpecSHA256)")
        self.assertLess(guard,driver.index('$spec=[Text.Encoding]'))
        self.assertLess(guard,driver.index('$deadline=[DateTimeOffset]::Parse'))
        self.assertLess(guard,driver.index('[TravelerIsolatedCopy]::Copy('))
        self.assertIn('[Parameter(Mandatory=$true)][string]$ExpectedSpecSHA256',b.NATIVE_COPY)

    def test_stream_hash_checks_deadline_around_every_bounded_read(self):
        source=b.NATIVE_LIBRARY
        stream=source[source.index('public static string HashStream'):source.index('public static string HashFile')]
        self.assertIn('Deadline(cutoff);int n=input.Read(buffer,0,buffer.Length);Deadline(cutoff)',stream)
        self.assertIn('hash.TransformBlock(buffer,0,n,buffer,0)',stream)
        self.assertNotIn('ComputeHash(input)',source)
        copy=source[source.index('public static Dictionary<string,object> Copy'):source.index('public static string Smoke')]
        self.assertIn('FileShare.Read',copy)
        self.assertIn('hash.TransformBlock(buffer,0,n,buffer,0);Deadline(cutoff);output.Write(buffer,0,n)',copy)
        # A retired-cache miss may reread the same locked source handle.
        # Native cache fixtures verify the fresh copy; all reads remain bounded.
        driver=b.NATIVE_COPY.split("'@ -ReferencedAssemblies",1)[1]
        startup=driver[driver.index('try {'):driver.index('$deadline=[DateTimeOffset]::Parse')]
        self.assertNotIn('::HashFile(',startup)
        self.assertIn('Executor changed beyond bound',startup)

    def test_native_hash_smoke_executes_exact_emitted_function_without_copy_main(self):
        smoke=b.native_hash_smoke_script()
        self.assertIn(b.NATIVE_LIBRARY,smoke)
        driver=smoke.split("'@ -ReferencedAssemblies",1)[1]
        self.assertIn('::HashStream($stream,$buffer',driver)
        self.assertIn('::UtcNow.AddSeconds(-1)',driver)
        self.assertIn('Native memory hash mismatch',driver)
        for forbidden in ['::Copy(', '::Smoke(', 'CreateDirectory','copy.started','SaveGame','Start-Process','::HashFile(']:
            self.assertNotIn(forbidden,driver)

    def test_final_membership_hashes_and_success_publication_are_deadline_fenced(self):
        source=b.NATIVE_LIBRARY
        final=source[source.index('phase="destination_membership"'):source.index('}catch(Exception error)')]
        self.assertIn('for(int i=0;i<files.Count;i++){Deadline(cutoff)',final)
        self.assertIn('HashFile(actual[i].Full,buffer,cutoff)!=destinationHashes[i]',final)
        self.assertLess(final.index('HashFile(fixture,buffer,cutoff)'),final.index('phase="evidence"'))
        self.assertLess(final.index('readbackHash=HashFile'),final.index('phase="completed"'))
        self.assertIn('WriteEvidence(receiptPath,receipt,cutoff,true)',final)
        atomic=source[source.index('public static void WriteEvidence'):source.index('sealed class Entry')]
        self.assertIn('if(authorized)Deadline(cutoff)',atomic)
        self.assertIn('i+=Chunk',atomic)
        self.assertLess(atomic.rindex('if(authorized)Deadline(cutoff)'),atomic.index('TravelerCopyFS.AtomicPublish'))

    def test_atomic_json_uses_clr_null_not_powershell_null_string(self):
        atomic=b.NATIVE_LIBRARY.split('public static void WriteEvidence',1)[1].split('sealed class Entry',1)[0]
        self.assertIn('TravelerCopyFS.AtomicPublish(temporary,path,authorized?cutoff:DateTimeOffset.MaxValue)',atomic)
        self.assertIn('ReplaceFileW(Wide(destination),Wide(temporary),null,0',b.NATIVE_LIBRARY)
        self.assertNotIn('[IO.File]::Replace',b.NATIVE_COPY)
        self.assertIn('TravelerCopyFS.New(temporary)',atomic)
        self.assertIn('stream.Flush(true)',atomic)

    def test_real_native_fixture_repeats_replacement_and_runs_exact_copy_engine(self):
        smoke=b.native_copy_smoke_script()
        self.assertIn(b.NATIVE_LIBRARY,smoke)
        self.assertIn('::Smoke(',smoke.split("'@ -ReferencedAssemblies",1)[1])
        fixture=b.NATIVE_LIBRARY.split('public static string Smoke',1)[1]
        self.assertIn('isolation-fixtures/',fixture)
        self.assertIn('Fixture already attempted',fixture)
        self.assertEqual(fixture.count('WriteEvidence(repeated,'),3)
        self.assertIn('Utf8.GetString(TravelerCopyFS.ReadBytes(repeated))!="{\\\"value\\\":3}"',fixture)
        self.assertIn('for(int i=0;i<1000;i++)',fixture)
        self.assertIn('var receipt=Copy(source,target,operation',fixture)
        self.assertIn('receipt["filesCopied"]!=1002',fixture)
        self.assertIn('"nativeFullRuntimeVerified",false',fixture)

    def test_native_copy_reuses_one_buffer_and_preserves_both_complete_verifications(self):
        copy=b.NATIVE_LIBRARY.split('public static Dictionary<string,object> Copy',1)[1].split('public static string Smoke',1)[0]
        self.assertEqual(copy.count('new byte[Chunk]'),1)
        self.assertLess(copy.index('new byte[Chunk]'),copy.index('foreach(var file in files){\n'))
        self.assertIn('phase="source_after";var after=Inventory(source,cutoff)',copy)
        self.assertIn('HashFile(after[i].Full,buffer,cutoff)!=sourceHashes[i]',copy)
        self.assertIn('phase="destination_membership";var actual=Inventory(runtime,cutoff)',copy)
        self.assertIn('HashFile(actual[i].Full,buffer,cutoff)!=destinationHashes[i]',copy)
        self.assertLess(copy.index('HashFile(actual[i].Full'),copy.index('phase="completed"'))
        self.assertLess(len(b.NATIVE_COPY.encode()),65536)

    def test_all_native_copy_filesystem_operations_cross_wide_boundary(self):
        engine=b.NATIVE_LIBRARY.split('public static class TravelerIsolatedCopy',1)[1]
        for legacy in ['Path.GetFullPath(', 'Path.GetDirectoryName(', 'File.', 'Directory.', 'FileInfo(', 'new FileStream(']:
            self.assertNotIn(legacy,engine)
        boundary=b.NATIVE_LIBRARY.split('static class TravelerCopyFS',1)[1].split('public static class TravelerIsolatedCopy',1)[0]
        for wide_call in ['GetFileAttributesW(Wide(path))','GetFileAttributesExW(Wide(path)','FindFirstFileW(Wide(canonical)','CreateFileW(Wide(path)','CreateDirectoryW(Wide(canonical)','ReplaceFileW(Wide(destination),Wide(temporary),null','MoveFileExW(Wide(temporary),Wide(destination),0)']:
            self.assertIn(wide_call,boundary)
        self.assertIn('new FileStream(handle,',boundary)
        self.assertIn('createNew?0u:1u',boundary)
        self.assertIn('createNew?1u:3u',boundary)
        self.assertIn('finally{FindClose(handle);}',boundary)
        self.assertNotIn('AppContext.SetSwitch',b.NATIVE_LIBRARY)
        self.assertNotIn('Registry.',b.NATIVE_LIBRARY)

    def test_actual_native_fixture_requires_long_unicode_in_all_hash_passes(self):
        fixture=b.NATIVE_LIBRARY.split('public static string Smoke',1)[1]
        self.assertIn('TravelerCopyFS.VerifyLayouts()',fixture)
        self.assertIn('new string(\'a\',90)',fixture)
        self.assertIn('\\u6f22\\u5b57_',fixture)
        self.assertIn('source+"/"+longRelative).Length<=300',fixture)
        self.assertIn('target+"/"+longRelative).Length<=300',fixture)
        self.assertIn('HashFile(source+"/"+longRelative',fixture)
        self.assertIn('HashFile(target+"/"+longRelative',fixture)
        self.assertIn('"longUnicodePathVerified",true',fixture)
        self.assertIn('"filesCopied",1002',fixture)

    def compressed_outputs(self):
        self.native_outputs()
        receipt=json.loads((self.directory/'copy.receipt.json').read_bytes())
        for name,key in [('runtime-inventory.json','inventoryGzipSHA256'),('runtime-readback.json','readbackGzipSHA256')]:
            raw=self.directory/name;data=gzip.compress(raw.read_bytes(),mtime=0)
            (self.directory/(name+'.gz')).write_bytes(data);receipt[key]=p.sha(data);raw.unlink()
        self.rewrite('copy.receipt.json',receipt)
        return receipt

    def test_gzip_transport_restores_exact_raw_hashes_without_claiming_freshness(self):
        receipt=self.compressed_outputs();result=b.restore_transport_artifacts(self.directory)
        self.assertTrue(result['rawHashesVerified']);self.assertFalse(result['nativeFreshnessVerified'])
        self.assertFalse(result['launchAuthorized'])
        self.assertEqual(p.sha((self.directory/'runtime-inventory.json').read_bytes()),receipt['inventorySHA256'])
        self.assertEqual(b.adopt_copy(self.directory,now=NOW)['filesVerified'],7)

    def test_changed_compressed_receipt_or_raw_hash_never_adopts_or_replays(self):
        receipt=self.compressed_outputs()
        zipped=self.directory/'runtime-readback.json.gz';zipped.write_bytes(zipped.read_bytes()+b'changed')
        with self.assertRaisesRegex(ValueError,'Compressed evidence bytes changed'):b.restore_transport_artifacts(self.directory)
        self.assertFalse((self.directory/'runtime-inventory.json').exists())
        receipt['readbackGzipSHA256']=p.sha(zipped.read_bytes());receipt['inventorySHA256']='0'*64
        self.rewrite('copy.receipt.json',receipt)
        with self.assertRaisesRegex(ValueError,'Raw evidence bytes changed'):b.restore_transport_artifacts(self.directory)
        self.assertTrue((self.directory/'runtime-inventory.json').exists())
        with self.assertRaisesRegex(ValueError,'already exists'):b.restore_transport_artifacts(self.directory)
        self.assertFalse((self.directory/'adopted.json').exists())

    def test_compressed_expansion_bound_leaves_partial_without_success(self):
        self.compressed_outputs();old=b.MAX_JSON_BYTES
        try:
            b.MAX_JSON_BYTES=1100
            with self.assertRaisesRegex(ValueError,'Decompressed artifact exceeds bound'):b.restore_transport_artifacts(self.directory)
        finally:b.MAX_JSON_BYTES=old
        self.assertTrue((self.directory/'runtime-inventory.json').exists())
        self.assertFalse((self.directory/'runtime-readback.json').exists())
        self.assertFalse((self.directory/'adopted.json').exists())

    def test_native_compression_is_finished_and_hashed_before_completion_receipt(self):
        source=b.NATIVE_LIBRARY
        self.assertIn('new GZipStream(output,CompressionMode.Compress,true)',source)
        self.assertIn('return HashFile(destination,buffer,cutoff)',source)
        self.assertLess(source.index('inventoryGzipHash=CompressEvidence'),source.index('phase="completed"'))
        self.assertIn('"inventoryGzipSHA256",inventoryGzipHash',source)
        self.assertIn('"gzipRawHashesVerified",true',source)

    def test_repeated_prepare_never_replaces_reserved_operation(self):
        before=(self.directory/'spec.json').read_bytes()
        with self.assertRaises(ValueError):b.prepare_copy(self.directory,operation_id='a'*32,fixture_path=p.BASE+'/baseline/a.sav',fixture_sha256='0'*64,fixture_bytes=1,not_after=NOW+timedelta(hours=1),now=NOW)
        self.assertEqual(before,(self.directory/'spec.json').read_bytes())

    def test_adopts_only_actual_full_hash_readback_and_keeps_welcome_only(self):
        self.native_outputs();r=b.adopt_copy(self.directory,now=NOW)
        self.assertEqual(r['filesVerified'],7);self.assertFalse(r['nativeEditorBootstrapVerified']);self.assertFalse(r['gameplayAuthorized'])
        launch=b.welcome_plan(self.directory,editor_present=False,exclusive=True,now=NOW)
        self.assertEqual(launch['arguments'],['-forceshadercacheusage']);self.assertTrue(launch['workerAllowlistRequired']);self.assertFalse(launch['saveTrialAuthorized'])

    def test_second_adoption_never_replays_or_overwrites_accepted_manifest(self):
        self.native_outputs();b.adopt_copy(self.directory,now=NOW)
        before=(self.directory/'adopted.json').read_bytes()
        with self.assertRaises(FileExistsError):b.adopt_copy(self.directory,now=NOW)
        self.assertEqual(before,(self.directory/'adopted.json').read_bytes())

    def test_native_failed_partial_or_uncertain_receipt_cannot_enable_launch(self):
        _,_,r=self.native_outputs()
        for patch in [dict(phase='failed',complete=False),dict(complete=False),dict(filesCopied=3),dict(sourceBytes=1),dict(pid=0),dict(editorLaunched=True)]:
            self.rewrite('copy.receipt.json',{**r,**patch})
            with self.assertRaises(ValueError):b.adopt_copy(self.directory,now=NOW)
        self.assertFalse((self.directory/'manifest.json').exists())

    def test_changed_downloaded_bytes_or_spec_fail_before_manifest_creation(self):
        inventory,_,r=self.native_outputs();self.rewrite('runtime-inventory.json',{**inventory,'inventoryComplete':False})
        with self.assertRaises(ValueError):b.adopt_copy(self.directory,now=NOW)
        self.rewrite('copy.receipt.json',r);self.assertFalse((self.directory/'manifest.json').exists())

    def test_source_after_failure_extra_file_and_reparse_readbacks_fail(self):
        inventory,readback,receipt=self.native_outputs()
        for inv,rb in [({**inventory,'sourceAfterVerified':False},readback),(inventory,{**readback,'files':readback['files']+[readback['files'][0]]}),(inventory,{**readback,'files':[dict(readback['files'][0],reparsePoint=True)]+readback['files'][1:]})]:
            self.rewrite('runtime-inventory.json',inv);self.rewrite('runtime-readback.json',rb)
            self.rewrite('copy.receipt.json',{**receipt,'inventorySHA256':p.sha((self.directory/'runtime-inventory.json').read_bytes()),'readbackSHA256':p.sha((self.directory/'runtime-readback.json').read_bytes())})
            with self.assertRaises(ValueError):b.adopt_copy(self.directory,now=NOW)

    def test_stale_future_or_expired_receipts_do_not_authorize_new_copy(self):
        _,_,r=self.native_outputs()
        for completed in [NOW-timedelta(seconds=121),NOW+timedelta(seconds=1)]:
            self.rewrite('copy.receipt.json',{**r,'completedUtc':completed.isoformat()})
            with self.assertRaises(ValueError):b.adopt_copy(self.directory,now=NOW)
        self.rewrite('copy.receipt.json',r)
        with self.assertRaises(ValueError):b.adopt_copy(self.directory,now=NOW+timedelta(hours=3))

    def test_missing_native_output_does_not_create_a_success_manifest(self):
        with self.assertRaises(FileNotFoundError):b.adopt_copy(self.directory,now=NOW)
        self.assertFalse((self.directory/'manifest.json').exists())

    def test_full_inventory_count_and_json_byte_caps_are_explicit(self):
        self.assertEqual(p.MAX_INVENTORY_FILES,300000);self.assertEqual(p.MAX_MANIFEST_BYTES,256*1024*1024)
        with tempfile.NamedTemporaryFile(dir=self.temp.name)as f:
            f.truncate(b.MAX_JSON_BYTES+1)
            with self.assertRaises(ValueError):b.bounded_json(f.name)
        rows=[None]*(p.MAX_INVENTORY_FILES+1)
        with self.assertRaisesRegex(ValueError,'Bounded runtime inventory'):p.make_manifest(operation_id='a'*32,inventory=rows,inventory_complete=True,gameconf=CONFIG,documents_root='C:/Users/user/Documents',fixture_path=p.BASE+'/baseline/a.sav',fixture_sha256=p.sha(b'x'),fixture_bytes=1,not_after=NOW)

    def test_executor_has_durable_one_shot_hash_deadline_and_no_destructive_or_launch_paths(self):
        source=b.NATIVE_COPY
        for guard in ['FileMode]::CreateNew','reservedByThis','copy.started.json','source_after','Destination bytes/membership changed','"sourceAtomicityVerified",false','Reparse tree entry forbidden','FileShare.Read','output.Flush(true)','Deadline(cutoff);int n=input.Read','Deadline(cutoff);output.Write']:
            self.assertIn(guard,source)
        for unsafe in ['Start-Process','SaveGame','LoadGame','Remove-Item','CreateHardLink','mklink','ReleaseNoSaveLock','Unpause','Copy-Item']:
            self.assertNotIn(unsafe,source)
        driver=source.split("'@ -ReferencedAssemblies",1)[1]
        self.assertLess(source.index("$ProgressPreference='SilentlyContinue'"),source.index('Get-Item'))
        self.assertLess(driver.index('$reservedByThis=$true'),driver.index('[TravelerIsolatedCopy]::Copy('))
        self.assertNotIn('The Witcher 3/gamesaves',source)

if __name__=='__main__':unittest.main()

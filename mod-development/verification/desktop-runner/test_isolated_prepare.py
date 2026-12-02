import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys
import stat
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace

spec=importlib.util.spec_from_file_location('welcome',Path(__file__).with_name('isolated_prepare.py'))
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
NOW=datetime(2026,10,8,12,tzinfo=timezone.utc)
class Channel:
    def settimeout(self,n):assert n>0
    def exit_status_ready(self):return True
    def recv_exit_status(self):return 0
class Stream(io.BytesIO):
    channel=Channel()
class SFTP:
    def __init__(self):self.files={};self.dirs=set();self.calls=[];self.fail=None
    def get_channel(self):return Channel()
    def stat(self,p):
        if p not in self.files:raise FileNotFoundError(p)
        return SimpleNamespace(st_size=len(self.files[p]))
    def lstat(self,p):
        if p not in self.dirs:raise FileNotFoundError(p)
        return SimpleNamespace(st_mode=stat.S_IFDIR|0o700)
    def mkdir(self,p):
        if p in self.dirs:raise FileExistsError(p)
        self.dirs.add(p)
    def putfo(self,f,p,**kw):
        self.calls.append(('put',p,kw));self.files[p]=f.read()
        if self.fail:raise self.fail
    def getfo(self,p,out,**kw):self.calls.append(('get',p,kw));out.write(self.files[p])
    def rename(self,a,b):self.calls.append(('rename',a,b));self.files[b]=self.files.pop(a)
class SSH:
    def __init__(self,fail=None):self.calls=[];self.fail=fail
    def exec_command(self,command,**kw):
        self.calls.append(command)
        if self.fail:raise self.fail
        return Stream(),Stream(b'ok'),Stream()
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.d=Path(self.tmp.name)
        self.clock=patch.object(w,'fresh_time',return_value=NOW);self.clock.start()
    def tearDown(self):self.clock.stop();self.tmp.cleanup()
    def test_repository_and_runner_imports_derive_from_module_location(self):
        runner=Path(__file__).resolve().parent
        self.assertEqual(w.REPO,runner.parents[2])
        self.assertEqual(Path(w.client.__file__).resolve().parent,runner)
        self.assertEqual(Path(w.bridge.__file__).resolve().parent,runner)
    def test_cli_from_unrelated_directory_rejects_partial_snapshot_before_transport(self):
        path,value=self.snapshot();value['complete']=False;path.write_text(json.dumps(value))
        owner=self.d/'owner.json';owner.write_text('{}')
        command=[sys.executable,str(Path(w.__file__).resolve()),'observe',
            '--copy-directory',str(self.d/'copy'),'--owner',str(owner),
            '--evidence-dir',str(self.d/'evidence'),'--personal-snapshot',str(path)]
        result=subprocess.run(command,cwd=self.d,capture_output=True,text=True,timeout=10)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Complete read-only personal snapshot schema/source required',result.stderr)
        self.assertNotIn('ModuleNotFoundError',result.stderr)
        self.assertFalse((self.d/'evidence').exists())
    def record(self,data=b'abc'):
        return dict(destination='C:/owned/f',temporary='C:/owned/f.abcd.tmp',sha256=w.profile.sha(data),phase='reserved')
    def runner(self):return SimpleNamespace(sftp=SFTP(),ssh=SSH())
    def stage(self,runner=None):
        r=runner or self.runner();(self.d/'fixture').mkdir()
        (self.d/'fixture/fixture-spec.json').write_text('{}');(self.d/'fixture/stage-fixture.ps1').write_text('native')
        cutoff=(NOW+timedelta(seconds=120)).isoformat()
        m={'operationId':'a'*32};attempt='c'*32;spec={'notAfterUtc':cutoff,'attemptId':attempt}
        root=w.bootstrap.OPERATIONS+'/'+m['operationId']+'/fixture-attempts/'+attempt
        plan={'remoteDirectory':root,'specSHA256':w.profile.sha(b'{}'),'attemptId':attempt}
        r.sftp.files[root+'/fixture.receipt.json']=json.dumps({'complete':True,'attemptId':attempt}).encode()
        r.sftp.files[root+'/interactive.receipt.json']=json.dumps(dict(ok=True,attemptId=attempt,task='TravelerFixtureStage-'+attempt,scriptSHA256=w.profile.sha(b'native'),specSHA256=plan['specSHA256'])).encode()
        return r,m,spec,plan,cutoff
    def rows(self):return [{'name':f's{i}.sav','bytes':1,'sha256':'a'*64,'mtimeTicks':1}for i in range(80)]
    def snapshot(self):
        rows=[]
        for name,data in [('new-autosave.sav',b'new valid save'),('steam_autocloud.vdf',b'cloud metadata')]:
            cache=self.d/(name+'.cache');cache.write_bytes(data)
            rows.append(dict(name=name,bytes=len(data),sha256=w.profile.sha(data),mtimeTicks=1,cachePath=str(cache)))
        value=dict(schemaVersion=1,source=w.save_snapshot.SOURCE,complete=True,createdAtUtc=NOW.isoformat(),
            files=rows,fileCount=len(rows),totalBytes=sum(x['bytes']for x in rows),downloadedBytes=0,reusedFiles=len(rows),
            windowsWritesPerformed=False,sourceAtomicityVerified=False)
        path=self.d/'snapshot.json';path.write_text(json.dumps(value));return path,value
    def test_adopted_context_reuses_one_readback_read_but_verifies_changed_receipt(self):
        import test_isolated_profile as fixtures
        manifest=fixtures.fixture();readback=fixtures.copied(manifest)
        receipt={'operationId':manifest['operationId'],'runtimeRoot':manifest['runtimeRoot'],'complete':True,'phase':'completed'}
        raw=json.dumps(receipt).encode()
        adopted={'phase':'copy_verified','operationId':manifest['operationId'],'manifestSHA256':w.profile.fingerprint(manifest),'nativeReceiptSHA256':w.profile.sha(raw)}
        for name,value in [('manifest.json',manifest),('verified-copy.json',readback),('adopted.json',adopted)]:
            (self.d/name).write_text(json.dumps(value))
        (self.d/'copy.receipt.json').write_bytes(raw)
        with patch.object(w.bootstrap,'bounded_json',wraps=w.bootstrap.bounded_json) as read:
            context,copied=w.adopted_manifest(self.d,with_copy=True)
        self.assertIs(type(context),w.profile.ValidatedManifest)
        self.assertEqual(sum(Path(c.args[0]).name=='verified-copy.json' for c in read.call_args_list),1)
        self.assertEqual(w.profile.fingerprint(context),w.profile.fingerprint(manifest))
        copied['files'][0]['sha256']='0'*64
        with self.assertRaises(ValueError):w.profile.verify_copy(context,copied)

    def test_explicit_snapshot_verifies_actual_cache_and_dynamic_exact_count(self):
        path,value=self.snapshot();expected,proof=w.personal_snapshot_expected(path)
        self.assertEqual(expected,{x['name']:x['sha256']for x in value['files']})
        self.assertTrue(proof['actualCachedBytesVerified']);self.assertEqual(proof['sha256'],w.sha_file(path))
        receipt=w.compare_personal(expected,{'source':w.save_snapshot.SOURCE,'files':value['files']})
        self.assertEqual(receipt['expectedCount'],2);self.assertEqual(receipt['actualCount'],2)
        self.assertEqual(w.expected_personal(personal_snapshot=path),expected)
    def test_explicit_snapshot_schema_partial_counts_future_and_wrong_source_rejected(self):
        path,value=self.snapshot()
        for field,bad in [('complete',False),('schemaVersion',True),('source','C:/other'),('windowsWritesPerformed',True),
                          ('sourceAtomicityVerified',True),('fileCount',80),('totalBytes',0),('downloadedBytes',-1),
                          ('reusedFiles',3),('createdAtUtc',(NOW+timedelta(seconds=1)).isoformat())]:
            changed=dict(value);changed[field]=bad;path.write_text(json.dumps(changed))
            with self.subTest(field=field),self.assertRaises(ValueError):w.personal_snapshot_expected(path)
    def test_explicit_snapshot_corrupt_missing_or_changed_size_cache_rejected(self):
        path,value=self.snapshot();cache=Path(value['files'][0]['cachePath']);original=cache.read_bytes()
        for bad in (b'x'*len(original),b'partial'):
            cache.write_bytes(bad)
            with self.assertRaises((ValueError,w.lifecycle.LifecycleError)):w.personal_snapshot_expected(path)
        cache.unlink()
        with self.assertRaises(FileNotFoundError):w.personal_snapshot_expected(path)
    def test_explicit_snapshot_symlink_receipt_and_cache_ancestry_rejected(self):
        path,value=self.snapshot();link=self.d/'linked.json';link.symlink_to(path)
        with self.assertRaises(ValueError):w.personal_snapshot_expected(link)
        directory=self.d/'real';directory.mkdir();cache=directory/'blob';cache.write_bytes(b'new valid save')
        parent=self.d/'alias';parent.symlink_to(directory,target_is_directory=True)
        value['files'][0]['cachePath']=str(parent/'blob');path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):w.personal_snapshot_expected(path)
    def test_explicit_snapshot_duplicate_names_and_missing_modification_identity_rejected(self):
        path,value=self.snapshot();value['files'][1]['name']=value['files'][0]['name'].upper();path.write_text(json.dumps(value))
        with self.assertRaises(w.lifecycle.LifecycleError):w.personal_snapshot_expected(path)
        value['files'][1]['name']='steam_autocloud.vdf';value['files'][0].pop('mtimeTicks');path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):w.personal_snapshot_expected(path)
    def test_explicit_snapshot_receipt_change_during_cache_verification_rejected(self):
        path,value=self.snapshot();original=w.save_snapshot.file_hash
        def changed(*args):
            value['createdAtUtc']=(NOW-timedelta(seconds=1)).isoformat();path.write_text(json.dumps(value));return original(*args)
        with patch.object(w.save_snapshot,'file_hash',side_effect=changed),self.assertRaises(ValueError):w.personal_snapshot_expected(path)
    def test_explicit_snapshot_still_rejects_live_rotation_missing_or_extra(self):
        path,value=self.snapshot();expected=w.expected_personal(personal_snapshot=path)
        for rows in (value['files'][1:],value['files']+[dict(name='unexpected.sav',bytes=1,sha256='a'*64)]):
            with self.assertRaises(ValueError):w.compare_personal(expected,dict(source=w.save_snapshot.SOURCE,files=rows))
    def test_invalid_cli_snapshot_rejects_before_transport(self):
        path,value=self.snapshot();value['complete']=False;path.write_text(json.dumps(value))
        owner=self.d/'owner.json';owner.write_text('{}')
        with patch.object(w.client,'DesktopRunner')as runner,self.assertRaises(ValueError):
            w.main(['observe','--copy-directory',str(self.d/'copy'),'--owner',str(owner),'--evidence-dir',str(self.d/'evidence'),'--personal-snapshot',str(path)])
        runner.assert_not_called();self.assertFalse((self.d/'evidence').exists())
    def test_full_exact_save_map(self):
        rows=self.rows();r=w.compare_personal({x['name']:x['sha256']for x in rows},{'source':w.save_snapshot.SOURCE,'files':rows})
        self.assertTrue(r['allExpectedUnchanged']);self.assertEqual(len(r['actual']),80)
    def test_changed_save_rejected(self):
        rows=self.rows();expected={x['name']:x['sha256']for x in rows};rows[0]['sha256']='b'*64
        with self.assertRaises(ValueError):w.compare_personal(expected,{'source':w.save_snapshot.SOURCE,'files':rows})
    def test_extra_save_rejected(self):
        rows=self.rows();expected={x['name']:x['sha256']for x in rows};rows.append({'name':'extra.sav','bytes':1,'sha256':'a'*64})
        with self.assertRaises(ValueError):w.compare_personal(expected,{'source':w.save_snapshot.SOURCE,'files':rows})
    def test_baseline_exact80_duplicate_rejected(self):
        rows=[{'Name':f's{i}','SHA256':'a'*64}for i in range(80)];a=self.d/'a';b=self.d/'b'
        a.write_text(json.dumps(rows[:71]));b.write_text(json.dumps(rows[71:]));self.assertEqual(len(w.expected_personal(a,b)),80)
        rows[79]['Name']='S1';b.write_text(json.dumps(rows[71:]))
        with self.assertRaises(ValueError):w.expected_personal(a,b)
    def test_upload_pipelined_prefetch_exact(self):
        r=self.runner();record=self.record();w.upload_new(r,b'abc',record,NOW+timedelta(seconds=20))
        self.assertEqual(record['phase'],'published');self.assertEqual(r.sftp.files[record['destination']],b'abc')
        self.assertFalse(r.sftp.calls[0][2]['confirm']);self.assertTrue(r.sftp.calls[1][2]['prefetch'])
    def test_existing_temp_is_not_replayed(self):
        r=self.runner();record=self.record();r.sftp.files[record['temporary']]=b'partial'
        with self.assertRaises(FileExistsError):w.upload_new(r,b'abc',record,NOW+timedelta(seconds=20))
        self.assertEqual(r.sftp.calls,[])
    def test_expired_no_upload(self):
        r=self.runner()
        with self.assertRaises(TimeoutError):w.upload_new(r,b'abc',self.record(),NOW)
        self.assertEqual(r.sftp.calls,[])
    def test_bytes_reservation_rejects_before_upload(self):
        r=self.runner()
        with self.assertRaises(ValueError):w.upload_new(r,b'wrong',self.record(),NOW+timedelta(seconds=20))
        self.assertEqual(r.sftp.calls,[])
    def test_upload_expiry_no_rename(self):
        r=self.runner();record=self.record();values=[NOW,NOW,NOW,NOW+timedelta(seconds=30)]
        with patch.object(w,'fresh_time',side_effect=values),self.assertRaises(TimeoutError):
            w.upload_new(r,b'abc',record,NOW+timedelta(seconds=20))
        self.assertEqual([x[0]for x in r.sftp.calls],['put'])
    def test_native_once_and_reservations(self):
        r,m,spec,plan,cutoff=self.stage()
        result=w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertTrue(result['complete']);self.assertEqual(len(r.ssh.calls),1)
        for name in ('fixture-spec.json','stage-fixture.ps1'):
            reserved=json.loads((self.d/f'upload-{name}-attempt.json').read_text());self.assertIn('temporary',reserved)
            self.assertEqual(reserved['phase'],'reserved')
        with self.assertRaises(FileExistsError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(len(r.ssh.calls),1)
    def test_upload_unknown_preserves_exact_temp_no_execute(self):
        r,m,spec,plan,cutoff=self.stage();r.sftp.fail=OSError('Failure')
        with self.assertRaises(OSError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        saved=json.loads((self.d/'stage-failed-or-unknown.json').read_text())
        self.assertEqual(saved['uploads'][0]['temporary'],r.sftp.calls[0][1]);self.assertEqual(r.ssh.calls,[])
    def test_native_unknown_preserves_ids_no_repeat(self):
        r,m,spec,plan,cutoff=self.stage();r.ssh=SSH(TimeoutError('unknown'))
        with self.assertRaises(TimeoutError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        result=json.loads((self.d/'stage-failed-or-unknown.json').read_text());self.assertTrue(result['noReplay']);self.assertEqual(len(r.ssh.calls),1)
        self.assertEqual(result['nativeReceiptPath'],plan['remoteDirectory']+'/fixture.receipt.json')
    def test_shorter_permission_window_cannot_start_native(self):
        r,m,spec,plan,cutoff=self.stage()
        with self.assertRaises(ValueError):w.run_stage(r,m,spec,plan,self.d,not_after=NOW+timedelta(seconds=60))
        self.assertEqual(r.sftp.calls,[]);self.assertEqual(r.ssh.calls,[])
    def test_interactive_dispatch_has_pinned_single_execution_and_existing_principal(self):
        r,m,spec,plan,cutoff=self.stage()
        wrapper,dispatch,task=w.interactive_stage_scripts(m,spec,plan,w.profile.sha(b'native'))
        self.assertIn("Get-ScheduledTask -TaskName 'TravelerPersistentDesktopV1'",dispatch)
        self.assertIn("-LogonType Interactive -RunLevel Limited",dispatch)
        self.assertIn("LogonType.ToString() -cne 'Interactive'",dispatch)
        self.assertIn("RunLevel.ToString() -cne 'Limited'",dispatch)
        self.assertIn('[IO.FileMode]::CreateNew',dispatch)
        self.assertLess(dispatch.index('[IO.FileMode]::CreateNew'),dispatch.index('Start-ScheduledTask'))
        self.assertEqual(dispatch.count('Start-ScheduledTask'),1)
        self.assertNotIn('EnumWindows',dispatch)
        self.assertIn(w.profile.sha(wrapper),dispatch)
        self.assertIn(w.profile.sha(b'native'),dispatch)
        native=wrapper.decode();self.assertEqual(native.count("$null=& ($root+'/stage-fixture.ps1')"),1)
        self.assertIn('-AttemptId $attempt',native);self.assertIn('interactive.started.json',native)
        self.assertIn('interactive.receipt.json',native);self.assertIn('catch{$receipt.error=',native)
        self.assertNotIn('Remove-ScheduledTask',dispatch)
    def test_wrong_spec_pin_and_unscoped_attempt_cannot_upload(self):
        r,m,spec,plan,cutoff=self.stage();plan['specSHA256']='b'*64
        with self.assertRaises(ValueError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(r.sftp.calls,[]);self.assertEqual(r.ssh.calls,[])
        plan['specSHA256']=w.profile.sha(b'{}');plan['remoteDirectory']='C:/foreign'
        with self.assertRaises(ValueError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(r.sftp.calls,[])
    def test_existing_remote_attempt_never_adopted_or_dispatched(self):
        r,m,spec,plan,cutoff=self.stage();r.sftp.dirs.add(plan['remoteDirectory']);r.sftp.dirs.add(plan['remoteDirectory'].rsplit('/',1)[0])
        with self.assertRaises(FileExistsError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(r.sftp.calls,[]);self.assertEqual(r.ssh.calls,[])
    def test_attempt_parent_link_and_expiry_reject_before_mkdir_or_upload(self):
        r,m,spec,plan,cutoff=self.stage()
        with patch.object(r.sftp,'lstat',return_value=SimpleNamespace(st_mode=stat.S_IFLNK|0o777)),self.assertRaises(ValueError):
            w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(r.sftp.dirs,set());self.assertEqual(r.sftp.calls,[]);self.assertEqual(r.ssh.calls,[])
        with self.assertRaises(TimeoutError):w.stage_directory(r,plan['remoteDirectory'],NOW)
        self.assertEqual(r.sftp.dirs,set())
    def test_interactive_wrapper_requires_running_worker_and_nonzero_session(self):
        r,m,spec,plan,cutoff=self.stage();wrapper,dispatch,task=w.interactive_stage_scripts(m,spec,plan,w.profile.sha(b'native'))
        self.assertIn("$worker.State.ToString() -cne 'Running'",dispatch)
        self.assertIn("$ProgressPreference='SilentlyContinue'",dispatch)
        self.assertIn("$ProgressPreference='SilentlyContinue'",wrapper.decode())
        self.assertIn('SessionId -le 0',wrapper.decode())
    def test_interactive_explicit_failure_preserves_receipt_never_executes_again(self):
        r,m,spec,plan,cutoff=self.stage();path=plan['remoteDirectory']+'/interactive.receipt.json'
        value=json.loads(r.sftp.files[path]);value['ok']=False;value['error']='wrong_desktop';r.sftp.files[path]=json.dumps(value).encode()
        with self.assertRaises(ValueError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(len(r.ssh.calls),1);self.assertTrue((self.d/'interactive.receipt.native.json').exists())
        with self.assertRaises(FileExistsError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(len(r.ssh.calls),1)
    def test_interactive_receipt_wrong_attempt_rejected(self):
        r,m,spec,plan,cutoff=self.stage();path=plan['remoteDirectory']+'/interactive.receipt.json'
        value=json.loads(r.sftp.files[path]);value['attemptId']='d'*32;r.sftp.files[path]=json.dumps(value).encode()
        with self.assertRaises(ValueError):w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(len(r.ssh.calls),1)
    def test_missing_interactive_receipt_times_out_without_repeat(self):
        r,m,spec,plan,cutoff=self.stage();del r.sftp.files[plan['remoteDirectory']+'/interactive.receipt.json']
        with patch.object(w,'stage_receipt',side_effect=TimeoutError('pending exact task')),self.assertRaises(TimeoutError):
            w.run_stage(r,m,spec,plan,self.d,not_after=cutoff)
        self.assertEqual(len(r.ssh.calls),1)
        saved=json.loads((self.d/'stage-failed-or-unknown.json').read_text())
        self.assertEqual(saved['task'],'TravelerFixtureStage-'+plan['attemptId']);self.assertTrue(saved['noReplay'])
    def test_observation_checks_saves_after_log_and_mints_fresh(self):
        r=self.runner();m={'runtimeRoot':'C:/owned'};owner={'pid':12,'startedUtc':NOW.isoformat()};events=[]
        class Life:
            def __init__(self,*a,**kw):pass
            def request(self,*a):events.append('status');return {'ok':True}
        def saves(*a):events.append('saves');return {'files':self.rows(),'source':w.save_snapshot.SOURCE}
        def logs(*a):events.append('log');return b'\xef\xbb\xbfnative',{'fullCurrentFileClaimed':False}
        metadata={'process':dict(owner),'log':{'path':'C:/owned/bin/editor.log','bytes':10,'modifiedUtc':NOW.isoformat()}}
        proof={'observedAtUtc':NOW.isoformat()}
        with patch.object(w,'adopted_manifest',return_value=(m,{})),patch.object(w.bridge,'_owner_process'),patch.object(w.lifecycle,'Lifecycle',Life),patch.object(w.lifecycle,'FreshLog'),patch.object(w,'require_welcome'),patch.object(w,'expected_personal',return_value={x['name']:x['sha256']for x in self.rows()}),patch.object(w.persistence,'inspect_saves',side_effect=saves),patch.object(w.persistence,'native_log_snapshot',side_effect=logs),patch.object(w.persistence,'read_json',return_value=metadata),patch.object(w.profile,'validate_process'),patch.object(w.bootstrap,'bounded_json',return_value=({},'a'*64)),patch.object(w.profile,'observe_bootstrap',return_value=proof)as observe,patch.object(w.bridge,'prepare_fixture',return_value={'remoteDirectory':'C:/owned'}):
            w.observe(r,self.d,owner,self.d/'observe')
        self.assertEqual(events,['status','saves','log','saves','status'])
        self.assertEqual(observe.call_args.kwargs['native_log'].encode(),b'\xef\xbb\xbfnative')
        self.assertFalse(json.loads((self.d/'observe/native-log-snapshot.json').read_text())['fullCurrentFileClaimed'])
    def test_wrong_final_native_pid_rejects_before_stage(self):
        with patch.object(w.launch,'observe_welcome',return_value={'welcomeObserved':False}),self.assertRaises(ValueError):
            w.require_welcome({'pid':1},{'ok':True})
    def test_generated_script_has_bounded_identity_and_correct_ps_tokens(self):
        text=w.process_script({'runtimeRoot':'C:/owned'},{'pid':123})
        self.assertIn('Get-Process -Id 123',text);self.assertIn('-Depth 6',text);self.assertIn('-gt 67108864',text)
        self.assertIn('LastWriteTimeUtc.Ticks -ne',text);self.assertNotIn('-Depth6',text)

if __name__=='__main__':unittest.main()

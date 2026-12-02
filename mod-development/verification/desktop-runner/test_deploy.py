"""Real installer with an in-memory SFTP/worker boundary; no Windows calls."""
from datetime import datetime,timezone,timedelta
import hashlib,io,json,errno
from pathlib import Path
import tempfile,unittest
import paramiko
import deploy

NOW=datetime(2026,10,8,4,tzinfo=timezone.utc)
def sha(data):return hashlib.sha256(data).hexdigest()

class RemoteFile:
    def __init__(self,sftp,path):self.sftp=sftp;self.path=path
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def readv(self,chunks):
        self.sftp.batches.append(chunks)
        data=self.sftp.files[self.path]
        return [data[start:start+size] for start,size in chunks]

class SFTP:
    def __init__(self):self.files={};self.batches=[];self.uploads=[];self.swaps=[];self.fail_swap=None;self.corrupt=False
    def stat(self,path):
        if path not in self.files:raise FileNotFoundError(errno.ENOENT,'missing')
        return type('Stat',(),{'st_size':len(self.files[path])})()
    def normalize(self,path):return path
    def open(self,path,mode):return RemoteFile(self,path)
    def putfo(self,file,path,file_size=0,callback=None,confirm=True):
        self.uploads.append((path,file_size,confirm));data=file.read()
        self.files[path]=data+b'x' if self.corrupt else data
        if callback:callback(len(data),len(data))
    def posix_rename(self,source,destination):
        self.swaps.append((source,destination))
        if destination==self.fail_swap:
            # The server may commit the swap before the acknowledgement is lost.
            self.files[destination]=self.files.pop(source)
            raise EOFError('acknowledgement lost')
        self.files[destination]=self.files.pop(source)

class UploadBoundary:
    """Run actual Paramiko putfo, with only its remote file transport replaced."""
    _transfer_with_callback=paramiko.SFTPClient._transfer_with_callback
    putfo=paramiko.SFTPClient.putfo
    def __init__(self):self.data=bytearray();self.pipelined=False;self.closed=False
    def file(self,path,mode):
        assert mode=='wb';return self
    def set_pipelined(self,value):self.pipelined=value
    def write(self,data):
        assert self.pipelined;self.data.extend(data)
    def __enter__(self):return self
    def __exit__(self,*args):self.closed=True
    def stat(self,path):return type('Stat',(),{'st_size':len(self.data)})()

class Runner:
    def __init__(self):self.sftp=SFTP();self.statuses=[];self.calls=0
    def request(self,action,timeout=15):
        assert action=='status';self.calls+=1
        value=self.statuses.pop(0) if self.statuses else []
        return {'ok':True,'editorProcesses':value}

class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.runner=Runner()
        self.rows=[]
        for name,data in [('a.bin',b'A'*(2*1024*1024+7)),('b.ws',b'// \xc5\xbc\n')]:
            source=self.root/name;source.write_bytes(data);rel='workspace/'+name
            self.runner.sftp.files[deploy.CLONE_ROOT+'/'+rel]=b'old '+name.encode()
            self.rows.append({'source':str(source),'path':rel,'sourceSHA256':sha(data),
                             'expectedBeforeSHA256':sha(b'old '+name.encode()),'expectNew':False,'utf8BOM':name.endswith('.ws')})
        self.manifest={'schemaVersion':1,'files':self.rows}
        self.installer=deploy.Installer(self.runner,self.root/'evidence',not_after=NOW+timedelta(hours=1),now=lambda:NOW)
    def tearDown(self):self.tmp.cleanup()
    def receipt(self):return json.loads((self.root/'evidence'/'receipt.json').read_text())
    def test_complete_backup_prefetch_upload_bom_and_exact_readback(self):
        result=self.installer.install(self.manifest)
        self.assertTrue(result['complete']);self.assertEqual(len(self.runner.sftp.swaps),2)
        self.assertTrue(all(len(batch)<=32 for batch in self.runner.sftp.batches))
        self.assertTrue(any(len(batch)==32 for batch in self.runner.sftp.batches))
        self.assertTrue(all(confirm for _,_,confirm in self.runner.sftp.uploads))
        self.assertEqual(self.runner.sftp.files[deploy.CLONE_ROOT+'/workspace/b.ws'],b'\xef\xbb\xbf'+(self.root/'b.ws').read_bytes())
        for row in result['files']:self.assertEqual(sha(Path(row['backup']).read_bytes()),row['beforeSHA256'])
    def test_paramiko_upload_really_enables_pipelining_and_confirms_bytes(self):
        boundary=UploadBoundary();data=b'payload'*20000;progress=[]
        boundary.putfo(io.BytesIO(data),'owned.tmp',file_size=len(data),callback=lambda done,total:progress.append((done,total)),confirm=True)
        self.assertTrue(boundary.pipelined);self.assertTrue(boundary.closed)
        self.assertEqual(bytes(boundary.data),data);self.assertEqual(progress[-1],(len(data),len(data)))
    def test_duplicate_windows_casefold_paths_rejected_and_backups_do_not_collide(self):
        duplicate=dict(self.rows[1],path='WORKSPACE/A.BIN')
        with self.assertRaises(ValueError):deploy.validate_manifest({'schemaVersion':1,'files':[self.rows[0],duplicate]})
        self.rows[1]['path']='other/a.bin'
        self.runner.sftp.files[deploy.CLONE_ROOT+'/other/a.bin']=b'old b.ws'
        result=self.installer.install(self.manifest)
        self.assertNotEqual(result['files'][0]['backup'],result['files'][1]['backup'])
    def test_canonical_windows_drive_prefix_accepted_but_redirected_parent_rejected(self):
        self.runner.sftp.normalize=lambda path:'/'+path
        self.assertTrue(self.installer.install(self.manifest)['complete'])
        other=deploy.Installer(self.runner,self.root/'alias',not_after=NOW+timedelta(hours=1),now=lambda:NOW)
        self.runner.sftp.normalize=lambda path:'C:/personal/project'
        with self.assertRaises(ValueError):other.install(self.manifest)
        self.assertEqual(len(self.runner.sftp.uploads),2)
    def test_wrong_baseline_prevents_all_uploads(self):
        self.rows[1]['expectedBeforeSHA256']='0'*64
        with self.assertRaises(ValueError):self.installer.install(self.manifest)
        self.assertFalse(self.runner.sftp.uploads)
    def test_new_expectation_rejects_existing(self):
        self.rows[0].update(expectNew=True,expectedBeforeSHA256=None)
        with self.assertRaises(ValueError):self.installer.install(self.manifest)
        self.assertFalse(self.runner.sftp.uploads)
    def test_explicit_new_file_success(self):
        self.rows[1].update(expectNew=True,expectedBeforeSHA256=None)
        del self.runner.sftp.files[deploy.CLONE_ROOT+'/workspace/b.ws']
        result=self.installer.install(self.manifest)
        self.assertIsNone(result['files'][1]['backup']);self.assertTrue(result['complete'])
    def test_partial_swap_uncertainty_is_durable_no_rollback_no_replay(self):
        self.runner.sftp.fail_swap=deploy.CLONE_ROOT+'/workspace/b.ws'
        with self.assertRaises(EOFError):self.installer.install(self.manifest)
        receipt=self.receipt();self.assertFalse(receipt['complete'])
        self.assertEqual([r['state'] for r in receipt['files']],['verified','swap_pending'])
        self.assertTrue(receipt['outcomeUncertain']);self.assertEqual(len(self.runner.sftp.swaps),2)
        with self.assertRaises(FileExistsError):self.installer.install(self.manifest)
        self.assertEqual(len(self.runner.sftp.swaps),2)
    def test_unknown_upload_is_recorded_without_swap_or_resubmission(self):
        original=self.runner.sftp.putfo
        def lost_ack(*args,**kwargs):
            original(*args,**kwargs);raise EOFError('upload acknowledgement lost')
        self.runner.sftp.putfo=lost_ack
        with self.assertRaises(EOFError):self.installer.install(self.manifest)
        receipt=self.receipt();self.assertEqual(receipt['files'][0]['state'],'upload_pending')
        self.assertTrue(receipt['outcomeUncertain']);self.assertIn(receipt['files'][0]['temporary'],self.runner.sftp.files)
        self.assertFalse(self.runner.sftp.swaps)
        with self.assertRaises(FileExistsError):self.installer.install(self.manifest)
        self.assertEqual(len(self.runner.sftp.uploads),1)
    def test_corrupt_upload_never_swaps(self):
        self.runner.sftp.corrupt=True
        with self.assertRaises(ValueError):self.installer.install(self.manifest)
        self.assertFalse(self.runner.sftp.swaps)
    def test_editor_running_blocks_and_editor_return_before_swap_blocks(self):
        self.runner.statuses=[[{'pid':12}]]
        with self.assertRaises(RuntimeError):self.installer.install(self.manifest)
        self.assertFalse(self.runner.sftp.uploads)
        other=deploy.Installer(self.runner,self.root/'other',not_after=NOW+timedelta(hours=1),now=lambda:NOW)
        self.runner.statuses=[[],[],[{'pid':12}]]
        with self.assertRaises(RuntimeError):other.install(self.manifest)
        self.assertFalse(self.runner.sftp.swaps)
    def test_scope_sha_boolean_and_utf8_validation_precede_remote_requests(self):
        for change in ({'path':'../native.db'},{'path':'C:/outside'},{'path':'workspace/a.bin:stream'},
                       {'sourceSHA256':'0'*64},{'utf8BOM':1},{'expectNew':True},
                       {'path':'workspace/CON.ws'},{'path':'workspace/a.bin.'}):
            rows=[dict(self.rows[0],**change)]
            with self.assertRaises(ValueError):deploy.validate_manifest({'schemaVersion':1,'files':rows})
        binary=self.root/'invalid.ws';binary.write_bytes(b'\xff')
        with self.assertRaises(ValueError):deploy.validate_manifest({'schemaVersion':1,'files':[dict(self.rows[1],source=str(binary),sourceSHA256=sha(b'\xff'))]})
        self.assertEqual(self.runner.calls,0)
    def test_expired_cutoff_blocks_and_mid_transfer_expiry_prevents_swap(self):
        self.installer.now=lambda:NOW+timedelta(hours=2)
        with self.assertRaises(TimeoutError):self.installer.install(self.manifest)
        self.assertFalse(self.runner.sftp.uploads)
        other=deploy.Installer(self.runner,self.root/'cutoff',not_after=NOW+timedelta(seconds=1),now=lambda:NOW)
        original=self.runner.sftp.putfo
        def expire(*a,**kw):
            original(*a,**kw);other.now=lambda:NOW+timedelta(seconds=2)
        self.runner.sftp.putfo=expire
        with self.assertRaises(TimeoutError):other.install(self.manifest)
        self.assertFalse(self.runner.sftp.swaps)
    def test_all_backups_exist_before_first_upload_and_changed_baseline_not_swapped(self):
        original=self.runner.sftp.putfo
        def inspect(*a,**kw):
            self.assertTrue(all(Path(r['backup']).is_file() for r in self.receipt()['files']))
            original(*a,**kw)
            self.runner.sftp.files[deploy.CLONE_ROOT+'/workspace/a.bin']=b'changed externally'
        self.runner.sftp.putfo=inspect
        with self.assertRaises(ValueError):self.installer.install(self.manifest)
        self.assertFalse(self.runner.sftp.swaps)

    def test_missing_editor_process_evidence_and_permission_denied_fail_closed(self):
        original=self.runner.request
        self.runner.request=lambda *args,**kwargs:{'ok':True}
        with self.assertRaises(RuntimeError):self.installer.install(self.manifest)
        self.assertFalse(self.runner.sftp.uploads)
        self.runner.request=original
        other=deploy.Installer(self.runner,self.root/'denied',not_after=NOW+timedelta(hours=1),now=lambda:NOW)
        self.runner.sftp.stat=lambda path:(_ for _ in ()).throw(PermissionError(errno.EACCES,'denied'))
        with self.assertRaises(PermissionError):other.install(self.manifest)
        self.assertFalse(self.runner.sftp.uploads)

if __name__=='__main__':unittest.main()

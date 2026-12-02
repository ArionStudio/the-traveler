#!/usr/bin/env python3
"""Root-run initial copied Welcome workflow. Import never touches Windows.

observe is read-only remotely. stage-and-load explicitly executes one native
fixture staging attempt and then the existing copied-editor lifecycle loader.
Unknown native execution is not retried; reconcile the known started/receipt
files. No SaveGame, lock release, personal restore, launch or process kill.
"""
import argparse
import base64
from datetime import datetime,timezone
import hashlib
import io
import json
import re
from pathlib import Path
import sys
import stat
import time
import uuid

REPO=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(REPO/'mod-development/verification/desktop-runner'))
import client
import isolated_bootstrap as bootstrap
import isolated_profile as profile
import isolated_launch as launch
import isolated_lifecycle as bridge
import isolated_persistence as persistence
import lifecycle
import save_snapshot

ARCHIVE=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261008')
BASELINE=ARCHIVE/'original-71-saves-manifest.json'
EXTRAS=ARCHIVE/'steam-extra-saves-manifest.json'


def fresh_time():return datetime.now(timezone.utc)
def write_new(path,value):bootstrap.atomic_new(Path(path),value)
def sha_file(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def no_local_symlinks(path):
    path=Path(path)
    if not path.is_absolute():raise ValueError('Absolute immutable snapshot/cache path required')
    for part in (path,*path.parents):
        if part.is_symlink():raise ValueError('Snapshot/cache symlink ancestry rejected')
    return path


def personal_snapshot_expected(path):
    """Validate a complete normal save_snapshot receipt and its real cache bytes.

    The explicit receipt selects the baseline; it never restores files or makes
    a historical snapshot current. Exact live comparisons remain required.
    """
    path=no_local_symlinks(path)
    before=path.stat()
    if not path.is_file() or not 0<before.st_size<=save_snapshot.MAX_MANIFEST_BYTES:
        raise ValueError('Bounded regular personal snapshot receipt required')
    raw=path.read_bytes()
    if len(raw)!=before.st_size:raise ValueError('Personal snapshot receipt changed while reading')
    value=json.loads(raw.decode('utf-8'))
    if (not isinstance(value,dict) or type(value.get('schemaVersion'))is not int or value['schemaVersion']!=1 or
        value.get('source')!=save_snapshot.SOURCE or value.get('complete')is not True or
        value.get('windowsWritesPerformed')is not False or value.get('sourceAtomicityVerified')is not False):
        raise ValueError('Complete read-only personal snapshot schema/source required')
    rows=save_snapshot.validate_files(value)
    total=sum(row['bytes']for row in rows)
    if (type(value.get('fileCount'))is not int or value['fileCount']!=len(rows) or
        type(value.get('totalBytes'))is not int or value['totalBytes']!=total or
        type(value.get('downloadedBytes'))is not int or not 0<=value['downloadedBytes']<=total or
        type(value.get('reusedFiles'))is not int or not 0<=value['reusedFiles']<=len(rows) or
        profile.utc(value.get('createdAtUtc'))>fresh_time()):
        raise ValueError('Personal snapshot complete counts/time disagree')
    for row in rows:
        if type(row.get('mtimeTicks'))is not int:raise ValueError('Snapshot modification identity required')
        cache=row.get('cachePath')
        if not isinstance(cache,str):raise ValueError('Actual snapshot cache path required')
        cache=no_local_symlinks(cache);identity=cache.stat()
        if save_snapshot.file_hash(cache,row['bytes'])!=row['sha256']:
            raise ValueError('Personal snapshot cache bytes changed')
        after=cache.stat()
        if (identity.st_dev,identity.st_ino,identity.st_size,identity.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):
            raise ValueError('Personal snapshot cache changed while verifying')
    after=path.stat()
    if ((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) or
        path.read_bytes()!=raw):raise ValueError('Personal snapshot receipt changed before use')
    return {row['name']:row['sha256']for row in rows},dict(schemaVersion=1,path=str(path),
        sha256=profile.sha(raw),fileCount=len(rows),totalBytes=total,actualCachedBytesVerified=True,
        historicalSnapshot=True,liveComparisonRequired=True,windowsWritesPerformed=False)


def expected_personal(baseline=BASELINE,extras=EXTRAS,*,personal_snapshot=None):
    if personal_snapshot is not None:return personal_snapshot_expected(personal_snapshot)[0]
    rows=json.loads(Path(baseline).read_text())+json.loads(Path(extras).read_text())
    expected={}
    for row in rows:
        name=row.get('Name');h=row.get('SHA256','').lower()
        if not isinstance(name,str)or name.casefold()in {n.casefold()for n in expected}:raise ValueError('Exact unique baseline save names required')
        profile.require_hash(h);expected[name]=h
    if len(rows)!=80 or len(expected)!=80:raise ValueError('Original71 plus recovered/preserved9 exact hashes required')
    return expected


def compare_personal(expected,observation):
    if observation.get('source')!=save_snapshot.SOURCE:raise ValueError('Wrong personal save observation source')
    rows=save_snapshot.validate_files(observation)
    actual={row['name']:row['sha256']for row in rows}
    changed=[name for name,h in expected.items()if actual.get(name)!=h]
    extra=[name for name in actual if name not in expected]
    if changed or extra:raise ValueError('Personal save integrity changed; no staging/loading. Missing/changed='+str(len(changed))+';extras='+str(len(extra)))
    return dict(schemaVersion=1,source=save_snapshot.SOURCE,expectedCount=len(expected),actualCount=len(actual),
                allExpectedUnchanged=True,unexpectedExtras=[],differences=[],actual=actual,
                observedAtUtc=fresh_time().isoformat().replace('+00:00','Z'))


def adopted_manifest(directory,*,with_copy=False):
    directory=Path(directory)
    m,_=bootstrap.bounded_json(directory/'manifest.json')
    m=profile.validated_manifest(m)
    readback,_=bootstrap.bounded_json(directory/'verified-copy.json')
    adopted,_=bootstrap.bounded_json(directory/'adopted.json')
    receipt,h=bootstrap.bounded_json(directory/'copy.receipt.json')
    profile.verify_copy(m,readback)
    if(adopted.get('phase')!='copy_verified'or adopted.get('operationId')!=m['operationId']or
       adopted.get('manifestSHA256')!=profile.fingerprint(m)or adopted.get('nativeReceiptSHA256')!=h or
       receipt.get('operationId')!=m['operationId']or receipt.get('runtimeRoot')!=m['runtimeRoot']or
       receipt.get('complete')is not True or receipt.get('phase')!='completed'):
        raise ValueError('Fully adopted exact native copied runtime provenance required')
    return (m,readback) if with_copy else m


def require_welcome(owner,status):
    if status.get('ok')is not True or not launch.observe_welcome(owner,status)['welcomeObserved']:
        raise ValueError('Fresh same-PID/start enabled copied Welcome required')


def process_script(m,owner):
    # Only validated fixed copied-root paths/PID are interpolated, never shell
    # expressions. The script reads this exact process/executable/log only.
    pid=owner['pid'];path=m['runtimeRoot']+'/bin/editor.log'
    if type(pid)is not int or pid<=0 or "'" in path:raise ValueError('Exact fixed process/log required')
    return r'''$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function CheckAncestry([string]$path){$cursor=[IO.Path]::GetFullPath($path);while($cursor){if([IO.File]::Exists($cursor) -or [IO.Directory]::Exists($cursor)){if(([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint)){throw 'native_reparse_ancestor'}};$cursor=[IO.Path]::GetDirectoryName($cursor)}}
$p=Get-Process -Id %d -ErrorAction Stop
$started=$p.StartTime.ToUniversalTime().ToString('o')
$exe=$p.MainModule.FileName.Replace('\','/')
CheckAncestry $exe
$before=Get-Item -LiteralPath $exe -Force
if($before.Length -gt 1073741824 -or $before.PSIsContainer){throw 'bounded_regular_executable_required'}
$hash=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
$after=Get-Item -LiteralPath $exe -Force
$p.Refresh()
if($p.HasExited -or $p.StartTime.ToUniversalTime().ToString('o') -cne $started -or $p.MainModule.FileName.Replace('\','/') -cne $exe -or $before.Length -ne $after.Length -or $before.LastWriteTimeUtc.Ticks -ne $after.LastWriteTimeUtc.Ticks){throw 'native_process_or_executable_changed'}
$log='%s';CheckAncestry $log
$f=Get-Item -LiteralPath $log -Force
if($f.PSIsContainer -or $f.Length -lt 1 -or $f.Length -gt 67108864){throw 'bounded_regular_native_log_required'}
[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false)
@{process=@{pid=$p.Id;startedUtc=$started;executable=$exe;executableSHA256=$hash};log=@{path=$log;bytes=[long]$f.Length;modifiedUtc=$f.LastWriteTimeUtc.ToString('o')}}|ConvertTo-Json -Depth 6 -Compress
'''%(pid,path)


def observe(runner,copy_directory,owner,directory,*,timeout=600,baseline=BASELINE,extras=EXTRAS,personal_snapshot=None):
    if personal_snapshot is not None:expected,snapshot_baseline=personal_snapshot_expected(personal_snapshot)
    else:expected=expected_personal(baseline,extras);snapshot_baseline=None
    m,copied=adopted_manifest(copy_directory,with_copy=True);bridge._owner_process(m,owner)
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    write_new(directory/'observation-attempt.json',dict(phase='reserved',owner=owner,remoteMutation=False))
    if snapshot_baseline is not None:write_new(directory/'personal-snapshot-baseline.json',snapshot_baseline)
    life=lifecycle.Lifecycle(runner,directory/'read-only',log=lifecycle.FreshLog(runner,path=m['runtimeRoot']+'/bin/editor.log'))
    life.deadline=time.monotonic()+client.positive_seconds(timeout)
    life.session=dict(pid=owner['pid'],startedUtc=owner['startedUtc'],project=lifecycle.PROJECT,fixture=lifecycle.FIXTURE,state='launched')
    require_welcome(owner,life.request('status'))
    initial=compare_personal(expected,persistence.inspect_saves(life,save_snapshot.SOURCE))
    if snapshot_baseline is not None:initial['personalSnapshot']=snapshot_baseline
    write_new(directory/'personal-save-integrity-before.json',initial)
    # Read the entire actual raw snapshot. Growth is retained explicitly; it is
    # never presented as a filtered/current-complete log when bytes appended.
    path=m['runtimeRoot']+'/bin/editor.log'
    raw,snapshot=persistence.native_log_snapshot(life,path)
    text=raw.decode('utf-8') # Preserve UTF8 BOM bytes in the raw proof digest.
    with (directory/'editor.raw.log').open('xb')as file:file.write(raw)
    write_new(directory/'native-log-snapshot.json',snapshot)
    metadata=persistence.read_json(life,process_script(m,owner))
    process=metadata['process'];profile.validate_process(m,process)
    if process['pid']!=owner['pid']or process['startedUtc']!=owner['startedUtc']:raise ValueError('Current native process differs from accepted launch')
    if(metadata['log']['path']!=path or type(metadata['log']['bytes'])is not int or metadata['log']['bytes']<len(raw)):
        raise ValueError('Current native log path/size changed')
    # Re-hash all80 personal files after the potentially slow full log transfer.
    # Never give an old pre-transfer hash map a newly minted proof timestamp.
    integrity=compare_personal(expected,persistence.inspect_saves(life,save_snapshot.SOURCE))
    if snapshot_baseline is not None:integrity['personalSnapshot']=snapshot_baseline
    write_new(directory/'personal-save-integrity.json',integrity)
    # Reading metadata may take seconds. Recheck actual Welcome after all IO,
    # then issue the proof timestamp, leaving the full120-second staging budget.
    require_welcome(owner,life.request('status'))
    now=fresh_time()
    log_observation=dict(pid=process['pid'],startedUtc=process['startedUtc'],path=path,sha256=profile.sha(raw),
                         modifiedUtc=metadata['log']['modifiedUtc'],readAfterLaunch=True)
    # Reuse the exact already-read receipt; verify_copy still rechecks its full
    # contents inside observe_bootstrap, without rereading the large JSON file.
    proof=profile.observe_bootstrap(m,copied,process=process,native_log=text,observed_at=now,welcome_only=True,
        personal_integrity_verified=True,personal_integrity_receipt_sha256=sha_file(directory/'personal-save-integrity.json'),
        log_observation=log_observation)
    write_new(directory/'process-and-log-metadata.json',metadata)
    write_new(directory/'proof.json',proof)
    plan=bridge.prepare_fixture(directory/'fixture',m,owner,proof,exclusive=True,now=now)
    write_new(directory/'fixture-plan.json',plan)
    return m,proof,plan


def remaining(cutoff):
    seconds=(profile.utc(cutoff)-fresh_time()).total_seconds()
    if seconds<=0:raise TimeoutError('Mutation cutoff expired; no replay')
    return seconds


def upload_new(runner,data,record,cutoff):
    """Reserved exact temp path, pipelined upload/readback, never replacing."""
    path=record['destination'];temporary=record['temporary']
    if record['sha256']!=profile.sha(data):raise ValueError('Reserved artifact bytes changed')
    remaining(cutoff)
    runner.sftp.get_channel().settimeout(min(30,remaining(cutoff)))
    for target in (path,temporary):
        try:runner.sftp.stat(target)
        except FileNotFoundError:pass
        except OSError as error:
            if getattr(error,'errno',None)!=2:raise
        else:raise FileExistsError('Remote staging artifact exists; reconcile instead of replacing')
    remaining(cutoff)
    record['phase']='upload_started'
    runner.sftp.putfo(io.BytesIO(data),temporary,file_size=len(data),confirm=False)
    remaining(cutoff)
    readback=io.BytesIO();runner.sftp.get_channel().settimeout(min(30,remaining(cutoff)))
    runner.sftp.getfo(temporary,readback,prefetch=True)
    if readback.getvalue()!=data:raise ValueError('Full native staging artifact readback differs')
    remaining(cutoff)
    runner.sftp.rename(temporary,path);record['phase']='published'


def interactive_stage_scripts(m,spec,plan,native_sha):
    """Fixed one-shot ScheduledTask bridge, not an arbitrary worker command."""
    operation=m['operationId'];attempt=plan.get('attemptId');root=plan['remoteDirectory']
    if (not re.fullmatch('[0-9a-f]{32}',operation) or not isinstance(attempt,str) or
        not re.fullmatch('[0-9a-f]{32}',attempt) or attempt==operation or spec.get('attemptId')!=attempt or
        root!=bootstrap.OPERATIONS+'/'+operation+'/fixture-attempts/'+attempt):
        raise ValueError('Exact versioned fixture attempt directory required')
    profile.require_hash(plan['specSHA256']);profile.require_hash(native_sha)
    deadline=profile.utc(spec['notAfterUtc']).isoformat()
    task='TravelerFixtureStage-'+attempt
    wrapper=r"""$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$root='ROOT';$attempt='ATTEMPT';$deadline=[DateTimeOffset]::Parse('DEADLINE').UtcDateTime
function NewJson([string]$path,$value){$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 8 -Compress));$f=New-Object IO.FileStream($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read);try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true)}finally{$f.Dispose()}}
$receipt=@{schemaVersion=1;attemptId=$attempt;task='TASK';ok=$false;scriptSHA256='NATIVE';specSHA256='SPEC'}
try{
 if([DateTime]::UtcNow -ge $deadline){throw 'interactive_fixture_cutoff_expired'}
 if([Diagnostics.Process]::GetCurrentProcess().SessionId -le 0){throw 'interactive_fixture_session_required'}
 NewJson ($root+'/interactive.started.json') @{attemptId=$attempt;task='TASK';startedUtc=[DateTime]::UtcNow.ToString('o');sessionId=[Diagnostics.Process]::GetCurrentProcess().SessionId}
 if((Get-FileHash -LiteralPath ($root+'/stage-fixture.ps1')).Hash.ToLowerInvariant() -cne 'NATIVE' -or (Get-FileHash -LiteralPath ($root+'/fixture-spec.json')).Hash.ToLowerInvariant() -cne 'SPEC'){throw 'interactive_fixture_hash_mismatch'}
 if([DateTime]::UtcNow -ge $deadline){throw 'interactive_fixture_cutoff_expired'}
 $null=& ($root+'/stage-fixture.ps1') -OperationId 'OPERATION' -AttemptId $attempt -ExpectedSpecSHA256 'SPEC'
 if(!(Test-Path -LiteralPath ($root+'/fixture.receipt.json'))){throw 'native_fixture_receipt_missing'}
 $receipt.ok=$true
}catch{$receipt.error=$_.Exception.Message}
$receipt.finishedUtc=[DateTime]::UtcNow.ToString('o');NewJson ($root+'/interactive.receipt.json') $receipt
"""
    for key,value in {'ROOT':root,'ATTEMPT':attempt,'DEADLINE':deadline,'TASK':task,'NATIVE':native_sha,'SPEC':plan['specSHA256'],'OPERATION':operation}.items():wrapper=wrapper.replace(key,value)
    wrapper_sha=profile.sha(wrapper.encode('utf-8'))
    launch=r"""$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$root='ROOT';$task='TASK';$deadline=[DateTimeOffset]::Parse('DEADLINE').UtcDateTime
if([DateTime]::UtcNow -ge $deadline){throw 'interactive_dispatch_cutoff_expired'}
$worker=Get-ScheduledTask -TaskName 'TravelerPersistentDesktopV1' -ErrorAction Stop
if($worker.State.ToString() -cne 'Running' -or $worker.Principal.LogonType.ToString() -cne 'Interactive' -or $worker.Principal.RunLevel.ToString() -cne 'Limited' -or !$worker.Principal.UserId){throw 'verified_interactive_worker_principal_required'}
if(Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue){throw 'fixture_task_already_reserved'}
if((Get-FileHash -LiteralPath ($root+'/interactive-stage.ps1')).Hash.ToLowerInvariant() -cne 'WRAPPER' -or (Get-FileHash -LiteralPath ($root+'/stage-fixture.ps1')).Hash.ToLowerInvariant() -cne 'NATIVE' -or (Get-FileHash -LiteralPath ($root+'/fixture-spec.json')).Hash.ToLowerInvariant() -cne 'SPEC'){throw 'interactive_dispatch_hash_mismatch'}
$f=New-Object IO.FileStream(($root+'/interactive.dispatch.started.json'),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read);try{$bytes=[Text.Encoding]::UTF8.GetBytes('ATTEMPT');$f.Write($bytes,0,$bytes.Length);$f.Flush($true)}finally{$f.Dispose()}
$a=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoLogo -NoProfile -NonInteractive -STA -WindowStyle Hidden -File "ROOT/interactive-stage.ps1"'
$p=New-ScheduledTaskPrincipal -UserId $worker.Principal.UserId -LogonType Interactive -RunLevel Limited
$s=New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 3) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $task -Action $a -Principal $p -Settings $s -ErrorAction Stop|Out-Null
if([DateTime]::UtcNow -ge $deadline){throw 'interactive_dispatch_cutoff_expired_after_reservation'}
Start-ScheduledTask -TaskName $task -ErrorAction Stop
[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false)
@{task=$task;attemptId='ATTEMPT';submitted=$true}|ConvertTo-Json -Compress
"""
    for key,value in {'ROOT':root,'TASK':task,'DEADLINE':deadline,'WRAPPER':wrapper_sha,'NATIVE':native_sha,'SPEC':plan['specSHA256'],'ATTEMPT':attempt}.items():launch=launch.replace(key,value)
    return wrapper.encode('utf-8'),launch,task


def stage_directory(runner,root,cutoff):
    """Create only the validated attempt folder; an existing attempt is final."""
    parent=root.rsplit('/',1)[0]
    remaining(cutoff);runner.sftp.get_channel().settimeout(min(30,remaining(cutoff)))
    try:attributes=runner.sftp.lstat(parent)
    except FileNotFoundError:
        runner.sftp.mkdir(parent);attributes=runner.sftp.lstat(parent)
    except OSError as error:
        if getattr(error,'errno',None)!=2:raise
        runner.sftp.mkdir(parent);attributes=runner.sftp.lstat(parent)
    if not stat.S_ISDIR(attributes.st_mode)or stat.S_ISLNK(attributes.st_mode):raise ValueError('Exact regular fixture attempts parent required')
    remaining(cutoff);runner.sftp.mkdir(root) # Exclusive folder; never adopt/reuse an uncertain attempt.
    attributes=runner.sftp.lstat(root)
    if not stat.S_ISDIR(attributes.st_mode)or stat.S_ISLNK(attributes.st_mode):raise ValueError('Exact new fixture attempt directory required')


def stage_receipt(runner,path,cutoff):
    remaining(cutoff);runner.sftp.get_channel().settimeout(min(30,remaining(cutoff)))
    try:info=runner.sftp.stat(path)
    except FileNotFoundError:return None
    except OSError as error:
        if getattr(error,'errno',None)==2:return None
        raise
    if not 0<info.st_size<=65536:raise ValueError('Bounded immutable native receipt required')
    out=io.BytesIO();runner.sftp.getfo(path,out,prefetch=True)
    raw=out.getvalue()
    if len(raw)!=info.st_size:raise ValueError('Native receipt changed during read')
    return raw,json.loads(raw.decode('utf-8-sig'))


def run_stage(runner,m,spec,plan,directory,*,not_after):
    directory=Path(directory);root=plan['remoteDirectory']
    native_cutoff=profile.utc(spec['notAfterUtc']);cutoff=profile.utc(not_after)
    if cutoff<native_cutoff:raise ValueError('Operator cutoff must cover the complete native staging deadline')
    cutoff=native_cutoff
    spec_bytes=(directory/'fixture/fixture-spec.json').read_bytes()
    native_bytes=(directory/'fixture/stage-fixture.ps1').read_bytes()
    if profile.sha(spec_bytes)!=plan['specSHA256']:raise ValueError('Pinned exact fixture spec bytes required')
    wrapper,dispatch,task=interactive_stage_scripts(m,spec,plan,profile.sha(native_bytes))
    files=[('fixture-spec.json',spec_bytes),('stage-fixture.ps1',native_bytes),('interactive-stage.ps1',wrapper)]
    intent=dict(phase='reserved',operationId=m['operationId'],attemptId=plan['attemptId'],task=task,
                specSHA256=plan['specSHA256'],scriptSHA256=profile.sha(native_bytes),wrapperSHA256=profile.sha(wrapper),
                nativeStartedPath=root+'/fixture.started.json',nativeReceiptPath=root+'/fixture.receipt.json',
                interactiveStartedPath=root+'/interactive.started.json',interactiveReceiptPath=root+'/interactive.receipt.json',noReplay=True)
    write_new(directory/'stage-dispatch-attempt.json',intent);attempts=[]
    try:
        remaining(cutoff)
        stage_directory(runner,root,cutoff)
        for name,data in files:
            destination=root+'/'+name
            attempt=dict(name=name,destination=destination,temporary=destination+'.'+uuid.uuid4().hex+'.tmp',sha256=profile.sha(data),phase='reserved')
            write_new(directory/('upload-'+name+'-attempt.json'),attempt);attempts.append(attempt)
            upload_new(runner,data,attempt,cutoff);write_new(directory/('upload-'+name+'-result.json'),attempt)
        remaining(cutoff)
        command='powershell.exe -NoLogo -NoProfile -NonInteractive -EncodedCommand '+base64.b64encode(dispatch.encode('utf-16-le')).decode()
        write_new(directory/'native-execute-attempt.json',dict(phase='reserved',task=task,attemptId=plan['attemptId'],commandSHA256=profile.sha(dispatch.encode()),noReplay=True,interactive=True))
        budget=min(30,remaining(cutoff))
        stdin,stdout,stderr=runner.ssh.exec_command(command,timeout=budget);stdin.close()
        try:
            stdout.channel.settimeout(budget);payload=stdout.read(65537)
            stderr.channel.settimeout(min(30,remaining(cutoff)));errors=stderr.read(8193)
            until=time.monotonic()+remaining(cutoff)
            while not stdout.channel.exit_status_ready():
                if time.monotonic()>=until:raise TimeoutError('Interactive dispatch outcome unknown; never resubmit')
                time.sleep(.02)
            code=stdout.channel.recv_exit_status()
        finally:stdout.close();stderr.close()
        write_new(directory/'native-stage-output.json',dict(exitCode=code,stdout=payload[:65536].decode('utf-8','replace'),stderr=errors[:8192].decode('utf-8','replace'),interactive=True,task=task))
        if code!=0 or errors.strip()or len(payload)>65536:raise ValueError('Interactive dispatch rejected/unknown; no retry')
        while True:
            result=stage_receipt(runner,intent['interactiveReceiptPath'],cutoff)
            if result is not None:break
            remaining(cutoff);time.sleep(.05)
        raw,receipt=result
        with (directory/'interactive.receipt.native.json').open('xb')as file:file.write(raw)
        if(receipt.get('attemptId')!=plan['attemptId']or receipt.get('task')!=task or receipt.get('scriptSHA256')!=intent['scriptSHA256']or
           receipt.get('specSHA256')!=plan['specSHA256']or receipt.get('ok')is not True):raise ValueError('Interactive native fixture stage failed or identity mismatch; no retry')
        result=stage_receipt(runner,intent['nativeReceiptPath'],cutoff)
        if result is None:raise ValueError('Native fixture receipt absent after interactive completion')
        raw,receipt=result
        if receipt.get('attemptId')!=plan['attemptId']:raise ValueError('Native fixture receipt attempt mismatch')
        with (directory/'fixture.receipt.native.json').open('xb')as file:file.write(raw)
        return receipt
    except Exception as error:
        write_new(directory/'stage-failed-or-unknown.json',dict(**intent,uploads=attempts,errorType=type(error).__name__,error=str(error)[:2048]))
        raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('observe','stage-and-load'))
    parser.add_argument('--copy-directory',type=Path,required=True)
    parser.add_argument('--owner',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    parser.add_argument('--personal-snapshot',type=Path,help='Explicit complete save_snapshot backup receipt; verifies all real cached bytes and exact current live membership')
    parser.add_argument('--host',default='windows-pc');parser.add_argument('--username',default='user')
    parser.add_argument('--exclusive-desktop',action='store_true');parser.add_argument('--not-after')
    args=parser.parse_args(argv)
    if args.mode=='stage-and-load'and(not args.exclusive_desktop or args.not_after is None):parser.error('Explicit --exclusive-desktop/--not-after required')
    owner,_=bootstrap.bounded_json(args.owner)
    # Reject invalid/partial/cache-changed snapshots before transport opens.
    expected_personal(personal_snapshot=args.personal_snapshot)
    with client.DesktopRunner(args.host,username=args.username)as runner:
        m,proof,plan=observe(runner,args.copy_directory,owner,args.evidence_dir,personal_snapshot=args.personal_snapshot)
        if args.mode=='observe':
            print(json.dumps(dict(phase='observation_ready',proof=args.evidence_dir/'proof.json',stagingDeadline=json.loads((args.evidence_dir/'fixture/fixture-spec.json').read_text())['notAfterUtc'],remoteMutation=False),default=str));return
        cutoff=min(profile.utc(m['notAfterUtc']),profile.utc(args.not_after))
        if fresh_time()>=cutoff:raise ValueError('Current mutation cutoff expired')
        spec,_=bootstrap.bounded_json(args.evidence_dir/'fixture/fixture-spec.json')
        receipt=run_stage(runner,m,spec,plan,args.evidence_dir,not_after=cutoff)
        c=bridge.attach(runner,args.evidence_dir/'lifecycle',m,owner,proof,spec,receipt,exclusive=True)
        c.not_after=min(c.not_after,cutoff);c.persist()
        result=bridge.open_project_and_load(c,timeout=600)
        write_new(args.evidence_dir/'load-result.json',result)
        print(json.dumps(result))


if __name__=='__main__':main()

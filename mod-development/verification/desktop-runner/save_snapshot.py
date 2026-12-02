"""Read-only live-save snapshot into a private Linux content-addressed cache.

Hash Windows files locally on Windows; download only missing content hashes.
No Windows file creation, deletion, restore or GUI/input operation is provided.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import time
import uuid

from lifecycle import LifecycleError,utc_now,utc_text

SOURCE='C:/Users/user/Documents/The Witcher 3/gamesaves'
DEFAULT_CACHE=Path('/mnt/data/user/agent-state/the-traveler/save-cache-v1')
MAX_FILES=512
MAX_FILE_BYTES=128*1024*1024
MAX_TOTAL_BYTES=512*1024*1024
MAX_MANIFEST_BYTES=1024*1024
MAX_DIAGNOSTIC_STDOUT_BYTES=64*1024
MAX_DIAGNOSTIC_STDERR_BYTES=8192
CHUNK_BYTES=256*1024

# Fixed source/caps, no caller-controlled shell interpolation or mutating API.
HASH_SCRIPT=r'''
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$root='C:/Users/user/Documents/The Witcher 3/gamesaves'
$all=@(Get-ChildItem -LiteralPath $root -Force)
if($all.Count -lt 1 -or $all.Count -gt 512){throw 'save_file_count_bound'}
$total=[long]0
foreach($f in $all){
 if($f.PSIsContainer -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'save_non_regular_entry'}
 if($f.Length -lt 0 -or $f.Length -gt 134217728){throw 'save_file_size_bound'}
 $total+=$f.Length
 if($total -gt 536870912){throw 'save_total_size_bound'}
}
$rows=@()
foreach($f in ($all|Sort-Object Name)){
 $before=Get-Item -LiteralPath $f.FullName -Force
 if($before.PSIsContainer -or ($before.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $before.Length -ne $f.Length -or $before.LastWriteTimeUtc.Ticks -ne $f.LastWriteTimeUtc.Ticks){throw 'save_changed_before_hashing'}
 $hash=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
 $after=Get-Item -LiteralPath $f.FullName -Force
 if($before.Length -ne $after.Length -or $before.LastWriteTimeUtc.Ticks -ne $after.LastWriteTimeUtc.Ticks -or $after.PSIsContainer -or ($after.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'save_changed_while_hashing'}
 $rows+=@{name=$f.Name;bytes=[long]$after.Length;mtimeTicks=$after.LastWriteTimeUtc.Ticks;sha256=$hash}
}
$final=@(Get-ChildItem -LiteralPath $root -Force)
if($final.Count -ne $all.Count){throw 'save_membership_changed'}
foreach($f in $final){
 $matched=@($rows|Where-Object {$_.name -ceq $f.Name})
 if($matched.Count -ne 1 -or $f.PSIsContainer -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $matched[0].bytes -ne $f.Length -or $matched[0].mtimeTicks -ne $f.LastWriteTimeUtc.Ticks){throw 'save_membership_changed'}
}
[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false)
@{schemaVersion=1;source=$root;files=$rows}|ConvertTo-Json -Depth 5 -Compress
'''


def validate_files(value):
    rows=value.get('files') if isinstance(value,dict) else None
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_FILES:raise LifecycleError('Save snapshot file-count bound')
    names=set();total=0;result=[]
    for row in rows:
        if not isinstance(row,dict):raise LifecycleError('Malformed save snapshot row')
        name=row.get('name');size=row.get('bytes');digest=row.get('sha256');ticks=row.get('mtimeTicks')
        if (not isinstance(name,str) or not 1<=len(name)<=255 or name in ('.','..') or
            re.search(r'[\\/:\x00-\x1f]',name) or name.casefold() in names or
            type(size) is not int or not 0<=size<=MAX_FILE_BYTES or
            not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest)):
            raise LifecycleError('Invalid save snapshot name/size/hash')
        if ticks is not None and (type(ticks) is not int or ticks<0):raise LifecycleError('Invalid save modification identity')
        names.add(name.casefold());total+=size
        if total>MAX_TOTAL_BYTES:raise LifecycleError('Save snapshot total-size bound')
        result.append({**row,'name':name,'bytes':size,'sha256':digest})
    return sorted(result,key=lambda row:row['name'])


def record_hash_failure(life,data,errors,exit_code,error):
    """Persist observed bytes only; an interrupted read is not complete output."""
    prefix='save-hash-failure-'+uuid.uuid4().hex
    paths={}
    for label,payload,cap in (('stdout',data,MAX_DIAGNOSTIC_STDOUT_BYTES),
                              ('stderr',errors,MAX_DIAGNOSTIC_STDERR_BYTES)):
        path=life.directory/(prefix+'-'+label+'.txt')
        with path.open('xb') as file:
            file.write(payload[:cap]);file.flush();os.fsync(file.fileno())
        paths[label]={'path':str(path),'observedBytes':len(payload),'retainedBytes':min(len(payload),cap),
                      'retainedOutputTruncated':len(payload)>cap}
    receipt={'schemaVersion':1,'source':SOURCE,'createdAtUtc':utc_text(utc_now()),
             'exitCode':exit_code,'errorType':type(error).__name__,'error':str(error)[:2048],
             'collectorSourceSha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'hashScriptUtf8Sha256':hashlib.sha256(HASH_SCRIPT.encode('utf-8')).hexdigest(),
             'output':paths,'completeProcessOutputClaimed':False,'windowsWritesPerformed':False}
    path=life.directory/(prefix+'.json')
    with path.open('x') as file:
        json.dump(receipt,file,indent=2);file.flush();os.fsync(file.fileno())
    sync_directory(life.directory)
    return path


def remote_manifest(life):
    ssh=getattr(life.runner,'ssh',None)
    if ssh is None:raise LifecycleError('Read-only SSH save hashing is unavailable; launch withheld')
    encoded=base64.b64encode(HASH_SCRIPT.encode('utf-16-le')).decode('ascii')
    command='powershell.exe -NoLogo -NoProfile -NonInteractive -EncodedCommand '+encoded
    stdin=stdout=stderr=None;data=b'';errors=b'';exit_code=None
    try:
        stdin,stdout,stderr=ssh.exec_command(command,timeout=min(30,life.remaining()))
        stdin.close()
        stdout.channel.settimeout(min(30,life.remaining()))
        data=stdout.read(MAX_MANIFEST_BYTES+1)
        stdout.channel.settimeout(min(30,life.remaining()))
        errors=stderr.read(8193)
        while not stdout.channel.exit_status_ready():
            time.sleep(min(.05,life.remaining()))
        exit_code=stdout.channel.recv_exit_status()
        life.remaining()
        if exit_code!=0 or errors.strip() or len(data)>MAX_MANIFEST_BYTES:raise LifecycleError('Read-only save hashing failed or exceeded manifest bound')
        value=json.loads(data.decode('utf-8-sig'))
        if not isinstance(value,dict) or type(value.get('schemaVersion')) is not int or value.get('schemaVersion')!=1 or value.get('source')!=SOURCE:raise LifecycleError('Save manifest source/schema mismatch')
        value['files']=validate_files(value)
        if any(type(row.get('mtimeTicks')) is not int for row in value['files']):raise LifecycleError('Save manifest missing modification identity')
        return value
    except Exception as error:
        diagnostic=record_hash_failure(life,data,errors,exit_code,error)
        raise LifecycleError('Read-only save hashing rejected; diagnostic: '+str(diagnostic)) from error
    finally:
        for stream in (stdin,stdout,stderr):
            if stream is not None:stream.close()


def file_hash(path,expected_size):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=expected_size:raise LifecycleError('Cached save is absent/nonregular or has wrong size')
    digest=hashlib.sha256();count=0
    with path.open('rb') as file:
        for chunk in iter(lambda:file.read(CHUNK_BYTES),b''):
            count+=len(chunk)
            if count>expected_size:raise LifecycleError('Cached save changed while verifying')
            digest.update(chunk)
    if count!=expected_size:raise LifecycleError('Cached save shortened while verifying')
    return digest.hexdigest()


def blob_path(cache,digest):return cache/'objects'/digest[:2]/digest

def sync_directory(path):
    handle=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(handle)
    finally:os.close(handle)


def install_blob(temporary,blob,row):
    if file_hash(temporary,row['bytes'])!=row['sha256']:raise LifecycleError('Downloaded save hash mismatch')
    blob.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    try:os.link(temporary,blob) # Never overwrite existing content, including a racing writer.
    except FileExistsError:
        if file_hash(blob,row['bytes'])!=row['sha256']:raise LifecycleError('Existing cached save hash mismatch')
    if file_hash(blob,row['bytes'])!=row['sha256']:raise LifecycleError('Installed save cache verification failed')
    for directory in (blob.parent,blob.parent.parent,blob.parent.parent.parent):sync_directory(directory)


def capture(life):
    manifest_path=life.directory/'save-snapshot-before-launch.json'
    if manifest_path.exists():raise LifecycleError('Prelaunch save snapshot already exists; use a new cold-cycle directory')
    cache=Path(life.save_cache_dir);cache.mkdir(parents=True,exist_ok=True,mode=0o700)
    attempt_path=life.directory/'save-snapshot-attempt.json'
    attempt={'schemaVersion':1,'source':SOURCE,'complete':False,'startedAtUtc':utc_text(utc_now()),'files':[]}
    with attempt_path.open('x') as file:json.dump(attempt,file,indent=2)
    try:
        before=remote_manifest(life);downloaded=0;reused=0;rows=[]
        for row in before['files']:
            life.remaining();blob=blob_path(cache,row['sha256'])
            if blob.exists() or blob.is_symlink():
                if file_hash(blob,row['bytes'])!=row['sha256']:raise LifecycleError('Cached save hash mismatch; launch withheld')
                reused+=1
            else:
                temporary=cache/('.download-'+uuid.uuid4().hex)
                try:
                    source=SOURCE+'/'+row['name'];count=0
                    with temporary.open('xb') as target:
                        with life.remote_io(life.runner.sftp.open,source,'rb') as remote:
                            while True:
                                chunk=life.remote_io(remote.read,CHUNK_BYTES)
                                if not chunk:break
                                count+=len(chunk)
                                if count>row['bytes']:raise LifecycleError('Save grew during download')
                                target.write(chunk)
                        target.flush();os.fsync(target.fileno())
                    if count!=row['bytes']:raise LifecycleError('Save shortened during download')
                    install_blob(temporary,blob,row);downloaded+=count
                finally:temporary.unlink(missing_ok=True) # Owned Linux temporary only.
            rows.append({**row,'cachePath':str(blob.resolve())})
        after=remote_manifest(life)
        if before!=after:raise LifecycleError('Save source changed during snapshot; launch withheld')
        # Recheck every referenced cache blob before the complete manifest exists.
        for row in rows:
            if file_hash(Path(row['cachePath']),row['bytes'])!=row['sha256']:raise LifecycleError('Cached save changed before completion')
        result={'schemaVersion':1,'source':SOURCE,'complete':True,'createdAtUtc':utc_text(utc_now()),
                'files':rows,'fileCount':len(rows),'totalBytes':sum(r['bytes'] for r in rows),
                'downloadedBytes':downloaded,'reusedFiles':reused,'manifestPath':str(manifest_path),
                'windowsWritesPerformed':False,'sourceAtomicityVerified':False}
        with manifest_path.open('x') as file:
            json.dump(result,file,ensure_ascii=False,indent=2);file.flush();os.fsync(file.fileno())
        sync_directory(life.directory);sync_directory(life.directory.parent)
        attempt.update(complete=True,manifestPath=str(manifest_path))
        attempt_path.write_text(json.dumps(attempt,indent=2))
        return result
    except Exception as error:
        attempt['error']=str(error);attempt_path.write_text(json.dumps(attempt,indent=2));raise


def seed(manifest_path,cache_dir=DEFAULT_CACHE):
    """Import an existing owned local backup after verifying every actual file."""
    manifest_path=Path(manifest_path);cache=Path(cache_dir);cache.mkdir(parents=True,exist_ok=True,mode=0o700)
    rows=validate_files(json.loads(manifest_path.read_text()));imported=0
    for row in rows:
        source=manifest_path.parent/row['name'];blob=blob_path(cache,row['sha256'])
        if file_hash(source,row['bytes'])!=row['sha256']:raise LifecycleError('Existing local save backup hash mismatch')
        if blob.exists() or blob.is_symlink():
            if file_hash(blob,row['bytes'])!=row['sha256']:raise LifecycleError('Existing cache hash mismatch')
        else:
            # Copy, never hard-link mutable archive files into immutable cache.
            temporary=cache/('.seed-'+uuid.uuid4().hex)
            try:
                count=0
                with source.open('rb') as origin,temporary.open('xb') as target:
                    for chunk in iter(lambda:origin.read(CHUNK_BYTES),b''):
                        count+=len(chunk)
                        if count>row['bytes']:raise LifecycleError('Local save backup grew while seeding')
                        target.write(chunk)
                    target.flush();os.fsync(target.fileno())
                install_blob(temporary,blob,row);imported+=1
            finally:temporary.unlink(missing_ok=True)
    return {'files':len(rows),'importedFiles':imported,'cacheDir':str(cache),'windowsContacted':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('seed',));parser.add_argument('--manifest',required=True,type=Path)
    parser.add_argument('--cache-dir',type=Path,default=DEFAULT_CACHE)
    args=parser.parse_args();print(json.dumps(seed(args.manifest,args.cache_dir)))


if __name__=='__main__':main()

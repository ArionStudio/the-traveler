#!/usr/bin/env python3
"""Manifest-verified bulk deployment into the isolated verification clone only.

No retry, rollback or resume after an uncertain transfer/swap. Reconcile the
persisted receipt and remote hashes before preparing a new deployment manifest.
Downloads use bounded readv prefetch (Paramiko 2.12); putfo pipelines uploads.
"""
import argparse
from datetime import datetime,timezone
import errno
import hashlib
import io
import json
import os
from pathlib import Path,PureWindowsPath
import re
import uuid

from client import DesktopRunner

CLONE_ROOT='C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation'
MAX_FILE_BYTES=128*1024*1024
MAX_TOTAL_BYTES=512*1024*1024
BLOCK_BYTES=32768
MAX_PREFETCH_REQUESTS=32
SHA=re.compile(r'[0-9a-f]{64}\Z')
RESERVED=re.compile(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?\Z',re.I)


def sha(data):return hashlib.sha256(data).hexdigest()
def utc_now():return datetime.now(timezone.utc)

def parse_cutoff(value):
    try:
        result=datetime.fromisoformat(value.replace('Z','+00:00'))
    except (ValueError,AttributeError) as error:raise ValueError('not-after must be UTC ISO8601') from error
    if result.tzinfo is None or result.utcoffset().total_seconds()!=0:
        raise ValueError('not-after must have an explicit UTC offset')
    return result


def relative_path(value):
    if not isinstance(value,str) or not value or len(value)>512:
        raise ValueError('Destination must be a bounded relative Windows path')
    win=PureWindowsPath(value)
    if win.drive or win.root or win.is_absolute():raise ValueError('Absolute, drive or UNC destination rejected')
    parts=value.replace('\\','/').split('/')
    for part in parts:
        if (not part or part in ('.','..') or part.endswith((' ','.')) or
            any(ord(c)<32 or c in '<>:"|?*' for c in part) or RESERVED.fullmatch(part)):
            raise ValueError('Destination contains traversal, reserved or ambiguous Windows path')
    return '/'.join(parts)


def validate_manifest(manifest):
    if not isinstance(manifest,dict) or type(manifest.get('schemaVersion')) is not int or manifest['schemaVersion']!=1:
        raise ValueError('Expected schemaVersion 1')
    rows=manifest.get('files')
    if not isinstance(rows,list) or not 1<=len(rows)<=32:raise ValueError('Manifest needs 1..32 files')
    prepared=[];seen=set();total=0
    for row in rows:
        if not isinstance(row,dict):raise ValueError('Invalid manifest row')
        rel=relative_path(row.get('path'));key=rel.casefold()
        if key in seen:raise ValueError('Case-insensitive duplicate destination')
        seen.add(key)
        if type(row.get('expectNew')) is not bool or type(row.get('utf8BOM')) is not bool:
            raise ValueError('expectNew and utf8BOM must be explicit Boolean values')
        expected=row.get('expectedBeforeSHA256')
        if 'expectedBeforeSHA256' not in row or (row['expectNew'] and expected is not None) or (not row['expectNew'] and (not isinstance(expected,str) or not SHA.fullmatch(expected))):
            raise ValueError('Require exact before SHA256 or expectNew with explicit null before hash')
        source_hash=row.get('sourceSHA256')
        if not isinstance(source_hash,str) or not SHA.fullmatch(source_hash):raise ValueError('Invalid source SHA256')
        source=row.get('source')
        if not isinstance(source,str) or not source:raise ValueError('Local source path required')
        local=Path(source).expanduser().resolve(strict=True)
        if not local.is_file() or local.stat().st_size>MAX_FILE_BYTES:raise ValueError('Invalid/oversized source file')
        raw=local.read_bytes()
        if sha(raw)!=source_hash:raise ValueError('Local source SHA256 mismatch')
        try:data=raw.decode('utf-8-sig').encode('utf-8-sig') if row['utf8BOM'] else raw
        except UnicodeError as error:raise ValueError('BOM source must be valid UTF-8') from error
        total+=len(data)
        if len(data)>MAX_FILE_BYTES or total>MAX_TOTAL_BYTES:raise ValueError('Payload bound exceeded')
        prepared.append({'source':str(local),'path':rel,'sourceSHA256':source_hash,
                         'expectedBeforeSHA256':expected,'expectNew':row['expectNew'],
                         'utf8BOM':row['utf8BOM'],'installedSHA256':sha(data),'data':data})
    return prepared


def durable_json(path,value):
    temporary=path.with_name(path.name+'.tmp')
    with temporary.open('w',encoding='utf-8') as file:
        json.dump(value,file,indent=2,ensure_ascii=True,allow_nan=False);file.write('\n')
        file.flush();os.fsync(file.fileno())
    os.replace(temporary,path)
    descriptor=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(descriptor)
    finally:os.close(descriptor)


def download(sftp,remote,local,guard):
    """Bounded prefetch, full original-size read plus size-drift detection."""
    guard();size=sftp.stat(remote).st_size
    if type(size) is not int or not 0<=size<=MAX_FILE_BYTES:raise ValueError('Remote size bound exceeded')
    digest=hashlib.sha256()
    with sftp.open(remote,'rb') as source,Path(local).open('wb') as target:
        offset=0
        while offset<size:
            guard()
            chunks=[(position,min(BLOCK_BYTES,size-position))
                    for position in range(offset,min(size,offset+BLOCK_BYTES*MAX_PREFETCH_REQUESTS),BLOCK_BYTES)]
            blocks=iter(source.readv(chunks))
            for position,length in chunks:
                guard();block=next(blocks)
                if len(block)!=length:raise ValueError('Remote short read')
                target.write(block);digest.update(block)
            try:next(blocks)
            except StopIteration:pass
            else:raise ValueError('Remote readv returned extra blocks')
            offset=chunks[-1][0]+chunks[-1][1]
        target.flush();os.fsync(target.fileno())
    guard()
    if sftp.stat(remote).st_size!=size:raise ValueError('Remote size changed during read')
    return digest.hexdigest(),size


def byte_equal(local,data):
    with Path(local).open('rb') as file:
        for start in range(0,len(data),1024*1024):
            if file.read(min(1024*1024,len(data)-start))!=data[start:start+1024*1024]:return False
        return file.read(1)==b''


class Installer:
    def __init__(self,runner,evidence_dir,*,not_after,now=utc_now):
        if not isinstance(not_after,datetime) or not_after.tzinfo is None or not_after.utcoffset().total_seconds()!=0:
            raise ValueError('Explicit UTC not-after deadline required')
        self.runner=runner;self.evidence=Path(evidence_dir);self.not_after=not_after;self.now=now
        self.receipt=None

    def guard(self):
        remaining=(self.not_after-self.now()).total_seconds()
        if remaining<=0:raise TimeoutError('Deployment authorization cutoff reached; no further writes')
        sftp=self.runner.sftp
        if hasattr(sftp,'get_channel'):sftp.get_channel().settimeout(min(15,remaining))
        return remaining

    def editor_absent(self):
        remaining=self.guard()
        status=self.runner.request('status',timeout=min(15,remaining))
        self.guard()
        if status.get('ok') is not True or not isinstance(status.get('editorProcesses'),list):
            raise RuntimeError('Cannot verify editor process absence')
        if status['editorProcesses']:raise RuntimeError('REDkit must be closed before deployment')

    def persist(self):durable_json(self.evidence/'receipt.json',self.receipt)

    def check_parent(self,destination):
        self.guard();parent=destination.rsplit('/',1)[0]
        actual=self.runner.sftp.normalize(parent).replace('\\','/').rstrip('/')
        # Windows OpenSSH can express the same drive path as /C:/... .
        if re.match(r'^/[A-Za-z]:/',actual):actual=actual[1:]
        if actual.casefold()!=parent.casefold():raise ValueError('Remote parent alias/symlink escapes locked destination')

    def baseline(self,row,index,label):
        destination=row['destination'];self.check_parent(destination)
        if row['expectNew']:
            self.guard()
            try:self.runner.sftp.stat(destination)
            except OSError as error:
                if error.errno==errno.ENOENT:return None,None
                raise
            raise ValueError('Expected new destination already exists')
        local=self.evidence/f'{index:02d}-{sha(row["path"].encode())[:16]}.{label}'
        try:hash_value,size=download(self.runner.sftp,destination,local,self.guard)
        except OSError as error:
            if error.errno!=errno.ENOENT:raise
            raise ValueError('Expected existing baseline is missing') from error
        if hash_value!=row['beforeSHA256']:raise ValueError('Remote baseline SHA256 mismatch')
        return str(local),size

    def install(self,manifest):
        prepared=validate_manifest(manifest);self.guard()
        # Directory reservation prevents another invocation replaying an uncertain attempt.
        self.evidence.mkdir(parents=True,exist_ok=False)
        deployment=uuid.uuid4().hex
        self.receipt={'schemaVersion':1,'id':deployment,'scope':'verification-clone-only',
                      'cloneRoot':CLONE_ROOT,'notAfterUtc':self.not_after.isoformat(),
                      'startedUtc':self.now().isoformat(),'phase':'preflight','complete':False,
                      'outcomeUncertain':False,'editorAbsentVerified':False,'files':[]}
        payloads=[]
        for row in prepared:
            destination=CLONE_ROOT+'/'+row['path'];data=row['data']
            entry={k:v for k,v in row.items() if k!='data'}
            entry.update(destination=destination,beforeSHA256=row['expectedBeforeSHA256'],
                         temporary=destination+'.traveler-deploy-'+deployment+'.tmp',
                         backup=None,state='pending',payloadBytes=len(data))
            self.receipt['files'].append(entry);payloads.append(data)
        self.persist()
        try:
            self.editor_absent();self.receipt['editorAbsentVerified']=True
            for index,row in enumerate(self.receipt['files']):
                backup,size=self.baseline(row,index,'before')
                row.update(backup=backup,beforeBytes=size,state='backed_up');self.persist()
            # Every original byte is backed up before the first remote upload.
            self.receipt['phase']='installing';self.persist()
            for index,(row,data) in enumerate(zip(self.receipt['files'],payloads)):
                self.editor_absent();self.check_parent(row['destination'])
                row['state']='upload_pending';self.persist()
                self.guard()
                self.runner.sftp.putfo(io.BytesIO(data),row['temporary'],file_size=len(data),
                                      callback=lambda *_:self.guard(),confirm=True)
                row['state']='uploaded';self.persist()
                staged=self.evidence/f'{index:02d}.staged-readback'
                staged_hash,_=download(self.runner.sftp,row['temporary'],staged,self.guard)
                if staged_hash!=row['installedSHA256'] or not byte_equal(staged,data):
                    raise ValueError('Staged payload byte verification failed')
                row['state']='stage_verified';self.persist()
                self.editor_absent()
                # Reject external changes since initial all-files preflight.
                self.baseline(row,index,'before-swap-check')
                self.check_parent(row['destination']);self.guard()
                row['state']='swap_pending';self.persist()
                self.guard();self.runner.sftp.posix_rename(row['temporary'],row['destination'])
                row['state']='swapped';self.persist()
                installed=self.evidence/f'{index:02d}.installed-readback'
                final_hash,_=download(self.runner.sftp,row['destination'],installed,self.guard)
                if final_hash!=row['installedSHA256'] or not byte_equal(installed,data):
                    raise ValueError('Installed payload byte verification failed')
                row['state']='verified';self.persist()
            self.receipt.update(phase='complete',complete=True,finishedUtc=self.now().isoformat());self.persist()
            return self.receipt
        except Exception as error:
            self.receipt.update(errorType=type(error).__name__,error=str(error)[:500],failedUtc=self.now().isoformat())
            self.receipt['outcomeUncertain']=any(r['state'] in ('upload_pending','swap_pending','swapped') for r in self.receipt['files'])
            self.persist();raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',required=True);parser.add_argument('--evidence-dir',required=True)
    parser.add_argument('--not-after',required=True,type=parse_cutoff)
    parser.add_argument('--host',default='windows-pc');parser.add_argument('--username',default='user')
    args=parser.parse_args(argv)
    if args.not_after<=utc_now():parser.error('Authorization cutoff expired')
    manifest=json.loads(Path(args.manifest).read_text(encoding='utf-8'))
    validate_manifest(manifest) # Reject source/schema errors before connecting.
    with DesktopRunner(args.host,username=args.username) as runner:
        receipt=Installer(runner,args.evidence_dir,not_after=args.not_after).install(manifest)
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()

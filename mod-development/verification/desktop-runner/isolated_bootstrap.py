#!/usr/bin/env python3
"""Prepare/adopt one-shot full-runtime isolation copies; never run Windows here.

The generated native executor performs the actual guarded copy when explicitly
started by the operator. It copies no personal profile, creates no hardlinks,
launches no editor/game, and leaves partial/uncertain attempts unreplayable.
Welcome-only launch stays gated by isolated_profile and the worker allowlist.
"""
import argparse
import base64
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import re

import isolated_profile as profile

MAX_RUNTIME_BYTES = 160*1024**3
MAX_FILE_BYTES = 128*1024**3
MAX_JSON_BYTES = profile.MAX_MANIFEST_BYTES
OPERATIONS = profile.BASE+'/isolation-operations'

_copy_source = (Path(__file__).parent/'isolated_copy_native.cs').read_text()
NATIVE_LIBRARY = _copy_source.replace('public static class TravelerIsolatedCopy', (Path(__file__).parent/'isolated_copy_filesystem.cs').read_text()+'\npublic static class TravelerIsolatedCopy',1)
NATIVE_COMPILE = "Add-Type -AssemblyName System.Web.Extensions\nAdd-Type -TypeDefinition @'\n"+NATIVE_LIBRARY+"\n'@ -ReferencedAssemblies @([System.Web.Script.Serialization.JavaScriptSerializer].Assembly.Location,'System.dll','System.Core.dll')\n"
NATIVE_COPY = r'''param([Parameter(Mandatory=$true)][string]$OperationId,[Parameter(Mandatory=$true)][string]$ExpectedSpecSHA256)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Set-StrictMode -Version Latest
if ($OperationId -cnotmatch '^[0-9a-f]{32}$') {throw 'Invalid operation ID'}
if ($ExpectedSpecSHA256 -cnotmatch '^[0-9a-f]{64}$') {throw 'Pinned spec SHA256 required'}
''' + NATIVE_COMPILE + r'''
$ownedBase='C:/WitcherMod/verification/desktop-runner-v1'
$official='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit'
$operationRoot=$ownedBase+'/isolation-operations/'+$OperationId
$runtime=$ownedBase+'/runtime/'+$OperationId
$specPath=$operationRoot+'/spec.json';$startedPath=$operationRoot+'/copy.started.json';$receiptPath=$operationRoot+'/copy.receipt.json'
$reservedByThis=$false
[TravelerIsolatedCopy]::NoReparse($operationRoot)
if (-not [IO.Directory]::Exists($operationRoot)) {throw 'Prepared operation directory required'}
if ([IO.File]::Exists($startedPath) -or [IO.File]::Exists($receiptPath)) {throw 'Operation already attempted; no replay'}
try {
 [TravelerIsolatedCopy]::NoReparse($PSCommandPath)
 if ((Get-Item -LiteralPath $PSCommandPath).Length -gt 65536) {throw 'Bounded executor source required'}
 $executorBytes=[IO.File]::ReadAllBytes($PSCommandPath)
 if ($executorBytes.Length -gt 65536) {throw 'Executor changed beyond bound'}
 $executorHash=[TravelerIsolatedCopy]::HashBytes($executorBytes)
 $started=[DateTimeOffset]::UtcNow.ToString('o')
 $reserved=[IO.File]::Open($startedPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 $reservedByThis=$true
 try {$bytes=[Text.Encoding]::UTF8.GetBytes((@{schemaVersion=1;operationId=$OperationId;pid=$PID;startedUtc=$started;executorSHA256=$executorHash;phase='copy_started';runtimeRoot=$runtime}|ConvertTo-Json -Compress));$reserved.Write($bytes,0,$bytes.Length);$reserved.Flush($true)} finally {$reserved.Dispose()}
 [TravelerIsolatedCopy]::NoReparse($specPath)
 if ((Get-Item -LiteralPath $specPath).Length -gt 65536) {throw 'Bounded prepared spec required'}
 $specBytes=[IO.File]::ReadAllBytes($specPath)
 if ($specBytes.Length -gt 65536) {throw 'Prepared spec changed beyond bound'}
 $specHash=[TravelerIsolatedCopy]::HashBytes($specBytes)
 if ($specHash -cne $ExpectedSpecSHA256) {throw 'Prepared spec SHA256 mismatch'}
 $spec=[Text.Encoding]::UTF8.GetString($specBytes)|ConvertFrom-Json
 if ($spec.schemaVersion -ne 1 -or $spec.operationId -cne $OperationId -or $spec.sourceRoot -cne $official -or $spec.runtimeRoot -cne $runtime -or $executorHash -cne $spec.executorSHA256) {throw 'Spec ownership/executor mismatch'}
 if ($spec.notAfterUtc -isnot [string] -or $spec.notAfterUtc -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$') {throw 'Explicit UTC copy cutoff required'}
 $deadline=[DateTimeOffset]::Parse($spec.notAfterUtc,[Globalization.CultureInfo]::InvariantCulture)
 [TravelerIsolatedCopy]::Deadline($deadline)
 if (@(Get-Process -Name editor -ErrorAction SilentlyContinue).Count -ne 0) {throw 'Editor must be absent before source capture'}
 $documents=[Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments).Replace('\','/').TrimEnd('/')
 if ([IO.Path]::GetFileName($documents) -ine 'Documents') {throw 'Observed Documents known folder required'}
 $fixture=[IO.Path]::GetFullPath([string]$spec.fixturePath).Replace('\','/')
 if (-not $fixture.StartsWith($ownedBase+'/baseline/',[StringComparison]::OrdinalIgnoreCase) -or -not $fixture.EndsWith('.sav',[StringComparison]::OrdinalIgnoreCase)) {throw 'Only owned baseline fixture permitted'}
 if (($spec.fixtureBytes -isnot [int] -and $spec.fixtureBytes -isnot [long]) -or $spec.fixtureBytes -le 0 -or $spec.fixtureBytes -gt 134217728 -or $spec.fixtureSHA256 -cnotmatch '^[0-9a-f]{64}$') {throw 'Invalid fixture observation'}
 $reuseRoot=$null;$reuseHash=$null;$reuseCount=0
 if($null -ne $spec.PSObject.Properties['reuse']) {
  $reuse=$spec.reuse;$oldId=[string]$reuse.operationId
  if($oldId -cnotmatch '^[0-9a-f]{32}$' -or $oldId -ceq $OperationId -or $reuse.failedReceiptSHA256 -cnotmatch '^[0-9a-f]{64}$' -or $reuse.filesCopied -isnot [int] -or $reuse.filesCopied -le 0 -or $reuse.filesCopied -gt 300000){throw 'Invalid explicit failed-copy reuse'}
  $oldOperation=$ownedBase+'/isolation-operations/'+$oldId;$oldReceipt=$oldOperation+'/copy.receipt.json'
  [TravelerIsolatedCopy]::NoReparse($oldReceipt)
  if((Get-Item -LiteralPath $oldReceipt).Length -gt 65536){throw 'Bounded old failure receipt required'}
  $oldBytes=[IO.File]::ReadAllBytes($oldReceipt)
  if([TravelerIsolatedCopy]::HashBytes($oldBytes) -cne $reuse.failedReceiptSHA256){throw 'Failed-copy receipt changed'}
  $failed=[Text.Encoding]::UTF8.GetString($oldBytes)|ConvertFrom-Json
  if($failed.operationId -cne $oldId -or $failed.phase -cne 'failed' -or $failed.complete -isnot [bool] -or $failed.complete -ne $false -or $failed.failedStage -cne 'copying' -or $failed.filesCopied -ne $reuse.filesCopied -or $failed.editorLaunched -ne $false -or $failed.fixtureCopied -ne $false -or $failed.personalProfileCopied -ne $false -or $failed.pid -isnot [int] -or $failed.pid -le 0){throw 'Unambiguous failed copy required'}
  if(Get-Process -Id $failed.pid -ErrorAction SilentlyContinue){throw 'Previous copy PID still exists'}
  $oldProfile=$documents+'/TheTraveler-Verification-'+$oldId
  [TravelerIsolatedCopy]::NoReparse($oldProfile)
  if(Test-Path -LiteralPath $oldProfile){throw 'Old copy profile must never have launched'}
  $newProfile=$documents+'/TheTraveler-Verification-'+$OperationId
  [TravelerIsolatedCopy]::NoReparse($newProfile)
  if(Test-Path -LiteralPath $newProfile){throw 'New copy profile must be absent'}
  $reuseRoot=$ownedBase+'/runtime/'+$oldId;$reuseHash=[string]$reuse.failedReceiptSHA256;$reuseCount=[int]$reuse.filesCopied
  [TravelerIsolatedCopy]::NoReparse($reuseRoot)
  $retirement=$oldOperation+'/reuse.retired.json';[TravelerIsolatedCopy]::NoReparse($retirement)
  [TravelerIsolatedCopy]::Deadline($deadline)
  $retired=[Text.Encoding]::UTF8.GetBytes((@{oldOperationId=$oldId;newOperationId=$OperationId;reuseReceiptHash=$reuseHash;reuseExpectedFiles=$reuseCount;createdUtc=[DateTimeOffset]::UtcNow.ToString('o')}|ConvertTo-Json -Compress))
  $claim=[IO.File]::Open($retirement,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  try{$claim.Write($retired,0,$retired.Length);$claim.Flush($true)}finally{$claim.Dispose()}
 }
 # All file/hash/JSON loops execute once inside CLR, with one reused 1 MiB buffer.
 $receipt=[TravelerIsolatedCopy]::Copy($official,$runtime,$operationRoot,$OperationId,('TheTraveler-Verification-'+$OperationId),$documents,$fixture,[string]$spec.fixtureSHA256,[long]$spec.fixtureBytes,$specHash,$executorHash,$PID,$started,$deadline,$reuseRoot,$reuseHash,$reuseCount)
 $receipt|ConvertTo-Json -Depth 3 -Compress
} catch {
 if ($reservedByThis -and -not [IO.File]::Exists($receiptPath)) {
  $errorReceipt=@{schemaVersion=1;operationId=$OperationId;pid=$PID;phase='failed';failedStage='validation';complete=$false;filesCopied=0;observedUtc=[DateTimeOffset]::UtcNow.ToString('o');error=$_.Exception.Message;editorLaunched=$false;fixtureCopied=$false;personalProfileCopied=$false}
  [TravelerIsolatedCopy]::WriteEvidence($receiptPath,$errorReceipt,[DateTimeOffset]::MinValue,$false)
 }
 throw
}
'''


def native_hash_smoke_script():
    """Compile exact native engine and test its hash, using memory only."""
    return "$ErrorActionPreference='Stop'\n"+NATIVE_COMPILE+r'''
$buffer=New-Object byte[] 1048576
$bytes=[Text.Encoding]::UTF8.GetBytes('owned hash fixture')
$stream=New-Object IO.MemoryStream(,$bytes)
try {$hash=[TravelerIsolatedCopy]::HashStream($stream,$buffer,[DateTimeOffset]::UtcNow.AddSeconds(30));if($hash -cne [TravelerIsolatedCopy]::HashBytes($bytes)){throw 'Native memory hash mismatch'}}finally{$stream.Dispose()}
$stream=New-Object IO.MemoryStream(,$bytes);$rejected=$false
try {[TravelerIsolatedCopy]::HashStream($stream,$buffer,[DateTimeOffset]::UtcNow.AddSeconds(-1))|Out-Null}catch{$rejected=$true}finally{$stream.Dispose()}
if(!$rejected){throw 'Expired native hash was admitted'}
@{nativeCompilerPassed=$true;nativeHashPassed=$true;expiredHashRejected=$true;editorLaunched=$false;inputInjected=$false}|ConvertTo-Json -Compress
'''


def native_copy_smoke_script():
    """Exact 1,002-file CLR executor and repeated atomic evidence in a NEW owned tree.

    Explicit native execution required. Retains fixture and output, launches
    nothing, touches no personal profile, cannot be adopted as official runtime.
    """
    return "param([Parameter(Mandatory=$true)][string]$OperationId)\n$ErrorActionPreference='Stop'\nif($OperationId -cnotmatch '^[0-9a-f]{32}$'){throw 'Unique fixture operation required'}\n"+NATIVE_COMPILE+"[TravelerIsolatedCopy]::Smoke('C:/WitcherMod/verification/desktop-runner-v1/isolation-fixtures/'+$OperationId)\n"


def now_utc():return datetime.now(timezone.utc)


def atomic_new(path,value):
    data=json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2).encode()
    with Path(path).open('xb') as stream:
        stream.write(data);stream.flush();os.fsync(stream.fileno())
    fd=os.open(Path(path).parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def bounded_json(path):
    path=Path(path)
    if path.is_symlink() or path.stat().st_size>MAX_JSON_BYTES:raise ValueError('Bounded regular JSON artifact required')
    data=path.read_bytes()
    if len(data)>MAX_JSON_BYTES:raise ValueError('JSON artifact exceeds bound')
    return json.loads(data),profile.sha(data)


def prepare_copy(directory,*,operation_id,fixture_path,fixture_sha256,fixture_bytes,not_after,now=None,reuse_failed_directory=None):
    if not profile.OPERATION.fullmatch(operation_id):raise ValueError('Unique operation ID required')
    deadline=profile.utc(not_after);now=profile.utc(now or now_utc())
    if not now<deadline or (deadline-now).total_seconds()>24*3600:raise ValueError('Fresh bounded copy deadline required')
    fixture_path=profile.absolute(fixture_path)
    if not fixture_path.casefold().startswith((profile.BASE+'/baseline/').casefold()) or not fixture_path.lower().endswith('.sav'):raise ValueError('Owned baseline SAV only')
    profile.require_hash(fixture_sha256)
    if type(fixture_bytes) is not int or not 0<fixture_bytes<=128*1024*1024:raise ValueError('Bounded selected fixture required')
    reuse=None
    if reuse_failed_directory is not None:
        old=Path(reuse_failed_directory)
        failed,failed_hash=bounded_json(old/'copy.receipt.json')
        prior_spec,prior_hash=bounded_json(old/'spec.json');prior_plan,_=bounded_json(old/'prepared.json')
        old_id=prior_spec.get('operationId')
        if (not isinstance(old_id,str) or not profile.OPERATION.fullmatch(old_id) or old_id==operation_id or
            prior_plan.get('operationId')!=old_id or prior_plan.get('specSHA256')!=prior_hash or
            prior_spec.get('runtimeRoot')!=profile.BASE+'/runtime/'+old_id or prior_spec.get('sourceRoot')!=profile.OFFICIAL_ROOT or
            failed.get('operationId')!=old_id or failed.get('phase')!='failed' or failed.get('complete') is not False or failed.get('failedStage')!='copying' or
            type(failed.get('filesCopied')) is not int or not 0<failed['filesCopied']<=profile.MAX_INVENTORY_FILES or
            type(failed.get('pid')) is not int or failed['pid']<=0 or
            any(failed.get(k) is not False for k in ('editorLaunched','fixtureCopied','personalProfileCopied'))):
            raise ValueError('Pinned unlaunched failed native copy required for reuse')
        reuse=dict(operationId=old_id,failedReceiptSHA256=failed_hash,filesCopied=failed['filesCopied'])
    directory=Path(directory)
    if directory.exists() or directory.is_symlink():raise ValueError('Fresh local operation directory required; no replay')
    directory.mkdir(parents=True)
    script=NATIVE_COPY.encode();script_hash=profile.sha(script)
    spec=dict(schemaVersion=1,operationId=operation_id,sourceRoot=profile.OFFICIAL_ROOT,
        runtimeRoot=profile.BASE+'/runtime/'+operation_id,executorSHA256=script_hash,
        fixturePath=fixture_path,fixtureSHA256=fixture_sha256,fixtureBytes=fixture_bytes,
        notAfterUtc=deadline.isoformat().replace('+00:00','Z'))
    if reuse is not None:spec['reuse']=reuse
    atomic_new(directory/'spec.json',spec)
    with (directory/'copy-runtime.ps1').open('xb') as stream:stream.write(script);stream.flush();os.fsync(stream.fileno())
    spec_hash=profile.sha((directory/'spec.json').read_bytes())
    plan=dict(schemaVersion=1,operationId=operation_id,phase='prepared',executorSHA256=script_hash,
        specSHA256=spec_hash,remoteOperationRoot=OPERATIONS+'/'+operation_id,remoteScript=OPERATIONS+'/'+operation_id+'/copy-runtime.ps1',
        launchArguments=['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',OPERATIONS+'/'+operation_id+'/copy-runtime.ps1','-OperationId',operation_id,'-ExpectedSpecSHA256',spec_hash],
        expectedArtifacts=['copy.started.json','copy.progress.json','copy.receipt.json','runtime-inventory.json','runtime-readback.json'],
        fullCopyRequired=True,partialCopyLaunchAuthorized=False,editorLaunched=False,
        gameplayAuthorized=False,saveTrialAuthorized=False,personalProfileCopied=False,fixtureCopied=False,
        sourceAtomicityVerified=False,notAfterUtc=spec['notAfterUtc'])
    atomic_new(directory/'prepared.json',plan)
    return plan


def restore_transport_artifacts(directory):
    """One-shot bounded gzip restore; preserve raw hashes and failed partial files."""
    directory=Path(directory)
    receipt,_=bounded_json(directory/'copy.receipt.json')
    if receipt.get('complete') is not True or receipt.get('phase')!='completed':
        raise ValueError('Complete native copy receipt required before unpacking')
    jobs=[]
    for name,raw_key,gzip_key in [('runtime-inventory.json','inventorySHA256','inventoryGzipSHA256'),('runtime-readback.json','readbackSHA256','readbackGzipSHA256')]:
        raw=directory/name;compressed=directory/(name+'.gz')
        profile.require_hash(receipt.get(raw_key));profile.require_hash(receipt.get(gzip_key))
        if raw.exists() or raw.is_symlink():raise ValueError('Raw artifact already exists; no automatic overwrite')
        if compressed.is_symlink() or compressed.stat().st_size>MAX_JSON_BYTES:raise ValueError('Bounded regular compressed artifact required')
        digest=hashlib.sha256();compressed_size=0
        with compressed.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b''):
                compressed_size+=len(chunk)
                if compressed_size>MAX_JSON_BYTES:raise ValueError('Compressed artifact changed beyond bound')
                digest.update(chunk)
        if digest.hexdigest()!=receipt[gzip_key]:raise ValueError('Compressed evidence bytes changed')
        jobs.append((raw,compressed,receipt[raw_key]))
    results=[]
    for raw,compressed,expected in jobs:
        digest=hashlib.sha256();total=0
        with gzip.open(compressed,'rb') as incoming,raw.open('xb') as outgoing:
            while True:
                chunk=incoming.read(1024*1024)
                if not chunk:break
                total+=len(chunk)
                if total>MAX_JSON_BYTES:raise ValueError('Decompressed artifact exceeds bound; partial retained')
                outgoing.write(chunk);digest.update(chunk)
            outgoing.flush();os.fsync(outgoing.fileno())
        if digest.hexdigest()!=expected:raise ValueError('Raw evidence bytes changed; partial retained')
        results.append(dict(path=raw.name,bytes=total,sha256=expected))
    return dict(rawArtifacts=results,rawHashesVerified=True,nativeFreshnessVerified=False,launchAuthorized=False)


def adopt_copy(directory,*,now=None):
    """Validate downloaded native artifacts; never infer success from exit/PID."""
    directory=Path(directory);now=profile.utc(now or now_utc())
    spec,spec_hash=bounded_json(directory/'spec.json');prepared,_=bounded_json(directory/'prepared.json')
    receipt,_=bounded_json(directory/'copy.receipt.json')
    if receipt.get('complete') is not True or receipt.get('phase')!='completed':
        raise ValueError('Native copy incomplete: '+str(receipt.get('failedStage',receipt.get('phase','unknown')))[:80]+' '+str(receipt.get('error',''))[:240])
    inventory,inventory_hash=bounded_json(directory/'runtime-inventory.json')
    readback,readback_hash=bounded_json(directory/'runtime-readback.json')
    op=spec['operationId'];runtime=profile.BASE+'/runtime/'+op
    if not isinstance(op,str) or not profile.OPERATION.fullmatch(op) or prepared.get('operationId')!=op or prepared.get('specSHA256')!=spec_hash or prepared.get('phase')!='prepared' or prepared.get('remoteOperationRoot')!=OPERATIONS+'/'+op:
        raise ValueError('Prepared operation/spec binding mismatch')
    if not now<profile.utc(spec['notAfterUtc']):raise ValueError('Copy operation expired')
    if receipt.get('schemaVersion')!=1 or receipt.get('operationId')!=op or receipt.get('runtimeRoot')!=runtime or receipt.get('phase')!='completed' or receipt.get('complete') is not True:raise ValueError('Complete exact native copy receipt required')
    if type(receipt.get('pid')) is not int or receipt['pid']<=0:raise ValueError('Native executor PID required')
    started=profile.utc(receipt.get('startedUtc'));completed=profile.utc(receipt.get('completedUtc'))
    if not started<=completed<=now or (now-completed).total_seconds()>profile.PROOF_MAX_AGE_SECONDS:raise ValueError('Fresh native copy completion required')
    if receipt.get('specSHA256')!=spec_hash:raise ValueError('Native prepared spec bytes changed')
    if receipt.get('executorSHA256')!=profile.sha(NATIVE_COPY.encode()) or spec.get('executorSHA256')!=receipt['executorSHA256'] or prepared.get('executorSHA256')!=receipt['executorSHA256']:raise ValueError('Executor source binding mismatch')
    if receipt.get('inventorySHA256')!=inventory_hash or receipt.get('readbackSHA256')!=readback_hash:raise ValueError('Native evidence bytes changed')
    if any(receipt.get(k) is not False for k in ('editorLaunched','fixtureCopied','personalProfileCopied','sourceAtomicityVerified')):raise ValueError('Unexpected native copy scope')
    if inventory.get('schemaVersion')!=1 or inventory.get('operationId')!=op or inventory.get('sourceRoot')!=profile.OFFICIAL_ROOT or inventory.get('inventoryComplete') is not True or inventory.get('sourceAfterVerified') is not True:raise ValueError('Complete reverified official inventory required')
    if readback.get('operationId')!=op or readback.get('schemaVersion')!=1 or readback.get('fixtureCopied') is not False or readback.get('personalProfileCopied') is not False:raise ValueError('Native readback scope mismatch')
    rows=inventory.get('files')
    if not isinstance(rows,list) or not 1<=len(rows)<=profile.MAX_INVENTORY_FILES:raise ValueError('Inventory count bound exceeded')
    total=0
    for row in rows:
        size=row.get('bytes') if isinstance(row,dict) else None
        if type(size) is not int or not 0<=size<=MAX_FILE_BYTES:raise ValueError('File byte bound exceeded')
        total+=size
        if total>MAX_RUNTIME_BYTES:raise ValueError('Runtime byte bound exceeded')
    if receipt.get('filesCopied')!=len(rows) or receipt.get('sourceBytes')!=total:raise ValueError('Native copy counts disagree')
    reuse=spec.get('reuse')
    if reuse is not None:
        if (receipt.get('reuseRoot')!=profile.BASE+'/runtime/'+reuse['operationId'] or
            receipt.get('reuseReceiptHash')!=reuse['failedReceiptSHA256'] or receipt.get('reuseExpectedFiles')!=reuse['filesCopied'] or
            type(receipt.get('filesReused')) is not int or not 0<=receipt['filesReused']<=min(reuse['filesCopied'],len(rows)) or
            type(receipt.get('filesCopiedFresh')) is not int or receipt['filesCopiedFresh']<0 or receipt['filesReused']>len(rows) or receipt['filesCopiedFresh']+receipt['filesReused']!=len(rows) or
            type(receipt.get('reusedBytes')) is not int or not 0<=receipt['reusedBytes']<=total):
            raise ValueError('Retired partial reuse provenance/counts disagree')
    elif receipt.get('reuseRoot') is not None or receipt.get('filesReused',0)!=0:
        raise ValueError('Undeclared partial reuse')
    try:gameconf=base64.b64decode(inventory['gameconfBase64'],validate=True)
    except (ValueError,KeyError) as error:raise ValueError('Exact source gameconf required') from error
    manifest=profile.make_manifest(operation_id=op,inventory=rows,inventory_complete=True,gameconf=gameconf,
        documents_root=inventory['documentsRoot'],fixture_path=spec['fixturePath'],fixture_sha256=spec['fixtureSHA256'],
        fixture_bytes=spec['fixtureBytes'],not_after=spec['notAfterUtc'])
    bound=dict(readback,manifestSHA256=profile.fingerprint(manifest))
    profile.verify_copy(manifest,bound)
    result=dict(schemaVersion=1,operationId=op,phase='copy_verified',manifestSHA256=profile.fingerprint(manifest),
        nativeReceiptSHA256=profile.sha((directory/'copy.receipt.json').read_bytes()),sourceInventorySHA256=inventory_hash,
        copyReadbackSHA256=readback_hash,filesVerified=len(rows),sourceBytesVerified=total,
        welcomeLaunchAvailable=True,nativeEditorBootstrapVerified=False,gameplayAuthorized=False,saveTrialAuthorized=False,
        fixtureCopied=False,personalProfileCopied=False,sourceAtomicityVerified=False)
    atomic_new(directory/'manifest.json',manifest);atomic_new(directory/'verified-copy.json',bound);atomic_new(directory/'adopted.json',result)
    return result


def welcome_plan(directory,*,editor_present,exclusive,now=None):
    manifest,_=bounded_json(Path(directory)/'manifest.json');readback,_=bounded_json(Path(directory)/'verified-copy.json')
    plan=profile.bootstrap_plan(manifest,readback,editor_present=editor_present,exclusive=exclusive,now=now or now_utc())
    return dict(plan,workerAllowlistRequired=True,fixtureCopied=False,personalProfileCopied=False)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    make=sub.add_parser('prepare');make.add_argument('--directory',type=Path,required=True);make.add_argument('--operation',required=True)
    make.add_argument('--fixture-path',required=True);make.add_argument('--fixture-sha256',required=True);make.add_argument('--fixture-bytes',type=int,required=True);make.add_argument('--not-after',required=True)
    make.add_argument('--reuse-failed-directory',type=Path)
    adopt=sub.add_parser('adopt');adopt.add_argument('--directory',type=Path,required=True)
    unpack=sub.add_parser('unpack');unpack.add_argument('--directory',type=Path,required=True)
    args=parser.parse_args(argv)
    if args.action=='prepare':result=prepare_copy(args.directory,operation_id=args.operation,fixture_path=args.fixture_path,fixture_sha256=args.fixture_sha256,fixture_bytes=args.fixture_bytes,not_after=args.not_after,reuse_failed_directory=args.reuse_failed_directory)
    elif args.action=='unpack':result=restore_transport_artifacts(args.directory)
    else:result=adopt_copy(args.directory)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()

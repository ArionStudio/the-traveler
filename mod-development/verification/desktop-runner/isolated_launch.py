#!/usr/bin/env python3
"""One-shot Welcome-only copied editor launch, after full copy adoption.

No project/save loading or focus acquisition. Actual native profile paths must
still pass isolated_profile.observe_bootstrap before any game test. The worker
checks native receipt bytes and critical executable/config bytes at launch;
this is not an atomic rehash of every runtime dependency.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import isolated_bootstrap as bootstrap
import isolated_profile as profile
from client import DesktopRunner, RequestTimeout, SubmissionUncertain, validate_id


def now_utc():return datetime.now(timezone.utc)


def build_request(directory, *, editor_present, exclusive, now=None):
    directory=Path(directory);now=profile.utc(now or now_utc())
    manifest,_=bootstrap.bounded_json(directory/'manifest.json')
    readback,_=bootstrap.bounded_json(directory/'verified-copy.json')
    adopted,_=bootstrap.bounded_json(directory/'adopted.json')
    receipt,receipt_hash=bootstrap.bounded_json(directory/'copy.receipt.json')
    spec,spec_hash=bootstrap.bounded_json(directory/'spec.json')
    inventory,inventory_hash=bootstrap.bounded_json(directory/'runtime-inventory.json')
    native_readback,native_readback_hash=bootstrap.bounded_json(directory/'runtime-readback.json')
    plan=profile.bootstrap_plan(manifest,readback,editor_present=editor_present,exclusive=exclusive,now=now)
    expected={'operationId':manifest['operationId'],'phase':'copy_verified',
              'manifestSHA256':profile.fingerprint(manifest),'nativeReceiptSHA256':receipt_hash,
              'sourceInventorySHA256':inventory_hash,'copyReadbackSHA256':native_readback_hash,
              'filesVerified':len(manifest['files']),
              'sourceBytesVerified':sum(row['sourceBytes']for row in manifest['files']),
              'nativeEditorBootstrapVerified':False,'gameplayAuthorized':False,'saveTrialAuthorized':False}
    if any(adopted.get(k)!=v or type(adopted.get(k)) is not type(v) for k,v in expected.items()):
        raise ValueError('Exact fully adopted native copy required')
    if (receipt.get('specSHA256')!=spec_hash or receipt.get('inventorySHA256')!=inventory_hash or
        receipt.get('readbackSHA256')!=native_readback_hash or receipt.get('complete') is not True or
        receipt.get('phase')!='completed' or receipt.get('operationId')!=manifest['operationId'] or
        spec.get('operationId')!=manifest['operationId'] or spec.get('notAfterUtc')!=manifest['notAfterUtc'] or
        spec.get('runtimeRoot')!=manifest['runtimeRoot'] or receipt.get('runtimeRoot')!=manifest['runtimeRoot']):
        raise ValueError('Native copy evidence binding changed')
    # Raw native receipt rows must still match the adopted manifest, not merely
    # a caller-supplied compact count. The local adoption proof is not OS trust.
    profile.verify_copy(manifest,{**native_readback,'manifestSHA256':profile.fingerprint(manifest)})
    if inventory.get('sourceAfterVerified') is not True or inventory.get('inventoryComplete') is not True:
        raise ValueError('Native full source recheck required')
    if readback!=dict(native_readback,manifestSHA256=profile.fingerprint(manifest)):
        raise ValueError('Adopted readback differs from native bytes')
    rows={row['path'].casefold():row for row in manifest['files']}
    exe=rows['bin/x64_redkit/editor.exe'];config=rows['bin/gameconf.cfg']
    return dict(operationId=manifest['operationId'],exclusiveDesktop=True,
        notAfterUtc=plan['notAfterUtc'],manifestSHA256=profile.fingerprint(manifest),
        copyReceiptSHA256=receipt_hash,specSHA256=spec_hash,
        sourceInventorySHA256=inventory_hash,copyReadbackSHA256=native_readback_hash,
        executableSHA256=exe['destinationSHA256'],executableBytes=exe['destinationBytes'],
        gameconfSHA256=config['destinationSHA256'],gameconfBytes=config['destinationBytes'],
        filesVerified=len(manifest['files']),profileRoot=manifest['profileRoot'])


def accept_launch(request, response):
    runtime=profile.BASE+'/runtime/'+request['operationId']
    if (response.get('ok') is not True or response.get('operationId')!=request['operationId'] or
        type(response.get('launchedPid')) is not int or response['launchedPid']<=0 or
        response.get('executable')!=runtime+'/bin/x64_RedKit/editor.exe' or
        response.get('welcomeOnly') is not True or response.get('launchReservationCreated') is not True or
        response.get('gameplayAuthorized') is not False or response.get('saveTrialAuthorized') is not False):
        raise ValueError('Exact copied-editor Welcome launch receipt required; reconcile without replay')
    profile.utc(response.get('startedUtc'));validate_id(response.get('id'))
    return dict(schemaVersion=1,phase='launched_welcome_pending',operationId=request['operationId'],
        requestId=response['id'],pid=response['launchedPid'],startedUtc=response['startedUtc'],
        executable=response['executable'],executableSHA256=request['executableSHA256'],
        manifestSHA256=request['manifestSHA256'],welcomeObserved=False,nativePathsVerified=False,
        gameplayAuthorized=False,saveTrialAuthorized=False)


def observe_welcome(owner, status):
    processes=status.get('editorProcesses');windows=status.get('windows')
    if not isinstance(processes,list) or not isinstance(windows,list):raise ValueError('Fresh worker status required')
    matches=[row for row in processes if row.get('pid')==owner['pid'] and row.get('startedUtc')==owner['startedUtc']]
    welcome=[row for row in windows if row.get('pid')==owner['pid'] and row.get('startedUtc')==owner['startedUtc'] and
             row.get('title')=='Welcome' and row.get('enabled') is True and row.get('minimized') is False and
             type(row.get('hwnd')) is int and row['hwnd']>0]
    return {**owner,'welcomeObserved':len(processes)==1 and len(matches)==1 and len(welcome)==1,
            'welcomeWindow':welcome[0] if len(welcome)==1 else None,
            'nativePathsVerified':False,'gameplayAuthorized':False,'saveTrialAuthorized':False}


class IsolatedWelcome:
    def __init__(self, runner, directory, evidence_dir):
        self.runner=runner;self.directory=Path(directory);self.evidence=Path(evidence_dir)

    def launch(self, *, exclusive, now=None, timeout=60):
        request=build_request(self.directory,editor_present=False,exclusive=exclusive,now=now)
        self.evidence.mkdir(parents=True,exist_ok=True)
        bootstrap.atomic_new(self.evidence/'launch-attempt.json',dict(schemaVersion=1,phase='reserved',request=request))
        try:
            response=self.runner.request('launchIsolated',timeout=timeout,**request)
            bootstrap.atomic_new(self.evidence/'launch-response.json',response)
            accepted=accept_launch(request,response)
            bootstrap.atomic_new(self.evidence/'launched.json',accepted)
            return accepted
        except (RequestTimeout,SubmissionUncertain) as error:
            bootstrap.atomic_new(self.evidence/'launch-unknown.json',dict(phase='unknown',requestId=error.request_id,noReplay=True))
            raise

    def recover(self, request_id):
        attempt,_=bootstrap.bounded_json(self.evidence/'launch-attempt.json')
        unknown,_=bootstrap.bounded_json(self.evidence/'launch-unknown.json')
        if unknown.get('requestId')!=validate_id(request_id):raise ValueError('Recover only the original uncertain launch ID')
        response=self.runner.result(request_id)
        if response is None:return dict(phase='unknown',requestId=request_id,noReplay=True)
        if response.get('id')!=request_id:raise ValueError('Recovered result ID changed')
        accepted=accept_launch(attempt['request'],response)
        bootstrap.atomic_new(self.evidence/'launch-recovered.json',accepted)
        return accepted


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['launch','recover','status'])
    parser.add_argument('--copy-directory',type=Path,required=True);parser.add_argument('--evidence-dir',type=Path,required=True)
    parser.add_argument('--host',required=True);parser.add_argument('--username');parser.add_argument('--exclusive-desktop',action='store_true')
    parser.add_argument('--request-id')
    args=parser.parse_args(argv)
    if args.action=='launch' and not args.exclusive_desktop:parser.error('Launch requires --exclusive-desktop')
    with DesktopRunner(args.host,username=args.username) as runner:
        controller=IsolatedWelcome(runner,args.copy_directory,args.evidence_dir)
        if args.action=='launch':result=controller.launch(exclusive=True)
        elif args.action=='recover':result=controller.recover(args.request_id)
        else:
            path=args.evidence_dir/'launched.json'
            if not path.exists():path=args.evidence_dir/'launch-recovered.json'
            owner,_=bootstrap.bounded_json(path);result=observe_welcome(owner,runner.request('status'))
        print(json.dumps(result,indent=2))


if __name__=='__main__':main()

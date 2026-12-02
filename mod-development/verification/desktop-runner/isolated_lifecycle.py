#!/usr/bin/env python3
"""Attach a proven copied editor to the existing verification-clone loader.

Native fixture preparation is a separate, explicit one-shot operation. Python
consumes its exact receipt; it does not claim to verify Windows ancestry itself.
Initial profile proof permits gameplay with protections held, never a save trial.
"""
import argparse
from datetime import datetime, timezone, timedelta
import json
import re
from pathlib import Path, PureWindowsPath
import uuid

import isolated_bootstrap as bootstrap
import isolated_launch as launch
import isolated_profile as profile
from lifecycle import Lifecycle, LifecycleError, FreshLog, PROJECT, FIXTURE, PROJECT_DIALOG, one_control, owned_main
from client import DesktopRunner, positive_seconds

HERE=Path(__file__).parent
_fixture_source=(HERE/'isolated_fixture_native.cs').read_text()
NATIVE_LIBRARY=_fixture_source.replace('public static class TravelerFixtureStage',
    (HERE/'isolated_copy_filesystem.cs').read_text()+'\npublic static class TravelerFixtureStage',1)
NATIVE_STAGE="""param([Parameter(Mandatory=$true)][string]$OperationId,[Parameter(Mandatory=$true)][string]$AttemptId,[Parameter(Mandatory=$true)][string]$ExpectedSpecSHA256)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if ($OperationId -cnotmatch '^[0-9a-f]{32}$' -or $AttemptId -cnotmatch '^[0-9a-f]{32}$' -or $AttemptId -ceq $OperationId -or $ExpectedSpecSHA256 -cnotmatch '^[0-9a-f]{64}$') {throw 'Pinned distinct operation/attempt/spec required'}
Add-Type -AssemblyName System.Web.Extensions
Add-Type -TypeDefinition @'
"""+NATIVE_LIBRARY+"""
'@ -ReferencedAssemblies @([System.Web.Script.Serialization.JavaScriptSerializer].Assembly.Location,'System.dll','System.Core.dll')
# The pinned prepared spec binds this exact generated executor source.
[TravelerFixtureStage]::NoReparse($PSCommandPath)
if ((Get-Item -LiteralPath $PSCommandPath).Length -gt 65536) {throw 'Bounded fixture executor required'}
$sourceBytes=[IO.File]::ReadAllBytes($PSCommandPath)
if ($sourceBytes.Length -gt 65536) {throw 'Bounded fixture executor required'}
$ownHash=[TravelerFixtureStage]::HashBytes($sourceBytes)
$specPath='C:/WitcherMod/verification/desktop-runner-v1/isolation-operations/'+$OperationId+'/fixture-attempts/'+$AttemptId+'/fixture-spec.json'
[TravelerFixtureStage]::NoReparse($PSCommandPath)
[TravelerFixtureStage]::NoReparse($specPath)
if ((Get-Item -LiteralPath $specPath).Length -gt 65536) {throw 'Bounded fixture spec required'}
$specBytes=[IO.File]::ReadAllBytes($specPath)
if ($specBytes.Length -gt 65536 -or [TravelerFixtureStage]::HashBytes($specBytes) -cne $ExpectedSpecSHA256) {throw 'Pinned fixture spec changed'}
$spec=[Text.Encoding]::UTF8.GetString($specBytes)|ConvertFrom-Json
if ($spec.executorSHA256 -cne $ownHash) {throw 'Fixture executor source changed'}
[TravelerFixtureStage]::Stage($OperationId,$AttemptId,$ExpectedSpecSHA256)
"""


def utc_now():return datetime.now(timezone.utc)
def fingerprint(value):return profile.sha(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
def executor_sha():return profile.sha(NATIVE_STAGE.encode())
def fixture_destination(manifest):return manifest['saveRoot']+'/'+PureWindowsPath(manifest['fixturePath']).name


def _owner_process(m,owner):
    m=profile.validated_manifest(m)
    profile.validate_manifest(m)
    expected={'schemaVersion':1,'phase':'launched_welcome_pending','operationId':m['operationId'],
              'manifestSHA256':profile.fingerprint(m),'executable':m['executable'],
              'gameplayAuthorized':False,'saveTrialAuthorized':False}
    if not isinstance(owner,dict) or any(owner.get(k)!=v or type(owner.get(k)) is not type(v) for k,v in expected.items()):
        raise ValueError('Exact accepted isolated Welcome launch required')
    launch.validate_id(owner.get('requestId'))
    process={k:owner.get(k) for k in ('pid','startedUtc','executable','executableSHA256')}
    profile.validate_process(m,process)
    if m['project']!=PROJECT or m['fixturePath']!=FIXTURE:
        raise ValueError('Existing loader supports only its explicit verification project and baseline fixture')
    return process


def fixture_attempt_id(m,attempt_id):
    if not isinstance(attempt_id,str) or not profile.OPERATION.fullmatch(attempt_id) or attempt_id==m['operationId']:
        raise ValueError('Distinct bounded lowercase fixture attempt ID required')
    return attempt_id


def fixture_spec(m,owner,proof,*,exclusive,now=None,attempt_id=None):
    m=profile.validated_manifest(m)
    if exclusive is not True:raise ValueError('Explicit exclusive desktop lease required')
    now=profile.utc(now or utc_now());process=_owner_process(m,owner)
    profile.authorize_play(m,proof,process=process,now=now)
    # Preparation cannot run after the underlying native path proof expires.
    cutoff=min(profile.utc(m['notAfterUtc']),profile.utc(proof['observedAtUtc'])+timedelta(seconds=profile.PROOF_MAX_AGE_SECONDS))
    attempt_id=fixture_attempt_id(m,uuid.uuid4().hex if attempt_id is None else attempt_id)
    return dict(schemaVersion=2,operationId=m['operationId'],attemptId=attempt_id,manifestSHA256=profile.fingerprint(m),
        proofSHA256=fingerprint(proof),process=process,executorSHA256=executor_sha(),exclusiveDesktop=True,
        documentsRoot=m['documentsRoot'],profileRoot=m['profileRoot'],saveRoot=m['saveRoot'],source=m['fixturePath'],
        destination=fixture_destination(m),sourceSHA256=m['fixtureSHA256'],bytes=m['fixtureBytes'],
        notAfterUtc=cutoff.isoformat().replace('+00:00','Z'))


def prepare_fixture(directory,m,owner,proof,*,exclusive,now=None,attempt_id=None):
    spec=fixture_spec(m,owner,proof,exclusive=exclusive,now=now,attempt_id=attempt_id)
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    bootstrap.atomic_new(directory/'fixture-spec.json',spec)
    with (directory/'stage-fixture.ps1').open('xb') as output:output.write(NATIVE_STAGE.encode())
    return dict(specSHA256=fingerprint_bytes(directory/'fixture-spec.json'),executorSHA256=executor_sha(),
        attemptId=spec['attemptId'],remoteDirectory=bootstrap.OPERATIONS+'/'+m['operationId']+'/fixture-attempts/'+spec['attemptId'],nativeExecutionVerified=False,
        command=['powershell.exe','-NoProfile','-File','stage-fixture.ps1','-OperationId',m['operationId'],
                 '-AttemptId',spec['attemptId'],'-ExpectedSpecSHA256',fingerprint_bytes(directory/'fixture-spec.json')])


def fingerprint_bytes(path):return profile.sha(Path(path).read_bytes())


def validate_fixture(m,owner,proof,spec,receipt,*,now=None):
    m=profile.validated_manifest(m)
    if not isinstance(spec,dict):raise ValueError('Versioned exact fixture attempt spec required')
    attempt_id=fixture_attempt_id(m,spec.get('attemptId'))
    now=profile.utc(now or utc_now());expected_spec=fixture_spec(m,owner,proof,exclusive=True,now=now,attempt_id=attempt_id)
    if spec!=expected_spec:raise ValueError('Fixture preparation spec differs from current isolated proof')
    # atomic_new uses sorted indented JSON bytes; accept only that exact prepared
    # byte fingerprint, never a semantically equal reformatted remote spec.
    expected={'schemaVersion':2,'phase':'fixture_verified','complete':True,'operationId':m['operationId'],'attemptId':attempt_id,
        'specSHA256':spec_bytes_sha(spec),'executorSHA256':executor_sha(),
        'manifestSHA256':profile.fingerprint(m),'proofSHA256':fingerprint(proof),'process':_owner_process(m,owner),
        'source':m['fixturePath'],'destination':fixture_destination(m),'sourceSHA256':m['fixtureSHA256'],
        'destinationSHA256':m['fixtureSHA256'],'bytes':m['fixtureBytes'],
        'sourceAncestorsVerified':True,'destinationAncestorsVerified':True,'destinationCreatedNew':True,
        'welcomeBeforeAndAfter':True,'executableVerified':True,'gameSaveInvoked':False,'personalProfileCopied':False}
    if not isinstance(receipt,dict) or any(receipt.get(k)!=v or type(receipt.get(k)) is not type(v) for k,v in expected.items()):
        raise ValueError('Complete exact native fixture receipt required; partial writes are not replayable')
    completed=profile.utc(receipt.get('completedUtc'))
    if not profile.utc(proof['observedAtUtc'])<=completed<=now or completed>=profile.utc(spec['notAfterUtc']):
        raise ValueError('Fixture receipt time not bound to fresh preparation')
    return receipt


def spec_bytes_sha(spec):
    return profile.sha(json.dumps(spec,sort_keys=True,indent=2,ensure_ascii=False).encode())


def attach(runner,evidence_dir,m,owner,proof,spec,receipt,*,exclusive,now=None,lifecycle_factory=Lifecycle):
    m=profile.validated_manifest(m)
    supplied_now=now
    now=profile.utc(now or utc_now())
    if exclusive is not True:raise ValueError('Explicit exclusive desktop lease required')
    validate_fixture(m,owner,proof,spec,receipt,now=now)
    status=runner.request('status',timeout=15)
    if status.get('ok') is not True or not launch.observe_welcome(owner,status)['welcomeObserved']:
        raise ValueError('Fresh exact copied-editor Welcome required before attachment')
    # Slow status/transport does not extend the proof's authorization window.
    profile.authorize_play(m,proof,process=_owner_process(m,owner),now=now if supplied_now is not None else utc_now())
    directory=Path(evidence_dir);directory.mkdir(parents=True,exist_ok=True)
    if (directory/'session.json').exists():raise FileExistsError('Existing lifecycle session must be reconciled, never reseeded')
    binding=dict(schemaVersion=1,owner=owner,manifestSHA256=profile.fingerprint(m),proofSHA256=fingerprint(proof),
                 fixtureReceiptSHA256=fingerprint(receipt),createdUtc=now.isoformat().replace('+00:00','Z'),
                 specSHA256=spec_bytes_sha(spec),saveTrialAuthorized=False,requireProtectionHeld=True)
    bootstrap.atomic_new(directory/'isolated-attachment.json',binding)
    c=lifecycle_factory(runner,directory,exclusive_desktop=True,
                        log=FreshLog(runner,path=m['runtimeRoot']+'/bin/editor.log'),not_after=m['notAfterUtc'])
    c.session=dict(pid=owner['pid'],startedUtc=owner['startedUtc'],project=PROJECT,fixture=FIXTURE,state='launched',
        isolatedOperationId=m['operationId'],isolatedExecutable=m['executable'],
        isolatedExecutableSHA256=owner['executableSHA256'],isolatedManifestSHA256=profile.fingerprint(m),
        isolatedProofSHA256=fingerprint(proof),isolatedFixtureReceiptSHA256=fingerprint(receipt),
        isolatedSaveRoot=m['saveRoot'],isolatedSaveTrialAuthorized=False,isolatedRequireProtectionHeld=True)
    c.persist();return c


def _before_fixture_load(c, callback):
    if callback is None:
        if c.session.get('beforeFixtureLoadRequired'):
            raise LifecycleError('Previously required before-fixture verification callback must be supplied')
        return
    if not callable(callback):raise TypeError('before_fixture_load must be callable')
    c.session['beforeFixtureLoadRequired']=True
    c.persist()
    callback(c)


def open_project_and_load(c,*,timeout=600,before_fixture_load=None):
    if not c.exclusive or not c.session or c.session.get('state')!='launched' or not c.session.get('isolatedOperationId'):
        raise LifecycleError('Fresh attached isolated Welcome session required')
    c._loading_deadlines(timeout)
    bootstrap.atomic_new(c.directory/'isolated-project-attempt.json',dict(phase='reserved',pid=c.session['pid'],startedUtc=c.session['startedUtc']))
    status=c.observe();window=owned_main(status['windows'],c.session,allow_welcome=True)
    if not window or window.get('title')!='Welcome':raise LifecycleError('Owned Welcome no longer available; no replacement input')
    window=c._acquire_startup_focus(window)
    return _open_from_confirmed_welcome(c,window,before_fixture_load)


def _open_from_confirmed_welcome(c,window,before_fixture_load,*,before_browse=None,browse_cutoff=None):
    controls=c.inspect(window)
    picker=one_control(controls,lambda row:row.get('name')=='m_filePickerOpenProject','Existing-project Browse')
    if before_browse is not None:before_browse()
    bootstrap.atomic_new(c.directory/'isolated-project-browse-attempt.json',dict(phase='reserved',pid=c.session['pid'],startedUtc=c.session['startedUtc'],hwnd=window['hwnd']))
    prior_cutoff=c.not_after
    if browse_cutoff is not None:c.not_after=min(prior_cutoff,browse_cutoff)
    try:
        c.click_control(window,picker)
    finally:
        c.not_after=prior_cutoff
    c.open_file(c.file_dialog(PROJECT_DIALOG),PROJECT)
    main=c.wait(lambda status:owned_main(status['windows'],c.session))
    c.session['state']='project_open';c.persist()
    main=c._project_transition_focus(main)
    _before_fixture_load(c,before_fixture_load)
    return c._load_fixture(main,'isolated-start-complete')


def _confirmed_startup_focus_rejection(c,accepted_focus=None):
    from lifecycle import READ_ONLY_ACTIONS
    from client import validate_id
    expected=dict(phase='reserved',pid=c.session['pid'],startedUtc=c.session['startedUtc'])
    original,_=bootstrap.bounded_json(c.directory/'isolated-project-attempt.json')
    if fingerprint(original)!=fingerprint(expected) or c.session.get('startupFocusAttempted')is not True:
        raise LifecycleError('Exact original reserved project and attempted startup focus required')
    if (c.directory/'isolated-project-browse-attempt.json').exists():
        raise LifecycleError('Browse already reserved; unknown or delivered input cannot replay')
    files=list(c.directory.glob('*.json'))
    if len(files)>256:raise LifecycleError('Bounded startup evidence required')
    failed=[]
    for path in files:
        match=re.fullmatch(r'[0-9]+-[0-9]{4}-([A-Za-z-]+)\.json',path.name)
        if not match:continue
        kind=match.group(1)
        if kind in READ_ONLY_ACTIONS:continue
        if kind!='focus':raise LifecycleError('Mutation or unknown outcome exists; no Welcome input replay')
        receipt,_=bootstrap.bounded_json(path)
        if accepted_focus is not None and receipt.get('id')==accepted_focus.get('id'):
            if fingerprint(receipt)!=fingerprint(accepted_focus) or receipt.get('ok')is not True:
                raise LifecycleError('New focus receipt changed during reconciliation')
            continue
        if receipt.get('ok')is not False or receipt.get('error')!='Target did not become foreground':
            raise LifecycleError('Explicit definitive startup focus rejection required')
        validate_id(receipt.get('id'));failed.append((path.name,fingerprint(receipt)))
    if not failed:raise LifecycleError('Definitive pre-Browse focus rejection required')
    failed.sort()
    return dict(projectAttemptSHA256=fingerprint(original),focusFailures=[dict(file=name,sha256=sha)for name,sha in failed])


def resume_confirmed_welcome(c,*,focus_authorized,authorization_at,timeout=600,before_fixture_load=None,attempt_focus=True):
    """Resume a known pre-Browse failure with one newly authorized focus attempt.

    A new Go permits one focus request if required, never a same-attempt refocus.
    Existing reservations/flags stay intact; unknown input or Browse blocks reuse.
    """
    from lifecycle import same_process
    if not c.exclusive or focus_authorized is not True or not c.session or c.session.get('state')!='launched' or not c.session.get('isolatedOperationId'):
        raise LifecycleError('Explicit renewed focus consent for exact attached Welcome required')
    def authorized():
        now=profile.utc(utc_now())
        if not 0<=(now-profile.utc(authorization_at)).total_seconds()<=30:
            raise LifecycleError('Fresh explicit Welcome focus authorization required')
        if c.not_after is None or now>=c.not_after:raise LifecycleError('Desktop authorization expired')
    authorized()
    original_session=fingerprint(c.session)
    evidence=_confirmed_startup_focus_rejection(c)
    c._loading_deadlines(timeout)
    status=c.observe();rows=status.get('editorProcesses')
    if not isinstance(rows,list)or len(rows)!=1 or not same_process(rows[0],c.session):
        raise LifecycleError('Fresh sole exact copied editor required')
    window=owned_main(status['windows'],c.session,allow_welcome=True)
    if not window or window.get('title')!='Welcome' or window.get('enabled')is not True or window.get('minimized')is True:
        raise LifecycleError('Enabled exact Welcome required for newly authorized focus')
    authorized()
    if fingerprint(c.session)!=original_session or _confirmed_startup_focus_rejection(c)!=evidence:
        raise LifecycleError('Startup state/evidence changed during reconciliation')
    stored,_=bootstrap.bounded_json(c.directory/'session.json')
    if fingerprint(stored)!=original_session:raise LifecycleError('Persisted startup session changed during reconciliation')
    if status.get('foreground')!=window.get('hwnd') and attempt_focus is not True:
        raise LifecycleError('User-focused Welcome required; no focus requested')
    bootstrap.atomic_new(c.directory/'isolated-welcome-resume-attempt.json',dict(phase='reserved',
        pid=c.session['pid'],startedUtc=c.session['startedUtc'],hwnd=window['hwnd'],
        authorizationAtUtc=profile.utc(authorization_at).isoformat().replace('+00:00','Z'),**evidence))
    accepted_focus=None
    if status.get('foreground')!=window.get('hwnd'):
        if c.session.get('welcomeResumeFocusAttempted'):
            raise LifecycleError('This Welcome handoff already attempted focus; no repeat')
        c.session['welcomeResumeFocusAttempted']=True;c.persist()
        original_session=fingerprint(c.session)
        previous_cutoff=c.not_after
        c.not_after=min(previous_cutoff,profile.utc(authorization_at)+timedelta(seconds=30))
        try:
            accepted_focus=c.request('focus',**c.target(window))
        finally:
            c.not_after=previous_cutoff
        if accepted_focus.get('foreground')!=window.get('hwnd'):
            raise LifecycleError('New focus receipt did not identify exact Welcome; no retry')
    def before_browse():
        # UIA inspection can take 45 seconds. Reconcile the same Welcome and
        # fresh consent after it, before any Browse reservation or click.
        fresh=c.observe()
        current=owned_main(fresh['windows'],c.session,allow_welcome=True)
        processes=fresh.get('editorProcesses')
        if not isinstance(processes,list)or len(processes)!=1 or not same_process(processes[0],c.session):
            raise LifecycleError('Fresh sole exact copied editor required before Browse')
        if not current or current.get('title')!='Welcome' or current.get('hwnd')!=window.get('hwnd') or current.get('rect')!=window.get('rect') or current.get('enabled')is not True or fresh.get('foreground')!=current.get('hwnd'):
            raise LifecycleError('Confirmed Welcome changed during inspection; no Browse')
        if fingerprint(c.session)!=original_session or _confirmed_startup_focus_rejection(c,accepted_focus)!=evidence:
            raise LifecycleError('Startup evidence changed during inspection; no Browse')
        latest,_=bootstrap.bounded_json(c.directory/'session.json')
        if fingerprint(latest)!=original_session:raise LifecycleError('Persisted startup state changed during inspection')
        authorized()
    before_browse()
    return _open_from_confirmed_welcome(c,window,before_fixture_load,before_browse=before_browse,
                                        browse_cutoff=profile.utc(authorization_at)+timedelta(seconds=30))


def cold_relaunch_requirements(m):
    m=profile.validated_manifest(m)
    profile.validate_manifest(m)
    return dict(schemaVersion=1,operationId=m['operationId'],implemented=False,launchAuthorized=False,
        saveTrialAuthorized=False,requiresSeparateWorkerAction=True,requireProtectionHeld=True,
        required=['fresh_unique_launch_reservation','previous_exact_process_normal_close_and_absence',
                  'no_other_editor','exact_existing_owned_profile_ancestry_and_inventory',
                  'runtime_executable_and_config_hashes','fresh_process_bound_native_isolation_proof'],
        unproven=['native_settings_read_paths','runtime_mutable_file_allowlist','owned_profile_cold_relaunch'],
        reason='Existing launchIsolated intentionally rejects an existing profile and repeated copy operation')



def load_attached(runner,evidence_dir,m,owner,proof,spec,receipt,*,exclusive,not_after):
    """Reconstruct only this persisted attachment, never acquire another PID.

    The original fresh bootstrap proof remains historical process-path evidence.
    It is not re-dated or represented as a new settings-read observation.
    """
    m=profile.validated_manifest(m)
    if exclusive is not True:raise ValueError('Explicit exclusive desktop lease required')
    directory=Path(evidence_dir)
    binding,_=bootstrap.bounded_json(directory/'isolated-attachment.json')
    expected=dict(schemaVersion=1,owner=owner,manifestSHA256=profile.fingerprint(m),proofSHA256=fingerprint(proof),
        fixtureReceiptSHA256=fingerprint(receipt),createdUtc=binding.get('createdUtc'),
        specSHA256=spec_bytes_sha(spec),saveTrialAuthorized=False,requireProtectionHeld=True)
    if binding!=expected:raise ValueError('Persisted exact isolated attachment binding changed')
    validate_fixture(m,owner,proof,spec,receipt,now=profile.utc(binding.get('createdUtc')))
    cutoff=min(profile.utc(not_after),profile.utc(m['notAfterUtc']))
    if utc_now()>=cutoff:raise ValueError('Explicit desktop authorization expired')
    profile.check_deadline(m,utc_now())
    c=Lifecycle(runner,directory,exclusive_desktop=True,log=FreshLog(runner,path=m['runtimeRoot']+'/bin/editor.log'),not_after=cutoff)
    expected_session={'pid':owner['pid'],'startedUtc':owner['startedUtc'],'isolatedOperationId':m['operationId'],
        'isolatedExecutable':m['executable'],'isolatedExecutableSHA256':owner['executableSHA256'],
        'isolatedManifestSHA256':profile.fingerprint(m),'isolatedProofSHA256':fingerprint(proof),
        'isolatedFixtureReceiptSHA256':fingerprint(receipt),'isolatedSaveRoot':m['saveRoot'],
        'isolatedSaveTrialAuthorized':False,'isolatedRequireProtectionHeld':True}
    if not c.session or any(c.session.get(k)!=v or type(c.session.get(k)) is not type(v) for k,v in expected_session.items()):
        raise ValueError('Owned isolated lifecycle session identity changed')
    return c


def resume_project(c,*,timeout=600,before_fixture_load=None):
    if not c.session or c.session.get('state')!='project_open' or not c.session.get('isolatedOperationId'):
        raise LifecycleError('Only the exact recorded project_open transition can resume; pending loads cannot replay')
    def verified_before_load(life):
        _before_fixture_load(life,before_fixture_load)
        bootstrap.atomic_new(life.directory/'isolated-resume-attempt.json',dict(phase='reserved',pid=life.session['pid'],startedUtc=life.session['startedUtc']))
    return c.resume(timeout=timeout,before_fixture_load=verified_before_load)


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=('prepare-fixture','start','resume-project','cold-relaunch-plan'))
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--owner',type=Path)
    p.add_argument('--proof',type=Path)
    p.add_argument('--spec',type=Path)
    p.add_argument('--receipt',type=Path)
    p.add_argument('--attempt-id',help='Optional new lowercase 32-hex fixture attempt ID; must differ from copy ID')
    p.add_argument('--evidence-dir',type=Path,required=True)
    p.add_argument('--exclusive-desktop',action='store_true')
    p.add_argument('--not-after',help='Required explicit UTC input cutoff; cannot extend manifest cutoff')
    p.add_argument('--host',default='windows-pc');p.add_argument('--username',default='user')
    p.add_argument('--timeout',type=lambda v:positive_seconds(float(v)),default=600)
    return p


def main(argv=None):
    arguments=parser();args=arguments.parse_args(argv)
    m,_=bootstrap.bounded_json(args.manifest)
    m=profile.validated_manifest(m)
    if args.command=='cold-relaunch-plan':
        result=cold_relaunch_requirements(m);args.evidence_dir.mkdir(parents=True,exist_ok=True);bootstrap.atomic_new(args.evidence_dir/'cold-relaunch-plan.json',result)
        print(json.dumps(result));return
    if not args.exclusive_desktop or args.not_after is None:arguments.error('Explicit --exclusive-desktop and --not-after required')
    cutoff=min(profile.utc(args.not_after),profile.utc(m['notAfterUtc']))
    if utc_now()>=cutoff:arguments.error('Authorization expired; no mutation or staging')
    if not args.owner or not args.proof:arguments.error('--owner and --proof required')
    owner,_=bootstrap.bounded_json(args.owner);proof,_=bootstrap.bounded_json(args.proof)
    if args.command=='prepare-fixture':
        # Spec retains manifest/proof binding, with a shorter operator cutoff.
        # A shorter preparation cutoff requires a new explicit manifest rather
        # than silently editing an already accepted/pinned native proof.
        if cutoff!=profile.utc(m['notAfterUtc']):arguments.error('Preparation cutoff must equal manifest cutoff; create a new manifest for a shorter job')
        result=prepare_fixture(args.evidence_dir,m,owner,proof,exclusive=True,attempt_id=args.attempt_id)
    else:
        if not args.spec or not args.receipt:arguments.error('--spec and --receipt required')
        spec,_=bootstrap.bounded_json(args.spec);receipt,_=bootstrap.bounded_json(args.receipt)
        with DesktopRunner(args.host,username=args.username) as runner:
            if args.command=='start':
                c=attach(runner,args.evidence_dir,m,owner,proof,spec,receipt,exclusive=True)
                c.not_after=min(c.not_after,cutoff);c.persist()
                result=open_project_and_load(c,timeout=args.timeout)
            else:
                c=load_attached(runner,args.evidence_dir,m,owner,proof,spec,receipt,exclusive=True,not_after=cutoff)
                result=resume_project(c,timeout=args.timeout)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()

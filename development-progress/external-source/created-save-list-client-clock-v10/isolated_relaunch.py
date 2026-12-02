#!/usr/bin/env python3
"""One-shot cold relaunch of an already proven copied runtime/profile.

The original full copy remains historical provenance. This checks critical
runtime/configuration bytes, the complete owned profile inventory and explicitly
allowed overlays; it never claims the whole runtime is still byte-identical.
"""
import argparse
from dataclasses import dataclass
import math
import time
from datetime import datetime, timezone, timedelta
import json
import re
from pathlib import Path

import isolated_bootstrap as bootstrap
import isolated_profile as p
import isolated_launch as launch
from client import DesktopRunner, RequestTimeout, SubmissionUncertain, validate_id

MAX_PROFILE_FILES=4096
MAX_PROFILE_BYTES=8*1024**3
MAX_SPEC_BYTES=4*1024**2
CONFIG_GROUPS=('bin/config/base','bin/config/r4game/user_config_matrix/pc')
OVERLAYS=('bin/config/base/the_traveler_shared.ini',
          'bin/config/r4game/user_config_matrix/pc/the_traveler_shared.xml')
LIBRARY_OVERLAYS=('bin/config/base/the_traveler_library.ini',
                  'bin/config/r4game/user_config_matrix/pc/the_traveler_library.xml')
PRESET_OVERLAYS=('bin/config/base/the_traveler_presets.ini',
                'bin/config/r4game/user_config_matrix/pc/the_traveler_presets.xml')
BASE_OVERLAYS=OVERLAYS+LIBRARY_OVERLAYS+PRESET_OVERLAYS
BRANCH_PLAN_OVERLAYS=('bin/config/base/the_traveler_branch_plans.ini',
                      'bin/config/r4game/user_config_matrix/pc/the_traveler_branch_plans.xml')
EIGHT_OVERLAYS=BASE_OVERLAYS+BRANCH_PLAN_OVERLAYS
RUN_COPY_OVERLAYS=('bin/config/base/the_traveler_run_copies.ini', 'bin/config/r4game/user_config_matrix/pc/the_traveler_run_copies.xml')
ALL_OVERLAYS=EIGHT_OVERLAYS+RUN_COPY_OVERLAYS
PROBE=p.BASE+'/project/traveler_automation/workspace/scripts/local/travelerprobes/traveler_isolated_persistence.ws'


def now_utc():return datetime.now(timezone.utc)
def digest(value):return p.sha(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def raw_bytes(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2).encode()


@dataclass(frozen=True)
class ClientProfileObservation:
    attempt_id: str
    action: str
    response_sha256: str
    received_at_utc: str
    request_started_monotonic: float
    received_monotonic: float

    def receipt(self):
        return dict(schemaVersion=1, clock='client', action=self.action,
            attemptId=self.attempt_id, responseSHA256=self.response_sha256,
            receivedAtUtc=self.received_at_utc, requestStartedMonotonic=self.request_started_monotonic,
            receivedMonotonic=self.received_monotonic,
            elapsedSeconds=self.received_monotonic-self.request_started_monotonic)


def observe_profile_inventory(inventory, *, attempt_id, received_at, request_started, received_monotonic, action="inspectIsolatedRelaunch", maximum_seconds=120):
    validate_id(attempt_id)
    if action not in ('inspectIsolatedRelaunch','inspectIsolatedRelaunchCurrent','coldProfile') or maximum_seconds not in (30,120):raise ValueError('Exact bounded live observation kind required')
    if not isinstance(inventory,dict):raise ValueError('Exact inventory response required')
    if len(raw_bytes(inventory)) > MAX_SPEC_BYTES:raise ValueError('Bounded profile response required')
    for value in (request_started, received_monotonic):
        if type(value) not in (int,float) or not math.isfinite(value) or value < 0:
            raise ValueError('Finite nonnegative client monotonic sample required')
    if not 0 <= received_monotonic-request_started <= maximum_seconds:
        raise ValueError('Owned profile client request elapsed outside bound')
    return ClientProfileObservation(attempt_id,action,digest(inventory),p.utc(received_at).isoformat(),
        request_started,received_monotonic)


def validate_profile_freshness(inventory, *, observation, attempt_id, now, action="inspectIsolatedRelaunch", maximum_seconds=120):
    # Legacy callers retain their original clock check. Only this in-process
    # typed receipt can establish client freshness; remote JSON cannot opt in.
    if observation is None:
        age=(now-p.utc(inventory.get('observedAtUtc'))).total_seconds()
        if not 0 <= age <= maximum_seconds:raise ValueError('Owned profile observation stale/future')
        return True
    if type(observation) is not ClientProfileObservation:
        raise ValueError('Trusted in-process client observation required')
    if observation.action != action or observation.attempt_id != attempt_id or observation.response_sha256 != digest(inventory):
        raise ValueError('Client observation belongs to another attempt/response')
    checked=observe_profile_inventory(inventory,attempt_id=attempt_id,
        received_at=observation.received_at_utc,request_started=observation.request_started_monotonic,
        received_monotonic=observation.received_monotonic, action=action, maximum_seconds=maximum_seconds)
    age=(now-p.utc(checked.received_at_utc)).total_seconds()
    current=time.monotonic()
    elapsed=current-checked.received_monotonic
    total=current-checked.request_started_monotonic
    if not math.isfinite(current) or not 0 <= age <= maximum_seconds or not 0 <= elapsed <= maximum_seconds or not 0 <= total <= maximum_seconds:
        raise ValueError('Owned profile client observation stale/future')
    # Preserve and validate the worker's timestamp without comparing two clocks.
    p.utc(inventory.get('observedAtUtc'))
    return True


def validate_historical_profile_time(inventory,proof,*,attempt_id,now):
    """Check prior freshness at its locally bound proof time; no live authority."""
    receipt=proof.get('profileClientObservation')
    if receipt is None:
        return validate_profile_freshness(inventory,observation=None,attempt_id=attempt_id,now=now)
    keys={'schemaVersion','clock','action','attemptId','responseSHA256','receivedAtUtc',
          'requestStartedMonotonic','receivedMonotonic','elapsedSeconds'}
    if type(receipt) is not dict or set(receipt)!=keys or receipt['schemaVersion']!=1 or receipt['clock']!='client' or receipt['action']!='inspectIsolatedRelaunchCurrent':
        raise ValueError('Bound historical client profile receipt required')
    typed=observe_profile_inventory(inventory,attempt_id=attempt_id,received_at=receipt['receivedAtUtc'],
        request_started=receipt['requestStartedMonotonic'],received_monotonic=receipt['receivedMonotonic'],
        action='inspectIsolatedRelaunchCurrent')
    if typed.receipt()!=receipt:raise ValueError('Historical profile response/attempt/duration changed')
    received=p.utc(receipt['receivedAtUtc']);proved=p.utc(proof['observedAtUtc'])
    age=(now-received).total_seconds();at_proof=(proved-received).total_seconds()
    if not 0<=at_proof<=120 or not 0<=age<=120 or receipt['elapsedSeconds']+age>120:
        raise ValueError('Historical client profile was stale/future at bound time')
    p.utc(inventory.get('observedAtUtc'))
    return True


def file_rows(rows,*,limit=MAX_PROFILE_FILES):
    if not isinstance(rows,list)or len(rows)>limit:raise ValueError('Bounded exact file inventory required')
    result=[];seen=set();total=0
    for row in rows:
        if not isinstance(row,dict):raise ValueError('File observation required')
        path=p.relative(row.get('path'))
        if len(path)>512 or path.casefold()in seen:raise ValueError('Bounded unique casefold file path required')
        seen.add(path.casefold());h=p.require_hash(row.get('sha256'));size=row.get('bytes')
        if type(size)is not int or not 0<=size<=256*1024**2 or row.get('regular')is not True or row.get('reparsePoint')is not False:
            raise ValueError('Exact non-reparse bounded regular file required')
        total+=size
        if total>MAX_PROFILE_BYTES:raise ValueError('Profile/config inventory byte bound exceeded')
        result.append(dict(path=path,sha256=h,bytes=size,regular=True,reparsePoint=False))
    return sorted(result,key=lambda row:row['path'].casefold())


def directories(rows,files):
    if not isinstance(rows,list)or len(rows)>MAX_PROFILE_FILES:raise ValueError('Complete bounded directory inventory required')
    result=[];seen=set()
    for row in rows:
        value=p.relative(row)
        if len(value)>512 or value.casefold()in seen:raise ValueError('Bounded unique directory required')
        seen.add(value.casefold());result.append(value)
    names={row['path'].casefold()for row in files}
    if names&seen:raise ValueError('File/directory collision')
    for name in [row['path']for row in files]+result:
        parent=name.rpartition('/')[0]
        while parent:
            if parent.casefold()not in seen:raise ValueError('Full parent directory membership required')
            parent=parent.rpartition('/')[0]
    return sorted(result,key=str.casefold)



def close_evidence(m,closed_session,close_result,status,*,observed_at):
    """Bind the existing normal-close result to its exact recorded process.

    Supplied worker/result observations remain an explicit trust boundary.
    This function sends no close request and never kills a process.
    """
    p.validate_manifest(m)
    if closed_session.get('state')!='closed' or close_result.get('state')!='closed' or close_result.get('cleanCloseVerified')is not True:
        raise ValueError('Completed normal close required')
    if not isinstance(status,dict)or status.get('ok')is not True or status.get('editorProcesses')!=[]:
        raise ValueError('Fresh no-editor worker observation required')
    process=dict(pid=closed_session.get('pid'),startedUtc=closed_session.get('startedUtc'),
        executable=closed_session.get('isolatedExecutable'),executableSHA256=closed_session.get('isolatedExecutableSHA256'))
    p.validate_process(m,process)
    if closed_session.get('isolatedOperationId')!=m['operationId']or closed_session.get('isolatedManifestSHA256')!=p.fingerprint(m):
        raise ValueError('Exact closed copied process required')
    observed=p.utc(observed_at)
    if observed<p.utc(process['startedUtc']):raise ValueError('Close observation predates process')
    return dict(schemaVersion=1,state='closed',cleanCloseVerified=True,operationId=m['operationId'],
        manifestSHA256=p.fingerprint(m),previousProcess=process,editorAbsentObserved=True,
        observedAtUtc=observed.isoformat().replace('+00:00','Z'),resultSHA256=digest(close_result),forcedTermination=False)



MAX_WER_BYTES=1024*1024
WER_ROOT='C:/ProgramData/Microsoft/Windows/WER/ReportArchive/'
GUID=re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\Z')


def _crash_process(m,session):
    from lifecycle import validate_session
    validate_session(session)
    if session.get('state')=='closed' or session.get('project')!=p.PROJECT:
        raise ValueError('Original interrupted verification session required; not a normal-close record')
    process=dict(pid=session.get('pid'),startedUtc=session.get('startedUtc'),
        executable=session.get('isolatedExecutable'),executableSHA256=session.get('isolatedExecutableSHA256'))
    p.validate_process(m,process)
    if(session.get('isolatedOperationId')!=m['operationId'] or session.get('isolatedManifestSHA256')!=p.fingerprint(m) or
       session.get('isolatedSaveRoot')!=m['saveRoot']):raise ValueError('Exact interrupted copied session required')
    return process


def _wer_fields(m,process,wer,observed):
    if not isinstance(wer,dict):raise ValueError('Bounded native WER record required')
    path=p.absolute(wer.get('path'))
    if(not path.startswith(WER_ROOT) or not re.fullmatch(r'AppCrash_editor\.exe_[A-Za-z0-9_.-]{1,220}/Report\.wer',path[len(WER_ROOT):])):
        raise ValueError('Only an explicit native editor ReportArchive WER path is permitted')
    p.require_hash(wer.get('sha256'))
    if(type(wer.get('bytes'))is not int or not 0<wer['bytes']<=MAX_WER_BYTES or wer.get('encoding')not in('utf-16-le','utf-16-be','utf-8') or
       wer.get('eventType')!='APPCRASH' or not p.equal_path(wer.get('appPath'),m['executable']) or
       not isinstance(wer.get('eventTime'),str)or not re.fullmatch('[1-9][0-9]{1,18}',wer['eventTime']) or
       not isinstance(wer.get('appSessionGuid'),str)or not GUID.fullmatch(wer['appSessionGuid']) or
       not isinstance(wer.get('reportIdentifier'),str)or not GUID.fullmatch(wer['reportIdentifier']) or
       not isinstance(wer.get('exceptionCode'),str)or not re.fullmatch('[0-9a-f]{8}',wer['exceptionCode']) or
       not isinstance(wer.get('faultOffset'),str)or not re.fullmatch('[0-9a-f]{8,16}',wer['faultOffset']) or
       wer.get('pidCorrelation')!='observed_app_session_guid_prefix'):
        raise ValueError('Exact copied-process native WER fields required')
    # This prefix is an observed WER convention in this supported editor trial,
    # not a documented universal OS process-identity guarantee or a crash cause.
    if int(wer['appSessionGuid'][:8],16)!=process['pid']:raise ValueError('Observed WER session prefix differs from prior PID')
    try:event=datetime(1601,1,1,tzinfo=timezone.utc)+timedelta(microseconds=int(wer['eventTime'])//10)
    except OverflowError as error:raise ValueError('Bounded native WER event time required')from error
    if not p.utc(process['startedUtc'])<=event<=p.utc(observed):raise ValueError('Native crash event is outside prior process lifetime observation')
    return wer


def crash_evidence(m,session,status,*,wer_path,wer_bytes,observed_at):
    """Native crash evidence only; never invent a normal close or change session.

    The caller supplies exact downloaded bytes and current absence observation.
    Native relaunch must re-read the pinned WER path; this local builder alone
    does not independently attest its Windows provenance.
    """
    m=p.validated_manifest(m);process=_crash_process(m,session);observed=p.utc(observed_at)
    if not isinstance(status,dict)or status.get('ok')is not True or status.get('editorProcesses')!=[]:
        raise ValueError('Fresh no-editor worker observation required')
    if not isinstance(wer_bytes,bytes)or not 0<len(wer_bytes)<=MAX_WER_BYTES:raise ValueError('Bounded exact raw WER bytes required')
    try:
        if wer_bytes.startswith(b'\xff\xfe'):encoding='utf-16-le';text=wer_bytes[2:].decode(encoding)
        elif wer_bytes.startswith(b'\xfe\xff'):encoding='utf-16-be';text=wer_bytes[2:].decode(encoding)
        else:encoding='utf-8';text=wer_bytes.decode('utf-8-sig')
    except UnicodeError as error:raise ValueError('Strict UTF16-BOM/UTF8 native WER required')from error
    if '\x00' in text or len(text.splitlines())>8192:raise ValueError('Bounded line-oriented native WER required')
    fields={}
    for line in text.splitlines():
        if '='not in line:continue
        key,value=line.split('=',1)
        if key in fields:raise ValueError('Duplicate native WER field')
        fields[key]=value
    def signature(label):
        matches=[key[:-5]+'.Value'for key,value in fields.items()if re.fullmatch(r'Sig\[[0-9]{1,2}\]\.Name',key)and value==label]
        if len(matches)!=1 or matches[0]not in fields:raise ValueError('Exact native exception signature required')
        return fields[matches[0]].lower()
    wer=dict(path=p.absolute(wer_path),sha256=p.sha(wer_bytes),bytes=len(wer_bytes),encoding=encoding,
        eventType=fields.get('EventType'),eventTime=fields.get('EventTime'),appSessionGuid=fields.get('AppSessionGuid'),
        appPath=fields.get('AppPath'),reportIdentifier=fields.get('ReportIdentifier'),
        exceptionCode=signature('Exception Code'),faultOffset=signature('Exception Offset'),
        pidCorrelation='observed_app_session_guid_prefix')
    _wer_fields(m,process,wer,observed)
    return dict(schemaVersion=1,state='native_crash',terminationKind='native_crash',nativeCrashVerified=True,
        cleanCloseVerified=False,forcedTermination=False,operationId=m['operationId'],manifestSHA256=p.fingerprint(m),
        previousProcess=process,previousSessionSHA256=digest(session),editorAbsentObserved=True,
        observedAtUtc=observed.isoformat().replace('+00:00','Z'),wer=wer)


def validate_crash_receipt(m,session,receipt,*,now):
    process=_crash_process(m,session)
    if not isinstance(receipt,dict):raise ValueError('Explicit native-crash receipt required')
    expected=dict(schemaVersion=1,state='native_crash',terminationKind='native_crash',nativeCrashVerified=True,
        cleanCloseVerified=False,forcedTermination=False,operationId=m['operationId'],manifestSHA256=p.fingerprint(m),
        previousProcess=process,previousSessionSHA256=digest(session),editorAbsentObserved=True,
        observedAtUtc=receipt.get('observedAtUtc'),wer=receipt.get('wer'))
    if digest(receipt)!=digest(expected):raise ValueError('Exact native-crash receipt/session binding required')
    observed=p.utc(receipt.get('observedAtUtc'))
    if not 0<=(p.utc(now)-observed).total_seconds()<=120:raise ValueError('Native-crash absence observation stale/future')
    _wer_fields(m,process,receipt['wer'],observed)
    return receipt

def _absence_attachment(m,session,attachment,observed):
    process=_crash_process(m,session)
    if not isinstance(attachment,dict)or type(attachment.get('schemaVersion'))is not int or attachment['schemaVersion']!=2:
        raise ValueError('Exact historical schema2 copied-process attachment required')
    owner=attachment.get('owner')
    if not isinstance(owner,dict)or any(digest(owner.get(k))!=digest(v)for k,v in process.items()):
        raise ValueError('Historical attachment belongs to a different process')
    if(attachment.get('manifestSHA256')!=p.fingerprint(m)or attachment.get('proofSHA256')!=session.get('isolatedProofSHA256')or
       attachment.get('relaunchSpecSHA256')!=session.get('isolatedRelaunchSpecSHA256')or
       attachment.get('settingsEvidencePolicy')!='initial_native_paths_plus_exact_current_title_and_profile_ancestry' or
       attachment.get('saveTrialAuthorized')is not False or attachment.get('requireProtectionHeld')is not True or
       session.get('isolatedSaveTrialAuthorized')is not False or session.get('isolatedRequireProtectionHeld')is not True or
       owner.get('operationId')!=m['operationId']or owner.get('manifestSHA256')!=p.fingerprint(m)or
       owner.get('relaunchAttemptId')!=session.get('isolatedRelaunchAttemptId')):
        raise ValueError('Interrupted process attachment/protection binding changed')
    for field in('manifestSHA256','proofSHA256','relaunchSpecSHA256','profileReceiptSHA256','initialProofSHA256'):
        p.require_hash(attachment.get(field))
    if not p.utc(process['startedUtc'])<=p.utc(attachment.get('createdUtc'))<=p.utc(observed):
        raise ValueError('Historical process attachment time invalid')
    return process


def _force_termination(process,receipt,observed):
    if(not isinstance(receipt,dict)or set(receipt)!=set(('pid','startUtc','executable','forced','exited','observedAtUtc'))or
       type(receipt.get('pid'))is not int or receipt['pid']!=process['pid']or
       receipt.get('forced')is not True or receipt.get('exited')is not True or
       not isinstance(receipt.get('startUtc'),str)or
       receipt['startUtc'].replace('+00:00','Z')!=process['startedUtc'].replace('+00:00','Z')or
       not p.equal_path(receipt.get('executable'),process['executable'])):
        raise ValueError('Exact authorized force-termination process receipt required')
    if not p.utc(process['startedUtc'])<=p.utc(receipt.get('observedAtUtc'))<=observed:
        raise ValueError('Force termination outside prior process/absence observation')
    return receipt


def absent_evidence(m,session,status,*,attachment,observed_at,force_termination=None):
    """Current absence, optionally joined to an exact authorized termination.

    forcedTermination=False records that this runner performed no force action;
    it does not identify external input, shutdown or the native termination cause.
    An explicit force receipt retains the known intervention without claiming
    clean shutdown or diagnosing the original hang.
    Caller observations/attachment bytes are explicit evidence trust boundaries.
    """
    m=p.validated_manifest(m);observed=p.utc(observed_at)
    process=_absence_attachment(m,session,attachment,observed)
    if not isinstance(status,dict)or status.get('ok')is not True or status.get('editorProcesses')!=[]:
        raise ValueError('Fresh no-editor worker observation required')
    force=None if force_termination is None else _force_termination(process,force_termination,observed)
    return dict(schemaVersion=1,state='observed_absent',terminationKind='observed_absent',cause='unverified' if force is None else 'authorized_termination',
        nativeCrashVerified=False,cleanCloseVerified=False,forcedTermination=force is not None,
        operationId=m['operationId'],manifestSHA256=p.fingerprint(m),previousProcess=process,
        previousSessionSHA256=digest(session),editorAbsentObserved=True,priorAttachment=attachment,
        attachmentSHA256=digest(attachment),observedAtUtc=observed.isoformat().replace('+00:00','Z'),
        **({}if force is None else dict(forceTerminationReceipt=force,forceTerminationSHA256=digest(force))))


def validate_absent_receipt(m,session,receipt,*,now):
    if not isinstance(receipt,dict):raise ValueError('Explicit observed-absence receipt required')
    expected=absent_evidence(m,session,dict(ok=True,editorProcesses=[]),
        attachment=receipt.get('priorAttachment'),observed_at=receipt.get('observedAtUtc'),force_termination=receipt.get('forceTerminationReceipt'))
    if digest(receipt)!=digest(expected):raise ValueError('Exact observed-absence receipt/session binding required')
    if not 0<=(p.utc(now)-p.utc(receipt['observedAtUtc'])).total_seconds()<=120:
        raise ValueError('Observed absence stale/future')
    return receipt

def prepare_spec(m,initial_proof,closed_session,close_receipt,profile_inventory,*,overlays,
                 project_probe,attempt_id,exclusive,not_after,now=None,client_observation=None):
    p.validate_manifest(m);validate_id(attempt_id)
    now=p.utc(now or now_utc());cutoff=p.utc(not_after)
    if exclusive is not True or cutoff<=now:raise ValueError('Current explicit exclusive lease/cutoff required')
    # The copy's original execution cutoff is not silently renewed: this is a
    # distinct explicitly authorized launch with a new reservation/cutoff.
    initial_process=initial_proof.get('process') if isinstance(initial_proof,dict)else None
    p.authorize_play(m,initial_proof,process=initial_process,now=p.utc(initial_proof.get('observedAtUtc')))
    observed_absent=isinstance(close_receipt,dict)and close_receipt.get('terminationKind')=='observed_absent'
    native_crash=isinstance(close_receipt,dict)and close_receipt.get('terminationKind')=='native_crash'
    interrupted=native_crash or observed_absent
    if observed_absent:
        validate_absent_receipt(m,closed_session,close_receipt,now=now)
        if close_receipt['priorAttachment']['initialProofSHA256']!=digest(initial_proof):raise ValueError('Observed absence belongs to another historical initial proof')
    elif native_crash:validate_crash_receipt(m,closed_session,close_receipt,now=now)
    elif not isinstance(closed_session,dict)or closed_session.get('state')!='closed' or closed_session.get('project')!=p.PROJECT:
        raise ValueError('Recorded normally closed verification session required')
    process={k:closed_session.get(k)for k in ('pid','startedUtc')}
    process.update(executable=closed_session.get('isolatedExecutable'),executableSHA256=closed_session.get('isolatedExecutableSHA256'))
    p.validate_process(m,process)
    if not interrupted and (closed_session.get('isolatedOperationId')!=m['operationId'] or
        closed_session.get('isolatedManifestSHA256')!=p.fingerprint(m) or
        closed_session.get('isolatedSaveRoot')!=m['saveRoot'] or
        not isinstance(close_receipt,dict)or close_receipt.get('state')!='closed' or close_receipt.get('cleanCloseVerified')is not True or
        close_receipt.get('operationId')!=m['operationId']or close_receipt.get('manifestSHA256')!=p.fingerprint(m)or
        close_receipt.get('previousProcess')!=process or close_receipt.get('editorAbsentObserved')is not True or
        close_receipt.get('forcedTermination')is not False or p.utc(close_receipt.get('observedAtUtc'))>now):
        raise ValueError('Exact prior copied process and normal-close receipt required')
    if (not isinstance(profile_inventory,dict)or profile_inventory.get('complete')is not True or
        profile_inventory.get('operationId')!=m['operationId']or profile_inventory.get('profileRoot')!=m['profileRoot']or
        profile_inventory.get('editorAbsent')is not True or profile_inventory.get('ancestorsVerified')is not True):
        raise ValueError('Complete fresh native owned-profile observation required')
    validate_profile_freshness(profile_inventory, observation=client_observation,
        attempt_id=attempt_id, now=now)
    files=file_rows(profile_inventory.get('files'));dirs=directories(profile_inventory.get('directories'),files)
    overlay_rows=file_rows(overlays,limit=10)
    if overlay_rows and {r['path']for r in overlay_rows}not in (set(OVERLAYS),set(OVERLAYS+LIBRARY_OVERLAYS),set(BASE_OVERLAYS),set(EIGHT_OVERLAYS),set(ALL_OVERLAYS)):
        raise ValueError('Only exact shared pair, shared/library four, shared/library/preset six, eight including branch plans, or ten including run preference captures may be declared')
    replacements={r['path'].casefold():r for r in overlay_rows}
    configs=[]
    for row in m['files']:
        if any(row['path'].casefold().startswith(group.casefold()+'/')for group in CONFIG_GROUPS):
            configs.append(dict(path=row['path'],sha256=row['destinationSHA256'],bytes=row['destinationBytes'],regular=True,reparsePoint=False))
    configs=[r for r in configs if r['path'].casefold()not in replacements]+overlay_rows
    configs=file_rows(configs)
    if not isinstance(project_probe,dict)or project_probe.get('path')!=PROBE or type(project_probe.get('present'))is not bool:
        raise ValueError('Exact verification-only probe presence observation required')
    probe=dict(path=PROBE,present=project_probe['present'])
    if probe['present']:
        observed=file_rows([dict(path='probe.ws',sha256=project_probe.get('sha256'),bytes=project_probe.get('bytes'),regular=True,reparsePoint=False)])[0]
        if observed['bytes']==0:raise ValueError('Present verification probe cannot be empty')
        probe.update(sha256=observed['sha256'],bytes=observed['bytes'])
    critical={r['path'].casefold():r for r in m['files']}
    exe=critical['bin/x64_redkit/editor.exe'];config=critical['bin/gameconf.cfg']
    spec=dict(schemaVersion=1,operationId=m['operationId'],attemptId=attempt_id,exclusiveDesktop=True,
        notAfterUtc=cutoff.isoformat().replace('+00:00','Z'),manifestSHA256=p.fingerprint(m),
        initialProof=initial_proof,initialProofSHA256=digest(initial_proof),previousProcess=process,
        **(dict(priorTermination='observed_absent',previousSession=closed_session,observedAbsent=close_receipt,observedAbsentSHA256=digest(close_receipt)) if observed_absent else dict(priorTermination='native_crash',previousSession=closed_session,nativeCrash=close_receipt,nativeCrashSHA256=digest(close_receipt)) if native_crash else dict(closedSession=closed_session,normalClose=close_receipt,normalCloseSHA256=digest(close_receipt))),
        runtimeRoot=m['runtimeRoot'],profileRoot=m['profileRoot'],saveRoot=m['saveRoot'],documentsRoot=m['documentsRoot'],
        executable=m['executable'],executableSHA256=exe['destinationSHA256'],executableBytes=exe['destinationBytes'],
        gameconfSHA256=config['destinationSHA256'],gameconfBytes=config['destinationBytes'],
        profileFiles=files,profileDirectories=dirs,profileObservedAtUtc=profile_inventory['observedAtUtc'],
        configFiles=configs,runtimeOverlays=overlay_rows,projectProbe=probe,
        settingsEvidencePolicy='initial_native_paths_plus_exact_current_title_and_profile_ancestry',
        freshNativeSettingsReadVerified=False,wholeRuntimeUnchangedVerified=False,saveTrialAuthorized=False)
    if observed_absent and client_observation is not None:
        # This is a paired observation, not a clock conversion. The worker
        # verifies its original immutable outbox response before using its UTC.
        request_id=profile_inventory.get('id');validate_id(request_id)
        if profile_inventory.get('ok') is not True or profile_inventory.get('attemptId')!=attempt_id:
            raise ValueError('Attempt-bound successful native inventory required for clock bridge')
        received=p.utc(client_observation.received_at_utc)
        client_age=(received-p.utc(close_receipt['observedAtUtc'])).total_seconds()
        elapsed=client_observation.received_monotonic-client_observation.request_started_monotonic
        if not 0<=client_age<=120 or client_age+elapsed>120:
            raise ValueError('Client absence-to-inventory observation stale/future')
        spec['absenceClockObservation']=dict(schemaVersion=1,requestId=request_id,
            attemptId=attempt_id,operationId=m['operationId'],
            nativeObservedAtUtc=profile_inventory['observedAtUtc'],
            clientReceivedAtUtc=client_observation.received_at_utc,
            clientRequestElapsedSeconds=elapsed,responseSHA256=client_observation.response_sha256)
    if len(raw_bytes(spec))>MAX_SPEC_BYTES:raise ValueError('Relaunch spec byte bound exceeded; no truncated inventories')
    return spec


def prepare(directory,*args,**kwargs):
    spec=prepare_spec(*args,**kwargs);directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    bootstrap.atomic_new(directory/'spec.json',spec)
    return dict(specSHA256=p.sha(raw_bytes(spec)),remoteDirectory=bootstrap.OPERATIONS+'/'+spec['operationId']+'/relaunch/'+spec['attemptId'],
                nativeLaunchVerified=False,action='launchIsolatedAgain',operationId=spec['operationId'],attemptId=spec['attemptId'],
                exclusiveDesktop=True,notAfterUtc=spec['notAfterUtc'])


def accept_response(spec,response):
    if (not isinstance(response,dict)or response.get('ok')is not True or response.get('operationId')!=spec['operationId']or
        response.get('attemptId')!=spec['attemptId']or response.get('relaunchSpecSHA256')!=p.sha(raw_bytes(spec))or
        response.get('profileInventoryVerified')is not True or response.get('criticalRuntimeVerified')is not True or
        response.get('configInventoryVerified')is not True or response.get('projectProbeVerified')is not True or
        response.get('launchReservationCreated')is not True or response.get('welcomeOnly')is not True or
        response.get('gameplayAuthorized')is not False or response.get('saveTrialAuthorized')is not False or
        type(response.get('launchedPid'))is not int or response['launchedPid']<=0 or response.get('executable')!=spec['executable']):
        raise ValueError('Exact one-shot native relaunch result required; no replay')
    validate_id(response.get('id'));p.utc(response.get('startedUtc'))
    owner=dict(schemaVersion=1,phase='launched_welcome_pending',operationId=spec['operationId'],relaunchAttemptId=spec['attemptId'],
        requestId=response['id'],pid=response['launchedPid'],startedUtc=response['startedUtc'],executable=spec['executable'],
        executableSHA256=spec['executableSHA256'],manifestSHA256=spec['manifestSHA256'],welcomeObserved=False,
        nativePathsVerified=False,gameplayAuthorized=False,saveTrialAuthorized=False)
    if owner['pid']==spec['previousProcess']['pid']and owner['startedUtc']==spec['previousProcess']['startedUtc']:
        raise ValueError('Previous process cannot be relaunch result')
    return owner


class ColdRelaunch:
    def __init__(self,runner,directory):self.runner=runner;self.directory=Path(directory)
    def launch(self,spec,*,now=None,timeout=60):
        if p.utc(now or now_utc())>=p.utc(spec['notAfterUtc']):raise ValueError('Relaunch cutoff expired')
        self.directory.mkdir(parents=True,exist_ok=True)
        request=dict(operationId=spec['operationId'],attemptId=spec['attemptId'],specSHA256=p.sha(raw_bytes(spec)),
                     exclusiveDesktop=True,notAfterUtc=spec['notAfterUtc'])
        bootstrap.atomic_new(self.directory/'launch-attempt.json',dict(phase='reserved',request=request))
        try:
            result=self.runner.request('launchIsolatedAgain',timeout=timeout,**request)
            bootstrap.atomic_new(self.directory/'launch-response.json',result)
            owner=accept_response(spec,result);bootstrap.atomic_new(self.directory/'launched.json',owner);return owner
        except(RequestTimeout,SubmissionUncertain)as error:
            bootstrap.atomic_new(self.directory/'launch-unknown.json',dict(requestId=error.request_id,phase='unknown',noReplay=True));raise


def observe_relaunch(m,spec,owner,*,native_log,log_observation,profile_observation,observed_at,welcome_only,client_observation=None):
    """Fresh Root/Base/Save proof plus explicitly inherited initial settings paths.

    This does not assert that successful settings reads emitted a native log.
    Current exact config/profile checks support the declared narrower policy.
    """
    import re
    p.validate_manifest(m)
    initial=spec.get('initialProof')
    if not isinstance(initial,dict)or spec.get('initialProofSHA256')!=digest(initial):raise ValueError('Bound initial native settings provenance required')
    p.authorize_play(m,initial,process=initial.get('process'),now=p.utc(initial.get('observedAtUtc')))
    if spec.get('settingsEvidencePolicy')!='initial_native_paths_plus_exact_current_title_and_profile_ancestry':raise ValueError('Explicit strict inherited settings policy required')
    now=p.utc(observed_at)
    if now>=p.utc(spec['notAfterUtc']):raise ValueError('Current relaunch observation expired')
    if (spec.get('manifestSHA256')!=p.fingerprint(m)or owner.get('manifestSHA256')!=spec['manifestSHA256']or
        owner.get('relaunchAttemptId')!=spec['attemptId']or welcome_only is not True):raise ValueError('Current owned Welcome relaunch required')
    process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')};p.validate_process(m,process)
    if not isinstance(native_log,str)or len(native_log.encode())>p.MAX_LOG_BYTES:raise ValueError('Bounded exact raw native log required')
    l=log_observation
    if (l.get('pid')!=process['pid']or l.get('startedUtc')!=process['startedUtc']or l.get('readAfterLaunch')is not True or
        not p.equal_path(l.get('path'),m['runtimeRoot']+'/bin/editor.log')or l.get('sha256')!=p.sha(native_log.encode())or
        not p.utc(process['startedUtc'])<=p.utc(l.get('modifiedUtc'))<=now):raise ValueError('Fresh new-process native log required')
    p.require_native_editor_command(m,native_log)
    for label,path in [('Root path',m['runtimeRoot']),('Base path',m['runtimeRoot']+'/bin'),('Save directory set to',m['saveRoot'])]:
        values=re.findall(r'\[(?:Core|Engine)\] '+re.escape(label)+r":? '([^'\r\n]+)'",native_log)
        if not values or any(not p.equal_path(v,path)for v in values):raise ValueError('Missing/conflicting fresh native '+label)
    # If native path failures are logged, conflicting paths still fail. Silence
    # is recorded as unknown rather than being converted to a successful read.
    reads={}
    for filename in('editoruser.settings','profile.settings'):
        values=re.findall(r"CreateFile failed to open '([^'\r\n]*[\\/]"+re.escape(filename)+r")' for reading",native_log)
        if any(not p.equal_path(v,m['profileRoot']+'/'+filename)for v in values):raise ValueError('Conflicting native settings path')
        reads[filename]='fresh_failed_read_path'if values else 'fresh_read_unobserved'
    if (profile_observation.get('operationId')!=m['operationId']or profile_observation.get('attemptId')!=spec['attemptId']or
        profile_observation.get('relaunchSpecSHA256')!=p.sha(raw_bytes(spec))or profile_observation.get('profileRoot')!=m['profileRoot']or
        profile_observation.get('ancestorsVerified')is not True or profile_observation.get('complete')is not True or
        profile_observation.get('process')!=process or profile_observation.get('criticalRuntimeVerified')is not True or
        profile_observation.get('configInventoryVerified')is not True or
        not validate_profile_freshness(profile_observation,observation=client_observation,attempt_id=spec['attemptId'],now=now,action='inspectIsolatedRelaunchCurrent')):
        raise ValueError('Fresh bound current-profile/config/process observation required')
    file_rows(profile_observation.get('files'));directories(profile_observation.get('directories'),file_rows(profile_observation.get('files')))
    result = dict(schemaVersion=2,manifestSHA256=p.fingerprint(m),relaunchSpecSHA256=p.sha(raw_bytes(spec)),process=process,
        observedAtUtc=now.isoformat().replace('+00:00','Z'),nativeLogSHA256=p.sha(native_log.encode()),logObservation=l,
        welcomeOnly=True,nativePathsVerified=True,initialSettingsNativePathsVerified=True,
        settingsEvidencePolicy=spec['settingsEvidencePolicy'],settingsReadObservations=reads,freshNativeSettingsReadVerified=False,
        currentProfileAncestryVerified=True,currentRuntimeConfigVerified=True,wholeRuntimeUnchangedVerified=False,
        gameplayAuthorized=False,saveTrialAuthorized=False,diskDurabilityVerified=False)
    if client_observation is not None:result['profileClientObservation']=client_observation.receipt()
    return result



def authorize_relaunch_play(m,spec,proof,*,process,now):
    """Authorize only the explicit inherited-settings policy, not new read proof."""
    p.validate_manifest(m);p.validate_process(m,process);now=p.utc(now)
    if now>=p.utc(spec['notAfterUtc']):raise ValueError('Relaunch input authorization expired')
    if (not isinstance(proof,dict)or type(proof.get('schemaVersion'))is not int or proof.get('schemaVersion')!=2 or proof.get('manifestSHA256')!=p.fingerprint(m)or
        proof.get('relaunchSpecSHA256')!=p.sha(raw_bytes(spec))or proof.get('process')!=process or
        not all(proof.get(k)is True for k in('welcomeOnly','nativePathsVerified','initialSettingsNativePathsVerified','currentProfileAncestryVerified','currentRuntimeConfigVerified'))or
        proof.get('settingsEvidencePolicy')!='initial_native_paths_plus_exact_current_title_and_profile_ancestry' or
        proof.get('freshNativeSettingsReadVerified')is not False):raise ValueError('Exact explicit relaunch isolation proof required')
    p.require_hash(proof.get('nativeLogSHA256'))
    log=proof.get('logObservation')
    if(not isinstance(log,dict)or log.get('pid')!=process['pid']or log.get('startedUtc')!=process['startedUtc']or
        log.get('sha256')!=proof['nativeLogSHA256']or log.get('readAfterLaunch')is not True or
        not p.equal_path(log.get('path'),m['runtimeRoot']+'/bin/editor.log')or
        not p.utc(process['startedUtc'])<=p.utc(log.get('modifiedUtc'))<=p.utc(proof.get('observedAtUtc'))):
        raise ValueError('Fresh current-process log provenance required')
    if not 0<=(now-p.utc(proof.get('observedAtUtc'))).total_seconds()<=120:raise ValueError('Current relaunch proof stale/future')
    return dict(gameplayAuthorized=True,saveTrialAuthorized=False,requireProtectionHeld=True,
        freshNativeSettingsReadVerified=False,settingsEvidencePolicy=proof['settingsEvidencePolicy'],
        wholeRuntimeUnchangedVerified=False,diskDurabilityVerified=False,process=process,
        manifestSHA256=p.fingerprint(m),relaunchSpecSHA256=p.sha(raw_bytes(spec)))



def attach_relaunched(runner,evidence_dir,m,spec,owner,proof,profile_observation,*,exclusive,not_after,now=None,client_observation=None):
    """Attach a new copied PID using fresh proof and the existing owned fixture.

    A fresh current-profile receipt must still contain the exact baseline SAV.
    No fixture is copied or overwritten during this cold relaunch.
    """
    from lifecycle import Lifecycle,FreshLog,PROJECT,FIXTURE
    now=p.utc(now or now_utc());cutoff=min(p.utc(not_after),p.utc(spec['notAfterUtc']))
    if exclusive is not True or now>=cutoff:raise ValueError('Explicit current exclusive lease/cutoff required')
    process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')}
    authorization=authorize_relaunch_play(m,spec,proof,process=process,now=now)
    if m['project']!=PROJECT or m['fixturePath']!=FIXTURE:raise ValueError('Existing loader supports only its explicit baseline/project')
    if (profile_observation.get('operationId')!=m['operationId']or profile_observation.get('attemptId')!=spec['attemptId']or
        profile_observation.get('relaunchSpecSHA256')!=p.sha(raw_bytes(spec))or profile_observation.get('profileRoot')!=m['profileRoot']or
        profile_observation.get('process')!=process or profile_observation.get('complete')is not True or
        profile_observation.get('ancestorsVerified')is not True or profile_observation.get('criticalRuntimeVerified')is not True or
        profile_observation.get('configInventoryVerified')is not True or profile_observation.get('projectProbeVerified')is not True or
        not validate_historical_profile_time(profile_observation,proof,attempt_id=spec['attemptId'],now=now)):
        raise ValueError('Fresh exact current copied-profile observation required')
    files=file_rows(profile_observation.get('files'));directories(profile_observation.get('directories'),files)
    from pathlib import PureWindowsPath
    fixture='gamesaves/'+PureWindowsPath(FIXTURE).name
    matches=[row for row in files if row['path'].casefold()==fixture.casefold()]
    if len(matches)!=1 or matches[0]['sha256']!=m['fixtureSHA256']or matches[0]['bytes']!=m['fixtureBytes']:
        raise ValueError('Previously staged baseline fixture absent or changed; no recopy or implicit replacement')
    status=runner.request('status',timeout=15)
    if status.get('ok')is not True or not launch.observe_welcome(owner,status)['welcomeObserved']:
        raise ValueError('Fresh current exact copied Welcome required')
    # Transport time must not extend either the caller cutoff or fresh proof.
    current=p.utc(now_utc())
    if current>=cutoff:raise ValueError('Relaunch attachment cutoff expired during observation')
    authorize_relaunch_play(m,spec,proof,process=process,now=current)
    if proof.get('profileClientObservation') is not None and client_observation is None:
        raise ValueError('Fresh in-process client observation required for live attachment')
    validate_profile_freshness(profile_observation,observation=client_observation,attempt_id=spec['attemptId'],now=current,action='inspectIsolatedRelaunchCurrent')
    directory=Path(evidence_dir);directory.mkdir(parents=True,exist_ok=True)
    if(directory/'session.json').exists():raise FileExistsError('Existing lifecycle session cannot be reseeded')
    binding=dict(schemaVersion=2,owner=owner,createdUtc=now.isoformat().replace('+00:00','Z'),
        manifestSHA256=p.fingerprint(m),proofSHA256=digest(proof),relaunchSpecSHA256=p.sha(raw_bytes(spec)),
        profileReceiptSHA256=digest(profile_observation),initialProofSHA256=spec['initialProofSHA256'],
        settingsEvidencePolicy=proof['settingsEvidencePolicy'],saveTrialAuthorized=False,requireProtectionHeld=True)
    bootstrap.atomic_new(directory/'isolated-relaunch-attachment.json',binding)
    c=Lifecycle(runner,directory,exclusive_desktop=True,log=FreshLog(runner,path=m['runtimeRoot']+'/bin/editor.log'),not_after=cutoff)
    c.session=dict(pid=owner['pid'],startedUtc=owner['startedUtc'],project=PROJECT,fixture=FIXTURE,state='launched',
        isolatedOperationId=m['operationId'],isolatedExecutable=m['executable'],isolatedExecutableSHA256=owner['executableSHA256'],
        isolatedManifestSHA256=p.fingerprint(m),isolatedProofSHA256=digest(proof),isolatedSaveRoot=m['saveRoot'],
        isolatedSaveTrialAuthorized=False,isolatedRequireProtectionHeld=True,
        isolatedRelaunchAttemptId=spec['attemptId'],isolatedRelaunchSpecSHA256=p.sha(raw_bytes(spec)))
    c.persist();return c


def _relaunch_attachment(evidence_dir,m,spec,owner,proof,profile_observation):
    """Validate historical bindings only; grants no current desktop authority."""
    from lifecycle import PROJECT,FIXTURE,validate_session
    directory=Path(evidence_dir)
    binding,_=bootstrap.bounded_json(directory/'isolated-relaunch-attachment.json')
    stored,_=bootstrap.bounded_json(directory/'session.json')
    validate_session(stored)
    created=p.utc(binding.get('createdUtc'));current=p.utc(now_utc())
    if created>current:raise ValueError('Historical attachment cannot be future-dated')
    process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')}
    expected=dict(schemaVersion=2,owner=owner,createdUtc=binding.get('createdUtc'),
        manifestSHA256=p.fingerprint(m),proofSHA256=digest(proof),relaunchSpecSHA256=p.sha(raw_bytes(spec)),
        profileReceiptSHA256=digest(profile_observation),initialProofSHA256=spec.get('initialProofSHA256'),
        settingsEvidencePolicy='initial_native_paths_plus_exact_current_title_and_profile_ancestry',
        saveTrialAuthorized=False,requireProtectionHeld=True)
    if digest(binding)!=digest(expected):raise ValueError('Persisted exact schema2 relaunch attachment changed')
    initial=spec.get('initialProof')
    if not isinstance(initial,dict)or spec.get('initialProofSHA256')!=digest(initial):
        raise ValueError('Historical initial settings provenance changed')
    p.authorize_play(m,initial,process=initial.get('process'),now=p.utc(initial.get('observedAtUtc')))
    authorize_relaunch_play(m,spec,proof,process=process,now=created)
    if (m['project']!=PROJECT or m['fixturePath']!=FIXTURE or
        owner.get('operationId')!=m['operationId']or owner.get('relaunchAttemptId')!=spec.get('attemptId')or
        spec.get('runtimeRoot')!=m['runtimeRoot']or spec.get('profileRoot')!=m['profileRoot']or
        spec.get('saveRoot')!=m['saveRoot']or spec.get('executable')!=m['executable']):
        raise ValueError('Exact existing copied project/profile/owner scope required')
    if (profile_observation.get('operationId')!=m['operationId']or profile_observation.get('attemptId')!=spec['attemptId']or
        profile_observation.get('relaunchSpecSHA256')!=p.sha(raw_bytes(spec))or profile_observation.get('profileRoot')!=m['profileRoot']or
        profile_observation.get('process')!=process or
        not all(profile_observation.get(k)is True for k in('complete','ancestorsVerified','criticalRuntimeVerified','configInventoryVerified','projectProbeVerified'))or
        not validate_historical_profile_time(profile_observation,proof,attempt_id=spec['attemptId'],now=created)):
        raise ValueError('Bound historical current-profile observation required')
    files=file_rows(profile_observation.get('files'));directories(profile_observation.get('directories'),files)
    from pathlib import PureWindowsPath
    fixture='gamesaves/'+PureWindowsPath(FIXTURE).name
    matches=[row for row in files if row['path'].casefold()==fixture.casefold()]
    if len(matches)!=1 or matches[0]['sha256']!=m['fixtureSHA256']or matches[0]['bytes']!=m['fixtureBytes']:
        raise ValueError('Bound historical fixture changed')
    wanted=dict(pid=owner['pid'],startedUtc=owner['startedUtc'],project=PROJECT,fixture=FIXTURE,
        isolatedOperationId=m['operationId'],isolatedExecutable=m['executable'],isolatedExecutableSHA256=owner['executableSHA256'],
        isolatedManifestSHA256=p.fingerprint(m),isolatedProofSHA256=digest(proof),isolatedSaveRoot=m['saveRoot'],
        isolatedSaveTrialAuthorized=False,isolatedRequireProtectionHeld=True,
        isolatedRelaunchAttemptId=spec['attemptId'],isolatedRelaunchSpecSHA256=p.sha(raw_bytes(spec)))
    if stored.get('state')=='closed' or any(stored.get(k)!=v or type(stored.get(k))is not type(v)for k,v in wanted.items()):
        raise ValueError('Persisted cold lifecycle identity/state changed')
    return directory,stored,binding


def load_attached_relaunched(runner,evidence_dir,m,spec,owner,proof,profile_observation,*,exclusive,not_after,desktop_renewal=None):
    """Reconstruct an existing schema2 attachment without launching or loading.

    Welcome/profile/settings observations remain historical at createdUtc.
    Fresh sole-process status and the renewed/stored cutoff are checked now.
    The copy's expired execution deadline is not this cold process's authority.
    Pending mutation reservations remain intact for explicit reconciliation.
    """
    from lifecycle import Lifecycle,FreshLog,PROJECT,FIXTURE,validate_session,same_process
    m=p.validated_manifest(m)
    if exclusive is not True:raise ValueError('Explicit exclusive desktop lease required')
    directory,stored,binding=_relaunch_attachment(evidence_dir,m,spec,owner,proof,profile_observation)
    current=p.utc(now_utc())
    authorized=p.utc(spec['notAfterUtc'])
    if desktop_renewal is not None:
        from isolated_lease import validate_renewal
        authorized=validate_renewal(directory,m,spec,owner,binding,stored,desktop_renewal)
    cutoff=min(p.utc(not_after),authorized,p.utc(stored.get('notAfterUtc')))
    if current>=cutoff:raise ValueError('Explicit cold session authorization expired')
    # No focus, inspect, launch or game operation. Do not consume any existing
    # UIA/input reservation, including an unknown request that still needs review.
    status=runner.request('status',timeout=min(15,(cutoff-current).total_seconds()))
    rows=status.get('editorProcesses')
    if status.get('ok')is not True or not isinstance(rows,list)or len(rows)!=1 or not same_process(rows[0],owner):
        raise ValueError('Fresh sole exact copied process required')
    if p.utc(now_utc())>=cutoff:raise ValueError('Cold session cutoff expired during status observation')
    # Re-read before Lifecycle's normal cutoff persistence. Concurrent state
    # progress is never silently overwritten by the earlier recorded snapshot.
    latest,_=bootstrap.bounded_json(directory/'session.json')
    latest_binding,_=bootstrap.bounded_json(directory/'isolated-relaunch-attachment.json')
    if digest(latest)!=digest(stored) or digest(latest_binding)!=digest(binding):raise ValueError('Persisted cold session changed during observation')
    c=Lifecycle(runner,directory,exclusive_desktop=True,
        log=FreshLog(runner,path=m['runtimeRoot']+'/bin/editor.log'),not_after=cutoff)
    expected_loaded=dict(stored,notAfterUtc=cutoff.isoformat().replace('+00:00','Z'))
    if digest(c.session)!=digest(expected_loaded):raise ValueError('Cold session changed during lifecycle reconstruction')
    if p.utc(now_utc())>=cutoff:raise ValueError('Cold session cutoff expired during lifecycle reconstruction')
    if c.session.get("createdSaveLoadSHA256"):
        from created_save_load import adopt_bound
        return adopt_bound(c)
    return c


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('prepare','launch','observe-plan'))
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--manifest',type=Path)
    parser.add_argument('--initial-proof',type=Path)
    parser.add_argument('--closed-session',type=Path)
    parser.add_argument('--close-receipt',type=Path)
    parser.add_argument('--profile-inventory',type=Path)
    parser.add_argument('--overlays',type=Path)
    parser.add_argument('--project-probe',type=Path)
    parser.add_argument('--attempt-id')
    parser.add_argument('--exclusive-desktop',action='store_true')
    parser.add_argument('--not-after')
    parser.add_argument('--host',default='windows-pc');parser.add_argument('--username',default='user')
    args=parser.parse_args(argv)
    if args.command=='prepare':
        names=['manifest','initial_proof','closed_session','close_receipt','profile_inventory','overlays','project_probe','attempt_id','not_after']
        if not args.exclusive_desktop or any(getattr(args,k)is None for k in names):parser.error('All explicit prepare evidence, attempt ID, lease and cutoff required')
        values={name:bootstrap.bounded_json(getattr(args,name))[0]for name in names[:7]}
        result=prepare(args.directory,values['manifest'],values['initial_proof'],values['closed_session'],values['close_receipt'],values['profile_inventory'],
            overlays=values['overlays'],project_probe=values['project_probe'],attempt_id=args.attempt_id,exclusive=True,not_after=args.not_after)
    elif args.command=='launch':
        spec,raw_hash=bootstrap.bounded_json(args.directory/'spec.json')
        if raw_hash!=p.sha(raw_bytes(spec)):raise ValueError('Prepared spec raw bytes changed')
        if not args.exclusive_desktop or args.not_after!=spec['notAfterUtc']:parser.error('Exact prepared exclusive lease/cutoff required')
        with DesktopRunner(args.host,username=args.username)as runner:result=ColdRelaunch(runner,args.directory).launch(spec)
    else:
        spec,_=bootstrap.bounded_json(args.directory/'spec.json')
        result=dict(action='inspectIsolatedRelaunchCurrent',operationId=spec['operationId'],attemptId=spec['attemptId'],specSHA256=p.sha(raw_bytes(spec)),
            exclusiveDesktop=True,notAfterUtc=spec['notAfterUtc'],requiresExactNewPidStart=True,
            freshNativeRootBaseSaveRequired=True,freshNativeSettingsReadVerified=False,saveTrialAuthorized=False)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()


def validate_recorded_relaunch_attachment(m,spec,owner,proof,profile_observation,binding,stored):
    """Validate historical bindings only; grants no current desktop authority."""
    from lifecycle import PROJECT,FIXTURE,validate_session
    validate_session(stored)
    created=p.utc(binding.get('createdUtc'));current=p.utc(now_utc())
    if created>current:raise ValueError('Historical attachment cannot be future-dated')
    process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')}
    expected=dict(schemaVersion=2,owner=owner,createdUtc=binding.get('createdUtc'),
        manifestSHA256=p.fingerprint(m),proofSHA256=digest(proof),relaunchSpecSHA256=p.sha(raw_bytes(spec)),
        profileReceiptSHA256=digest(profile_observation),initialProofSHA256=spec.get('initialProofSHA256'),
        settingsEvidencePolicy='initial_native_paths_plus_exact_current_title_and_profile_ancestry',
        saveTrialAuthorized=False,requireProtectionHeld=True)
    if digest(binding)!=digest(expected):raise ValueError('Persisted exact schema2 relaunch attachment changed')
    initial=spec.get('initialProof')
    if not isinstance(initial,dict)or spec.get('initialProofSHA256')!=digest(initial):
        raise ValueError('Historical initial settings provenance changed')
    p.authorize_play(m,initial,process=initial.get('process'),now=p.utc(initial.get('observedAtUtc')))
    authorize_relaunch_play(m,spec,proof,process=process,now=created)
    if (m['project']!=PROJECT or m['fixturePath']!=FIXTURE or
        owner.get('operationId')!=m['operationId']or owner.get('relaunchAttemptId')!=spec.get('attemptId')or
        spec.get('runtimeRoot')!=m['runtimeRoot']or spec.get('profileRoot')!=m['profileRoot']or
        spec.get('saveRoot')!=m['saveRoot']or spec.get('executable')!=m['executable']):
        raise ValueError('Exact existing copied project/profile/owner scope required')
    if (profile_observation.get('operationId')!=m['operationId']or profile_observation.get('attemptId')!=spec['attemptId']or
        profile_observation.get('relaunchSpecSHA256')!=p.sha(raw_bytes(spec))or profile_observation.get('profileRoot')!=m['profileRoot']or
        profile_observation.get('process')!=process or
        not all(profile_observation.get(k)is True for k in('complete','ancestorsVerified','criticalRuntimeVerified','configInventoryVerified','projectProbeVerified'))or
        not validate_historical_profile_time(profile_observation,proof,attempt_id=spec['attemptId'],now=created)):
        raise ValueError('Bound historical current-profile observation required')
    files=file_rows(profile_observation.get('files'));directories(profile_observation.get('directories'),files)
    from pathlib import PureWindowsPath
    fixture='gamesaves/'+PureWindowsPath(FIXTURE).name
    matches=[row for row in files if row['path'].casefold()==fixture.casefold()]
    if len(matches)!=1 or matches[0]['sha256']!=m['fixtureSHA256']or matches[0]['bytes']!=m['fixtureBytes']:
        raise ValueError('Bound historical fixture changed')
    wanted=dict(pid=owner['pid'],startedUtc=owner['startedUtc'],project=PROJECT,fixture=FIXTURE,
        isolatedOperationId=m['operationId'],isolatedExecutable=m['executable'],isolatedExecutableSHA256=owner['executableSHA256'],
        isolatedManifestSHA256=p.fingerprint(m),isolatedProofSHA256=digest(proof),isolatedSaveRoot=m['saveRoot'],
        isolatedSaveTrialAuthorized=False,isolatedRequireProtectionHeld=True,
        isolatedRelaunchAttemptId=spec['attemptId'],isolatedRelaunchSpecSHA256=p.sha(raw_bytes(spec)))
    if stored.get('state')=='closed' or any(stored.get(k)!=v or type(stored.get(k))is not type(v)for k,v in wanted.items()):
        raise ValueError('Persisted cold lifecycle identity/state changed')
    return stored,binding


#!/usr/bin/env python3
"""Explicit cold copied-editor launch, fresh Welcome proof, and fixture loading.

Import is offline. launch creates a unique no-replay reservation. observe-and-load
can inspect a confirmed launch without launching again. Schema 2 permits only
protected gameplay under the inherited settings-path policy, never a save trial.
There is no unlock, save, kill, personal restore, or automatic input retry.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import uuid

import client
import isolated_bootstrap as bootstrap
import isolated_lifecycle as bridge
import isolated_prepare as initial
import isolated_profile as profile
import isolated_relaunch as cold
import isolated_persistence as persistence
import lifecycle
import save_snapshot


def now_utc():
    return datetime.now(timezone.utc)


def load_small(path):
    path = initial.no_local_symlinks(Path(path))
    if not path.is_file() or not 0 < path.stat().st_size <= cold.MAX_SPEC_BYTES:
        raise ValueError('Bounded regular local evidence required')
    value, _ = bootstrap.bounded_json(path)
    if not isinstance(value, dict):
        raise ValueError('Object evidence required')
    return value


def lease(exclusive, cutoff):
    if exclusive is not True or profile.utc(cutoff) <= now_utc():
        raise ValueError('Explicit renewed exclusive desktop lease and future UTC cutoff required')
    return initial.remaining(cutoff)


def read_life(runner, directory, m, cutoff, timeout):
    seconds = min(client.positive_seconds(timeout), initial.remaining(cutoff))
    life = lifecycle.Lifecycle(runner, directory, log=lifecycle.FreshLog(runner, path=m['runtimeRoot']+'/bin/editor.log'), not_after=cutoff)
    life.deadline = time.monotonic()+seconds
    return life


def absent(life):
    status = life.request('status')
    if status.get('editorProcesses') != []:
        raise ValueError('Any editor presence blocks cold preparation')
    return status


def observe_overlay_script(m):
    """Read only the shared/library/preset config pairs and fixed verification probe."""
    profile.validate_manifest(m)
    paths = [m['runtimeRoot']+'/'+name for name in cold.ALL_OVERLAYS]+[cold.PROBE]
    if any("'" in path for path in paths):
        raise ValueError('Ambiguous fixed native path')
    entries = '\n'.join("$rows+=ReadFile '%s' '%s'" % (path, name)
                        for path, name in zip(paths[:-1], cold.ALL_OVERLAYS))
    return r"""$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function Ancestors([string]$path){$cursor=[IO.Path]::GetFullPath($path);while($cursor){if([IO.File]::Exists($cursor) -or [IO.Directory]::Exists($cursor)){if(([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint)){throw 'reparse_ancestor'}};$cursor=[IO.Path]::GetDirectoryName($cursor)}}
function ReadFile([string]$path,[string]$name){
 Ancestors $path
 if([IO.Directory]::Exists($path)){throw 'regular_file_required'}
 if(![IO.File]::Exists($path)){return}
 $before=Get-Item -LiteralPath $path -Force
 if($before.Length -le 0 -or $before.Length -gt 4194304){throw 'bounded_regular_config_or_probe_required'}
 $hash=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
 $after=Get-Item -LiteralPath $path -Force
 if($before.Length -ne $after.Length -or $before.LastWriteTimeUtc.Ticks -ne $after.LastWriteTimeUtc.Ticks){throw 'file_changed_while_hashing'}
 return @{path=$name;bytes=[long]$after.Length;sha256=$hash;regular=$true;reparsePoint=$false}
}
if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'editor_present'}
$rows=@()
ENTRIES
$probeRows=@(ReadFile 'PROBE' 'probe.ws')
$probe=@{path='PROBE';present=($probeRows.Count -eq 1)}
if($probeRows.Count -eq 1){$probe.sha256=$probeRows[0].sha256;$probe.bytes=$probeRows[0].bytes}
if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'editor_appeared'}
[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false)
@{overlays=@($rows);projectProbe=$probe;editorAbsent=$true}|ConvertTo-Json -Depth 6 -Compress
""".replace('ENTRIES', entries).replace('PROBE', cold.PROBE)


def personal(life, expected, baseline, directory, name):
    result = initial.compare_personal(expected, persistence.inspect_saves(life, save_snapshot.SOURCE))
    result['personalSnapshot'] = baseline
    bootstrap.atomic_new(Path(directory)/name, result)
    return result


def record_failure(directory, stage, error):
    bootstrap.atomic_new(Path(directory)/('failure-'+uuid.uuid4().hex+'.json'),
        dict(schemaVersion=1, stage=stage, error=str(error)[:4096],
             exceptionType=type(error).__name__, noAutomaticRetry=True,
             forcedTermination=False, observedAtUtc=now_utc().isoformat()))


def launch_attempt(runner, directory, m, initial_proof, closed_session, close_result,
                   personal_snapshot, *, attempt_id, exclusive, cutoff, timeout=600, crash_evidence=None, absence_evidence=None):
    """New local and remote reservation, exact baseline checks, one launch only."""
    lease(exclusive, cutoff)
    cutoff = profile.utc(cutoff).isoformat().replace('+00:00', 'Z')
    client.validate_id(attempt_id)
    if attempt_id == m['operationId']:
        raise ValueError('Relaunch needs a distinct attempt UUID')
    # Complete local backup validation precedes every remote operation.
    expected, baseline = initial.personal_snapshot_expected(personal_snapshot)
    profile.validate_manifest(m)
    profile.authorize_play(m, initial_proof, process=initial_proof.get('process'),
                           now=profile.utc(initial_proof.get('observedAtUtc')))
    if sum(value is not None for value in (close_result, crash_evidence, absence_evidence)) != 1:
        raise ValueError('Exactly one normal-close, native-crash or observed-absence receipt required')
    if absence_evidence is not None:
        cold.validate_absent_receipt(m, closed_session, absence_evidence, now=now_utc())
        termination_kind = 'observed_absent'
    elif crash_evidence is not None:
        cold.validate_crash_receipt(m, closed_session, crash_evidence, now=now_utc())
        termination_kind = 'native_crash'
    else:
        if closed_session.get('state') != 'closed' or not isinstance(close_result, dict) or close_result.get('cleanCloseVerified') is not True:
            raise ValueError('Exact prior normal-close evidence required')
        termination_kind = 'normal_close'
    directory = initial.no_local_symlinks(Path(directory))
    directory.mkdir(parents=True, exist_ok=False)
    preparation=dict(schemaVersion=1,
        phase='reserved', operationId=m['operationId'], attemptId=attempt_id,
        manifestSHA256=profile.fingerprint(m), initialProofSHA256=cold.digest(initial_proof),
        previousSessionSHA256=cold.digest(closed_session), priorTermination=termination_kind,
        personalSnapshot=baseline, exclusiveDesktop=True, notAfterUtc=cutoff)
    if absence_evidence is not None:preparation['absenceEvidenceSHA256']=cold.digest(absence_evidence)
    elif crash_evidence is not None:preparation['crashEvidenceSHA256']=cold.digest(crash_evidence)
    else:preparation['closeResultSHA256']=cold.digest(close_result)
    bootstrap.atomic_new(directory/'preparation-attempt.json',preparation)
    stage = 'prelaunch_observation'
    try:
        life = read_life(runner, directory/'read-only', m, cutoff, timeout)
        status = absent(life)
        if absence_evidence is not None:
            termination = absence_evidence
            bootstrap.atomic_new(directory/'observed-absence.json', termination)
        elif crash_evidence is None:
            termination = cold.close_evidence(m, closed_session, close_result, status, observed_at=now_utc())
            bootstrap.atomic_new(directory/'normal-close.json', termination)
        else:
            termination=crash_evidence
            bootstrap.atomic_new(directory/'native-crash.json',termination)
        personal(life, expected, baseline, directory, 'personal-before-launch.json')
        observed = persistence.read_json(life, observe_overlay_script(m))
        if observed.get('editorAbsent') is not True:
            raise ValueError('No-editor overlay observation required')
        inventory_started = time.monotonic()
        inventory = life.request('inspectIsolatedRelaunch', operationId=m['operationId'], attemptId=attempt_id,
                                 exclusiveDesktop=True, notAfterUtc=cutoff)
        inventory_received = time.monotonic()
        inventory_observation = cold.observe_profile_inventory(inventory, attempt_id=attempt_id,
            received_at=now_utc(), request_started=inventory_started, received_monotonic=inventory_received)
        bootstrap.atomic_new(directory/'owned-profile-before-launch.json', inventory)
        bootstrap.atomic_new(directory/'owned-profile-client-observation.json', inventory_observation.receipt())
        bootstrap.atomic_new(directory/'runtime-overlays-and-probe.json', observed)
        # The potentially slow inventory is followed by a second exact personal
        # comparison. No old snapshot is labelled current after that IO.
        personal(life, expected, baseline, directory, 'personal-at-launch.json')
        absent(life)
        lease(exclusive, cutoff)
        plan = cold.prepare(directory, m, initial_proof, closed_session, termination, inventory,
            overlays=observed['overlays'], project_probe=observed['projectProbe'],
            attempt_id=attempt_id, exclusive=True, not_after=cutoff, now=now_utc(),
            client_observation=inventory_observation)
        bootstrap.atomic_new(directory/'launch-plan.json', plan)
        spec = load_small(directory/'spec.json')
        stage = 'remote_spec_staging'
        initial.stage_directory(runner, plan['remoteDirectory'], cutoff)
        data = cold.raw_bytes(spec)
        record = dict(destination=plan['remoteDirectory']+'/spec.json',
            temporary=plan['remoteDirectory']+'/spec.json.'+uuid.uuid4().hex+'.tmp',
            sha256=profile.sha(data), phase='reserved')
        bootstrap.atomic_new(directory/'spec-upload-attempt.json', record)
        initial.upload_new(runner, data, record, cutoff)
        bootstrap.atomic_new(directory/'spec-upload-complete.json', record)
        stage = 'launch'
        owner = cold.ColdRelaunch(runner, directory).launch(spec,
                    timeout=min(60, initial.remaining(cutoff)))
        return dict(phase='launched_welcome_pending', owner=owner, attemptId=attempt_id,
                    saveTrialAuthorized=False, visualReviewed=False, noReplay=True)
    except Exception as error:
        record_failure(directory, stage, error)
        raise


def accepted_launch(directory, m):
    spec = load_small(Path(directory)/'spec.json')
    if profile.sha((Path(directory)/'spec.json').read_bytes()) != profile.sha(cold.raw_bytes(spec)):
        raise ValueError('Prepared spec raw bytes changed')
    if spec.get('operationId') != m['operationId'] or spec.get('manifestSHA256') != profile.fingerprint(m):
        raise ValueError('Exact adopted runtime required')
    owner = load_small(Path(directory)/'launched.json')
    response = load_small(Path(directory)/'launch-response.json')
    if cold.accept_response(spec, response) != owner:
        raise ValueError('Confirmed one-shot launch response differs from recorded owner')
    return spec, owner


def observe_and_load(runner, directory, m, personal_snapshot, *, exclusive, cutoff,
                     observation_id=None, timeout=600, load_timeout=600, return_lifecycle=False, before_fixture_load=None, created_save=None):
    """Fresh proof and one loader attempt; never submits a launch request.

    return_lifecycle=True retains the exact attached schema2 Lifecycle for a
    caller's subsequent protected tests, within the same live runner context.
    This does not authorize reconstructing it later from schema1 attachments.
    """
    lease(exclusive, cutoff)
    cutoff = profile.utc(cutoff).isoformat().replace('+00:00', 'Z')
    directory = initial.no_local_symlinks(Path(directory))
    spec, owner = accepted_launch(directory, m)
    if profile.utc(cutoff) != profile.utc(spec['notAfterUtc']):
        raise ValueError('Exact prepared renewed cutoff required; no silent extension')
    # Any attachment/project attempt needs reconciliation, not session reseeding.
    if (directory/'lifecycle').exists():
        raise FileExistsError('Lifecycle already attempted; inspect/resume existing session')
    expected, baseline = initial.personal_snapshot_expected(personal_snapshot)
    prior = load_small(directory/'preparation-attempt.json')
    if baseline != prior.get('personalSnapshot'):
        raise ValueError('Same explicit immutable personal baseline required')
    observation_id = observation_id or uuid.uuid4().hex
    client.validate_id(observation_id)
    out = directory/'observations'/observation_id
    out.mkdir(parents=True, exist_ok=False)
    bootstrap.atomic_new(out/'observation-attempt.json', dict(schemaVersion=1, phase='reserved',
        owner=owner, specSHA256=profile.sha(cold.raw_bytes(spec)), personalSnapshot=baseline,
        exclusiveDesktop=True, notAfterUtc=cutoff, launchReplayPermitted=False))
    stage = 'welcome_observation'
    try:
        life = read_life(runner, out/'read-only', m, cutoff, timeout)
        life.session = dict(pid=owner['pid'], startedUtc=owner['startedUtc'], state='launched')
        while True:
            status = life.request('status')
            if not any(lifecycle.same_process(row, owner) for row in status.get('editorProcesses', [])):
                raise ValueError('Confirmed copied editor exited; no relaunch')
            if initial.launch.observe_welcome(owner, status)['welcomeObserved']:
                break
            time.sleep(min(.25, life.remaining()))
        personal(life, expected, baseline, out, 'personal-before-observation.json')
        raw, snapshot = persistence.native_log_snapshot(life, m['runtimeRoot']+'/bin/editor.log')
        with (out/'editor.raw.log').open('xb') as stream:
            stream.write(raw)
        bootstrap.atomic_new(out/'native-log-snapshot.json', snapshot)
        metadata = persistence.read_json(life, initial.process_script(m, owner))
        actual = metadata['process']
        wanted = {k:owner[k] for k in ('pid','startedUtc','executable','executableSHA256')}
        if actual != wanted or metadata['log']['path'] != m['runtimeRoot']+'/bin/editor.log' or metadata['log']['bytes'] < len(raw):
            raise ValueError('Current native process/log differs from confirmed launch')
        bootstrap.atomic_new(out/'process-and-log-metadata.json', metadata)
        current_started = time.monotonic()
        current = life.request('inspectIsolatedRelaunchCurrent', operationId=m['operationId'],
            attemptId=spec['attemptId'], specSHA256=profile.sha(cold.raw_bytes(spec)),
            pid=owner['pid'], startedUtc=owner['startedUtc'], exclusiveDesktop=True,
            notAfterUtc=cutoff)
        current_received = time.monotonic()
        current_observation = cold.observe_profile_inventory(current,attempt_id=spec['attemptId'],
            received_at=now_utc(),request_started=current_started,received_monotonic=current_received,
            action='inspectIsolatedRelaunchCurrent')
        bootstrap.atomic_new(out/'owned-profile-current.json', current)
        bootstrap.atomic_new(out/'owned-profile-current-client-observation.json', current_observation.receipt())
        personal(life, expected, baseline, out, 'personal-after-observation.json')
        initial.require_welcome(owner, life.request('status'))
        log = dict(pid=owner['pid'], startedUtc=owner['startedUtc'], path=metadata['log']['path'],
                   sha256=profile.sha(raw), modifiedUtc=metadata['log']['modifiedUtc'], readAfterLaunch=True)
        proof = cold.observe_relaunch(m, spec, owner, native_log=raw.decode('utf-8'),
            log_observation=log, profile_observation=current, observed_at=now_utc(), welcome_only=True, client_observation=current_observation)
        bootstrap.atomic_new(out/'proof.json', proof)
        stage = 'attachment'
        lease(exclusive, cutoff)
        c = cold.attach_relaunched(runner, directory/'lifecycle', m, spec, owner, proof, current,
                                   exclusive=True, not_after=cutoff, client_observation=current_observation)
        if created_save is not None:
            from created_save_load import bind_created_save
            c=bind_created_save(c,m,spec,owner,proof,current,created_save)
        stage = 'project_and_fixture'
        loaded = bridge.open_project_and_load(c, timeout=min(client.positive_seconds(load_timeout), initial.remaining(cutoff)),
                                              before_fixture_load=before_fixture_load)
        result = dict(schemaVersion=1, phase='fixture_loaded_visual_pending', result=loaded,
            process=wanted, observationDirectory=str(out), lifecycleDirectory=str(directory/'lifecycle'),
            settingsEvidencePolicy=proof['settingsEvidencePolicy'], freshNativeSettingsReadVerified=False,
            requireProtectionHeld=True, saveTrialAuthorized=False, automaticSessionBeginPerformed=False,
            visualReviewed=False, diskDurabilityVerified=False)
        bootstrap.atomic_new(out/'result.json', result)
        return (result, c) if return_lifecycle else result
    except Exception as error:
        record_failure(out, stage, error)
        raise


def run_cycle(runner, directory, m, initial_proof, closed_session, close_result,
              personal_snapshot, *, attempt_id, exclusive, cutoff, observation_id=None,
              timeout=600, load_timeout=600, crash_evidence=None, absence_evidence=None, before_fixture_load=None, created_save=None):
    """One cold cycle returning (receipt, live Lifecycle), without closing runner.

    Caller owns runner lifetime, visual review, protected test begin and finish.
    No input test, pause/save lock acquisition, or cleanup occurs implicitly.
    """
    launch_attempt(runner, directory, m, initial_proof, closed_session, close_result,
        personal_snapshot, attempt_id=attempt_id, exclusive=exclusive, cutoff=cutoff, timeout=timeout,crash_evidence=crash_evidence,absence_evidence=absence_evidence)
    return observe_and_load(runner, directory, m, personal_snapshot, exclusive=exclusive,
        cutoff=cutoff, observation_id=observation_id, timeout=timeout,
        load_timeout=load_timeout, return_lifecycle=True, before_fixture_load=before_fixture_load, created_save=created_save)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('launch', 'observe-and-load', 'launch-and-load'))
    parser.add_argument('--copy-directory', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--personal-snapshot', type=Path, required=True)
    parser.add_argument('--initial-proof', type=Path)
    parser.add_argument('--previous-session','--closed-session',dest='closed_session',type=Path)
    parser.add_argument('--close-result', type=Path)
    parser.add_argument('--crash-evidence',type=Path)
    parser.add_argument('--absence-evidence',type=Path)
    parser.add_argument('--attempt-id')
    parser.add_argument('--observation-id')
    parser.add_argument('--exclusive-desktop', action='store_true')
    parser.add_argument('--not-after', required=True)
    parser.add_argument('--timeout', type=float, default=600)
    parser.add_argument('--load-timeout', type=float, default=600)
    parser.add_argument('--host', default='windows-pc')
    parser.add_argument('--username', default='user')
    args = parser.parse_args(argv)
    # Fail before creating transport, even for malformed renewal/local evidence.
    lease(args.exclusive_desktop, args.not_after)
    client.positive_seconds(args.timeout);client.positive_seconds(args.load_timeout)
    if args.command != 'observe-and-load' and (any(v is None for v in (args.initial_proof,args.closed_session,args.attempt_id)) or
            sum(v is not None for v in (args.close_result,args.crash_evidence,args.absence_evidence)) != 1):
        parser.error('Explicit initial proof, previous session, new attempt UUID and exactly one normal-close, native-crash or observed-absence receipt required')
    if args.command=='observe-and-load'and any(v is not None for v in (args.close_result,args.crash_evidence,args.absence_evidence)):
        parser.error('Observation consumes its recorded termination evidence, never substitutes new evidence')
    initial.personal_snapshot_expected(args.personal_snapshot)
    m = initial.adopted_manifest(args.copy_directory)
    if args.command != 'observe-and-load':
        client.validate_id(args.attempt_id)
        values = [load_small(args.initial_proof),load_small(args.closed_session),load_small(args.close_result)if args.close_result else None]
        crash = load_small(args.crash_evidence)if args.crash_evidence else None
        missing = load_small(args.absence_evidence)if args.absence_evidence else None
    else:
        spec, _ = accepted_launch(args.directory, m)
        if profile.utc(args.not_after) != profile.utc(spec['notAfterUtc']):
            raise ValueError('Exact recorded new cutoff required')
    with client.DesktopRunner(args.host, username=args.username) as runner:
        if args.command != 'observe-and-load':
            result = launch_attempt(runner, args.directory, m, *values, args.personal_snapshot,
                attempt_id=args.attempt_id, exclusive=True, cutoff=args.not_after, timeout=args.timeout,crash_evidence=crash,absence_evidence=missing)
        if args.command != 'launch':
            result = observe_and_load(runner, args.directory, m, args.personal_snapshot,
                exclusive=True, cutoff=args.not_after, observation_id=args.observation_id,
                timeout=args.timeout, load_timeout=args.load_timeout)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()

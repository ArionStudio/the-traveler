"""Explicit same-process desktop lease renewal; never renews isolation evidence.

Only an already attached schema2 copied-project Lifecycle may be renewed. The
original session and proof are retained in immutable evidence; no input, focus,
fixture load, launch, save or reservation reset is performed.
"""
from pathlib import Path
import time

import isolated_relaunch as r
import isolated_profile as p
import isolated_bootstrap as bootstrap
from client import validate_id
from lifecycle import owned_main, same_process


def _inspect_process(life,m,owner):
    from isolated_prepare import process_script
    from isolated_persistence import read_json
    return read_json(life,process_script(m,owner))['process']


def validate_renewal(directory,m,spec,owner,binding,stored,receipt):
    """Historical renewal provenance; current process is checked by the loader."""
    if not isinstance(receipt,dict):raise ValueError('Explicit immutable desktop renewal required')
    validate_id(receipt.get('renewalId'))
    on_disk,_=bootstrap.bounded_json(Path(directory)/'desktop-renewals'/f"{receipt['renewalId']}.json")
    if r.digest(receipt)!=r.digest(on_disk):raise ValueError('Desktop renewal differs from its immutable evidence')
    prior=receipt.get('priorSession')
    process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')}
    fixed=dict(schemaVersion=1,kind='same_process_desktop_lease',exclusiveDesktop=True,
        isolationEvidenceRenewed=False,saveTrialAuthorized=False,requireProtectionHeld=True,
        launchPerformed=False,inputPerformed=False,pendingReservationsReset=False,
        operationId=m['operationId'],relaunchAttemptId=spec['attemptId'],process=process,
        manifestSHA256=p.fingerprint(m),relaunchSpecSHA256=p.sha(r.raw_bytes(spec)),
        attachmentSHA256=r.digest(binding))
    keys=set(fixed)|{'renewalId','priorSession','priorSessionSHA256','observedAtUtc','notAfterUtc','projectWindow'}
    if set(receipt)!=keys or any(r.digest(receipt.get(k))!=r.digest(v)for k,v in fixed.items()):
        raise ValueError('Desktop renewal scope/flags changed')
    if not isinstance(prior,dict)or receipt['priorSessionSHA256']!=r.digest(prior):
        raise ValueError('Original session snapshot changed')
    # This narrow helper performs one explicit extension of an original cold
    # lease. Repeated extension chains need a separately reviewed protocol.
    old=p.utc(prior.get('notAfterUtc'));end=p.utc(receipt.get('notAfterUtc'));observed=p.utc(receipt.get('observedAtUtc'))
    if not old<=p.utc(spec['notAfterUtc']) or not end>old or not p.utc(binding['createdUtc'])<=observed<end:
        raise ValueError('Explicit later desktop cutoff required')
    for key in ('pid','startedUtc','project','fixture','isolatedOperationId','isolatedExecutable',
                'isolatedExecutableSHA256','isolatedManifestSHA256','isolatedProofSHA256','isolatedSaveRoot',
                'isolatedSaveTrialAuthorized','isolatedRequireProtectionHeld','isolatedRelaunchAttemptId','isolatedRelaunchSpecSHA256'):
        if r.digest(prior.get(key))!=r.digest(stored.get(key)):raise ValueError('Renewed session identity/protection changed')
    window=receipt.get('projectWindow')
    if not isinstance(window,dict)or owned_main([window],prior)!=window or window.get('enabled')is not True:
        raise ValueError('Owned verification project evidence required')
    return end


def renew_cold_session_lease(life,m,spec,owner,proof,profile_observation,*,exclusive,not_after,renewal_id):
    """Caller explicitly authorizes a later deadline; performs read-only native checks.

    Returns the same Life and a pinned receipt for explicit future reconstruction
    via load_attached_relaunched(...,desktop_renewal=receipt). No historical spec,
    attachment or isolation proof is edited or re-dated.
    """
    validate_id(renewal_id);m=p.validated_manifest(m)
    now=p.utc(r.now_utc());end=p.utc(not_after)
    if exclusive is not True or not life.exclusive or end<=now:raise ValueError('Explicit renewed exclusive desktop lease required')
    directory,stored,binding=r._relaunch_attachment(life.directory,m,spec,owner,proof,profile_observation)
    if r.digest(life.session)!=r.digest(stored)or stored['state'] not in('project_open','fixture_load_started','fixture_loaded','game_closed'):
        raise ValueError('Exact current copied-project session required')
    old=p.utc(stored['notAfterUtc'])
    if not old<=p.utc(spec['notAfterUtc'])or end<=old:raise ValueError('One explicit extension of original cold lease required')
    target=directory/'desktop-renewals'/f'{renewal_id}.json'
    if target.parent.exists() and any(target.parent.iterdir()):
        raise FileExistsError('Desktop renewal already attempted; immutable outcome requires reconciliation')
    process={k:owner[k]for k in('pid','startedUtc','executable','executableSHA256')}
    deadline=life.deadline
    try:
        life.deadline=time.monotonic()+min(60,(end-now).total_seconds())
        actual=_inspect_process(life,m,owner)
        if r.digest(actual)!=r.digest(process):raise ValueError('Fresh copied executable/process bytes changed')
        status=life.runner.request('status',timeout=min(15,life.remaining()))
        rows=status.get('editorProcesses')
        if status.get('ok')is not True or not isinstance(rows,list)or len(rows)!=1 or not same_process(rows[0],owner):
            raise ValueError('Fresh sole exact copied editor required')
        main=owned_main(status.get('windows',[]),stored)
        if not main or main.get('enabled')is not True or main.get('minimized')is True:
            raise ValueError('Fresh owned verification project required; no personal project/focus acquisition')
        current=p.utc(r.now_utc())
        if current>=end or not 0<=(current-now).total_seconds()<=60:raise ValueError('Renewed cutoff/fresh observation expired')
        latest,_=bootstrap.bounded_json(directory/'session.json');latest_binding,_=bootstrap.bounded_json(directory/'isolated-relaunch-attachment.json')
        if r.digest(latest)!=r.digest(stored)or r.digest(latest_binding)!=r.digest(binding)or r.digest(life.session)!=r.digest(stored):
            raise ValueError('Session advanced during renewal; reconcile without overwrite')
        receipt=dict(schemaVersion=1,kind='same_process_desktop_lease',renewalId=renewal_id,
            exclusiveDesktop=True,isolationEvidenceRenewed=False,saveTrialAuthorized=False,requireProtectionHeld=True,
            launchPerformed=False,inputPerformed=False,pendingReservationsReset=False,
            operationId=m['operationId'],relaunchAttemptId=spec['attemptId'],process=process,
            manifestSHA256=p.fingerprint(m),relaunchSpecSHA256=p.sha(r.raw_bytes(spec)),attachmentSHA256=r.digest(binding),
            priorSession=stored,priorSessionSHA256=r.digest(stored),projectWindow=main,
            observedAtUtc=current.isoformat().replace('+00:00','Z'),notAfterUtc=end.isoformat().replace('+00:00','Z'))
        target.parent.mkdir(exist_ok=True)
        bootstrap.atomic_new(target,receipt)
        if p.utc(r.now_utc())>=end:raise ValueError('Renewed cutoff expired during evidence publication')
        latest,_=bootstrap.bounded_json(directory/'session.json')
        latest_binding,_=bootstrap.bounded_json(directory/'isolated-relaunch-attachment.json')
        if r.digest(latest)!=r.digest(stored) or r.digest(latest_binding)!=r.digest(binding) or r.digest(life.session)!=r.digest(stored):
            raise ValueError('Session advanced during renewal evidence publication; no overwrite')
        # Preserve every flag and pending state. The old full session remains in
        # the immutable receipt even if persistence itself has uncertain outcome.
        if p.utc(r.now_utc())>=end:raise ValueError('Renewed cutoff expired before session commit')
        previous_session,previous_cutoff=life.session,life.not_after
        life.session=dict(stored);life.not_after=end
        try:
            life.persist()
        except Exception:
            # Local disk outcome may be unknown. Revoke the proposed live
            # authority; retain evidence and never roll back/retry disk writes.
            life.session,life.not_after=previous_session,previous_cutoff
            raise
        return life,receipt
    finally:
        life.deadline=deadline

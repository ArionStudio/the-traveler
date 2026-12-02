#!/usr/bin/env python3
"""Inspect fresh copied-editor bootstrap logs without inventing silent reads.

Local diagnostic only: missing settings-path output is unknown. Read source bytes
with strict UTF8 decoding (no newline/BOM normalization) so the supplied SHA
remains the actual native file-byte hash. This does not
relax isolated_profile.observe_bootstrap/authorize_play, run Windows, or grant
save/gameplay permission. Inputs require the actual process/log observations.
"""
import re

import isolated_profile as p


def path_field(log,label,expected):
    values=re.findall(r'\[(?:Core|Engine)\] '+re.escape(label)+r":? '([^'\r\n]+)'",log)
    if not values:return dict(status='unobserved',values=[])
    try:matches=all(p.equal_path(value,expected)for value in values)
    except ValueError:matches=False
    return dict(status='matched'if matches else 'conflicting',values=values)


def inspect(m, *, process, native_log, log_observation, observed_at):
    p.validate_manifest(m);p.validate_process(m,process);p.check_deadline(m,observed_at)
    if not isinstance(native_log,str)or len(native_log.encode())>p.MAX_LOG_BYTES:
        raise ValueError('Bounded native bootstrap log required')
    log=log_observation
    if (not isinstance(log,dict)or log.get('pid')!=process['pid']or log.get('startedUtc')!=process['startedUtc']or
        log.get('readAfterLaunch')is not True or not p.equal_path(log.get('path'),m['runtimeRoot']+'/bin/editor.log')or
        log.get('sha256')!=p.sha(native_log.encode())or
        not p.utc(process['startedUtc'])<=p.utc(log.get('modifiedUtc'))<=p.utc(observed_at)):
        raise ValueError('Fresh exact process/log provenance required')
    commands=re.findall(r"\[Engine\] Engine running with command line parameters '([^'\r\n]*)'",native_log)
    command_status='unobserved'if not commands else 'matched'if all(v.strip()=='-forceshadercacheusage'for v in commands)else 'conflicting'
    fields={name:path_field(native_log,name,value)for name,value in {
        'Root path':m['runtimeRoot'],'Base path':m['runtimeRoot']+'/bin','Save directory set to':m['saveRoot']}.items()}
    settings={}
    for filename in ['editoruser.settings','profile.settings']:
        values=re.findall(r"CreateFile failed to open '([^'\r\n]*[\\/]"+re.escape(filename)+r")' for reading",native_log)
        matches=True
        for value in values:
            try:matches=matches and p.equal_path(value,m['profileRoot']+'/'+filename)
            except ValueError:matches=False
        settings[filename]=dict(status='unobserved'if not values else 'matched_read_failure'if matches else 'conflicting',
            values=values,successfulReadVerified=False,
            reason='silent_success_or_no_read_unproved'if not values else 'native_failed_read_path_observed')
    native_paths=command_status=='matched'and all(v['status']=='matched'for v in fields.values())
    settings_paths=all(v['status']=='matched_read_failure'for v in settings.values())
    return dict(schemaVersion=1,manifestSHA256=p.fingerprint(m),process=dict(process),
        observedAtUtc=p.utc(observed_at).isoformat().replace('+00:00','Z'),nativeLogSHA256=p.sha(native_log.encode()),
        logObservation=dict(log),commandStatus=command_status,paths=fields,settings=settings,
        nativePathsObserved=native_paths,settingsPathsObserved=settings_paths,
        strictPathEvidenceAvailable=native_paths and settings_paths,
        nativeBootstrapAuthorized=False,personalIntegrityVerified=False,
        gameplayAuthorized=False,saveTrialAuthorized=False,diskDurabilityVerified=False)

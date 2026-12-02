"""Read-only pre-load minimum gate using exact owned-profile observations."""
import json
import re
import base64
import uuid

import minimum_graphics as minimum


def verify_observation(directory, result, session, low):
    # The low helper supplies the fresh, exact-process, bounded native read.
    # This verifier adds all minimum selectors, including the supported AA Off
    # choice, without changing the earlier frozen FXAA receipts or helper.
    import fxaa_hassetup_gate as evidence
    ident = result.get('observationId')
    if not isinstance(ident, str) or not re.fullmatch('[0-9a-f]{32}', ident):
        raise ValueError('Exact returned minimum observation required')
    settings = 'post-project-minimum-'+ident+'.settings'
    receipt = 'post-project-minimum-gate-'+ident+'.json'
    if result.get('settingsArtifact') != settings or result.get('receiptArtifact') != receipt:
        raise ValueError('Exact minimum observation artifact pair required')
    if (result.get('operationId') != low.OPERATION or type(result.get('pid')) is not int or
        result['pid'] != session.get('pid') or result.get('startedUtc') != session.get('startedUtc')):
        raise ValueError('Exact minimum observation process binding required')
    stored = json.loads(evidence._read(directory, receipt, 131072))
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    if canonical(stored) != canonical(result):
        raise ValueError('Minimum receipt changed')
    raw = evidence._read(directory, settings, minimum.MAX_SETTINGS)
    if (type(result.get('settingsBytes')) is not int or len(raw) != result['settingsBytes'] or
        minimum.digest(raw) != result.get('settingsSHA256')):
        raise ValueError('Minimum settings bytes changed')
    if result.get('fixtureLoadAllowed') is not True or result.get('minimumSelectorsVerified') is not True:
        raise ValueError('Native minimum observation required')
    xml = low.XML.read_bytes()
    if minimum.digest(xml) != result.get('xmlSHA256'):
        raise ValueError('Native definition changed')
    values = minimum.minimum_values(xml)
    parser = minimum.parse_settings(raw)
    bad = [(s,k) for (s,k),v in values.items() if not minimum.equivalent(parser.get(s,k,fallback=None),v)]
    if bad:
        raise ValueError('Minimum selectors missing or contradictory: '+str(bad))
    if parser.get('Hidden', 'HasSetup', fallback=None) != 'true':
        raise ValueError('Owned setup state required')
    return dict(result, minimumPersistedVerified=True, antiAliasingOffPersistedVerified=True,
                minimumSelectorCount=len(values), hasSetupPersistedVerified=True,
                evidenceSelection='exact_returned_observation_id_sha_and_artifact_pair',
                nativeAdapterVerified=False, minimumResolutionVerified=False,
                fpsMeasured=False, completeInMemoryPresetVerified=False,
                engineConfigGetterVerified=False)


def gate(life):
    import low_preset_gate as low
    import isolated_bootstrap as bootstrap
    import isolated_persistence as persistence
    session = dict(life.session)
    if (session.get('state') != 'project_open' or session.get('isolatedOperationId') != low.OPERATION or
        session.get('isolatedSaveRoot') != low.ROOT+'/gamesaves'):
        raise ValueError('Exact owned project-open state required')
    xml = low.XML.read_bytes()
    minimum.minimum_values(xml)
    low._owner(life, session)
    script = r"""$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$p='PATH'
$a=$p;while($a){if(([IO.File]::Exists($a) -or [IO.Directory]::Exists($a)) -and (([IO.File]::GetAttributes($a) -band [IO.FileAttributes]::ReparsePoint) -ne 0)){throw 'reparse_ancestor'};$a=[IO.Path]::GetDirectoryName($a)}
$before=Get-Item -LiteralPath $p -Force
if($before.PSIsContainer -or $before.Length -le 0 -or $before.Length -gt 65536){throw 'bounded_regular_settings_required'}
$raw=[IO.File]::ReadAllBytes($p);$after=Get-Item -LiteralPath $p -Force
if($raw.Length -ne $before.Length -or $before.Length -ne $after.Length -or $before.LastWriteTimeUtc.Ticks -ne $after.LastWriteTimeUtc.Ticks){throw 'settings_changed_during_read'}
@{path=$p;bytes=$raw.Length;data=[Convert]::ToBase64String($raw)}|ConvertTo-Json -Compress
""".replace('PATH',low.ROOT+'/editoruser.settings')
    observed = persistence.read_json(life, script)
    if not isinstance(observed, dict) or observed.get('path') != low.ROOT+'/editoruser.settings':
        raise ValueError('Exact owned minimum profile required')
    raw = base64.b64decode(observed['data'],validate=True)
    if type(observed.get('bytes')) is not int or len(raw) != observed['bytes']:
        raise ValueError('Exact minimum observation size required')
    result = minimum.compare_settings(xml,raw)
    low._owner(life,session)
    if low.XML.read_bytes() != xml:
        raise ValueError('Native minimum definition changed during read')
    ident = uuid.uuid4().hex
    result.update(state='post_project_minimum_persisted_values_checked',
                  pid=session['pid'],startedUtc=session['startedUtc'],operationId=low.OPERATION,
                  fixtureLoadAllowed=result['minimumSelectorsVerified'],observationId=ident,
                  settingsArtifact='post-project-minimum-'+ident+'.settings',
                  receiptArtifact='post-project-minimum-gate-'+ident+'.json')
    with (life.directory/result['settingsArtifact']).open('xb') as f:f.write(raw)
    bootstrap.atomic_new(life.directory/result['receiptArtifact'],result)
    reviewed = verify_observation(life.directory, result, session, low)
    low._owner(life, session)
    low._authorized(life)
    reviewed['combinedReceiptArtifact'] = 'post-project-minimum-verified-'+result['observationId']+'.json'
    bootstrap.atomic_new(life.directory/reviewed['combinedReceiptArtifact'], reviewed)
    return reviewed

"""Read-only pre-fixture Low+FXAA+HasSetup gate, tied to one exact observation.

Use gate(life) as before_fixture_load. It does not choose files by mtime, modify
settings, send input, or claim a complete in-memory preset or driver diagnosis.
"""
import configparser
import hashlib
import json
from pathlib import Path
import re

import low_preset_gate as low


def _read(directory, filename, limit):
    path = Path(directory)/filename
    for ancestor in (path, *path.parents):
        if ancestor.is_symlink():
            raise ValueError('Symlink evidence forbidden')
    if not path.is_file() or not 0 < path.stat().st_size <= limit:
        raise ValueError('Bounded regular evidence file required')
    with path.open('rb') as stream:
        raw = stream.read(limit+1)
    if not 0 < len(raw) <= limit:
        raise ValueError('Evidence size changed or exceeded bound')
    return raw


def verify_observation(directory, result, session):
    ident = result.get('observationId')
    if not isinstance(ident, str) or not re.fullmatch('[0-9a-f]{32}', ident):
        raise ValueError('Exact returned observation ID required')
    names = dict(settingsArtifact='post-project-low-'+ident+'.settings',
                 receiptArtifact='post-project-low-gate-'+ident+'.json')
    if any(result.get(k) != v for k, v in names.items()):
        raise ValueError('Exact observation artifact names required')
    if (result.get('operationId') != low.OPERATION or
            type(result.get('pid')) is not int or result['pid'] != session.get('pid') or
            result.get('startedUtc') != session.get('startedUtc')):
        raise ValueError('Exact observation process binding required')
    stored = json.loads(_read(directory, names['receiptArtifact'], 131072))
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    if canonical(stored) != canonical(result):
        raise ValueError('Stored receipt differs from returned observation')
    raw = _read(directory, names['settingsArtifact'], low.MAX_SETTINGS)
    if (type(result.get('settingsBytes')) is not int or len(raw) != result['settingsBytes'] or
            hashlib.sha256(raw).hexdigest() != result.get('settingsSHA256')):
        raise ValueError('Exact settings observation hash and size required')
    if result.get('fixtureLoadAllowed') is not True or result.get('persistedLowSelectorsVerified') is not True:
        raise ValueError('Approved persisted Low selectors required')
    recomputed = low.compare(low.XML.read_bytes(), raw)
    if (not recomputed['persistedLowSelectorsVerified'] or
            recomputed['xmlSHA256'] != result.get('xmlSHA256')):
        raise ValueError('Saved selectors or exact preset definition changed')
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    parser.optionxform = str
    parser.read_string(raw.decode('utf-8-sig'))
    if parser.defaults():
        raise ValueError('INI inheritance cannot prove persisted settings')
    if parser.get('PostProcess', 'AAMode', fallback=None) != '1':
        raise ValueError('Persisted FXAA required')
    if parser.get('Hidden', 'HasSetup', fallback=None) != 'true':
        raise ValueError('Persisted HasSetup=true required')
    return dict(result, fxaaPersistedVerified=True, hasSetupPersistedVerified=True,
                evidenceSelection='exact_returned_observation_id_sha_and_artifact_pair',
                settingsArtifactSHA256=hashlib.sha256(raw).hexdigest(),
                nativeSettingsUIActionVerified=False, setupResetCauseProven=False,
                crashCauseProven=False, completeInMemoryPresetVerified=False,
                engineConfigGetterVerified=False)


def gate(life):
    import isolated_bootstrap as bootstrap
    session = dict(life.session)
    result = low.gate(life)
    reviewed = verify_observation(life.directory, result, session)
    low._owner(life, session)
    low._authorized(life)
    reviewed['combinedReceiptArtifact'] = 'post-project-low-fxaa-hassetup-gate-'+result['observationId']+'.json'
    bootstrap.atomic_new(life.directory/reviewed['combinedReceiptArtifact'], reviewed)
    return reviewed

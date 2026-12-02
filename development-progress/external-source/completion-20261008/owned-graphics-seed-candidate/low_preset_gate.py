"""Read-only persisted Low-preset evidence; never writes Windows settings/input.

The XML is the exact captured copied-runtime definition. Present contradictions
fail except the named XML-proven disabled-SSAO option; absent inherited keys are unobserved, not active runtime proof. The gate
requires all dangerous RT/water/grass/foliage/LOD selectors to be persisted Low.
"""
import base64
import configparser
from decimal import Decimal, InvalidOperation
import hashlib
from pathlib import Path
import re
import uuid
import xml.etree.ElementTree as ET

BASE = Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
XML = BASE/'runtime-config-graphics/r4game__user_config_matrix__pc__graphics.xml'
OPERATION = '568ae3db125749a98cd6387147e5eaf9'
ROOT = 'C:/Users/user/Documents/TheTraveler-Verification-'+OPERATION
MAX_SETTINGS = 65536
CRITICAL = {
    ('Rendering/RT', 'EnableRT'), ('Rendering/RT', 'EnableRtRadiance'),
    ('Rendering/RT', 'Shadows'), ('Rendering/RT', 'RTAOEnabled'),
    ('Rendering', 'GlobalOceanTesselationFactor'), ('Rendering', 'GrassDensity'),
    ('Rendering/SpeedTree', 'GrassRingSize'),
    ('Rendering/SpeedTree', 'FoliageShadowDistanceScale'),
    ('Rendering/SpeedTree', 'FoliageDistanceScale'),
    ('Rendering/SpeedTree', 'GrassDistanceScale'),
    ('Foliage', 'MaxVisibilityDepth'), ('LevelOfDetail', 'DecalsHideDistance'),
    ('Rendering', 'MeshLODDistanceScale'),
}


def value(raw):
    """Normalize finite numeric serialization, never bool/string coercion."""
    if not isinstance(raw, str) or len(raw) > 256:
        raise ValueError('Bounded scalar setting required')
    if re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?[fF]?', raw):
        try:
            number = Decimal(raw.rstrip('fF'))
            if number.is_finite():
                return number
        except InvalidOperation:
            pass
    return raw


def expand_low(xml_bytes):
    if not isinstance(xml_bytes, bytes) or not 0 < len(xml_bytes) <= 131072:
        raise ValueError('Bounded exact XML bytes required')
    if b'<!DOCTYPE' in xml_bytes or b'<!ENTITY' in xml_bytes:
        raise ValueError('External XML declarations forbidden')
    root = ET.fromstring(xml_bytes)
    groups = [g for g in root.findall('Group') if g.get('id') == 'Graphics']
    if len(groups) != 1:
        raise ValueError('Unique Graphics group required')
    group = groups[0]
    presets = [p for p in group.findall('./PresetsArray/Preset') if p.get('id') == '0']
    if len(presets) != 1 or presets[0].get('displayName') != 'low':
        raise ValueError('Exact Low preset required')
    variables = {}
    for var in group.findall('./VisibleVars/Var'):
        ident = var.get('id')
        if not ident or not ident.startswith('Virtual_'):
            continue  # Repeated presentation Separator IDs are valid stock XML.
        if ident in variables:
            raise ValueError('Duplicate variable definition')
        variables[ident] = var
    result = {}
    exceptions = []
    visited = 0

    def expand(entry, ancestors=()):
        nonlocal visited
        visited += 1
        if visited > 256 or len(ancestors) > 8:
            raise ValueError('Bounded preset expansion required')
        section, key, expected = entry.get('overrideGroup', 'Graphics'), entry.get('varId'), entry.get('value')
        if not section or not key or expected is None:
            raise ValueError('Malformed preset entry')
        if key.startswith('Virtual_'):
            var = variables.get(key)
            if var is None or key in ancestors:
                raise ValueError('Unknown/cyclic virtual option')
            options = var.findall('./OptionsArray/Option')
            selected = [o for o in options if o.get('id') == expected]
            # XML declares bool-valued SSR as option0/1, each with one scalar.
            if not selected and key == 'Virtual_SSREnabled' and expected in ('false', 'true'):
                selected = [o for o in options if len(o.findall('Entry')) == 1 and
                            o.find('Entry').get('varId') == 'SSREnabled' and
                            o.find('Entry').get('value') == expected]
            if len(selected) != 1:
                raise ValueError('Unique virtual option required')
            entries = selected[0].findall('Entry')
            if not entries:
                raise ValueError('Nonempty option mapping required')
            for child in entries:
                expand(child, ancestors+(key,))
            return
        pair = section, key
        if pair in result and value(result[pair]) != value(expected):
            raise ValueError('Contradictory duplicate expanded key')
        result[pair] = expected

    for entry in presets[0].findall('Entry'):
        expand(entry)
    if not CRITICAL <= result.keys():
        raise ValueError('Critical Low selectors missing from XML')
    return result, exceptions



def ssao_disabled_option_proven(xml_bytes):
    """Prove the exception's meaning from the same bounded native XML."""
    root = ET.fromstring(xml_bytes)  # expand_low already validates these bytes.
    variants = root.findall("./Group[@id='Graphics']/VisibleVars/Var[@id='SSAOEnabled']")
    if len(variants) != 1 or variants[0].get('overrideGroup') != 'PostProcess':
        return False
    options = variants[0].findall("./OptionsArray/Option[@id='0']")
    if len(options) != 1 or options[0].get('displayName') != 'panel_mainmenu_option_value_off':
        return False
    entries = options[0].findall('Entry')
    return (len(entries) == 1 and entries[0].get('overrideGroup') == 'PostProcess' and
            entries[0].get('varId') == 'SSAOEnabled' and entries[0].get('value') == '0')


def compare(xml_bytes, settings_bytes):
    if not isinstance(settings_bytes, bytes) or not 0 < len(settings_bytes) <= MAX_SETTINGS:
        raise ValueError('Bounded settings bytes required')
    expected, exceptions = expand_low(xml_bytes)
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    parser.optionxform = str
    parser.read_string(settings_bytes.decode('utf-8-sig'))
    if parser.defaults():
        raise ValueError('INI DEFAULT inheritance is not native persisted-section evidence')
    matched, missing, differences = [], [], []
    for (section, key), wanted in sorted(expected.items()):
        actual = parser.get(section, key, fallback=None)
        row = dict(section=section, key=key, expected=wanted, observed=actual)
        if actual is None:
            missing.append(row)
        elif value(actual) == value(wanted):
            matched.append(row)
        else:
            differences.append(row)
    blocking = []
    disabled_ssao_proven = ssao_disabled_option_proven(xml_bytes)
    for row in differences:
        if (disabled_ssao_proven and row['section'] == 'PostProcess' and
                row['key'] == 'SSAOEnabled' and row['expected'] == '3' and row['observed'] == '0'):
            exceptions.append(dict(row, name='native_ssao_disabled',
                meaning='Screen-space ambient occlusion explicitly disabled',
                nativeOptionId=0, nativeDisplayName='panel_mainmenu_option_value_off',
                definition="Graphics/VisibleVars/SSAOEnabled/OptionsArray/Option[@id='0']",
                performanceMeasured=False))
        else:
            blocking.append(row)
    critical_missing = [row for row in missing if (row['section'], row['key']) in CRITICAL]
    return dict(schemaVersion=1, presetId=0, presetName='low',
        persistedLowSelectorsVerified=not blocking and not critical_missing,
        selectorPolicy='stock_low_with_xml_proven_ssao_disabled_exception',
        completeInMemoryPresetVerified=False, engineConfigGetterVerified=False,
        fullPersistedPresetVerified=not differences and not missing,
        expectedCount=len(expected), matchedCount=len(matched),
        matched=matched, differences=differences, blockingDifferences=blocking, unobserved=missing,
        criticalUnobserved=critical_missing, exceptions=exceptions,
        settingsSHA256=hashlib.sha256(settings_bytes).hexdigest(),
        settingsBytes=len(settings_bytes), xmlSHA256=hashlib.sha256(xml_bytes).hexdigest())


def _authorized(life):
    import lifecycle
    cutoff = lifecycle.parse_not_after(life.not_after)
    if cutoff is None or lifecycle.utc_now() >= cutoff:
        raise ValueError('Desktop UTC authorization expired; Low evidence cannot authorize fixture')
    life.remaining()


def _owner(life, session):
    import lifecycle
    _authorized(life)
    status = life.request('status')
    rows = lifecycle.editor_processes(status)
    if len(rows) != 1 or not lifecycle.same_process(rows[0], session):
        raise ValueError('Exact sole copied editor required')
    if life.session != session:
        raise ValueError('Lifecycle changed during Low check')
    _authorized(life)


def gate(life):
    """Callback for before_fixture_load or explicit current_life gate invocation."""
    import isolated_persistence as persistence
    import isolated_bootstrap as bootstrap
    session = dict(life.session)
    if session.get('state') != 'project_open' or session.get('isolatedOperationId') != OPERATION or session.get('isolatedSaveRoot') != ROOT+'/gamesaves':
        raise ValueError('Exact copied project-open lifecycle required')
    xml_bytes = XML.read_bytes()
    expand_low(xml_bytes)  # Reject invalid local evidence before native IO.
    _owner(life, session)
    script = r"""$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$p='PATH'
$a=$p;while($a){if(([IO.File]::Exists($a) -or [IO.Directory]::Exists($a)) -and (([IO.File]::GetAttributes($a) -band [IO.FileAttributes]::ReparsePoint) -ne 0)){throw 'reparse_ancestor'};$a=[IO.Path]::GetDirectoryName($a)}
$before=Get-Item -LiteralPath $p -Force
if($before.PSIsContainer -or $before.Length -le 0 -or $before.Length -gt 65536){throw 'bounded_regular_settings_required'}
$raw=[IO.File]::ReadAllBytes($p);$after=Get-Item -LiteralPath $p -Force
if($raw.Length -ne $before.Length -or $before.Length -ne $after.Length -or $before.LastWriteTimeUtc.Ticks -ne $after.LastWriteTimeUtc.Ticks){throw 'settings_changed_during_read'}
@{path=$p;bytes=$raw.Length;data=[Convert]::ToBase64String($raw)}|ConvertTo-Json -Compress
""".replace('PATH', ROOT+'/editoruser.settings')
    observed = persistence.read_json(life, script)
    if not isinstance(observed, dict) or observed.get('path') != ROOT+'/editoruser.settings':
        raise ValueError('Exact owned settings path required')
    raw = base64.b64decode(observed['data'], validate=True)
    if type(observed.get('bytes')) is not int or len(raw) != observed['bytes']:
        raise ValueError('Settings byte count mismatch')
    result = compare(xml_bytes, raw)
    _owner(life, session)
    if XML.read_bytes() != xml_bytes:
        raise ValueError('Preset XML changed during read')
    result.update(state='post_project_low_persisted_values_checked', pid=session['pid'],
        startedUtc=session['startedUtc'], operationId=OPERATION,
        fixtureLoadAllowed=result['persistedLowSelectorsVerified'],
        nativeSettingsUIActionVerified=False, personalFilesModified=False)
    _authorized(life)
    ident = uuid.uuid4().hex
    result.update(observationId=ident, settingsArtifact='post-project-low-'+ident+'.settings',
                  receiptArtifact='post-project-low-gate-'+ident+'.json')
    with (life.directory/result['settingsArtifact']).open('xb') as stream:
        stream.write(raw)
    bootstrap.atomic_new(life.directory/result['receiptArtifact'], result)
    if not result['fixtureLoadAllowed']:
        raise ValueError('Persisted Low values contradict or lack critical selectors; fixture withheld')
    return result

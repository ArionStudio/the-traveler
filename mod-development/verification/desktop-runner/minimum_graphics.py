"""Prepare supported minimum settings offline. Never contacts or controls Windows."""
from pathlib import Path
import argparse
import configparser
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re
import shutil
import xml.etree.ElementTree as ET

XML_SHA256 = 'bed2d938803828f82aa47c262053f7401016a74206a4e3c08ff077fd2bd7c522'
WORKER_SHA256 = '21fd06885009bce9c873a0b181b32b26db689949d0ca7304b7059b426d90b1e9'
INTEL_LAUNCH = "-ArgumentList '-forceshadercacheusage -useGpuByVendorId=3'"
NVIDIA_LAUNCH = "-ArgumentList '-forceshadercacheusage -useGpuByVendorId=1'"
MAX_SETTINGS = 65536


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def equivalent(a, b):
    if a == b:
        return True
    if not isinstance(a, str) or not isinstance(b, str):
        return False
    try:
        x, y = Decimal(a), Decimal(b)
        return x.is_finite() and y.is_finite() and x == y
    except InvalidOperation:
        return False


def minimum_values(raw):
    if digest(raw) != XML_SHA256:
        raise ValueError('Exact captured native graphics definition required')
    group = ET.fromstring(raw).find("./Group[@id='Graphics']")
    variables = {v.get('id'): v for v in group.findall('./VisibleVars/Var') if v.get('id') != 'Separator'}
    preset = group.find("./PresetsArray/Preset[@id='0']")
    if preset.get('displayName') != 'low':
        raise ValueError('Native Low preset required')
    result = {}

    def entry(row, seen=()):
        key, value = row.get('varId'), row.get('value')
        if key.startswith('Virtual_'):
            if key in seen or len(seen) > 8:
                raise ValueError('Cyclic virtual selector')
            var = variables[key]
            options = [o for o in var.findall('./OptionsArray/Option') if o.get('id') == value]
            if not options and key == 'Virtual_SSREnabled':
                options = [o for o in var.findall('./OptionsArray/Option') if o.find('Entry').get('value') == value]
            if len(options) != 1:
                raise ValueError('Unique native option required')
            for child in options[0].findall('Entry'):
                entry(child, seen+(key,))
        else:
            result[row.get('overrideGroup', 'Graphics'), key] = value

    for row in preset.findall('Entry'):
        entry(row)
    if len(result) != 57:
        raise ValueError('Complete native Low expansion required')
    # Boolean toggles are off. Integer options such as PTHairQualityMode use
    # their native option entry instead of an invented boolean serialization.
    for var in variables.values():
        if var.get('displayType') == 'TOGGLE' and var.find('OptionsArray') is None:
            result[var.get('overrideGroup', 'Graphics'), var.get('id')] = 'false'
    for key in ('AAMode', 'SSAOEnabled', 'Virtual_SharpenAmount'):
        option = variables[key].find("./OptionsArray/Option[@id='0']")
        if option.get('displayName') != 'panel_mainmenu_option_value_off':
            raise ValueError('Native disabled option required')
        for row in option.findall('Entry'):
            entry(row)
    return result


def parse_settings(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_SETTINGS:
        raise ValueError('Bounded settings required')
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    parser.optionxform = str
    try:
        parser.read_string(raw.decode('utf-8-sig'))
    except (configparser.Error, UnicodeError) as error:
        raise ValueError('Unambiguous native INI required') from error
    if parser.defaults():
        raise ValueError('Inherited settings are not native section evidence')
    return parser


def patch_settings(raw, values):
    parser = parse_settings(raw)
    # Retain every unrelated byte, including input, locale, save/profile and
    # editor viewport geometry. The missing native graphics keys are explicit.
    text = raw.decode('utf-8-sig')
    newline = '\r\n' if '\r\n' in text else '\n'
    section = None
    emitted = set()
    output = []

    def missing():
        for pair, value in sorted(values.items()):
            if pair[0] == section and pair not in emitted:
                if output and not output[-1].endswith(('\n', '\r')):
                    output.append(newline)
                output.append(pair[1]+'='+value+newline)
                emitted.add(pair)

    for line in text.splitlines(keepends=True):
        header = re.fullmatch(r'\[([^\]\r\n]+)\]\s*', line.rstrip('\r\n'))
        if header:
            missing()
            section = header[1]
        key = re.match(r'^([^=;#\s][^=]*?)\s*=', line)
        pair = (section, key[1].strip()) if key else None
        if pair in values:
            if equivalent(parser.get(*pair), values[pair]):
                output.append(line)
            else:
                output.append(pair[1]+'='+values[pair]+newline)
            emitted.add(pair)
        else:
            output.append(line)
    missing()
    for target in sorted({pair[0] for pair in values if pair not in emitted}):
        if output and not output[-1].endswith(('\n', '\r')):
            output.append(newline)
        section = target
        output.append('['+target+']'+newline)
        missing()
    cooked = ''.join(output).encode('utf-8')
    if raw.startswith(b'\xef\xbb\xbf'):
        cooked = b'\xef\xbb\xbf'+cooked
    actual = parse_settings(cooked)
    if any(not equivalent(actual.get(s, k, fallback=None), v) for (s, k), v in values.items()):
        raise ValueError('Minimum settings readback differs')
    for section in parser.sections():
        for key, value in parser.items(section):
            if (section, key) not in values and actual.get(section, key) != value:
                raise ValueError('Unrelated setting changed')
    return cooked


def compare_settings(xml, raw):
    values = minimum_values(xml)
    parser = parse_settings(raw)
    differences = [dict(section=s,key=k,expected=v,observed=parser.get(s,k,fallback=None))
                   for (s,k),v in sorted(values.items())
                   if not equivalent(parser.get(s,k,fallback=None),v)]
    return dict(schemaVersion=1, minimumSelectorCount=len(values),
                minimumSelectorsVerified=not differences, differences=differences,
                settingsSHA256=digest(raw),settingsBytes=len(raw),xmlSHA256=digest(xml),
                selectorPolicy='native_low_expansion_with_native_disabled_options_and_boolean_toggles',
                completeInMemoryPresetVerified=False,engineConfigGetterVerified=False)


def prepare(xml, settings, package, output):
    if output.exists():
        raise ValueError('Fresh preparation directory required')
    manifest = json.loads((package/'manifest.json').read_text())
    for name, pin in manifest['files'].items():
        path = package/name
        if path.is_symlink() or digest(path.read_bytes()) != pin:
            raise ValueError('Pinned loader package changed: '+name)
    worker = (package/'worker.ps1').read_bytes()
    if digest(worker) != WORKER_SHA256 or worker.count(INTEL_LAUNCH.encode()) != 1:
        raise ValueError('Exact existing Intel launch worker required')
    values = minimum_values(xml.read_bytes())
    before = settings.read_bytes()
    candidate = patch_settings(before, values)
    output.mkdir(parents=True, mode=0o700)
    (output/'editoruser.settings.candidate').write_bytes(candidate)
    # A separate pinned package, never edit the active worker or loader.
    launch = output/'loader-nvidia'
    shutil.copytree(package, launch, ignore=shutil.ignore_patterns('__pycache__'))
    changed = worker.replace(INTEL_LAUNCH.encode(), NVIDIA_LAUNCH.encode())
    (launch/'worker.ps1').write_bytes(changed)
    manifest['files']['worker.ps1'] = digest(changed)
    inspector = (package/'isolated_persistence.py').read_bytes()
    if inspector.count(WORKER_SHA256.encode()) != 1:
        raise ValueError('Exact native inspector worker pin required')
    inspector = inspector.replace(WORKER_SHA256.encode(),digest(changed).encode())
    (launch/'isolated_persistence.py').write_bytes(inspector)
    manifest['files']['isolated_persistence.py'] = digest(inspector)
    for name in ('minimum_graphics.py','minimum_graphics_gate.py'):
        source = Path(__file__).with_name(name).read_bytes()
        (launch/name).write_bytes(source)
        manifest['files'][name] = digest(source)
    manifest['graphicsAdapterPreparation'] = {
        'parentManifestSHA256': digest((package/'manifest.json').read_bytes()),
        'parentWorkerSHA256': digest(worker), 'argument': '-useGpuByVendorId=1',
        'staticMeaning': 'NVIDIA internal vendor enum; not PCI vendor or adapter ordinal',
        'changedModules': ['worker.ps1','isolated_persistence.py'],
        'nativeReadGuardsUnchanged': True,
        'nativeInspectorWorkerPinUpdated': True,
        'installed': False, 'nativeAdapterVerified': False,
    }
    (launch/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    parser = parse_settings(before)
    changes = [dict(section=s, key=k, before=parser.get(s, k, fallback=None), after=v)
               for (s, k), v in sorted(values.items()) if not equivalent(parser.get(s, k, fallback=None), v)]
    report = dict(schemaVersion=1, xmlSHA256=digest(xml.read_bytes()),
                  beforePath=str(settings), beforeSHA256=digest(before),
                  candidateSHA256=digest(candidate), minimumValues=[dict(section=s, key=k, value=v) for (s,k),v in sorted(values.items())],
                  changes=changes, sourcePackage=str(package),
                  adapterArgument='-useGpuByVendorId=1',
                  selectorCount=len(values),
                  minimumGate='loader-nvidia/minimum_graphics_gate.py:gate',
                  windowsInputSent=False, windowsFilesChanged=False,
                  settingsApplied=False, nativeAdapterVerified=False, fpsMeasured=False,
                  resolution='Native editor viewport sizing unchanged; available minimum requires a native mode/viewport check',
                  applicationGate='Close owned editor normally first; refresh exact owned settings snapshot, back up and patch only isolated editoruser.settings. Verify all native values after project initialization. Do not replace active worker while PC is in use.',
                  nativeChecksRemaining=['Native config values', 'NVIDIA adapter selection', 'Minimum supported viewport/resolution', 'FPS in same scene'])
    (output/'preparation.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('xml', 'settings', 'package', 'out'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    result = prepare(a.xml, a.settings, a.package, a.out)
    print(json.dumps({k:result[k] for k in ('changes', 'settingsApplied', 'nativeChecksRemaining')}, indent=2))

#!/usr/bin/env python3
"""Private control-construction experiment; never edits its frozen source."""
from pathlib import Path
import argparse, hashlib, json, re
HERE = Path(__file__).resolve().parent
BASE = Path('/tmp/witcher-audit/run-preferences-copy60-20261009-v6/source')
PINS = {
    'planner_checkpoint_library.ws': 'a526ac417a8e7cd9c2f7de089fb08676d63b72c02cffbfbd0c044c9825f83baf',
    'traveler_registry_status.ws': '28f2d308b4d3b99348ba2333503b6f4152fe0a4029808881bcfc9d16346143de',
}
def digest(raw): return hashlib.sha256(raw).hexdigest()
def controls(source):
    for literal, value in [('r', 269), ('n', 266), ('t', 265)]:
        source = source.replace('"\\' + literal + '"', 'StrChar(' + str(value) + ')')
    return source
def library(source):
    start = source.index('function TravelerLibraryStorageSupported(')
    end = source.index('function TravelerLibraryHead(', start)
    body = source[start:end]
    assert [body.count('"\\' + c + '"') for c in 'rnt'] == [3, 3, 3]
    assert body.count('" "') == 5
    return source[:start] + controls(body).replace('" "', 'StrChar(32)') + source[end:]
def probe(source):
    # Retain original literal probe verbatim. Append a separate protected read.
    return source + '\n' + (HERE / 'traveler_storage_controls.ws.inc').read_text()
def prepare(output):
    output.mkdir(parents=True, exist_ok=False)
    rows = {}
    for name, transform in [('planner_checkpoint_library.ws', library), ('traveler_registry_status.ws', probe)]:
        raw = (BASE / name).read_bytes()
        assert digest(raw) == PINS[name], ('Frozen source changed', name)
        built = transform(raw.decode('utf-8-sig')).encode('utf-8')
        (output / name).write_bytes(built)
        rows[name] = dict(beforeSHA256=digest(raw), afterSHA256=digest(built), bytes=len(built))
    report = dict(schemaVersion=1, sourceToken='native-storage-controls-v1', source=str(BASE), sources=rows,
        nativeCompiled=False, nativeControlConstructionVerified=False, nativeRuntimeRoundtripVerified=False,
        nativeUTF8RuntimeVerified=False, unsupportedControls='retained rejection; no all-control support claim',
        storageVersionUnchanged='v2', saveLoadOrSettingsCallsAdded=False)
    (output / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    return report
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--output', type=Path, required=True)
    print(json.dumps(prepare(p.parse_args().output), indent=2))

#!/usr/bin/env python3
"""Add the seven authored-pane keys to a private copy of the native database."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, sqlite3

ROOT = Path(__file__).resolve().parent
KEYS = {'authoredCatalogue', 'authoredReadOnly', 'authoredUnknownTitle', 'authoredPreviousPage',
        'authoredNextPage', 'authoredOpenQuest', 'authoredRetry'}
spec = importlib.util.spec_from_file_location('native_loc', ROOT / 'generate-localization.py')
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as db:
        return {name: db.execute('SELECT * FROM ' + name).fetchall() for name in ['LANGUAGES', 'STRING_INFO', 'STRINGS']}


def prepare(source, output):
    source, output = source.resolve(), output.resolve()
    if not output.is_relative_to(Path('/tmp')) or output.exists():
        raise ValueError('Fresh private /tmp localization database required')
    catalog = json.loads((ROOT / 'source/planner-authored-locales.json').read_text())
    G.render(catalog, KEYS)
    if any(len(text) > 512 or '{' in text or '}' in text for r in catalog.values() for text in r.values()):
        raise ValueError('Bounded authored labels without placeholders required')
    before, source_hash = rows(source), digest(source)
    if any(r[4] in {G.PREFIX + k for k in KEYS} for r in before['STRING_INFO']):
        raise ValueError('Authored keys already present, inspect the existing candidate')
    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    G.build_database(source, output, catalog, 10000000, keys=KEYS)
    output.chmod(0o600)
    after = rows(output)
    if digest(source) != source_hash or before['LANGUAGES'] != after['LANGUAGES']:
        raise ValueError('Original database or languages changed')
    for name in before:
        if not set(before[name]).issubset(set(after[name])):
            raise ValueError('Existing native rows changed: ' + name)
    if len(after['STRING_INFO']) - len(before['STRING_INFO']) != 7 or len(after['STRINGS']) - len(before['STRINGS']) != 119:
        raise ValueError('Unexpected native localization additions')
    with sqlite3.connect(output.as_uri() + '?mode=ro', uri=True) as db:
        if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)] or db.execute('PRAGMA foreign_key_check').fetchall():
            raise ValueError('Native localization integrity failed')
    result = dict(source=str(source), sourceSHA256=source_hash, sourceUnchanged=True, candidate=str(output),
                  candidateSHA256=digest(output), keys={r[4]: r[0] for r in after['STRING_INFO'] if r not in before['STRING_INFO']},
                  languages=sorted(G.LANGUAGES), newTextVersions=119,
                  existingRowsPreserved={k: len(v) for k, v in before.items()}, integrityCheck='ok', nativeRenderingVerified=False)
    (output.parent / 'preparation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(prepare(a.source, a.out), indent=2))

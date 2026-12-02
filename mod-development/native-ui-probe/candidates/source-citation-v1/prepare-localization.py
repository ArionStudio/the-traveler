"""Replace citation UI fallbacks while retaining the reviewed v2 executable bytes."""
import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import sqlite3
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = Path('/tmp/witcher-audit/source-citation64-linux-20261010-v2')
BASE_MANIFEST = '3a06806b1b6922392e92e6be91c2ba4c3de10e489ccd379f48ab222fdd340d85'
SOURCE_PINS = {
    'PlannerSourceCitation.as.inc': '84995a5a10fdcfbc48bf204ff25d7d6604ffb9ba6abb32f3fee3dc7f4b3d684f',
    'planner_source_citation.ws': '823cf799773d9fe255ebdcd9244e7e55f6f1a3bcd8eada71f8f642a9874ebdba',
    'compose.py': '70b13f2824cd23e0c43e5832b3a34a72515e9a5ee5323ff08b5cec82c0ba15aa',
}
NATIVE_IDS = {'PL': 1, 'EN': 2, 'DE': 3, 'IT': 4, 'FR': 5, 'CZ': 6,
              'ES': 7, 'ZH': 8, 'RU': 9, 'HU': 10, 'JP': 11, 'TR': 12,
              'KR': 13, 'BR': 14, 'ESMX': 15, 'CN': 16, 'AR': 17}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate_catalog(catalog):
    localization = load('citation_localization', HERE.parents[1] / 'generate-localization.py')
    keys = set(catalog['EN'])
    localization.render(catalog, keys)
    expected = {'citationSource', 'citationBack', 'citationTitle', 'citationCommunity',
                'citationOfficial', 'citationChecked', 'citationExternalSpoilers'}
    expected |= {'citationStatus_' + status for status in (
        'source-conflict', 'native-verification-needed', 'catalogue-conflict',
        'catalogue-aligned-static', 'coverage-gap')}
    assert keys == expected
    for language, row in catalog.items():
        assert language == 'EN' or row != catalog['EN'], 'English fallback: ' + language
        assert row['citationSource'] == row['citationTitle']
        assert len({row['citationStatus_' + status] for status in (
            'source-conflict', 'native-verification-needed', 'catalogue-conflict',
            'catalogue-aligned-static', 'coverage-gap')}) == 5
        for key, text in row.items():
            assert text == unicodedata.normalize('NFC', text), (language, key, 'NFC')
            assert not re.search(r'[\x00-\x1f\x7f<>]|https?://', text), (language, key)
            assert len(text) <= 180, (language, key, 'length')
    return localization, keys


def prepare(out):
    out = out.resolve()
    if out.exists() or not out.is_relative_to(Path('/tmp/witcher-audit')):
        raise ValueError('Fresh private audit directory required')
    assert sha(BASE / 'package-sha256.json') == BASE_MANIFEST
    pins = json.loads((BASE / 'package-sha256.json').read_text())
    for name, digest in pins.items():
        assert sha(BASE / name) == digest, 'Baseline changed: ' + name
    for name, digest in SOURCE_PINS.items():
        assert sha(HERE / name) == digest, 'Reviewed executable source changed: ' + name
    catalog = json.loads((HERE / 'locales.json').read_text())
    localization, keys = validate_catalog(catalog)
    shutil.copytree(BASE, out)
    out.chmod(0o700)
    db = out / 'LocalEditorStringDataBaseW3_UTF8_mod.db'
    db.unlink()
    localization.build_database(BASE / db.name, db, catalog, 10280000, keys=keys)
    with sqlite3.connect((BASE / db.name).as_uri() + '?mode=ro', uri=True) as before:
        with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as after:
            for table in ['LANGUAGES', 'STRING_INFO', 'STRINGS']:
                assert set(before.execute('SELECT * FROM ' + table)) <= set(after.execute('SELECT * FROM ' + table)), table
            languages = {code: ident for ident, code in after.execute('SELECT ID, LANG FROM LANGUAGES')}
            assert all(languages[code] == ident for code, ident in NATIVE_IDS.items())
            for language, row in catalog.items():
                for key, expected in row.items():
                    actual = after.execute('SELECT s.TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID WHERE i.STRING_KEY=? AND s.LANG=? ORDER BY s.VERSION DESC LIMIT 1',
                                           (localization.PREFIX + key, NATIVE_IDS[language])).fetchone()
                    assert actual == (expected,), (language, key, actual)
            added = after.execute('SELECT COUNT(*) FROM STRINGS').fetchone()[0] - before.execute('SELECT COUNT(*) FROM STRINGS').fetchone()[0]
            assert added == 204
    shutil.copyfile(HERE / 'locales.json', out / 'citation-locales.json')
    # All executable/native artifacts and the original gate receipts remain exact.
    mutable = {db.name, 'report.json'}
    unchanged = 0
    for name, digest in pins.items():
        if name not in mutable:
            assert sha(out / name) == digest, 'Nonlocalization artifact changed: ' + name
            unchanged += 1
    check = dict(schemaVersion=1, nativeLanguageIDs=NATIVE_IDS, languageCount=17,
                 keysPerLanguage=12, translatedRowsVerified=204, previousRowsPreserved=True,
                 untranslatedEnglishFallbacks=[], unchangedPackageFiles=unchanged,
                 nativeAndMapBytesUnchanged=True, citationMetadataUnchanged=True,
                 localeCatalogSHA256=sha(out / 'citation-locales.json'),
                 nativeFontAndLayoutVerificationPending=True)
    (out / 'checks/localization.json').write_text(json.dumps(check, ensure_ascii=False, indent=2) + '\n')
    report = json.loads((BASE / 'report.json').read_text())
    report.update(localizationComplete=sorted(catalog), localizationEnglishFallback=[],
                  localizationVerification=check,
                  reusedBehaviorEvidence=dict(package=str(BASE), manifestSHA256=BASE_MANIFEST,
                      reason='SWF, Map source, all64 native scripts and gate receipts are byte-identical; only native localization rows were added.'))
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    (out / 'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix(): sha(p)
        for p in sorted(out.rglob('*')) if p.is_file() and p.name != 'package-sha256.json'}, indent=2) + '\n')
    print(json.dumps(dict(output=str(out), packageSHA256=sha(out / 'package-sha256.json'),
                         mapSHA256=sha(out / 'panel_worldmap.candidate.swf'),
                         databaseSHA256=sha(db), localization=check), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    prepare(args.output)

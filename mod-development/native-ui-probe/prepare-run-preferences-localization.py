#!/usr/bin/env python3
"""Prepare a private native DB copy containing 36 per-run settings labels.
The source database is opened read-only; this tool cannot install the candidate.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
KEYS = {'runSettingsScope', 'runSettingsSaved', 'runSettingsNatural', 'runSettingsCurrent', 'runSettinginformationScope', 'runSettingsCancel', 'runSettingsFastest', 'runSettingsFoot', 'runSettingpreserveDestination', 'runSettingsDisabled', 'runSettingrespectLevels', 'runSettingsWaiting', 'runSettingsDormant', 'runSettingsEdit', 'runSettingmanualOrdering', 'runSettingsPending', 'runSettingsEnabled', 'runSettingsHorse', 'runSettingallowBoatShortcuts', 'runSettingsTravel', 'runSettingsChange', 'runSettingsThresholdMode', 'runSettingfastTravelThresholdMetres', 'runSettingsTitle', 'runSettingsGoals', 'runSettingsFull', 'runSettingsOff', 'runSettingsApply', 'runSettingordinaryTravelMode', 'runSettingsOn', 'runSettingsFailed', 'runSettingallowMeditation', 'runSettingfastTravelMode', 'runSettinglevelMargin', 'runSettingsThresholdRequired', 'runSettingincludeRevealedLocations'}
spec = importlib.util.spec_from_file_location("planner_localization", ROOT / "generate-localization.py")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_rows(path):
    with sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True) as db:
        return {table: db.execute("SELECT * FROM " + table).fetchall()
                for table in ("LANGUAGES", "STRING_INFO", "STRINGS")}


def prepare(source, output, id_space, catalog, *, keys=KEYS):
    source, output = Path(source).resolve(), Path(output).resolve()
    if not output.is_relative_to(Path("/tmp")):
        raise ValueError("Only a new private /tmp candidate is allowed")
    generator.render(catalog, KEYS)
    if any(len(text)>512 or "{" in text or "}" in text for row in catalog.values() for text in row.values()):
        raise ValueError("Run-settings labels must be bounded and have no placeholders")
    keys = set(keys)
    if not keys or not keys.issubset(KEYS):
        raise ValueError("Only known run-settings localization keys may be prepared")
    selected_catalog = {language: {key: row[key] for key in keys}
                        for language, row in catalog.items()}
    before_hash, before = sha256(source), read_rows(source)
    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    generator.build_database(source, output, selected_catalog, id_space, keys=keys)
    output.chmod(0o600)
    after = read_rows(output)
    if sha256(source) != before_hash:
        raise ValueError("Source database changed during candidate preparation")
    for table, rows in before.items():
        if not set(rows).issubset(set(after[table])):
            raise ValueError("Existing native rows changed: " + table)
    if before["LANGUAGES"] != after["LANGUAGES"]:
        raise ValueError("Native language records changed")
    expected_new_keys = {generator.PREFIX + key for key in keys}
    new_info = set(after["STRING_INFO"]) - set(before["STRING_INFO"])
    if any(row[4] not in expected_new_keys for row in new_info):
        raise ValueError("Unexpected localization key added")
    new_text_versions = len(keys) * len(generator.LANGUAGES)
    if len(after["STRINGS"]) - len(before["STRINGS"]) != new_text_versions:
        raise ValueError("Unexpected number of newly registered text versions")
    mapping = {}
    with sqlite3.connect(output.as_uri() + "?mode=ro", uri=True) as db:
        for key in sorted(keys):
            full_key = generator.PREFIX + key
            records = db.execute("SELECT STRING_ID FROM STRING_INFO WHERE STRING_KEY=?", (full_key,)).fetchall()
            if len(records) != 1:
                raise ValueError("Missing or duplicate registered key " + full_key)
            mapping[full_key] = records[0][0]
            for language in sorted(generator.LANGUAGES):
                actual = db.execute("SELECT s.TEXT FROM STRINGS s JOIN LANGUAGES l ON l.ID=s.LANG "
                                    "WHERE s.STRING_ID=? AND l.LANG=? ORDER BY s.VERSION DESC LIMIT 1",
                                    (records[0][0], language)).fetchone()
                if actual is None or actual[0] != catalog[language][key]:
                    raise ValueError("Native latest-text lookup failed " + language + ":" + key)
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_key_errors = db.execute("PRAGMA foreign_key_check").fetchall()
        if integrity != "ok" or foreign_key_errors:
            raise ValueError("Candidate integrity check failed")
    return {"kind": "private-native-run-preferences-localization-v1", "source": str(source),
            "sourceSHA256": before_hash, "sourceUnchanged": True,
            "candidate": str(output), "candidateSHA256": sha256(output), "idSpace": id_space,
            "keys": mapping, "languages": sorted(generator.LANGUAGES), "newTextVersions": new_text_versions,
            "existingRowsPreserved": {table: len(rows) for table, rows in before.items()},
            "integrityCheck": integrity, "foreignKeyErrors": foreign_key_errors,
            "nativeLocalizationDatabaseFormat": True, "nativeRenderingVerified": False,
            "remoteCloneInstalled": False, "originalProjectDatabaseChanged": False,
            "liveFilesChanged": False, "requiresColdCloneStart": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--id-space", type=int, required=True)
    parser.add_argument("--keys", nargs="+", choices=sorted(KEYS), default=sorted(KEYS))
    args = parser.parse_args()
    receipt_path = args.out.resolve().with_suffix(".receipt.json")
    if receipt_path.exists() or receipt_path == args.source.resolve():
        raise ValueError("Receipt must be a new file; use a new private candidate directory")
    catalog = json.loads((ROOT / "source/planner-run-preferences-locales.json").read_text())
    receipt = prepare(args.source, args.out, args.id_space, catalog, keys=args.keys)
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    receipt_path.chmod(0o600)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

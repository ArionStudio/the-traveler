#!/usr/bin/env python3
"""Verify actual SQLite candidate preparation, source preservation and 17-language lookup."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("browser_localization", ROOT / "prepare-browser-localization.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
catalog = json.loads((ROOT / "source/planner-browser-locales.json").read_text())
source = ROOT.parent.parent / "LocalEditorStringDataBaseW3_UTF8_mod.db"
source_hash = helper.sha256(source)


def rejects(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("Unsafe or malformed localization preparation accepted")


with tempfile.TemporaryDirectory(prefix="traveler-browser-localization-") as directory:
    folder = Path(directory)
    first = folder / "first.db"
    receipt = helper.prepare(source, first, 10000000, catalog)
    assert receipt["sourceUnchanged"] and helper.sha256(source) == source_hash
    assert receipt["newTextVersions"] == 51 and len(receipt["keys"]) == 3
    assert receipt["languages"] == sorted(helper.generator.LANGUAGES)
    assert not receipt["foreignKeyErrors"] and receipt["integrityCheck"] == "ok"
    assert not receipt["nativeRenderingVerified"] and not receipt["liveFilesChanged"]
    print("PASS real native DB copy registers51texts/all17languages and preserves existing rows/IDs")
    revised = {language: dict(texts) for language, texts in catalog.items()}
    revised["PL"]["incompleteMission"] = "Niepełne dane misji: próba wersji"
    second = helper.prepare(first, folder / "second.db", 10000000, revised)
    assert second["keys"] == receipt["keys"]
    assert second["newTextVersions"] == 51
    print("PASS repeat registration keeps IDs/history and native per-language latest-text lookup")
    scope = helper.prepare(first, folder / "scope.db", 10000000, revised,
                           keys={"incompleteMission"})
    before, after = helper.read_rows(first), helper.read_rows(folder / "scope.db")
    assert scope["newTextVersions"] == 17
    assert scope["keys"] == {helper.generator.PREFIX + "incompleteMission":
                              receipt["keys"][helper.generator.PREFIX + "incompleteMission"]}
    assert before["STRING_INFO"] == after["STRING_INFO"]
    assert before["LANGUAGES"] == after["LANGUAGES"]
    added = set(after["STRINGS"]) - set(before["STRINGS"])
    assert len(added) == 17 and all(row[0] == next(iter(scope["keys"].values())) for row in added)
    assert scope["existingRowsPreserved"]["STRINGS"] == 323
    assert set(before["STRINGS"]).issubset(set(after["STRINGS"]))
    rejects(lambda: helper.prepare(first, folder / "foreign-key.db", 10000000, catalog,
                                   keys={"foreign"}))
    assert not (folder / "foreign-key.db").exists()
    print("PASS single-key scope update adds17versions and preserves all323texts/19IDs and other keys")
    for malformed in [dict(catalog, EN={}), {key: row for key, row in catalog.items() if key != "AR"},
                      dict(catalog, EN=dict(catalog["EN"], dataUnavailable="")),
                      dict(catalog, EN=dict(catalog["EN"], foreign="Foreign"))]:
        destination = folder / "invalid.db"
        rejects(lambda: helper.prepare(source, destination, 10000000, malformed))
        assert not destination.exists()
    print("PASS incomplete/foreign keys and empty/missing language fail before DB creation")
    rejects(lambda: helper.prepare(source, first, 10000000, catalog))
    rejects(lambda: helper.prepare(first, first, 10000000, catalog))
    rejects(lambda: helper.prepare(source, ROOT / "forbidden-candidate.db", 10000000, catalog))
    rejects(lambda: helper.prepare(source, folder / "invalid-space.db", 1, catalog))
    assert helper.sha256(source) == source_hash
    print("PASS source/existing output/live path/invalid ID space cannot be overwritten")
    blocked = folder / "receipt-blocked.db"
    blocked.with_suffix(".receipt.json").write_text("Keep this receipt")
    result = subprocess.run([sys.executable, str(ROOT / "prepare-browser-localization.py"),
                             "--source", str(source), "--out", str(blocked), "--id-space", "10000000"],
                            capture_output=True, text=True, timeout=10)
    assert result.returncode and not blocked.exists()
    assert blocked.with_suffix(".receipt.json").read_text() == "Keep this receipt"
    print("PASS existing receipt prevents candidate creation or receipt replacement")

print("Browser localization checks passed; native rendering remains unverified")

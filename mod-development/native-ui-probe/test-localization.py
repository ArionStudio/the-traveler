"""Check native localization versions, ID allocation and preservation offline."""
import importlib.util
import json
import sqlite3
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("planner_localization", ROOT / "generate-localization.py")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)
catalog = json.loads((ROOT / "source/planner-locales.json").read_text())


def native_text(connection, key, language):
    string_id = connection.execute(
        "SELECT STRING_ID FROM STRING_INFO WHERE STRING_KEY=?", (key,)
    ).fetchone()[0]
    language_id = connection.execute(
        "SELECT ID FROM LANGUAGES WHERE LANG=?", (language,)
    ).fetchone()[0]
    return connection.execute(
        "SELECT TEXT FROM STRINGS_VIEW WHERE STRING_ID=? AND LANG=? ORDER BY VERSION DESC LIMIT 1",
        (string_id, language_id)
    ).fetchone()[0]


with tempfile.TemporaryDirectory(prefix="planner-localization-check-") as directory:
    folder = Path(directory)
    source = folder / "original.db"
    # Match the native constraints, including globally unique versions per ID.
    with sqlite3.connect(source) as connection:
        connection.executescript("""
            CREATE TABLE LANGUAGES(ID INTEGER PRIMARY KEY, LANG NVARCHAR(16) COLLATE NOCASE, FALLBACK INTEGER);
            CREATE TABLE STRING_INFO(STRING_ID INTEGER PRIMARY KEY AUTOINCREMENT, RESOURCE TEXT NOT NULL,
                PROPERTY_NAME TEXT NOT NULL, VOICEOVER_NAME TEXT, STRING_KEY TEXT COLLATE NOCASE);
            CREATE TABLE STRINGS(STRING_ID INTEGER NOT NULL, LANG INTEGER NOT NULL, VERSION INTEGER NOT NULL,
                TEXT TEXT, FOREIGN KEY(LANG) REFERENCES LANGUAGES(ID),
                FOREIGN KEY(STRING_ID) REFERENCES STRING_INFO(STRING_ID));
            CREATE UNIQUE INDEX STRINGS_PK_STRID_VERSION ON STRINGS(STRING_ID DESC, VERSION DESC);
            CREATE VIEW STRINGS_VIEW AS SELECT STRING_ID, LANG, VERSION, TEXT FROM STRINGS;
        """)
        language_ids = {language: index + 1 for index, language in enumerate(sorted(catalog))}
        for language, language_id in language_ids.items():
            connection.execute("INSERT INTO LANGUAGES VALUES (?, ?, ?)",
                               (language_id, language, language_ids["EN"]))
        connection.execute("INSERT INTO STRING_INFO VALUES (10000000, 'existing', 'Keep', NULL, 'keep_me')")
        connection.execute("INSERT INTO STRINGS VALUES (10000000, ?, 1, 'Keep this text')",
                           (language_ids["EN"],))
        connection.commit()
    original_bytes = source.read_bytes()
    first = generator.build_database(source, folder / "first.db", catalog, 10000000)
    assert source.read_bytes() == original_bytes, "Source database changed"
    with sqlite3.connect(first) as connection:
        assert native_text(connection, "keep_me", "EN") == "Keep this text"
        assert connection.execute("SELECT RESOURCE, PROPERTY_NAME FROM STRING_INFO WHERE STRING_KEY='keep_me'").fetchone() == ("existing", "Keep")
        assert connection.execute("SELECT COUNT(*) FROM STRING_INFO").fetchone()[0] == 17
        planner_ids = dict(connection.execute("SELECT STRING_KEY, STRING_ID FROM STRING_INFO WHERE STRING_KEY LIKE 'the_traveler_planner_%'"))
        assert min(planner_ids.values()) == 10000001, "Occupied native ID reused"
        for language, row in catalog.items():
            for key, text in row.items():
                assert native_text(connection, generator.PREFIX + key, language) == text
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not connection.execute("PRAGMA foreign_key_check").fetchall()
    revised = {language: dict(row) for language, row in catalog.items()}
    revised["EN"]["planner"] = "Planner revised"
    second = generator.build_database(first, folder / "second.db", revised, 10000000)
    with sqlite3.connect(second) as connection:
        assert dict(connection.execute("SELECT STRING_KEY, STRING_ID FROM STRING_INFO WHERE STRING_KEY LIKE 'the_traveler_planner_%'")) == planner_ids
        assert native_text(connection, generator.PREFIX + "planner", "EN") == "Planner revised"
        assert native_text(connection, generator.PREFIX + "planner", "PL") == catalog["PL"]["planner"]
        assert native_text(connection, "keep_me", "EN") == "Keep this text"
    try:
        generator.build_database(source, source, catalog, 10000000)
    except ValueError:
        pass
    else:
        raise AssertionError("Generator accepted overwriting the source database")

print("Native localization checks passed: 272 texts, existing rows/IDs preserved, per-language versions and source protection")

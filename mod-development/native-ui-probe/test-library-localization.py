#!/usr/bin/env python3
"""Native SQLite preservation, language/key lookup and integration labels."""
from pathlib import Path
import copy,importlib.util,json,sqlite3,tempfile,unittest
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('library_locales',ROOT/'prepare-library-localization.py');L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
CAT=json.loads((ROOT/'source/planner-library-locales.json').read_text());BASE=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-routing-20261009-v1/LocalEditorStringDataBaseW3_UTF8_mod.db')
class Locales(unittest.TestCase):
 def test_all_native_previous_rows_and_language_records_preserved(self):
  before=L.N.read_rows(BASE);digest=L.N.sha256(BASE)
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'candidate.db';r=L.prepare(BASE,out,10000135,CAT);after=L.N.read_rows(out)
   self.assertEqual(before['LANGUAGES'],after['LANGUAGES']);self.assertEqual(L.N.sha256(BASE),digest)
   for table,rows in before.items():self.assertTrue(set(rows).issubset(after[table]))
   self.assertEqual(len(after['STRING_INFO'])-len(before['STRING_INFO']),12);self.assertEqual(len(after['STRINGS'])-len(before['STRINGS']),204);self.assertEqual(min(r['keys'].values()),10000135);self.assertEqual(max(r['keys'].values()),10000146)
 def test_every_language_latest_native_key_lookup(self):
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'db';r=L.prepare(BASE,out,10000135,CAT)
   with sqlite3.connect(out)as db:
    for lang,row in CAT.items():
     for key,text in row.items():self.assertEqual(db.execute('SELECT s.TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID JOIN LANGUAGES l ON l.ID=s.LANG WHERE i.STRING_KEY=? AND l.LANG=? ORDER BY s.VERSION DESC LIMIT 1',('the_traveler_library_'+key,lang)).fetchone(),(text,))
    self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(),('ok',));self.assertFalse(db.execute('PRAGMA foreign_key_check').fetchall())
 def test_all_reused_native_metadata_and_apply_labels_exist(self):
  with sqlite3.connect(BASE.as_uri()+'?mode=ro',uri=True)as db:
   for key in ['plannerRunName','plannerBranchName','plannerCheckpointTitle','plannerCheckpointNote','plannerMetadataEdit','plannerMetadataClear','runSettingsApply','runSettingsCancel']:
    self.assertEqual(db.execute('SELECT count(*) FROM STRING_INFO WHERE STRING_KEY=?',('the_traveler_planner_'+key,)).fetchone(),(1,))
 def test_bad_missing_placeholder_oversize_catalogue_before_db_creation(self):
  for change in [lambda c:c.pop('AR'),lambda c:c['EN'].pop('library'),lambda c:c['EN'].__setitem__('library',''),lambda c:c['EN'].__setitem__('library','{0}'),lambda c:c['EN'].__setitem__('library','x'*513)]:
   with tempfile.TemporaryDirectory()as d:
    out=Path(d)/'db';c=copy.deepcopy(CAT);change(c)
    with self.assertRaises(ValueError):L.prepare(BASE,out,10000135,c)
    self.assertFalse(out.exists())
 def test_no_source_existing_or_live_overwrite(self):
  with self.assertRaises(ValueError):L.prepare(BASE,BASE,10000135,CAT)
  with self.assertRaises(ValueError):L.prepare(BASE,ROOT/'library-live.db',10000135,CAT)
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'db';out.write_bytes(b'owned')
   with self.assertRaises(ValueError):L.prepare(BASE,out,10000135,CAT)
   self.assertEqual(out.read_bytes(),b'owned')
 def test_scope_copy_truthful_and_language_variants_distinct(self):
  self.assertEqual(CAT['EN']['history_unavailable'],'Choice history is unavailable for this save.');self.assertEqual(CAT['EN']['open_load'],'Open Load Game');self.assertNotEqual(CAT['CN']['library'],CAT['ZH']['library'])
if __name__=='__main__':unittest.main()

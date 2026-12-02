#!/usr/bin/env python3
"""Actual native DB preservation and 17-language grouping action lookup."""
from pathlib import Path
import importlib.util,json,sqlite3,unittest,tempfile,copy
ROOT=Path(__file__).resolve().parent;HERE=ROOT/'candidates/run-branch-library-v2'
s=importlib.util.spec_from_file_location('group_locales',HERE/'prepare-group-localization.py');L=importlib.util.module_from_spec(s);s.loader.exec_module(L)
CAT=json.loads((HERE/'planner-group-locales.json').read_text());BASE=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-library-20261009-v1/LocalEditorStringDataBaseW3_UTF8_mod.db')
class GroupLocales(unittest.TestCase):
 def test_previous_tables_and_native_language_registry_preserved(self):
  before=L.N.read_rows(BASE);digest=L.N.sha256(BASE)
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'candidate.db';result=L.prepare(BASE,out,10001000,CAT);after=L.N.read_rows(out)
   self.assertEqual(before['LANGUAGES'],after['LANGUAGES']);self.assertEqual(L.N.sha256(BASE),digest)
   for table,rows in before.items():self.assertTrue(set(rows).issubset(after[table]))
   self.assertEqual(len(after['STRING_INFO'])-len(before['STRING_INFO']),7);self.assertEqual(len(after['STRINGS'])-len(before['STRINGS']),119);self.assertFalse(result['nativeRenderingVerified'])
 def test_latest_native_lookup_all_seven_actions_all_seventeen_languages(self):
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'candidate.db';L.prepare(BASE,out,10001000,CAT)
   with sqlite3.connect(out)as db:
    for language,row in CAT.items():
     for key,text in row.items():self.assertEqual(db.execute('SELECT s.TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID JOIN LANGUAGES l ON l.ID=s.LANG WHERE i.STRING_KEY=? AND l.LANG=? ORDER BY s.VERSION DESC LIMIT 1',('the_traveler_groups_'+key,language)).fetchone(),(text,))
    self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(),('ok',));self.assertFalse(db.execute('PRAGMA foreign_key_check').fetchall())
 def test_invalid_catalogue_blocks_output_and_no_existing_database_overwrite(self):
  for mutate in [lambda c:c.pop('AR'),lambda c:c['EN'].pop('move_group'),lambda c:c['EN'].__setitem__('create_run',''),lambda c:c['EN'].__setitem__('all_saves','{0}')]:
   with tempfile.TemporaryDirectory()as d:
    out=Path(d)/'db';catalog=copy.deepcopy(CAT);mutate(catalog)
    with self.assertRaises(ValueError):L.prepare(BASE,out,10001000,catalog)
    self.assertFalse(out.exists())
  with self.assertRaises(ValueError):L.prepare(BASE,BASE,10001000,CAT)
 def test_native_action_labels_are_referenced_and_no_display_dictionary(self):
  source=(HERE/'compose-library-v2.py').read_text()+(HERE/'PlannerLibraryGroups.as.inc').read_text()
  for key in L.KEYS:self.assertIn(key,source)
  self.assertIn('CommonUtils.getLocalization("the_traveler_groups_"+key)',source)
  self.assertNotEqual(CAT['CN'],CAT['ZH'])
if __name__=='__main__':unittest.main()

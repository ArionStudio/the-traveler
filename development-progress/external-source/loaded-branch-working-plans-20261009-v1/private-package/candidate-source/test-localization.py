#!/usr/bin/env python3
import importlib.util,json,sqlite3,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('changes_localization',HERE/'prepare-localization.py');L=importlib.util.module_from_spec(s);s.loader.exec_module(L)
SOURCE=Path('/tmp/witcher-audit/journey-ground-window-deferral-persistence-20261009-v1/presets-integration/localization/LocalEditorStringDataBaseW3_UTF8_mod.db')
class Localization(unittest.TestCase):
 def setUp(self):self.catalog=json.loads((HERE/'locales.json').read_text())
 def test_actual_db_roundtrip_preserves_all_rows_and_latest_native_lookups(self):
  with tempfile.TemporaryDirectory(prefix='traveler-changes-db-')as d:
   p=Path(d)/'candidate.db';receipt=L.prepare(SOURCE,p,10110000,self.catalog)
   self.assertEqual(receipt['newTextVersions'],323);self.assertTrue(receipt['sourceUnchanged']);self.assertEqual(receipt['integrityCheck'],'ok')
   self.assertEqual(len(set(receipt['keys'].values())),19)
 def test_closed_language_and_key_sets(self):
  for remove in ['language','key']:
   data=json.loads(json.dumps(self.catalog))
   if remove=='language':del data['AR']
   else:del data['JP']['changesScope']
   with self.assertRaises(ValueError):L.generator.render(data,L.KEYS)
 def test_existing_output_and_nonprivate_path_are_rejected(self):
  with tempfile.TemporaryDirectory(prefix='traveler-changes-db-')as d:
   p=Path(d)/'candidate.db';p.write_bytes(b'unchanged')
   with self.assertRaises(ValueError):L.prepare(SOURCE,p,10110000,self.catalog)
   self.assertEqual(p.read_bytes(),b'unchanged')
  with self.assertRaises(ValueError):L.prepare(SOURCE,HERE/'forbidden.db',10110000,self.catalog)
 def test_source_keys_bounded_and_untrusted_markup_not_generated(self):
  source=(HERE/'PlannerRouteChanges.as.inc').read_text()
  import re
  keys=set(re.findall(r'"(changes\w+)"',source));self.assertEqual(keys,L.KEYS)
  for row in self.catalog.values():
   for text in row.values():self.assertLessEqual(len(text),512);self.assertNotIn('<',text);self.assertNotIn('{',text)
if __name__=='__main__':unittest.main()

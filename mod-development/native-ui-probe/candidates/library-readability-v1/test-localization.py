#!/usr/bin/env python3
import importlib.util,json,sqlite3,tempfile,unittest,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('readability_localization',HERE/'prepare-localization.py');L=importlib.util.module_from_spec(s);s.loader.exec_module(L)
SOURCE=Path('/tmp/witcher-audit/manual-position-suggestions-v2/LocalEditorStringDataBaseW3_UTF8_mod.db')
class Localization(unittest.TestCase):
 def test_actual_database_preserves_every_row_and_native17_lookup(self):
  with tempfile.TemporaryDirectory(prefix='traveler-insertion-db-')as d:
   receipt=L.prepare(SOURCE,Path(d)/'candidate.db',10260000,json.loads((HERE/'locales.json').read_text()));self.assertEqual(receipt['newTextVersions'],136);self.assertEqual(receipt['integrityCheck'],'ok');self.assertTrue(receipt['sourceUnchanged'])
 def test_marker_language_and_oversized_data_fail_before_database_creation(self):
  for mode in ['marker','language','length']:
   catalog=json.loads((HERE/'locales.json').read_text())
   if mode=='marker':catalog['JP']['about_groups']='{0}'
   elif mode=='language':del catalog['AR']
   else:catalog['PL']['about_groups']='a'*97
   with tempfile.TemporaryDirectory(prefix='traveler-insertion-reject-')as d:
    p=Path(d)/'never.db'
    with self.assertRaises(ValueError):L.prepare(SOURCE,p,10260000,catalog)
    self.assertFalse(p.exists())
 def test_closed_exact_native_ui_keys(self):
  source=(HERE/'PlannerLibraryReadability.as.inc').read_text()+(HERE/'compose.py').read_text();self.assertTrue(all(key in source for key in L.KEYS));self.assertEqual(set(json.loads((HERE/'locales.json').read_text())['EN']),L.KEYS)
if __name__=='__main__':unittest.main()

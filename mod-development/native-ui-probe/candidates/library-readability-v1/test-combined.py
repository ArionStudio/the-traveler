#!/usr/bin/env python3
"""Check exact product joining and reject an altered private input before output."""
import contextlib,hashlib,importlib.util,io,json,shutil,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('readability_combined',HERE/'prepare-combined.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
class Combined(unittest.TestCase):
 def test_actual_join_preserves_all61_native_bytes_and_pinned_assets(self):
  with tempfile.TemporaryDirectory(prefix='readability-join-',dir='/tmp/witcher-audit')as d:
   out=Path(d)/'new'
   with contextlib.redirect_stdout(io.StringIO()):C.prepare(out)
   pins=json.loads((out/'package-sha256.json').read_text())
   for relative,digest in pins.items():self.assertEqual(C.sha(out/relative),digest)
   before=json.loads(Path(C.PINS['compile'][0],'native-staged-source-hashes.json').read_text());self.assertEqual(len(before),61)
   for name,digest in before.items():self.assertEqual(C.sha(out/'source'/name),digest)
   self.assertEqual(C.sha(out/'panel_worldmap.candidate.swf'),'3f6d90cbe25316ea9c666027e74bf2f178bedf24d53d0dbbef2d6a42283ba5e7');self.assertEqual(C.sha(out/'panel_ingamemenu.candidate.swf'),'3e12eca3df166c4adc25863592734ef4f673afef71bf9cd8ca0cb26c2199887f')
   self.assertFalse(json.loads((out/'report.json').read_text())['codecRepairIncluded'])
 def test_altered_asset_and_source_manifest_fail_before_creating_output(self):
  for kind,file in [('menu','panel_ingamemenu.candidate.swf'),('map-source','package-sha256.json')]:
   with self.subTest(kind=kind),tempfile.TemporaryDirectory(prefix='readability-reject-',dir='/tmp/witcher-audit')as d:
    original=C.PINS[kind];root=Path(d)/'input';shutil.copytree(original[0],root);(root/file).write_bytes(b'altered');C.PINS[kind]=(str(root),original[1],original[2]);out=Path(d)/'never'
    try:
     with self.assertRaises(ValueError):C.prepare(out)
     self.assertFalse(out.exists())
    finally:C.PINS[kind]=original
if __name__=='__main__':unittest.main()

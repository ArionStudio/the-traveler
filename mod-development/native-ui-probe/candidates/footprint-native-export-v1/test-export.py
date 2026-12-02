from pathlib import Path
import importlib.util,tempfile,unittest,struct
HERE=Path(__file__).resolve().parent
def load(n,p):s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
V=load('export_dds_validation',HERE/'validate-dds.py');G=load('export_prepare',HERE/'prepare.py')
class Export(unittest.TestCase):
 def test_exact_observed_dds_pixels(self):
  for side in V.PINS:self.assertTrue(V.validate(Path('/mnt/data/user/agent-state/the-traveler/footprint-cache-v7-payload-native-20261009-v1/decoded')/(side+'.dds'),side)['nativeExportDecodedPixelsMatch'])
 def test_altered_header_payload_or_size_reject(self):
  raw=(Path('/mnt/data/user/agent-state/the-traveler/footprint-cache-v7-payload-native-20261009-v1/decoded/left.dds')).read_bytes()
  with tempfile.TemporaryDirectory()as td:
   for at in [0,12,28,84,128,-1]:
    b=bytearray(raw);b[at]^=1;p=Path(td)/'x.dds';p.write_bytes(b)
    with self.assertRaises(ValueError):V.validate(p,'left')
 def test_source_command_exact_physical_depot_and_no_cook(self):
  source=(HERE/'prepare.py').read_text();self.assertIn("export -depot='+$root+'/workspace/ -file='+$file+' -out='+$output+'/'+$Stage+'.dds",source);self.assertIn("B.SUFFIX=old",source)
if __name__=='__main__':unittest.main()

import struct,tempfile,unittest
from pathlib import Path
from inspect_hang_dump import inspect

class ReaderTests(unittest.TestCase):
 def fixture(self,entry_size=40,count=1):
  b=bytearray(256);b[:4]=b'MDMP';struct.pack_into('<III',b,4,42899,3,32);struct.pack_into('<Q',b,24,4)
  struct.pack_into('<III',b,32,12,16+entry_size,68)
  # Repeated UNUSED directory slots are emitted by actual Windows dumps.
  struct.pack_into('<IIII',b,68,16,entry_size,count,0)
  struct.pack_into('<QIIIIII',b,84,0x103c,128,144,0,0x120089,1,2)
  for offset,text in [(128,'File'),(144,'\\Device\\HarddiskVolume3\\owned')]:
   raw=text.encode('utf-16le');struct.pack_into('<I',b,offset,len(raw));b[offset+4:offset+4+len(raw)]=raw
  return b
 def run_bytes(self,b):
  with tempfile.TemporaryDirectory()as directory:
   p=Path(directory)/'sample.dmp';p.write_bytes(b);return inspect(p)
 def test_unused_entries_and_both_native_handle_descriptor_sizes(self):
  for size in(32,40):
   r=self.run_bytes(self.fixture(size));self.assertTrue(r['handleDataPresent']);self.assertEqual(r['handles'][0]['handle'],'0x103c')
   self.assertEqual(r['handles'][0]['type'],'File');self.assertEqual(r['handles'][0]['name'],'\\Device\\HarddiskVolume3\\owned')
   self.assertFalse(r['stackUnwound']);self.assertFalse(r['exceptionStreamPresent'])
 def test_bad_native_handle_count_size_and_name_span_fail(self):
  for b in(self.fixture(36),self.fixture(40,8193)):
   with self.assertRaises(ValueError):self.run_bytes(b)
  b=self.fixture();struct.pack_into('<I',b,96,99999)
  with self.assertRaises(ValueError):self.run_bytes(b)
 def test_nonunused_duplicate_stream_still_rejects(self):
  b=self.fixture();struct.pack_into('<III',b,44,12,56,68)
  with self.assertRaises(ValueError):self.run_bytes(b)
 def test_actual_accepted_native_dump_and_prior_dump_parse(self):
  p=Path(__file__).parent;r=inspect(p/'editor.5176.dmp');self.assertEqual(r['dumpSHA256'],'e076b8f8319a88a7f1f40d49b5b06f6b5aacc70e3334b872e811606dbf167cf5')
  self.assertEqual(len(r['threads']),15);self.assertEqual(r['threads'][0]['instructionModule']['rva'],'0x163754')
  self.assertFalse(r['exceptionStreamPresent']);self.assertTrue(r['threadInfoPresent']);self.assertFalse(r['handleDataPresent'])

if __name__=='__main__':unittest.main()

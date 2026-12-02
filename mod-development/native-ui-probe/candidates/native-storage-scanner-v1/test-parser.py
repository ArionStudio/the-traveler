#!/usr/bin/env python3
"""Actual native exporter→v3 canonical parser; native UTF8 byte-length fixture."""
from pathlib import Path
import importlib.util,unittest,json,tempfile
HERE=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
S=load('scanner_tests',HERE/'test-scanner.py');G=load('scanner_parser_prepare',HERE/'prepare-parser.py');E=S.C.N.E
with tempfile.TemporaryDirectory()as d:
 p=Path(d)/'parser.py';p.write_text(G.build(G.BASE.read_text()));M=load('scanner_parser',p)
def native_packet():
 prior,old=E.B.G.library,E.CASES
 E.B.G.library=lambda source:S.source_for_fixture(S.library())
 E.CASES=r'''reset();healthy();travelerPlannerCheckpointTitle=Buffer.from('title 漢字','utf8').toString('latin1');travelerPlannerCheckpointNote=Buffer.from(' space % 漢字\r\n\t ','utf8').toString('latin1');console.log('PACKET='+JSON.stringify(exported()));'''
 try:program=E.program(S.C.N.G.build_snapshot(E.SOURCE.read_text()))+S.C.N.FIXTURE
 finally:E.B.G.library=prior;E.CASES=old
 program=program.replace('String.fromCharCode(Math.max(32,n))','String.fromCharCode(Math.max(32,n)&255)')
 program=program.replace('TravelerLibraryStorageOldDecode(text, decoded.value)','TravelerLibraryStorageOldDecode(text, decoded)')
 r=S.C.run(program);assert r.returncode==0,r.stderr
 packet=json.loads(next(x.split('=',1)[1]for x in r.stdout.splitlines()if x.startswith('PACKET=')))
 return ('\n'.join(packet)+'\n').encode('latin1')
class Tests(unittest.TestCase):
 def test_actual_native_exporter_to_byte_parser(self):
  raw=native_packet();p=M.parse(raw,900,901)
  self.assertEqual(p['storageCodec'],M.SCANNER_CODEC);self.assertEqual(p['savedContent']['checkpointTitle'],'title 漢字');self.assertEqual(p['savedContent']['checkpointNote'],' space % 漢字\r\n\t ')
  self.assertFalse(p['diskDurabilityVerified']);self.assertFalse(p['freshRegistryMatchVerified'])
 def test_byte_field_length_and_unicode_surrogate_regression(self):
  s=' 漢字 😀\r\n\t ';v=f'{len(s.encode())}:'+s;e=M.encode(v,M.SCANNER_CODEC)
  self.assertEqual(M.field(e,M.SCANNER_CODEC),s)
  bad=M.encode(f'{M.units(s)}:'+s,M.SCANNER_CODEC)
  with self.assertRaises(ValueError):M.field(bad,M.SCANNER_CODEC)
 def test_mixed_prefix_source_and_noncanonical_reject(self):
  raw=native_packet()
  for bad in [raw.replace(b'data=v3:',b'data=v2:',1),raw.replace(b'source_token=checkpoint-snapshot-v2',b'source_token=checkpoint-snapshot-v1',1),raw.replace(b'%C32',b' ',1),raw.replace(b'%C32',b'%C00',1)]:
   with self.assertRaises(ValueError):M.parse(bad,900,901)
 def test_framing_receipt_like_note_cannot_become_receipt(self):
  s='\r\nTRAVELER_CHECKPOINT_SNAPSHOT_END|schema=1|source_token=checkpoint-snapshot-v2|request=901\n';v=M.encode(str(len(s.encode()))+':'+s,M.SCANNER_CODEC)
  self.assertEqual(M.whole_field(v+'\n',0,M.SCANNER_CODEC),(s,len(v)+1))
 def test_original_parser_unchanged(self):
  self.assertNotIn('native_byte_scanner_v3',G.BASE.read_text())
if __name__=='__main__':unittest.main()

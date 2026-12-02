#!/usr/bin/env python3
"""Local observed-layout/source checks; actual emitted C# tests run separately on PS5."""
import hashlib, importlib.util, json, struct, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('bundle_trial',ROOT/'prepare-world-route-bundle-index.py');g=importlib.util.module_from_spec(sp);sp.loader.exec_module(g)
CAPTURE=Path('/mnt/data/user/agent-state/the-traveler/world-route-bundle-headers-20261009-v2/headers.json')
class Tests(unittest.TestCase):
 def test_exact_unique_operation_source_pin_and_no_replay(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'trial';m=g.prepare(out,'a'*32)
   self.assertEqual(m['remoteRoot'],'C:/WitcherMod/verification/world-route-bundle-index-'+'a'*32)
   self.assertEqual(set(m['hashes']),{'WorldRouteBundleIndex.cs','inspect-bundles.ps1','test-native.ps1'})
   for p in out.iterdir():
    if p.name!='manifest.json':self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),m['hashes'][p.name])
   self.assertIn(m['hashes']['WorldRouteBundleIndex.cs'],(out/'inspect-bundles.ps1').read_text())
   self.assertFalse(m['nativeFormatVerified']);self.assertFalse(m['extractorImplemented']);self.assertFalse(m['largeMatchedOffsetsVerified'])
   with self.assertRaises(FileExistsError):g.prepare(out,'a'*32)
 def test_operation_injection_rejected_before_directory(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'trial'
   for op in ('','A'*32,'a'*31,'../unsafe','a'*31+"'"):
    with self.assertRaises(ValueError):g.prepare(out,op)
    self.assertFalse(out.exists())
 def test_observed_layout_streaming_and_no_offset_guess(self):
  s=(ROOT/'WorldRouteBundleIndex.cs').read_text()
  for x in ('POTATO70','at+272','at+276','at+280','at+284','at+288','at+292','tableBytes%EntryBytes','EntryBytes=304','BlockBytes=19456','FileShare.Read','FileMode.Open','tableBytes>tableBudget','TransformBlock','header,20)!=5','U(header,22)!=32L+tableBytes','length>UInt32.MaxValue||high!=0'):
   self.assertIn(x,s)
  self.assertEqual(s.count('human_footprint_shoe_'),2)
  self.assertNotIn('FileAccess.Write',s);self.assertNotIn('FileMode.Create',s);self.assertNotIn('new byte[tableBytes]',s)
  self.assertIn('after.LastWriteTimeUtc.Ticks!=ticks',s)
 def test_deadline_bfs_hidden_files_and_aggregate_bounds(self):
  for x in ('Get-ChildItem -LiteralPath $directory -Force','$queue.Count+$directories','1024','536870912-$totalTables','32768','180','CreateNew','134217728'):
   self.assertIn(x,g.PS)
  self.assertNotIn('Start-Process',g.PS);self.assertNotIn('wcc_lite',g.PS)
  self.assertIn('extraction=$false',g.PS);self.assertIn('duplicateSelectionResolved=$false',g.PS)
 def test_failed_scans_are_charged_before_unsupported_receipt(self):
  s=(ROOT/'WorldRouteBundleIndex.cs').read_text()
  self.assertLess(s.index('admitted=tableBytes'),s.index('Read(f,block'))
  self.assertIn('error.Data["tableBytesBudgeted"]=admitted',s)
  self.assertLess(g.PS.index('$totalTables+=[long]$charge'),g.PS.index('[void]$errors.Add'))
  self.assertIn('Unaccounted native table read failure',g.PS);self.assertIn('608-$accounted',g.NATIVE)
  self.assertIn('$trial -eq 2 -and $charge -ne 0',g.NATIVE)
 def test_native_fixture_executes_actual_reader_and_negative_bounds(self):
  for x in ('Add-Type -LiteralPath $source','WorldRouteBundleIndex]::Scan','4199',"@('codec',6,4096)",'traversal.bundle','header','AddSeconds(-1)','stockWritten=$false','block-boundary.bundle','entryIndex -ne 64','offset-high','size-low','data-start','stride'):
   self.assertIn(x,g.NATIVE)
  self.assertNotIn('function Scan',g.NATIVE)
 @unittest.skipUnless(CAPTURE.exists(),'Private captured prefixes unavailable')
 def test_all_captured_native_prefixes_exact_hash_and_two_304_rows(self):
  d=json.loads(CAPTURE.read_text());self.assertEqual(len(d['rows']),29);self.assertEqual(len(d['failures']),2)
  total=0
  for row in d['rows']:
   b=bytes.fromhex(row['prefixHex']);self.assertEqual(hashlib.sha256(b).hexdigest(),row['prefixSHA256']);self.assertEqual(len(b),672)
   table=struct.unpack_from('<I',b,16)[0];total+=table
   self.assertEqual(b[:8],b'POTATO70');self.assertEqual(struct.unpack_from('<I',b,8)[0],row['fileBytes'])
   self.assertEqual(struct.unpack_from('<H',b,20)[0],5);self.assertEqual(table%304,0)
   self.assertEqual(struct.unpack_from('<I',b,22)[0],table+32);self.assertEqual(b[26:32],bytes(6))
   for at in (32,336):
    name=b[at:at+256].split(b'\0',1)[0];self.assertTrue(name);self.assertIn(b'\\',name)
    off,high,size,packed,crc,codec,res1,res2=struct.unpack_from('<8I',b,at+272)
    self.assertEqual(high,0);self.assertEqual((res1,res2),(0,0));self.assertLessEqual(codec,5)
    self.assertGreaterEqual(off,table+32);self.assertLessEqual(off+packed,row['fileBytes']);self.assertGreater(size,0);self.assertGreater(packed,0)
    if codec==0:self.assertEqual(size,packed)
  self.assertEqual(total,76492784)
 def test_legacy_stride_rejected_by_observed_header(self):
  b=bytearray(32);b[:8]=b'POTATO70';struct.pack_into('<I',b,16,320);struct.pack_into('<H',b,20,5);struct.pack_into('<I',b,22,352)
  self.assertNotEqual(struct.unpack_from('<I',b,16)[0]%304,0)
if __name__=='__main__':unittest.main()

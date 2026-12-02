#!/usr/bin/env python3
import base64,hashlib,json,struct,subprocess,tempfile,unittest,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
DOTNET=Path('/home/user/.local/share/sage-toolkit/dotnet/dotnet')
NAMES=['environment\\textures_tileable\\decals\\human\\human_footprint_shoe_'+s+'_mud.xbm'for s in ('left','right')]
KEYS=[0x569c9fec,0x4838523b]

def fixture(tails=None):
 data=bytearray();offsets=[];rows=[];names=bytearray()
 for side in range(2):
  start=len(data);partOffsets=[]
  for i,n in enumerate((32768,8192,2048,696)):
   raw=(tails[side] if tails and i==3 else bytes([side*16+i])*n);c=zlib.compress(raw)
   if i:partOffsets.append(len(data))
   data.extend(struct.pack('<IIB',len(c),len(raw),3-i)+c)
  length=len(data)-start
  data.extend(bytes(-len(data)%4096));names.extend(NAMES[side].encode()+b'\0');offsets.extend(partOffsets)
  rows.append(struct.pack('<IiIIIIHHHHiiqBBBB',KEYS[side],len(names),start//4096,length,43704,4,256,256,9,1,len(offsets),3,0,7,4,0,0))
 tables=b''.join(struct.pack('<I',i)for i in offsets)+names+b''.join(rows)
 # Pinned writer's checksum observation retained; exact checksum validation is
 # deliberately not claimed until native layout/footer CRC semantics observed.
 h=0xcbf29ce484222325
 for b in names+b''.join(rows):h=((h^b)*0x100000001b3)%0xffffffffffffffff
 footer=struct.pack('<QIIIIII',h,len(data)//4096,2,len(names),len(offsets),1415070536,6)
 return bytes(data)+tables+footer

class Cache(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory(prefix='traveler-texture-cache-test-');cls.root=Path(cls.temp.name)
  (cls.root/'TextureCacheReader.cs').write_bytes((HERE/'TextureCacheReader.cs').read_bytes())
  (cls.root/'reader.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><LangVersion>5</LangVersion></PropertyGroup></Project>')
  (cls.root/'Program.cs').write_text('''using System;using System.IO;using System.Text.Json;class P{static int Main(string[] a){try{var d=TravelerTextureCacheReader.Read(a[0],DateTime.Parse(a[1]).ToUniversalTime(),long.Parse(a[2]));Console.WriteLine(JsonSerializer.Serialize(d,new JsonSerializerOptions{IncludeFields=true}));return 0;}catch(Exception e){Console.Error.WriteLine(e.Message);return 1;}}}''')
  r=subprocess.run([str(DOTNET),'build',str(cls.root/'reader.csproj'),'-o',str(cls.root/'out'),'--nologo'],capture_output=True,text=True,timeout=60);assert r.returncode==0,r.stdout+r.stderr
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def read(self,raw,cutoff='2099-01-01T00:00:00Z',budget=134217728):
  p=self.root/'input.cache';p.write_bytes(raw)
  return subprocess.run([str(DOTNET),str(self.root/'out/reader.dll'),str(p),cutoff,str(budget)],capture_output=True,text=True,timeout=8)
 def test_actual_source_two_entries_four_blocks_and_exact_keys(self):
  r=self.read(fixture());self.assertEqual(r.returncode,0,r.stderr);d=json.loads(r.stdout)
  self.assertEqual((d['state'],d['reason']),('version6_metadata_verified','two_selected_entries'));self.assertEqual(len(d['selected']),2)
  for e in d['selected']:
   self.assertEqual(len(e['parts']),4);self.assertEqual([p['uncompressedBytes']for p in e['parts']],[32768,8192,2048,696]);self.assertFalse(d['wholeCacheHashVerified'])
 def test_unknown_version_and_wrong_magic_never_extract(self):
  for offset,value,reason in [(-4,7,'unverified_cache_version'),(-8,0,'not_hcxt')]:
   b=bytearray(fixture());struct.pack_into('<I',b,len(b)+offset,value);r=self.read(b);self.assertEqual(r.returncode,0,r.stderr);d=json.loads(r.stdout);self.assertEqual(d['reason'],reason);self.assertEqual(d['selected'],[]);self.assertEqual(d['bytesRead'],64)
 def test_count_and_budget_reject_before_table(self):
  b=bytearray(fixture());struct.pack_into('<I',b,len(b)-20,524289);r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn('table count',r.stderr)
  r=self.read(fixture(),budget=64);self.assertNotEqual(r.returncode,0);self.assertIn('table byte',r.stderr)
 def test_foreign_key_and_name_offset_convention_fail_closed(self):
  b=bytearray(fixture());rows=len(b)-32-104
  for at,value,reason in [(rows,0,'name/key'),(rows+4,0,'offset convention')]:
   q=bytearray(b);struct.pack_into('<I',q,at,value);r=self.read(q);self.assertNotEqual(r.returncode,0);self.assertIn(reason,r.stderr)
 def test_selected_overflow_compression_mip_and_dimensions_reject(self):
  raw=fixture();rows=len(raw)-32-104
  for at,form,value,reason in [(0,'I',65537,'mip payload'),(4,'I',2147483647,'mip payload'),(8,'B',2,'mip payload'),(rows+24,'H',128,'texture layout'),(rows+8,'I',0xffffffff,'overlaps metadata')]:
   b=bytearray(raw);struct.pack_into('<'+form,b,at,value);r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn(reason,r.stderr)
 def test_mip_table_must_match_selected_physical_headers(self):
  raw=fixture();b=bytearray(raw);struct.pack_into('<I',b,8192,1)
  r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn('mip table offset mismatch',r.stderr)
 def test_actual_reader_packets_decode_and_bind_original_resident_bytes(self):
  import decode
  native=Path('/mnt/data/user/agent-state/the-traveler/world-route-native-fixtures-20261009-v1/observed-footprint-payloads')
  originals=[(native/('world_bob_startup.bundle-human_footprint_shoe_'+side+'_mud.xbm')).read_bytes()for side in ('left','right')]
  r=self.read(fixture([b[-696:]for b in originals]));self.assertEqual(r.returncode,0,r.stderr);record=json.loads(r.stdout)
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary)/'read';root.mkdir();(root/'inputs').mkdir();(root/'payloads').mkdir()
   for side,raw in zip(('left','right'),originals):(root/'inputs'/('human_footprint_shoe_'+side+'_mud.xbm')).write_bytes(raw)
   for e in record['selected']:
    for part in e['parts']:
     name='payloads/cache0-'+e['side']+'-mip'+str(part['mipIndex'])+'.bin';(root/name).write_bytes(base64.b64decode(part.pop('raw')));part['outputPath']=name
   receipt={'schemaVersion':1,'kind':'two_footprint_texture_cache_observation','selectedEntries':2,'stockWritten':False,'gameHookInstalled':False,'records':[record]};(root/'receipt.json').write_text(json.dumps(receipt))
   result=decode.decode(root,Path(temporary)/'decoded');self.assertTrue(result['originalResidentTailMatched']);self.assertEqual((Path(temporary)/'decoded/left.dds').stat().st_size,43832);self.assertFalse(result['originalUpperMipAuthorshipVerified'])
   # A perfectly valid altered resident packet must still reject provenance.
   part=record['selected'][0]['parts'][-1];packet=struct.pack('<IIB',len(zlib.compress(bytes(696))),696,0)+zlib.compress(bytes(696));(root/part['outputPath']).write_bytes(packet);part.update(bytes=len(packet),sha256=hashlib.sha256(packet).hexdigest());(root/'receipt.json').write_text(json.dumps(receipt))
   with self.assertRaisesRegex(ValueError,'resident mips differ'):decode.decode(root,Path(temporary)/'wrong')
 def test_bounded_inflate_rejects_bombs_trailing_and_bad_headers(self):
  import decode
  for raw in (zlib.compress(bytes(100000)),zlib.compress(bytes(696))+b'trailing',zlib.compress(bytes(696))[:-1]):
   packet=struct.pack('<IIB',len(raw),696,0)+raw
   with self.assertRaises(ValueError):decode.inflate(packet,696,0)
  with self.assertRaises(ValueError):decode.inflate(struct.pack('<IIB',6,696,1)+b'123456',696,0)
 def test_duplicate_name_rejects_and_expiry_zero_read(self):
  b=bytearray(fixture());strings=len(b)-32-104-sum(len(x)+1 for x in NAMES);first=NAMES[0].encode()+b'\0';second=NAMES[1].encode()+b'\0'
  # Use another left name with padding absorbed into string bytes and footer.
  b[strings+len(first):strings+len(first)+len(second)]=first
  struct.pack_into('<I',b,len(b)-16,len(first)*2)
  r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn('Duplicate selected',r.stderr)
  r=self.read(fixture(),cutoff='1970-01-01T00:00:00Z');self.assertNotEqual(r.returncode,0);self.assertIn('cutoff expired',r.stderr)
if __name__=='__main__':unittest.main()

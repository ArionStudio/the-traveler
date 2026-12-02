#!/usr/bin/env python3
import hashlib,json,struct,subprocess,tempfile,unittest,zlib,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
DOTNET=Path('/home/user/.local/share/sage-toolkit/dotnet/dotnet')
NAMES=['environment\\textures_tileable\\decals\\human\\human_footprint_shoe_'+side+'_mud.xbm' for side in ('left','right')]
KEYS=[0x569c9fec,0x4838523b]
def writer_fixture(tails=None):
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

old=types.SimpleNamespace(fixture=writer_fixture,NAMES=NAMES,KEYS=KEYS)
def fixture(native_offsets=False):
 raw=bytearray(old.fixture());struct.pack_into('<I',raw,len(raw)-4,7)
 if native_offsets:
  rows=len(raw)-32-104;names=old.NAMES;start=8192
  for side in range(2):
   struct.pack_into('<I',raw,rows+side*52+4,0 if side==0 else len(names[0])+1)
   struct.pack_into('<i',raw,rows+side*52+32,side*3)
   for part in range(3):
    absolute=struct.unpack_from('<I',raw,start+(side*3+part)*4)[0]
    struct.pack_into('<I',raw,start+(side*3+part)*4,absolute-side*4096)
 return bytes(raw)
class Metadata(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
  (cls.root/'TextureCacheMetadata.cs').write_bytes((HERE/'TextureCacheMetadata.cs').read_bytes())
  (cls.root/'m.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><LangVersion>5</LangVersion></PropertyGroup></Project>')
  (cls.root/'Program.cs').write_text('using System;using System.Text.Json;class P{static int Main(string[] a){try{var r=TravelerCacheMetadataReader.Observe(a[0],DateTime.Parse(a[1]).ToUniversalTime(),long.Parse(a[2]),long.Parse(a[3]),a[4]);Console.WriteLine(JsonSerializer.Serialize(r,new JsonSerializerOptions{IncludeFields=true}));return 0;}catch(Exception e){Console.Error.WriteLine(e.Message);return 1;}}}')
  r=subprocess.run([str(DOTNET),'build',str(cls.root/'m.csproj'),'-o',str(cls.root/'out'),'--nologo'],capture_output=True,text=True,timeout=60);assert r.returncode==0,r.stdout+r.stderr
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def read(self,raw,budget=134217728,cutoff='2099-01-01T00:00:00Z',length=None,footer=None):
  p=self.root/'synthetic.cache';p.write_bytes(raw)
  return subprocess.run([str(DOTNET),str(self.root/'out/m.dll'),str(p),cutoff,str(budget),str(len(raw)if length is None else length),footer or hashlib.sha256(raw[-32:]).hexdigest()],capture_output=True,text=True,timeout=8)
 def test_writer_and_author_conventions_observed_without_selecting_decoder(self):
  for native in (False,True):
   r=self.read(fixture(native));self.assertEqual(r.returncode,0,r.stderr);d=json.loads(r.stdout)
   self.assertEqual(d['state'],'diagnostic_old_layout_hypothesis');self.assertEqual(d['version'],7);self.assertFalse(d['payloadExtracted']);self.assertFalse(d['version7DecoderVerified'])
   self.assertEqual(len(d['selected']),2);self.assertLess(d['bytesRead'],3*d['tableBytes']+512)
   for e in d['selected']:
    self.assertTrue(e['nameOrdinalMatches']);self.assertEqual(e['nameStartMatches'],native);self.assertEqual(e['nameEndMatches'],not native);self.assertEqual(len(e['rowHex']),104);self.assertEqual(len(e['firstHeaderHex']),18)
    self.assertNotIn('parts',e);self.assertNotIn('raw',e)
 def test_real_native_footer_has_exact_old_layout_boundary(self):
  raw=bytes.fromhex('0abfe5abce02764e776c74008e630000a1f91b008f2401004843585407000000')
  _,pages,entries,names,mips,magic,version=struct.unpack('<QIIIIII',raw)
  tables=entries*52+names+mips*4
  self.assertEqual(tables,3458229);self.assertEqual(31255704789-tables-32,pages*4096);self.assertEqual(version,7)
 def test_exact_file_and_footer_binding_reject(self):
  raw=fixture()
  for kwargs,reason in [({'length':len(raw)+1},'Pinned cache size'),({'footer':'0'*64},'Pinned native footer')]:
   r=self.read(raw,**kwargs);self.assertNotEqual(r.returncode,0);self.assertIn(reason,r.stderr)
 def test_wrong_magic_or_version_reject_without_decoding(self):
  for at,val in [(-8,0),(-4,6),(-4,8)]:
   b=bytearray(fixture());struct.pack_into('<I',b,len(b)+at,val);r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn('observed HCXT',r.stderr)
 def test_admission_count_budget_boundary_and_expiry(self):
  cases=[]
  for at,val,reason in [(-20,524289,'count bounds'),(-24,3,'boundary hypothesis')]:
   b=bytearray(fixture());struct.pack_into('<I',b,len(b)+at,val);cases.append((b,{},reason))
  cases.extend([(fixture(),{'budget':64},'byte bounds'),(fixture(),{'cutoff':'1970-01-01T00:00:00Z'},'cutoff expired')])
  for raw,kw,reason in cases:r=self.read(raw,**kw);self.assertNotEqual(r.returncode,0);self.assertIn(reason,r.stderr)
 def test_duplicate_missing_target_and_bad_strings_reject(self):
  raw=fixture();rows=len(raw)-32-104;strings=8192+24
  for at,fmt,val,reason in [(rows+52,'I',old.KEYS[0],'Duplicate target key'),(rows,'I',0,'Two exact target'),(strings,'B',1,'name bounds')]:
   b=bytearray(raw);struct.pack_into('<'+fmt,b,at,val);r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn(reason,r.stderr)
 def test_page_outside_data_and_invalid_index_retained_without_following(self):
  b=bytearray(fixture());rows=len(b)-32-104;struct.pack_into('<I',b,rows+8,0xffffffff);struct.pack_into('<i',b,rows+32,-1)
  r=self.read(b);self.assertEqual(r.returncode,0,r.stderr);e=json.loads(r.stdout)['selected'][0]
  self.assertEqual(e['firstHeaderState'],'page_outside_old_data_boundary');self.assertIsNone(e['firstHeaderHex']);self.assertIsNone(e['firstIndexMipHex']);self.assertIsNone(e['endIndexMipHex'])
if __name__=='__main__':unittest.main()

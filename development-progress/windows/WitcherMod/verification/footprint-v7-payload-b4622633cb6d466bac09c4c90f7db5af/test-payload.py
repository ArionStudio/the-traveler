#!/usr/bin/env python3
import importlib.util,json,hashlib,struct,subprocess,tempfile,unittest,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('metadata_fixture',HERE.parent/'footprint-cache-v7-metadata-v1/test-metadata.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def fixture():
 b=bytearray(m.fixture(True));rows=len(b)-136
 for side in range(2):b[rows+side*52+38]=1
 return bytes(b)
def pins(b):
 pages,entries,names,mips=struct.unpack_from('<IIII',b,len(b)-24);start=pages*4096;rows=len(b)-136
 sha=lambda x:hashlib.sha256(x).hexdigest()
 return [str(len(b)),sha(b[-32:]),sha(b[start:-32]),sha(b[rows:rows+52]),sha(b[rows+52:rows+104])]
class Payload(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name)
  for path in [HERE/'TextureCachePayload.cs',HERE.parent/'footprint-cache-v7-metadata-v1/TextureCacheMetadata.cs']:(c.root/path.name).write_bytes(path.read_bytes())
  (c.root/'m.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><LangVersion>5</LangVersion></PropertyGroup></Project>')
  (c.root/'Program.cs').write_text('using System;using System.Text.Json;class P{static int Main(string[] a){try{var r=TravelerV7PayloadReader.Read(a[0],DateTime.Parse(a[1]).ToUniversalTime(),long.Parse(a[2]),long.Parse(a[3]),a[4],a[5],a[6],a[7]);Console.WriteLine(JsonSerializer.Serialize(r,new JsonSerializerOptions{IncludeFields=true}));return 0;}catch(Exception e){Console.Error.WriteLine(e.Message);return 1;}}}')
  r=subprocess.run([str(m.DOTNET),'build',str(c.root/'m.csproj'),'-o',str(c.root/'out'),'--nologo'],capture_output=True,text=True,timeout=60);assert r.returncode==0,r.stdout+r.stderr
 @classmethod
 def tearDownClass(c):c.tmp.cleanup()
 def read(self,b,p=None,budget=134217728,cutoff='2099-01-01T00:00:00Z'):
  path=self.root/'x.cache';path.write_bytes(b)
  return subprocess.run([str(m.DOTNET),str(self.root/'out/m.dll'),str(path),cutoff,str(budget),*(p or pins(b))],capture_output=True,text=True,timeout=8)
 def test_native_packed_count_relative_offsets_and_all_four_packets(self):
  r=self.read(fixture());self.assertEqual(r.returncode,0,r.stderr);d=json.loads(r.stdout)
  for side,e in enumerate(d['selected']):
   self.assertEqual(e['compression'],1);self.assertEqual(e['mipOffsets'],3)
   for i,p in enumerate(e['parts']):
    import base64
    b=base64.b64decode(p['raw']);self.assertEqual(hashlib.sha256(b).hexdigest(),p['sha256']);self.assertEqual(zlib.decompress(b[9:]),bytes([side*16+i])*p['uncompressedBytes'])
  self.assertLess(d['bytesRead'],134217728);self.assertFalse(d['nativeCookVerified'])
 def test_unsupported_compression_count_and_reserved_byte(self):
  for offset,value in [(36,4),(38,2),(39,1)]:
   b=bytearray(fixture());b[len(b)-136+offset]=value;r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn('shape/compression',r.stderr)
 def test_wrong_relative_index_and_offset(self):
  for offset,value,reason in [(8192,0,'relative mip'),(len(fixture())-136+32,6,'entry bounds')]:
   b=bytearray(fixture());struct.pack_into('<I',b,offset,value);r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn(reason,r.stderr)
 def test_corrupt_packet_and_trailing_size(self):
  for offset,fmt,value in [(8,'B',0),(4,'I',32769),(len(fixture())-136+12,'I',3000)]:
   b=bytearray(fixture());struct.pack_into('<'+fmt,b,offset,value);self.assertNotEqual(self.read(b).returncode,0)
 def test_native_pins_and_budget(self):
  b=fixture()
  for index in (1,2,3,4):
   p=pins(b);p[index]='0'*64;self.assertNotEqual(self.read(b,p=p).returncode,0)
  self.assertNotEqual(self.read(b,budget=100).returncode,0);self.assertNotEqual(self.read(b,cutoff='1970-01-01T00:00:00Z').returncode,0)
 def test_wrong_name_start_fails_even_when_row_hash_matches(self):
  b=bytearray(fixture());struct.pack_into('<I',b,len(b)-136+4,77);r=self.read(b);self.assertNotEqual(r.returncode,0);self.assertIn('row/name',r.stderr)
if __name__=='__main__':unittest.main()

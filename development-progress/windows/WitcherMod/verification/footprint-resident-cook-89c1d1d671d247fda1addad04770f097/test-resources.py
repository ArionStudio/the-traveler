import importlib.util,struct,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('reconstruct_resource',HERE/'reconstruct.py');R=importlib.util.module_from_spec(s);s.loader.exec_module(R)
ROOT=Path('/mnt/data/user/agent-state/the-traveler/footprint-cache-v7-payload-native-20261009-v1')
class Resources(unittest.TestCase):
 def pair(self,side):return (ROOT/'inputs'/('human_footprint_shoe_'+side+'_mud.xbm')).read_bytes(),(ROOT/'decoded'/(side+'.bc1')).read_bytes()
 def test_actual_native_cache_all_nine_inline_mips_crc_and_resident(self):
  for side in ['left','right']:
   original,pixels=self.pair(side);b=R.reconstruct(original,pixels,side);p=R.T.texture(b)
   self.assertEqual(len(b),45094);self.assertTrue(p['fullMipPayloadVerified']);self.assertEqual(sum(x['bytes']for x in p['mips']),43704);self.assertEqual(b[-704:],original[-704:])
 def test_every_original_property_name_and_type_preserved(self):
  for side in ['left','right']:
   old,pixels=self.pair(side);new=R.reconstruct(old,pixels,side);tables=[struct.unpack_from('<III',old,40+12*i)for i in range(10)];start=struct.unpack_from('<I',old,tables[4][0]+12)[0]
   self.assertEqual(old[160:tables[4][0]],new[160:tables[4][0]])
   body=old[start:];at=1
   while struct.unpack_from('<H',body,at)[0]:at+=4+struct.unpack_from('<I',body,at+4)[0]
   self.assertEqual(old[start:start+at+10],new[start:start+at+10])
 def test_independently_extract_inline_pixels_equals_exact_native_cache(self):
  for side in ['left','right']:
   old,pixels=self.pair(side);new=R.reconstruct(old,pixels,side);tables=[struct.unpack_from('<III',new,40+12*i)for i in range(10)];start=struct.unpack_from('<I',new,tables[4][0]+12)[0];body=new[start:];at=1
   while struct.unpack_from('<H',body,at)[0]:at+=4+struct.unpack_from('<I',body,at+4)[0]
   at+=10;found=[]
   for n in R.SIZES:
    at+=12;size=struct.unpack_from('<I',body,at)[0];at+=4;self.assertEqual(size,n);found.append(body[at:at+n]);at+=n
   self.assertEqual(b''.join(found),pixels)
 def test_corrupt_original_or_cache_or_wrong_side_rejects(self):
  old,p=self.pair('left')
  for a,b,side in [(old[:-1]+b'X',p,'left'),(old,p[:-1]+b'X','left'),(old,p,'right'),(old,p,'foreign')]:
   with self.assertRaises(ValueError):R.reconstruct(a,b,side)
 def test_header_chunk_and_inline_length_corruption_reject(self):
  old,p=self.pair('left');good=R.reconstruct(old,p,'left')
  for at in [32,45000,24]:
   b=bytearray(good);b[at]^=1
   with self.assertRaises(ValueError):R.T.texture(b)
if __name__=='__main__':unittest.main()

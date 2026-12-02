#!/usr/bin/env python3
"""Rebuild only two uncooked CBitmapTextures from native-observed cache pixels."""
import argparse,hashlib,importlib.util,json,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
DEC=HERE.parent/'footprint-cache-v7-payload-v1'
sp=importlib.util.spec_from_file_location('footprint_texture',HERE.parent/'footprint-texture-cache-v2-exact-path/texture_validation.py');T=importlib.util.module_from_spec(sp);sp.loader.exec_module(T)
ORIGINAL={'left':'076216c080207732f8cdfe3e1d62bc9f1e66eed01ab0b9665601684f08ad283f','right':'0d9417893a6bd63e475a108aee599d127bae5abae43505078e490bca76200e29'}
BC1={'left':'2ba04bee67d69592bca1e6626b567735d55c9fb479583c2ec2c4c06de48abb35','right':'2027de88a4278ee73372c43860ae87c1f8690903dd98fc5bdd442f60f3f33b30'}
SIZES=[32768,8192,2048,512,128,32,8,8,8]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,limit):return T.bounded(p)if limit==T.MAX_BYTES else _read(p,limit)
def _read(p,limit):
 p=Path(p)
 if any(a.is_symlink()for a in(p,*p.parents)):raise ValueError('Reconstruction symlink rejected')
 s=p.stat()
 if not p.is_file()or not 1<=s.st_size<=limit:raise ValueError('Reconstruction size bound')
 with p.open('rb')as f:b=f.read(limit+1)
 s2=p.stat()
 if len(b)!=s.st_size or(s.st_size,s.st_mtime_ns,s.st_ino)!=(s2.st_size,s2.st_mtime_ns,s2.st_ino):raise ValueError('Source changed during reconstruction')
 return b

def reconstruct(original,pixels,side):
 if side not in ORIGINAL or sha(original)!=ORIGINAL[side] or len(original)!=1354:raise ValueError('Exact original cooked footprint required')
 if sha(pixels)!=BC1[side]or len(pixels)!=43704:raise ValueError('Exact native resident-bound cache pixels required')
 proof=T.texture(original)
 if proof['exportFlags']!=8192 or original[-696:]!=pixels[-696:]:raise ValueError('Exact native resident tail required')
 ts=[struct.unpack_from('<III',original,40+12*i)for i in range(10)]
 index,flags,parent,length,start,template,digest=struct.unpack_from('<HHIIIII',original,ts[4][0])
 body=original[start:];at=1
 while struct.unpack_from('<H',body,at)[0]:
  n,t,size=struct.unpack_from('<HHI',body,at);at+=4+size
 at+=2
 prefix=body[:at+8];unknown,count=struct.unpack_from('<II',body,at)
 if count!=9:raise ValueError('Exact nine native mip descriptors required')
 at+=8;metadata=body[at:at+108];at+=108
 if len(metadata)!=108 or len(body[at:])!=704:raise ValueError('Native mip/resident layout changed')
 # Pinned SMipData.Write: flags0 writes each original width/height/blocksize,
 # followed by CByteArray (uint byte count + exact pixels). Cooked flags8192
 # omitted those arrays. All original CVariable properties and footer remain.
 newbody=bytearray(prefix);cursor=0
 for i,size in enumerate(SIZES):
  newbody.extend(metadata[i*12:(i+1)*12]);newbody.extend(struct.pack('<I',size));newbody.extend(pixels[cursor:cursor+size]);cursor+=size
 if cursor!=len(pixels):raise ValueError('Full nine-mip consumption required')
 newbody.extend(body[at:]);result=bytearray(original[:start])+newbody
 struct.pack_into('<H',result,ts[4][0]+2,0)
 struct.pack_into('<I',result,ts[4][0]+8,len(newbody));struct.pack_into('<I',result,ts[4][0]+20,T.crc(newbody))
 struct.pack_into('<I',result,40+4*12+8,T.crc(result[ts[4][0]:ts[4][0]+24]))
 struct.pack_into('<II',result,24,len(result),len(result));struct.pack_into('<I',result,32,0xdeadbeef);struct.pack_into('<I',result,32,T.crc(result[:160]))
 output=bytes(result);checked=T.texture(output)
 if not checked['fullMipPayloadVerified']or checked['residentMipBytes']!=696 or checked['exportFlags']!=0:raise ValueError('Uncooked resource readback failed')
 return output

def prepare(native_root,output):
 native_root=Path(native_root);output=Path(output)
 if output.exists():raise ValueError('Fresh private reconstructed output required')
 receipt=read(native_root/'receipt.json',1048576);decoded=read(native_root/'decoded/decode-receipt.json',1048576);j=json.loads(decoded)
 if j['nativeReceiptSHA256']!=sha(receipt)or j.get('originalResidentTailMatched')is not True:raise ValueError('Exact native cache/decode receipt required')
 rows={r['side']:r for r in j['rows']}
 if set(rows)!=set(ORIGINAL):raise ValueError('Two exact decoded sides required')
 files={};inputs=[]
 for side in ORIGINAL:
  op=native_root/'inputs'/('human_footprint_shoe_'+side+'_mud.xbm');pp=native_root/'decoded'/(side+'.bc1');original=read(op,4096);pixels=read(pp,65536)
  if rows[side]['originalCookedSHA256']!=sha(original)or rows[side]['fullBC1SHA256']!=sha(pixels):raise ValueError('Decode evidence changed')
  path='environment/textures_tileable/decals/human/human_footprint_shoe_'+side+'_mud.xbm';files[path]=reconstruct(original,pixels,side)
  inputs.extend([{'path':str(op),'sha256':sha(original),'bytes':len(original)},{'path':str(pp),'sha256':sha(pixels),'bytes':len(pixels)}])
 # Reobserve all authority/input bytes immediately before publishing artifacts.
 if read(native_root/'receipt.json',1048576)!=receipt or read(native_root/'decoded/decode-receipt.json',1048576)!=decoded:raise ValueError('Receipts changed before publication')
 for row in inputs:
  if sha(read(row['path'],65536))!=row['sha256']:raise ValueError('Input changed before publication')
 if any(p.is_symlink()for p in(output.parent,*output.parent.parents)):raise ValueError('Output symlink rejected')
 output.mkdir(parents=True)
 for n,b in files.items():p=output/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 result={'schemaVersion':1,'kind':'uncooked_footprints_reconstructed_from_observed_native_cache','nativeReceiptSHA256':sha(receipt),'decodeReceiptSHA256':sha(decoded),'sources':inputs,'resources':{n:{'sha256':sha(b),'bytes':len(b),'fullMipBytes':43704,'mipCount':9,'originalPropertiesAndResidentFooterPreserved':True}for n,b in files.items()},'nativeCacheAndResidentAssociationVerified':True,'originalUpperMipAuthorshipVerified':False,'nativeTextureParserVerified':False,'nativeCookVerified':False,'nativeRenderVerified':False,'installedWritesPerformed':False}
 (output/'reconstruction.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('native_root',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.native_root,a.output),indent=2))

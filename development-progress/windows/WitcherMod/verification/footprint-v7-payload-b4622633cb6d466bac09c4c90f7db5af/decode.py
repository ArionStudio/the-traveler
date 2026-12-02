#!/usr/bin/env python3
"""Bounded offline cache inflation with exact original cooked resident-tail proof."""
import argparse,hashlib,json,struct,zlib
from pathlib import Path
import texture_validation as texture
HERE=Path(__file__).resolve().parent
PINS={'left':'076216c080207732f8cdfe3e1d62bc9f1e66eed01ab0b9665601684f08ad283f','right':'0d9417893a6bd63e475a108aee599d127bae5abae43505078e490bca76200e29'}
KEYS={'left':'569c9fec','right':'4838523b'}
NAMES={s:'environment\\textures_tileable\\decals\\human\\human_footprint_shoe_'+s+'_mud.xbm'for s in PINS}
SIZES=(32768,8192,2048,696)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path,limit):
 path=Path(path)
 for p in (path,*path.parents):
  if p.is_symlink():raise ValueError('Symlink ancestry rejected')
 before=path.stat()
 if not path.is_file() or not 1<=before.st_size<=limit:raise ValueError('Bounded regular input required')
 with path.open('rb') as f:raw=f.read(limit+1)
 after=path.stat()
 if len(raw)!=before.st_size or (before.st_size,before.st_mtime_ns,before.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino):raise ValueError('Input changed during bounded read')
 return raw

def inflate(raw,expected,index):
 if not isinstance(raw,bytes) or not 15<=len(raw)<=65545:raise ValueError('Bounded mip packet required')
 compressed,size,mip=struct.unpack_from('<IIB',raw)
 if compressed!=len(raw)-9 or size!=expected or mip!=index:raise ValueError('Exact mip header required')
 d=zlib.decompressobj();plain=d.decompress(raw[9:],expected+1)
 if len(plain)!=expected or not d.eof or d.unused_data or d.unconsumed_tail:raise ValueError('Exact bounded zlib stream required')
 return plain

def dds(pixels):
 # Standard legacy DDS BC1 header: full nine-level chain, no native parser claim.
 header=[124,0xA1007,256,256,32768,0,9]+[0]*11+[32,4,int.from_bytes(b'DXT1','little'),0,0,0,0,0,0x401008,0,0,0,0]
 assert len(header)==31 and len(pixels)==43704
 return b'DDS '+struct.pack('<31I',*header)+pixels

def decode(root,output):
 root=Path(root);output=Path(output)
 if output.exists():raise ValueError('Fresh output directory required')
 raw_receipt=read(root/'receipt.json',1048576);receipt=json.loads(raw_receipt)
 if type(receipt.get('schemaVersion')) is not int or receipt.get('schemaVersion')!=1 or type(receipt.get('selectedEntries')) is not int or receipt.get('kind')!='two_footprint_texture_cache_observation' or receipt.get('selectedEntries')!=2 or receipt.get('stockWritten') is not False or receipt.get('gameHookInstalled') is not False:raise ValueError('Exact read-only two-entry receipt required')
 records=receipt.get('records')
 if not isinstance(records,list) or not 1<=len(records)<=32:raise ValueError('Bounded cache records required')
 selected=[]
 for record in records:
  if not isinstance(record,dict) or not isinstance(record.get('selected'),list) or len(record['selected'])>2:raise ValueError('Bounded selected rows required')
  for entry in record['selected']:selected.append((record,entry))
 if len(selected)!=2 or {e.get('side') for _,e in selected}!=set(PINS):raise ValueError('Exactly one entry per side required')
 snapshots={};rows=[];outputs={}
 for record,e in selected:
  side=e['side']
  if record.get('state')!='version7_native_layout_verified' or record.get('version')!=7 or e.get('compression')!=1 or e.get('cacheKey')!=KEYS[side] or e.get('depotName')!=NAMES[side]:raise ValueError('Exact selected native key/layout required')
  if [e.get(k)for k in ('width','height','mips','slices','format','format2','cube','uncompressedBytes','mipOffsets')]!=[256,256,9,1,7,4,0,43704,3]:raise ValueError('Exact footprint texture shape required')
  original_path=root/'inputs'/('human_footprint_shoe_'+side+'_mud.xbm');original=read(original_path,4096)
  if len(original)!=1354 or sha(original)!=PINS[side]:raise ValueError('Pinned original cooked resource required')
  result=texture.texture(original)
  if result['residentMipBytes']!=696 or result['exportFlags']!=8192:raise ValueError('Native resident mip proof required')
  snapshots[original_path]=sha(original)
  parts=e.get('parts')
  if not isinstance(parts,list) or len(parts)!=4:raise ValueError('Four mip packets required')
  decoded=[];packet_rows=[];paths=set()
  for i,part in enumerate(parts):
   name=part.get('outputPath')
   if not isinstance(name,str) or not __import__('re').fullmatch(r'payloads/cache[0-9]{1,2}-'+side+r'-mip[0-3]\.bin',name):raise ValueError('Owned packet path required')
   if name in paths:raise ValueError('Unique mip packet paths required')
   paths.add(name);packet_path=root/name;packet=read(packet_path,65545)
   if type(part.get('bytes')) is not int or len(packet)!=part['bytes'] or sha(packet)!=part.get('sha256') or part.get('mipIndex')!=3-i or part.get('uncompressedBytes')!=SIZES[i]:raise ValueError('Pinned packet/header identity required')
   plain=inflate(packet,SIZES[i],3-i);decoded.append(plain);snapshots[packet_path]=sha(packet)
   packet_rows.append({'path':name,'sha256':sha(packet),'decodedBytes':len(plain),'decodedSHA256':sha(plain)})
  if decoded[-1]!=original[-696:]:raise ValueError('Recovered resident mips differ from original native resource')
  pixels=b''.join(decoded);outputs[side+'.bc1']=pixels;outputs[side+'.dds']=dds(pixels)
  rows.append({'side':side,'depotName':NAMES[side],'cacheKey':KEYS[side],'sourceCache':record.get('path'),'tableSHA256':record.get('tableSHA256'),'tableRowSHA256':e.get('tableRowSHA256'),'originalCookedSHA256':PINS[side],'residentTailMatched':True,'residentTailSHA256':sha(decoded[-1]),'fullBC1Bytes':len(pixels),'fullBC1SHA256':sha(pixels),'packets':packet_rows})
 # Full receipt and all input bytes are reobserved before any output publication.
 if read(root/'receipt.json',1048576)!=raw_receipt:raise ValueError('Receipt changed during decode')
 for p,digest in snapshots.items():
  if sha(read(p,65545))!=digest:raise ValueError('Input changed before publication')
 for p in (output.parent,*output.parent.parents):
  if p.is_symlink():raise ValueError('Output symlink ancestry rejected')
 output.mkdir(parents=True)
 for name,raw in outputs.items():
  with (output/name).open('xb')as f:f.write(raw)
 result={'schemaVersion':1,'kind':'footprint_cache_resident_bound_decode','nativeReceiptSHA256':sha(raw_receipt),'rows':rows,'selectedCachePayloadsInflated':True,'originalResidentTailMatched':True,'originalUpperMipAuthorshipVerified':False,'footerChecksumVerified':False,'nativeTextureParserVerified':False,'nativeCookVerified':False,'nativeRenderVerified':False,'outputs':{n:{'bytes':len(b),'sha256':sha(b)}for n,b in outputs.items()}}
 with (output/'decode-receipt.json').open('x')as f:json.dump(result,f,indent=2);f.write('\n')
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(decode(a.root,a.output),indent=2))

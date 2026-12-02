#!/usr/bin/env python3
"""Read-only exact native DDS export comparison; no cook/render authority."""
from pathlib import Path
import hashlib,struct,argparse,json
PINS={'left':'2ba04bee67d69592bca1e6626b567735d55c9fb479583c2ec2c4c06de48abb35','right':'2027de88a4278ee73372c43860ae87c1f8690903dd98fc5bdd442f60f3f33b30'}
def validate(path,side):
 path=Path(path)
 if side not in PINS or any(p.is_symlink()for p in(path,*path.parents))or not path.is_file():raise ValueError('Exact side and regular owned DDS required')
 before=path.stat()
 if before.st_size!=128+43704:raise ValueError('Full nine-mip DDS size required')
 with path.open('rb')as f:raw=f.read(43833)
 after=path.stat()
 if len(raw)!=before.st_size or(before.st_size,before.st_mtime_ns,before.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino):raise ValueError('DDS changed during read')
 if raw[:4]!=b'DDS 'or struct.unpack_from('<I',raw,4)[0]!=124 or struct.unpack_from('<II',raw,12)!=(256,256)or struct.unpack_from('<I',raw,28)[0]!=9 or struct.unpack_from('<I',raw,76)[0]!=32 or raw[84:88]!=b'DXT1':raise ValueError('Exact 256x256 nine-mip DXT1 header required')
 pixels=raw[128:];digest=hashlib.sha256(pixels).hexdigest()
 if digest!=PINS[side]:raise ValueError('Native export pixels differ from resident-bound cache')
 return {'schemaVersion':1,'side':side,'path':str(path),'ddsSHA256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'fullMipBC1SHA256':digest,'nativeExportDecodedPixelsMatch':True,'originalUpperMipAuthorshipVerified':False,'nativeCookVerified':False,'nativeRenderVerified':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('path',type=Path);p.add_argument('--side',choices=PINS,required=True);print(json.dumps(validate(p.parse_args().path,p.parse_args().side),indent=2))

from pathlib import Path
import json,struct,collections

def parse(path):
 b=path.read_bytes();assert b[:4]==b'CR2W'
 tabs=[struct.unpack_from('<III',b,40+12*i) for i in range(10)];so,_,_=tabs[0];no,nc,_=tabs[1];names=[]
 for i in range(nc):
  off=struct.unpack_from('<I',b,no+8*i)[0];names.append(b[so+off:b.index(b'\0',so+off)].decode('utf-8',errors='replace'))
 def val(t,raw):
  if t=='CGUID' and len(raw)==16:return ''.join(raw[k:k+4][::-1].hex() for k in range(0,16,4))
  if t in ['LocalizedString','Uint32'] and len(raw)==4:return struct.unpack('<I',raw)[0]
  if (t in ['Int32'] or t.startswith(('ptr:','handle:'))) and len(raw)==4:return struct.unpack('<i',raw)[0]
  if t=='Bool' and len(raw)==1:return bool(raw[0])
  if (t.startswith('E') or t=='CName') and len(raw)==2:return names[struct.unpack('<H',raw)[0]]
  if t=='String':
   first=raw[0];length=first&63;off=1;shift=6;more=first&64
   while more:
    c=raw[off];off+=1;length|=(c&127)<<shift;shift+=7;more=c&128
   enc='utf-8' if first&128 else 'utf-16le';width=1 if first&128 else 2
   data=raw[off:off+length*width];return data.decode(enc,errors='replace')
  if t.startswith('array:') and ',ptr:' in t and len(raw)>=4 and (len(raw)-4)%4==0:
   count=struct.unpack_from('<I',raw)[0];items=list(struct.unpack_from('<'+'i'*((len(raw)-4)//4),raw,4));assert len(items)==count;return items
  if t=='Float' and len(raw)==4:return struct.unpack('<f',raw)[0]
  if t=='CVariant' and len(raw)>=6:
   typeidx,size=struct.unpack_from('<HI',raw);assert len(raw)==2+size
   return {'variantType':names[typeidx],'value':val(names[typeidx],raw[6:])}
  if t=='array:2,0,QuestScriptParam':
   count=struct.unpack_from('<I',raw)[0];items=[];pos=4
   for _ in range(count):
    item,pos=structval(raw,pos);items.append(item)
   assert pos==len(raw)
   return items
  return {'type':t,'hex':raw.hex()}
 def structval(raw,pos):
  assert raw[pos]==0;pos+=1;props={}
  while True:
   ni=struct.unpack_from('<H',raw,pos)[0]
   if ni==0:return props,pos+2
   ni,ti,size=struct.unpack_from('<HHI',raw,pos);stop=pos+4+size;assert stop<=len(raw) and size>=4
   props[names[ni]]=val(names[ti],raw[pos+8:stop]);pos=stop
 eo,ec,_=tabs[4];out=[];errors=[]
 for i in range(ec):
  cname,flags,parent,size,off,template,crc=struct.unpack_from('<HHIIIII',b,eo+24*i);assert off+size<=len(b)
  props={};pos=off+1
  if b[off]!=0:errors.append({'index':i+1,'reason':'unknown leading byte','byte':b[off]})
  else:
   while pos+2<=off+size:
    ni=struct.unpack_from('<H',b,pos)[0]
    if ni==0:break
    ni,ti,s=struct.unpack_from('<HHI',b,pos);stop=pos+4+s
    if stop>off+size or s<4:errors.append({'index':i+1,'reason':'property boundary invalid','offset':pos});break
    props[names[ni]]=val(names[ti],b[pos+8:stop]);pos=stop
  out.append({'index':i+1,'class':names[cname],'parent':parent,'props':props})
 return {'file':str(path),'exports':out,'errors':errors,'names':names}
if __name__=='__main__':
 r=Path('/tmp/witcher-cutoff-graphs');result={}
 for p in sorted(r.rglob('*.w2phase')):
  d=parse(p);rel=str(p.relative_to(r));result[rel]=d
  print(rel,'exports',len(d['exports']),'errors',len(d['errors']),collections.Counter(n['class'] for n in d['exports']).most_common(8))
 (r/'parsed-private.json').write_text(json.dumps(result,ensure_ascii=False))

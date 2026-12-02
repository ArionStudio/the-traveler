from pe_tools import *
import numpy as np
extra=[]
for m in re.finditer(rb'[\x20-\x7e]{4,100}\0',B):
 s=m[0][:-1].decode()
 if re.search(r'(?i)(thread|worker|processor|affinity|parallel|determin)',s) and not any(x in s for x in ['\\','::','.?','?','Fatal:', 'Error:','assert','@']) and len(s)<80:
  extra.append({'rva':hex(rva(m.start())),'text':s})
(ROOT/'broader-strings.json').write_text(json.dumps(extra,indent=2)+'\n')
print('strings',len(extra))
for d in extra:
 if d['text'][0] in '-/' or re.fullmatch(r'[A-Za-z_]{4,50}',d['text']): print(d)
t=next(s for s in sections if s[0]=='.text');T=memoryview(B)[t[3]:t[3]+t[2]];found=[]
# Search every possible RIP displacement byte position, without treating raw
# opcode matches as non-overlapping decoded instructions. Verify results in asm.
targets={0x9342ea0,0x9342ea8,0x9363990,0x9363998,0x8a32a7c,0x8a32a78}
for shift in range(4):
 n=(len(T)-shift)//4
 a=np.frombuffer(T[shift:shift+n*4],dtype='<i4').astype(np.int64)
 a+=np.arange(n,dtype=np.int64)*4+shift+t[1]+4
 for target in targets:
  for i in np.flatnonzero(a==target):
   at=shift+int(i)*4+t[1];found.append({'displacementRVA':hex(at),'target':hex(target),'bytesBefore':B[off(at)-4:off(at)+4].hex()})
(ROOT/'all-byte-count-refs.json').write_text(json.dumps(found,indent=2)+'\n');print('allrefs',json.dumps(found))
print('engineenv',cstr(0x52571f8))

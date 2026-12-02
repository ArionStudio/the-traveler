from pathlib import Path
import struct,re,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent;EXE=ROOT.parent/'wcc_lite.exe';b=EXE.read_bytes();assert hashlib.sha256(b).hexdigest()=='37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'
pe=struct.unpack_from('<I',b,0x3c)[0];n=struct.unpack_from('<H',b,pe+6)[0];optsize=struct.unpack_from('<H',b,pe+20)[0];imagebase=struct.unpack_from('<Q',b,pe+24+24)[0];sections=[]
for i in range(n):
 o=pe+24+optsize+i*40;name=b[o:o+8].rstrip(b'\0').decode();vs,rva,size,off=struct.unpack_from('<IIII',b,o+8);sections.append(dict(name=name,rva=rva,offset=off,size=size))
def rva(off):
 for s in sections:
  if s['offset']<=off<s['offset']+s['size']:return s['rva']+off-s['offset']
 raise ValueError(hex(off))
def off(rv):
 for s in sections:
  if s['rva']<=rv<s['rva']+s['size']:return s['offset']+rv-s['rva']
 raise ValueError(hex(rv))
def disasm(name,start,end):
 data=subprocess.check_output(['objdump','-d','-M','intel','--start-address='+hex(imagebase+start),'--stop-address='+hex(imagebase+end),str(EXE)]);(ROOT/(name+'.asm')).write_bytes(data);return data.decode()
if __name__=='__main__':
 targets={}
 for word in [b'GpuApi:  Using adapter',b'GpuApi:  Found D3D12 adapter',b'useGpuByVendorId']:
  at=b.find(word);targets[rva(at)]=word.decode()
 s=next(x for x in sections if x['name']=='.text');refs=[]
 for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]',b[s['offset']:s['offset']+s['size']]):
  at=s['offset']+m.start();rv=rva(at);target=rv+7+struct.unpack_from('<i',b,at+3)[0]
  if target in targets:refs.append(dict(instruction=hex(rv),target=hex(target),string=targets[target]))
 print(json.dumps({'imageBase':hex(imagebase),'sections':sections,'targets':{hex(k):v for k,v in targets.items()},'refs':refs},indent=2))
 (ROOT/'initial-refs.json').write_text(json.dumps({'imageBase':hex(imagebase),'refs':refs},indent=2)+'\n')
 for idx,ref in enumerate(refs):
  address=int(ref['instruction'],16);disasm('ref'+str(idx),address-0x180,address+0x120)

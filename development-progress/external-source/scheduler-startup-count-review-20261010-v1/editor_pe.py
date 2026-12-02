from pathlib import Path
import hashlib,json,re,struct,subprocess
ROOT=Path(__file__).parent
EXE=ROOT.parent/'windows-resume-20261010/editor.exe'
B=EXE.read_bytes();PE=struct.unpack_from('<I',B,0x3c)[0];OPT=PE+24;BASE=struct.unpack_from('<Q',B,OPT+24)[0]
assert hashlib.sha256(B).hexdigest()=='422cebbcefde36375908cdd78d097a4672ef26f28494b2f1dc09b66b7a72aa46'
sections=[]
for i in range(struct.unpack_from('<H',B,PE+6)[0]):
 o=OPT+struct.unpack_from('<H',B,PE+20)[0]+i*40
 name=B[o:o+8].rstrip(b'\0').decode();v,r,n,p=struct.unpack_from('<IIII',B,o+8);sections.append((name,r,n,p,v))
def off(rva):
 for name,r,n,p,v in sections:
  if r<=rva<r+n:return p+rva-r
 raise ValueError(hex(rva))
def rva(o):
 for name,r,n,p,v in sections:
  if p<=o<p+n:return r+o-p
 raise ValueError(hex(o))
def cstr(r):return B[off(r):].split(b'\0',1)[0].decode(errors='replace')
pdata=next(s for s in sections if s[0]=='.pdata');functions=[struct.unpack_from('<III',B,o)for o in range(pdata[3],pdata[3]+pdata[2]-11,12)]
def region(at):
 matches=[(s,e)for s,e,u in functions if s<=at<e]
 return matches[0]if matches else(at,at+256)
def disasm(name,start,end=None):
 if end is None:start,end=region(start)
 out=ROOT/(name+'.asm');out.write_bytes(subprocess.check_output(['objdump','-d',f'--start-address={BASE+start:#x}',f'--stop-address={BASE+end:#x}',str(EXE)]));return out

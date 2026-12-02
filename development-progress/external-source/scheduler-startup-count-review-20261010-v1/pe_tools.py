from pathlib import Path
import hashlib,json,re,struct,subprocess
ROOT=Path(__file__).parent
EXE=ROOT.parent/'windows-resume-20261010/wcc_lite.exe'
B=EXE.read_bytes();PE=struct.unpack_from('<I',B,0x3c)[0];OPT=PE+24;BASE=struct.unpack_from('<Q',B,OPT+24)[0]
assert hashlib.sha256(B).hexdigest()=='37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'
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
if __name__=='__main__':
 matches=[]
 for m in re.finditer(rb'[\x20-\x7e]{4,}\0',B):
  s=m[0][:-1].decode()
  if len(s)<190 and re.search(r'(?i)(num.?threads|max.?threads|num.?cores|thread.?count|thread.?limit|task.?scheduler|task.?manager|worker.?count|processor.?count|hardware.?concurr|thread.?pool|force.?determ|[-/]threads)',s):
   matches.append({'rva':hex(rva(m.start())),'text':s})
 (ROOT/'scheduler-strings.json').write_text(json.dumps(matches,indent=2)+'\n')
 imports=[];imp_rva,imp_size=struct.unpack_from('<II',B,OPT+112+8)
 for o in range(off(imp_rva),off(imp_rva)+imp_size,20):
  orig,t,f,name,iat=struct.unpack_from('<IIIII',B,o)
  if not name:break
  dll=cstr(name)
  for i in range(10000):
   v=struct.unpack_from('<Q',B,off(orig or iat)+8*i)[0]
   if not v:break
   if v>>63:continue
   fname=cstr(v+2)
   if re.search(r'(?i)(processor|affinity|environmentvariable|systeminfo)',fname):imports.append({'dll':dll,'name':fname,'iatRVA':hex(iat+8*i)})
 (ROOT/'cpu-imports.json').write_text(json.dumps(imports,indent=2)+'\n')
 disasm('hardware-topology-init',0x70f340)
 print(json.dumps({'strings':len(matches),'imports':imports,'topologyRegion':[hex(n)for n in region(0x70f340)]},indent=2))

import json,struct,importlib.util,contextlib,io
from pathlib import Path
root=Path(__file__).parent;spec=importlib.util.spec_from_file_location('dump',root/'inspect-minidump.py');m=importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):spec.loader.exec_module(m)
def addr(offset):
 for start,size,off in m.ranges:
  if off<=offset<off+size:return start+offset-off
 return None
matches=[]
for line in (root/'method-bytes/index.tsv').read_text().splitlines():
 filename,name,length=line.split('\t');body=(root/'method-bytes'/filename).read_bytes()
 if len(body)<30:continue
 start=0
 while True:
  pos=m.b.find(body,start)
  if pos<0:break
  a=addr(pos)
  matches.append({'name':name,'bytes':len(body),'dumpOffset':hex(pos),'nativeAddress':hex(a) if a else None});start=pos+len(body)
(root/'native-method-code-matches.json').write_text(json.dumps(matches,indent=2)+'\n')
print('Full matches',len(matches));print(json.dumps([x for x in matches if '/wp' in x['name']],indent=2))
base=int(m.regs['R13'],16);buf=m.memory(base-128,0x4000)
if buf:
 candidates=[]
 for i in range(0,len(buf)-7,8):
  v=struct.unpack_from('<Q',buf,i)[0]
  for entry in matches:
   if entry['nativeAddress']:
    a=int(entry['nativeAddress'],16)
    if a<=v<a+entry['bytes']:candidates.append({'fieldAddress':hex(base-128+i),'value':hex(v),'method':entry['name'],'codeOffset':v-a})
 print('Direct pointers in graph scratch',json.dumps(candidates,indent=2));(root/'graph-method-pointers.json').write_text(json.dumps(candidates,indent=2)+'\n')

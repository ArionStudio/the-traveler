from editor_pe import *
print('strings',[cstr(a)for a in [0x6ef4098,0x6ef40cc,0x6ef40d8]])
for i in range(8):
 at=struct.unpack_from('<Q',B,off(0x6ef4248)+i*8)[0];print('vtable',i,hex(at-BASE))
disasm('editor-fence-worker',0x3b76a80)
disasm('editor-flush-caller',0x4bd47f)
# Find editor command switch directly then its initialization sites.
t=next(s for s in sections if s[0]=='.text');T=B[t[3]:t[3]+t[2]]
strings=[]
for m in re.finditer(rb'-forcedeterminism\0',B):strings.append(rva(m.start()))
refs=[]
for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]',T):
 at=t[1]+m.start();dest=at+7+struct.unpack_from('<i',T,m.start()+3)[0]
 if dest in strings:refs.append({'rva':hex(at),'string':hex(dest),'region':[hex(x)for x in region(at)]});disasm('editor-determinism-'+hex(at),at-100,at+100)
(ROOT/'editor-switch-refs.json').write_text(json.dumps(refs,indent=2)+'\n');print('switch',refs)

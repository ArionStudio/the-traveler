from pe_tools import *
t=next(s for s in sections if s[0]=='.text');T=B[t[3]:t[3]+t[2]]
targets={0x562ca28,0x562ca38,0x562ca80,0x566fc60,0x569cf20,0x8a32a7c,0x4c47588,0x4c47340,0x4c47798,0x4c47918,0x4c47a38}
refs=[]
for m in re.finditer(rb'[\x48\x4c]?\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]|[\x48\x4c]?\x8b[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]|\xff[\x15\x25]',T):
 at=t[1]+m.start();end=at+len(m[0])+4;dest=end+struct.unpack_from('<i',T,m.end())[0]
 if dest in targets:refs.append({'rva':hex(at),'target':hex(dest),'region':[hex(x)for x in region(at)]})
(ROOT/'count-and-import-refs.json').write_text(json.dumps(refs,indent=2)+'\n')
disasm('hardware-topology-complete',0x70f340,0x70f610);disasm('crt-hardware-concurrency',0x2e42708)
for d in refs:
 if int(d['target'],16) in (0x562ca28,0x562ca38,0x562ca80,0x566fc60,0x569cf20):disasm('numthreads-'+d['rva'],int(d['rva'],16))
print(json.dumps(refs,indent=2))
print('topology literals',cstr(0x4ce9ba0),cstr(0x4ce9bb0),cstr(0x4ce9bc0))

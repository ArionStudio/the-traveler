from pe_tools import *
for at in [0x566fc70,0x569cf2c,0x562ca28,0x562ca38,0x562ca80]:print(hex(at),cstr(at))
t=next(s for s in sections if s[0]=='.text');T=B[t[3]:t[3]+t[2]]
targets={0x9342e78,0x9342ea0,0x9342ea8,0x9363968,0x9363990,0x9363998,0x1757690,0x2a62910,0x7081e0}
refs=[]
for m in re.finditer(rb'[\x48\x4c]?\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]|[\x48\x4c]?[\x8b\x63][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]|\xe8',T):
 at=t[1]+m.start();end=at+len(m[0])+4;dest=end+struct.unpack_from('<i',T,m.end())[0]
 if dest in targets:refs.append({'rva':hex(at),'target':hex(dest),'region':[hex(x)for x in region(at)]})
(ROOT/'configuration-call-refs.json').write_text(json.dumps(refs,indent=2)+'\n')
for d in refs:
 if int(d['target'],16) in (0x9342ea0,0x9342ea8,0x9363990,0x9363998):disasm('config-reader-'+d['rva'],int(d['rva'],16))
disasm('engine-env-reader',0x1754c68)
print(json.dumps(refs,indent=2))

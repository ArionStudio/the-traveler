import struct,json,hashlib
from pathlib import Path
root=Path(__file__).parent
b=(root/'editor.exe.28236.dmp').read_bytes()
def u32(p):return struct.unpack_from('<I',b,p)[0]
def u64(p):return struct.unpack_from('<Q',b,p)[0]
def string(p):return b[p+4:p+4+u32(p)].decode('utf-16le',errors='replace')
assert b[:4]==b'MDMP'
ns,dr=u32(8),u32(12)
streams={u32(dr+i*12):(u32(dr+i*12+4),u32(dr+i*12+8)) for i in range(ns)}
modules=[]
if 4 in streams:
 p=streams[4][1]
 for i in range(u32(p)):
  t=p+4+i*108;mod={'base':u64(t),'size':u32(t+8),'name':string(u32(t+20)),'timeDateStamp':u32(t+16)}
  cvsize,cvrva=u32(t+76),u32(t+80)
  if cvsize:mod['codeviewHex']=b[cvrva:cvrva+cvsize].hex()
  modules.append(mod)
def module(address):
 for m in modules:
  if m['base']<=address<m['base']+m['size']:return {'name':m['name'],'rva':hex(address-m['base']),'base':hex(m['base'])}
 return None
p=streams[6][1];tid=u32(p);ep=p+8
exception={'threadId':tid,'code':hex(u32(ep)),'flags':hex(u32(ep+4)),'address':hex(u64(ep+16)),'parameters':[hex(u64(ep+32+8*i)) for i in range(u32(ep+24))]}
cs,cr=u32(p+160),u32(p+164)
assert cs>=256
regs={name:hex(u64(cr+off)) for name,off in {'RAX':120,'RCX':128,'RDX':136,'RBX':144,'RSP':152,'RBP':160,'RSI':168,'RDI':176,'R8':184,'R9':192,'R10':200,'R11':208,'R12':216,'R13':224,'R14':232,'R15':240,'RIP':248}.items()}
exception['contextFlags']=hex(u32(cr+48));exception['module']=module(int(exception['address'],16));exception['registers']=regs
ranges=[]
if 5 in streams:
 p=streams[5][1]
 for i in range(u32(p)):
  t=p+4+i*16;ranges.append((u64(t),u32(t+8),u32(t+12)))
if 9 in streams:
 p=streams[9][1];offset=u64(p+8)
 for i in range(u64(p)):
  start,size=struct.unpack_from('<QQ',b,p+16+i*16);ranges.append((start,size,offset));offset+=size
if 3 in streams:
 p=streams[3][1]
 for i in range(u32(p)):
  t=p+4+i*48
  if u32(t)==tid:ranges.append((u64(t+24),u32(t+32),u32(t+36)))
def memory(address,size):
 for start,length,offset in ranges:
  if start<=address and address+size<=start+length:return b[offset+address-start:offset+address-start+size]
 return None
rip=int(regs['RIP'],16);sp=int(regs['RSP'],16)
code=memory(rip-32,160)
if code:(root/'fault-code-memory.bin').write_bytes(code)
fault=memory(rip,128)
if fault:(root/'fault-instruction-memory.bin').write_bytes(fault)
stack=memory(sp,4096) or memory(sp,1024) or memory(sp,256)
returns=[]
if stack:
 (root/'fault-stack.bin').write_bytes(stack)
 for i in range(0,len(stack)-7,8):
  v=struct.unpack_from('<Q',stack,i)[0];m=module(v)
  if m:returns.append({'stackOffset':hex(i),'address':hex(v),'module':m})
report={'dumpMD5':hashlib.md5(b).hexdigest(),'dumpSHA256':hashlib.sha256(b).hexdigest(),'streams':{k:{'size':v[0],'rva':v[1]} for k,v in streams.items()},'exception':exception,'candidateStackPointers':returns,'modules':modules,'memoryRangesCount':len(ranges),'faultCodeCaptured':bool(code)}
(root/'minidump-analysis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'exception':exception,'candidateStackPointers':returns[:18],'modulesCount':len(modules),'faultCodeCaptured':bool(code),'dumpMD5':report['dumpMD5']},indent=2))

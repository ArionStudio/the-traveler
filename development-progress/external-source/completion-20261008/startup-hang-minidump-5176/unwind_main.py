"""Bounded AMD64 metadata unwind of captured stack; unsupported cases stop.
Reference: https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64
No stack scanning: each next RIP is read only from computed return slot.
"""
import argparse,bisect,gzip,hashlib,json,re,struct
from pathlib import Path
import pefile
from inspect_hang_dump import inspect
REGS=['RAX','RCX','RDX','RBX','RSP','RBP','RSI','RDI','R8','R9','R10','R11','R12','R13','R14','R15']

def unwind(path,root,tid=24812):
 report=inspect(path);data=path.read_bytes();size,off=report['streams']['3'].values() # insertion order size,rva
 n=struct.unpack_from('<I',data,off)[0];stack=None
 for i in range(n):
  e=off+4+i*48
  if struct.unpack_from('<I',data,e)[0]==tid:
   start,length,rva=struct.unpack_from('<QII',data,e+24);stack=data[rva:rva+length];break
 if stack is None:raise ValueError('Exact thread missing')
 t=next(x for x in report['threads']if x['threadId']==tid);regs={k:int(v,16)for k,v in t['registers'].items()};initial=regs['RSP']
 def read(address,count=8):
  o=address-start
  if o<0 or o+count>len(stack):raise ValueError('Required stack bytes absent')
  return int.from_bytes(stack[o:o+count],'little')
 images={};frames=[];stop=None
 def image(mod):
  name=mod['name'].replace('\\','/').split('/')[-1]
  if name not in images:
   p=next((x for x in root.iterdir()if x.name.lower()==name.lower()),root/name)
   if not p.is_file():raise ValueError('Matching module image absent: '+name)
   pe=pefile.PE(str(p),fast_load=True)
   if pe.FILE_HEADER.TimeDateStamp!=mod['timeDateStamp'] or pe.OPTIONAL_HEADER.SizeOfImage!=mod['size']:raise ValueError('Module timestamp/image size mismatch')
   dd=pe.OPTIONAL_HEADER.DATA_DIRECTORY[3];raw=pe.get_data(dd.VirtualAddress,dd.Size)
   if len(raw)!=dd.Size or len(raw)%12:raise ValueError('Runtime function directory invalid')
   funcs=[struct.unpack_from('<III',raw,i)for i in range(0,len(raw),12)]
   if any(a>=b or not u for a,b,u in funcs)or any(funcs[i][0]>funcs[i+1][0]for i in range(len(funcs)-1)):raise ValueError('Runtime functions malformed')
   images[name]=(pe,funcs,[x[0]for x in funcs],hashlib.sha256(p.read_bytes()).hexdigest())
  return images[name]
 def apply(pe,rf,pc_rva,codes,depth=0):
  if depth>8:raise ValueError('Chained unwind bound')
  a,b,u=rf;hdr=pe.get_data(u,4)
  if len(hdr)!=4:raise ValueError('Missing unwind header')
  version=hdr[0]&7;flags=hdr[0]>>3;prolog=hdr[1];count=hdr[2];fp=hdr[3]&15;fp_off=hdr[3]>>4
  if version!=1 or flags&~7 or (flags&4 and flags&3):raise ValueError('Unsupported unwind version/flags')
  raw=pe.get_data(u+4,count*2)
  if len(raw)!=count*2:raise ValueError('Missing unwind codes')
  slot=0;offset=pc_rva-a
  while slot<count:
   co=raw[slot*2];op=raw[slot*2+1]&15;info=raw[slot*2+1]>>4;extra={0:0,1:1 if info==0 else 2,2:0,3:0,4:1,5:2,8:1,9:2}.get(op)
   if extra is None or slot+extra>=count:raise ValueError('Unsupported/malformed unwind operation '+str(op))
   if op==1 and info not in(0,1):raise ValueError('Unsupported allocation info')
   val=int.from_bytes(raw[(slot+1)*2:(slot+extra+1)*2],'little')if extra else 0
   if offset>=co or offset>=prolog:
    sp=regs['RSP'];saved_base=regs[REGS[fp]]-fp_off*16 if fp else sp
    if op==0:regs[REGS[info]]=read(sp);regs['RSP']+=8
    elif op==1:regs['RSP']+=val*8 if info==0 else val
    elif op==2:regs['RSP']+=info*8+8
    elif op==3:
     if not fp:raise ValueError('FP operation without frame register')
     regs['RSP']=regs[REGS[fp]]-fp_off*16
    elif op in(4,5):regs[REGS[info]]=read(saved_base+(val*8 if op==4 else val))
    elif op in(8,9):read(saved_base+(val*16 if op==8 else val),16)
    codes.append(dict(op=op,info=info,codeOffset=co,extraValue=val,rspAfter=hex(regs['RSP'])))
   slot+=1+extra
  if flags&4:
   chain=pe.get_data(u+4+((count+1)&~1)*2,12)
   if len(chain)!=12:raise ValueError('Missing chain')
   apply(pe,struct.unpack('<III',chain),0xffffffff,codes,depth+1)
  return dict(begin=hex(a),end=hex(b),unwindRva=hex(u),version=version,flags=flags,prologBytes=prolog,frameRegister=fp)
 for index in range(64):
  pc=regs['RIP'];sp=regs['RSP'];mod=next((m for m in report['modules']if m['base']<=pc<m['base']+m['size']),None)
  if not mod:stop='RIP outside captured modules';break
  name=mod['name'].replace('\\','/').split('/')[-1];rva=pc-mod['base'];row=dict(index=index,module=name,rva=hex(rva),rip=hex(pc),rsp=hex(sp),stackOffset=hex(sp-initial));frames.append(row)
  try:
   pe,funcs,begins,sha=image(mod);row['imageSHA256']=sha;lookup=rva if index==0 else rva-1;pos=bisect.bisect_right(begins,lookup)-1;rf=funcs[pos]if pos>=0 and lookup<funcs[pos][1]else None
   code=pe.get_data(rva,8);row['instructionBytes']=code.hex()
   # Ordinary captured returns are after calls. Do not reinterpret an epilog
   # (ret/pop/add rsp/lea rsp/jump) using full-prolog metadata.
   if rf and (code[:1]in[b'\xe9',b'\xeb'] or code[:1] and 0x58<=code[0]<=0x5f or code[:3]in[b'\x48\x83\xc4',b'\x48\x81\xc4',b'\x48\x8d\x65']):raise ValueError('Epilog requires instruction simulation; stop')
   ops=[];row['unwind']={'instructionRet':True}if code[:1]in[b'\xc3',b'\xc2']else apply(pe,rf,lookup,ops)if rf else {'leaf':True};row['operations']=ops
   return_slot=regs['RSP'];ret=read(return_slot);row['returnSlot']=hex(return_slot);row['returnAddress']=hex(ret);regs['RSP']+=8+(int.from_bytes(code[1:3],'little')if code[:1]==b'\xc2'else 0);regs['RIP']=ret
   if not ret:stop='Null terminal return';break
   if regs['RSP']<=sp or regs['RSP']-initial>len(stack):raise ValueError('Unwind stack progression/bound')
  except ValueError as e:row['unwindStopped']=str(e);stop=str(e);break
 targets={int(f['rva'],16)for f in frames if f['module'].lower()=='editor.exe'};best={};timestamp=None;base=None
 mp=root/'editor.map.gz'
 with gzip.open(mp,'rt',errors='strict')as src:
  for line in src:
   if 'Timestamp is 'in line:timestamp=line.strip()
   if 'Preferred load address is 'in line:base=int(line.split()[-1],16)
   match=re.match(r'\s+[0-9A-Fa-f]{4}:[0-9A-Fa-f]{8}\s+(\S+)\s+([0-9A-Fa-f]{16})\s+(.*)',line)
   if match and base:
    addr=int(match[2],16)-base
    for target in targets:
     if addr<=target and(target not in best or addr>best[target][0]):best[target]=(addr,match[1],match[3])
 editor=next(m for m in report['modules']if m['name'].lower().endswith('editor.exe'))
 if timestamp is None or f"{editor['timeDateStamp']:08x}"not in timestamp.lower():raise ValueError('Map timestamp not matched')
 for f in frames:
  target=int(f['rva'],16)
  if f['module'].lower()=='editor.exe'and target in best:
   address,symbol,obj=best[target];f['symbol']=symbol;f['symbolOffset']=hex(target-address);f['symbolObject']=obj
 return dict(schemaVersion=1,dumpSHA256=report['dumpSHA256'],threadId=tid,frames=frames,stopReason=stop,mapTimestamp=timestamp,stackScanUsed=False,exceptionHandlersExecuted=False,limitations=['Metadata unwind supports version1 listed GPR/stack and XMM span operations and bounded chain entries; unsupported/epilog cases stop.','Symbols are nearest lower public symbols from timestamp-matched map.','No diagnosis of traversal duration or hang cause follows solely from frames.'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dump',type=Path);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=unwind(a.dump,a.root);a.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'stop':r['stopReason'],'frames':[{'module':f['module'],'rva':f['rva'],'symbol':f.get('symbol'),'offset':f.get('symbolOffset')}for f in r['frames']]},indent=2))

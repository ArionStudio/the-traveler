#!/usr/bin/env python3
"""Read matched native wrapper/callee bytes; no native execution or Windows calls."""
from pathlib import Path
import hashlib,json,gzip,pefile
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
EXE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/startup-hang-minidump-5176/editor.exe')
PIN='422cebbcefde36375908cdd78d097a4672ef26f28494b2f1dc09b66b7a72aa46'
def proof():
 h=hashlib.sha256()
 with EXE.open('rb')as f:
  while b:=f.read(1048576):h.update(b)
 assert h.hexdigest()==PIN
 p=pefile.PE(str(EXE),fast_load=True);md=Cs(CS_ARCH_X86,CS_MODE_64);rows={}
 for label,rva,size in [('wrapper',0x3bfe8a0,0x160),('replaceAll',0x39e56f0,0x320)]:
  raw=p.get_data(rva,size);ins=[dict(address=hex(i.address),bytes=i.bytes.hex(),mnemonic=i.mnemonic,operands=i.op_str)for i in md.disasm(raw,0x140000000+rva)]
  rows[label]=dict(rva=hex(rva),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),instructions=ins)
 assert any(i['mnemonic']=='mov'and i['operands']=='r9b, 1'for i in rows['wrapper']['instructions'])
 assert any(i['mnemonic']=='call'and i['operands']=='0x1439e56f0'for i in rows['wrapper']['instructions'])
 for target in ['0x1439eade0','0x1439eb530']:
  assert sum(i['mnemonic']=='call'and i['operands']==target for i in rows['replaceAll']['instructions'])>=2
 symbols=[]
 with gzip.open(EXE.with_name('editor.map.gz'),'rt',errors='replace')as f:
  for line in f:
   if any(s in line for s in ['?funcStrReplaceAll@','?ReplaceAll@?$TString@D','?TrimLeft@?$TString@D','?TrimRight@?$TString@D']):symbols.append(line.strip())
 assert symbols
 return dict(schemaVersion=1,executableSHA256=PIN,disassembly=rows,mapSymbols=symbols,conclusion='Native script wrapper sets trim=true; matched ReplaceAll calls TrimLeft and TrimRight on segments/tail. Native runtime standalone-space loss independently observed.',nativeExecutionPerformed=False)
if __name__=='__main__':print(json.dumps(proof(),indent=2))

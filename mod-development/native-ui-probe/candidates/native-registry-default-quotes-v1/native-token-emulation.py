"""Execute matched AMD64 ParseToken bytes locally; TString/ASCII CRT boundaries stubbed."""
import hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import *
EXE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/startup-hang-minidump-5176/editor.exe')
EXPECTED='422cebbc'
pe=pefile.PE(str(EXE),fast_load=True)
IMAGE=0x140000000;CTOR=0x1439dfb70;MOVE=0x1439dfff0;DTOR=0x1439dfec0;ALNUM=0x1443b8df0;DIGIT=0x1443b90c0
TOKEN=0x143bdbaa0
CODE=pe.get_data(0x3bdb000,4096)
def token(text):
 raw=text.encode('ascii');u=Uc(UC_ARCH_X86,UC_MODE_64);u.mem_map(0x143bdb000,4096);u.mem_write(0x143bdb000,CODE)
 for a in (0x1439df000,0x1439e0000,0x1443b8000,0x1443b9000,0x4000000,0x5000000,0x6000000,0x7000000,0x9000000):u.mem_map(a,4096)
 u.mem_write(0x5000000,raw);u.mem_write(0x4000000,struct.pack('<QQQI',0x5000000,0x5000000+len(raw),0x5000000,0));u.mem_write(0x7000f00,struct.pack('<Q',0x9000000))
 u.reg_write(UC_X86_REG_RSP,0x7000f00);u.reg_write(UC_X86_REG_RCX,0x4000000);u.reg_write(UC_X86_REG_RDX,0x6000000);u.reg_write(UC_X86_REG_R8,0)
 strings={};stubs=[]
 def hook(uc,a,n,_):
  if a not in (CTOR,MOVE,DTOR,ALNUM,DIGIT):return
  c=uc.reg_read(UC_X86_REG_RCX);d=uc.reg_read(UC_X86_REG_RDX);z=uc.reg_read(UC_X86_REG_R8);stubs.append(hex(a))
  if a==CTOR:strings[c]=bytes(uc.mem_read(d,z));result=c
  elif a==MOVE:strings[c]=strings[d];result=c
  elif a==DTOR:result=0
  elif a==DIGIT:result=int(48<=c<=57)
  else:result=int(48<=c<=57 or 65<=c<=90 or 97<=c<=122)
  sp=uc.reg_read(UC_X86_REG_RSP);ret=struct.unpack('<Q',bytes(uc.mem_read(sp,8)))[0];uc.reg_write(UC_X86_REG_RAX,result);uc.reg_write(UC_X86_REG_RSP,sp+8);uc.reg_write(UC_X86_REG_RIP,ret)
 u.hook_add(UC_HOOK_CODE,hook)
 try:u.emu_start(TOKEN,0x9000000,count=10000)
 except Exception as e:raise RuntimeError((text,hex(u.reg_read(UC_X86_REG_RIP)),stubs)) from e
 consumed=struct.unpack('<Q',bytes(u.mem_read(0x4000010,8)))[0]-0x5000000
 return dict(source=text,success=bool(u.reg_read(UC_X86_REG_RAX)&255),token=strings.get(0x6000000,b'').decode(),consumed=consumed,remaining=text[consumed:],nativeAMD64CodeExecuted=True,stringAllocationAndASCIICRTStubbed=True,stubCalls=stubs)
if __name__=='__main__':
 rows=[token(x)for x in ('1:0:0:0','"1:0:0:0"','unused','"v2:Line%C32one%C13Line%C32two"')]
 assert rows[0]['token']=='1'and rows[0]['remaining']==':0:0:0'
 assert rows[1]['token']=='1:0:0:0'and rows[1]['remaining']==''
 assert rows[2]['token']=='unused'
 assert rows[3]['token']=='v2:Line%C32one%C13Line%C32two'
 print(json.dumps(dict(schemaVersion=1,parseTokenRVA='0x3bdbaa0',nativeCodePageSHA256=hashlib.sha256(CODE).hexdigest(),rows=rows,nativeWindowsExecution=False,wholeConfigLoaderEmulated=False),indent=2))

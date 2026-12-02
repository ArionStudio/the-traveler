import sys,base64,struct,json
from pathlib import Path
sys.path.insert(0,'/tmp/witcher-audit');from remote import ps
root=Path(__file__).parent
native='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit/bin/x64_redkit/editor.exe'
def chunk(offset,length):
 script="$s=[IO.File]::Open('"+native+"',[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite);$s.Seek("+str(offset)+",[IO.SeekOrigin]::Begin)|Out-Null;$b=New-Object byte[] "+str(length)+";$n=$s.Read($b,0,$b.Length);$s.Dispose();[Convert]::ToBase64String($b,0,$n);exit 0"
 return base64.b64decode(ps(script))
h=chunk(0,8192);pe=struct.unpack_from('<I',h,60)[0];assert h[pe:pe+4]==b'PE\0\0';count=struct.unpack_from('<H',h,pe+6)[0];opt=struct.unpack_from('<H',h,pe+20)[0];section_start=pe+24+opt;sections=[]
for i in range(count):
 off=section_start+i*40;name=h[off:off+8].rstrip(b'\0').decode();vs,va,rs,ra=struct.unpack_from('<IIII',h,off+8);sections.append({'name':name,'virtualAddress':va,'virtualSize':vs,'rawSize':rs,'rawAddress':ra})
(root/'editor-pe-sections.json').write_text(json.dumps(sections,indent=2)+'\n')
def getcode(rva,size,name):
 s=next(s for s in sections if s['virtualAddress']<=rva<s['virtualAddress']+max(s['virtualSize'],s['rawSize']));offset=rva-s['virtualAddress']+s['rawAddress'];data=chunk(offset,size);(root/name).write_bytes(data);return len(data)
print('fault-function',getcode(0x49b6000,0x2000,'fault-native-function.bin'))
print('called-node-factory',getcode(0x49bc200,0x700,'fault-native-factory.bin'))
print('immediate-caller',getcode(0x49b6600,0x400,'fault-native-caller.bin'))

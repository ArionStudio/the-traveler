"""Inspect bounded external hang dump. Stack values are candidates, not unwound frames."""
import argparse,hashlib,json,struct
from pathlib import Path

def inspect(path):
    if path.stat().st_size>128*1024*1024:raise ValueError('Dump exceeds private capture bound')
    data=path.read_bytes()
    def block(offset,size):
        if offset<0 or size<0 or offset+size>len(data):raise ValueError('Dump span outside artifact')
        return data[offset:offset+size]
    def u32(offset):return struct.unpack('<I',block(offset,4))[0]
    def u64(offset):return struct.unpack('<Q',block(offset,8))[0]
    def string(offset):
        count=u32(offset)
        if count>8192 or count%2:raise ValueError('Invalid bounded native module string')
        return block(offset+4,count).decode('utf-16le')
    if block(0,4)!=b'MDMP':raise ValueError('Not a minidump')
    count,directory=u32(8),u32(12)
    if count>256:raise ValueError('Stream count bound')
    streams={}
    for index in range(count):
        position=directory+12*index;kind,size,offset=u32(position),u32(position+4),u32(position+8)
        if kind==0 and size==0:continue # Native directory may contain repeated unused slots.
        if kind in streams:raise ValueError('Duplicate native stream')
        block(offset,size);streams[kind]=(size,offset)
    modules=[]
    if 4 in streams:
        size,offset=streams[4];n=u32(offset)
        if n>4096 or 4+n*108>size:raise ValueError('Module count/stream bound')
        for index in range(n):
            entry=offset+4+index*108
            modules.append(dict(base=u64(entry),size=u32(entry+8),name=string(u32(entry+20)),timeDateStamp=u32(entry+16)))
    def module(address):
        for m in modules:
            if m['base']<=address<m['base']+m['size']:
                return dict(name=m['name'],rva=hex(address-m['base']),base=hex(m['base']))
        return None
    handles=[]
    if 12 in streams:
        size,offset=streams[12];header,entry_size,n=u32(offset),u32(offset+4),u32(offset+8)
        if header<16 or entry_size not in(32,40)or n>8192 or header+n*entry_size>size:raise ValueError('HandleData native bounds')
        for index in range(n):
            e=offset+header+entry_size*index;type_rva,name_rva=u32(e+8),u32(e+12)
            handles.append(dict(handle=hex(u64(e)),type=None if type_rva==0 else string(type_rva),
                name=None if name_rva==0 else string(name_rva),attributes=hex(u32(e+16)),grantedAccess=hex(u32(e+20)),
                handleCount=u32(e+24),pointerCount=u32(e+28),objectInfoRva=None if entry_size==32 else u32(e+32)))
    thread_info={}
    if 17 in streams:
        size,offset=streams[17];header,entry_size,n=u32(offset),u32(offset+4),u32(offset+8)
        if header<12 or entry_size<64 or n>2048 or header+n*entry_size>size:raise ValueError('ThreadInfo native bounds')
        for index in range(n):
            e=offset+header+entry_size*index
            thread_info[u32(e)]=dict(dumpFlags=hex(u32(e+4)),dumpError=hex(u32(e+8)),exitStatus=hex(u32(e+12)),
                createTime=u64(e+16),exitTime=u64(e+24),kernelMs=u64(e+32)/10000,userMs=u64(e+40)/10000,
                startAddress=hex(u64(e+48)),startModule=module(u64(e+48)))
    threads=[]
    if 3 in streams:
        size,offset=streams[3];n=u32(offset)
        if n>2048 or 4+n*48>size:raise ValueError('ThreadList native bounds')
        for index in range(n):
            entry=offset+4+index*48;tid=u32(entry)
            start,length,stack_rva=u64(entry+24),u32(entry+32),u32(entry+36)
            ctx_size,ctx_rva=u32(entry+40),u32(entry+44)
            row=dict(threadId=tid,suspendCount=u32(entry+4),stackBytes=length,threadInfo=thread_info.get(tid))
            context=block(ctx_rva,ctx_size)
            if ctx_size>=256 and u32(ctx_rva+48)&0x100000:
                registers={name:hex(u64(ctx_rva+off))for name,off in {'RAX':120,'RCX':128,'RDX':136,'RBX':144,'RSP':152,'RBP':160,'RSI':168,'RDI':176,'R8':184,'R9':192,'R10':200,'R11':208,'R12':216,'R13':224,'R14':232,'R15':240,'RIP':248}.items()}
                row.update(registers=registers,instructionModule=module(int(registers['RIP'],16)))
                sp=int(registers['RSP'],16);candidates=[]
                stack=block(stack_rva,length)
                if start<=sp<start+length:
                    begin=sp-start;sample=stack[begin:begin+4096]
                    for p in range(0,len(sample)-7,8):
                        address=struct.unpack_from('<Q',sample,p)[0];mapped=module(address)
                        if mapped:candidates.append(dict(stackOffset=hex(p),address=hex(address),module=mapped))
                        if len(candidates)>=32:break
                row['candidateStackPointers']=candidates
            else:row['contextReason']='missing or not recognized AMD64 context'
            threads.append(row)
    return dict(schemaVersion=1,dumpSHA256=hashlib.sha256(data).hexdigest(),bytes=len(data),flags=hex(u64(24)),
        streams={str(k):dict(size=v[0],rva=v[1])for k,v in streams.items()},exceptionStreamPresent=6 in streams,
        threadInfoPresent=17 in streams,handleDataPresent=12 in streams,handles=handles,threads=threads,modules=modules,
        stackUnwound=False,symbolsResolved=False,causeIdentified=False,
        limitations=['Stack pointer candidates are data values, not verified call frames.','Thread contexts are one point-in-time observation.','No exception stream is expected in this external hang capture.'])

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('dump',type=Path);parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=inspect(args.dump);text=json.dumps(result,indent=2)+'\n'
    if args.output:
        with args.output.open('x')as output:output.write(text)
    else:print(text,end='')

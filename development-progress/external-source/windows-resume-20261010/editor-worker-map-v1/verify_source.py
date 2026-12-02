from pathlib import Path
import hashlib,json,re,sys
P=Path(__file__).parent
base=P.parent/'editor-load-hang-sample-v2/OwnedThreadContext.cs'
s=(P/'OwnedSchedulerMap.cs').read_text(); ps=(P/'sample.ps1').read_text(); context=(P/'OwnedThreadContext.cs').read_text()
expected=base.read_text().replace('public string Rip, Rsp, ContextBase64','public string Rip, Rsp, Rcx, ContextBase64').replace('0x100001','0x100003').replace('GetThreadContext X64 CONTROL','GetThreadContext X64 CONTROL|INTEGER').replace('result.Rip=unchecked','result.Rcx=unchecked((ulong)Marshal.ReadInt64(context,0x80)).ToString("X16");\n    result.Rip=unchecked')
checks=[]
def check(name,ok):
 assert ok,name
 checks.append(name)
check('context helper differs only by integer register capture and RCX output',context==expected)
for file in ['OwnedSchedulerMap.cs','OwnedThreadContext.cs']:
 check(file+' SHA pinned by coordinator',hashlib.sha256((P/file).read_bytes()).hexdigest() in ps)
check('no default context capture', '[switch]$CaptureContexts' in ps and 'if($CaptureContexts){\n  foreach' in ps)
check('no mapper suspension or memory-write API',not any(x in s for x in ['SuspendThread','WriteProcessMemory','TerminateThread','TerminateProcess','SetThreadContext']))
check('duplicate obtains only limited thread query rights without closing source','out duplicate,0x800,false,0)' in s)
check('duplicate closes in finally','finally{if(duplicate!=IntPtr.Zero)CloseHandle(duplicate);}' in s)
check('target process handle always closes','finally{if(process!=IntPtr.Zero)CloseHandle(process);}' in s)
check('exact16 count','Check(count==16,' in s)
check('owner/vtable/index bound',all(x in s for x in ['Worker vtable mismatch','Worker scheduler owner mismatch','Worker index mismatch','Target handle is not an owned thread']))
check('table identity read again',all(x in s for x in ['Scheduler array changed','Worker array changed','Scheduler owner changed','Worker identity changed during mapping']))
check('bounded reads and elapsed',all(x in s for x in ['result.ReadCount<=100','result.BytesRead<=16384','count<=512','clock.ElapsedMilliseconds<=10000']))
check('fresh output only','[IO.FileMode]::CreateNew' in ps)
check('fixed process tuple',all(x in ps for x in ['$ownedId=9716','2026-10-10T13:12:55.7327540Z','568ae3db125749a98cd6387147e5eaf9/bin/x64_RedKit/editor.exe']))
check('full binary hash bound','422cebbcefde36375908cdd78d097a4672ef26f28494b2f1dc09b66b7a72aa46' in ps)
check('mapped exact fence sentinel','48-8B-41-28-8B-10-3B-51-38-72-F5' in s)
check('optional capture resume failure halts','Thread resume unconfirmed; stop sampling' in ps)
check('counter addresses not invented','Counter pointer addresses require a separate validated task read' in ps)
report={'status':'PASS','kind':'Linux source consistency guards; not C# compilation or Win32 behavioral execution','checks':checks,'runtimeExecuted':False,'compiled':False,'sources':[{'path':str(P/f),'sha256':hashlib.sha256((P/f).read_bytes()).hexdigest(),'bytes':(P/f).stat().st_size}for f in ['OwnedSchedulerMap.cs','OwnedThreadContext.cs','sample.ps1']], 'staticEvidence':str(P.parent.parent/'scheduler-startup-count-review-20261010-v1/editor-findings.json'),'limits':['Read-only mapping duplicates query-only thread handles into sampler; target handles remain open and unchanged.','Default mode does not suspend threads. Optional -CaptureContexts pauses only the exact mapped threads, one at a time, using the existing resume-in-finally helper.','Mapping is sequential with identity rereads, not an atomic thread-state snapshot.','No Linux C# or PowerShell compiler available; native compile/runtime remains unverified.']}
(P/'preparation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'PASS','sourceGuards':len(checks),'reportSHA256':hashlib.sha256((P/'preparation.json').read_bytes()).hexdigest()}))

from pathlib import Path
import ast,datetime,hashlib,importlib.util,json,tempfile
HERE=Path(__file__).resolve().parent
script=HERE/'worldmap/import-candidate.py';helper=HERE/'worldmap/run-owned-context-import.ps1'
def load():
 spec=importlib.util.spec_from_file_location('affinity_offline',script);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def reject(fn):
 try:fn()
 except (ValueError,RuntimeError):return
 raise AssertionError('Expected rejection before remote binding')
def run():
 m=load();h=helper.read_text();py=script.read_text();cases=[]
 def passed(name):cases.append(name)
 prep=json.loads((HERE/'preparation.json').read_text());assert m.sha(helper)==m.HELPER_SHA256==prep['helperSHA256'];assert m.sha(script)==prep['scriptSHA256'];assert m.sha(m.BUILD/'panel_worldmap.candidate.swf')==m.EXPECTED_SOURCE_SHA256==prep['sourceSHA256'];passed('Exact helper, uploader and combined66 SWF pins')
 assert '-cne $expectedName' in h and '-cne $expectedArguments' in h and '$TimeoutMs -ne 90000' in h;assert m.NAME in h and m.SOURCE in h and m.OUTPUT in h;passed('Helper accepts only exact operation, source, output and timeout')
 assert h.index('Get-Process -Name wcc_lite')<h.index('[void]$p.Start()');assert h.index("$source -Algorithm SHA256")<h.index('[void]$p.Start()');passed('Helper rejects active WCC or changed source before process start')
 assert h.index('try{\n $timer.Start()')<h.index('[void]$p.Start()');assert 'if($started -and !$p.HasExited)' in h and '$p.Kill()' in h;passed('Successful process start is inside owned cleanup lifecycle')
 assert 'ProcessorAffinity=' not in h and not any(t in h for t in ['Stop-Process','taskkill','GetProcessById','Set-ItemProperty','SetEnvironmentVariable']);passed('No affinity, foreign PID kill or global configuration')
 assert h.index('ReadToEndAsync')<h.index('Wait-Until 20000');assert 'WaitAll([Threading.Tasks.Task[]]@($stdout,$stderr),10000)' in h;passed('Async output and bounded final capture')
 assert all(x in h for x in ['Wait-Until 20000','Wait-Until 30000','Wait-Until $TimeoutMs','TotalCpuMilliseconds','UserCpuMilliseconds','PrivilegedCpuMilliseconds','$p.Threads','$p.Modules']);passed('Requested CPU, thread, module and affinity sampling timeline')
 assert "if($p.WaitForExit(5000)){$r.Status='timeout-owned-process-stopped'}else{$r.Status='timeout-owned-process-stop-unconfirmed'}" in h;passed('Unconfirmed stop is never reported stopped')
 base=str(HERE.parent/'protected-five-before.json');assert len(m.protected_baseline(base))==5
 reject(lambda:m.main(['--protected-baseline',base,'--not-after','2000-01-01T00:00:00Z']));near=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=100)).isoformat();reject(lambda:m.main(['--protected-baseline',base,'--not-after',near]));passed('Exact baseline and110 second cutoff reserve before remote binding')
 with tempfile.TemporaryDirectory(dir=HERE,prefix='offline-')as tmp:
  old=m.BUILD;m.BUILD=Path(tmp);(m.BUILD/helper.name).write_bytes(b'changed');(m.BUILD/'panel_worldmap.candidate.swf').write_bytes((old/'panel_worldmap.candidate.swf').read_bytes());future=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=1)).isoformat();reject(lambda:m.main(['--protected-baseline',base,'--not-after',future]));m.BUILD=old
 passed('Changed local helper rejected before transport binding')
 tree=ast.parse(py);main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');checks=[n for n in main.body if isinstance(n,ast.If)and ast.unparse(n.test).startswith(('receipt.get(',"receipt['Status']"))];assert len(checks)==2
 func=ast.FunctionDef(name='validate',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg='receipt')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=checks,decorator_list=[]);ns={'HELPER_SHA256':m.HELPER_SHA256};exec(compile(ast.fix_missing_locations(ast.Module(body=[func],type_ignores=[])),'actual-receipt-gates','exec'),ns)
 good={'HelperSHA256':m.HELPER_SHA256,'NoWccActiveBeforeStart':True,'OutputCaptureComplete':True,'Status':'exited','ExitCode':0};ns['validate'](good)
 for field,value in [('HelperSHA256','0'*64),('NoWccActiveBeforeStart',False),('OutputCaptureComplete',False),('Status','timeout-owned-process-stopped'),('Status','owned-process-stop-unconfirmed'),('ExitCode',-1)]:reject(lambda:ns['validate']({**good,field:value}))
 passed('Actual receipt gates accept exited0 and reject6 malformed, timedout or incomplete receipts')
 c=(HERE/'worldmap/OwnedThreadContext.cs').read_text();assert c in h and hashlib.sha256(c.encode()).hexdigest()==prep['csharpSHA256'];passed('C# sampler exactly embedded and pinned')
 assert 'OpenProcess(0x410,false,processId)' in c and 'OpenThread(0x4A,false,threadId)' in c;assert all(t not in c for t in ['WriteProcessMemory','SetThreadContext','DebugActiveProcess','VirtualAllocEx']);passed('Read-only process rights and bounded thread rights')
 assert 'creation!=expectedCreationFileTime' in c and 'StringComparison.OrdinalIgnoreCase' in c and 'GetProcessIdOfThread(thread)!=processId' in c;passed('Opened process creation, image and thread-owner identity checks')
 assert 'IntPtr.Size!=8' in c and 'if(wow64)' in c and 'AllocHGlobal(1232+15)' in c and '&~15L' in c and 'WriteInt32(context,0x30,0x100001)' in c and 'ReadInt64(context,0xF8)' in c and 'ReadInt64(context,0x98)' in c;passed('Explicit X64 CONTROL layout, alignment and original allocation release')
 assert 'byte[] stack=new byte[256]' in c and 'new UIntPtr(256)' in c and 'length>256' in c and 'StackReadSucceeded=readOk' in c;passed('Fixed256-byte stack read with actual byte count and error')
 assert c.count('=SuspendThread(thread)')==1 and c.count('=ResumeThread(thread)')==1 and 'if(suspended)' in c and 'previous!=UInt32.MaxValue' in c;assert c.index('} finally {')<c.index('=ResumeThread(thread)');passed('Exactly one matching resume in finally for every successful suspend')
 assert 'ResumeAttempted -and !$context.ResumeSucceeded' in h and "if($resumeFailure){throw 'Owned thread resume failed; stop diagnostic process'}" in h;passed('Resume failure publishes evidence then triggers owned process cleanup')
 assert 'Select-Object -First 3' in h and 'Sort-Object StartUtc | Select-Object -First 1' in h and '$selectedThreads += $earliest[0]' in h and 'RipModuleOffsetHex' in h;passed('Top3 CPU plus earliest-created thread, with raw RIP module offset')
 result={'offlineCases':len(cases),'cases':cases,'WindowsOperationsPerformed':False,'PowerShellRuntimeExecuted':False,'sha256':{'helper':m.sha(helper),'uploader':m.sha(script)}};(HERE/'offline-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run()

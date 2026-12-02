param(
 [int]$TargetPid=5176,
 [string]$ExpectedStartUtc='2026-10-08T21:50:02.1249560Z',
 [string]$ExpectedExecutable='C:\WitcherMod\verification\desktop-runner-v1\runtime\568ae3db125749a98cd6387147e5eaf9\bin\x64_RedKit\editor.exe',
 [string]$CaptureId=[Guid]::NewGuid().ToString('N'),
 [int]$TimeoutMs=30000
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if(-not [Environment]::Is64BitProcess -or $TargetPid -le 0 -or $CaptureId -cnotmatch '^[0-9a-f]{32}$' -or $TimeoutMs -lt 1000 -or $TimeoutMs -gt 30000){throw 'Exact 64-bit bounded capture required'}
if($ExpectedExecutable.Replace('\','/') -ine 'C:/WitcherMod/verification/desktop-runner-v1/runtime/568ae3db125749a98cd6387147e5eaf9/bin/x64_RedKit/editor.exe'){throw 'Only the exact owned copied runtime is permitted'}
$expected=[DateTimeOffset]::Parse($ExpectedStartUtc).UtcDateTime
function PinnedProcess {
 $p=[Diagnostics.Process]::GetProcessById($TargetPid)
 if($p.HasExited -or $p.StartTime.ToUniversalTime().Ticks -ne $expected.Ticks -or -not [string]::Equals($p.MainModule.FileName,$ExpectedExecutable,[StringComparison]::OrdinalIgnoreCase)){throw 'Pinned copied editor identity changed'}
 return $p
}
function NoReparse([string]$path){
 $current=$path
 while($current){
  if([IO.Directory]::Exists($current) -or [IO.File]::Exists($current)){
   if(([IO.File]::GetAttributes($current) -band [IO.FileAttributes]::ReparsePoint) -ne 0){throw 'Diagnostic ancestry contains reparse point'}
  }
  $parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent
 }
}
$before=PinnedProcess
$directory='C:\WitcherMod\verification\desktop-runner-v1\isolation-diagnostics\'+$CaptureId
NoReparse $directory
if([IO.Directory]::Exists($directory) -or [IO.File]::Exists($directory)){throw 'Capture ID already reserved'}
Add-Type -TypeDefinition @'
using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
public static class TravelerSmallDump {
 [DllImport("kernel32.dll",SetLastError=true)] private static extern IntPtr OpenProcess(uint rights,bool inherit,uint pid);
 [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr handle);
 [DllImport("C:\\Windows\\System32\\dbghelp.dll",SetLastError=true)]
 [return:MarshalAs(UnmanagedType.Bool)] private static extern bool MiniDumpWriteDump(IntPtr process,uint pid,IntPtr file,uint flags,IntPtr exception,IntPtr streams,IntPtr callback);
 [UnmanagedFunctionPointer(CallingConvention.Winapi)] [return:MarshalAs(UnmanagedType.Bool)]
 private delegate bool DumpCallback(IntPtr parameter,IntPtr input,IntPtr output);
 // Microsoft minidumpapiset.h includes pshpack4.h for these callback structs.
 [StructLayout(LayoutKind.Sequential,Pack=4)] private struct InputHeader {public uint ProcessId;public IntPtr ProcessHandle;public uint CallbackType;}
 [StructLayout(LayoutKind.Sequential,Pack=4)] private struct CallbackInfo {public IntPtr Function;public IntPtr Parameter;}
 public sealed class Result {
  public bool completed,success,observerTimedOut,cancelRequested,headerValid,withinSizeCap;
  public int lastError;public string hresult,error;public long bytes,elapsedMs;
  public int callbackTypeOffset;public uint flags=0x1024;public string path;
 }
 public static Result Capture(uint pid,string path,int timeoutMs){
  Result r=new Result();r.path=path;object sync=new object();ManualResetEvent done=new ManualResetEvent(false);Stopwatch clock=Stopwatch.StartNew();
  Thread worker=new Thread(delegate(){
   IntPtr process=IntPtr.Zero,callbackPtr=IntPtr.Zero;FileStream file=null;
   DumpCallback callback=null;
   try{
    r.callbackTypeOffset=(int)Marshal.OffsetOf(typeof(InputHeader),"CallbackType");
    if(IntPtr.Size!=8||r.callbackTypeOffset!=12)throw new InvalidOperationException("Unexpected Win64 packed callback ABI");
    process=OpenProcess(0x450,false,pid); // QUERY_INFORMATION | VM_READ | DUP_HANDLE; no WRITE or TERMINATE.
    if(process==IntPtr.Zero){r.lastError=Marshal.GetLastWin32Error();return;}
    file=new FileStream(path,FileMode.CreateNew,FileAccess.ReadWrite,FileShare.Read);
    callback=delegate(IntPtr parameter,IntPtr input,IntPtr output){
     // Cancellation is cooperative. The host still bounds its own wait.
     if(input==IntPtr.Zero||output==IntPtr.Zero)return false;
     int kind=Marshal.ReadInt32(input,12);
     if(kind==6){
      bool cancel=clock.ElapsedMilliseconds>=timeoutMs-250||file.Length>134217728;
      Marshal.WriteInt32(output,0,1);Marshal.WriteInt32(output,4,cancel?1:0);
      if(cancel)r.cancelRequested=true;
     }
     // Do not supply extra indirect memory through MemoryCallback.
     if(kind==5)return false;
     return true;
    };
    callbackPtr=Marshal.AllocHGlobal(Marshal.SizeOf(typeof(CallbackInfo)));
    Marshal.StructureToPtr(new CallbackInfo{Function=Marshal.GetFunctionPointerForDelegate(callback),Parameter=IntPtr.Zero},callbackPtr,false);
    bool ok=MiniDumpWriteDump(process,pid,file.SafeFileHandle.DangerousGetHandle(),0x1024,IntPtr.Zero,IntPtr.Zero,callbackPtr);
    int lastError=ok?0:Marshal.GetLastWin32Error();
    file.Flush(true);long bytes=file.Length;bool header=false;
    if(bytes>=32){byte[] signature=new byte[4];file.Position=0;header=file.Read(signature,0,4)==4&&signature[0]==77&&signature[1]==68&&signature[2]==77&&signature[3]==80;}
    lock(sync){r.lastError=lastError;r.hresult=unchecked((uint)lastError).ToString("x8");r.bytes=bytes;r.headerValid=header;r.withinSizeCap=bytes<=134217728;r.success=ok&&header&&r.withinSizeCap&&!r.cancelRequested&&clock.ElapsedMilliseconds<timeoutMs;}
   }catch(Exception e){lock(sync){r.error=e.GetType().Name+": "+e.Message;}}
   finally{
    if(file!=null)file.Dispose();if(callbackPtr!=IntPtr.Zero)Marshal.FreeHGlobal(callbackPtr);GC.KeepAlive(callback);
    if(process!=IntPtr.Zero)CloseHandle(process);
    lock(sync){r.completed=true;r.elapsedMs=clock.ElapsedMilliseconds;}done.Set();
   }
  });
  worker.IsBackground=true;worker.Start();bool ended=done.WaitOne(timeoutMs);
  lock(sync){
   return new Result{completed=r.completed,success=ended&&r.success,observerTimedOut=!ended,cancelRequested=r.cancelRequested,headerValid=r.headerValid,withinSizeCap=r.withinSizeCap,lastError=r.lastError,hresult=r.hresult,error=r.error,bytes=r.bytes,elapsedMs=clock.ElapsedMilliseconds,callbackTypeOffset=r.callbackTypeOffset,flags=r.flags,path=r.path};
  }
 }
}
'@
[IO.Directory]::CreateDirectory($directory)|Out-Null
NoReparse $directory
$null=PinnedProcess
$dump=$directory+'\editor.'+$TargetPid+'.dmp'
$result=[TravelerSmallDump]::Capture([uint32]$TargetPid,$dump,$TimeoutMs)
$postIdentityVerified=$false;$postIdentityError=$null
try{$after=PinnedProcess;$postIdentityVerified=$true}catch{$postIdentityError=$_.Exception.Message}
$sha=$null
if($result.completed -and $result.success -and $postIdentityVerified){$sha=(Get-FileHash -LiteralPath $dump -Algorithm SHA256).Hash.ToLowerInvariant()}
$receipt=@{schemaVersion=1;source='traveler-small-external-minidump-handles-v2';observedAtUtc=[DateTime]::UtcNow.ToString('o');captureId=$CaptureId;process=@{pid=$TargetPid;startUtc=$ExpectedStartUtc;executable=$ExpectedExecutable};result=$result;sha256=$sha;postIdentityVerified=$postIdentityVerified;postIdentityError=$postIdentityError;dumpAccepted=($result.success -and $postIdentityVerified);dumpFlags='MiniDumpNormal | MiniDumpWithHandleData | MiniDumpWithUnloadedModules | MiniDumpWithThreadInfo';handleDataRequested=$true;fullMemoryRequested=$false;exceptionStreamRequested=$false;targetInputPerformed=$false;targetTerminationPerformed=$false;debuggerAttached=$false;explicitThreadSuspensionPerformed=$false;limitations=@('MiniDumpWriteDump may briefly pause target threads','30-second observer wait; cooperative cancellation is not a hard native API deadline','on timeout the partial file is not accepted or hashed; background observer stops when its process exits','normal dump includes stacks/modules, not the full heap; private artifact only')}
$json=$receipt|ConvertTo-Json -Depth 10 -Compress
[IO.File]::WriteAllText(($directory+'\capture.receipt.json'),$json,(New-Object Text.UTF8Encoding($false)))
$json

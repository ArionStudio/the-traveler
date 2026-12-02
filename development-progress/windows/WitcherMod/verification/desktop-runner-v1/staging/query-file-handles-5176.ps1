param([int]$TimeoutMs=30000,[int]$PerHandleMs=500)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if(-not [Environment]::Is64BitProcess -or $TimeoutMs -lt 1000 -or $TimeoutMs -gt 30000 -or $PerHandleMs -lt 100 -or $PerHandleMs -gt 500){throw 'Bounded Win64 observer required'}
$globalClock=[Diagnostics.Stopwatch]::StartNew()
$sourceHandles=[long[]]@(84,160,568,584,736,748,900,1016,1064,1108,1260,1264,1688,1776,1904,1920,1940,1948,1956,2004,2060,2100,2124,2144,2160,2164,2200,2204,2244,2324,2392,2600,2740,2796,2816,3100,3300,3920,4056,4072,4212,4440)
$targetPid=5176;$expectedStart=[DateTimeOffset]::Parse('2026-10-08T21:50:02.1249560Z').UtcDateTime
$expectedExe='C:\WitcherMod\verification\desktop-runner-v1\runtime\568ae3db125749a98cd6387147e5eaf9\bin\x64_RedKit\editor.exe'
function PinnedProcess {
 $p=[Diagnostics.Process]::GetProcessById($targetPid)
 if($p.HasExited -or $p.StartTime.ToUniversalTime().Ticks -ne $expectedStart.Ticks -or $p.MainModule.FileName -ine $expectedExe){throw 'Pinned copied process changed'}
 return $p
}
$null=PinnedProcess
Add-Type -TypeDefinition @'
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
public static class TravelerDirectoryHandle {
 [DllImport("kernel32.dll",SetLastError=true)] private static extern IntPtr OpenProcess(uint access,bool inherit,uint pid);
 [DllImport("kernel32.dll")] private static extern IntPtr GetCurrentProcess();
 [DllImport("kernel32.dll",SetLastError=true)] private static extern bool DuplicateHandle(IntPtr sourceProcess,IntPtr sourceHandle,IntPtr targetProcess,out IntPtr targetHandle,uint desired,bool inherit,uint options);
 [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr handle);
 [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] private static extern bool QueryFullProcessImageName(IntPtr process,uint flags,StringBuilder name,ref uint size);
 [DllImport("kernel32.dll",SetLastError=true)] private static extern bool GetProcessTimes(IntPtr process,out long created,out long exited,out long kernel,out long user);
 [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode,ExactSpelling=true)] private static extern uint GetFinalPathNameByHandleW(IntPtr handle,StringBuilder path,uint size,uint flags);
 public sealed class Result {public bool completed,timedOut,processHandleIdentityVerified,duplicated,pathRead,ownDuplicateClosed;public int lastError;public long elapsedMs;public string stage,path,error;public uint returnedCharacters;}
 public static Result Query(uint pid,long expectedFileTime,string expectedExe,long sourceHandle,int timeoutMs){
  Result r=new Result();object sync=new object();ManualResetEvent done=new ManualResetEvent(false);Stopwatch clock=Stopwatch.StartNew();
  Thread worker=new Thread(delegate(){
   IntPtr process=IntPtr.Zero,duplicate=IntPtr.Zero;
   try{
    r.stage="open_process";process=OpenProcess(0x1040,false,pid); // QUERY_LIMITED_INFORMATION | DUP_HANDLE only.
    if(process==IntPtr.Zero){r.lastError=Marshal.GetLastWin32Error();return;}
    long created,exited,kernel,user;StringBuilder image=new StringBuilder(32768);uint imageLength=32768;
    r.stage="pin_open_process_handle";
    if(!GetProcessTimes(process,out created,out exited,out kernel,out user)||!QueryFullProcessImageName(process,0,image,ref imageLength)){r.lastError=Marshal.GetLastWin32Error();return;}
    if(created!=expectedFileTime||!String.Equals(image.ToString(),expectedExe,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("Opened process identity differs");
    r.processHandleIdentityVerified=true;r.stage="duplicate_own_handle";
    // DUPLICATE_SAME_ACCESS=2. NEVER use DUPLICATE_CLOSE_SOURCE=1.
    if(!DuplicateHandle(process,new IntPtr(sourceHandle),GetCurrentProcess(),out duplicate,0,false,2)){r.lastError=Marshal.GetLastWin32Error();return;}
    r.duplicated=true;r.stage="get_final_path";StringBuilder path=new StringBuilder(32768);
    uint n=GetFinalPathNameByHandleW(duplicate,path,32768,0);int error=n==0?Marshal.GetLastWin32Error():0;
    lock(sync){r.returnedCharacters=n;r.lastError=error;if(n>0&&n<32768){r.pathRead=true;r.path=path.ToString();}else if(n>=32768)r.error="Path exceeds observer bound";}
   }catch(Exception e){lock(sync){r.error=e.GetType().Name+": "+e.Message;}}
   finally{
    if(duplicate!=IntPtr.Zero){bool closed=CloseHandle(duplicate);lock(sync){r.ownDuplicateClosed=closed;}}
    if(process!=IntPtr.Zero)CloseHandle(process);
    lock(sync){r.completed=true;r.elapsedMs=clock.ElapsedMilliseconds;}done.Set();
   }
  });worker.IsBackground=true;worker.Start();bool ended=done.WaitOne(timeoutMs);
  lock(sync){return new Result{completed=r.completed,timedOut=!ended,processHandleIdentityVerified=r.processHandleIdentityVerified,duplicated=r.duplicated,pathRead=ended&&r.pathRead,ownDuplicateClosed=r.ownDuplicateClosed,lastError=r.lastError,elapsedMs=clock.ElapsedMilliseconds,stage=r.stage,path=ended?r.path:null,error=r.error,returnedCharacters=r.returnedCharacters};}
 }
}
'@
$rows=@();$stoppedAtDeadline=$false
foreach($handle in $sourceHandles){
 $remaining=$TimeoutMs-[int]$globalClock.ElapsedMilliseconds
 if($remaining -lt 100){$stoppedAtDeadline=$true;break}
 $null=PinnedProcess
 $budget=[Math]::Min($PerHandleMs,$remaining)
 $result=[TravelerDirectoryHandle]::Query([uint32]$targetPid,$expectedStart.ToFileTimeUtc(),$expectedExe,$handle,$budget)
 $null=PinnedProcess
 $rows+=@{sourceHandle=('0x'+$handle.ToString('x'));result=$result;pathAccepted=($result.completed -and $result.pathRead)}
}
$null=PinnedProcess
@{schemaVersion=1;source='traveler-read-only-batch-file-handles-v1';observedAtUtc=[DateTime]::UtcNow.ToString('o');pid=$targetPid;startedUtc=$expectedStart.ToString('o');executable=$expectedExe;sourceDumpSHA256='8761e68fabfd1a1f283199e9adf47bb25cb6b79e42118faa663e26a320f44358';requestedCount=$sourceHandles.Count;queriedCount=$rows.Count;elapsedMs=$globalClock.ElapsedMilliseconds;stoppedAtDeadline=$stoppedAtDeadline;globalBudgetMs=$TimeoutMs;perHandleBudgetMs=$PerHandleMs;rows=$rows;postIdentityVerified=$true;targetHandlesClosed=$false;targetInputPerformed=$false;targetTerminationPerformed=$false;windowsWritesPerformed=$false;limitations=@('Source File handles are from an earlier dump and may close or be reused','Each returned path is a new observation, not atomic with the source dump','Only observer duplicates are closed; never any target handle','Timeout may leave bounded background observers active until this process exits','Global deadline bounds dispatch/observer waits, not hard OS query completion')}|ConvertTo-Json -Depth 10 -Compress

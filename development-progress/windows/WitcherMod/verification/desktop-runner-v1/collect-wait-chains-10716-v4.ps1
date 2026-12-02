param(
  [int]$TargetPid = 10716,
  [string]$ExpectedStartUtc = '2026-10-08T21:24:16.4718737Z',
  [string]$ExpectedExecutable = 'C:\WitcherMod\verification\desktop-runner-v1\runtime\568ae3db125749a98cd6387147e5eaf9\bin\x64_RedKit\editor.exe',
  [long]$KnownWindow = 662100,
  [int]$TimeoutMs = 5000
)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($TargetPid -le 0 -or $TimeoutMs -lt 100 -or $TimeoutMs -gt 5000){throw 'Invalid bounded capture arguments'}
$expected=[DateTime]::Parse($ExpectedStartUtc).ToUniversalTime()
function PinnedProcess {
  $p=[Diagnostics.Process]::GetProcessById($TargetPid)
  if($p.HasExited -or $p.StartTime.ToUniversalTime().Ticks -ne $expected.Ticks -or -not [string]::Equals($p.MainModule.FileName,$ExpectedExecutable,[StringComparison]::OrdinalIgnoreCase)){throw 'Pinned editor identity changed'}
  return $p
}
$before=PinnedProcess
$requestedThreads=@(27004,25624,12788,7400,16424,26780,27632,11352,17612,9812,22768,14736,632)
$threadRows=@()
foreach($t in $before.Threads){
  if($requestedThreads -contains $t.Id){
    $wait=$null
    try {if($t.ThreadState -eq [Diagnostics.ThreadState]::Wait){$wait=$t.WaitReason.ToString()}}catch{$wait='unavailable'}
    $threadRows+=@{threadId=$t.Id;state=$t.ThreadState.ToString();waitReason=$wait;cpuMs=$t.TotalProcessorTime.TotalMilliseconds}
  }
}
$threads=@($requestedThreads | Where-Object { @($threadRows.threadId) -contains $_ })
$skippedThreads=@($requestedThreads | Where-Object { @($threadRows.threadId) -notcontains $_ })
if($threads.Count -eq 0){throw 'No requested threads belong to the pinned process snapshot'}
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
public static class TravelerWaitCapture {
  [UnmanagedFunctionPointer(CallingConvention.Winapi)]
  private delegate void WaitCallback(IntPtr handle,UIntPtr context,uint status,IntPtr count,IntPtr nodes,IntPtr cycle);
  [DllImport("advapi32.dll",SetLastError=true)] private static extern IntPtr OpenThreadWaitChainSession(uint flags,WaitCallback callback);
  [DllImport("advapi32.dll",SetLastError=true)] [return:MarshalAs(UnmanagedType.Bool)]
  private static extern bool GetThreadWaitChain(IntPtr handle,UIntPtr context,uint flags,uint threadId,IntPtr count,IntPtr nodes,IntPtr cycle);
  [DllImport("advapi32.dll")] private static extern void CloseThreadWaitChainSession(IntPtr handle);
  [DllImport("user32.dll",SetLastError=true)] private static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint processId);
  // wct.h: two 32-bit enums + union of WCHAR[128], LARGE_INTEGER, BOOL,
  // with default Windows eight-byte alignment. Thread union uses four DWORDs.
  [StructLayout(LayoutKind.Explicit,Size=280)] private struct NativeNode {
    [FieldOffset(0)] public int ObjectType; [FieldOffset(4)] public int ObjectStatus;
    [FieldOffset(8)] public uint ProcessId; [FieldOffset(12)] public uint ThreadId;
    [FieldOffset(16)] public uint WaitTime; [FieldOffset(20)] public uint ContextSwitches;
  }
  public sealed class Node {
    public int typeCode,statusCode; public string type,status,name;
    public uint processId,threadId,waitTime,contextSwitches;
  }
  public sealed class Row {
    public uint threadId,callbackStatus; public bool callbackReceived,isCycle;
    public int submissionError; public uint reportedNodeCount; public bool truncated;
    public string decodeError; public List<Node> nodes=new List<Node>();
  }
  public sealed class Result {
    public bool collectorCompleted,collectorTimedOut,async=true;
    public int openError,nativeNodeBytes,elapsedMs;
    public uint windowProcessId,windowThreadId;
    public string collectorError;
    public List<Row> rows=new List<Row>();
  }
  private sealed class Buffer {
    public IntPtr count,nodes,cycle;
    public Buffer(){count=Marshal.AllocHGlobal(4);nodes=Marshal.AllocHGlobal(280*16);cycle=Marshal.AllocHGlobal(4);Marshal.WriteInt32(count,16);Marshal.WriteInt32(cycle,0);}
    public void Free(){Marshal.FreeHGlobal(count);Marshal.FreeHGlobal(nodes);Marshal.FreeHGlobal(cycle);}
  }
  private static readonly string[] Types={"invalid","critical_section","send_message","mutex","alpc","com","thread_wait","process_wait","thread","com_activation","unknown","socket_io","smb_io","max"};
  private static readonly string[] States={"invalid","no_access","running","blocked","pid_only","pid_only_rpcss","owned","not_owned","abandoned","unknown","error","max"};
  private static string Label(string[] a,int value){return value>=0&&value<a.Length?a[value]:"unrecognized";}
  public static Result Capture(uint[] tids,long hwnd,int timeoutMs){
    if(tids==null||tids.Length<1||tids.Length>32||timeoutMs<100||timeoutMs>5000)throw new ArgumentException("capture bounds");
    Result result=new Result(); object sync=new object(); ManualResetEvent done=new ManualResetEvent(false);
    Stopwatch clock=Stopwatch.StartNew();
    uint wp; result.windowThreadId=GetWindowThreadProcessId(new IntPtr(hwnd),out wp);result.windowProcessId=wp;
    Thread worker=new Thread(delegate(){
      IntPtr handle=IntPtr.Zero; List<Buffer> buffers=new List<Buffer>();
      ManualResetEvent callbacksDone=new ManualResetEvent(false);int remaining=tids.Length;HashSet<int> finalized=new HashSet<int>();
      WaitCallback callback=delegate(IntPtr h,UIntPtr context,uint status,IntPtr count,IntPtr nodes,IntPtr cycle){
        lock(sync){
          int index=(int)context.ToUInt64();
          if(index<0||index>=result.rows.Count)return;
          Row row=result.rows[index]; if(!finalized.Add(index))return;
          row.callbackReceived=true; row.callbackStatus=status;
          try {
            uint n=count==IntPtr.Zero?0:unchecked((uint)Marshal.ReadInt32(count));row.reportedNodeCount=n;row.truncated=n>16;
            row.isCycle=cycle!=IntPtr.Zero&&Marshal.ReadInt32(cycle)!=0;
            // Non-success callbacks may leave the output buffers undefined.
            if(nodes!=IntPtr.Zero&&(status==0||status==234||status==565)){
              for(int k=0;k<(int)Math.Min(n,16);k++){
                IntPtr p=IntPtr.Add(nodes,k*280);NativeNode v=(NativeNode)Marshal.PtrToStructure(p,typeof(NativeNode));
                Node node=new Node();node.typeCode=v.ObjectType;node.statusCode=v.ObjectStatus;node.type=Label(Types,v.ObjectType);node.status=Label(States,v.ObjectStatus);
                if(v.ObjectType==8){node.processId=v.ProcessId;node.threadId=v.ThreadId;node.waitTime=v.WaitTime;node.contextSwitches=v.ContextSwitches;}
                else {node.name=Marshal.PtrToStringUni(IntPtr.Add(p,8),128).Split('\0')[0];}
                row.nodes.Add(node);
              }
            }
          }catch(Exception e){row.decodeError=e.GetType().Name+": "+e.Message;}
          remaining--;if(remaining==0)callbacksDone.Set();
        }
      };
      try {
        result.nativeNodeBytes=Marshal.SizeOf(typeof(NativeNode));
        // Async flag=1. Context is a bounded row index; no target handles are changed.
        handle=OpenThreadWaitChainSession(1,callback);
        if(handle==IntPtr.Zero){result.openError=Marshal.GetLastWin32Error();return;}
        lock(sync){foreach(uint tid in tids)result.rows.Add(new Row{threadId=tid});}
        for(int i=0;i<tids.Length;i++){
          Buffer b=new Buffer();buffers.Add(b);
          bool ok=GetThreadWaitChain(handle,new UIntPtr((uint)i),0,tids[i],b.count,b.nodes,b.cycle);
          int error=ok?0:Marshal.GetLastWin32Error();
          if(!ok&&error!=997){lock(sync){Row r=result.rows[i];r.submissionError=error;if(finalized.Add(i)){r.callbackStatus=(uint)error;remaining--;if(remaining==0)callbacksDone.Set();}}}
        }
        int budget=Math.Max(0,timeoutMs-100-(int)clock.ElapsedMilliseconds);callbacksDone.WaitOne(budget);
      }catch(Exception e){lock(sync){result.collectorError=e.GetType().Name+": "+e.Message;}}
      finally{
        // Close cancels pending callbacks and waits for callbacks to return. It runs
        // on this background helper only; buffers/delegate remain live until close.
        if(handle!=IntPtr.Zero)CloseThreadWaitChainSession(handle);
        foreach(Buffer b in buffers)b.Free();GC.KeepAlive(callback);
        lock(sync){result.collectorCompleted=true;result.elapsedMs=(int)clock.ElapsedMilliseconds;}done.Set();
      }
    });
    worker.IsBackground=true;worker.Start();
    bool completed=done.WaitOne(timeoutMs);
    lock(sync){
      result.collectorTimedOut=!completed;result.elapsedMs=(int)clock.ElapsedMilliseconds;
      // Snapshot collections so a late callback cannot mutate serialized rows.
      Result snapshot=new Result();snapshot.collectorCompleted=result.collectorCompleted;snapshot.collectorTimedOut=result.collectorTimedOut;snapshot.openError=result.openError;snapshot.nativeNodeBytes=result.nativeNodeBytes;snapshot.elapsedMs=result.elapsedMs;snapshot.windowProcessId=result.windowProcessId;snapshot.windowThreadId=result.windowThreadId;snapshot.collectorError=result.collectorError;
      foreach(Row r in result.rows){Row c=new Row();c.threadId=r.threadId;c.callbackStatus=r.callbackStatus;c.callbackReceived=r.callbackReceived;c.isCycle=r.isCycle;c.submissionError=r.submissionError;c.reportedNodeCount=r.reportedNodeCount;c.truncated=r.truncated;c.decodeError=r.decodeError;c.nodes=new List<Node>(r.nodes);snapshot.rows.Add(c);}return snapshot;
    }
  }
}
'@
$result=[TravelerWaitCapture]::Capture([System.UInt32[]]$threads,$KnownWindow,$TimeoutMs)
$after=PinnedProcess
if($result.windowProcessId -ne 0 -and $result.windowProcessId -ne $TargetPid){throw 'Known HWND belongs to another process'}
@{
  schemaVersion=1;source='traveler-read-only-async-wct-v1';observedAtUtc=[DateTime]::UtcNow.ToString('o');
  process=@{pid=$TargetPid;startUtc=$after.StartTime.ToUniversalTime().ToString('o');executable=$after.MainModule.FileName};
  knownWindow=$KnownWindow;threadSnapshot=$threadRows;requestedThreadIds=$requestedThreads;capturedThreadIds=$threads;skippedThreadIds=$skippedThreads;waitChains=$result;
  targetInputPerformed=$false;targetTerminationPerformed=$false;targetSuspensionPerformed=$false;
  privilegeAdjustmentPerformed=$false;stackCaptured=$false;
  limits=@{maxThreads=32;requestedThreads=$requestedThreads.Count;capturedThreads=$threads.Count;maxNodesPerChain=16;helperWaitMs=$TimeoutMs};
  limitations=@('point-in-time observations, not stacks','single node may mean unsupported wait','thread ownership is a point-in-time process snapshot, not an atomic guarantee','cross-session HWND can be unavailable','no privilege adjustment; access errors retained','timeout may leave background collector active until observer process exits')
}|ConvertTo-Json -Depth 12 -Compress

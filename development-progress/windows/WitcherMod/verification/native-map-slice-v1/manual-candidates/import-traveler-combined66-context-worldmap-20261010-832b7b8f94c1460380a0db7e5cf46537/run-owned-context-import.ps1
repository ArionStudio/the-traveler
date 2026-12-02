param([Parameter(Mandatory=$true)][string]$Name,[Parameter(Mandatory=$true)][string]$Arguments,[int]$TimeoutMs=90000)
$ErrorActionPreference='Stop'
$expectedName='import-traveler-combined66-context-worldmap-20261010-832b7b8f94c1460380a0db7e5cf46537'
$expectedArguments='import -depot=local -file=C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/import-traveler-combined66-context-worldmap-20261010-832b7b8f94c1460380a0db7e5cf46537/source/panel_worldmap.swf -out=C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/import-traveler-combined66-context-worldmap-20261010-832b7b8f94c1460380a0db7e5cf46537/outputs/panel_worldmap.redswf -agreetoterms -noninteractivecrash -uncookDir C:/WitcherMod/verification/g0-isolated/depot/ -workspaceDir C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/import-traveler-combined66-context-worldmap-20261010-832b7b8f94c1460380a0db7e5cf46537/workspace/'
if($Name -cne $expectedName -or $Arguments -cne $expectedArguments -or $TimeoutMs -ne 90000){throw 'Foreign operation or timeout'}
$run='C:\WitcherMod\verification\g0-isolated'
$tool=Join-Path $run 'toolkit\bin\x64_RedKit\wcc_lite.exe'
$operation='C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/import-traveler-combined66-context-worldmap-20261010-832b7b8f94c1460380a0db7e5cf46537'
$source=Join-Path $operation 'source\panel_worldmap.swf'
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLower() -ne 'befd4cd3f95e0be0f61215c211e1234032f0a0ff2052f26a378a3cff6ef63d64'){throw 'Pinned source changed'}
$receipt=Join-Path $run "logs\$Name-receipt.json"
if(Test-Path -LiteralPath $receipt){throw 'Already recorded. Inspect instead of restarting.'}
$env:TEMP=Join-Path $run 'tool-temp';$env:TMP=$env:TEMP
$null=New-Item -ItemType Directory -Force $env:TEMP
if([IntPtr]::Size -ne 8){throw '64-bit PowerShell required'}
Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;
public sealed class TravelerOwnedContextResult {
 public uint ProcessId, ThreadId, SuspendPreviousCount, ResumePreviousCount;
 public bool Suspended, ResumeAttempted, ResumeSucceeded, StackReadSucceeded;
 public string Rip, Rsp, ContextBase64, StackBase64, Error, ResumeError;
 public int StackBytes, StackReadError;
}
public static class TravelerOwnedThreadContext {
 [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenProcess(uint access, bool inherit, uint id);
 [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenThread(uint access, bool inherit, uint id);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool CloseHandle(IntPtr handle);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetProcessTimes(IntPtr process, out long creation, out long exit, out long kernel, out long user);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern bool QueryFullProcessImageName(IntPtr process, uint flags, StringBuilder image, ref uint size);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool IsWow64Process(IntPtr process, out bool wow64);
 [DllImport("kernel32.dll", SetLastError=true)] static extern uint GetProcessIdOfThread(IntPtr thread);
 [DllImport("kernel32.dll", SetLastError=true)] static extern uint SuspendThread(IntPtr thread);
 [DllImport("kernel32.dll", SetLastError=true)] static extern uint ResumeThread(IntPtr thread);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetThreadContext(IntPtr thread, IntPtr context);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool ReadProcessMemory(IntPtr process, IntPtr address, byte[] buffer, UIntPtr length, out UIntPtr read);
 static void Require(bool ok, string operation) { if(!ok) throw new Win32Exception(Marshal.GetLastWin32Error(), operation); }
 public static TravelerOwnedContextResult Capture(uint processId, uint threadId, long expectedCreationFileTime, string expectedImage) {
  TravelerOwnedContextResult result=new TravelerOwnedContextResult();result.ProcessId=processId;result.ThreadId=threadId;
  IntPtr process=IntPtr.Zero, thread=IntPtr.Zero, allocation=IntPtr.Zero;bool suspended=false;
  try {
   if(IntPtr.Size!=8) throw new InvalidOperationException("64-bit sampler required");
   process=OpenProcess(0x410,false,processId);Require(process!=IntPtr.Zero,"OpenProcess QUERY_INFORMATION|VM_READ");
   long creation,exit,kernel,user;Require(GetProcessTimes(process,out creation,out exit,out kernel,out user),"GetProcessTimes");
   if(creation!=expectedCreationFileTime) throw new InvalidOperationException("Owned process creation time changed");
   StringBuilder image=new StringBuilder(32768);uint imageSize=(uint)image.Capacity;Require(QueryFullProcessImageName(process,0,image,ref imageSize),"QueryFullProcessImageName");
   if(!String.Equals(image.ToString().Replace('/','\\'),expectedImage.Replace('/','\\'),StringComparison.OrdinalIgnoreCase)) throw new InvalidOperationException("Owned process image changed");
   bool wow64;Require(IsWow64Process(process,out wow64),"IsWow64Process");if(wow64) throw new InvalidOperationException("X64 target required");
   thread=OpenThread(0x4A,false,threadId);Require(thread!=IntPtr.Zero,"OpenThread SUSPEND_RESUME|GET_CONTEXT|QUERY_INFORMATION");
   allocation=Marshal.AllocHGlobal(1232+15);IntPtr context=new IntPtr((allocation.ToInt64()+15)&~15L);
   byte[] raw=new byte[1232];Marshal.Copy(raw,0,context,raw.Length);Marshal.WriteInt32(context,0x30,0x100001);
   byte[] stack=new byte[256];
   try {
    if(GetProcessIdOfThread(thread)!=processId) throw new InvalidOperationException("Thread belongs to another process");
    uint previous=SuspendThread(thread);Require(previous!=UInt32.MaxValue,"SuspendThread");suspended=true;result.Suspended=true;result.SuspendPreviousCount=previous;
    Require(GetThreadContext(thread,context),"GetThreadContext X64 CONTROL");
    long rip=Marshal.ReadInt64(context,0xF8),rsp=Marshal.ReadInt64(context,0x98);
    result.Rip=unchecked((ulong)rip).ToString("X16");result.Rsp=unchecked((ulong)rsp).ToString("X16");
    Marshal.Copy(context,raw,0,raw.Length);
    UIntPtr read;bool readOk=ReadProcessMemory(process,new IntPtr(rsp),stack,new UIntPtr(256),out read);result.StackReadError=readOk?0:Marshal.GetLastWin32Error();result.StackReadSucceeded=readOk;
    ulong length=read.ToUInt64();if(length>256) throw new InvalidOperationException("Unexpected stack read length");result.StackBytes=(int)length;
   } finally {
    if(suspended) { result.ResumeAttempted=true;uint previous=ResumeThread(thread);int resumeError=previous==UInt32.MaxValue?Marshal.GetLastWin32Error():0;result.ResumePreviousCount=previous;result.ResumeSucceeded=previous!=UInt32.MaxValue;if(!result.ResumeSucceeded)result.ResumeError=new Win32Exception(resumeError).Message; }
   }
   result.ContextBase64=Convert.ToBase64String(raw);result.StackBase64=Convert.ToBase64String(stack,0,result.StackBytes);
  } catch(Exception error) { result.Error=error.Message; }
  finally { if(allocation!=IntPtr.Zero)Marshal.FreeHGlobal(allocation);if(thread!=IntPtr.Zero)CloseHandle(thread);if(process!=IntPtr.Zero)CloseHandle(process); }
  return result;
 }
}
'@
$preexisting=@(Get-Process -Name wcc_lite -ErrorAction SilentlyContinue)
if($preexisting.Count -ne 0){throw 'Another WCC process is active'}
$si=[Diagnostics.ProcessStartInfo]::new();$si.FileName=$tool;$si.Arguments=$Arguments;$si.WorkingDirectory=Split-Path $tool;$si.UseShellExecute=$false;$si.CreateNoWindow=$true;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
$p=[Diagnostics.Process]::new();$p.StartInfo=$si
$timer=[Diagnostics.Stopwatch]::new();$started=$false;$ownedId=$null;$ownedStart=$null;$stdout=$null;$stderr=$null
$r=[pscustomobject]@{Name=$Name;ProcessId=$ownedId;Executable=$tool;Arguments=$Arguments;StartedUtc=$ownedStart;EndedUtc=$null;Status='running';ExitCode=$null;GameLaunchRequested=$false;NoWccActiveBeforeStart=$true;LogicalProcessors=[Environment]::ProcessorCount;ContextSampling=$true;ReadOnlyProcessAccess=1040;ThreadsPerSample=4;ThreadSelection='top3-cpu-plus-earliest-created';StackBytesPerThread=256;DiagnosticError=$null;CleanupError=$null;TimeoutMs=$TimeoutMs;Samples=@();OutputCaptureComplete=$false;HelperPath=$PSCommandPath;HelperSHA256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLower()}
function Save-Receipt{[IO.File]::WriteAllText($receipt,($r|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))}
function Assert-Owner{
 if($p.Id -ne $ownedId){throw 'Owned process identity changed'}
 if(!$p.HasExited -and $p.StartTime.ToUniversalTime().ToString('o') -cne $ownedStart){throw 'Owned process start identity changed'}
}
function Add-Sample([string]$Label){
 $resumeFailure=$false
 $sample=[ordered]@{Label=$Label;ElapsedMilliseconds=$timer.ElapsedMilliseconds;Utc=[DateTime]::UtcNow.ToString('o');Exited=$p.HasExited;TotalCpuMilliseconds=$null;UserCpuMilliseconds=$null;PrivilegedCpuMilliseconds=$null;Affinity=$null;Threads=@();Modules=@();Contexts=@();Error=$null}
 if(!$p.HasExited){
  try{
   Assert-Owner;$p.Refresh();$sample.TotalCpuMilliseconds=$p.TotalProcessorTime.TotalMilliseconds;$sample.UserCpuMilliseconds=$p.UserProcessorTime.TotalMilliseconds;$sample.PrivilegedCpuMilliseconds=$p.PrivilegedProcessorTime.TotalMilliseconds;$sample.Affinity=$p.ProcessorAffinity.ToInt64()
   $threads=@();foreach($thread in $p.Threads){
    try{$threads += [pscustomobject]@{Id=$thread.Id;StartUtc=$thread.StartTime.ToUniversalTime().ToString('o');TotalCpuMilliseconds=$thread.TotalProcessorTime.TotalMilliseconds;UserCpuMilliseconds=$thread.UserProcessorTime.TotalMilliseconds;PrivilegedCpuMilliseconds=$thread.PrivilegedProcessorTime.TotalMilliseconds;State=[string]$thread.ThreadState}}catch{$threads += [pscustomobject]@{Error=$_.Exception.Message}}
   };$sample.Threads=$threads
   $modules=@();foreach($module in $p.Modules){$modules += [pscustomobject]@{Name=$module.ModuleName;Path=$module.FileName;BaseAddress=$module.BaseAddress.ToInt64();Bytes=$module.ModuleMemorySize}};$sample.Modules=$modules
   $contexts=@()
   $selectedThreads=@($threads | Where-Object {$null -ne $_.Id} | Sort-Object TotalCpuMilliseconds -Descending | Select-Object -First 3)
   $earliest=@($threads | Where-Object {$null -ne $_.Id -and $null -ne $_.StartUtc} | Sort-Object StartUtc | Select-Object -First 1)
   if($earliest.Count -eq 1 -and @($selectedThreads | Where-Object {$_.Id -eq $earliest[0].Id}).Count -eq 0){$selectedThreads += $earliest[0]}
   foreach($selected in $selectedThreads){
    Assert-Owner
    $context=[TravelerOwnedThreadContext]::Capture([uint32]$ownedId,[uint32]$selected.Id,$p.StartTime.ToUniversalTime().ToFileTimeUtc(),$tool)
    $context | Add-Member -NotePropertyName SelectedThreadStartUtc -NotePropertyValue $selected.StartUtc
    $context | Add-Member -NotePropertyName EarliestCreatedThread -NotePropertyValue ($earliest.Count -eq 1 -and $selected.Id -eq $earliest[0].Id)
    $context | Add-Member -NotePropertyName SelectedThreadCpuMilliseconds -NotePropertyValue $selected.TotalCpuMilliseconds
    $context | Add-Member -NotePropertyName RipModule -NotePropertyValue $null
    $context | Add-Member -NotePropertyName RipModuleOffsetHex -NotePropertyValue $null
    if($null -ne $context.Rip){$address=[Convert]::ToUInt64($context.Rip,16);foreach($module in $modules){if($address -ge [uint64]$module.BaseAddress -and $address -lt ([uint64]$module.BaseAddress+[uint64]$module.Bytes)){$context.RipModule=$module.Name;$context.RipModuleOffsetHex=($address-[uint64]$module.BaseAddress).ToString('X');break}}}
    $contexts += $context;$sample.Contexts=$contexts
    if($context.ResumeAttempted -and !$context.ResumeSucceeded){$resumeFailure=$true;break}
   }
  }catch{$sample.Error=$_.Exception.Message}
 }
 $r.Samples += [pscustomobject]$sample;Save-Receipt
 if($resumeFailure){throw 'Owned thread resume failed; stop diagnostic process'}
}
function Wait-Until([int]$TargetMs){
 while(!$p.HasExited -and $timer.ElapsedMilliseconds -lt $TargetMs){$remaining=$TargetMs-$timer.ElapsedMilliseconds;[void]$p.WaitForExit([int][Math]::Min(250,[Math]::Max(1,$remaining)))}
}
try{
 $timer.Start();[void]$p.Start();$started=$true
 $ownedId=$p.Id;$r.ProcessId=$ownedId
 $ownedStart=$p.StartTime.ToUniversalTime().ToString('o');$r.StartedUtc=$ownedStart
 $stdout=$p.StandardOutput.ReadToEndAsync();$stderr=$p.StandardError.ReadToEndAsync()
 Save-Receipt
 Wait-Until 20000;if(!$p.HasExited){Add-Sample 'thread-context-20s'}
 Wait-Until 30000;if(!$p.HasExited){Add-Sample 'thread-context-30s'}
 Wait-Until $TimeoutMs
 if($p.HasExited){$r.Status='exited'}else{Assert-Owner;if(!$p.HasExited){$p.Kill();if($p.WaitForExit(5000)){$r.Status='timeout-owned-process-stopped'}else{$r.Status='timeout-owned-process-stop-unconfirmed'}}else{$r.Status='exited'}}
 }catch{
 $r.Status='diagnostic-error';$r.DiagnosticError=$_.Exception.Message
}finally{
 if($started -and !$p.HasExited){
  try{$p.Kill();if(!$p.WaitForExit(5000)){$r.Status='owned-process-stop-unconfirmed'}}catch{$r.CleanupError=$_.Exception.Message;$r.Status='owned-process-stop-unconfirmed'}
 }
 $r.EndedUtc=[DateTime]::UtcNow.ToString('o');if($started -and $p.HasExited){$r.ExitCode=$p.ExitCode}
 try{
  Save-Receipt
  if($null -ne $stdout -and $null -ne $stderr){$r.OutputCaptureComplete=[Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]@($stdout,$stderr),10000)}
  $outText='';$errText=''
  if($null -ne $stdout -and $stdout.IsCompleted -and !$stdout.IsFaulted){$outText=$stdout.Result}
  if($null -ne $stderr -and $stderr.IsCompleted -and !$stderr.IsFaulted){$errText=$stderr.Result}
  [IO.File]::WriteAllText((Join-Path $run "logs\$Name-stdout.txt"),$outText,[Text.UTF8Encoding]::new($false))
  [IO.File]::WriteAllText((Join-Path $run "logs\$Name-stderr.txt"),$errText,[Text.UTF8Encoding]::new($false))
  Save-Receipt;$r|ConvertTo-Json -Depth 8 -Compress
 }finally{$p.Dispose();$timer.Stop()}
}

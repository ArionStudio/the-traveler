param([Parameter(Mandatory=$true)][string]$Name,[Parameter(Mandatory=$true)][string]$Arguments,[int]$TimeoutMs=90000)
$ErrorActionPreference='Stop'
$expectedName='import-traveler-combined66-affinity-worldmap-20261010-4456dccfa89040a3a64442b032fe54c2'
$expectedArguments='import -depot=local -file=C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/import-traveler-combined66-affinity-worldmap-20261010-4456dccfa89040a3a64442b032fe54c2/source/panel_worldmap.swf -out=C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/import-traveler-combined66-affinity-worldmap-20261010-4456dccfa89040a3a64442b032fe54c2/outputs/panel_worldmap.redswf -agreetoterms -noninteractivecrash -uncookDir C:/WitcherMod/verification/g0-isolated/depot/ -workspaceDir C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/import-traveler-combined66-affinity-worldmap-20261010-4456dccfa89040a3a64442b032fe54c2/workspace/'
if($Name -cne $expectedName -or $Arguments -cne $expectedArguments -or $TimeoutMs -ne 90000){throw 'Foreign operation or timeout'}
$run='C:\WitcherMod\verification\g0-isolated'
$tool=Join-Path $run 'toolkit\bin\x64_RedKit\wcc_lite.exe'
$operation='C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/import-traveler-combined66-affinity-worldmap-20261010-4456dccfa89040a3a64442b032fe54c2'
$source=Join-Path $operation 'source\panel_worldmap.swf'
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLower() -ne 'befd4cd3f95e0be0f61215c211e1234032f0a0ff2052f26a378a3cff6ef63d64'){throw 'Pinned source changed'}
$receipt=Join-Path $run "logs\$Name-receipt.json"
if(Test-Path -LiteralPath $receipt){throw 'Already recorded. Inspect instead of restarting.'}
$env:TEMP=Join-Path $run 'tool-temp';$env:TMP=$env:TEMP
$null=New-Item -ItemType Directory -Force $env:TEMP
$preexisting=@(Get-Process -Name wcc_lite -ErrorAction SilentlyContinue)
if($preexisting.Count -ne 0){throw 'Another WCC process is active'}
$si=[Diagnostics.ProcessStartInfo]::new();$si.FileName=$tool;$si.Arguments=$Arguments;$si.WorkingDirectory=Split-Path $tool;$si.UseShellExecute=$false;$si.CreateNoWindow=$true;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
$p=[Diagnostics.Process]::new();$p.StartInfo=$si
$timer=[Diagnostics.Stopwatch]::new();$started=$false;$ownedId=$null;$ownedStart=$null;$stdout=$null;$stderr=$null
$r=[pscustomobject]@{Name=$Name;ProcessId=$ownedId;Executable=$tool;Arguments=$Arguments;StartedUtc=$ownedStart;EndedUtc=$null;Status='running';ExitCode=$null;GameLaunchRequested=$false;NoWccActiveBeforeStart=$true;LogicalProcessors=[Environment]::ProcessorCount;AffinityRequested=1;AffinityApplied=$false;AffinityBefore=$null;AffinityAfter=$null;AffinityAppliedAtMilliseconds=$null;AffinityError=$null;DiagnosticError=$null;CleanupError=$null;TimeoutMs=$TimeoutMs;Samples=@();OutputCaptureComplete=$false;HelperPath=$PSCommandPath;HelperSHA256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLower()}
function Save-Receipt{[IO.File]::WriteAllText($receipt,($r|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))}
function Assert-Owner{
 if($p.Id -ne $ownedId){throw 'Owned process identity changed'}
 if(!$p.HasExited -and $p.StartTime.ToUniversalTime().ToString('o') -cne $ownedStart){throw 'Owned process start identity changed'}
}
function Add-Sample([string]$Label){
 $sample=[ordered]@{Label=$Label;ElapsedMilliseconds=$timer.ElapsedMilliseconds;Utc=[DateTime]::UtcNow.ToString('o');Exited=$p.HasExited;TotalCpuMilliseconds=$null;UserCpuMilliseconds=$null;PrivilegedCpuMilliseconds=$null;Affinity=$null;Threads=@();Modules=@();Error=$null}
 if(!$p.HasExited){
  try{
   Assert-Owner;$p.Refresh();$sample.TotalCpuMilliseconds=$p.TotalProcessorTime.TotalMilliseconds;$sample.UserCpuMilliseconds=$p.UserProcessorTime.TotalMilliseconds;$sample.PrivilegedCpuMilliseconds=$p.PrivilegedProcessorTime.TotalMilliseconds;$sample.Affinity=$p.ProcessorAffinity.ToInt64()
   $threads=@();foreach($thread in $p.Threads){
    try{$threads += [pscustomobject]@{Id=$thread.Id;TotalCpuMilliseconds=$thread.TotalProcessorTime.TotalMilliseconds;UserCpuMilliseconds=$thread.UserProcessorTime.TotalMilliseconds;PrivilegedCpuMilliseconds=$thread.PrivilegedProcessorTime.TotalMilliseconds;State=[string]$thread.ThreadState}}catch{$threads += [pscustomobject]@{Error=$_.Exception.Message}}
   };$sample.Threads=$threads
   $modules=@();foreach($module in $p.Modules){$modules += [pscustomobject]@{Name=$module.ModuleName;Path=$module.FileName;BaseAddress=$module.BaseAddress.ToInt64();Bytes=$module.ModuleMemorySize}};$sample.Modules=$modules
  }catch{$sample.Error=$_.Exception.Message}
 }
 $r.Samples += [pscustomobject]$sample;Save-Receipt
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
 Wait-Until 20000;if(!$p.HasExited){Add-Sample 'before-affinity-20s'}
 Wait-Until 30000
 if(!$p.HasExited){
  Add-Sample 'before-affinity-30s'
  if(!$p.HasExited){
   try{Assert-Owner;$r.AffinityBefore=$p.ProcessorAffinity.ToInt64();$p.ProcessorAffinity=[IntPtr]1;$p.Refresh();$r.AffinityAfter=$p.ProcessorAffinity.ToInt64();$r.AffinityApplied=($r.AffinityAfter -eq 1);$r.AffinityAppliedAtMilliseconds=$timer.ElapsedMilliseconds}catch{$r.AffinityError=$_.Exception.Message}
   Save-Receipt
  }
 }
 Wait-Until 40000;if(!$p.HasExited){Add-Sample 'after-affinity-40s'}
 Wait-Until 60000;if(!$p.HasExited){Add-Sample 'after-affinity-60s'}
 Wait-Until $TimeoutMs
 if($p.HasExited){$r.Status='exited'}else{Add-Sample 'before-owned-timeout-stop';Assert-Owner;if(!$p.HasExited){$p.Kill();if($p.WaitForExit(5000)){$r.Status='timeout-owned-process-stopped'}else{$r.Status='timeout-owned-process-stop-unconfirmed'}}else{$r.Status='exited'}}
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

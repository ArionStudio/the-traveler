param([Parameter(Mandatory=$true)][string]$OutputPath,[switch]$CaptureContexts)
$ErrorActionPreference='Stop'
$ownedId=9716
$expectedStart=[DateTimeOffset]::Parse('2026-10-10T13:12:55.7327540Z').UtcDateTime
$expectedImage='C:/WitcherMod/verification/desktop-runner-v1/runtime/568ae3db125749a98cd6387147e5eaf9/bin/x64_RedKit/editor.exe'
$expectedImageSHA='422cebbcefde36375908cdd78d097a4672ef26f28494b2f1dc09b66b7a72aa46'
$mapSource=Join-Path $PSScriptRoot 'OwnedSchedulerMap.cs'
$contextSource=Join-Path $PSScriptRoot 'OwnedThreadContext.cs'
if((Get-FileHash -LiteralPath $mapSource -Algorithm SHA256).Hash.ToLowerInvariant() -cne '4eef2a583b724de22e79cc58c90bf624646a67b90c8d802f2710d5a99264db14'){throw 'Reviewed map source changed'}
if((Get-FileHash -LiteralPath $contextSource -Algorithm SHA256).Hash.ToLowerInvariant() -cne '024f7c3a6a2f88aa65d10b4a682f785c51ae4e3dddd08790fb5b9423d4b5d1da'){throw 'Reviewed context source changed'}
if([IntPtr]::Size -ne 8){throw '64-bit PowerShell required'}
$output=[IO.File]::Open($OutputPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$clock=[Diagnostics.Stopwatch]::StartNew()
$r=[ordered]@{schemaVersion=1;pid=$ownedId;expectedStartUtc=$expectedStart.ToString('o');expectedImage=$expectedImage;expectedImageSHA256=$expectedImageSHA;status='running';error=$null;nativeUtc=[DateTime]::UtcNow.ToString('o');mapping=$null;contexts=@();modules=@();threads=@();contextCaptureRequested=[bool]$CaptureContexts;maximumContextCount=16;cooperativeBudgetMilliseconds=30000;inputDispatched=$false;processKilled=$false;affinityChanged=$false;resumeFailure=$false;helperSHA256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant();limitations=@('Worker mapping is a sequential read, not an atomic process snapshot.','A fence-loop RCX is the task pointer at capture time. Counter pointer addresses require a separate validated task read; this sampler does not infer them from unrelated stack values.')}
function Assert-Owner {
 if($clock.ElapsedMilliseconds -gt 30000){throw 'Sampler cooperative time budget exceeded'}
 $p=[Diagnostics.Process]::GetProcessById($ownedId)
 try{if($p.HasExited -or $p.StartTime.ToUniversalTime().ToFileTimeUtc() -ne $expectedStart.ToFileTimeUtc() -or $p.MainModule.FileName.Replace('\','/') -ine $expectedImage){throw 'Exact editor identity changed'}}finally{$p.Dispose()}
}
try{
 # Compilation and disk hash happen before any optional thread suspension.
 Add-Type -TypeDefinition ([IO.File]::ReadAllText($mapSource))
 if($CaptureContexts){Add-Type -TypeDefinition ([IO.File]::ReadAllText($contextSource))}
 if((Get-FileHash -LiteralPath $expectedImage -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expectedImageSHA){throw 'Exact editor binary hash changed'}
 Assert-Owner
 $p=[Diagnostics.Process]::GetProcessById($ownedId)
 try{
  $imageBase=[uint64]$p.MainModule.BaseAddress.ToInt64()
  $threadList=@($p.Threads);$moduleList=@($p.Modules)
  if($threadList.Count -gt 256 -or $moduleList.Count -gt 512){throw 'Bounded process inventory exceeded'}
  foreach($thread in $threadList){try{$r.threads += [pscustomobject]@{id=$thread.Id;startUtc=$thread.StartTime.ToUniversalTime().ToString('o');cpuMilliseconds=$thread.TotalProcessorTime.TotalMilliseconds;state=[string]$thread.ThreadState}}catch{$r.threads += [pscustomobject]@{error=$_.Exception.Message}}}
  foreach($module in $moduleList){$r.modules += [pscustomobject]@{name=$module.ModuleName;path=$module.FileName;baseAddress=$module.BaseAddress.ToInt64();bytes=$module.ModuleMemorySize}}
 }finally{$p.Dispose()}
 $r.mapping=[TravelerOwnedSchedulerMap]::Capture([uint32]$ownedId,$expectedStart.ToFileTimeUtc(),$expectedImage,$imageBase)
 if(@($r.mapping.Workers).Count -ne 16){throw 'Exact worker mapping incomplete'}
 Assert-Owner
 if($CaptureContexts){
  foreach($worker in $r.mapping.Workers){
   Assert-Owner
   $c=[TravelerOwnedThreadContext]::Capture([uint32]$ownedId,[uint32]$worker.ThreadId,$expectedStart.ToFileTimeUtc(),$expectedImage)
   $r.contexts+=$c
   if($c.Suspended -and (!$c.ResumeAttempted -or !$c.ResumeSucceeded)){$r.resumeFailure=$true;throw 'Thread resume unconfirmed; stop sampling and inspect receipt'}
   $c|Add-Member -NotePropertyName WorkerIndex -NotePropertyValue $worker.Index
   $c|Add-Member -NotePropertyName WorkerName -NotePropertyValue $worker.Name
   $c|Add-Member -NotePropertyName RipModule -NotePropertyValue $null
   $c|Add-Member -NotePropertyName RipModuleOffsetHex -NotePropertyValue $null
   $c|Add-Member -NotePropertyName FenceTaskAddressAtCapture -NotePropertyValue $null
   if($null -ne $c.Rip){
    $address=[Convert]::ToUInt64($c.Rip,16)
    foreach($module in $r.modules){if($address -ge [uint64]$module.baseAddress -and $address -lt ([uint64]$module.baseAddress+[uint64]$module.bytes)){$c.RipModule=$module.name;$c.RipModuleOffsetHex=($address-[uint64]$module.baseAddress).ToString('X');break}}
    if($address -ge ($imageBase+0x3b76a90) -and $address -le ($imageBase+0x3b76a99)){$c.FenceTaskAddressAtCapture=$c.Rcx}
   }
   if($c.Error){throw ('Context capture failed: '+$c.Error)}
   Assert-Owner
  }
 }
 $r.status='complete'
}catch{$r.status='failed';$r.error=$_.Exception.Message}
finally{
 $r.elapsedMilliseconds=$clock.ElapsedMilliseconds;$r.endedNativeUtc=[DateTime]::UtcNow.ToString('o')
 try{$bytes=[Text.Encoding]::UTF8.GetBytes(($r|ConvertTo-Json -Depth 16));$output.Write($bytes,0,$bytes.Length);$output.Flush($true)}finally{$output.Dispose()}
}
$r|ConvertTo-Json -Depth 16
if($r.status -cne 'complete'){throw $r.error}

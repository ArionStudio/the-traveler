param([Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference='Stop'
$ownedId=2448
$expectedStart=[DateTimeOffset]::Parse('2026-10-10T12:47:28.2947636Z').UtcDateTime
$expectedImage='C:/WitcherMod/verification/desktop-runner-v1/runtime/568ae3db125749a98cd6387147e5eaf9/bin/x64_RedKit/editor.exe'
$sourcePath=Join-Path $PSScriptRoot 'OwnedThreadContext.cs'
if((Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash.ToLowerInvariant() -cne 'fd5f78b6c83a573e7d1ceb3bf4408359b0d05b18e35852baba1b1e73b9387a1b'){throw 'Reviewed C# source changed'}
if([IntPtr]::Size -ne 8){throw '64-bit PowerShell required'}
# Reserve fresh output before touching any process. No existing evidence overwrite.
$output=[IO.File]::Open($OutputPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$clock=[Diagnostics.Stopwatch]::StartNew()
$r=[ordered]@{schemaVersion=1;pid=$ownedId;expectedStartUtc=$expectedStart.ToString('o');expectedImage=$expectedImage;status='running';error=$null;nativeUtc=[DateTime]::UtcNow.ToString('o');samples=@();sampleCount=2;threadsPerSample=3;selection='earliest-created thread plus two other highest cumulative CPU threads';sampleGapMilliseconds=3000;cooperativeBudgetMilliseconds=15000;processAccess=1040;stackBytesPerThread=512;inputDispatched=$false;processKilled=$false;affinityChanged=$false;resumeFailure=$false;helperSHA256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant();contextSourceSHA256='fd5f78b6c83a573e7d1ceb3bf4408359b0d05b18e35852baba1b1e73b9387a1b'}
function Assert-Owner {
 if($clock.ElapsedMilliseconds -gt 15000){throw 'Sampler cooperative time budget exceeded'}
 $p=[Diagnostics.Process]::GetProcessById($ownedId)
 try{
  if($p.HasExited -or $p.StartTime.ToUniversalTime().ToFileTimeUtc() -ne $expectedStart.ToFileTimeUtc() -or $p.MainModule.FileName.Replace('\','/') -ine $expectedImage){throw 'Exact editor identity changed'}
 }finally{$p.Dispose()}
}
try{
 Add-Type -TypeDefinition ([IO.File]::ReadAllText($sourcePath))
 for($sampleIndex=0;$sampleIndex -lt 2;$sampleIndex++){
  if($sampleIndex -eq 1){Start-Sleep -Milliseconds 3000}
  Assert-Owner
  $sample=[ordered]@{index=$sampleIndex;nativeUtc=[DateTime]::UtcNow.ToString('o');elapsedMilliseconds=$clock.ElapsedMilliseconds;threads=@();modules=@();contexts=@();error=$null}
  $r.samples+= $sample
  $p=[Diagnostics.Process]::GetProcessById($ownedId)
  try{
   $sample.totalCpuMilliseconds=$p.TotalProcessorTime.TotalMilliseconds
   $threadList=@($p.Threads);$moduleList=@($p.Modules)
   if($threadList.Count -gt 256 -or $moduleList.Count -gt 512){throw 'Bounded thread/module inventory exceeded'}
   foreach($thread in $threadList){
    try{$sample.threads += [pscustomobject]@{id=$thread.Id;startUtc=$thread.StartTime.ToUniversalTime().ToString('o');totalCpuMilliseconds=$thread.TotalProcessorTime.TotalMilliseconds;state=[string]$thread.ThreadState}}
    catch{$sample.threads += [pscustomobject]@{error=$_.Exception.Message}}
   }
   foreach($module in $moduleList){$sample.modules += [pscustomobject]@{name=$module.ModuleName;path=$module.FileName;baseAddress=$module.BaseAddress.ToInt64();bytes=$module.ModuleMemorySize}}
  }finally{$p.Dispose()}
  $valid=@($sample.threads|Where-Object {$null -ne $_.id -and $null -ne $_.startUtc})
  $earliest=@($valid|Sort-Object startUtc|Select-Object -First 1)
  if($earliest.Count -ne 1){throw 'Earliest-created thread unavailable'}
  $selected=@($earliest[0])+@($valid|Where-Object {$_.id -ne $earliest[0].id}|Sort-Object totalCpuMilliseconds -Descending|Select-Object -First 2)
  if($selected.Count -ne 3){throw 'Three current thread candidates required'}
  foreach($thread in $selected){
   Assert-Owner
   $context=[TravelerOwnedThreadContext]::Capture([uint32]$ownedId,[uint32]$thread.id,$expectedStart.ToFileTimeUtc(),$expectedImage)
   $sample.contexts+=$context
   # Capture performs one ResumeThread in finally for each successful suspend.
   # Never kill this existing editor or retry a suspension on failure.
   if($context.Suspended -and (!$context.ResumeAttempted -or !$context.ResumeSucceeded)){$r.resumeFailure=$true;throw 'Thread resume unconfirmed; stop sampling and inspect receipt'}
   $context|Add-Member -NotePropertyName EarliestCreatedThread -NotePropertyValue ($thread.id -eq $earliest[0].id)
   $context|Add-Member -NotePropertyName SelectedThreadStartUtc -NotePropertyValue $thread.startUtc
   $context|Add-Member -NotePropertyName SelectedThreadCpuMilliseconds -NotePropertyValue $thread.totalCpuMilliseconds
   $context|Add-Member -NotePropertyName RipModule -NotePropertyValue $null
   $context|Add-Member -NotePropertyName RipModuleOffsetHex -NotePropertyValue $null
   if($null -ne $context.Rip){
    $address=[Convert]::ToUInt64($context.Rip,16)
    foreach($module in $sample.modules){if($address -ge [uint64]$module.baseAddress -and $address -lt ([uint64]$module.baseAddress+[uint64]$module.bytes)){$context.RipModule=$module.name;$context.RipModuleOffsetHex=($address-[uint64]$module.baseAddress).ToString('X');break}}
   }
   if($context.Error){throw ('Context capture failed: '+$context.Error)}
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

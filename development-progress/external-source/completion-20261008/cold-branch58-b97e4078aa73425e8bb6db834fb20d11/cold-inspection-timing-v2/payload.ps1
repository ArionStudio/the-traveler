$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$diagnosticClock=[Diagnostics.Stopwatch]::StartNew();$diagnosticCount=0
function DiagnosticProgress([string]$stage){$script:diagnosticCount++;if($script:diagnosticCount -gt 256){throw 'Diagnostic event bound exceeded'};[Console]::Error.WriteLine(('COLD_DIAGNOSTIC|stage='+$stage+'|elapsed_ms='+$diagnosticClock.ElapsedMilliseconds));[Console]::Error.Flush()}
DiagnosticProgress 'script_begin'

$cutoff=[DateTimeOffset]::Parse('2026-10-09T16:03:59.523943Z')
function AssertDeadline{if([DateTimeOffset]::UtcNow -ge $cutoff){throw 'Cold persistence inspection deadline expired'}}
function InputInteger($value,$minimum,$maximum,$name){
 if(($value -isnot [int] -and $value -isnot [long]) -or $value -lt $minimum -or $value -gt $maximum){throw ('Integer bounds rejected: '+$name)}
 return [int]$value
}

function IsolatedNoReparse([string]$path){
 $cursor=[IO.Path]::GetFullPath($path)
 while($cursor){if([IO.File]::Exists($cursor) -or [IO.Directory]::Exists($cursor)){if(([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint) -ne 0){throw 'Isolated path reparse ancestry forbidden'}};$parent=[IO.Path]::GetDirectoryName($cursor);if($parent -eq $cursor){break};$cursor=$parent}
}

function IsolatedHash([string]$path,[long]$maximum){
 AssertDeadline;IsolatedNoReparse $path
 $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 $sha=[Security.Cryptography.SHA256]::Create();$buffer=New-Object byte[] 1048576
 try{if($stream.Length -gt $maximum){throw 'Isolated evidence byte bound exceeded'};while($true){AssertDeadline;$n=$stream.Read($buffer,0,$buffer.Length);AssertDeadline;if($n -eq 0){break};$sha.TransformBlock($buffer,0,$n,$buffer,0)|Out-Null};$sha.TransformFinalBlock([byte[]]@(),0,0)|Out-Null;return ([BitConverter]::ToString($sha.Hash)).Replace('-','').ToLowerInvariant()}
 finally{$stream.Dispose();$sha.Dispose()}
}

function RelaunchRelative([string]$value){
 if(!$value -or $value.Length -gt 512 -or $value -match '[\\:]' -or $value.StartsWith('/') -or $value.EndsWith('/') -or $value -match '[\x00-\x1f*?"<>|]'){throw 'Strict bounded relative inventory path required'}
 foreach($part in $value.Split('/')){if(!$part -or $part -in @('.','..') -or $part.EndsWith('.') -or $part.EndsWith(' ') -or $part -match '^(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)'){throw 'Noncanonical inventory segment'}}
 return $value
}

function RelaunchJSON([string]$path,[string]$hash){
 AssertDeadline;IsolatedNoReparse $path
 $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 $memory=New-Object IO.MemoryStream;$sha=[Security.Cryptography.SHA256]::Create();$buffer=New-Object byte[] 32768
 try{
  if($stream.Length -gt 4194304){throw 'Relaunch spec exceeds byte bound'}
  while($true){AssertDeadline;$n=$stream.Read($buffer,0,$buffer.Length);AssertDeadline;if(!$n){break};$memory.Write($buffer,0,$n)}
  $bytes=$memory.ToArray();if(([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant() -cne $hash){throw 'Relaunch spec raw bytes changed'}
  return ([Text.Encoding]::UTF8.GetString($bytes)|ConvertFrom-Json)
 }finally{$stream.Dispose();$memory.Dispose();$sha.Dispose()}
}

function RelaunchTree([string]$root){
 AssertDeadline;IsolatedNoReparse $root
 if(![IO.Directory]::Exists($root)){throw 'Previously owned profile/config directory required'}
 $root=[IO.Path]::GetFullPath($root).Replace('\','/').TrimEnd('/');$files=New-Object Collections.Generic.List[object];$dirs=New-Object Collections.Generic.List[string]
 $pending=New-Object Collections.Generic.Queue[string];$pending.Enqueue($root);$bytes=0L;$entries=0
 while($pending.Count){
  AssertDeadline;$folder=$pending.Dequeue();IsolatedNoReparse $folder
  foreach($item in @(Get-ChildItem -LiteralPath $folder -Force -ErrorAction Stop)){
   AssertDeadline;$entries++;if($entries -gt 8192){throw 'Relaunch directory entry bound exceeded'}
   IsolatedNoReparse $item.FullName;$relative=$item.FullName.Replace('\','/').Substring($root.Length+1);RelaunchRelative $relative|Out-Null
   if($item.PSIsContainer){$dirs.Add($relative);$pending.Enqueue($item.FullName)}else{
    if($files.Count -ge 4096 -or $item.Length -gt 268435456){throw 'Relaunch file/count bound exceeded'}
    $bytes+=[long]$item.Length;if($bytes -gt 8589934592){throw 'Relaunch inventory byte bound exceeded'}
    $hash=IsolatedHash $item.FullName 268435456;$after=Get-Item -LiteralPath $item.FullName
    if($after.Length -ne $item.Length -or $after.LastWriteTimeUtc.Ticks -ne $item.LastWriteTimeUtc.Ticks){throw 'Inventory file changed during hash'}
    $files.Add([pscustomobject]@{path=$relative;sha256=$hash;bytes=[long]$item.Length;regular=$true;reparsePoint=$false})
   }
  }
 }
 return @{files=@($files.ToArray()|Sort-Object path);directories=@($dirs.ToArray()|Sort-Object);bytes=$bytes}
}

function RelaunchSameFiles($actual,$expected){
 if(@($actual).Count -ne @($expected).Count){throw 'Exact inventory membership changed'}
 $index=@{};foreach($row in @($expected)){
  $name=RelaunchRelative ([string]$row.path);$key=$name.ToLowerInvariant()
  if($index.ContainsKey($key) -or $row.sha256 -isnot [string] -or $row.sha256 -cnotmatch '^[0-9a-f]{64}$' -or $row.regular -isnot [bool] -or !$row.regular -or $row.reparsePoint -isnot [bool] -or $row.reparsePoint){throw 'Exact expected regular-file metadata required'}
  $size=InputInteger $row.bytes 0 268435456 'inventory bytes';$index[$key]=@($row.sha256,[long]$size)
 }
 foreach($row in @($actual)){$key=([string]$row.path).ToLowerInvariant();if(!$index.ContainsKey($key) -or $row.sha256 -cne $index[$key][0] -or [long]$row.bytes -ne $index[$key][1]){throw 'Exact inventory bytes changed'};$index.Remove($key)}
 if($index.Count){throw 'Inventory membership incomplete'}
}

function RelaunchOverlays($spec){
 $shared=@('bin/config/base/the_traveler_shared.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_shared.xml')
 $library=@('bin/config/base/the_traveler_library.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_library.xml')
 $presets=@('bin/config/base/the_traveler_presets.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_presets.xml')
 $branchPlans=@('bin/config/base/the_traveler_branch_plans.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_branch_plans.xml')
 $rows=@($spec.runtimeOverlays);$seen=@{}
 if($rows.Count -notin @(0,2,4,6,8)){throw 'Exact shared pair, shared-library four, shared-library-preset six or complete eight overlay set required'}
 foreach($row in $rows){
  if($row.path -isnot [string] -or $row.path -cnotin @($shared+$library+$presets+$branchPlans) -or $seen.ContainsKey($row.path)){throw 'Unknown or repeated runtime overlay'}
  $seen[$row.path]=$true
 }
 $required=if($rows.Count -eq 2){$shared}elseif($rows.Count -eq 4){@($shared+$library)}elseif($rows.Count -eq 6){@($shared+$library+$presets)}elseif($rows.Count -eq 8){@($shared+$library+$presets+$branchPlans)}else{@()}
 foreach($path in $required){if(!$seen.ContainsKey($path)){throw 'Complete shared/library/preset base required before complete branch-plan pair'}}
 $pinned=@($spec.configFiles|Where-Object{$seen.ContainsKey([string]$_.path)})
 RelaunchSameFiles $rows $pinned
 RelaunchSameFiles $pinned $rows
}

function RelaunchConfig($spec){
 RelaunchOverlays $spec
 $actual=New-Object Collections.Generic.List[object]
 foreach($group in @('bin/config/base','bin/config/r4game/user_config_matrix/pc')){
  $tree=RelaunchTree ($spec.runtimeRoot+'/'+$group)
  foreach($row in @($tree.files)){$actual.Add([pscustomobject]@{path=$group+'/'+$row.path;sha256=$row.sha256;bytes=$row.bytes;regular=$true;reparsePoint=$false})}
 }
 RelaunchSameFiles @($actual.ToArray()) @($spec.configFiles)
}

function RelaunchCritical($spec){
 foreach($pair in @(@($spec.executable,$spec.executableSHA256,$spec.executableBytes),@(($spec.runtimeRoot+'/bin/gameconf.cfg'),$spec.gameconfSHA256,$spec.gameconfBytes))){
  if($pair[1] -isnot [string] -or $pair[1] -cnotmatch '^[0-9a-f]{64}$'){throw 'Pinned critical hash required'}
  $size=InputInteger $pair[2] 1 1073741824 'critical runtime bytes'
  if((IsolatedHash $pair[0] 1073741824) -cne $pair[1] -or (Get-Item -LiteralPath $pair[0]).Length -ne $size){throw 'Critical copied runtime bytes changed'}
 }
 $config=$spec.runtimeRoot+'/bin/gameconf.cfg';IsolatedNoReparse $config
 if((Get-Item -LiteralPath $config).Length -gt 65536){throw 'Bounded copied gameconf required'}
 $text=[Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($config))
 $titles=@([regex]::Matches($text,'(?m)^\s*title\s+"([^"\r\n]+)"'))
 if($titles.Count -ne 1 -or $titles[0].Groups[1].Value -cne ('TheTraveler-Verification-'+$spec.operationId)){throw 'Exact existing profile title required'}
}

function RelaunchProbe($spec){
 $path='C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/scripts/local/travelerprobes/traveler_isolated_persistence.ws'
 if($spec.projectProbe.path -cne $path -or $spec.projectProbe.present -isnot [bool]){throw 'Exact verification-only probe observation required'}
 IsolatedNoReparse $path;$present=[IO.File]::Exists($path)
 if($present -ne $spec.projectProbe.present -or [IO.Directory]::Exists($path)){throw 'Verification-only probe presence changed'}
 if($present){$size=InputInteger $spec.projectProbe.bytes 1 268435456 'probe bytes';if((IsolatedHash $path 268435456) -cne $spec.projectProbe.sha256 -or (Get-Item -LiteralPath $path).Length -ne $size){throw 'Verification-only project probe changed'}}
}

DiagnosticProgress 'spec_begin'
$spec=RelaunchJSON 'C:/WitcherMod/verification/desktop-runner-v1/isolation-operations/568ae3db125749a98cd6387147e5eaf9/relaunch/b97e4078aa73425e8bb6db834fb20d11/spec.json' 'c682b870aca6114e2a2a4106d3a89fc9f2cf6de8d135d7158d3b24251f42ad2c'
$owner=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('eyJwaWQiOjI4NjIwLCJzdGFydGVkVXRjIjoiMjAyNi0xMC0wOVQxNTowNzozMS42ODY0Mzg1WiIsImV4ZWN1dGFibGUiOiJDOi9XaXRjaGVyTW9kL3ZlcmlmaWNhdGlvbi9kZXNrdG9wLXJ1bm5lci12MS9ydW50aW1lLzU2OGFlM2RiMTI1NzQ5YTk4Y2Q2Mzg3MTQ3ZTVlYWY5L2Jpbi94NjRfUmVkS2l0L2VkaXRvci5leGUiLCJleGVjdXRhYmxlU0hBMjU2IjoiNDIyY2ViYmNlZmRlMzYzNzU5MDhjZGQ3OGQwOTdhNDY3MmVmMjZmMjg0OTRiMmYxZGMwOWI2NmI3YTcyYWE0NiJ9'))|ConvertFrom-Json
function AssertColdProcess{
 AssertDeadline
 $rows=@(Get-Process -Name editor -ErrorAction SilentlyContinue)
 if($rows.Count -ne 1 -or $rows[0].Id -ne $owner.pid -or $rows[0].StartTime.ToUniversalTime().ToString('o') -cne $owner.startedUtc -or $rows[0].MainModule.FileName.Replace('\','/') -ine $owner.executable){throw 'Sole exact copied process required'}
 $rows[0].Refresh();if($rows[0].HasExited){throw 'Copied process exited'}
 AssertDeadline
}
DiagnosticProgress 'process_begin'
AssertColdProcess
DiagnosticProgress 'critical_begin'
RelaunchCritical $spec
DiagnosticProgress 'critical_end'
RelaunchConfig $spec
DiagnosticProgress 'config_end'
RelaunchProbe $spec
DiagnosticProgress 'probe_end'
IsolatedNoReparse $spec.saveRoot
DiagnosticProgress 'profile_begin'
$tree=RelaunchTree $spec.profileRoot
DiagnosticProgress 'profile_end'
AssertColdProcess
DiagnosticProgress 'final_process_end'
@{operationId=$spec.operationId;attemptId=$spec.attemptId;relaunchSpecSHA256='c682b870aca6114e2a2a4106d3a89fc9f2cf6de8d135d7158d3b24251f42ad2c';profileRoot=$spec.profileRoot;files=@($tree.files);directories=@($tree.directories);process=$owner;complete=$true;ancestorsVerified=$true;criticalRuntimeVerified=$true;configInventoryVerified=$true;projectProbeVerified=$true;observedAtUtc=[DateTime]::UtcNow.ToString('o');freshNativeSettingsReadVerified=$false;wholeRuntimeUnchangedVerified=$false;saveTrialAuthorized=$false}|ConvertTo-Json -Depth 8 -Compress

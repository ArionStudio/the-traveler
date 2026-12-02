param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/branch-plans-registration-native-831d7fae38ae461e87ff8a0345fc0eed';$runtime='C:/WitcherMod/verification/desktop-runner-v1/runtime/568ae3db125749a98cd6387147e5eaf9';$cutoff=[DateTimeOffset]::Parse($NotAfterUtc)
if($cutoff.Offset -ne [TimeSpan]::Zero){throw 'Explicit UTC cutoff required'}
function Check {if([DateTimeOffset]::UtcNow -ge $cutoff){throw 'Registration cutoff expired'};if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor must be absent'};if([DateTimeOffset]::UtcNow -ge $cutoff){throw 'Registration cutoff expired after process observation'}}
function NoReparse([string]$path){$v=[IO.Path]::GetFullPath($path);while($v){if([IO.File]::Exists($v) -or [IO.Directory]::Exists($v)){if(([IO.File]::GetAttributes($v) -band [IO.FileAttributes]::ReparsePoint)){throw 'Reparse ancestor'}};$v=[IO.Path]::GetDirectoryName($v)}}
function HashBytes([byte[]]$bytes){$h=[Security.Cryptography.SHA256]::Create();try{return ([BitConverter]::ToString($h.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()}finally{$h.Dispose()}}
function ReadSource($row){Check;NoReparse $row.source;$f=[IO.File]::Open($row.source,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read);try{if($f.Length -ne $row.bytes -or $f.Length -gt 4096){throw 'Exact bounded registration source required'};$b=New-Object byte[] ([int]$f.Length);$at=0;while($at -lt $b.Length){Check;$n=$f.Read($b,$at,$b.Length-$at);if(!$n){throw 'Short registration source'};$at+=$n};if((HashBytes $b) -cne $row.sha256){throw 'Registration source hash mismatch'};return ,$b}finally{$f.Dispose()}}
function NewJson($path,$value){NoReparse $path;$b=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 8));$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($b,0,$b.Length);$f.Flush($true)}finally{$f.Dispose()}}
$specs=@(
 [pscustomobject]@{source='C:/WitcherMod/verification/branch-plans-registration-native-831d7fae38ae461e87ff8a0345fc0eed/the_traveler_branch_plans.ini';destination='C:/WitcherMod/verification/desktop-runner-v1/runtime/568ae3db125749a98cd6387147e5eaf9/bin/config/base/the_traveler_branch_plans.ini';sha256='049ee86cba6d96a3875a1b433bb136dfb03e4d42036293241b199c7e51188453';bytes=[long]2098},
 [pscustomobject]@{source='C:/WitcherMod/verification/branch-plans-registration-native-831d7fae38ae461e87ff8a0345fc0eed/the_traveler_branch_plans.xml';destination='C:/WitcherMod/verification/desktop-runner-v1/runtime/568ae3db125749a98cd6387147e5eaf9/bin/config/r4game/user_config_matrix/pc/the_traveler_branch_plans.xml';sha256='cdbad9d24719bad962841396929d459f95c0982a15a1bc9c783ff7a00d529bc0';bytes=[long]275}
)
Check;NoReparse $root;NoReparse $runtime
if(![IO.Directory]::Exists($root) -or ![IO.Directory]::Exists($runtime)){throw 'Existing owned operation/runtime required'}
$exe=$runtime+'/bin/x64_RedKit/editor.exe';$gameconf=$runtime+'/bin/gameconf.cfg'
foreach($pair in @(@($exe,'422cebbcefde36375908cdd78d097a4672ef26f28494b2f1dc09b66b7a72aa46',198202320),@($gameconf,'b4a8e84535f033995b92ab8c0d21de2201d0cb907893959c1e87e7db213da305',343))){
 Check;NoReparse $pair[0];$before=Get-Item -LiteralPath $pair[0] -Force
 if($before.Length -ne $pair[2] -or (Get-FileHash -LiteralPath $pair[0] -Algorithm SHA256).Hash.ToLowerInvariant() -cne $pair[1]){throw 'Exact copied executable/title config required'}
 Check;$after=Get-Item -LiteralPath $pair[0] -Force;if($after.Length -ne $before.Length -or $after.LastWriteTimeUtc.Ticks -ne $before.LastWriteTimeUtc.Ticks){throw 'Critical copied file changed during hash'}
}
$payloads=New-Object Collections.Generic.List[byte[]]
foreach($row in $specs){Check;NoReparse $row.destination;if([IO.File]::Exists($row.destination) -or [IO.Directory]::Exists($row.destination)){throw 'New registry destination already exists; reconcile'};if(![IO.Directory]::Exists([IO.Path]::GetDirectoryName($row.destination))){throw 'Existing copied config parent required'};$payloads.Add((ReadSource $row))}
Check
NewJson ($root+'/registration.started.json') @{schemaVersion=1;operationId='831d7fae38ae461e87ff8a0345fc0eed';runtimeOperationId='568ae3db125749a98cd6387147e5eaf9';runtimeRoot=$runtime;startedUtc=[DateTimeOffset]::UtcNow.ToString('o');files=@($specs);replayAllowed=$false}
$results=New-Object Collections.Generic.List[object];$failure=$null
try {
 for($i=0;$i -lt 2;$i++){
  $row=$specs[$i];Check;NoReparse $row.destination
  $observed=[pscustomobject]@{destination=$row.destination;beforeAbsent=$true;writeAttempted=$true;written=$false;readbackVerified=$false;sha256=$null;bytes=$null};$results.Add($observed)
  $f=[IO.File]::Open($row.destination,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  try{$b=$payloads[$i];$f.Write($b,0,$b.Length);$f.Flush($true);$observed.written=$true}finally{$f.Dispose()}
  Check;NoReparse $row.destination;$after=Get-Item -LiteralPath $row.destination -Force
  $observed.bytes=[long]$after.Length;$observed.sha256=(Get-FileHash -LiteralPath $row.destination -Algorithm SHA256).Hash.ToLowerInvariant();Check
  $final=Get-Item -LiteralPath $row.destination -Force;if($observed.bytes -ne $row.bytes -or $observed.sha256 -cne $row.sha256 -or $final.Length -ne $after.Length -or $final.LastWriteTimeUtc.Ticks -ne $after.LastWriteTimeUtc.Ticks){throw 'Registration readback mismatch'}
  $observed.readbackVerified=$true
 }
 Check
}catch{$failure=$_.Exception.Message}
$result=[ordered]@{schemaVersion=1;operationId='831d7fae38ae461e87ff8a0345fc0eed';runtimeOperationId='568ae3db125749a98cd6387147e5eaf9';runtimeRoot=$runtime;finishedUtc=[DateTimeOffset]::UtcNow.ToString('o');complete=($null -eq $failure);outcomeUncertain=($null -ne $failure);error=$failure;files=@($results.ToArray());replayAllowed=$false;writeScope='exact_two_new_copied_runtime_config_files';originalProjectWritten=$false;officialRuntimeWritten=$false;personalProfileWritten=$false;saveBytesWritten=$false;personalIntegrityVerified=$false;nativeGroupRegistered=$false;registryDiskDurabilityVerified=$false;requiresNewColdSpec=$true}
NewJson ($root+'/registration.receipt.json') $result
$result|ConvertTo-Json -Depth 8 -Compress
if($null -ne $failure){throw 'Registration outcome retained; do not replay'}

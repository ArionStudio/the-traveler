param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='@ROOT@';$runtime='@RUNTIME@';$operationId='@OP@';$cutoff=[DateTimeOffset]::Parse($NotAfterUtc)
if($cutoff.Offset -ne [TimeSpan]::Zero){throw 'Explicit UTC cutoff required'}
function Check {if([DateTimeOffset]::UtcNow -ge $cutoff){throw 'Registration cutoff expired'};if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor must be absent'};if([DateTimeOffset]::UtcNow -ge $cutoff){throw 'Registration cutoff expired after observation'}}
function NoReparse([string]$path){$v=[IO.Path]::GetFullPath($path);while($v){if([IO.File]::Exists($v) -or [IO.Directory]::Exists($v)){if(([IO.File]::GetAttributes($v) -band [IO.FileAttributes]::ReparsePoint)){throw 'Reparse ancestor'}};$v=[IO.Path]::GetDirectoryName($v)}}
function HashBytes([byte[]]$bytes){$h=[Security.Cryptography.SHA256]::Create();try{return ([BitConverter]::ToString($h.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()}finally{$h.Dispose()}}
function ReadPinned([string]$path,[string]$sha,[long]$size){Check;NoReparse $path;$f=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read);try{if($f.Length -ne $size -or $size -gt 8388608){throw 'Bounded exact config bytes required'};$b=New-Object byte[] ([int]$size);$at=0;while($at -lt $b.Length){Check;$n=$f.Read($b,$at,$b.Length-$at);if(!$n){throw 'Short config read'};$at+=$n};if($sha -and (HashBytes $b) -cne $sha){throw 'Config hash mismatch'};Check;return ,$b}finally{$f.Dispose()}}
function WriteNew([string]$path,[byte[]]$bytes){Check;NoReparse $path;$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true)}finally{$f.Dispose()};Check}
function ReplacePinned([string]$path,[byte[]]$bytes,[string]$beforeSHA,[long]$beforeBytes,[string]$pending,[string]$backup){
 Check;NoReparse $path;NoReparse $pending;NoReparse $backup
 if([IO.File]::Exists($pending) -or [IO.File]::Exists($backup) -or [IO.Directory]::Exists($pending) -or [IO.Directory]::Exists($backup)){throw 'Replacement evidence already exists'}
 $null=ReadPinned $path $beforeSHA $beforeBytes
 WriteNew $pending $bytes
 $null=ReadPinned $path $beforeSHA $beforeBytes
 Check;[IO.File]::Replace($pending,$path,$backup,$false)
 $null=ReadPinned $backup $beforeSHA $beforeBytes
 $null=ReadPinned $path (HashBytes $bytes) $bytes.Length
 Check
}
function NewJson([string]$path,$value){WriteNew $path ([Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12)))}
function ConfigInventory {
 Check;$base=$runtime+'/bin/config';NoReparse $base
 $queue=New-Object Collections.Generic.Queue[string];$queue.Enqueue($base)
 $rows=New-Object Collections.Generic.List[object];[long]$total=0;[int]$entries=0
 while($queue.Count){Check;$directory=$queue.Dequeue();NoReparse $directory
  $iterator=[IO.Directory]::EnumerateFileSystemEntries($directory).GetEnumerator()
  try{while($true){Check;$more=$iterator.MoveNext();Check;if(!$more){break};$entries++;if($entries -gt 512){throw 'Config inventory entry bound'}
   $path=[string]$iterator.Current;NoReparse $path;$attributes=[IO.File]::GetAttributes($path)
   if($attributes -band [IO.FileAttributes]::Directory){if($queue.Count -ge 512){throw 'Config inventory queue bound'};$queue.Enqueue($path);continue}
   $entry=New-Object IO.FileInfo($path);$total+=$entry.Length;if($total -gt 67108864){throw 'Config inventory byte bound'}
   $b=ReadPinned $path '' $entry.Length;$rel=$path.Substring($base.Length).Replace('\','/').TrimStart('/');$rows.Add([pscustomobject]@{relative=$rel;bytes=[long]$b.Length;sha256=HashBytes $b})
  }}finally{$iterator.Dispose()}
 }
 Check;return ,@($rows.ToArray()|Sort-Object relative)
}
$specs=@(
@ROWS@
)
Check;NoReparse $root;NoReparse $runtime
if(![IO.Directory]::Exists($root) -or ![IO.Directory]::Exists($runtime)){throw 'Existing owned operation/runtime required'}
foreach($pair in @(@(($runtime+'/bin/x64_RedKit/editor.exe'),'422cebbcefde36375908cdd78d097a4672ef26f28494b2f1dc09b66b7a72aa46',198202320),@(($runtime+'/bin/gameconf.cfg'),'b4a8e84535f033995b92ab8c0d21de2201d0cb907893959c1e87e7db213da305',343))){Check;NoReparse $pair[0];$a=Get-Item -LiteralPath $pair[0] -Force;if($a.Length -ne $pair[2] -or (Get-FileHash -LiteralPath $pair[0] -Algorithm SHA256).Hash.ToLowerInvariant() -cne $pair[1]){throw 'Copied executable/title pin mismatch'};Check;$z=Get-Item -LiteralPath $pair[0] -Force;if($a.Length -ne $z.Length -or $a.LastWriteTimeUtc.Ticks -ne $z.LastWriteTimeUtc.Ticks){throw 'Copied critical file changed'}}
$before=ConfigInventory;$payloads=New-Object Collections.Generic.List[byte[]]
foreach($row in $specs){Check;NoReparse $row.destination;if(![IO.Directory]::Exists([IO.Path]::GetDirectoryName($row.destination))){throw 'Existing config parent required'};$payloads.Add((ReadPinned $row.source $row.sha256 $row.bytes));if($row.beforeSHA256){$null=ReadPinned $row.destination $row.beforeSHA256 $row.beforeBytes}else{if([IO.File]::Exists($row.destination) -or [IO.Directory]::Exists($row.destination)){throw 'New config destination exists'}}}
NewJson ($root+'/registration.started.json') @{schemaVersion=1;operationId=$operationId;runtimeRoot=$runtime;notAfterUtc=$cutoff.ToString('o');startedUtc=[DateTimeOffset]::UtcNow.ToString('o');files=$specs;beforeConfigInventory=$before;replayAllowed=$false}
$results=New-Object Collections.Generic.List[object];$failure=$null;$after=$null
try {
 for($i=0;$i -lt $specs.Count;$i++){$row=$specs[$i];Check;$r=[pscustomobject]@{destination=$row.destination;writeAttempted=$true;readbackVerified=$false;backup=$null};$results.Add($r);if($row.beforeSHA256){$pending=$root+'/'+$row.file+'.pending';$backup=$root+'/'+$row.file+'.before';$r.backup=$backup;ReplacePinned $row.destination $payloads[$i] $row.beforeSHA256 $row.beforeBytes $pending $backup}else{WriteNew $row.destination $payloads[$i]};$null=ReadPinned $row.destination $row.sha256 $row.bytes;$r.readbackVerified=$true}
 $after=ConfigInventory;$expected=@{};foreach($r in $before){$expected[$r.relative]=$r};foreach($r in $specs){$relative=$r.relative.Substring('bin/config/'.Length);$expected[$relative]=[pscustomobject]@{relative=$relative;bytes=$r.bytes;sha256=$r.sha256}}
 if($after.Count -ne $expected.Count){throw 'Config membership changed outside five-file plan'};foreach($r in $after){if(!$expected.ContainsKey($r.relative) -or $expected[$r.relative].sha256 -cne $r.sha256 -or $expected[$r.relative].bytes -ne $r.bytes){throw 'Unplanned config content change'}};Check
}catch{$failure=$_.Exception.Message}
$result=[ordered]@{schemaVersion=1;operationId=$operationId;runtimeRoot=$runtime;finishedUtc=[DateTimeOffset]::UtcNow.ToString('o');complete=($null -eq $failure);outcomeUncertain=($null -ne $failure);error=$failure;files=@($results.ToArray());beforeConfigInventory=$before;afterConfigInventory=$after;replayAllowed=$false;writeScope='three_pinned_existing_ini_and_two_new_runtime_configs';configInventoryPreserved=($null -eq $failure);originalProjectWritten=$false;officialRuntimeWritten=$false;personalProfileWritten=$false;saveBytesWritten=$false;nativeGroupRegistered=$false;registryDiskDurabilityVerified=$false;externalWriterAtomicityVerified=$false;requiresNewColdSpec=$true}
# Retain an outcome even if the cutoff expired during mutation. This is only an owned evidence write.
NoReparse ($root+'/registration.receipt.json');$rb=[Text.Encoding]::UTF8.GetBytes(($result|ConvertTo-Json -Depth 12));$rf=[IO.File]::Open(($root+'/registration.receipt.json'),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$rf.Write($rb,0,$rb.Length);$rf.Flush($true)}finally{$rf.Dispose()}
$result|ConvertTo-Json -Depth 12 -Compress
if($null -ne $failure){throw 'Registration partial/unknown outcome retained; do not replay'}

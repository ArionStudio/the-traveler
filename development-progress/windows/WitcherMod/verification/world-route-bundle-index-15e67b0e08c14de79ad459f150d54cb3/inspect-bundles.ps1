param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/world-route-bundle-index-15e67b0e08c14de79ad459f150d54cb3'
$content='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content'
$deadline=[DateTime]::Parse($NotAfterUtc).ToUniversalTime()
$startedAt=[DateTime]::UtcNow
if($deadline -gt $startedAt.AddSeconds(180)){$deadline=$startedAt.AddSeconds(180)}
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Archive index cutoff expired'}}
function NoReparse([string]$p){$v=[IO.Path]::GetFullPath($p);while($v){$i=Get-Item -LiteralPath $v -Force;if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse path rejected'};$next=[IO.Path]::GetDirectoryName($v);if($next -eq $v){break};$v=$next}}
function WriteNew([string]$path,$value){Deadline;$b=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));if($b.Length -gt 4194304){throw 'Receipt bound'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($b,0,$b.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
Deadline;NoReparse $root;NoReparse $content
$source=$root+'/WorldRouteBundleIndex.cs';NoReparse $source
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'a2f6dfea440d294f265300d485ae706983243fb968c3f10cdd5a5090b9f49618'){throw 'Pinned reader source mismatch'}
WriteNew ($root+'/index.started.json') ([pscustomobject]@{schemaVersion=1;operationId='15e67b0e08c14de79ad459f150d54cb3';startedUtc=[DateTime]::UtcNow.ToString('o');readOnlyGameFiles=$true;extraction=$false})
Add-Type -LiteralPath $source
$queue=New-Object Collections.Queue;$queue.Enqueue($content)
$rows=New-Object Collections.ArrayList;$errors=New-Object Collections.ArrayList
$directories=0;$files=0;$bundleCount=0;$totalTables=0L;$totalMatches=0
while($queue.Count -gt 0){
 Deadline;$directory=[string]$queue.Dequeue();NoReparse $directory;$directories++;if($directories -gt 4096){throw 'Directory bound'}
 foreach($item in Get-ChildItem -LiteralPath $directory -Force){
  Deadline;if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse content item rejected'}
  if($item.PSIsContainer){if(($queue.Count+$directories) -ge 4096){throw 'Queued directory bound'};$queue.Enqueue($item.FullName);continue}
  $files++;if($files -gt 32768){throw 'Content file enumeration bound'}
  if($item.Extension -ine '.bundle'){continue};$bundleCount++;if($bundleCount -gt 1024){throw 'Bundle count bound'}
  NoReparse $item.FullName
  try {
   $budget=[int][Math]::Min([long]134217728,[long](536870912-$totalTables));$row=[WorldRouteBundleIndex]::Scan($item.FullName,$deadline,$budget);Deadline
   $totalTables+=$row.tableBytes;if($totalTables -gt 536870912){throw 'Aggregate table byte bound'}
   $totalMatches+=@($row.matches).Count;if($totalMatches -gt 64){throw 'Aggregate matching entry bound'}
   WriteNew ($root+'/index-'+$bundleCount.ToString('D4')+'.json') @{ok=$true;row=$row;tableBytesCharged=$row.tableBytes}
   [void]$rows.Add($row)
  } catch {
   $nativeError=$_.Exception;$charged=$false
   for($depth=0;$depth -lt 8 -and $null -ne $nativeError;$depth++){
    if($nativeError.Data.Contains('tableBytesBudgeted')){
     $charge=$nativeError.Data['tableBytesBudgeted'];if($charge -isnot [uint32] -or $charge -gt 134217728){throw 'Invalid native failure byte charge'}
     $totalTables+=[long]$charge;$charged=$true;break
    }
    $nativeError=$nativeError.InnerException
   }
   if(!$charged){throw 'Unaccounted native table read failure'}
   if($totalTables -gt 536870912){throw 'Aggregate failed table byte bound'}
   Deadline
   WriteNew ($root+'/index-'+$bundleCount.ToString('D4')+'.json') @{ok=$false;archive=$item.FullName;size=$item.Length;tableBytesCharged=$charge;reason=$_.Exception.Message}
   if($_.Exception.Message -match 'bound|cutoff'){throw}
   [void]$errors.Add([pscustomobject]@{archive=$item.FullName;size=$item.Length;lastWriteUtc=$item.LastWriteTimeUtc.ToString('o');reason=$_.Exception.Message})
  }
 }
}
Deadline
$r=[pscustomobject]@{schemaVersion=1;kind='world_route_archive_index_trial';operationId='15e67b0e08c14de79ad459f150d54cb3';createdUtc=[DateTime]::UtcNow.ToString('o');gameContent=$content;directories=$directories;files=$files;bundles=$bundleCount;tableBytes=$totalTables;rows=@($rows);unsupported=@($errors);allEnumeratedBundlesParsed=($bundleCount -gt 0 -and $errors.Count -eq 0);matchingEntries=$totalMatches;archiveWholeHashVerified=$false;archiveSnapshotAtomic=$false;duplicateSelectionResolved=$false;extraction=$false;stockWritten=$false;nativeResourceParserVerified=$false}
WriteNew ($root+'/index.json') $r
$r|ConvertTo-Json -Depth 12

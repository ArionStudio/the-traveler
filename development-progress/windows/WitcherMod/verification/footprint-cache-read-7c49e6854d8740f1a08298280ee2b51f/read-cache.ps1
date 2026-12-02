param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/footprint-cache-read-7c49e6854d8740f1a08298280ee2b51f';$content='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content/content0'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$cutoff=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
$deadline=[DateTime]::UtcNow.AddSeconds(180);if($cutoff -lt $deadline){$deadline=$cutoff}
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Texture cache extraction cutoff expired'}}
function NoReparse([string]$path){$at=[IO.Path]::GetFullPath($path);while($at){if(Test-Path -LiteralPath $at){$v=Get-Item -LiteralPath $at -Force;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($at);if($parent -eq $at){break};$at=$parent}}
function Hash([string]$path,[long]$max){Deadline;NoReparse $path;$v=Get-Item -LiteralPath $path -Force;if($v.PSIsContainer -or $v.Length -lt 1 -or $v.Length -gt $max){throw 'Bounded regular file required'};$length=$v.Length;$mtime=$v.LastWriteTimeUtc;$digest=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();$v=Get-Item -LiteralPath $path -Force;Deadline;if($v.Length -ne $length -or $v.LastWriteTimeUtc -ne $mtime){throw 'File changed during hash'};return $digest}
function NewJSON([string]$path,$value){Deadline;NoReparse $path;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));if($bytes.Length -gt 1048576){throw 'Receipt byte bound'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
function CachePaths {
 Deadline;NoReparse $content;$queue=[Collections.Generic.Queue[string]]::new();$queue.Enqueue($content);$dirs=0;$entries=0;$paths=[Collections.Generic.List[string]]::new()
 while($queue.Count -gt 0){Deadline;$at=$queue.Dequeue();if(++$dirs -gt 32){throw 'Content directory bound'};NoReparse $at;$iterator=[IO.Directory]::EnumerateFileSystemEntries($at).GetEnumerator()
  try{while($true){Deadline;$more=$iterator.MoveNext();Deadline;if(!$more){break};if(++$entries -gt 1024){throw 'Content entry bound'};$path=[string]$iterator.Current;NoReparse $path;$item=Get-Item -LiteralPath $path -Force;Deadline
   if($item.PSIsContainer){if($queue.Count+$dirs -ge 32){throw 'Queued content directory bound'};$queue.Enqueue($path)}
   elseif($path.EndsWith('.cache',[StringComparison]::OrdinalIgnoreCase)){if($paths.Count -ge 32){throw 'Cache file count bound'};$paths.Add($path)}
  }}finally{$iterator.Dispose()}
 }
 Deadline;return @($paths.ToArray()|Sort-Object)
}
Deadline;NoReparse $root;NoReparse $content
if((Hash ($root+'/TextureCacheReader.cs') 65536) -cne '548ba27251996e16cc3fcebc2830699e4b0d3e9470e19350c0589b497cf34715'){throw 'Pinned cache reader required'}
Add-Type -Path ($root+'/TextureCacheReader.cs');Deadline
if(Test-Path -LiteralPath ($root+'/payloads')){throw 'Fresh payload output required'}
NewJSON ($root+'/started.json') ([pscustomobject]@{schemaVersion=1;operationId='7c49e6854d8740f1a08298280ee2b51f';kind='two_footprint_cache_read';createdUtc=[DateTime]::UtcNow.ToString('o');stockWritten=$false;gameHookInstalled=$false;replayAllowed=$false})
[void][IO.Directory]::CreateDirectory($root+'/payloads');Deadline
$paths=@(CachePaths);$records=[Collections.Generic.List[object]]::new();$remaining=[long]134217728;$bytesOut=[long]0;$matches=0
for($index=0;$index -lt $paths.Count;$index++){
 Deadline
 $read=[TravelerTextureCacheReader]::Read($paths[$index],$deadline,$remaining)
 if($read.bytesRead -lt 0 -or $read.bytesRead -gt $remaining){throw 'Native read budget mismatch'};$remaining-=$read.bytesRead
 foreach($entry in $read.selected){
  if(++$matches -gt 2){throw 'Multiple cache candidates need explicit priority review'}
  foreach($part in $entry.parts){Deadline;$raw=[byte[]]$part.raw;if($raw.Length -ne $part.bytes -or $raw.Length -gt 65545){throw 'Native payload size mismatch'};$bytesOut+=$raw.Length;if($bytesOut -gt 524288){throw 'Selected payload total bound'}
   $name='cache'+$index+'-'+$entry.side+'-mip'+$part.mipIndex+'.bin';$destination=$root+'/payloads/'+$name;NoReparse $destination
   $f=[IO.File]::Open($destination,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($raw,0,$raw.Length);$f.Flush()}finally{$f.Dispose()};Deadline
   if((Hash $destination 65545) -cne $part.sha256){throw 'Selected payload readback mismatch'};$part.raw=$null
   $part.outputPath='payloads/'+$name
  }
 }
 $records.Add($read)
 NewJSON ($root+'/cache'+$index+'-receipt.json') $read
}
$after=@(CachePaths);if($after.Count -ne $paths.Count){throw 'Cache membership changed'};for($i=0;$i -lt $paths.Count;$i++){if($after[$i] -cne $paths[$i]){throw 'Cache membership changed'};NoReparse $paths[$i];$item=Get-Item -LiteralPath $paths[$i] -Force;if($item.Length -ne $records[$i].bytes -or $item.LastWriteTimeUtc.ToString('o') -cne $records[$i].modifiedUtc){throw 'Cache path metadata changed'}}
if((Hash ($root+'/TextureCacheReader.cs') 65536) -cne '548ba27251996e16cc3fcebc2830699e4b0d3e9470e19350c0589b497cf34715'){throw 'Reader source changed'}
$outputIterator=[IO.Directory]::EnumerateFileSystemEntries($root+'/payloads').GetEnumerator();$observedOutput=0
try{while($true){Deadline;$more=$outputIterator.MoveNext();Deadline;if(!$more){break};if(++$observedOutput -gt 8){throw 'Selected output membership bound'};$path=[string]$outputIterator.Current;NoReparse $path;$v=Get-Item -LiteralPath $path -Force;if($v.PSIsContainer){throw 'Unexpected output directory'}}}finally{$outputIterator.Dispose()}
if($observedOutput -ne $matches*4){throw 'Selected output membership mismatch'}
foreach($r in $records){foreach($e in $r.selected){foreach($part in $e.parts){if((Hash ($root+'/'+$part.outputPath) 65545) -cne $part.sha256){throw 'Selected output changed before publication'}}}}
Deadline
$result=[pscustomobject]@{schemaVersion=1;operationId='7c49e6854d8740f1a08298280ee2b51f';kind='two_footprint_texture_cache_observation';sourceRoot=$content;readerSHA256='548ba27251996e16cc3fcebc2830699e4b0d3e9470e19350c0589b497cf34715';cacheCount=$paths.Count;selectedEntries=$matches;selectedPayloadBytes=$bytesOut;nativeBytesRead=134217728-$remaining;records=$records.ToArray();stockWritten=$false;gameHookInstalled=$false;wholeCacheHashVerified=$false;cacheSnapshotAtomic=$false;originalUpperMipContentVerified=$false;nativeTextureParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false;offlineInflateAndResidentComparisonRequired=$true;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')}
NewJSON ($root+'/receipt.json') $result;$result|ConvertTo-Json -Depth 12

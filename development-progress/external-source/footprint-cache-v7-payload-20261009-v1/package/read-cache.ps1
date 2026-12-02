param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/footprint-v7-payload-b4622633cb6d466bac09c4c90f7db5af';$content='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content/content0'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$cutoff=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
$deadline=[DateTime]::UtcNow.AddSeconds(180);if($cutoff -lt $deadline){$deadline=$cutoff}
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Texture cache extraction cutoff expired'}}
function NoReparse([string]$path){$at=[IO.Path]::GetFullPath($path);while($at){if(Test-Path -LiteralPath $at){$v=Get-Item -LiteralPath $at -Force;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($at);if($parent -eq $at){break};$at=$parent}}
function Hash([string]$path,[long]$max){Deadline;NoReparse $path;$v=Get-Item -LiteralPath $path -Force;if($v.PSIsContainer -or $v.Length -lt 1 -or $v.Length -gt $max){throw 'Bounded regular file required'};$length=$v.Length;$mtime=$v.LastWriteTimeUtc;$digest=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();$v=Get-Item -LiteralPath $path -Force;Deadline;if($v.Length -ne $length -or $v.LastWriteTimeUtc -ne $mtime){throw 'File changed during hash'};return $digest}
function NewJSON([string]$path,$value){Deadline;NoReparse $path;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));if($bytes.Length -gt 1048576){throw 'Receipt byte bound'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
function CachePaths {
 Deadline;NoReparse $content;$path=$content+'/texture.cache';NoReparse $path
 $item=Get-Item -LiteralPath $path -Force;Deadline
 if($item.PSIsContainer -or $item.Length -lt 32 -or $item.Length -gt 274877906944){throw 'Exact bounded content0 texture.cache required'}
 return $path
}
Deadline;NoReparse $root;NoReparse $content
if((Hash ($root+'/TextureCachePayload.cs') 65536) -cne 'a1802079b1430c9a90bc69ed3ef0da19e130f7c87df4f20968f565cb36c0a572'){throw 'Pinned cache reader required'}
if((Hash ($root+'/TextureCacheMetadata.cs') 65536) -cne 'c7a544cc0fef76bf01fe3c89b1f65a053f0b2d5c54275abfba65865d0da3867d'){throw 'Pinned metadata reader required'}
Add-Type -Path @(($root+'/TextureCacheMetadata.cs'),($root+'/TextureCachePayload.cs'));Deadline
if(Test-Path -LiteralPath ($root+'/payloads')){throw 'Fresh payload output required'}
NewJSON ($root+'/started.json') ([pscustomobject]@{schemaVersion=1;operationId='b4622633cb6d466bac09c4c90f7db5af';kind='two_footprint_cache_read';createdUtc=[DateTime]::UtcNow.ToString('o');stockWritten=$false;gameHookInstalled=$false;replayAllowed=$false})
[void][IO.Directory]::CreateDirectory($root+'/payloads');Deadline
$item=Get-Item -LiteralPath (CachePaths) -Force;Deadline;if($item.Length -ne 31255704789 -or $item.LastWriteTimeUtc -ne [DateTimeOffset]::Parse('2026-10-08T15:09:34.8298944Z').UtcDateTime){throw 'Exact native cache identity required'}
$paths=@(CachePaths);$records=[Collections.Generic.List[object]]::new();$remaining=[long]134217728;$bytesOut=[long]0;$matches=0
for($index=0;$index -lt $paths.Count;$index++){
 Deadline
 $read=[TravelerV7PayloadReader]::Read($paths[$index],$deadline,$remaining,31255704789,'e4ceea4ac9eaf69cb2b117dbb3c547d33b859c8460dfe8d74ff369f6c15fd875','768867262da894f7aa70256f6f64729e896809258f2374aaac390ac4c02e1aaa','0914b5dc140ed4b4fa2ab9c09ce84eae81fd86a3923aa61e42d86d7aa165e568','3f8d25327d0eaa0fbd0dc8b3a2f59820a3a698e32a9974798f47f8b503a9df6c')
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
if((Hash ($root+'/TextureCachePayload.cs') 65536) -cne 'a1802079b1430c9a90bc69ed3ef0da19e130f7c87df4f20968f565cb36c0a572'){throw 'Reader source changed'}
if((Hash ($root+'/TextureCacheMetadata.cs') 65536) -cne 'c7a544cc0fef76bf01fe3c89b1f65a053f0b2d5c54275abfba65865d0da3867d'){throw 'Metadata source changed'}
$outputIterator=[IO.Directory]::EnumerateFileSystemEntries($root+'/payloads').GetEnumerator();$observedOutput=0
try{while($true){Deadline;$more=$outputIterator.MoveNext();Deadline;if(!$more){break};if(++$observedOutput -gt 8){throw 'Selected output membership bound'};$path=[string]$outputIterator.Current;NoReparse $path;$v=Get-Item -LiteralPath $path -Force;if($v.PSIsContainer){throw 'Unexpected output directory'}}}finally{$outputIterator.Dispose()}
if($observedOutput -ne $matches*4){throw 'Selected output membership mismatch'}
foreach($r in $records){foreach($e in $r.selected){foreach($part in $e.parts){if((Hash ($root+'/'+$part.outputPath) 65545) -cne $part.sha256){throw 'Selected output changed before publication'}}}}
Deadline
$result=[pscustomobject]@{schemaVersion=1;operationId='b4622633cb6d466bac09c4c90f7db5af';kind='two_footprint_texture_cache_observation';sourceRoot=$content;readerSHA256='a1802079b1430c9a90bc69ed3ef0da19e130f7c87df4f20968f565cb36c0a572';cacheCount=$paths.Count;selectedEntries=$matches;selectedPayloadBytes=$bytesOut;nativeBytesRead=134217728-$remaining;records=$records.ToArray();stockWritten=$false;gameHookInstalled=$false;wholeCacheHashVerified=$false;cacheSnapshotAtomic=$false;originalUpperMipContentVerified=$false;nativeTextureParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false;offlineInflateAndResidentComparisonRequired=$true;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')}
NewJSON ($root+'/receipt.json') $result;$result|ConvertTo-Json -Depth 12

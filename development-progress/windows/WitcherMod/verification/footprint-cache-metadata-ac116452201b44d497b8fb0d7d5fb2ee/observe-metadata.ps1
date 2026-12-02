param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/footprint-cache-metadata-ac116452201b44d497b8fb0d7d5fb2ee';$content='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content/content0'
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
$path=CachePaths
$item=Get-Item -LiteralPath $path -Force;Deadline
if($item.Length -ne 31255704789 -or $item.LastWriteTimeUtc -ne [DateTimeOffset]::Parse('2026-10-08T15:09:34.8298944Z').UtcDateTime){throw 'Exact previously observed cache metadata required'}
if((Hash ($root+'/TextureCacheMetadata.cs') 65536) -cne 'c7a544cc0fef76bf01fe3c89b1f65a053f0b2d5c54275abfba65865d0da3867d'){throw 'Pinned metadata observer required'}
Add-Type -Path ($root+'/TextureCacheMetadata.cs');Deadline
NewJSON ($root+'/started.json') ([pscustomobject]@{schemaVersion=1;operationId='ac116452201b44d497b8fb0d7d5fb2ee';kind='exact_footprint_v7_metadata_diagnostic';createdUtc=[DateTime]::UtcNow.ToString('o');stockWritten=$false;payloadExtracted=$false;replayAllowed=$false})
$read=[TravelerCacheMetadataReader]::Observe($path,$deadline,134217728,31255704789,'e4ceea4ac9eaf69cb2b117dbb3c547d33b859c8460dfe8d74ff369f6c15fd875')
$after=CachePaths;$item=Get-Item -LiteralPath $after -Force;Deadline
if($after -cne $path -or $item.Length -ne $read.bytes -or $item.LastWriteTimeUtc.ToString('o') -cne $read.modifiedUtc){throw 'Cache path metadata changed'}
if((Hash ($root+'/TextureCacheMetadata.cs') 65536) -cne 'c7a544cc0fef76bf01fe3c89b1f65a053f0b2d5c54275abfba65865d0da3867d'){throw 'Metadata observer changed'}
$result=[pscustomobject]@{schemaVersion=1;operationId='ac116452201b44d497b8fb0d7d5fb2ee';kind='exact_footprint_v7_metadata_diagnostic';readerSHA256='c7a544cc0fef76bf01fe3c89b1f65a053f0b2d5c54275abfba65865d0da3867d';record=$read;stockWritten=$false;gameHookInstalled=$false;payloadExtracted=$false;version7DecoderVerified=$false;originalUpperMipContentVerified=$false;nativeTextureParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')}
NewJSON ($root+'/receipt.json') $result;$result|ConvertTo-Json -Depth 12

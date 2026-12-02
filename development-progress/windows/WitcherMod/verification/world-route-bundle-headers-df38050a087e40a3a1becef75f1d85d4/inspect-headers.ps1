param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/world-route-bundle-headers-df38050a087e40a3a1becef75f1d85d4';$content='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content'
$deadline=[DateTimeOffset]::Parse($NotAfterUtc);if($deadline.Offset -ne [TimeSpan]::Zero){throw 'UTC cutoff required'}
$limit=[DateTimeOffset]::UtcNow.AddSeconds(180);if($deadline -gt $limit){$deadline=$limit}
function Deadline {if([DateTimeOffset]::UtcNow -ge $deadline){throw 'Header diagnostic cutoff expired'}}
function NoReparse([string]$path){$p=[IO.Path]::GetFullPath($path);while($p){$i=Get-Item -LiteralPath $p -Force;if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse path rejected'};$next=[IO.Path]::GetDirectoryName($p);if($next -eq $p){break};$p=$next}}
function WriteNew([string]$path,$value){Deadline;$b=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 8));if($b.Length -gt 4194304){throw 'Receipt byte bound'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($b,0,$b.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
function ObserveHeader([string]$path){
 Deadline;NoReparse $path;$before=Get-Item -LiteralPath $path -Force
 if($before.PSIsContainer){throw 'Archive file required'}
 $f=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 try{
  if($f.Length -ne $before.Length){throw 'Archive size changed before read'}
  $n=[int][Math]::Min([long]672,[long]$f.Length);$prefix=New-Object byte[] $n;$at=0
  while($at -lt $n){Deadline;$read=$f.Read($prefix,$at,$n-$at);Deadline;if($read -eq 0){throw 'Short archive prefix'};$at+=$read}
  $sha=[Security.Cryptography.SHA256]::Create();try{$digest=([BitConverter]::ToString($sha.ComputeHash($prefix))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()};Deadline
  $after=Get-Item -LiteralPath $path -Force;NoReparse $path;Deadline
  if($after.Length -ne $before.Length -or $after.LastWriteTimeUtc.Ticks -ne $before.LastWriteTimeUtc.Ticks -or $f.Length -ne $before.Length){throw 'Archive changed during prefix observation'}
  $headerHex=$null;$signature=$null;$fields=$null;$name=$null
  if($n -ge 32){
   $headerHex=([BitConverter]::ToString($prefix,0,32)).Replace('-','').ToLowerInvariant();$signature=[Text.Encoding]::ASCII.GetString($prefix,0,8)
   $fields=@{offset8=[BitConverter]::ToUInt32($prefix,8);offset12=[BitConverter]::ToUInt32($prefix,12);offset16=[BitConverter]::ToUInt32($prefix,16);offset20=[BitConverter]::ToUInt32($prefix,20);offset24=[BitConverter]::ToUInt32($prefix,24);offset28=[BitConverter]::ToUInt32($prefix,28)}
   if($n -ge 288){$end=32;while($end -lt 288 -and $prefix[$end] -ne 0){$end++};$name=[Text.Encoding]::GetEncoding(28591).GetString($prefix,32,$end-32)}
  }
  return [pscustomobject]@{archive=$path;fileBytes=[long]$after.Length;lastWriteUtc=$after.LastWriteTimeUtc.ToString('o');prefixBytes=$n;prefixSHA256=$digest;prefixHex=([BitConverter]::ToString($prefix)).Replace('-','').ToLowerInvariant();headerHex=$headerHex;signatureAscii=$signature;uint32Fields=$fields;firstEntryNameCandidate=$name;observedAtUtc=[DateTimeOffset]::UtcNow.ToString('o');wholeArchiveRead=$false;tableLayoutVerified=$false}
 }finally{$f.Dispose()}
}

Deadline;NoReparse $root;NoReparse $content
WriteNew ($root+'/headers.started.json') @{schemaVersion=1;operationId='df38050a087e40a3a1becef75f1d85d4';startedUtc=[DateTimeOffset]::UtcNow.ToString('o');extraction=$false;stockWritten=$false}
$queue=New-Object Collections.Queue;$queue.Enqueue($content);$rows=New-Object Collections.Generic.List[object];$errors=New-Object Collections.Generic.List[object]
$directories=0;$files=0;$archives=0;$readBytes=0L
while($queue.Count){
 Deadline;$folder=[string]$queue.Dequeue();NoReparse $folder;$directories++;if($directories -gt 4096){throw 'Directory bound'}
 foreach($i in Get-ChildItem -LiteralPath $folder -Force){
  Deadline;if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse content entry'}
  if($i.PSIsContainer){if($queue.Count+$directories -ge 4096){throw 'Queued directory bound'};$queue.Enqueue($i.FullName);continue}
  $files++;if($files -gt 32768){throw 'File enumeration bound'};if($i.Extension -ine '.bundle'){continue}
  $archives++;if($archives -gt 1024){throw 'Archive count bound'}
  # Charge the full admitted prefix even when the read/metadata check fails.
  $readBytes+=672;if($readBytes -gt 1048576){throw 'Aggregate prefix read bound'}
  $result=$null
  try{$row=ObserveHeader $i.FullName;$rows.Add($row);$result=@{ok=$true;row=$row}}
  catch{Deadline;$errorRow=[pscustomobject]@{archive=$i.FullName;reason=$_.Exception.Message};$errors.Add($errorRow);$result=@{ok=$false;failure=$errorRow}}
  WriteNew ($root+'/header-'+$archives.ToString('D4')+'.json') $result
 }
}
Deadline
$result=@{schemaVersion=1;kind='world_route_archive_header_diagnostic';operationId='df38050a087e40a3a1becef75f1d85d4';observedAtUtc=[DateTimeOffset]::UtcNow.ToString('o');gameContent=$content;directories=$directories;enumeratedFiles=$files;archives=$archives;chargedPrefixBytes=$readBytes;rows=@($rows.ToArray());failures=@($errors.ToArray());completeEnumeration=$true;allPrefixesObserved=($errors.Count -eq 0);maxPrefixBytesPerArchive=672;tableLayoutVerified=$false;extraction=$false;stockWritten=$false;wholeArchiveRead=$false}
WriteNew ($root+'/headers.json') $result
$result|ConvertTo-Json -Depth 8 -Compress

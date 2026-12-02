param([Parameter(Mandatory=$true)][ValidateSet('mist','left','right')][string]$Stage,[Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/world-route-native-parser-20261009-1f20ee2ddbd846f1a5c736301ff358f6'
$deadline=[DateTime]::Parse($NotAfterUtc).ToUniversalTime()
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Output readback cutoff expired'}}
function NoReparse([string]$p){$current=[IO.Path]::GetFullPath($p);while($current){if(Test-Path -LiteralPath $current){$v=Get-Item -LiteralPath $current;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse output rejected'}};$parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent}}
function OutputFiles([string]$path){$queue=New-Object System.Collections.Queue;$queue.Enqueue($path);$visited=0;$result=New-Object System.Collections.ArrayList;while($queue.Count){Deadline;$folder=[string]$queue.Dequeue();NoReparse $folder;$visited++;if($visited -gt 4096){throw 'Output directory bound'};foreach($item in Get-ChildItem -LiteralPath $folder -Force){Deadline;if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse output rejected'};if($item.PSIsContainer){if($queue.Count+$visited -ge 4096){throw 'Output queued-directory bound'};$queue.Enqueue($item.FullName)}else{[void]$result.Add($item);if($result.Count -gt 4096){throw 'Output file bound'}}}};return $result.ToArray()}
Deadline;NoReparse $root
$tool=Get-Content -LiteralPath ($root+'/logs/cook-worldtrail-'+$Stage+'-receipt.json') -Raw|ConvertFrom-Json
if($tool.Name -cne ('cook-worldtrail-'+$Stage) -or $tool.Status -cne 'exited' -or $tool.ExitCode -ne 0){throw 'Exact successful process receipt required'}
$out=$root+'/outputs/'+$Stage
if(-not (Test-Path -LiteralPath $out -PathType Container)){throw 'Expected output directory absent'}
$rows=New-Object System.Collections.ArrayList;$total=0L;$files=@(OutputFiles $out)
if($files.Count -lt 1 -or $files.Count -gt 4096){throw 'Output membership bound'}
foreach($file in $files){Deadline;NoReparse $file.FullName;$before=Get-Item -LiteralPath $file.FullName;$total+=$before.Length;if($before.Length -gt 268435456 -or $total -gt 536870912){throw 'Output byte bound'};$hash=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();Deadline;$after=Get-Item -LiteralPath $file.FullName;if($before.Length -ne $after.Length -or $before.LastWriteTimeUtc -ne $after.LastWriteTimeUtc){throw 'Output changed during readback'};$relative=$file.FullName.Substring([IO.Path]::GetFullPath($out).Length).TrimStart([char[]]'\/').Replace('\','/');[void]$rows.Add([pscustomobject]@{path=$relative;size=$after.Length;sha256=$hash})}
$last=@(OutputFiles $out|ForEach-Object {$_.FullName}|Sort-Object);$first=@($files|ForEach-Object {$_.FullName}|Sort-Object)
if([string]::Join("`n",$first) -cne [string]::Join("`n",$last)){throw 'Output membership changed'}
Deadline
$result=[pscustomobject]@{schemaVersion=1;kind='world_route_cook_output_readback';stage=$Stage;root=$root;toolExitCode=0;complete=$true;rows=@($rows);totalBytes=$total;createdUtc=[DateTime]::UtcNow.ToString('o');nativeClassParserVerified=$false;nativeRenderVerified=$false;replayAllowed=$false}
$path=$root+'/logs/cook-worldtrail-'+$Stage+'-output-readback.json';$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$bytes=[Text.Encoding]::UTF8.GetBytes(($result|ConvertTo-Json -Depth 8));$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline
$result|ConvertTo-Json -Depth 8

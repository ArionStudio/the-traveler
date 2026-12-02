param([Parameter(Mandatory=$true)][ValidateSet('left','right')][string]$Stage,[Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/footprint-resident-cook-28d1a0b015cd4fe097a2a6087529e15e';$content='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content/content0'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$cutoff=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
$deadline=[DateTime]::UtcNow.AddSeconds(180);if($cutoff -lt $deadline){$deadline=$cutoff}
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Texture cache extraction cutoff expired'}}
function NoReparse([string]$path){$at=[IO.Path]::GetFullPath($path);while($at){if(Test-Path -LiteralPath $at){$v=Get-Item -LiteralPath $at -Force;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($at);if($parent -eq $at){break};$at=$parent}}
function Hash([string]$path,[long]$max){Deadline;NoReparse $path;$v=Get-Item -LiteralPath $path -Force;if($v.PSIsContainer -or $v.Length -lt 1 -or $v.Length -gt $max){throw 'Bounded regular file required'};$length=$v.Length;$mtime=$v.LastWriteTimeUtc;$digest=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();$v=Get-Item -LiteralPath $path -Force;Deadline;if($v.Length -ne $length -or $v.LastWriteTimeUtc -ne $mtime){throw 'File changed during hash'};return $digest}
function NewJSON([string]$path,$value){Deadline;NoReparse $path;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));if($bytes.Length -gt 1048576){throw 'Receipt byte bound'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}

Deadline;NoReparse $root
$g0='C:/WitcherMod/verification/g0-isolated'
$tool=$g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'
if((Hash $tool 536870912) -cne '37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'){throw 'Pinned isolated native tool required'}
if((Hash ($root+'/run-tool.ps1') 65536) -cne 'd872d340e7783f35284553d059f9556012e718d1a34447221088ac016dfb31d8'){throw 'Pinned tool runner required'}
if((Hash ($root+'/resource-hashes.json') 65536) -cne '56caa204ccb7649ee7450f066217ba55a7e721ed4525ceb2e84af8b65af3ab7c'){throw 'Pinned resource rows required'}
$rows=@((Get-Content -LiteralPath ($root+'/resource-hashes.json') -Raw|ConvertFrom-Json))
if($rows.Count -ne 2){throw 'Exactly two resources required'}
foreach($r in $rows){if($r.path -cnotmatch '^environment/textures_tileable/decals/human/human_footprint_shoe_(left|right)_mud\.xbm$' -or $r.bytes -ne 45094 -or (Hash ($root+'/workspace/'+$r.path) 45094) -cne $r.sha256){throw 'Exact uncooked footprint source required'}}
$active=@(Get-Process wcc_lite -ErrorAction SilentlyContinue);Deadline;if($active.Count -ne 0){throw 'Existing WCC must be absent'}
$file='environment/textures_tileable/decals/human/human_footprint_shoe_'+$Stage+'_mud.xbm'
$output=$root+'/outputs/'+$Stage
NoReparse $output;if(Test-Path -LiteralPath $output){throw 'Fresh stage output required'}
foreach($p in @(($root+'/logs'),($root+'/outputs'),($root+'/tool-temp'))){NoReparse $p;[void][IO.Directory]::CreateDirectory($p)}
NewJSON ($root+'/started-'+$Stage+'.json') ([pscustomobject]@{schemaVersion=1;operationId='28d1a0b015cd4fe097a2a6087529e15e';stage=$Stage;kind='uncooked_footprint_native_parser_cook_trial';createdUtc=[DateTime]::UtcNow.ToString('o');originalWritten=$false;installedResourceWritten=$false;replayAllowed=$false})
[void][IO.Directory]::CreateDirectory($output);Deadline
$remaining=[Math]::Min(180000,[Math]::Floor(($deadline-[DateTime]::UtcNow).TotalMilliseconds));if($remaining -lt 1){throw 'No remaining tool budget'}
$toolArguments='cook -platform=pc -file='+$file+' -outdir='+$output+'/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/'
& ($root+'/run-tool.ps1') -Name ('cook-resident-footprint-'+$Stage) -TimeoutMs ([int]$remaining) -Arguments $toolArguments
Deadline
foreach($r in $rows){if((Hash ($root+'/workspace/'+$r.path) 45094) -cne $r.sha256){throw 'Tool changed pinned source'}}
if((Hash $tool 536870912) -cne '37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d' -or (Hash ($root+'/run-tool.ps1') 65536) -cne 'd872d340e7783f35284553d059f9556012e718d1a34447221088ac016dfb31d8'){throw 'Tool provenance changed'}
function Inventory([string]$base){
 $queue=[Collections.Generic.Queue[string]]::new();$queue.Enqueue($base);$result=[Collections.Generic.List[object]]::new();$visited=0;$entries=0;$total=[long]0
 while($queue.Count -gt 0){Deadline;$dir=$queue.Dequeue();NoReparse $dir;if(++$visited -gt 64){throw 'Output directory bound'}
  $it=[IO.Directory]::EnumerateFileSystemEntries($dir).GetEnumerator()
  try{while($true){Deadline;$more=$it.MoveNext();Deadline;if(!$more){break};if(++$entries -gt 128){throw 'Output entry bound'};$p=[string]$it.Current;NoReparse $p;$v=Get-Item -LiteralPath $p -Force;Deadline
   if($v.PSIsContainer){if($visited+$queue.Count -ge 64){throw 'Queued output directory bound'};$queue.Enqueue($p)}else{if($v.Length -gt 8388608 -or $v.Length -lt 1 -or $total -gt 33554432-$v.Length){throw 'Output readback byte bound'};$total+=$v.Length;$digest=Hash $p 8388608;$v=Get-Item -LiteralPath $p -Force;Deadline;$relative=$p.Substring($base.Length).TrimStart([char[]]'\/').Replace('\','/');$result.Add([pscustomobject]@{path=$relative;bytes=$v.Length;sha256=$digest;modifiedUtc=$v.LastWriteTimeUtc.ToString('o')})}
  }}finally{$it.Dispose()}
 }
 return ,@($result.ToArray()|Sort-Object path)
}
$first=Inventory $output;$second=Inventory $output
if(($first|ConvertTo-Json -Depth 8 -Compress) -cne ($second|ConvertTo-Json -Depth 8 -Compress)){throw 'Cook output changed during readback'}
if($first.Count -eq 0){throw 'No native cook output; inspect tool logs'}
foreach($r in $rows){if((Hash ($root+'/workspace/'+$r.path) 45094) -cne $r.sha256){throw 'Source changed before publication'}}
$result=[pscustomobject]@{schemaVersion=1;operationId='28d1a0b015cd4fe097a2a6087529e15e';stage=$Stage;kind='footprint_native_cook_output_observation';rows=$first;sourcePath=$file;createdUtc=[DateTime]::UtcNow.ToString('o');toolExitZeroObserved=$true;outputReadbackVerified=$true;originalWritten=$false;installedResourceWritten=$false;nativeParserAcceptanceVerified=$false;nativeCookAcceptanceVerified=$false;nativeRenderVerified=$false;logsAndResourceValidationRequired=$true;replayAllowed=$false}
NewJSON ($root+'/output-'+$Stage+'.json') $result;$result|ConvertTo-Json -Depth 8

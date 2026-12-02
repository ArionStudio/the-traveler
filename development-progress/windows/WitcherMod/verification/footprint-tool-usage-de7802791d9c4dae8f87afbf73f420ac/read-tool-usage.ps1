param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/footprint-tool-usage-de7802791d9c4dae8f87afbf73f420ac';$tool='C:/WitcherMod/verification/g0-isolated/toolkit/bin/x64_RedKit/wcc_lite.exe'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$deadline=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
$deadline=[DateTime]::new([Math]::Min($deadline.Ticks,[DateTime]::UtcNow.AddSeconds(180).Ticks),[DateTimeKind]::Utc)
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Tool usage cutoff expired'}}
function NoReparse([string]$path){$current=[IO.Path]::GetFullPath($path);while($current){if(Test-Path -LiteralPath $current){$v=Get-Item -LiteralPath $current;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent}}
function NewJSON([string]$path,$value){Deadline;NoReparse $path;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));if($bytes.Length -gt 2097152){throw 'Bounded own receipt required'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
Deadline;NoReparse $root;NoReparse $tool
$source=$root+'/ToolUsageReader.cs';NoReparse $source;$v=Get-Item -LiteralPath $source
if($v.PSIsContainer -or $v.Length -ne 5842 -or (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -cne 'e4664dd2298ae40b691bbbee947620c549e81e4343fd46d6bddae9d758497bd1'){throw 'Pinned bounded reader source required'}
Deadline
NewJSON ($root+'/tool-usage.started.json') ([pscustomobject]@{schemaVersion=1;operationId='de7802791d9c4dae8f87afbf73f420ac';sourceToken='footprint_tool_usage_v1';nativeToolExecuted=$false;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')})
Add-Type -LiteralPath $source
Deadline
$result=[TravelerToolUsageReader]::Scan($tool,'37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d',$deadline.Ticks)
Deadline;NoReparse $tool;NoReparse $source
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -cne 'e4664dd2298ae40b691bbbee947620c549e81e4343fd46d6bddae9d758497bd1'){throw 'Reader source changed'}
Deadline
$result['schemaVersion']=1;$result['operationId']='de7802791d9c4dae8f87afbf73f420ac';$result['sourceToken']='footprint_tool_usage_v1';$result['toolPath']=$tool;$result['readerSHA256']='e4664dd2298ae40b691bbbee947620c549e81e4343fd46d6bddae9d758497bd1';$result['nativeToolExecuted']=$false;$result['nativeResourceParserVerified']=$false;$result['uncookFlagsApproved']=$false;$result['nativeCookVerified']=$false;$result['nativeRenderVerified']=$false;$result['replayAllowed']=$false;$result['createdUtc']=[DateTime]::UtcNow.ToString('o')
NewJSON ($root+'/tool-usage.receipt.json') $result
$result|ConvertTo-Json -Depth 12

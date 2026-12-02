param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/footprint-uncook-discovery-15925bab273e482eb93926636e7ec2e2';$g0='C:/WitcherMod/verification/g0-isolated'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$deadline=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Uncook help cutoff expired'}}
function NoReparse([string]$path){$current=[IO.Path]::GetFullPath($path);while($current){if(Test-Path -LiteralPath $current){$v=Get-Item -LiteralPath $current;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent}}
function Regular([string]$path){NoReparse $path;$v=Get-Item -LiteralPath $path;if($v.PSIsContainer -or $v.Length -lt 1){throw 'Nonempty regular file required'};return $v}
function Hash([string]$path,[long]$max){Deadline;$v=Regular $path;if($v.Length -gt $max){throw 'Read byte bound exceeded'};$before=$v.Length;$mtime=$v.LastWriteTimeUtc;$h=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();$after=Regular $path;Deadline;if($after.Length -ne $before -or $after.LastWriteTimeUtc -ne $mtime){throw 'Source changed during hash'};return $h}
function NewJSON([string]$path,$value){Deadline;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 10));$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
Deadline;NoReparse $root;NoReparse $g0
if((Hash ($root+'/run-tool.ps1') 65536) -cne 'd453a5c6ad5a65471146151b6c5f16e1f5d483b7edaa55b7872e429eb62408d2'){throw 'Exact tool helper hash required'}
if((Hash ($root+'/input-hashes.json') 4096) -cne 'dd6b626b9158a40ff24ea08c243d10e4668d6bbe986f5a2ab4e2a727608352c6'){throw 'Exact input manifest hash required'}
$rows=Get-Content -LiteralPath ($root+'/input-hashes.json') -Raw|ConvertFrom-Json
if(@($rows).Count -ne 2){throw 'Exact two input rows required'}
foreach($row in @($rows)){if((Hash ($root+'/unbundled/'+$row.path) 4096) -cne $row.sha256 -or (Regular ($root+'/unbundled/'+$row.path)).Length -ne $row.bytes){throw 'Exact footprint input bytes required'};Deadline}
$tool=$g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe';$toolSHA=Hash $tool 536870912
if(@(Get-Process wcc_lite -ErrorAction SilentlyContinue).Count -ne 0){throw 'Existing WCC blocks help discovery'}
Deadline
foreach($folder in @('logs','help-output','workspace','tool-temp')){NoReparse ($root+'/'+$folder);if(Test-Path -LiteralPath ($root+'/'+$folder)){throw 'Fresh help folders required'};[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
NewJSON ($root+'/logs/help-started.json') ([pscustomobject]@{schemaVersion=1;operationId='15925bab273e482eb93926636e7ec2e2';kind='uncook_help';createdUtc=[DateTime]::UtcNow.ToString('o');replayAllowed=$false;inputFiles=2;uncookRequested=$false})
$errorText=$null;$status='unknown';$exit=$null
try{
 Deadline
 $remaining=[Math]::Min(180000,[Math]::Floor(($deadline-[DateTime]::UtcNow).TotalMilliseconds))
 if($remaining -lt 1){throw 'No remaining help budget'}
 & ($root+'/run-tool.ps1') -Name 'uncook-help' -TimeoutMs ([int]$remaining) -Arguments ('uncook -help -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')
 $status='tool_returned'
}catch{$errorText=$_.Exception.Message}
Deadline
$receiptPath=$root+'/logs/uncook-help-receipt.json';$stdout=$root+'/logs/uncook-help-stdout.txt';$stderr=$root+'/logs/uncook-help-stderr.txt'
$receiptSHA=Hash $receiptPath 65536;$native=Get-Content -LiteralPath $receiptPath -Raw|ConvertFrom-Json
if($native.Name -cne 'uncook-help' -or $native.Executable -cne ($g0.Replace('/','\')+'\toolkit\bin\x64_RedKit\wcc_lite.exe') -or $native.GameLaunchRequested -ne $false){throw 'Exact help process receipt required'}
$stdoutSHA=Hash $stdout 8388608
# Empty stderr is allowed; hash directly after regular-file/byte bound inspection.
NoReparse $stderr;$err=Get-Item -LiteralPath $stderr;if($err.PSIsContainer -or $err.Length -gt 8388608){throw 'Bounded stderr required'};$stderrBytes=$err.Length;$stderrMtime=$err.LastWriteTimeUtc;$stderrSHA=(Get-FileHash -LiteralPath $stderr -Algorithm SHA256).Hash.ToLowerInvariant();$lastErr=Get-Item -LiteralPath $stderr;Deadline;if($lastErr.Length -ne $stderrBytes -or $lastErr.LastWriteTimeUtc -ne $stderrMtime){throw 'Stderr changed during readback'}
if((Hash $tool 536870912) -cne $toolSHA){throw 'Tool changed during help'}
foreach($row in @($rows)){if((Hash ($root+'/unbundled/'+$row.path) 4096) -cne $row.sha256){throw 'Help changed raw footprint input'}}
Deadline
$result=[pscustomobject]@{schemaVersion=1;kind='uncook_help_discovery';operationId='15925bab273e482eb93926636e7ec2e2';root=$root;toolSHA256=$toolSHA;receiptSHA256=$receiptSHA;stdoutSHA256=$stdoutSHA;stderrSHA256=$stderrSHA;status=$native.Status;exitCode=$native.ExitCode;wrapperError=$errorText;helpTextReviewRequired=$true;uncookFlagsApproved=$false;uncookExecuted=$false;nativeResourceParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')}
NewJSON ($root+'/logs/help-discovery.json') $result
$result|ConvertTo-Json -Depth 10

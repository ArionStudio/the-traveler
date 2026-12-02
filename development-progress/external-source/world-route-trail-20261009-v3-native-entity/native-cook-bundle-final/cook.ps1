param([Parameter(Mandatory=$true)][ValidateSet('mist','left','right')][string]$Stage,[Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/world-route-native-parser-20261009-0521f4a5f3874faa8707002b46544914'
$g0='C:/WitcherMod/verification/g0-isolated'
$deadline=[DateTime]::Parse($NotAfterUtc).ToUniversalTime()
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Cook trial cutoff expired'}}
function NoReparse([string]$p){$current=[IO.Path]::GetFullPath($p);while($current){if(Test-Path -LiteralPath $current){$v=Get-Item -LiteralPath $current;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent}}
function Regular([string]$p){NoReparse $p;$v=Get-Item -LiteralPath $p;if($v.PSIsContainer -or ($v.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Expected regular resource'};return $v}
Deadline;NoReparse $root;NoReparse $g0
foreach($folder in @('logs','outputs','tool-temp')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
$hashes=Get-Content -LiteralPath ($root+'/resource-hashes.json') -Raw|ConvertFrom-Json
$expected=@($hashes.PSObject.Properties)
if($expected.Count -ne 3){throw 'Expected exactly three generated resources'}
$actual=@(Get-ChildItem -LiteralPath ($root+'/workspace') -File -Recurse|Where-Object {$_.Extension -in @('.w2ent','.w2p')})
if($actual.Count -ne 3){throw 'Generated resource membership mismatch'}
foreach($row in $expected){$p=$root+'/workspace/'+$row.Name;[void](Regular $p);$sha=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant();if($sha -ne $row.Value){throw 'Generated resource hash mismatch'};Deadline}
if($Stage -eq 'mist'){$file='fx/the_traveler/world_route/traveler_route_mist.w2p'}else{$file='gameplay/the_traveler/world_route/traveler_route_'+$Stage+'.w2ent'}
# Parent separately prepares exact native dependencies in this own workspace,
# or supplies them through the existing READ-ONLY g0 depot. Do not suppress
# missing-dependency/parser errors, infer cook success, or overwrite originals.
$dep=Get-Content -LiteralPath ($root+'/dependency-receipt.json') -Raw|ConvertFrom-Json
if($dep.complete -ne $true -or $dep.kind -ne 'world_route_dependency_preparation' -or $dep.root -ne $root){throw 'Exact completed dependency receipt required'}
foreach($row in @($dep.rows)){[void](Regular ($root+'/workspace/'+$row.path));$sha=(Get-FileHash -LiteralPath ($root+'/workspace/'+$row.path) -Algorithm SHA256).Hash.ToLowerInvariant();if($sha -ne $row.sha256){throw 'Prepared dependency changed'};Deadline}
$toolArguments='cook -platform=pc -file='+$file+' -outdir='+$root+'/outputs/'+$Stage+'/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/'
Deadline
$ms=[Math]::Min(180000,[Math]::Floor(($deadline-[DateTime]::UtcNow).TotalMilliseconds))
if($ms -lt 1){throw 'No remaining cook budget'}
& ($root+'/run-tool.ps1') -Name ('cook-worldtrail-'+$Stage) -TimeoutMs ([int]$ms) -Arguments $toolArguments
Deadline
foreach($row in $expected){$sha=(Get-FileHash -LiteralPath ($root+'/workspace/'+$row.Name) -Algorithm SHA256).Hash.ToLowerInvariant();if($sha -ne $row.Value){throw 'Parser/cook changed source resource'};Deadline}
# A zero process exit is only tool status. Parent must inspect stdout/errors,
# exact cooked output membership/hash, dependencies, and source readback.

& ($root+'/capture-output.ps1') -Stage $Stage -NotAfterUtc $NotAfterUtc
Deadline

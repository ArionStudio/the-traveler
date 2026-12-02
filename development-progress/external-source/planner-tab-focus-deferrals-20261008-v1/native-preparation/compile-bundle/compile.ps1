param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$cutoff=[DateTimeOffset]::Parse($NotAfterUtc)
if($cutoff.Offset -ne [TimeSpan]::Zero -or [DateTimeOffset]::UtcNow.AddSeconds(60) -ge $cutoff){throw 'Explicit UTC compile cutoff reached'}
$root='C:/WitcherMod/verification/checkpoint-integration-20261008-v25-tab-focus-deferrals-2912ab4cb6234f20822e25552bf99f57'
$g0='C:/WitcherMod/verification/g0-isolated'
foreach($folder in @('logs','outputs/v25','workspace','tool-temp')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
$expected=Get-Content -LiteralPath ($root+'/native-staged-source-hashes.json') -Raw | ConvertFrom-Json
$actual=@(Get-ChildItem -LiteralPath ($root+'/source') -File)
if($actual.Count -ne 26){throw 'Unexpected patch source membership'}
foreach($file in $actual){$sha=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();if($expected.($file.Name) -ne $sha){throw 'Patch source hash mismatch'}}
if(-not (Test-Path -LiteralPath ($g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'))){throw 'Isolated WCC unavailable'}
if(-not (Test-Path -LiteralPath ($g0+'/depot/scripts'))){throw 'Isolated baseline unavailable'}
if([DateTimeOffset]::UtcNow.AddSeconds(60) -ge $cutoff){throw 'Compile cutoff too near; inspect preparation without replay'}
& ($root+'/run-tool.ps1') -Name 'compile-checkpoint-integration-v25-tab-focus-deferrals-2912ab4c' -TimeoutMs 60000 -Arguments ('compilescripts '+$g0+'/depot/scripts -patch='+$root+'/source -out='+$root+'/outputs/v25/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')

$ErrorActionPreference='Stop'
$root='C:/WitcherMod/verification/checkpoint-integration-20261008-v21-deferred-checkpoint-32655628a33140bcb5689234ba47ad7d'
$g0='C:/WitcherMod/verification/g0-isolated'
foreach($folder in @('logs','outputs/v21','workspace','tool-temp')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
$expected=Get-Content -LiteralPath ($root+'/native-staged-source-hashes.json') -Raw | ConvertFrom-Json
$actual=@(Get-ChildItem -LiteralPath ($root+'/source') -File)
if($actual.Count -ne 25){throw 'Unexpected patch source membership'}
foreach($file in $actual){$sha=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();if($expected.($file.Name) -ne $sha){throw 'Patch source hash mismatch'}}
if(-not (Test-Path -LiteralPath ($g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'))){throw 'Isolated WCC unavailable'}
if(-not (Test-Path -LiteralPath ($g0+'/depot/scripts'))){throw 'Isolated baseline unavailable'}
& ($root+'/run-tool.ps1') -Name 'compile-checkpoint-integration-v21-deferred-checkpoint' -TimeoutMs 60000 -Arguments ('compilescripts '+$g0+'/depot/scripts -patch='+$root+'/source -out='+$root+'/outputs/v21/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')

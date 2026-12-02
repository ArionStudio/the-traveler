$ErrorActionPreference='Stop'
$root='C:/WitcherMod/verification/combined54-native-staging-20261009-v4'
$g0='C:/WitcherMod/verification/g0-isolated'
if(@(Get-Process wcc_lite -ErrorAction SilentlyContinue).Count -ne 0){throw 'WCC active'}
if((Get-FileHash -LiteralPath ($root+'/run-tool.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '2f6b25177e9b720efa1ee51b14b600cc07a01ec6c1ff6b64a8a851b29693e7be'){throw 'Tool runner hash mismatch'}
if((Get-FileHash -LiteralPath ($root+'/native-staged-source-hashes.json') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '6f6ed838d3c9567efc53e7a39bbe8c2388cc3f1752b05f09a3d964138b7fefe8'){throw 'Source manifest hash mismatch'}
foreach($folder in @('logs','outputs/v1','workspace','tool-temp')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
$expected=Get-Content -LiteralPath ($root+'/native-staged-source-hashes.json') -Raw | ConvertFrom-Json
if(@($expected.PSObject.Properties).Count -ne 54){throw 'Unexpected expected source membership'}
$actual=@(Get-ChildItem -LiteralPath ($root+'/source') -File)
if($actual.Count -ne 54){throw 'Unexpected patch source membership'}
foreach($file in $actual){$sha=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();if($expected.($file.Name) -ne $sha){throw 'Patch source hash mismatch'}}
if(-not (Test-Path -LiteralPath ($g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'))){throw 'Isolated WCC unavailable'}
if(-not (Test-Path -LiteralPath ($g0+'/depot/scripts'))){throw 'Isolated baseline unavailable'}
& ($root+'/run-tool.ps1') -Name 'compile-journey-ground-window' -TimeoutMs 180000 -Arguments ('compilescripts '+$g0+'/depot/scripts -patch='+$root+'/source -out='+$root+'/outputs/v1/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')

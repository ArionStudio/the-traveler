$ErrorActionPreference='Stop'
$root='C:/WitcherMod/verification/native-storage-codec59-20261009-7893af52142a46aeaf6bec3dc82e6107'
$g0='C:/WitcherMod/verification/g0-isolated'
if(@(Get-Process wcc_lite -ErrorAction SilentlyContinue).Count -ne 0){throw 'WCC active'}
if((Get-FileHash -LiteralPath ($root+'/run-tool.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'ce7c8720ed535b0175b2e594565e1b61f922cd336c6cec95aa87328c2c712c3b'){throw 'Tool runner hash mismatch'}
if((Get-FileHash -LiteralPath ($root+'/native-staged-source-hashes.json') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '744122a23864176926065d0211e972c9172888477b4d6eff59ef2d7d6a3cd60a'){throw 'Source manifest hash mismatch'}
foreach($folder in @('logs','outputs/v1','workspace','tool-temp')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
$expected=Get-Content -LiteralPath ($root+'/native-staged-source-hashes.json') -Raw | ConvertFrom-Json
if(@($expected.PSObject.Properties).Count -ne 59){throw 'Unexpected expected source membership'}
$actual=@(Get-ChildItem -LiteralPath ($root+'/source') -File)
if($actual.Count -ne 59){throw 'Unexpected patch source membership'}
foreach($file in $actual){$sha=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();if($expected.($file.Name) -ne $sha){throw 'Patch source hash mismatch'}}
if(-not (Test-Path -LiteralPath ($g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'))){throw 'Isolated WCC unavailable'}
if(-not (Test-Path -LiteralPath ($g0+'/depot/scripts'))){throw 'Isolated baseline unavailable'}
& ($root+'/run-tool.ps1') -Name 'compile-storage-codec59' -TimeoutMs 180000 -Arguments ('compilescripts '+$g0+'/depot/scripts -patch='+$root+'/source -out='+$root+'/outputs/v1/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')

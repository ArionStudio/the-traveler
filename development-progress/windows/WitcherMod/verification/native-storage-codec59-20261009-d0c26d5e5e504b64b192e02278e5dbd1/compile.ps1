$ErrorActionPreference='Stop'
$root='C:/WitcherMod/verification/native-storage-codec59-20261009-d0c26d5e5e504b64b192e02278e5dbd1'
$g0='C:/WitcherMod/verification/g0-isolated'
if(@(Get-Process wcc_lite -ErrorAction SilentlyContinue).Count -ne 0){throw 'WCC active'}
if((Get-FileHash -LiteralPath ($root+'/run-tool.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '4c20010a3feb4a9ce7ce56e6bbf84f1e1d13940b65a5412cd643d137afa0b6d6'){throw 'Tool runner hash mismatch'}
if((Get-FileHash -LiteralPath ($root+'/native-staged-source-hashes.json') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '3ce64e4741dad91383268beb51cc4242e9be97354c9625b3fbb1e936b4cea584'){throw 'Source manifest hash mismatch'}
foreach($folder in @('logs','outputs/v1','workspace','tool-temp')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
$expected=Get-Content -LiteralPath ($root+'/native-staged-source-hashes.json') -Raw | ConvertFrom-Json
if(@($expected.PSObject.Properties).Count -ne 59){throw 'Unexpected expected source membership'}
$actual=@(Get-ChildItem -LiteralPath ($root+'/source') -File)
if($actual.Count -ne 59){throw 'Unexpected patch source membership'}
foreach($file in $actual){$sha=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();if($expected.($file.Name) -ne $sha){throw 'Patch source hash mismatch'}}
if(-not (Test-Path -LiteralPath ($g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'))){throw 'Isolated WCC unavailable'}
if(-not (Test-Path -LiteralPath ($g0+'/depot/scripts'))){throw 'Isolated baseline unavailable'}
& ($root+'/run-tool.ps1') -Name 'compile-storage-codec59' -TimeoutMs 180000 -Arguments ('compilescripts '+$g0+'/depot/scripts -patch='+$root+'/source -out='+$root+'/outputs/v1/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')

$ErrorActionPreference='Stop'
$root='C:/WitcherMod/verification/combined64-20261010-1b5d5f1580b046b1920ee692e544b41f'
$g0='C:/WitcherMod/verification/g0-isolated'
if(@(Get-Process wcc_lite -ErrorAction SilentlyContinue).Count -ne 0){throw 'WCC active'}
if((Get-FileHash -LiteralPath ($root+'/run-tool.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '62d38a2dc85e447bb896b601e2ba3030eec5207c22fe92a90d077d6bc0afd6d0'){throw 'Tool runner hash mismatch'}
if((Get-FileHash -LiteralPath ($root+'/native-staged-source-hashes.json') -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'a374db5950e14bd6d9fda24f49f9fe6802c01ab94f7aa8460983021b9ddf8500'){throw 'Source manifest hash mismatch'}
foreach($folder in @('logs','outputs/v1','workspace','tool-temp')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
$expected=Get-Content -LiteralPath ($root+'/native-staged-source-hashes.json') -Raw | ConvertFrom-Json
if(@($expected.PSObject.Properties).Count -ne 64){throw 'Unexpected expected source membership'}
$actual=@(Get-ChildItem -LiteralPath ($root+'/source') -File)
if($actual.Count -ne 64){throw 'Unexpected patch source membership'}
foreach($file in $actual){$sha=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();if($expected.($file.Name) -ne $sha){throw 'Patch source hash mismatch'}}
if(-not (Test-Path -LiteralPath ($g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'))){throw 'Isolated WCC unavailable'}
if(-not (Test-Path -LiteralPath ($g0+'/depot/scripts'))){throw 'Isolated baseline unavailable'}
& ($root+'/run-tool.ps1') -Name 'compile-combined64' -TimeoutMs 180000 -Arguments ('compilescripts '+$g0+'/depot/scripts -patch='+$root+'/source -out='+$root+'/outputs/v1/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')

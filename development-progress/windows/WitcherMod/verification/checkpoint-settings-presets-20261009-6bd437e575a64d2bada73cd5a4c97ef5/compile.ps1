$ErrorActionPreference='Stop'
$root='C:/WitcherMod/verification/checkpoint-settings-presets-20261009-6bd437e575a64d2bada73cd5a4c97ef5'
$g0='C:/WitcherMod/verification/g0-isolated'
if(@(Get-Process wcc_lite -ErrorAction SilentlyContinue).Count -ne 0){throw 'WCC active'}
if((Get-FileHash -LiteralPath ($root+'/run-tool.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '1bf9956337d6622580fa6ee2cbd44d36d962718a21b6c43a9e98b288c11331c5'){throw 'Tool runner hash mismatch'}
if((Get-FileHash -LiteralPath ($root+'/native-staged-source-hashes.json') -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'ff76d19cb6309d50de0197523612bdd6d3bd5ca38203e5bf4e8c2f1e703e5edd'){throw 'Source manifest hash mismatch'}
foreach($folder in @('logs','outputs/v1','workspace','tool-temp')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
$expected=Get-Content -LiteralPath ($root+'/native-staged-source-hashes.json') -Raw | ConvertFrom-Json
if(@($expected.PSObject.Properties).Count -ne 51){throw 'Unexpected expected source membership'}
$actual=@(Get-ChildItem -LiteralPath ($root+'/source') -File)
if($actual.Count -ne 51){throw 'Unexpected patch source membership'}
foreach($file in $actual){$sha=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();if($expected.($file.Name) -ne $sha){throw 'Patch source hash mismatch'}}
if(-not (Test-Path -LiteralPath ($g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'))){throw 'Isolated WCC unavailable'}
if(-not (Test-Path -LiteralPath ($g0+'/depot/scripts'))){throw 'Isolated baseline unavailable'}
& ($root+'/run-tool.ps1') -Name 'compile-checkpoint-settings-presets' -TimeoutMs 180000 -Arguments ('compilescripts '+$g0+'/depot/scripts -patch='+$root+'/source -out='+$root+'/outputs/v1/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')

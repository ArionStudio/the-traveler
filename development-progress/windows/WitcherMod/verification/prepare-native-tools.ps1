$ErrorActionPreference='Stop'
$old='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
$new='C:\WitcherMod\verification\g0-isolated'
if((Test-Path -LiteralPath $old) -and !(Test-Path -LiteralPath $new)){
 $src=Join-Path $old 'toolkit\bin\x64_RedKit\wcc_lite.exe'
 if((Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant() -ne '37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'){throw 'Unexpected old tool hash; relocation skipped'}
 Move-Item -LiteralPath $old -Destination $new
}
if(!(Test-Path -LiteralPath ($new+'\toolkit\bin\x64_RedKit\wcc_lite.exe'))){throw 'Relocated toolkit absent'}
$run='C:\WitcherMod\verification\native-map-slice-v1'
foreach($part in @('source','logs','outputs','workspace','tool-temp','package','patch')){New-Item -ItemType Directory -Force -Path ($run+'\'+$part)|Out-Null}
[pscustomobject]@{Root=$run;Toolkit=$new;OldIsolatedRootExists=(Test-Path -LiteralPath $old);ToolSHA256=(Get-FileHash ($new+'\toolkit\bin\x64_RedKit\wcc_lite.exe')).Hash;ProfileRootEntries=@(Get-ChildItem -LiteralPath 'C:\Users\user\Documents\WitcherPlanner-Verification' -Force|Select-Object Name,Length,LastWriteTimeUtc)}|ConvertTo-Json -Depth 4|Set-Content -LiteralPath ($run+'\logs\relocation.json')
Write-Output 'Previous isolated toolkit relocated under C:\WitcherMod\verification. Depot generation untouched.'

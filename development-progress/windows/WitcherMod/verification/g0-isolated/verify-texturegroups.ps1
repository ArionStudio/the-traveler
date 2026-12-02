$ErrorActionPreference='Stop'
$r='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
$path="$r\toolkit\r4data\engine\textures\texturegroups.xml"
$hold="$r\fixtures\texturegroups-control.xml"
$sha=(Get-FileHash $path).Hash
if(Test-Path $hold){throw 'Already has ablation backup'}
Move-Item -LiteralPath $path -Destination $hold
try {
 & "$r\run-owned-tool.ps1" -Name 'ui-texturegroups-absent-negative' -Arguments "swfimport -fromAbsPath=$r/ui-source/original-control/ -toDepotPath=verification/texturegroups_negative/ -agreetoterms -noasserts -noerrors -noninteractivecrash -uncookDir $r/depot/ -workspaceDir $r/workspace/"
 Copy-Item "$r\toolkit\bin\wcc.log" "$r\logs\ui-texturegroups-absent-negative-wcc.log" -Force
} finally {
 Move-Item -LiteralPath $hold -Destination $path
 if((Get-FileHash $path).Hash -ne $sha){throw 'Restored configuration hash differs'}
 [pscustomobject]@{Path=$path;Restored=$true;SHA256=$sha.ToLower()} | ConvertTo-Json | Set-Content "$r\logs\texturegroups-restoration.json"
}
& "$r\run-owned-tool.ps1" -Name 'ui-full-mapmenu-texturegroups-restored' -Arguments "swfimport -fromAbsPath=$r/ui-source/full-mapmenu/ -toDepotPath=verification/full_mapmenu_verified/ -agreetoterms -noasserts -noerrors -noninteractivecrash -uncookDir $r/depot/ -workspaceDir $r/workspace/"
Copy-Item "$r\toolkit\bin\wcc.log" "$r\logs\ui-full-mapmenu-texturegroups-restored-wcc.log" -Force

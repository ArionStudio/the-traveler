$ErrorActionPreference='Stop'
$r='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
Copy-Item "$r\toolkit\bin\wcc.log" "$r\logs\ui-generic-full-mapmenu-strict-corrected-wcc.log" -Force
$src="$r\outputs\ui-generic-corrected\panel_worldmap.redswf"
if(!(Test-Path $src) -or (Get-Item $src).Length -lt 1000000){throw 'Missing full map import output'}
$dir="$r\toolkit\r4data\verification\modified_map"
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item $src "$dir\panel_worldmap.redswf"
& "$r\run-owned-tool.ps1" -Name 'cook-modified-map-strict' -Arguments "cook -platform=pc -file=verification/modified_map/panel_worldmap.redswf -outdir=$r/outputs/cook-modified-map/ -agreetoterms -noninteractivecrash -uncookDir $r/depot/ -workspaceDir $r/workspace/"
Copy-Item "$r\toolkit\bin\wcc.log" "$r\logs\cook-modified-map-strict-wcc.log" -Force
$rec=ConvertFrom-Json (Get-Content "$r\logs\cook-modified-map-strict-receipt.json" -Raw)
if($rec.ExitCode -ne 0){throw 'Cook failed'}
$stage="$r\modified-map-staging"
New-Item -ItemType Directory -Force "$stage\verification\modified_map" | Out-Null
Copy-Item "$r\outputs\cook-modified-map\verification\modified_map\panel_worldmap.redswf" "$stage\verification\modified_map\panel_worldmap.redswf"
& "$r\run-owned-tool.ps1" -Name 'pack-modified-map-strict' -Arguments "pack -dir=$stage/ -outdir=$r/outputs/packed-modified-map/ -agreetoterms -noninteractivecrash -uncookDir $r/depot/ -workspaceDir $r/workspace/"
Copy-Item "$r\toolkit\bin\wcc.log" "$r\logs\pack-modified-map-strict-wcc.log" -Force
$rec=ConvertFrom-Json (Get-Content "$r\logs\pack-modified-map-strict-receipt.json" -Raw)
if($rec.ExitCode -ne 0){throw 'Pack failed'}
& "$r\run-owned-tool.ps1" -Name 'unbundle-modified-map-strict' -Arguments "unbundle -dir=$r/outputs/packed-modified-map/ -outdir=$r/outputs/roundtrip-modified-map/ -agreetoterms -noninteractivecrash -uncookDir $r/depot/ -workspaceDir $r/workspace/"
Copy-Item "$r\toolkit\bin\wcc.log" "$r\logs\unbundle-modified-map-strict-wcc.log" -Force
$rec=ConvertFrom-Json (Get-Content "$r\logs\unbundle-modified-map-strict-receipt.json" -Raw)
if($rec.ExitCode -ne 0){throw 'Unbundle failed'}
$a=Get-FileHash "$stage\verification\modified_map\panel_worldmap.redswf"
$b=Get-FileHash "$r\outputs\roundtrip-modified-map\verification\modified_map\panel_worldmap.redswf"
if($a.Hash -ne $b.Hash){throw 'Modified map roundtrip differs'}
[pscustomobject]@{Files=1;Source='Modified full MapMenu import';CookedSHA256=$a.Hash.ToLower();UnpackedSHA256=$b.Hash.ToLower();Matches=$true;AllCommandsSuppressionFlags=$false;GameLaunchRequested=$false} | ConvertTo-Json | Set-Content "$r\logs\modified-map-build-review.json"

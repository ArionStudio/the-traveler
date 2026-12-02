$ErrorActionPreference='Stop'
$r='C:\WitcherMod\verification\native-map-slice-v1'
$k='C:\WitcherMod\verification\g0-isolated\toolkit'
$d='C:\WitcherMod\verification\g0-isolated\depot'
$global="-agreetoterms -noninteractivecrash -uncookDir $d/ -workspaceDir $r/workspace/"
# Compile an isolated full script depot so source metadata resolves correctly.
# This output verifies script compatibility; never package the vanilla scripts.
$scriptDepot=$r+'\outputs\combined-script-depot'
if(!(Test-Path -LiteralPath ($scriptDepot+'\scripts'))){
    New-Item -ItemType Directory -Force -Path $scriptDepot|Out-Null
    Copy-Item -LiteralPath ($d+'\scripts') -Destination ($scriptDepot+'\scripts') -Recurse
}
$localScripts=$scriptDepot+'\scripts\local\witcherplanner'
New-Item -ItemType Directory -Force -Path $localScripts|Out-Null
Copy-Item -LiteralPath ($r+'\source\planner_map_focus.ws') -Destination ($localScripts+'\planner_map_focus.ws')
& ($r+'\run-tool.ps1') -Name 'compile-combined-matching-depot-v11' -Arguments "compilescripts $scriptDepot/scripts -out=$r/outputs/combined-script-compile-v11/ -agreetoterms -noninteractivecrash -uncookDir $scriptDepot/ -workspaceDir $r/workspace/"
& ($r+'\run-tool.ps1') -Name 'import-native-map' -Arguments "import -depot=local -file=$r/source/panel_worldmap.swf -out=$r/outputs/panel_worldmap.redswf $global"
if(!(Test-Path -LiteralPath ($r+'\outputs\panel_worldmap.redswf'))){throw 'Importer produced no resource'}
$relative='verification/native_map_slice/panel_worldmap.redswf'
New-Item -ItemType Directory -Force -Path ($k+'\r4data\verification\native_map_slice')|Out-Null
Copy-Item -LiteralPath ($r+'\outputs\panel_worldmap.redswf') -Destination ($k+'\r4data\'+$relative)
& ($r+'\run-tool.ps1') -Name 'cook-native-map' -Arguments "cook -platform=pc -file=$relative -outdir=$r/outputs/cooked/ $global"
$stage=$r+'\outputs\stage'
New-Item -ItemType Directory -Force -Path ($stage+'\gameplay\gui_new\swf\worldmap')|Out-Null
Copy-Item -LiteralPath ($r+'\outputs\cooked\'+$relative) -Destination ($stage+'\gameplay\gui_new\swf\worldmap\panel_worldmap.redswf')
$bundle=$r+'\package\modWitcherPlannerMapSlice\content\bundles'
New-Item -ItemType Directory -Force -Path $bundle|Out-Null
& ($r+'\run-tool.ps1') -Name 'pack-native-map' -Arguments "pack -dir=$stage/ -outdir=$bundle/ $global"
$scriptDir=$r+'\package\modWitcherPlannerMapSlice\content\scripts\local\witcherplanner'
New-Item -ItemType Directory -Force -Path $scriptDir|Out-Null
Copy-Item -LiteralPath ($r+'\source\planner_map_focus.ws') -Destination ($scriptDir+'\planner_map_focus.ws')
& ($r+'\run-tool.ps1') -Name 'unbundle-native-map' -Arguments "unbundle -dir=$bundle/ -outdir=$r/outputs/roundtrip/ $global"
$a=(Get-FileHash -LiteralPath ($stage+'\gameplay\gui_new\swf\worldmap\panel_worldmap.redswf')).Hash
$b=(Get-FileHash -LiteralPath ($r+'\outputs\roundtrip\gameplay\gui_new\swf\worldmap\panel_worldmap.redswf')).Hash
if($a -ne $b){throw 'Cooked resource bundle roundtrip mismatch'}
[pscustomobject]@{CookedResourceSHA256=$a;RoundtripVerified=$true;NativeRuntimeTested=$false;PackageFiles=@(Get-ChildItem -LiteralPath ($r+'\package') -Recurse -File|Select-Object FullName,Length)}|ConvertTo-Json -Depth 4|Set-Content -LiteralPath ($r+'\logs\build-review.json')

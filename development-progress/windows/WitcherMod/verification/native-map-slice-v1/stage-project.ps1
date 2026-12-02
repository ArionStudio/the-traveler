$ErrorActionPreference='Stop'
$p='C:\WitcherMod\project\the_traveler'
$r='C:\WitcherMod\verification\native-map-slice-v1'
$cfg=$p+'\the_traveler.w3edit'
if(!(Test-Path -LiteralPath $cfg)){throw 'Expected REDkit project not found'}
$config=Get-Content -LiteralPath $cfg -Raw|ConvertFrom-Json
if($config.name -ne 'the_traveler'){throw 'Unexpected project identity'}
$before=(Get-FileHash -LiteralPath $cfg).Hash
$files=@(
  @{Source=$r+'\outputs\panel_worldmap.redswf';Relative='workspace\gameplay\gui_new\swf\worldmap\panel_worldmap.redswf'},
  @{Source=$r+'\source\planner_map_focus.ws';Relative='workspace\scripts\local\witcherplanner\planner_map_focus.ws'},
  @{Source=$r+'\source\panel_worldmap.swf';Relative='source\ui\panel_worldmap.swf'},
  @{Source=$r+'\source\MapMenu.as';Relative='source\ui\MapMenu.as'}
)
$receipt=@()
foreach($f in $files){
  $dest=Join-Path $p $f.Relative
  if(Test-Path -LiteralPath $dest){throw ('Unexpected existing project file: '+$dest)}
}
foreach($f in $files){
  $dest=Join-Path $p $f.Relative
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest)|Out-Null
  Copy-Item -LiteralPath $f.Source -Destination $dest
  $a=(Get-FileHash -LiteralPath $f.Source).Hash;$b=(Get-FileHash -LiteralPath $dest).Hash
  if($a -ne $b){throw ('Copy mismatch: '+$dest)}
  $receipt += [pscustomobject]@{ProjectPath=$f.Relative;Bytes=(Get-Item -LiteralPath $dest).Length;SHA256=$b}
}
if($before -ne (Get-FileHash -LiteralPath $cfg).Hash){throw 'Project configuration changed during copy; inspect editor state'}
[pscustomobject]@{Project=$p;ProjectConfigSHA256=$before;ConfigUnchanged=$true;Files=$receipt;GameInstalled=$false;RuntimeTested=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath ($r+'\logs\project-staging.json')
Get-Content -LiteralPath ($r+'\logs\project-staging.json') -Raw

# READ ONLY. Root operator runs this once immediately before preparation.
$ErrorActionPreference='Stop'
if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor present'}
$root='C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation'
$native=@{};$assets=@{}
foreach($rel in @('workspace/scripts/local','workspace/scripts/local/witcherplanner','workspace/scripts/local/travelerprobes')){
 foreach($f in @(Get-ChildItem -LiteralPath ($root+'/'+$rel) -File -Filter '*.ws')){
  if($native.ContainsKey($f.Name)){throw 'Duplicate native filename'}
  $native[$f.Name]=@{path=$rel+'/'+$f.Name;sha256=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}
 }
}
foreach($rel in @('workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf','workspace/gameplay/gui_new/swf/mainmenu/panel_ingamemenu.redswf','LocalEditorStringDataBaseW3_UTF8_mod.db')){
 $assets[$rel]=(Get-FileHash -LiteralPath ($root+'/'+$rel) -Algorithm SHA256).Hash.ToLowerInvariant()
}
if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor appeared'}
@{native=$native;assets=$assets}|ConvertTo-Json -Depth 5 -Compress

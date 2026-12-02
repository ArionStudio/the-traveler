$ErrorActionPreference='Stop';
function Assert-Closed { if (Get-Process -Name editor -ErrorAction SilentlyContinue) { throw 'REDkit is still running; installation stopped' } }
Assert-Closed;
$source='C:/WitcherMod/verification/native-map-slice-v1/source/traveler-local-route-v2/traveler_local_route.ws';$target='C:/WitcherMod/project/the_traveler/workspace/scripts/local/travelerprobes/traveler_local_route.ws';$expected='eed6a02f90f4007981dc85043e663ddf607059040cfafb1e8ff3761142c4f2f6';
if(!(Test-Path -LiteralPath $source)){throw 'Compiled source missing'};
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLower() -ne $expected){throw 'Compiled source hash mismatch'};
if(Test-Path -LiteralPath $target){throw 'Target already exists; inspect prior staging before retry'};
$protected=@('C:/WitcherMod/project/the_traveler/workspace/scripts/local/travelerprobes/traveler_ground_surface.ws','C:/WitcherMod/project/the_traveler/workspace/scripts/local/travelerprobes/traveler_authored_path.ws','C:/WitcherMod/project/the_traveler/source/ui/MapMenu.as','C:/WitcherMod/project/the_traveler/source/ui/panel_worldmap.swf','C:/WitcherMod/project/the_traveler/workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf','C:/WitcherMod/project/the_traveler/workspace/scripts/local/witcherplanner/planner_map_focus.ws','C:/WitcherMod/project/the_traveler/the_traveler.w3edit','C:/WitcherMod/project/the_traveler/LocalEditorStringDataBaseW3_UTF8_mod.db','C:/Users/user/Documents/The Witcher 3/user.settings','C:/Users/user/Documents/The Witcher 3/dx12user.settings');
$before=@{};foreach($file in $protected){$before[$file]=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash};
$backup='C:/WitcherMod/verification/native-map-slice-v1/backups/local-route-v2-'+[DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ');
New-Item -ItemType Directory -Path $backup | Out-Null;
[IO.File]::WriteAllBytes($backup+'/traveler_local_route.ws',[IO.File]::ReadAllBytes($source));
$manifest=[pscustomobject]@{Target=$target;TargetExisted=$false;ExpectedSHA256=$expected;ProtectedHashes=$before};
[IO.File]::WriteAllText($backup+'/before.json',($manifest|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false));
$directory=Split-Path $target;New-Item -ItemType Directory -Force -Path $directory | Out-Null;
$temp=$target+'.traveler-stage-v1';
if(Test-Path -LiteralPath $temp){throw 'Staging file already exists'};
try {
 Assert-Closed;
 [IO.File]::Copy($source,$temp,$false);
 if((Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash.ToLower() -ne $expected){throw 'Staged hash mismatch'};
 Assert-Closed;
 [IO.File]::Move($temp,$target);
 if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLower() -ne $expected){throw 'Installed hash mismatch'};
 foreach($file in $protected){if((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $before[$file]){throw ('Protected file changed: '+$file)}};
 $receipt=[pscustomobject]@{Status='installed';Target=$target;SHA256=$expected;FilesAdded=1;ProtectedFilesUnchanged=$true;ProtectedFilesCount=$protected.Count;Backup=$backup;EditorProcessAbsent=$true;GameLaunched=$false;NativeRuntimeVerified=$false;AtUtc=[DateTime]::UtcNow.ToString('o')};
 [IO.File]::WriteAllText($backup+'/receipt.json',($receipt|ConvertTo-Json -Depth 3),[Text.UTF8Encoding]::new($false));
 $receipt|ConvertTo-Json -Compress;
} catch {
 if(Test-Path -LiteralPath $temp){[IO.File]::Delete($temp)};
 if(Test-Path -LiteralPath $target){if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLower() -eq $expected){[IO.File]::Delete($target)}};
 throw;
}

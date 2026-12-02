$ErrorActionPreference='Stop'
$run='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
$before=ConvertFrom-Json ([IO.File]::ReadAllText("$run\protected-before.json"))
$checks=@(foreach($b in $before){
 $f=Get-Item -LiteralPath $b.Path
 $h=(Get-FileHash -LiteralPath $b.Path -Algorithm SHA256).Hash.ToLower()
 [pscustomobject]@{Path=$b.Path;Length=$f.Length;SHA256=$h;HashUnchanged=($h -eq $b.SHA256);LengthUnchanged=($f.Length -eq $b.Length);ModifiedUnchanged=($f.LastWriteTimeUtc.ToString('o') -eq $b.ModifiedUtc)}
})
$receipts=@(Get-ChildItem "$run\logs" -Filter '*receipt.json' | ForEach-Object {ConvertFrom-Json ([IO.File]::ReadAllText($_.FullName))})
$files=@(Get-ChildItem "$run\outputs","$run\depot","$run\workspace","$run\ui-source","$run\toolkit\r4data","$run\toolkit\bin\verification","$run\fixtures" -Recurse -File | Where-Object {$_.Extension -in '.rsblob','.redswf','.gfx','.bundle','.xbm'} | ForEach-Object {[pscustomobject]@{Path=$_.FullName.Substring($run.Length+1);Length=$_.Length;SHA256=(Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower()}})
$processes=@(Get-CimInstance Win32_Process | Where-Object {$_.Name -in 'witcher3.exe','wcc_lite.exe','gfxexport_mult4fix.exe','redkit.exe'} | Select-Object Name,ProcessId,ExecutablePath)
$gameRoot='C:\Users\user\Documents\The Witcher 3'
$originalRootFiles=@($before | Where-Object {(Split-Path $_.Path) -eq $gameRoot} | ForEach-Object {Split-Path $_.Path -Leaf})
$newRootFiles=@(Get-ChildItem $gameRoot -File | Where-Object {$_.Name -notin $originalRootFiles} | ForEach-Object {$_.Name})
$result=[pscustomobject]@{AtUtc=[DateTime]::UtcNow.ToString('o');ProtectedFileCount=$checks.Count;Protected=$checks;Receipts=$receipts;Artifacts=$files;ActiveProcesses=$processes;NewGameProfileRootFiles=$newRootFiles;CopiedUiSha256=(Get-FileHash "$run\fixtures\panel_worldmap-pin-probe.swf" -Algorithm SHA256).Hash.ToLower()}
[IO.File]::WriteAllText("$run\final-inventory.json",($result | ConvertTo-Json -Depth 7),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{Protected=$checks.Count;ChangedHashes=@($checks | Where-Object {-not $_.HashUnchanged}).Count;ChangedModified=@($checks | Where-Object {-not $_.ModifiedUnchanged}).Count;ActiveProcesses=$processes;NewProfileFiles=$newRootFiles;Artifacts=$files}|ConvertTo-Json -Depth 5 -Compress

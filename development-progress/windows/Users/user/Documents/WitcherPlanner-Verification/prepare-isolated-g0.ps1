$ErrorActionPreference='Stop'
$install='C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3 REDkit'
$game='C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3'
$base='C:\Users\user\Documents\WitcherPlanner-Verification'
$run=Join-Path $base '20261006-g0-isolated'
if(Test-Path -LiteralPath $run){throw 'Run directory already exists; inspect it before retrying.'}
$bin=Join-Path $run 'toolkit\bin\x64_RedKit'
$depot=Join-Path $run 'depot'
foreach($dir in @($bin,$depot,(Join-Path $run 'logs'),(Join-Path $run 'fixtures'),(Join-Path $run 'outputs'))){[IO.Directory]::CreateDirectory($dir)|Out-Null}
$protected=@()
$watched=@("$install\bin\x64_RedKit\wcc_lite.exe","$install\bin\tools\GFx4\gfxexport_mult4fix.exe","$install\r4data\gameplay\gui_new\swf\worldmap\panel_worldmap.swf","$install\r4data\gameplay\gui_new\swf\worldmap\panel_worldmap.redswf","$install\r4data\scripts\game\gui\menus\mapMenu.ws","$game\bin\x64_dx12\witcher3.exe",'C:\Program Files (x86)\Steam\steamapps\appmanifest_292030.acf','C:\Program Files (x86)\Steam\steamapps\appmanifest_2684660.acf')
$watched+=@(Get-ChildItem -LiteralPath 'C:\Users\user\Documents\The Witcher 3' -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
$watched+=@(Get-ChildItem -LiteralPath 'C:\Users\user\Documents\The Witcher 3\gamesaves' -File -Filter '*.sav' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
foreach($file in $watched){if(Test-Path -LiteralPath $file){$item=Get-Item -LiteralPath $file;$protected+=[pscustomobject]@{Path=$file;Length=$item.Length;ModifiedUtc=$item.LastWriteTimeUtc.ToString('o');SHA256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()}}}
[IO.File]::WriteAllText((Join-Path $run 'protected-before.json'),($protected|ConvertTo-Json -Depth 3),[Text.UTF8Encoding]::new($false))
Copy-Item -LiteralPath "$install\bin\x64_RedKit\wcc_lite.exe" -Destination $bin
Get-ChildItem -LiteralPath "$install\bin\x64_RedKit" -File -Filter '*.dll' | Copy-Item -Destination $bin
Copy-Item -LiteralPath "$install\bin\config" -Destination (Join-Path $run 'toolkit\bin\config') -Recurse
Copy-Item -LiteralPath "$install\r4data\scripts" -Destination (Join-Path $depot 'scripts') -Recurse
$gui=Join-Path $depot 'gameplay\gui_new\swf\worldmap'
[IO.Directory]::CreateDirectory($gui)|Out-Null
Copy-Item -LiteralPath "$install\r4data\gameplay\gui_new\swf\worldmap\panel_worldmap.swf" -Destination (Join-Path $run 'fixtures\panel_worldmap-original.swf')
Copy-Item -LiteralPath "$install\r4data\gameplay\gui_new\swf\worldmap\panel_worldmap.redswf" -Destination (Join-Path $run 'fixtures\panel_worldmap-original.redswf')
# Terminate only the earlier owned read-only string enumeration, which was slower than planned.
foreach($proc in @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'")){
 if($proc.ProcessId -eq $PID){continue}
 if($proc.CommandLine -match '-EncodedCommand\s+([A-Za-z0-9+/=]+)'){
  try{$code=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Matches[1]))}catch{continue}
  if($code.Contains('$matches=[regex]::Matches($txt') -and $code.Contains('$selected=@($matches')){Stop-Process -Id $proc.ProcessId -ErrorAction SilentlyContinue}
 }
}
$copied=Get-Item -LiteralPath (Join-Path $bin 'wcc_lite.exe')
$receipt=[pscustomobject]@{RunRoot=$run;ToolVersion=$copied.VersionInfo.FileVersion;ToolSHA256=(Get-FileHash -LiteralPath $copied.FullName -Algorithm SHA256).Hash.ToLowerInvariant();CopiedScriptFiles=@(Get-ChildItem -LiteralPath (Join-Path $depot 'scripts') -File -Recurse).Count;ProtectedFiles=$protected.Count;PreparedUtc=[DateTime]::UtcNow.ToString('o');GameOrSteamConfigurationWritten=$false;ToolExecuted=$false}
[IO.File]::WriteAllText((Join-Path $run 'preparation.json'),($receipt|ConvertTo-Json -Depth 3),[Text.UTF8Encoding]::new($false))
$receipt|ConvertTo-Json -Depth 3 -Compress

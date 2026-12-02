$ErrorActionPreference='Stop'
$p=Get-Process -Id 3552 -ErrorAction Stop
$expected='C:/WitcherMod/verification/desktop-runner-v1/runtime/568ae3db125749a98cd6387147e5eaf9/bin/x64_RedKit/editor.exe'
if($p.StartTime.ToUniversalTime().ToString('o') -cne '2026-10-10T14:31:01.0936680Z' -or $p.MainModule.FileName.Replace('\','/') -ine $expected -or $p.MainWindowTitle -cne 'Welcome'){throw 'Exact observed Welcome identity changed'}
$before=@{pid=$p.Id;startedUtc=$p.StartTime.ToUniversalTime().ToString('o');executable=$expected;title=$p.MainWindowTitle}
$requested=$p.CloseMainWindow();$exited=$p.WaitForExit(15000)
@{identity=$before;normalCloseRequested=$requested;exited=$exited;forced=$false;observedAtUtc=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json -Depth 5 -Compress

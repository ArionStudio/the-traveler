param([Parameter(Mandatory=$true)][string]$Name,[Parameter(Mandatory=$true)][string]$Arguments,[int]$TimeoutMs=60000)
$ErrorActionPreference='Stop'
$run='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
if($Name -notmatch '^[a-z0-9-]+$'){throw 'Invalid owned operation name'}
$tool=Join-Path $run 'toolkit\bin\x64_RedKit\wcc_lite.exe'
$env:TEMP=Join-Path $run 'tool-temp'; $env:TMP=$env:TEMP; New-Item -ItemType Directory -Force $env:TEMP | Out-Null
$receipt=Join-Path $run "logs\$Name-receipt.json"
if(Test-Path -LiteralPath $receipt){throw 'Already recorded. Inspect instead of restarting.'}
$si=[Diagnostics.ProcessStartInfo]::new();$si.FileName=$tool;$si.Arguments=$Arguments;$si.WorkingDirectory=Split-Path $tool;$si.UseShellExecute=$false;$si.CreateNoWindow=$true;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
$p=[Diagnostics.Process]::new();$p.StartInfo=$si;[void]$p.Start()
$stdout=$p.StandardOutput.ReadToEndAsync();$stderr=$p.StandardError.ReadToEndAsync()
$r=[pscustomobject]@{Name=$Name;ProcessId=$p.Id;Executable=$tool;Arguments=$Arguments;StartedUtc=[DateTime]::UtcNow.ToString('o');EndedUtc=$null;Status='running';ExitCode=$null;GameLaunchRequested=$false}
function Save-Receipt{[IO.File]::WriteAllText($receipt,($r|ConvertTo-Json -Depth 3),[Text.UTF8Encoding]::new($false))}
Save-Receipt
if($p.WaitForExit($TimeoutMs)){$r.Status='exited'}else{$p.Kill();$p.WaitForExit();$r.Status='timeout-owned-process-stopped'}
$r.ExitCode=$p.ExitCode;$r.EndedUtc=[DateTime]::UtcNow.ToString('o')
[IO.File]::WriteAllText((Join-Path $run "logs\$Name-stdout.txt"),$stdout.Result,[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $run "logs\$Name-stderr.txt"),$stderr.Result,[Text.UTF8Encoding]::new($false))
Save-Receipt;$r|ConvertTo-Json -Depth 3 -Compress;$p.Dispose()

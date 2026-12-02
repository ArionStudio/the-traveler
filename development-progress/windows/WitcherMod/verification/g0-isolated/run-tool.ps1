param([Parameter(Mandatory=$true)][string]$Name,[Parameter(Mandatory=$true)][string]$Arguments)
$ErrorActionPreference='Stop'
$run='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
if($Name -notmatch '^[a-z0-9-]+$'){throw 'Invalid owned operation name'}
$tool=Join-Path $run 'toolkit\bin\x64_RedKit\wcc_lite.exe'
$receipt=Join-Path $run "logs\$Name-receipt.json"
if(Test-Path -LiteralPath $receipt){throw 'Operation already recorded. Inspect instead of restarting.'}
$p=Start-Process -FilePath $tool -ArgumentList $Arguments -WorkingDirectory (Split-Path $tool) -RedirectStandardOutput (Join-Path $run "logs\$Name-stdout.txt") -RedirectStandardError (Join-Path $run "logs\$Name-stderr.txt") -NoNewWindow -PassThru
$r=[pscustomobject]@{Name=$Name;ProcessId=$p.Id;Executable=$tool;Arguments=$Arguments;StartedUtc=[DateTime]::UtcNow.ToString('o');Status='running';ExitCode=$null;GameLaunchRequested=$false}
if($p.WaitForExit(12000)){$r.Status='exited';$r.ExitCode=$p.ExitCode}
[IO.File]::WriteAllText($receipt,($r|ConvertTo-Json -Depth 3),[Text.UTF8Encoding]::new($false))
$r|ConvertTo-Json -Depth 3 -Compress

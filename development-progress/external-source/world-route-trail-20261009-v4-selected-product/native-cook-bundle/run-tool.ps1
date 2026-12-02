param([Parameter(Mandatory=$true)][string]$Name,[Parameter(Mandatory=$true)][string]$Arguments,[int]$TimeoutMs=180000)
$ErrorActionPreference='Stop'
$root='C:\WitcherMod\verification\world-route-native-parser-20261009-1f20ee2ddbd846f1a5c736301ff358f6'
$kit='C:\WitcherMod\verification\g0-isolated\toolkit'
if($Name -notmatch '^[a-z0-9-]+$'){throw 'Invalid operation name'}
$tool=$kit+'\bin\x64_RedKit\wcc_lite.exe'
$env:TEMP=$root+'\tool-temp';$env:TMP=$env:TEMP
$receipt=$root+'\logs\'+$Name+'-receipt.json'
$reservation=$root+'\logs\'+$Name+'-reserved.json'
$f=[IO.File]::Open($reservation,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$bytes=[Text.Encoding]::UTF8.GetBytes('{"reserved":true,"replayAllowed":false}');$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()}
if(Test-Path -LiteralPath $receipt){throw 'Operation already recorded; inspect before retry'}
$si=[Diagnostics.ProcessStartInfo]::new();$si.FileName=$tool;$si.Arguments=$Arguments;$si.WorkingDirectory=$kit+'\bin\x64_RedKit';$si.UseShellExecute=$false;$si.CreateNoWindow=$true;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
$p=[Diagnostics.Process]::new();$p.StartInfo=$si;[void]$p.Start()
$out=$p.StandardOutput.ReadToEndAsync();$err=$p.StandardError.ReadToEndAsync()
$r=[pscustomobject]@{Name=$Name;Executable=$tool;GameLaunchRequested=$false;ProcessId=$p.Id;StartedUtc=[DateTime]::UtcNow.ToString('o');Status='running';ExitCode=$null;Arguments=$Arguments}
function Store{[IO.File]::WriteAllText($receipt,($r|ConvertTo-Json),[Text.UTF8Encoding]::new($false))};Store
function ExtractionBound {
 $base=$root+'\dependency-extract';if(-not (Test-Path -LiteralPath $base)){return}
 $q=New-Object System.Collections.Queue;$q.Enqueue($base);$dirs=0;$files=0;$total=0L
 while($q.Count){if($clock.ElapsedMilliseconds -ge $TimeoutMs){throw 'Owned tool timeout during extraction inspection'};$directory=[string]$q.Dequeue();$dirs++;if($dirs -gt 4096){throw 'Extraction directory bound'};foreach($item in Get-ChildItem -LiteralPath $directory -Force){if($clock.ElapsedMilliseconds -ge $TimeoutMs){throw 'Owned tool timeout during extraction inspection'};if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Extraction reparse rejected'};if($item.PSIsContainer){if($dirs+$q.Count -ge 4096){throw 'Extraction queued-directory bound'};$q.Enqueue($item.FullName)}else{$files++;$total+=$item.Length;if($files -gt 4096 -or $item.Length -gt 67108864 -or $total -gt 268435456){throw 'Extraction byte/file bound'}}}}
}
$clock=[Diagnostics.Stopwatch]::StartNew();$guardFailure=$null
try{while(-not $p.WaitForExit(250)){if($clock.ElapsedMilliseconds -ge $TimeoutMs){throw 'Owned tool timeout'};ExtractionBound};ExtractionBound;$r.Status='exited'}catch{$guardFailure=$_.Exception.Message;if(-not $p.HasExited){$p.Kill();$p.WaitForExit()};$r.Status='owned-process-stopped-by-bound';$r|Add-Member -NotePropertyName GuardFailure -NotePropertyValue $guardFailure}

$r.ExitCode=$p.ExitCode;Store
[IO.File]::WriteAllText($root+'\logs\'+$Name+'-stdout.txt',$out.Result,[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText($root+'\logs\'+$Name+'-stderr.txt',$err.Result,[Text.UTF8Encoding]::new($false))
foreach($log in @($kit+'\wcc.log',$kit+'\bin\wcc.log')){if(Test-Path -LiteralPath $log){Copy-Item -LiteralPath $log -Destination ($root+'\logs\'+$Name+'-wcc.log') -Force}}
$p.Dispose();$r|ConvertTo-Json -Compress
if($guardFailure){throw $guardFailure}
if($r.ExitCode -ne 0){throw "Tool failed: $Name"}

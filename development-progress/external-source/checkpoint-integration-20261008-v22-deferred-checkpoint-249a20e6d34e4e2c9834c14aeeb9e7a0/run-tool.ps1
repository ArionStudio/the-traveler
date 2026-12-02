param([Parameter(Mandatory=$true)][string]$Name,[Parameter(Mandatory=$true)][string]$Arguments,[int]$TimeoutMs=60000)
$ErrorActionPreference='Stop'
$root='C:\WitcherMod\verification\checkpoint-integration-20261008-v22-deferred-checkpoint-249a20e6d34e4e2c9834c14aeeb9e7a0'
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
if($p.WaitForExit($TimeoutMs)){$r.Status='exited'}else{$p.Kill();$p.WaitForExit();$r.Status='timeout-owned-process-stopped'}
$r.ExitCode=$p.ExitCode;Store
[IO.File]::WriteAllText($root+'\logs\'+$Name+'-stdout.txt',$out.Result,[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText($root+'\logs\'+$Name+'-stderr.txt',$err.Result,[Text.UTF8Encoding]::new($false))
foreach($log in @($kit+'\wcc.log',$kit+'\bin\wcc.log')){if(Test-Path -LiteralPath $log){Copy-Item -LiteralPath $log -Destination ($root+'\logs\'+$Name+'-wcc.log') -Force}}
$p.Dispose();$r|ConvertTo-Json -Compress
if($r.ExitCode -ne 0){throw "Tool failed: $Name"}

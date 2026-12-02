$ErrorActionPreference='Stop'
$root='C:/WitcherMod/verification/desktop-runner-v1'
$stage='C:/WitcherMod/verification/preset-overlay-worker-20261009-v1'
$old='335f82008e8f56d0c9dfe5c71e6f4a8b39345b081876c70a86514bf6d53210c1'
$new='12264f5a7a41be24c3fe7c37e35dde1c6cba38e73e144ecefc3ca3818ead9132'
function Hash($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Editor(){if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor must be absent'}}
if(Test-Path ($stage+'/maintenance-started.json')){throw 'Maintenance already reserved; reconcile'}
if((Hash ($root+'/worker.ps1')) -ne $old -or (Hash ($stage+'/worker.ps1')) -ne $new){throw 'Worker hash mismatch'}
if((Hash ($stage+'/test_typekeys.ps1')) -ne 'f425e7087f88314cd914eae57dc265cb4474031ec933e9467f0e2f7bd29694ff'){throw 'Test hash mismatch'}
Editor
$health=Get-Content ($root+'/health.json') -Raw|ConvertFrom-Json
if($health.pid -ne 25280 -or $health.startedUtc -ne '2026-10-09T12:11:48.4641265Z'){throw 'Worker health changed'}
$wp=Get-CimInstance Win32_Process -Filter 'ProcessId=25280'
if(!$wp -or $wp.CommandLine -notlike '*desktop-runner-v1*worker.ps1*'){throw 'Worker process changed'}
if(@(Get-ChildItem ($root+'/inbox') -Filter '*.json').Count){throw 'Pending requests require reconciliation'}
if(Test-Path ($root+'/stop.request')){throw 'Prior stop request exists'}
$test=(& ($stage+'/test_typekeys.ps1') -WorkerPath ($stage+'/worker.ps1'))
$overlayTest=(& ($stage+'/test_relaunch_preset_overlays.ps1') -WorkerPath ($stage+'/worker.ps1'));$overlayTest|Set-Content ($stage+'/overlay-fixture.json') -Encoding UTF8
$test|Set-Content ($stage+'/typing-fixture.json') -Encoding UTF8
@{startedUtc=[DateTime]::UtcNow.ToString('o');oldWorker=$old;newWorker=$new;editorAbsent=$true}|ConvertTo-Json|Set-Content ($stage+'/maintenance-started.json') -Encoding UTF8
Copy-Item ($root+'/worker.ps1') ($stage+'/worker-original.ps1')
[IO.File]::WriteAllText(($root+'/stop.request'),'quoted-input maintenance')
$until=[DateTime]::UtcNow.AddSeconds(20)
while((Get-Process -Id 25280 -ErrorAction SilentlyContinue) -and [DateTime]::UtcNow -lt $until){Start-Sleep -Milliseconds 100}
if(Get-Process -Id 25280 -ErrorAction SilentlyContinue){throw 'Worker did not stop normally'}
if(@(Get-ChildItem ($root+'/inbox') -Filter '*.json').Count){throw 'Requests appeared during stop'}
Editor
if((Hash ($root+'/worker.ps1')) -ne $old){throw 'Worker changed during stop'}
Copy-Item ($stage+'/worker.ps1') ($root+'/worker.ps1') -Force
if((Hash ($root+'/worker.ps1')) -ne $new){throw 'Installed worker readback failed'}
Remove-Item ($root+'/stop.request')
Start-ScheduledTask -TaskName 'TravelerPersistentDesktopV1'
$until=[DateTime]::UtcNow.AddSeconds(20)
do{Start-Sleep -Milliseconds 200;$health=if(Test-Path ($root+'/health.json')){Get-Content ($root+'/health.json') -Raw|ConvertFrom-Json}else{$null}}while((!$health -or $health.pid -eq 25280) -and [DateTime]::UtcNow -lt $until)
if(!$health -or $health.pid -eq 25280){throw 'New worker not observed'}
Editor
@{complete=$true;editorAbsent=$true;worker=$health;workerSHA256=$new;typingFixture=($test|ConvertFrom-Json)}|ConvertTo-Json -Depth 8|Tee-Object -FilePath ($stage+'/maintenance-receipt.json')

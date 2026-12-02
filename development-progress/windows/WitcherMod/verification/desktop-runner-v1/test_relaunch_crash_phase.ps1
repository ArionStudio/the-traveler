param([Parameter(Mandatory=$true)][string]$WorkerPath,[Parameter(Mandatory=$true)][string]$SpecPath)
# Actual extracted WER guard; only process enumeration is a fixture boundary.
# No launch, input, writes, or worker main loop.
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Worker parse failed'}
$script:cutoff=[DateTime]::UtcNow.AddSeconds(60)
function AssertDeadline{if([DateTime]::UtcNow -ge $script:cutoff){throw 'Phase test deadline expired'}}
function Definition([string]$name){
 $definitions=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq $name},$true))
 if($definitions.Count -ne 1){throw 'Exact worker definition required'}
 return $definitions[0].Extent.Text
}
foreach($name in @('InputInteger','IsolatedNoReparse','RelaunchWERValue','RelaunchNativeCrash')){Invoke-Expression (Definition $name)}
$spec=Get-Content -LiteralPath $SpecPath -Raw -Encoding UTF8|ConvertFrom-Json
if($spec.priorTermination -cne 'native_crash'){throw 'Actual crash spec required'}
$script:fakeProcesses=@()
function Get-Process{param($Name,$ErrorAction);return $script:fakeProcesses}
$started=[DateTime]::UtcNow
$owner=[pscustomobject]@{pid=54321;startedUtc=$started.ToUniversalTime().ToString('o')}
function FakeProcess($id,$start,$exe){return [pscustomobject]@{Id=$id;StartTime=$start;MainModule=[pscustomobject]@{FileName=$exe}}}
function Run([object[]]$processes,$current,[bool]$success){
 $script:fakeProcesses=$processes;$passed=$true
 try{RelaunchNativeCrash $spec $spec.previousSession $spec.previousProcess $current}catch{$passed=$false}
 if($passed -ne $success){throw 'Crash phase guard returned wrong outcome'}
 $script:cases++
}
$script:cases=0
$exact=FakeProcess $owner.pid $started $spec.executable
Run @() $null $true
Run @($exact) $null $false
Run @($exact) $owner $true
Run @() $owner $false
Run @($exact,$exact) $owner $false
Run @((FakeProcess 54322 $started $spec.executable)) $owner $false
Run @((FakeProcess $owner.pid $started.AddSeconds(-1) $spec.executable)) $owner $false
Run @((FakeProcess $owner.pid $started 'C:/not-owned/editor.exe')) $owner $false
Run @($exact) ([pscustomobject]@{pid=0;startedUtc=$owner.startedUtc}) $false
# The caller chooses phase internally; a job cannot provide a bypass flag.
$launch=Definition 'LaunchIsolatedAgain';$current=Definition 'InspectIsolatedRelaunchCurrent'
if($launch -notmatch '\$spec=RelaunchSpec \$job\s' -or $launch -match '\$spec=RelaunchSpec \$job \$job'){throw 'Launch phase changed'};$script:cases++
if($current -notmatch '\$spec=RelaunchSpec \$job \$job;AssertRelaunchWelcome \$spec \$job'){throw 'Current phase missing exact Welcome fence'};$script:cases++
AssertDeadline
@{schemaVersion=1;cases=$script:cases;actualWorkerCrashGuardExecuted=$true;actualPinnedNativeWERRead=$true;processEnumerationMocked=$true;prelaunchAbsenceRequired=$true;currentOwnerExact=$true;workerSHA256=(Get-FileHash -LiteralPath $WorkerPath -Algorithm SHA256).Hash.ToLowerInvariant();specSHA256=(Get-FileHash -LiteralPath $SpecPath -Algorithm SHA256).Hash.ToLowerInvariant();editorLaunched=$false;inputInjected=$false;windowsWritesPerformed=$false}|ConvertTo-Json -Compress

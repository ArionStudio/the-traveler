param([Parameter(Mandatory=$true)][string]$WorkerPath,[Parameter(Mandatory=$true)][string]$SpecPath)
# Extract actual worker absence guard. Only process enumeration is mocked;
# no launch, input, settings, profile or runtime mutation is performed.
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Worker parse failed'}
function Definition([string]$name){
 $nodes=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq $name},$true))
 if($nodes.Count -ne 1){throw 'Exact extracted worker definition required'}
 return $nodes[0].Extent.Text
}
foreach($name in @('InputInteger','RelaunchObservedAbsent')){Invoke-Expression (Definition $name)}
$script:deadline=[DateTime]::UtcNow.AddSeconds(60)
function AssertDeadline{if([DateTime]::UtcNow -ge $script:deadline){throw 'Absence test deadline expired'}}
$raw=Get-Content -LiteralPath $SpecPath -Raw -Encoding UTF8
$baseline=$raw|ConvertFrom-Json
if($baseline.priorTermination -cne 'observed_absent'){throw 'Actual observed-absence spec required'}
# Re-date only the ephemeral absence observation in this explicit guard fixture.
# Previous attachment/process identity and all source flags remain actual.
$baseline.observedAbsent.observedAtUtc=[DateTime]::UtcNow.ToString('o')
# Existing generic-absence cases remain distinct from the explicit force fixture.
$baseline.observedAbsent.forcedTermination=$false;$baseline.observedAbsent.cause='unverified'
$baseline.observedAbsent.PSObject.Properties.Remove('forceTerminationReceipt')
$baseline.observedAbsent.PSObject.Properties.Remove('forceTerminationSHA256')
$baselineRaw=$baseline|ConvertTo-Json -Depth 30 -Compress
$script:processes=@()
function Get-Process{param($Name,$ErrorAction);return $script:processes}
$script:cases=0
function Run($spec,[object[]]$processes,$current,[bool]$success){
 $script:processes=$processes;$passed=$true
 try{RelaunchObservedAbsent $spec $spec.previousSession $spec.previousProcess $current}catch{$passed=$false}
 if($passed -ne $success){throw 'Wrong observed-absence guard outcome'}
 $script:cases++
}
function FakeProcess($id,$start,$exe){return [pscustomobject]@{Id=$id;StartTime=$start;MainModule=[pscustomobject]@{FileName=$exe}}}
$start=[DateTime]::UtcNow;$owner=[pscustomobject]@{pid=54321;startedUtc=$start.ToString('o')}
$exact=FakeProcess $owner.pid $start $baseline.executable
Run $baseline @() $null $true
Run $baseline @($exact) $null $false
Run $baseline @($exact) $owner $true
Run $baseline @() $owner $false
Run $baseline @($exact,$exact) $owner $false
Run $baseline @((FakeProcess 54322 $start $baseline.executable)) $owner $false
Run $baseline @((FakeProcess $owner.pid $start.AddSeconds(-1) $baseline.executable)) $owner $false
Run $baseline @((FakeProcess $owner.pid $start 'C:/personal/editor.exe')) $owner $false
Run $baseline @($exact) ([pscustomobject]@{pid=0;startedUtc=$owner.startedUtc}) $false
$forced=$baselineRaw|ConvertFrom-Json
$forced.observedAbsent.forcedTermination=$true;$forced.observedAbsent.cause='authorized_termination'
$force=[pscustomobject]@{pid=$forced.previousProcess.pid;startUtc=$forced.previousProcess.startedUtc;executable=$forced.executable;forced=$true;exited=$true;observedAtUtc=$forced.observedAbsent.observedAtUtc}
$forced.observedAbsent|Add-Member -NotePropertyName forceTerminationReceipt -NotePropertyValue $force
$forced.observedAbsent|Add-Member -NotePropertyName forceTerminationSHA256 -NotePropertyValue ('a'*64)
Run $forced @() $null $true
Run $forced @($exact) $owner $true
Run $forced @($exact) $null $false
$forcedRaw=$forced|ConvertTo-Json -Depth 30 -Compress
foreach($kind in @('wrongPid','wrongStart','wrongExe','notForced','notExited','flagType','futureForce','beforeStart','extraForce','wrongCause','noHash','wrongHash')){
 $spec=$forcedRaw|ConvertFrom-Json;$f=$spec.observedAbsent.forceTerminationReceipt
 switch($kind){
  'wrongPid'{$f.pid=999}
  'wrongStart'{$f.startUtc=[DateTimeOffset]::Parse($f.startUtc).AddTicks(1).ToString('o')}
  'wrongExe'{$f.executable='C:/personal/editor.exe'}
  'notForced'{$f.forced=$false}
  'notExited'{$f.exited=$false}
  'flagType'{$f.forced=1}
  'futureForce'{$f.observedAtUtc=[DateTime]::UtcNow.AddMinutes(5).ToString('o')}
  'beforeStart'{$f.observedAtUtc=[DateTimeOffset]::Parse($f.startUtc).AddSeconds(-1).ToString('o')}
  'extraForce'{$f|Add-Member -NotePropertyName extra -NotePropertyValue 'untrusted'}
  'wrongCause'{$spec.observedAbsent.cause='unverified'}
  'noHash'{$spec.observedAbsent.forceTerminationSHA256=$null}
  'wrongHash'{$spec.observedAbsent.forceTerminationSHA256='not-hash'}
 }
 Run $spec @() $null $false
}
foreach($kind in @('closed','verifiedCrash','cleanClose','forced','knownCause','wrongOwner','wrongManifest','wrongSpec','missingProtection','falseAbsence','future','stale','beforeAttach')){
 $spec=$baselineRaw|ConvertFrom-Json
 switch($kind){
  'closed'{$spec.previousSession.state='closed'}
  'verifiedCrash'{$spec.observedAbsent.nativeCrashVerified=$true}
  'cleanClose'{$spec.observedAbsent.cleanCloseVerified=$true}
  'forced'{$spec.observedAbsent.forcedTermination=$true}
  'knownCause'{$spec.observedAbsent.cause='gpu_crash'}
  'wrongOwner'{$spec.observedAbsent.priorAttachment.owner.pid=999}
  'wrongManifest'{$spec.observedAbsent.priorAttachment.manifestSHA256='0'*64}
  'wrongSpec'{$spec.observedAbsent.priorAttachment.relaunchSpecSHA256='0'*64}
  'missingProtection'{$spec.observedAbsent.priorAttachment.requireProtectionHeld=$false}
  'falseAbsence'{$spec.observedAbsent.editorAbsentObserved=$false}
  'future'{$spec.observedAbsent.observedAtUtc=[DateTime]::UtcNow.AddMinutes(5).ToString('o')}
  'stale'{$spec.observedAbsent.observedAtUtc=[DateTime]::UtcNow.AddMinutes(-3).ToString('o')}
  'beforeAttach'{$spec.observedAbsent.observedAtUtc=([DateTimeOffset]::Parse($spec.previousSession.startedUtc).UtcDateTime.AddSeconds(-1)).ToString('o')}
 }
 Run $spec @() $null $false
}
$source=Definition 'RelaunchSpec'
if($source -notmatch 'elseif\(\$absent\)\{RelaunchObservedAbsent \$spec \$session \$previous \$currentOwner\}' -or
   $source -notmatch 'Observed absence cannot claim native crash'){throw 'Actual branch dispatch/conflicting-proof fence missing'}
$script:cases++
$launch=Definition 'LaunchIsolatedAgain';$current=Definition 'InspectIsolatedRelaunchCurrent'
if($launch -notmatch '\$spec=RelaunchSpec \$job\s' -or $current -notmatch '\$spec=RelaunchSpec \$job \$job;AssertRelaunchWelcome \$spec \$job'){throw 'Phase callsites changed'}
$script:cases++
AssertDeadline
@{schemaVersion=1;cases=$script:cases;actualWorkerAbsenceGuardExecuted=$true;processEnumerationMocked=$true;observationClockRedatedForFixture=$true;prelaunchAbsenceRequired=$true;currentOwnerExact=$true;workerSHA256=(Get-FileHash -LiteralPath $WorkerPath -Algorithm SHA256).Hash.ToLowerInvariant();specSHA256=(Get-FileHash -LiteralPath $SpecPath -Algorithm SHA256).Hash.ToLowerInvariant();editorLaunched=$false;inputInjected=$false;windowsWritesPerformed=$false;normalCloseVerified=$false;nativeCrashVerified=$false}|ConvertTo-Json -Compress

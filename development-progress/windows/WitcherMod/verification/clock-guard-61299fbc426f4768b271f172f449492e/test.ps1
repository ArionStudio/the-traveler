param([Parameter(Mandatory=$true)][string]$WorkerPath,[Parameter(Mandatory=$true)][string]$SpecPath)
# Offline extracted guards. Temporary records only; no editor launch or input.
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw ('Worker parse failed: '+($errors|Out-String))}
function Definition([string]$name){
 $nodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
 if($nodes.Count -ne 1){throw ('Exact source function missing: '+$name)}
 return $nodes[0].Extent.Text
}
foreach($name in @('InputInteger','RelaunchRelative','RelaunchSameFiles','RelaunchClockObservation','RelaunchObservedAbsent')){Invoke-Expression (Definition $name)}
function AssertDeadline{}
function IsolatedNoReparse($path){if(!(Test-Path -LiteralPath $path -PathType Leaf)){throw 'Fixture record absent'}}
$script:processes=@()
function Get-Process{param($Name,$ErrorAction);return $script:processes}
$script:Root=Join-Path ([IO.Path]::GetTempPath()) ('traveler-clock-guard-'+[Guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory((Join-Path $Root 'outbox'))|Out-Null
[IO.Directory]::CreateDirectory((Join-Path $Root 'started'))|Out-Null
$baseline=Get-Content -LiteralPath $SpecPath -Raw -Encoding UTF8|ConvertFrom-Json
$baseRaw=$baseline|ConvertTo-Json -Depth 40 -Compress
$script:cases=0
function NewFixture([double]$skew=7200){
 $s=$baseRaw|ConvertFrom-Json;$now=[DateTime]::UtcNow;$client=$now.AddSeconds($skew)
 $s.observedAbsent.observedAtUtc=$client.AddSeconds(-4).ToString('o')
 $s.observedAbsent.priorAttachment.createdUtc=$client.AddSeconds(-10).ToString('o')
 $s.observedAbsent.forcedTermination=$false;$s.observedAbsent.cause='unverified'
 $s.observedAbsent.PSObject.Properties.Remove('forceTerminationReceipt');$s.observedAbsent.PSObject.Properties.Remove('forceTerminationSHA256')
 $s.profileObservedAtUtc=$now.AddSeconds(-2).ToString('o')
 $b=[pscustomobject]@{schemaVersion=1;requestId=('e'*32);attemptId=$s.attemptId;operationId=$s.operationId;nativeObservedAtUtc=$s.profileObservedAtUtc;clientReceivedAtUtc=$client.AddSeconds(-1).ToString('o');clientRequestElapsedSeconds=0.5;responseSHA256=('f'*64)}
 $s|Add-Member -Force -NotePropertyName absenceClockObservation -NotePropertyValue $b
 $n=[pscustomobject]@{id=$b.requestId;ok=$true;operationId=$s.operationId;attemptId=$s.attemptId;profileRoot=$s.profileRoot;complete=$true;editorAbsent=$true;ancestorsVerified=$true;observedAtUtc=$s.profileObservedAtUtc;files=$s.profileFiles;directories=$s.profileDirectories}
 $t=[pscustomobject]@{id=$b.requestId;action='inspectIsolatedRelaunch';atUtc=$now.AddSeconds(-3).ToString('o')}
 return @{spec=$s;native=$n;started=$t;now=$now}
}
function ScopedObservedAbsent($spec,$current){
 # RelaunchSpec defines a local $root for the attempt directory. PowerShell
 # names are case-insensitive; the worker lookup must use script scope.
 $root='wrong-attempt-dir'
 RelaunchObservedAbsent $spec $spec.previousSession $spec.previousProcess $current
}
function Run($f,[bool]$expected,$current=$null,[object[]]$processes=@()){
 $f.native|ConvertTo-Json -Depth 40 -Compress|Set-Content -LiteralPath (Join-Path $Root 'outbox/eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee.json') -Encoding UTF8
 $f.started|ConvertTo-Json -Depth 40 -Compress|Set-Content -LiteralPath (Join-Path $Root 'started/eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee.json') -Encoding UTF8
 $script:processes=$processes;$passed=$true;$detail=''
 try{ScopedObservedAbsent $f.spec $current}catch{$passed=$false;$detail=$_.Exception.Message}
 if($passed -ne $expected){throw ('Wrong native guard outcome case '+$script:cases+': '+$detail)}
 $script:cases++
}
try{
 Run (NewFixture 7200) $true
 Run (NewFixture -7200) $true
 Run (NewFixture 0) $true
 # Windows PowerShell parses this exact wire precision as System.Decimal.
 # Feed the parsed JSON value to the actual extracted guard, without a cast.
 $f=NewFixture
 $wire='{"clientRequestElapsedSeconds":0.6345927020302042}'|ConvertFrom-Json
 $f.spec.absenceClockObservation.clientRequestElapsedSeconds=$wire.clientRequestElapsedSeconds
 Run $f $true
 foreach($kind in @('nativeStale','nativeFuture','clientStale','clientFuture','clientElapsed','elapsedBoolean','wrongAttempt','wrongRequest','wrongAction','wrongOperation','wrongProfile','notComplete','editorPresent','ancestorFalse','rawTimestamp','fileChanged','directoryChanged','beforeAttachment','futureStartRecord')){
  $f=NewFixture;$s=$f.spec;$b=$s.absenceClockObservation
  switch($kind){
   'nativeStale'{$n=$f.now.AddSeconds(-121).ToString('o');$f.native.observedAtUtc=$n;$s.profileObservedAtUtc=$n;$b.nativeObservedAtUtc=$n;$f.started.atUtc=$f.now.AddSeconds(-122).ToString('o')}
   'nativeFuture'{$n=$f.now.AddSeconds(20).ToString('o');$f.native.observedAtUtc=$n;$s.profileObservedAtUtc=$n;$b.nativeObservedAtUtc=$n}
   'clientStale'{$s.observedAbsent.observedAtUtc=[DateTimeOffset]::Parse($b.clientReceivedAtUtc).AddSeconds(-121).ToString('o');$s.observedAbsent.priorAttachment.createdUtc=[DateTimeOffset]::Parse($s.observedAbsent.observedAtUtc).AddSeconds(-1).ToString('o')}
   'clientFuture'{$s.observedAbsent.observedAtUtc=[DateTimeOffset]::Parse($b.clientReceivedAtUtc).AddSeconds(1).ToString('o')}
   'clientElapsed'{$b.clientRequestElapsedSeconds=121}
   'elapsedBoolean'{$b.clientRequestElapsedSeconds=$true}
   'wrongAttempt'{$f.native.attemptId='a'*32}
   'wrongRequest'{$b.requestId='../outside'}
   'wrongAction'{$f.started.action='status'}
   'wrongOperation'{$f.native.operationId='a'*32}
   'wrongProfile'{$f.native.profileRoot='C:/personal'}
   'notComplete'{$f.native.complete=$false}
   'editorPresent'{$f.native.editorAbsent=$false}
   'ancestorFalse'{$f.native.ancestorsVerified=$false}
   'rawTimestamp'{$b.nativeObservedAtUtc=$f.now.ToString('o')}
   'fileChanged'{$f.native.files=@()}
   'directoryChanged'{$f.native.directories=@('foreign')}
   'beforeAttachment'{$s.observedAbsent.priorAttachment.createdUtc=[DateTimeOffset]::Parse($s.observedAbsent.observedAtUtc).AddSeconds(1).ToString('o')}
   'futureStartRecord'{$f.started.atUtc=$f.now.ToString('o')}
  }
  Run $f $false
 }
 $f=NewFixture;$started=$f.now.AddSeconds(-1);$owner=[pscustomobject]@{pid=54321;startedUtc=$started.ToString('o')}
 $process=[pscustomobject]@{Id=54321;StartTime=$started;MainModule=[pscustomobject]@{FileName=$f.spec.executable}}
 Run $f $false $null @($process)
 Run $f $true $owner @($process)
 Run $f $false $owner @()
 # Historical bridge remains valid on an exactly owned current process;
 # it does not become a new prelaunch freshness authorization.
 $f=NewFixture;$n=$f.now.AddSeconds(-121).ToString('o');$f.native.observedAtUtc=$n;$f.spec.profileObservedAtUtc=$n;$f.spec.absenceClockObservation.nativeObservedAtUtc=$n;$f.started.atUtc=$f.now.AddSeconds(-122).ToString('o')
 Run $f $true $owner @($process)
 Run $f $false
 @{cases=$script:cases;actualWorkerGuardExecuted=$true;workerSHA256=(Get-FileHash -LiteralPath $WorkerPath -Algorithm SHA256).Hash.ToLowerInvariant();processEnumerationMocked=$true;temporaryRecordWritesOnly=$true;callerRootShadowedInEveryCase=$true;editorLaunched=$false;inputDispatched=$false;sharedDeadlineClockFixed=$false}|ConvertTo-Json -Compress
}finally{Remove-Item -LiteralPath $Root -Recurse -Force}

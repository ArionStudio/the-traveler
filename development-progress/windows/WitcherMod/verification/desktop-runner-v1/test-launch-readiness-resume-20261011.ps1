$ErrorActionPreference='Stop'
function AssertDeadline {}
function WaitRelaunchModuleIdentity($launchedProcess,$expectedExecutable){
 # Retain exactly the Process returned by the one Start-Process call. Holding
 # its native handle prevents PID reuse from being mistaken for this launch.
 $ownedHandle=$launchedProcess.Handle
 $ownedPid=$launchedProcess.Id
 $ownedStarted=$launchedProcess.StartTime.ToUniversalTime().ToString('o')
 $moduleWatch=[Diagnostics.Stopwatch]::StartNew()
 try{
  while($true){
   AssertDeadline
   if($moduleWatch.ElapsedMilliseconds -ge 3000){throw 'Copied editor module readiness timed out; reconcile without replay'}
   $launchedProcess.Refresh()
   if($launchedProcess.HasExited -or $launchedProcess.Id -ne $ownedPid -or $launchedProcess.StartTime.ToUniversalTime().ToString('o') -cne $ownedStarted){throw 'Copied editor exited/identity changed; reconcile without replay'}
   $moduleFile=$null
   # Only module availability is retried; process identity errors fail closed.
   try{$module=$launchedProcess.MainModule;if($null -ne $module){$moduleFile=$module.FileName}}catch{$moduleFile=$null}
   if(![string]::IsNullOrWhiteSpace($moduleFile)){
    if($moduleFile.Replace('\','/') -ine $expectedExecutable){throw 'Copied editor executable identity changed; reconcile without replay'}
    $launchedProcess.Refresh()
    if($launchedProcess.HasExited -or $launchedProcess.Id -ne $ownedPid -or $launchedProcess.StartTime.ToUniversalTime().ToString('o') -cne $ownedStarted){throw 'Copied editor exited/identity changed; reconcile without replay'}
    AssertDeadline
    if($moduleWatch.ElapsedMilliseconds -ge 3000){throw 'Copied editor module readiness timed out; reconcile without replay'}
    return @{pid=$ownedPid;startedUtc=$ownedStarted}
   }
   Start-Sleep -Milliseconds 50
  }
 }finally{$moduleWatch.Stop()}
}

function FakeProcess($mode){
 $p=[pscustomobject]@{Id=123;Handle=123;StartTime=[DateTime]::UtcNow;HasExited=($mode -eq 'exited');mode=$mode;reads=0}
 $p|Add-Member ScriptMethod Refresh {}
 $p|Add-Member ScriptProperty MainModule { $this.reads++; if($this.mode -eq 'delay' -and $this.reads -lt 3){return $null}; if($this.mode -eq 'wrong'){return @{FileName='C:/wrong.exe'}};return @{FileName='C:/expected.exe'} }
 return $p
}
$pass=@()
$p=FakeProcess 'delay';$r=WaitRelaunchModuleIdentity $p 'C:/expected.exe';if($r.pid -ne 123 -or $p.reads -ne 3){throw 'Delayed module test failed'};$pass+='delayed_module'
foreach($mode in @('wrong','exited')){$rejected=$false;try{WaitRelaunchModuleIdentity (FakeProcess $mode) 'C:/expected.exe'|Out-Null}catch{$rejected=$true};if(!$rejected){throw ('Expected rejection '+$mode)};$pass+=$mode}
function AssertDeadline {throw 'expired'}
$rejected=$false;try{WaitRelaunchModuleIdentity (FakeProcess 'delay') 'C:/expected.exe'|Out-Null}catch{$rejected=$true};if(!$rejected){throw 'Deadline test failed'};$pass+='expired'
@{passed=$pass;nativeTest=$true;editorLaunched=$false}|ConvertTo-Json -Compress

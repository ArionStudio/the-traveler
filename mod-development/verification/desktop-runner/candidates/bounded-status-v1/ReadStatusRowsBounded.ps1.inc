# Only status observation runs here. Input guards still use fresh native queries.
function ReadStatusRowsBounded {
 $clock=[Diagnostics.Stopwatch]::StartNew()
 # Never accumulate collectors and never adopt an old request's late snapshot.
 if($null -ne $script:statusCollection){
  if(!$script:statusCollection.pending.IsCompleted){throw ('Status collection still blocked; phase='+$script:statusCollection.progress.phase+'; status unavailable')}
  $script:statusCollection.shell.Dispose();$script:statusCollection=$null
 }
 $progress=[hashtable]::Synchronized(@{phase='starting'})
 $code='param($progress)' + "`n" + '$ErrorActionPreference="Stop"' + "`n"
 foreach($name in @('EditorProcessRow','EditorProcessRows','WindowRows','StatusRows')){
  $body=(Get-Item ('Function:\'+$name)).ScriptBlock.ToString()
  if($name -eq 'StatusRows'){$body=$body.Replace('$windows=@(WindowRows);$processes=@(EditorProcessRows)','$progress.phase="WindowRows";$windows=@(WindowRows);$progress.phase="EditorProcessRows";$processes=@(EditorProcessRows)')}
  $code+='function '+$name+' {'+"`n"+$body+"`n}"+"`n"
 }
 $code+='$snapshot=StatusRows;$progress.phase="GetForegroundWindow";$snapshot|Add-Member NoteProperty foreground ([TravelerDesktop]::GetForegroundWindow().ToInt64());$progress.phase="CurrentSession";$snapshot|Add-Member NoteProperty session ([Diagnostics.Process]::GetCurrentProcess().SessionId);$snapshot' 
 $shell=[Management.Automation.PowerShell]::Create()
 try{
  [void]$shell.AddScript($code);[void]$shell.AddArgument($progress)
  $pending=$shell.BeginInvoke()
 }catch{$shell.Dispose();throw}
 $script:statusCollection=[pscustomobject]@{shell=$shell;pending=$pending;progress=$progress}
 while(!$pending.IsCompleted -and $clock.ElapsedMilliseconds -lt 2000){Start-Sleep -Milliseconds 10}
 if(!$pending.IsCompleted -or $clock.ElapsedMilliseconds -ge 2000){
  # Stop/Dispose/EndInvoke can block on native code. Retain one abandoned read;
  # future status requests fail promptly until it completes. No cache fallback.
  throw ('Status collection exceeded 2000ms; phase='+$progress.phase+'; status unavailable')
 }
 try{
  $values=@($shell.EndInvoke($pending))
  if($shell.HadErrors -or $values.Count -ne 1){throw 'Status collection failed; status unavailable'}
  return $values[0]
 }finally{$shell.Dispose();$script:statusCollection=$null}
}

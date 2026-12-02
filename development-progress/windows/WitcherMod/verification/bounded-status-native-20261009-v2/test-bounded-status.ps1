param([string]$Worker)
# Linux-compatible hosting test. Only two actual functions are loaded, no worker
# loop, user32, installed worker, editor process or Windows input is touched.
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($Worker,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Worker parse failed'}
foreach($name in @('StatusRows','ReadStatusRowsBounded')){
 $found=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst]},$true)|Where-Object Name -eq $name)
 if($found.Count -ne 1){throw 'Exact worker function missing'}
 Invoke-Expression $found[0].Extent.Text
}
Add-Type -TypeDefinition @'
using System;using System.Threading;
public static class TravelerDesktop {public static IntPtr GetForegroundWindow(){if(StatusMock.Mode=="foregroundBlocked")StatusMock.Gate.WaitOne();return new IntPtr(123);}}
public static class StatusMock {
 public static int Calls=0;public static string Mode="healthy";
 public static ManualResetEvent Gate=new ManualResetEvent(false);
 public static void Read(){Interlocked.Increment(ref Calls);if(Mode=="blocked")Gate.WaitOne();if(Mode=="error")throw new Exception("mock read error");}
}
'@
function EditorProcessRow($process){throw 'Unused boundary'}
function WindowRows {
 [StatusMock]::Read()
 [pscustomobject]@{pid=42;startedUtc='2026-10-09T00:00:00.0000000Z';hwnd=123;title='fresh '+[StatusMock]::Calls}
}
function EditorProcessRows {
 if([StatusMock]::Mode -eq 'absent'){return}
 $started='2026-10-09T00:00:00.0000000Z';if([StatusMock]::Mode -eq 'reused'){$started='2026-10-09T01:00:00.0000000Z'}
 [pscustomobject]@{pid=42;startedUtc=$started;session=1}
}
function Assert($v,$text){if(!$v){throw $text}}
function Reject([scriptblock]$call,[string]$message){$errorText='';try{& $call}catch{$errorText=$_.Exception.Message};Assert ($errorText -like ('*'+$message+'*')) ('Expected failure: '+$message+' actual '+$errorText)}
$checks=0
try{
 $r=ReadStatusRowsBounded;Assert ($r.windows.Count -eq 1 -and $r.editorProcesses.Count -eq 1) 'Fresh paired identity required';$checks++
 Assert ($r.foreground -eq 123 -and $r.session -is [int]) 'Foreground and current session must be part of bounded snapshot';$checks++
 $first=$r.windows[0].title;$r=ReadStatusRowsBounded;Assert ($r.windows[0].title -ne $first) 'Never return cached healthy snapshot';$checks++
 [StatusMock]::Mode='absent';$r=ReadStatusRowsBounded;Assert ($r.windows.Count -eq 0 -and $r.editorProcesses.Count -eq 0) 'Fresh absence discards older window';$checks++
 [StatusMock]::Mode='reused';$r=ReadStatusRowsBounded;Assert ($r.windows.Count -eq 0 -and $r.editorProcesses.Count -eq 1) 'PID reuse must keep window discarded';$checks++
 [StatusMock]::Mode='blocked';$timer=[Diagnostics.Stopwatch]::StartNew();Reject {ReadStatusRowsBounded} 'exceeded 2000ms';Assert ($timer.ElapsedMilliseconds -ge 1900 -and $timer.ElapsedMilliseconds -lt 3500) 'Blocked native mock must not hold request until gate release';Assert ($null -ne $script:statusCollection) 'Retain one blocked collector';$checks++
 $count=[StatusMock]::Calls;$timer.Restart();Reject {ReadStatusRowsBounded} 'still blocked';Assert ($timer.ElapsedMilliseconds -lt 300 -and [StatusMock]::Calls -eq $count) 'Second request must neither wait nor spawn collector';$checks++
 [StatusMock]::Gate.Set()|Out-Null
 $timer.Restart();while(!$script:statusCollection.pending.IsCompleted -and $timer.ElapsedMilliseconds -lt 2000){Start-Sleep -Milliseconds 10}
 Assert $script:statusCollection.pending.IsCompleted 'Released mock must complete'
 [StatusMock]::Mode='healthy';$r=ReadStatusRowsBounded;Assert ([StatusMock]::Calls -eq $count+1) 'Late result must be discarded and fresh collection started';Assert ($r.windows[0].title -eq ('fresh '+[StatusMock]::Calls)) 'Late snapshot cannot authorize current request';$checks++
 [StatusMock]::Mode='foregroundBlocked';[StatusMock]::Gate.Reset()|Out-Null
 Reject {ReadStatusRowsBounded} 'phase=GetForegroundWindow';$checks++
 [StatusMock]::Gate.Set()|Out-Null
 $timer.Restart();while(!$script:statusCollection.pending.IsCompleted -and $timer.ElapsedMilliseconds -lt 2000){Start-Sleep -Milliseconds 10}
 [StatusMock]::Mode='error';Reject {ReadStatusRowsBounded} 'mock read error';Assert ($null -eq $script:statusCollection) 'Completed failed collector must retire without successful empty result';$checks++
 [StatusMock]::Mode='healthy';$r=ReadStatusRowsBounded;Assert ($r.windows.Count -eq 1) 'Fresh request after error must work';$checks++
 [pscustomobject]@{checks=$checks;passed=$true;actualBoundedFunction=$true;actualIdentityJoin=$true;nativeAPIsMocked=$true;windowsInput=$false}|ConvertTo-Json -Compress
}finally{
 [StatusMock]::Gate.Set()|Out-Null
 if($null -ne $script:statusCollection){$timer=[Diagnostics.Stopwatch]::StartNew();while(!$script:statusCollection.pending.IsCompleted -and $timer.ElapsedMilliseconds -lt 2000){Start-Sleep -Milliseconds 10};if($script:statusCollection.pending.IsCompleted){$script:statusCollection.shell.Dispose();$script:statusCollection=$null}}
}

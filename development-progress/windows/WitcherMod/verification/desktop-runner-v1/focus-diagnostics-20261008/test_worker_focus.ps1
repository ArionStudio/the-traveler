param([Parameter(Mandatory=$true)][string]$WorkerPath)
# Execute actual FocusTarget and its actual job reset/catch/publication AST nodes.
# TravelerDesktop and deadline are controlled fixture boundaries; no Win32 APIs.
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Actual worker parse failed'}
function OneText($predicate){
 $nodes=@($ast.FindAll($predicate,$true));if($nodes.Count -ne 1){throw 'Unique actual worker AST node required'}
 return $nodes[0].Extent.Text
}
$focus=OneText {param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'FocusTarget'}
$reset=OneText {param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$script:focusDiagnostics' -and $n.Right.Extent.Text -ceq '$null'}
$publish=OneText {param($n)$n -is [Management.Automation.Language.IfStatementAst] -and $n.Extent.Text -match '\$result\.focusDiagnostics=\$script:focusDiagnostics'}
$catch=OneText {param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$result.error' -and $n.Right.Extent.Text -ceq '$_.Exception.Message'}
Add-Type -TypeDefinition @'
using System;
public static class TravelerDesktop {
 public class ActivationReport {
  public uint WorkerThread=1,ForegroundThread=2,TargetThread=9,ForegroundPid=100,TargetPid=900;
  public long Target,ForegroundBefore,ForegroundAfterCalls,ForegroundAfterWait;
  public bool AttachAttempted=true,AttachReturned=true,BringReturned=true,ForegroundReturned=true,DetachAttempted=true,DetachReturned=true;
  public int? AttachError,BringError,DetachError;
  public double WaitMs;public string Outcome="pending";
 }
 public static long Foreground=5;public static int Reads,Activations,Shows;
 public static bool Enabled=true,Iconic=false,Moves=true,ReturnForeground=true,DropAfterFirst=false;
 public static IntPtr GetForegroundWindow(){Reads++;if(DropAfterFirst&&Reads==2)Foreground=5;return new IntPtr(Foreground);}
 public static bool IsWindowEnabled(IntPtr h){return Enabled;}
 public static bool IsIconic(IntPtr h){return Iconic;}
 public static bool ShowWindow(IntPtr h,int mode){Shows++;return true;}
 public static ActivationReport Activate(IntPtr h){Activations++;ActivationReport r=new ActivationReport();r.Target=h.ToInt64();r.ForegroundBefore=Foreground;r.ForegroundReturned=ReturnForeground;r.BringReturned=false;r.BringError=42;r.DetachReturned=false;r.DetachError=43;if(Moves)Foreground=h.ToInt64();r.ForegroundAfterCalls=Foreground;return r;}
 public static void Reset(){Foreground=5;Reads=Activations=Shows=0;Enabled=true;Iconic=false;Moves=true;ReturnForeground=true;DropAfterFirst=false;}
}
'@
$script:deadlineChecks=0;$script:expireFinal=$false
function AssertDeadline{$script:deadlineChecks++;if($script:expireFinal -and $script:deadlineChecks -gt 1){throw 'Fixture deadline expired'}}
Invoke-Expression $focus
$cases=New-Object 'System.Collections.Generic.List[string]'
function Check([bool]$value,[string]$message){if(!$value){throw $message}}
function Execute([bool]$require=$false){
 $script:deadlineChecks=0;$script:focusDiagnostics=[pscustomobject]@{Outcome='old_job'}
 Invoke-Expression $reset
 $result=@{ok=$false}
 try{FocusTarget ([IntPtr]99) $require;$result.ok=$true}catch{Invoke-Expression $catch}
 Invoke-Expression $publish
 return ($result|ConvertTo-Json -Depth 8 -Compress|ConvertFrom-Json)
}
[TravelerDesktop]::Reset();$r=Execute
Check $r.ok 'Foreground success rejected'
Check ($r.focusDiagnostics.Outcome -ceq 'foreground_confirmed') 'Missing confirmed outcome'
Check ($r.focusDiagnostics.Target -eq 99 -and $r.focusDiagnostics.ForegroundAfterWait -eq 99) 'Exact post-wait handles lost'
Check ($r.focusDiagnostics.WorkerThread -eq 1 -and $r.focusDiagnostics.ForegroundThread -eq 2 -and $r.focusDiagnostics.TargetThread -eq 9 -and $r.focusDiagnostics.ForegroundPid -eq 100 -and $r.focusDiagnostics.TargetPid -eq 900) 'Thread/PID diagnostic fields lost'
Check ($r.focusDiagnostics.BringError -eq 42 -and $r.focusDiagnostics.DetachError -eq 43 -and !$r.focusDiagnostics.BringReturned -and !$r.focusDiagnostics.DetachReturned) 'Native return/error fields lost in success JSON'
$cases.Add('success_fields_serialized')
[TravelerDesktop]::Reset();[TravelerDesktop]::Moves=$false;$r=Execute
Check (!$r.ok -and $r.error -ceq 'Target did not become foreground') 'Wrong activation failure'
Check ($r.focusDiagnostics.Outcome -ceq 'activation_not_confirmed' -and $r.focusDiagnostics.ForegroundAfterWait -eq 5) 'Failure fields lost'
Check ($r.focusDiagnostics.WaitMs -ge 350 -and $r.focusDiagnostics.WaitMs -le 2000) 'Bounded wait evidence invalid'
$cases.Add('failure_fields_retained_after_catch')
[TravelerDesktop]::Reset();[TravelerDesktop]::ReturnForeground=$false;$r=Execute
Check ($r.ok -and !$r.focusDiagnostics.ForegroundReturned -and $r.focusDiagnostics.Outcome -ceq 'foreground_confirmed') 'Boolean return mistaken for actual foreground'
$cases.Add('false_return_actual_confirmation')
[TravelerDesktop]::Reset();[TravelerDesktop]::Foreground=99;$r=Execute
Check ($r.ok -and $null -eq $r.PSObject.Properties['focusDiagnostics'] -and [TravelerDesktop]::Activations -eq 0) 'Old job diagnostic leaked'
$cases.Add('already_foreground_has_no_stale_diagnostic')
[TravelerDesktop]::Reset();$r=Execute $true
Check (!$r.ok -and $r.error -match 'lease lost' -and [TravelerDesktop]::Activations -eq 0) 'Required foreground silently activated'
Check ($null -eq $r.PSObject.Properties['focusDiagnostics']) 'Rejected job inherited diagnostic'
$cases.Add('required_foreground_lost_no_activation')
[TravelerDesktop]::Reset();[TravelerDesktop]::Foreground=99;[TravelerDesktop]::DropAfterFirst=$true;$r=Execute $true
Check (!$r.ok -and $r.error -match 'lease lost' -and [TravelerDesktop]::Activations -eq 0) 'Foreground race caused forbidden refocus'
$cases.Add('required_foreground_race_no_activation')
[TravelerDesktop]::Reset();[TravelerDesktop]::Enabled=$false;$r=Execute
Check (!$r.ok -and $r.error -match 'modal dialog' -and [TravelerDesktop]::Activations -eq 0) 'Disabled target activated'
$cases.Add('disabled_target_no_activation')
[TravelerDesktop]::Reset();[TravelerDesktop]::Iconic=$true;$r=Execute
Check ($r.ok -and [TravelerDesktop]::Shows -eq 1 -and [TravelerDesktop]::Activations -eq 1) 'Minimized owned target restoration changed'
$cases.Add('minimized_target_restore')
[TravelerDesktop]::Reset();$script:expireFinal=$true;$r=Execute;$script:expireFinal=$false
Check (!$r.ok -and $r.error -ceq 'Fixture deadline expired' -and $r.focusDiagnostics.Outcome -ceq 'foreground_confirmed') 'Final deadline failure discarded activation receipt'
$cases.Add('final_deadline_error_keeps_activation_fields')
@{schemaVersion=1;cases=$cases.Count;caseNames=@($cases);workerSHA256=(Get-FileHash -LiteralPath $WorkerPath -Algorithm SHA256).Hash.ToLowerInvariant();actualFocusTargetExecuted=$true;actualJobResetCatchPublicationExecuted=$true;activationBoundaryMocked=$true;deadlineBoundaryMocked=$true;nativeOSActivationVerified=$false;editorLaunched=$false;inputInjected=$false;windowsWritesPerformed=$false}|ConvertTo-Json -Depth 6 -Compress

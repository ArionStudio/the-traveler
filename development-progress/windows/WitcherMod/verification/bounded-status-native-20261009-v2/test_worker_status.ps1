param([string]$Worker = (Join-Path $PSScriptRoot 'worker.ps1'))
# Run in a fresh PowerShell process. Only actual read-only worker functions are
# loaded; all process/window APIs below are mocks, with no P/Invoke or worker loop.
$ErrorActionPreference='Stop'
$tokens=$null;$parseErrors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($Worker,[ref]$tokens,[ref]$parseErrors)
if($parseErrors.Count){throw 'Worker failed PowerShell parsing'}
foreach($name in @('EditorProcessRow','EditorProcessRows','WindowRows','StatusRows')){
 $functions=@($ast.FindAll({param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst]},$true)|Where-Object {$_.Name -eq $name})
 if($functions.Count -gt 1){throw ('Duplicate worker function: '+$name)}
 if($functions.Count){Invoke-Expression $functions[0].Extent.Text}
}
Add-Type -TypeDefinition @'
using System;
public class TravelerDesktop {
 public struct RECT {public int Left,Top,Right,Bottom;}
 public static bool Alive=true,RectValid=true,OwnerChanges=false;
 public static int OwnerCalls=0;
 public static long[] Windows(){return new long[]{9};}
 public static int Owner(IntPtr h){OwnerCalls++;return OwnerChanges && OwnerCalls>1?99:42;}
 public static bool IsWindow(IntPtr h){return Alive;}
 public static bool GetWindowRect(IntPtr h,ref RECT r){r.Left=0;r.Top=0;r.Right=100;r.Bottom=100;return RectValid;}
 public static string Title(IntPtr h){return "traveler_automation";}
 public static bool IsWindowEnabled(IntPtr h){return true;}
 public static bool IsIconic(IntPtr h){return false;}
}
'@
function Get-Process {
 [CmdletBinding()]param([string]$Name,[int]$Id)
 if($PSBoundParameters.ContainsKey('Id')){return $script:byId}
 return $script:processList
}
function Assert($condition,$message){if(!$condition){throw $message}}
function Reset {
 [TravelerDesktop]::Alive=$true;[TravelerDesktop]::RectValid=$true;[TravelerDesktop]::OwnerChanges=$false;[TravelerDesktop]::OwnerCalls=0
 $script:byId=$null;$script:processList=@()
}
function MakeProcess($started){return [pscustomobject]@{Id=42;ProcessName='editor';SessionId=1;StartTime=$started;HasExited=$false}}
$started=[DateTime]::Parse('2026-10-08T04:16:24.7671458Z').ToUniversalTime()
$checks=0
Reset;$script:byId=MakeProcess $null
$rows=@(WindowRows)
Assert ($rows.Count -eq 0) 'Null StartTime must skip disappeared window process without throwing';$checks++
Reset;$script:byId=MakeProcess $started;$script:byId.HasExited=$true
Assert (@(WindowRows).Count -eq 0) 'Exited process must not produce a window row';$checks++
Reset;$script:byId=MakeProcess $started
$script:byId.PSObject.Properties.Remove('StartTime');$script:byId|Add-Member ScriptProperty StartTime {throw 'Process exited while reading StartTime'}
Assert (@(WindowRows).Count -eq 0) 'StartTime getter race must be contained';$checks++
Reset;$script:byId=MakeProcess $started;$script:byId.ProcessName='other'
Assert (@(WindowRows).Count -eq 0) 'Non-editor process must not be adopted';$checks++
Reset;$script:byId=MakeProcess $started;$script:processList=@($script:byId)
$snapshot=StatusRows
Assert ($snapshot.windows.Count -eq 1 -and $snapshot.editorProcesses.Count -eq 1) 'Stable editor status must retain both rows'
Assert ($snapshot.windows[0].startedUtc -eq $started.ToString('o')) 'Exact process start must be preserved';$checks++
Reset;$script:byId=MakeProcess $started;$snapshot=StatusRows
Assert ($snapshot.windows.Count -eq 0 -and $snapshot.editorProcesses.Count -eq 0) 'Fresh absent editor snapshot must discard earlier window row';$checks++
Reset;$script:byId=MakeProcess $started;$script:processList=@(MakeProcess ($started.AddSeconds(1)));$snapshot=StatusRows
Assert ($snapshot.windows.Count -eq 0 -and $snapshot.editorProcesses.Count -eq 1) 'PID reuse must not attach an old window identity to new start';$checks++
Reset;$script:byId=MakeProcess $started;$script:processList=@(MakeProcess $null);$snapshot=StatusRows
Assert ($snapshot.windows.Count -eq 0 -and $snapshot.editorProcesses.Count -eq 0) 'Fresh nullable process StartTime must not throw or retain stale window';$checks++
Reset;$script:byId=MakeProcess $started;[TravelerDesktop]::Alive=$false
Assert (@(WindowRows).Count -eq 0) 'Destroyed native window must not be published';$checks++
Reset;$script:byId=MakeProcess $started;[TravelerDesktop]::OwnerChanges=$true
Assert (@(WindowRows).Count -eq 0) 'Changed native window owner must not be published';$checks++
Reset;$script:byId=MakeProcess $started;[TravelerDesktop]::RectValid=$false
Assert (@(WindowRows).Count -eq 0) 'Unreadable native window rectangle must not produce a row';$checks++
Reset;$script:byId=MakeProcess $started
$script:reads=0;$script:byId.PSObject.Properties.Remove('HasExited');$script:byId|Add-Member ScriptProperty HasExited {$script:reads++;return $script:reads -gt 1}
Assert (@(WindowRows).Count -eq 0) 'Process exit after metadata read must be contained';$checks++
[pscustomobject]@{checks=$checks;passed=$true;actualWorkerFunctionsLoaded=$true;workerLoopExecuted=$false;windowsInput=$false;nativeWindowCalls=$false}|ConvertTo-Json -Compress

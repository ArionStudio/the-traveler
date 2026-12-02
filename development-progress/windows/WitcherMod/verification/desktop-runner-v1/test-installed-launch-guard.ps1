param([Parameter(Mandatory=$true)][string]$WorkerPath)
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Worker PowerShell parse failed'}
$functions=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'AssertInstalledLaunchSafe'},$true))
if($functions.Count -ne 1){throw 'Exact installed launch guard required'}
Invoke-Expression $functions[0].Extent.Text
$script:mode='absent';$script:observed=$null
function Test-Path {
 [CmdletBinding()]param([string]$LiteralPath)
 $script:observed=$LiteralPath
 if($script:mode -eq 'error'){throw 'Mock native path observation failed'}
 return $script:mode -eq 'present'
}
AssertInstalledLaunchSafe
if($script:observed -cne 'C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/scripts/local/travelerprobes/traveler_isolated_persistence.ws'){throw 'Unexpected probe boundary'}
foreach($mode in @('present','error')){
 $script:mode=$mode;$rejected=$false
 try{AssertInstalledLaunchSafe}catch{$rejected=$true}
 if(!$rejected){throw "Unsafe installed launch admitted: $mode"}
}
$source=[IO.File]::ReadAllText($WorkerPath)
if($source -notmatch "'launch'\s*\{AssertInstalledLaunchSafe;"){throw 'Guard must be first in installed launch branch'}
@{schemaVersion=1;actualGuardExecuted=$true;cases=3;probeAbsentAccepted=$true;probePresentRejected=$true;nativeObservationFailureRejected=$true;launchBranchGuardFirst=$true;editorLaunched=$false;inputInjected=$false}|ConvertTo-Json -Compress

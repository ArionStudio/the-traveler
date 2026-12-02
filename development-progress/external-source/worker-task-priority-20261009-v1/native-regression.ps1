$ErrorActionPreference='Stop'
$checks=0
function Assert($v,$message){if(!$v){throw $message};$script:checks++}
function Get-ScheduledTask { param($TaskName,$ErrorAction)
 if($script:forceMissing){return $null};if(!$script:stored){return $null}
 [pscustomobject]@{Settings=[pscustomobject]@{Priority=$script:stored.Priority;ExecutionTimeLimit=$script:stored.ExecutionTimeLimit;MultipleInstances=$script:stored.MultipleInstances;AllowDemandStart=$script:stored.AllowDemandStart};Actions=$script:actions;Principal=$script:principal;Triggers=$script:triggers}
}
function New-ScheduledTaskAction {param($Execute,$Argument);[pscustomobject]@{Execute=$Execute;Argument=$Argument}}
function New-ScheduledTaskPrincipal {param($UserId,$LogonType,$RunLevel);[pscustomobject]@{UserId=$UserId;LogonType=$LogonType;RunLevel=$RunLevel}}
function New-ScheduledTaskSettingsSet {param([int]$Priority=7,$ExecutionTimeLimit,$MultipleInstances);[pscustomobject]@{Priority=$Priority;ExecutionTimeLimit=$ExecutionTimeLimit;MultipleInstances=$MultipleInstances;AllowDemandStart=$true}}
function Register-ScheduledTask {param($TaskName,$Action,$Principal,$Settings);$script:registered++;$script:stored=$Settings;$script:actions=$Action;$script:principal=$Principal}
function Set-ScheduledTask {param($TaskName,$Settings);$script:updated++;if(!$script:ignoreUpdate){$script:stored=$Settings}}
function Reset { $script:stored=$null;$script:registered=0;$script:updated=0;$script:forceMissing=$false;$script:ignoreUpdate=$false;$script:actions='original-action';$script:principal='original-principal';$script:triggers='original-trigger' }

$sourceSHA='2692c9f27794b1f57b0a8625c891815ec9a82b995b3007074fbd56be5e29c999'
$code=@'
$existing=Get-ScheduledTask -TaskName 'TravelerPersistentDesktopV1' -ErrorAction SilentlyContinue;
if(!$existing){
 $a=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoLogo -NoProfile -STA -WindowStyle Hidden -File C:\WitcherMod\verification\desktop-runner-v1\worker.ps1';
 $p=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited;
 $s=New-ScheduledTaskSettingsSet -Priority 4 -ExecutionTimeLimit (New-TimeSpan -Hours 8) -MultipleInstances IgnoreNew;
 Register-ScheduledTask -TaskName 'TravelerPersistentDesktopV1' -Action $a -Principal $p -Settings $s|Out-Null
}else{
 $s=$existing.Settings;$s.Priority=4;
 Set-ScheduledTask -TaskName 'TravelerPersistentDesktopV1' -Settings $s|Out-Null
};
$verified=Get-ScheduledTask -TaskName 'TravelerPersistentDesktopV1';
if(!$verified -or [int]$verified.Settings.Priority -ne 4){throw 'Worker task priority readback mismatch'};

'@

Reset
Invoke-Expression $code
Assert ($stored.Priority -eq 4) 'New task priority'
Assert ($registered -eq 1 -and $updated -eq 0) 'New registration exactly once'
Assert ($principal.LogonType -eq 'Interactive' -and $principal.RunLevel -eq 'Limited') 'Original interactive principal'
Assert ($actions.Argument -match '\\WitcherMod\\verification\\desktop-runner-v1\\worker.ps1') 'Fixed original action'
Reset
$stored=[pscustomobject]@{Priority=7;ExecutionTimeLimit='PT8H';MultipleInstances='IgnoreNew';AllowDemandStart=$false}
Invoke-Expression $code
Assert ($stored.Priority -eq 4) 'Existing priority updated'
Assert ($updated -eq 1 -and $registered -eq 0) 'Existing task not re-registered'
Assert ($stored.ExecutionTimeLimit -eq 'PT8H' -and $stored.MultipleInstances -eq 'IgnoreNew' -and !$stored.AllowDemandStart) 'Other settings preserved'
Assert ($actions -eq 'original-action' -and $principal -eq 'original-principal' -and $triggers -eq 'original-trigger') 'Action principal trigger preserved'
Reset
$stored=[pscustomobject]@{Priority=7;ExecutionTimeLimit='PT8H';MultipleInstances='IgnoreNew';AllowDemandStart=$false};$ignoreUpdate=$true
$failed=$false;try{Invoke-Expression $code}catch{$failed=$_.Exception.Message -match 'priority readback mismatch'}
Assert $failed 'Ignored update rejects actual readback'
@{checks=$checks;passed=$true;realTasksChanged=$false;sourceSHA256=$sourceSHA}|ConvertTo-Json -Compress

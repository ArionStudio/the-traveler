param([Parameter(Mandatory=$true)][string]$WorkerPath)
# Execute only actual pure config guards. No worker loop, Win32, files, or input.
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Worker parse failed'}
foreach($name in @('InputInteger','RelaunchRelative','RelaunchSameFiles','RelaunchOverlays','RelaunchConfig')){
 $definitions=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq $name},$true))
 if($definitions.Count -ne 1){throw 'Exact extracted definition required'}
 Invoke-Expression $definitions[0].Extent.Text
}
$shared=@('bin/config/base/the_traveler_shared.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_shared.xml')
$library=@('bin/config/base/the_traveler_library.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_library.xml')
function Row($path){return [pscustomobject]@{path=$path;sha256=('a'*64);bytes=[long]7;regular=$true;reparsePoint=$false}}
$presets=@('bin/config/base/the_traveler_presets.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_presets.xml')
$branchPlans=@('bin/config/base/the_traveler_branch_plans.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_branch_plans.xml')
$runCopies=@('bin/config/base/the_traveler_run_copies.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_run_copies.xml')
$all=@($shared+$library+$presets+$branchPlans+$runCopies|ForEach-Object{Row $_})
function Spec($rows){return [pscustomobject]@{runtimeRoot='C:/owned/runtime';runtimeOverlays=@($rows);configFiles=@($all)}}
$checks=New-Object Collections.Generic.List[string]
function Accept($name,$spec){RelaunchOverlays $spec;$checks.Add($name)}
function Reject($name,$spec){$rejected=$false;try{RelaunchOverlays $spec}catch{$rejected=$true};if(!$rejected){throw ('Invalid overlay accepted: '+$name)};$checks.Add($name)}
Accept 'none' (Spec @());Accept 'shared pair' (Spec @($all[0],$all[1]));Accept 'shared and library' (Spec @($all[0],$all[1],$all[2],$all[3]));Accept 'all six' (Spec @($all[0],$all[1],$all[2],$all[3],$all[4],$all[5]));Accept 'all eight' (Spec @($all[0],$all[1],$all[2],$all[3],$all[4],$all[5],$all[6],$all[7]));Accept 'all ten' (Spec $all)
Accept 'shuffled exact ten' (Spec @($all[9],$all[8],$all[7],$all[6],$all[5],$all[4],$all[3],$all[2],$all[1],$all[0]))
Reject 'nine files' (Spec @($all[0],$all[1],$all[2],$all[3],$all[4],$all[5],$all[6],$all[7],$all[8]))
Reject 'run capture pair without branches' (Spec @($all[0],$all[1],$all[2],$all[3],$all[4],$all[5],$all[8],$all[9]))
Reject 'run capture pair alone' (Spec @($all[8],$all[9]))
Accept 'shuffled exact eight' (Spec @($all[7],$all[6],$all[5],$all[4],$all[3],$all[2],$all[1],$all[0]))
Reject 'seven files' (Spec @($all[0],$all[1],$all[2],$all[3],$all[4],$all[5],$all[6]))
Reject 'branch pair without presets' (Spec @($all[0],$all[1],$all[2],$all[3],$all[6],$all[7]))
Reject 'branch pair alone' (Spec @($all[6],$all[7]))
Reject 'substituted eight' (Spec @($all[0],$all[1],$all[2],$all[3],$all[4],$all[5],$all[6],(Row 'bin/config/base/foreign.ini')))
Reject 'library without shared' (Spec @($all[2],$all[3]))
Reject 'presets without shared and library' (Spec @($all[4],$all[5]))
Reject 'shared and presets without library' (Spec @($all[0],$all[1],$all[4],$all[5]))
Reject 'five files' (Spec @($all[0],$all[1],$all[2],$all[3],$all[4]))
Reject 'library and presets without shared' (Spec @($all[2],$all[3],$all[4],$all[5]))
Reject 'singleton' (Spec @($all[0]));Reject 'three files' (Spec @($all[0],$all[1],$all[2]))
Reject 'mixed pairs' (Spec @($all[0],$all[2]));Reject 'duplicate' (Spec @($all[0],$all[0]))
Reject 'foreign path' (Spec @($all[0],(Row 'bin/config/base/foreign.ini')))
$s=Spec $all;$s.runtimeOverlays=$s.runtimeOverlays|ConvertTo-Json -Depth 5|ConvertFrom-Json;$s.runtimeOverlays[8].path=$s.runtimeOverlays[8].path.ToUpperInvariant();Reject 'case alias' $s
foreach($mutation in @('hash','bytes','booleanBytes','reparse','regular','missingPin')){
 $s=Spec $all;$s=$s|ConvertTo-Json -Depth 6|ConvertFrom-Json
 switch($mutation){
  'hash'{$s.runtimeOverlays[8].sha256='b'*64}
  'bytes'{$s.runtimeOverlays[8].bytes=[long]8}
  'booleanBytes'{$s.runtimeOverlays[8].bytes=$true}
  'reparse'{$s.runtimeOverlays[8].reparsePoint=$true}
  'regular'{$s.runtimeOverlays[8].regular=$false}
  'missingPin'{$s.configFiles=@($s.configFiles[0],$s.configFiles[1],$s.configFiles[2],$s.configFiles[3],$s.configFiles[4],$s.configFiles[5],$s.configFiles[6],$s.configFiles[7],$s.configFiles[9])}
 }
 Reject $mutation $s
}
$script:treeCalls=0
function RelaunchTree($path){$script:treeCalls++;$group=$path.Substring('C:/owned/runtime/'.Length);$rows=@($all|Where-Object{$_.path.StartsWith($group+'/')}|ForEach-Object{[pscustomobject]@{path=$_.path.Substring($group.Length+1);sha256=$_.sha256;bytes=$_.bytes;regular=$true;reparsePoint=$false}});return @{files=$rows}}
RelaunchConfig (Spec $all);if($script:treeCalls -ne 2){throw 'Both config groups must be verified'};$checks.Add('actual config guard delegates complete inventory')
$script:treeCalls=0;$rejected=$false;try{RelaunchConfig (Spec @($all[2],$all[3]))}catch{$rejected=$true}
if(!$rejected -or $script:treeCalls -ne 0){throw 'Invalid declaration reached native inventory'};$checks.Add('invalid declaration rejected before inventory')
@{schemaVersion=1;cases=$checks.Count;checks=@($checks.ToArray());workerSHA256=(Get-FileHash -LiteralPath $WorkerPath -Algorithm SHA256).Hash.ToLowerInvariant();actualExtractedGuardExecuted=$true;nativeRuntimeFilesystemAccessed=$false;processEnumerationPerformed=$false;configInventoryMocked=$true;editorLaunched=$false;inputInjected=$false}|ConvertTo-Json -Depth 5 -Compress

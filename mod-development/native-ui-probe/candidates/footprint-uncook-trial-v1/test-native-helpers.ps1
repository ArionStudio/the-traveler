param([string]$Script,[string]$TestRoot)
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($Script,[ref]$tokens,[ref]$errors)
if(@($errors).Count){throw ('Parser error: '+$errors[0].Message)}
# PS5 ConvertFrom-Json writes an array as one pipeline object. Reproduce that
# boundary and execute the ACTUAL rows assignment, plus the archived old form.
$assignments=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$rows'},$true))
if($assignments.Count -ne 1){throw 'Exact input rows assignment required'}
function ConvertFrom-Json {[CmdletBinding()]param([Parameter(ValueFromPipeline=$true)]$InputObject)process{$values=[object[]]@([pscustomobject]@{path='left'},[pscustomobject]@{path='right'});$PSCmdlet.WriteObject($values,$false)}}
function Get-Content {[CmdletBinding()]param([string]$LiteralPath,[switch]$Raw)'[]'}
$root=$TestRoot;$assignment=$assignments[0].Extent.Text;Invoke-Expression $assignment
if($rows.Count -ne 2 -or $rows[0] -is [array] -or $rows[1].path -cne 'right'){throw 'PS5 no-enumerate array must unwrap'}
$old=$assignment.Replace('$rows=@((', '$rows=@(');$old=$old.Substring(0,$old.Length-1);Invoke-Expression $old
if($rows.Count -ne 1 -or $rows[0] -isnot [array]){throw 'Original PS5 input rejection must reproduce'}
Remove-Item Function:ConvertFrom-Json;Remove-Item Function:Get-Content
$definitions=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.FunctionDefinitionAst]},$true))
foreach($name in @('Deadline','NoReparse','Regular','Hash','NewJSON','Inventory','SameRows')){
 $found=@($definitions|Where-Object Name -CEQ $name);if($found.Count -ne 1){throw 'Exact helper required'};Invoke-Expression $found[0].Extent.Text
}
$deadline=[DateTime]::UtcNow.AddMinutes(1)
[void][IO.Directory]::CreateDirectory($TestRoot)
$files=$TestRoot+'/files';[void][IO.Directory]::CreateDirectory($files)
[IO.File]::WriteAllBytes($files+'/left.xbm',[byte[]](1,2,3));[IO.File]::WriteAllBytes($files+'/right.xbm',[byte[]](4,5,6))
$rows=@(Inventory $files @('left.xbm','right.xbm'));if($rows.Count -ne 2 -or $rows[0].path -cne 'left.xbm'){throw 'Inventory ordering'}
SameRows $rows @(Inventory $files @('left.xbm','right.xbm'))
function Reject($action,$message){$rejected=$false;try{&$action}catch{if($_.Exception.Message -like '*'+$message+'*'){$rejected=$true}else{throw}};if(!$rejected){throw 'Expected rejection'}}
[IO.File]::WriteAllBytes($files+'/extra',[byte[]](9));Reject {Inventory $files @('left.xbm','right.xbm')} 'Unexpected output membership';[IO.File]::Delete($files+'/extra')
[IO.File]::WriteAllBytes($files+'/left.xbm',[byte[]](7,8,9));Reject {SameRows $rows @(Inventory $files @('left.xbm','right.xbm'))} 'Output changed'
[IO.File]::WriteAllBytes($files+'/large.xbm',[byte[]]::new(4194305));Reject {Inventory $files @('left.xbm','right.xbm','large.xbm')} 'File bound exceeded';[IO.File]::Delete($files+'/large.xbm')
NewJSON ($TestRoot+'/receipt.json') ([pscustomobject]@{ready=$true});Reject {NewJSON ($TestRoot+'/receipt.json') @{ready=$false}} 'already exists'

$wide=$TestRoot+'/wide';[void][IO.Directory]::CreateDirectory($wide)
for($i=0;$i -lt 100;$i++){[void][IO.Directory]::CreateDirectory($wide+'/'+$i)}
Reject {Inventory $wide @()} 'Queued directory bound exceeded'
$target=$TestRoot+'/actual';[void][IO.Directory]::CreateDirectory($target)
[void](New-Item -ItemType SymbolicLink -Path ($TestRoot+'/link') -Target $target)
Reject {NewJSON ($TestRoot+'/link/receipt.json') @{ready=$true}} 'Reparse ancestor rejected'
if(Test-Path -LiteralPath ($target+'/receipt.json')){throw 'Reparse publication wrote a file'}

# Execute the exact function body with a controlled post-Flush clock crossing.
$publication=(@($definitions|Where-Object Name -CEQ 'NewJSON'))[0].Extent.Text
$script:deadlineCalls=0
function Deadline {$script:deadlineCalls++;if($script:deadlineCalls -ge 2){throw 'Uncook trial cutoff expired'}}
Reject {NewJSON ($TestRoot+'/late.json') @{ready=$true}} 'cutoff expired'
if(!(Test-Path -LiteralPath ($TestRoot+'/late.json')) -or $script:deadlineCalls -ne 2){throw 'Final publication clock fence missing'}
# Omission control: removing the final Deadline would silently accept the late receipt.
$bad=$publication.Replace('};Deadline}','}}').Replace('function NewJSON','function BadNewJSON')
Invoke-Expression $bad;$script:deadlineCalls=0;BadNewJSON ($TestRoot+'/omitted-fence.json') @{ready=$true}
if($script:deadlineCalls -ne 1){throw 'Publication omission control'}
'PASS 12 actual PowerShell helper checks'

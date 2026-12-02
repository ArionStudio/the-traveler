param([string]$WorkerPath=(Join-Path $PSScriptRoot 'worker.ps1'))
# Parse real worker; execute only its extracted typing helper/action against a
# fake key translator and sink. No worker loop, Windows API, focus or input.
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw ($errors|Out-String)}
$definitions=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'ConsoleKeyPlan'},$true))
if($definitions.Count -ne 1){throw 'Exact typing helper missing'}
Invoke-Expression $definitions[0].Extent.Text
$source=Get-Content -LiteralPath $WorkerPath -Raw
$match=[regex]::Match($source,"(?s)     'typekeys' \{(.*?)\n     \}\n     'text' ")
if(!$match.Success){throw 'Exact typing action missing'}
$action=[scriptblock]::Create($match.Groups[1].Value)
Add-Type @'
public static class TravelerDesktop {
 public static int Calls=0,Keys=0; public static char Reject='\0';
 public static int VkKeyScan(char c) { Calls++; return c==Reject?-1:(c=='"'?0x1DE:(int)c); }
 public static void Key(int key,bool up) { Keys++; }
}
'@
function Target($job){$script:targets++;return 1}
function FocusInput($job,$h){$script:focuses++}
function AssertForeground($h){}
function Start-Sleep($Milliseconds){}
$script:cases=0
function Run($text,[bool]$valid,[char]$reject=[char]0){
 [TravelerDesktop]::Calls=0;[TravelerDesktop]::Keys=0;[TravelerDesktop]::Reject=$reject
 $script:targets=0;$script:focuses=0;$job=@{text=$text};$result=@{};$passed=$true
 try{& $action}catch{$passed=$false}
 if($passed -ne $valid){throw ('Unexpected typing verdict for '+$text)}
 if(!$valid -and ($script:targets -ne 0 -or $script:focuses -ne 0 -or [TravelerDesktop]::Keys -ne 0 -or $result.inputValidationRejected -ne $true -or $result.inputAttempted -ne $false -or $result.inputDispatched -ne $false)){throw 'Invalid full command had side effects'}
 if($valid -and ($result.inputDispatched -ne $true -or [TravelerDesktop]::Calls -ne $text.Length -or $script:focuses -ne 1 -or [TravelerDesktop]::Keys -lt 2*$text.Length)){throw 'Valid command did not type exactly one complete plan'}
 $script:cases++
}
Run 'traveler_isolated_persistence_arm(106004,206001,"568ae3db125749a98cd6387147e5eaf9","67e362edfe1c796280a35354f438b6856b932610603146e7107b4d0c26ce4d24",-1)' $true
Run ('a'*160) $true
Run ('a'*161) $false
Run "x`n" $false
Run "x`r" $false
Run "x`t" $false
Run "f('x')" $false
Run 'x;quit' $false
Run ([string][char]0x201c) $false
Run '' $false
Run $null $false
Run 'abcZ' $false 'Z'
@{cases=$script:cases;actualWorkerTypingBranchExecuted=$true;nativeKeyboardAndFocusMocked=$true;inputInjected=$false}|ConvertTo-Json -Compress

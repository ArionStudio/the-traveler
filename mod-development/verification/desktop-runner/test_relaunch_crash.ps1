param([Parameter(Mandatory=$true)][string]$WorkerPath,[Parameter(Mandatory=$true)][string]$SpecPath)
# Native read-only regression over the exact recorded WER. No worker main loop,
# launch, GUI, input, installed-tree write, or personal profile access.
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Worker parse failed'}
$script:cutoff=[DateTime]::UtcNow.AddSeconds(60)
function AssertDeadline{if([DateTime]::UtcNow -ge $script:cutoff){throw 'Native read-only crash test deadline expired'}}
foreach($name in @('InputInteger','IsolatedNoReparse','RelaunchWERValue','RelaunchNativeCrash')){
 $definitions=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq $name},$true))
 if($definitions.Count -ne 1){throw 'Exact extracted worker definition required'}
 Invoke-Expression $definitions[0].Extent.Text
}
$source=Get-Content -LiteralPath $SpecPath -Raw -Encoding UTF8
$baseline=$source|ConvertFrom-Json
if($baseline.priorTermination -cne 'native_crash'){throw 'Exact distinct native crash spec required'}
function RunGuard($spec){RelaunchNativeCrash $spec $spec.previousSession $spec.previousProcess}
RunGuard $baseline;$cases=1
foreach($change in @('badHash','badSize','wrongPath','wrongApp','wrongTime','wrongException','duplicateCorrelation','normalClose','forced','unverified')){
 $spec=$source|ConvertFrom-Json
 switch($change){
  'badHash'{$spec.nativeCrash.wer.sha256='0'*64}
  'badSize'{$spec.nativeCrash.wer.bytes=[long]($spec.nativeCrash.wer.bytes+2)}
  'wrongPath'{$spec.nativeCrash.wer.path='C:/Users/user/Documents/The Witcher 3/Report.wer'}
  'wrongApp'{$spec.nativeCrash.wer.appPath='C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3 REDkit\bin\x64_RedKit\editor.exe'}
  'wrongTime'{$spec.nativeCrash.wer.eventTime='1'}
  'wrongException'{$spec.nativeCrash.wer.exceptionCode='00000000'}
  'duplicateCorrelation'{$spec.nativeCrash.wer.pidCorrelation='guessed_pid'}
  'normalClose'{$spec.nativeCrash.cleanCloseVerified=$true}
  'forced'{$spec.nativeCrash.forcedTermination=$true}
  'unverified'{$spec.nativeCrash.nativeCrashVerified=$false}
 }
 $rejected=$false;try{RunGuard $spec}catch{$rejected=$true}
 if(!$rejected){throw ('Native crash guard admitted invalid evidence: '+$change)}
 $cases++
}
RunGuard $baseline;$cases++
AssertDeadline
@{schemaVersion=1;cases=$cases;actualWorkerCrashGuardExecuted=$true;actualPinnedNativeWERRead=$true;normalCloseClaimed=$false;workerSHA256=(Get-FileHash -LiteralPath $WorkerPath -Algorithm SHA256).Hash.ToLowerInvariant();specSHA256=(Get-FileHash -LiteralPath $SpecPath -Algorithm SHA256).Hash.ToLowerInvariant();editorLaunched=$false;inputInjected=$false;windowsWritesPerformed=$false;personalProfileAccessed=$false}|ConvertTo-Json -Compress

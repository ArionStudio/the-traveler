param(
 [Parameter(Mandatory=$true)][string]$WorkerPath,
 [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{32}$')][string]$OperationId
)
# Execute only the extracted function and pure hash/ancestry/size dependencies.
# No worker initialization, process start, GUI, input, profile, or save access.
# Tiny fixtures stay in a NEW owned verification folder for inspection.
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($WorkerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Worker PowerShell parse failed'}
function SourceFunction([string]$name){
 $found=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
 if($found.Count -ne 1){throw ('Exactly one worker function required: '+$name)}
 return $found[0].Extent.Text
}
$script:cutoff=[DateTime]::UtcNow.AddSeconds(30)
function AssertDeadline{if([DateTime]::UtcNow -ge $script:cutoff){throw 'Native fixture deadline expired'}}
foreach($name in @('InputInteger','IsolatedNoReparse','IsolatedHash','RelaunchCritical')){Invoke-Expression (SourceFunction $name)}
$fixed="@((`$spec.runtimeRoot+'/bin/gameconf.cfg'),`$spec.gameconfSHA256,`$spec.gameconfBytes)"
$old="@(`$spec.runtimeRoot+'/bin/gameconf.cfg',`$spec.gameconfSHA256,`$spec.gameconfBytes)"
$current=SourceFunction 'RelaunchCritical'
if(!$current.Contains($fixed) -or $current.Contains($old)){throw 'Exact minimal tuple fix required'}
$prior=$current.Replace($fixed,$old).Replace('function RelaunchCritical(','function RelaunchCriticalBeforeFix(')
Invoke-Expression $prior
$root='C:/WitcherMod/verification/desktop-runner-v1/isolation-fixtures/relaunch-critical-'+$OperationId
IsolatedNoReparse $root
if([IO.File]::Exists($root) -or [IO.Directory]::Exists($root)){throw 'Fresh native fixture operation required; no replay'}
[IO.Directory]::CreateDirectory($root+'/bin/x64_RedKit')|Out-Null
$exe=$root+'/bin/x64_RedKit/editor.exe';$config=$root+'/bin/gameconf.cfg'
[IO.File]::WriteAllBytes($exe,[byte[]]@(1,2,3))
$original='r4 {'+"`r`n"+' title "TheTraveler-Verification-'+$OperationId+'"'+"`r`n"+'}'+"`r`n"
[IO.File]::WriteAllText($config,$original,(New-Object Text.UTF8Encoding($false)))
$spec=[pscustomobject]@{operationId=$OperationId;runtimeRoot=$root;executable=$exe;executableSHA256=(IsolatedHash $exe 1073741824);executableBytes=[long]3;gameconfSHA256=(IsolatedHash $config 1073741824);gameconfBytes=[long]([IO.FileInfo]$config).Length}
function ExpectRejected([scriptblock]$operation,[string]$expected){
 $rejected=$false
 try{& $operation}catch{if($_.Exception.Message -cne $expected){throw};$rejected=$true}
 if(!$rejected){throw ('Native guard failed to reject: '+$expected)}
}
# This executes the immutable pre-fix expression in the actual worker function.
ExpectRejected {RelaunchCriticalBeforeFix $spec} 'Pinned critical hash required'
RelaunchCritical $spec
$cases=2
foreach($name in @('executableSHA256','gameconfSHA256')){
 $saved=$spec.$name;$spec.$name='bad'
 ExpectRejected {RelaunchCritical $spec} 'Pinned critical hash required';$cases++
 $spec.$name=('0'*64)
 ExpectRejected {RelaunchCritical $spec} 'Critical copied runtime bytes changed';$cases++
 $spec.$name=$saved
}
foreach($name in @('executableBytes','gameconfBytes')){
 $saved=$spec.$name;$spec.$name=[long]($saved+1)
 ExpectRejected {RelaunchCritical $spec} 'Critical copied runtime bytes changed';$cases++
 $spec.$name=$saved
}
$saved=$spec.executableBytes;$spec.executableBytes='3'
ExpectRejected {RelaunchCritical $spec} 'Integer bounds rejected: critical runtime bytes';$cases++
$spec.executableBytes=$saved
[IO.File]::WriteAllText($config,$original.Replace($OperationId,('f'*32)),(New-Object Text.UTF8Encoding($false)))
$spec.gameconfSHA256=IsolatedHash $config 1073741824;$spec.gameconfBytes=[long]([IO.FileInfo]$config).Length
ExpectRejected {RelaunchCritical $spec} 'Exact existing profile title required';$cases++
[IO.File]::WriteAllText($config,($original+(' '*65536)),(New-Object Text.UTF8Encoding($false)))
$spec.gameconfSHA256=IsolatedHash $config 1073741824;$spec.gameconfBytes=[long]([IO.FileInfo]$config).Length
ExpectRejected {RelaunchCritical $spec} 'Bounded copied gameconf required';$cases++
[IO.File]::WriteAllText($config,$original,(New-Object Text.UTF8Encoding($false)))
$spec.gameconfSHA256=IsolatedHash $config 1073741824;$spec.gameconfBytes=[long]([IO.FileInfo]$config).Length
RelaunchCritical $spec;$cases++
AssertDeadline
@{schemaVersion=1;cases=$cases;actualWorkerFunctionExecuted=$true;actualHashSizeTitleGuardsExecuted=$true;originalPrecedenceFailureReproduced=$true;fixedCriticalTuplesAccepted=$true;fixtureRoot=$root;workerSHA256=(Get-FileHash -LiteralPath $WorkerPath -Algorithm SHA256).Hash.ToLowerInvariant();editorLaunched=$false;inputInjected=$false;personalProfileAccessed=$false;installedTreeWritten=$false;fixtureRetained=$true}|ConvertTo-Json -Compress

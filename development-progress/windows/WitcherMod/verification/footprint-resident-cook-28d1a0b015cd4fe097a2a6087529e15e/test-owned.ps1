param([Parameter(Mandatory=$true)][string]$Script,[Parameter(Mandatory=$true)][string]$ExpectedSHA256,[Parameter(Mandatory=$true)][string]$TestRoot)
$ErrorActionPreference='Stop'
if((Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash.ToLowerInvariant() -cne $ExpectedSHA256){throw 'Exact cook script required'}
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($Script,[ref]$tokens,[ref]$errors);if($errors.Count){throw 'Cook PS syntax failed'}
foreach($name in @('Deadline','NoReparse','Hash','NewJSON','Inventory')){$f=@($ast.FindAll({param($a)$a -is [Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -ceq $name},$true));if($f.Count -ne 1){throw 'Actual helper seam required'};Invoke-Expression $f[0].Extent.Text}
$deadline=[DateTime]::UtcNow.AddSeconds(30);NoReparse $TestRoot;if(Test-Path -LiteralPath $TestRoot){throw 'Fresh test root required'};[void][IO.Directory]::CreateDirectory($TestRoot)
$root=$TestRoot
$loops=@($ast.FindAll({param($a)$a -is [Management.Automation.Language.ForEachStatementAst] -and $a.Extent.Text.Contains('[IO.Directory]::CreateDirectory($p)')},$true));if($loops.Count -ne 1){throw 'Exact directory expression required'}
$dirs=Invoke-Expression $loops[0].Condition.Extent.Text
if($dirs -isnot [object[]] -or $dirs.Count -ne 3 -or $dirs[0] -cne ($root+'/logs') -or $dirs[1] -cne ($root+'/outputs') -or $dirs[2] -cne ($root+'/tool-temp')){throw 'Actual directory paths must remain three distinct strings'}
foreach($dir in $dirs){NoReparse $dir}
$n=1
function Check($ok,$why){if(!$ok){throw $why};$script:n++}
function Reject($code,$needle){try{& $code;throw 'Expected rejection missing'}catch{if($_.Exception.Message -notlike ('*'+$needle+'*')){throw};$script:n++}}
$empty=Inventory $TestRoot;Check ($empty -is [object[]] -and $empty.Count -eq 0) 'Empty inventory array'
NewJSON ($TestRoot+'/owned.json') ([pscustomobject]@{own=$true})
$first=Inventory $TestRoot;Check ($first -is [object[]]) 'Single output array preserved';Check ($first.Count -eq 1 -and $first[0].path -ceq 'owned.json') 'Actual output row'
Check ((Hash ($TestRoot+'/owned.json') 4096) -ceq $first[0].sha256) 'Output hash'
Reject {NewJSON ($TestRoot+'/owned.json') @{own=$true}} 'already exists'
[void][IO.Directory]::CreateDirectory($TestRoot+'/nested');[IO.File]::WriteAllText($TestRoot+'/nested/.hidden','x')
$rows=Inventory $TestRoot;Check ($rows -is [object[]] -and $rows.Count -eq 2 -and @($rows|Where-Object {$_.path -ceq 'nested/.hidden'}).Count -eq 1) 'Two output array and hidden normalized membership'
$full=$TestRoot+'/bound';[void][IO.Directory]::CreateDirectory($full)
for($i=0;$i -lt 129;$i++){[IO.File]::WriteAllText($full+'/'+$i,'x')}
Reject {Inventory $full} 'entry bound'
$wide=$TestRoot+'/directories';[void][IO.Directory]::CreateDirectory($wide)
for($i=0;$i -lt 64;$i++){[void][IO.Directory]::CreateDirectory($wide+'/'+$i)}
Reject {Inventory $wide} 'directory bound'
$deadline=[DateTime]::UtcNow.AddSeconds(-1)
Reject {Inventory $TestRoot} 'cutoff expired'
Reject {NewJSON ($TestRoot+'/expired.json') @{own=$true}} 'cutoff expired'
Check (!(Test-Path -LiteralPath ($TestRoot+'/expired.json'))) 'Expiry zero publication'
'PASS '+$n+' actual cook/helper checks; no WCC/game invocation'

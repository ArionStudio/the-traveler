param([Parameter(Mandatory=$true)][string]$Script,[Parameter(Mandatory=$true)][string]$TestRoot)
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $TestRoot){throw 'New owned source-path fixture required'}
[void][IO.Directory]::CreateDirectory($TestRoot)
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($Script,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Actual product source parse failed'}
foreach($name in @('Deadline','NoReparse','CachePaths')){
 $nodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
 if($nodes.Count -ne 1){throw 'Exact actual source helper required'}
 Invoke-Expression $nodes[0].Extent.Text
}
$content=$TestRoot;$deadline=[DateTime]::UtcNow.AddSeconds(20)
[IO.File]::WriteAllBytes($content+'/texture.cache',(New-Object byte[] 32))
[IO.File]::WriteAllBytes($content+'/unrelated.cache',(New-Object byte[] 32))
for($i=0;$i -lt 64;$i++){[void][IO.Directory]::CreateDirectory($content+'/unrelated-'+$i)}
$result=@(CachePaths)
if($result.Count -ne 1 -or $result[0] -cne $content+'/texture.cache'){throw 'Only exact direct cache may be returned'}
if((Get-Item -LiteralPath ($content+'/unrelated.cache')).Length -ne 32){throw 'Unrelated source changed'}
'PASS actual fixed-path helper ignores64 unrelated directories and unrelated cache'

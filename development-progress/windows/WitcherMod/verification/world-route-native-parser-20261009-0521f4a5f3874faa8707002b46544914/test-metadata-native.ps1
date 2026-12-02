$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/world-route-native-parser-20261009-0521f4a5f3874faa8707002b46544914'
foreach($name in @('cook.ps1','capture-output.ps1','run-tool.ps1')){$errors=$null;$tokens=$null;$text=Get-Content -LiteralPath ($root+'/'+$name) -Raw;[void][Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors);if(@($errors).Count){throw ('Native parse failed: '+$name)}}
$source=Get-Content -LiteralPath ($root+'/prepare-dependencies.ps1') -Raw
$errors=$null;$tokens=$null;[void][Management.Automation.Language.Parser]::ParseInput($source,[ref]$tokens,[ref]$errors)
if(@($errors).Count){throw 'Native PowerShell parse failed'}
$m=[regex]::Match($source,"(?s)Add-Type -TypeDefinition @'\r?\n(.*?)\r?\n'@")
if(-not $m.Success){throw 'Exact C# source block absent'}
Add-Type -TypeDefinition $m.Groups[1].Value
$expected=Get-Content -LiteralPath ($root+'/resource-hashes.json') -Raw|ConvertFrom-Json
# Execute the actual production Tool/Deadline functions against an owned mocked helper.
$ast=[Management.Automation.Language.Parser]::ParseInput($source,[ref]$tokens,[ref]$errors)
foreach($name in @('Deadline','Tool')){$nodes=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name},$true));if($nodes.Count -ne 1){throw 'Actual tool function absent/ambiguous'};Invoke-Expression $nodes[0].Extent.Text}
$originalRoot=$root;$mockRoot=$root+'/metadata-forwarding-'+[Guid]::NewGuid().ToString('N')
if(Test-Path -LiteralPath $mockRoot){throw 'Mock directory already exists'}
[void][IO.Directory]::CreateDirectory($mockRoot)
$helper='param([string]$Name,[string]$Arguments,[int]$TimeoutMs);[pscustomobject]@{Name=$Name;Arguments=$Arguments;TimeoutMs=$TimeoutMs}'
$f=[IO.File]::Open($mockRoot+'/run-tool.ps1',[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$bytes=[Text.Encoding]::UTF8.GetBytes($helper);$f.Write($bytes,0,$bytes.Length)}finally{$f.Dispose()}
$root=$mockRoot;$deadline=[DateTime]::UtcNow.AddSeconds(30)
$command='uncook -indir="C:/fixture content/" -targetdir="environment/fixture space" -uncookext=xbm -imgfmt=tga'
try{$forwarded=Tool 'uncook-forwarding-test' $command;if($forwarded.Name -cne 'uncook-forwarding-test' -or -not [string]::Equals($forwarded.Arguments,$command,[StringComparison]::Ordinal) -or $forwarded.TimeoutMs -lt 1 -or $forwarded.TimeoutMs -gt 30000){throw 'Actual quoted command forwarding differs'}}finally{$root=$originalRoot}
$rows=@();foreach($r in $expected.PSObject.Properties){$path=$root+'/workspace/'+$r.Name;if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $r.Value){throw 'Resource source pin differs'};$imports=@([TrailResourceImports]::ReadImports($path));$rows+=@([pscustomobject]@{path=$r.Name;imports=$imports;sha256=$r.Value})}
if($rows.Count -ne 3){throw 'Expected three assets'}
[pscustomobject]@{schemaVersion=1;nativePSParseVerified=$true;nativeCSharpCompileVerified=$true;metadataTablesRead=$true;actualToolQuotedArgumentForwarding=$true;rows=$rows;nativeResourceClassParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false}|ConvertTo-Json -Depth 6

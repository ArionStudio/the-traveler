param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/footprint-resident-cook-edbfaf33a1924faaaa5296a8eae14e5b'
$expected='7c4868d59960eba738eca048f0321ee14ecf19d6b6832bd7c167b1e28a5c3ad0'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$deadline=[DateTime]::UtcNow.AddSeconds(60);$cutoff=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime;if($cutoff -lt $deadline){$deadline=$cutoff}
if([DateTime]::UtcNow -ge $deadline){throw 'Diagnostic cutoff expired'}
$script=$root+'/cook.ps1';$v=Get-Item -LiteralPath $script -Force;if($v.PSIsContainer -or ($v.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $v.Length -gt 65536){throw 'Bounded actual script required'}
if((Get-FileHash -LiteralPath $script -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expected){throw 'Actual frozen cook pin required'}
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($script,[ref]$tokens,[ref]$errors);if($errors.Count){throw 'Frozen script parse failed'}
foreach($name in @('Deadline','NoReparse','Hash')){$f=@($ast.FindAll({param($a)$a -is [Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -ceq $name},$true));if($f.Count -ne 1){throw 'Exact helper required'};Invoke-Expression $f[0].Extent.Text}
$results=[Collections.Generic.List[object]]::new()
$paths=@($root,($root+'/run-tool.ps1'),($root+'/resource-hashes.json'),'C:/WitcherMod/verification/g0-isolated/toolkit/bin/x64_RedKit/wcc_lite.exe',($root+'/workspace/environment/textures_tileable/decals/human/human_footprint_shoe_left_mud.xbm'),($root+'/workspace/environment/textures_tileable/decals/human/human_footprint_shoe_right_mud.xbm'))
foreach($p in $paths){Deadline;try{NoReparse $p;$row=[ordered]@{path=$p;noReparsePassed=$true};if($p -cne $root){$row.sha256=Hash $p 536870912};$results.Add([pscustomobject]$row)}catch{$results.Add([pscustomobject]@{path=$p;noReparsePassed=$false;errorType=$_.Exception.GetType().FullName;error=$_.Exception.Message;stack=$_.ScriptStackTrace})}}
$loop=@($ast.FindAll({param($a)$a -is [Management.Automation.Language.ForEachStatementAst] -and $a.Extent.Text.Contains('[IO.Directory]::CreateDirectory($p)')},$true));if($loop.Count -ne 1){throw 'Exact prefix directory loop required'}
$actual=Invoke-Expression $loop[0].Condition.Extent.Text
$directoryResults=[Collections.Generic.List[object]]::new()
foreach($p in $actual){Deadline;try{NoReparse $p;$directoryResults.Add([pscustomobject]@{path=[string]$p;passed=$true})}catch{$directoryResults.Add([pscustomobject]@{path=[string]$p;passed=$false;errorType=$_.Exception.GetType().FullName;error=$_.Exception.Message;stack=$_.ScriptStackTrace})}}
Deadline;[pscustomobject]@{schemaVersion=1;kind='read_only_actual_cook_prefix';scriptSHA256=$expected;checks=$results.ToArray();directoryExpression=$loop[0].Condition.Extent.Text;directoryExpressionCount=@($actual).Count;directoryChecks=$directoryResults.ToArray();nativeToolInvoked=$false;filesystemWritten=$false}|ConvertTo-Json -Depth 6

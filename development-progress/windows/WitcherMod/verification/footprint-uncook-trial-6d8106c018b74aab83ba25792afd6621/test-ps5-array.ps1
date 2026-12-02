param([Parameter(Mandatory=$true)][string]$Script,[Parameter(Mandatory=$true)][string]$ExpectedSHA256)
$ErrorActionPreference='Stop'
if($ExpectedSHA256 -cnotmatch '^[0-9a-f]{64}$'){throw 'Exact script pin required'}
$file=Get-Item -LiteralPath $Script -Force
if($file.PSIsContainer -or $file.Length -gt 65536 -or $file.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Bounded regular script required'}
if((Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash.ToLowerInvariant() -cne $ExpectedSHA256){throw 'Script pin mismatch'}
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($Script,[ref]$tokens,[ref]$errors)
if(@($errors).Count){throw 'Native PS parser rejected script'}
$assignments=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$rows'},$true))
if($assignments.Count -ne 1){throw 'Exact input assignment required'}
# Mimic the PS5 documented array output boundary; no filesystem/process input.
function ConvertFrom-Json {[CmdletBinding()]param([Parameter(ValueFromPipeline=$true)]$InputObject)process{$values=[object[]]@([pscustomobject]@{path='left'},[pscustomobject]@{path='right'});$PSCmdlet.WriteObject($values,$false)}}
function Get-Content {[CmdletBinding()]param([string]$LiteralPath,[switch]$Raw)'[]'}
$root='unused';$assignment=$assignments[0].Extent.Text;Invoke-Expression $assignment
if($rows.Count -ne 2 -or $rows[0] -is [array] -or $rows[1].path -cne 'right'){throw 'PS5 array normalization failed'}
$old=$assignment.Replace('$rows=@((', '$rows=@(');$old=$old.Substring(0,$old.Length-1);Invoke-Expression $old
if($rows.Count -ne 1 -or $rows[0] -isnot [array]){throw 'Original rejection did not reproduce'}
'PASS exact script parse and actual input assignment under PS5 no-enumerate boundary; original omission rejected'

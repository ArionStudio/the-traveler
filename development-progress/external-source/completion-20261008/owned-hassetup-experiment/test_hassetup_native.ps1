param([Parameter(Mandatory=$true)][string]$ScriptPath,[Parameter(Mandatory=$true)][string]$BeforePath)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$original=[IO.File]::ReadAllText($ScriptPath)
$tokens=$null;$parseErrors=$null
[Management.Automation.Language.Parser]::ParseInput($original,[ref]$tokens,[ref]$parseErrors)|Out-Null
if($parseErrors.Count){throw 'generated script parse failed'}
$rootPattern="(?m)^\`$root='C:/Users/user/Documents/TheTraveler-Verification-568ae3db125749a98cd6387147e5eaf9'$"
if([regex]::Matches($original,$rootPattern).Count -ne 1){throw 'exact owned root assignment required'}
$before=[IO.File]::ReadAllBytes($BeforePath)
$directory=Join-Path ([IO.Path]::GetTempPath()) ('traveler-hassetup-fixture-'+[guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($directory)|Out-Null
$script:editorPresent=$false
function Get-Process {[CmdletBinding()]param();if($script:editorPresent){[pscustomobject]@{ProcessName='editor';Id=999}}}
function Ensure([bool]$ok,[string]$why){if(!$ok){throw $why}}
function Run([string]$text,[string]$mode){& ([ScriptBlock]::Create($text)) -Mode $mode|ConvertFrom-Json}
function Reject([scriptblock]$call,[string]$why){$failed=$false;try{& $call|Out-Null}catch{$failed=$true};Ensure $failed $why}
$results=New-Object 'Collections.Generic.List[string]'
$cutoff=([DateTimeOffset]::UtcNow.AddMinutes(5)).ToString('o')
function Fixture([string]$suffix){
 $root=Join-Path $directory $suffix;[IO.Directory]::CreateDirectory($root)|Out-Null
 [IO.File]::WriteAllBytes((Join-Path $root 'editoruser.settings'),$before)
 $text=[regex]::Replace($original,$rootPattern,('$root='''+$root.Replace('\','/')+''''))
 $text=[regex]::Replace($text,"(?m)^\`$cutoff=\[DateTimeOffset\]::Parse\('[^']+'\)$",('$cutoff=[DateTimeOffset]::Parse('''+$cutoff+''')'))
 return [pscustomobject]@{root=$root;text=$text;target=(Join-Path $root 'editoruser.settings')}
}
$f=Fixture 'positive'
$dry=Run $f.text 'DryRun';Ensure ($dry.observedSHA256 -ceq $dry.beforeSHA256) 'DryRun changed target'
Ensure (@(Get-ChildItem $f.root -File).Count -eq 1) 'DryRun created files';$results.Add('dry_run_read_only')
$apply=Run $f.text 'Apply';Ensure ($apply.observedSHA256 -ceq $apply.candidateSHA256) 'Apply target hash'
Ensure ((Get-FileHash $apply.backup).Hash.ToLowerInvariant() -ceq $apply.beforeSHA256) 'Backup hash';$results.Add('apply_exact_backup')
Reject {Run $f.text 'Apply'} 'Apply replay allowed';$results.Add('apply_no_replay')
$rollback=Run $f.text 'Rollback';Ensure ($rollback.observedSHA256 -ceq $rollback.beforeSHA256) 'Rollback target hash'
Ensure ((Get-FileHash $rollback.rollbackArchive).Hash.ToLowerInvariant() -ceq $rollback.candidateSHA256) 'Rollback archive hash';$results.Add('rollback_preserves_both_versions')
Reject {Run $f.text 'Rollback'} 'Rollback replay allowed';$results.Add('rollback_no_replay')
$f=Fixture 'editor';$script:editorPresent=$true
Reject {Run $f.text 'Apply'} 'Editor presence accepted';$script:editorPresent=$false
Ensure (@(Get-ChildItem $f.root -File).Count -eq 1) 'Editor rejection wrote files';$results.Add('editor_presence_before_write')
$f=Fixture 'changed';[IO.File]::AppendAllText($f.target,"`r`n; foreign change`r`n")
Reject {Run $f.text 'Apply'} 'Changed source accepted';Ensure (@(Get-ChildItem $f.root -File).Count -eq 1) 'Changed rejection wrote files';$results.Add('source_hash_before_write')
$f=Fixture 'backup';$match=[regex]::Match($f.text,"before-hassetup-([0-9a-f]{32})'")
[IO.File]::WriteAllText((Join-Path $f.root ('editoruser.settings.before-hassetup-'+$match.Groups[1].Value)),'foreign')
Reject {Run $f.text 'Apply'} 'Backup collision accepted';$results.Add('backup_collision_no_overwrite')
$f=Fixture 'rollback_changed';$applied=Run $f.text 'Apply';[IO.File]::AppendAllText($f.target,"`r`n; later editor write`r`n")
Reject {Run $f.text 'Rollback'} 'Rollback overwrote later settings';Ensure (!(Test-Path $applied.rollbackArchive)) 'Rejected rollback archive created';$results.Add('later_settings_never_rolled_back')
$f=Fixture 'expired';$expired=[regex]::Replace($f.text,"(?m)^\`$cutoff=\[DateTimeOffset\]::Parse\('[^']+'\)$",'$cutoff=[DateTimeOffset]::Parse(''2000-01-01T00:00:00Z'')')
Reject {Run $expired 'Apply'} 'Expired operation accepted';Ensure (@(Get-ChildItem $f.root -File).Count -eq 1) 'Expired wrote files';$results.Add('expired_before_write')
@{schemaVersion=1;cases=$results.ToArray();count=$results.Count;nativeFileSystemExecuted=$true;processEnumerationMocked=$true;fixtureRoot=$directory;actualOwnedProfileChanged=$false;runtimeGraphicsVerified=$false;fixtureRetained=$true;sourceSHA256=(Get-FileHash $ScriptPath).Hash.ToLowerInvariant()}|ConvertTo-Json -Depth 5 -Compress

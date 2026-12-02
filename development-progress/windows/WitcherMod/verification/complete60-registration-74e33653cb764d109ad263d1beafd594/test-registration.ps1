param([Parameter(Mandatory=$true)][string]$InstallerPath)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($InstallerPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Installer PS parse failed'}
$wanted=@('NoReparse','HashBytes','ReadPinned','WriteNew','ReplacePinned','ConfigInventory')
foreach($name in $wanted){$node=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true));if($node.Count -ne 1){throw 'Exact helper missing'};Invoke-Expression $node[0].Extent.Text}
$script:checks=0;$script:failAt=0
function Check {$script:checks++;if($script:failAt -and $script:checks -ge $script:failAt){throw 'Mock cutoff expired'}}
function Assert($v,[string]$reason){if(!$v){throw $reason}}
function Reject([scriptblock]$body){$failed=$false;try{&$body}catch{$failed=$true};Assert $failed 'Expected rejection'}
$dir=Join-Path ([IO.Path]::GetTempPath()) ('traveler-registration-test-'+[Guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($dir)|Out-Null
$cases=New-Object Collections.Generic.List[string]
try {
 $old=[Text.Encoding]::UTF8.GetBytes("[test]`nhead=1:0:0:0`n");$new=[Text.Encoding]::UTF8.GetBytes("[test]`nhead=`"1:0:0:0`"`n");$sha=HashBytes $old
 $dest=Join-Path $dir 'existing.ini';$pending=Join-Path $dir 'pending';$backup=Join-Path $dir 'before'
 [IO.File]::WriteAllBytes($dest,$old);ReplacePinned $dest $new $sha $old.Length $pending $backup
 Assert ((HashBytes ([IO.File]::ReadAllBytes($dest))) -ceq (HashBytes $new)) 'Replacement mismatch'
 Assert ((HashBytes ([IO.File]::ReadAllBytes($backup))) -ceq $sha) 'Exact backup mismatch'
 Assert (![IO.File]::Exists($pending)) 'Pending not consumed';$cases.Add('pinned_replace_exact_backup_and_candidate')
 Reject {ReplacePinned $dest $new $sha $old.Length (Join-Path $dir 'p2') (Join-Path $dir 'b2')}
 Assert (![IO.File]::Exists((Join-Path $dir 'p2'))) 'Changed before created pending';$cases.Add('wrong_before_rejects_before_write')
 Reject {ReplacePinned $dest $new (HashBytes $new) $new.Length (Join-Path $dir 'p3') $backup};$cases.Add('existing_backup_rejects')
 $created=Join-Path $dir 'new.xml';WriteNew $created $new;Reject {WriteNew $created $old}
 Assert ((HashBytes ([IO.File]::ReadAllBytes($created))) -ceq (HashBytes $new)) 'Existing new destination overwritten';$cases.Add('create_new_no_overwrite')
 Reject {ReadPinned $created ('0'*64) $new.Length};Reject {ReadPinned $created (HashBytes $new) ($new.Length+1)};$cases.Add('exact_hash_and_size_readback')
 $dst2=Join-Path $dir 'cutoff.ini';[IO.File]::WriteAllBytes($dst2,$old);$script:checks=0;$script:failAt=8
 Reject {ReplacePinned $dst2 $new $sha $old.Length (Join-Path $dir 'pc') (Join-Path $dir 'bc')};$script:failAt=0
 Assert ((HashBytes ([IO.File]::ReadAllBytes($dst2))) -ceq $sha) 'Cutoff allowed replacement';$cases.Add('expiry_before_replace_leaves_before_bytes')
 $runtime=Join-Path $dir 'runtime';$configs=Join-Path $runtime 'bin/config';[IO.Directory]::CreateDirectory($configs)|Out-Null
 for($j=0;$j -lt 512;$j++){[IO.File]::WriteAllBytes((Join-Path $configs ('f'+$j)),[byte[]]@(1))}
 $inventory=ConfigInventory;Assert ($inventory.Count -eq 512) 'Exact512 inventory rejected'
 [IO.File]::WriteAllBytes((Join-Path $configs 'f512'),[byte[]]@(1));Reject {ConfigInventory};$cases.Add('lazy_inventory_accept512_reject513')
 [IO.Directory]::Delete($configs,$true);[IO.Directory]::CreateDirectory($configs)|Out-Null
 $target=Join-Path $dir 'junction-target';[IO.Directory]::CreateDirectory($target)|Out-Null
 for($j=0;$j -lt 513;$j++){[IO.File]::WriteAllBytes((Join-Path $target ('f'+$j)),[byte[]]@(1))}
 $link=Join-Path $configs 'junction';$null=& cmd.exe /d /c "mklink /J `"$link`" `"$target`""
 if($LASTEXITCODE -ne 0){throw 'Native junction fixture setup failed'}
 try{$errorMessage='';try{ConfigInventory}catch{$errorMessage=$_.Exception.Message};Assert ($errorMessage -ceq 'Reparse ancestor') 'Reparse descended before rejection';$cases.Add('reparse_directory_rejected_before_descend')}finally{[IO.Directory]::Delete($link)}
 $full=$ast.Extent.Text
 Assert ($full.Contains("if(@(Get-Process editor -ErrorAction SilentlyContinue).Count)")) 'Absence check missing'
 Assert ($full.Contains('if($after.Count -ne $expected.Count)')) 'Inventory membership guard missing'
 Assert ($full.Contains('externalWriterAtomicityVerified=$false')) 'Atomicity overclaim';$cases.Add('main_scope_and_inventory_checks_present')
 [ordered]@{schemaVersion=1;passed=$true;cases=@($cases.ToArray());caseCount=$cases.Count;installerSHA256=(Get-FileHash -LiteralPath $InstallerPath -Algorithm SHA256).Hash.ToLowerInvariant();actualExtractedHelpers=$true;processAndCutoffGuardMocked=$true;runtimeOrProfileWritten=$false;temporaryFixtureFilesWritten=$true}|ConvertTo-Json -Depth 5 -Compress
}finally{if([IO.Directory]::Exists($dir)){[IO.Directory]::Delete($dir,$true)}}

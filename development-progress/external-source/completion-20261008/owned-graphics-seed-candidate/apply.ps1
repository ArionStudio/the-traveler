$ErrorActionPreference='Stop'
$root='C:/Users/user/Documents/TheTraveler-Verification-568ae3db125749a98cd6387147e5eaf9'
$stage='C:/WitcherMod/verification/desktop-runner-v1/graphics-seed-20261008'
function Absent{if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'editor present'}}
function Plain([string]$path){$cursor=$path;while($cursor){if(Test-Path -LiteralPath $cursor){if(([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint)){throw 'reparse ancestor'}};$cursor=[IO.Path]::GetDirectoryName($cursor)}}
Absent
$files=@(@('editoruser.settings','editor.candidate','949d7bb6186b9cd37e0e21d4bf5757f34ad3a1d0733147f75daa55fd5c8e5b06','2bfe43cadb4b3af62ffbe94ac4b1b4c0fbd4eabe4b9685962dcb34ff829c9596'),@('user.settings','seed.candidate','','6b1b5f67cb66fa02ea42d784f884c383c8b81cfe999727bd9019dd4aed1dbbc7'),@('dx12user.settings','seed.candidate','','6b1b5f67cb66fa02ea42d784f884c383c8b81cfe999727bd9019dd4aed1dbbc7'))
foreach($row in $files){$path=$root+'/'+$row[0];$src=$stage+'/'+$row[1];Plain $path;Plain $src;if((Get-FileHash -LiteralPath $src).Hash.ToLowerInvariant() -cne $row[3]){throw 'candidate hash mismatch'};if($row[2]){if((Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -cne $row[2]){throw 'before hash mismatch'}}elseif(Test-Path -LiteralPath $path){throw 'seed path already exists'}}
$backup=$root+'/editoruser.settings.before-graphics-seed-20261008';if(Test-Path -LiteralPath $backup){throw 'backup exists'};[IO.File]::Copy($root+'/editoruser.settings',$backup,$false)
$results=@()
foreach($row in $files){Absent;$path=$root+'/'+$row[0];[IO.File]::WriteAllBytes($path,[IO.File]::ReadAllBytes($stage+'/'+$row[1]));$sha=(Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant();if($sha -cne $row[3]){throw 'readback mismatch'};$results+=@{path=$path;sha256=$sha;bytes=(Get-Item -LiteralPath $path).Length}}
Absent
@{schemaVersion=1;files=$results;onlyOwnedProfileChanged=$true;editorAbsent=$true;personalSettingsCopied=$false;workingGraphicsSectionsCopied=$true;runtimeGraphicsAppliedVerified=$false;nextGate='check after project initialization before loading fixture'}|ConvertTo-Json -Depth 5 -Compress

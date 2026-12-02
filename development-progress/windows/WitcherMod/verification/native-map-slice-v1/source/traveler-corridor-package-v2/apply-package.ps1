param([string]$Plan)
$ErrorActionPreference='Stop'
function Assert-Closed {if(Get-Process editor -ErrorAction SilentlyContinue){throw 'Editor process active; no project write allowed'}}
function Hash([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()}
$p=Get-Content -LiteralPath $Plan -Raw|ConvertFrom-Json
Assert-Closed
foreach($r in $p.rows){$dst=$p.base+$r.relative;if($r.old){if((Hash $dst) -ne $r.old){throw ('Original mismatch: '+$dst)}}elseif(Test-Path -LiteralPath $dst){throw ('New target already exists: '+$dst)};if((Hash $r.source) -ne $r.new){throw ('Build mismatch: '+$r.source)}}
$protectedBefore=@{};foreach($f in $p.protected){$protectedBefore[$f]=Hash $f}
$backup=$p.backupRoot+[DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
$null=New-Item -ItemType Directory -Path $backup
[IO.File]::WriteAllText(($backup+'/stage-plan.json'),($p|ConvertTo-Json -Depth 8))
[IO.File]::WriteAllText(($backup+'/protected-before.json'),($protectedBefore|ConvertTo-Json -Depth 5))
foreach($r in $p.rows){if($r.old){$dst=$backup+'/'+$r.relative;$null=New-Item -ItemType Directory -Force -Path (Split-Path $dst);[IO.File]::Copy(($p.base+$r.relative),$dst)}}
$changed=[Collections.Generic.List[object]]::new()
try{
 foreach($r in $p.rows){Assert-Closed;$dst=$p.base+$r.relative;if($r.old){if((Hash $dst) -ne $r.old){throw 'Target changed after backup'}}elseif(Test-Path -LiteralPath $dst){throw 'Added target appeared'};$tmp=$dst+'.traveler-update-'+[Guid]::NewGuid().ToString('N');try{[IO.File]::Copy($r.source,$tmp);if((Hash $tmp) -ne $r.new){throw 'Temp copy mismatch'};Assert-Closed;if($r.old){[IO.File]::Replace($tmp,$dst,($backup+'/'+$r.relative+'.atomic-previous'))}else{[IO.File]::Move($tmp,$dst)};$changed.Add($r);if((Hash $dst) -ne $r.new){throw 'Target write mismatch'}}finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force}}}
 foreach($f in $p.protected){if((Hash $f) -ne $protectedBefore[$f]){throw ('Protected file changed: '+$f)}}
 Assert-Closed
 $result=[pscustomobject]@{Status='installed';AtUtc=[DateTime]::UtcNow.ToString('o');FilesReplaced=2;FilesAdded=0;Rows=$p.rows;ProtectedFilesCount=$p.protected.Count;ProtectedFilesUnchanged=$true;EditorProcessAbsent=$true;Backup=$backup;GameLaunched=$false;GUIControlled=$false;NativeRenderingVerified=$false}
 [IO.File]::WriteAllText(($backup+'/receipt.json'),($result|ConvertTo-Json -Depth 8));$result|ConvertTo-Json -Depth 8 -Compress
}catch{
 $failure=$_
 Assert-Closed
 foreach($r in $changed){$dst=$p.base+$r.relative;if((Hash $dst) -ne $r.new){throw ('Rollback refused on externally changed target: '+$dst)};if($r.old){$tmp=$dst+'.traveler-rollback-'+[Guid]::NewGuid().ToString('N');[IO.File]::Copy(($backup+'/'+$r.relative),$tmp);[IO.File]::Replace($tmp,$dst,($backup+'/'+$r.relative+'.rollback-previous'))}else{Remove-Item -LiteralPath $dst}}
 throw $failure
}

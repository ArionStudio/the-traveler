
$ErrorActionPreference='Stop'
$p=Get-Content -Raw -LiteralPath 'C:/WitcherMod/verification/save-recovery-20261008/plan.json'|ConvertFrom-Json
if([DateTime]::UtcNow -ge [DateTime]'2026-10-08T08:00:00Z'){throw 'Deadline'}
if(Get-Process editor -ErrorAction SilentlyContinue){throw 'Editor still open'}
$actual=@{};Get-ChildItem -LiteralPath $p.live -File|ForEach-Object{$actual[$_.Name]=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLower()}
if($actual.Count -ne @($p.fullBefore.PSObject.Properties).Count){throw 'Before count changed'}
foreach($prop in $p.fullBefore.PSObject.Properties){if($actual[$prop.Name] -ne $prop.Value){throw 'Before hashes changed'}}
foreach($r in $p.rows){$src=Join-Path $p.stage $r.Name;$dst=Join-Path $p.live $r.Name;if(Test-Path -LiteralPath $dst){throw 'Recovery destination exists'};if((Get-FileHash -LiteralPath $src).Hash.ToLower() -ne $r.SHA256){throw 'Recovery source hash mismatch'}}
$events=@()
foreach($r in $p.rows){
 if(Get-Process editor -ErrorAction SilentlyContinue){throw 'Editor reopened'}
 $src=Join-Path $p.stage $r.Name;$dst=Join-Path $p.live $r.Name
 Copy-Item -LiteralPath $src -Destination $dst -ErrorAction Stop
 if((Get-FileHash -LiteralPath $dst).Hash.ToLower() -ne $r.SHA256){throw 'Restored hash mismatch'}
 [IO.File]::SetLastWriteTimeUtc($dst,[DateTime]$r.LastWriteTimeUtc)
 $events+=@{operation='restored';name=$r.Name;sha256=$r.SHA256};$events|ConvertTo-Json|Set-Content -LiteralPath 'C:/WitcherMod/verification/save-recovery-20261008/progress.json'
}
foreach($r in $p.ownedGenerated){
 if(Get-Process editor -ErrorAction SilentlyContinue){throw 'Editor reopened'}
 $src=Join-Path $p.live $r.name;$dst=Join-Path $p.archive $r.name
 if(Test-Path -LiteralPath $dst){throw 'Archive exists'}
 if((Get-FileHash -LiteralPath $src).Hash.ToLower() -ne $r.SHA256){throw 'Owned generated file changed'}
 Move-Item -LiteralPath $src -Destination $dst -ErrorAction Stop
 if((Get-FileHash -LiteralPath $dst).Hash.ToLower() -ne $r.SHA256){throw 'Archived hash mismatch'}
 $events+=@{operation='archived_owned_autosave';name=$r.name;sha256=$r.SHA256};$events|ConvertTo-Json|Set-Content -LiteralPath 'C:/WitcherMod/verification/save-recovery-20261008/progress.json'
}
@{complete=$true;events=$events;atUtc=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json -Depth 5

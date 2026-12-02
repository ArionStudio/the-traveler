param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/world-route-bundle-index-15e67b0e08c14de79ad459f150d54cb3';$deadline=[DateTime]::Parse($NotAfterUtc).ToUniversalTime()
if([DateTime]::UtcNow -ge $deadline){throw 'Fixture cutoff'}
$source=$root+'/WorldRouteBundleIndex.cs'
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'a2f6dfea440d294f265300d485ae706983243fb968c3f10cdd5a5090b9f49618'){throw 'Pinned source mismatch'}
Add-Type -LiteralPath $source
$fixture=$root+'/fixture-'+[Guid]::NewGuid().ToString('N');[void][IO.Directory]::CreateDirectory($fixture)
function Fixture([string]$name,[string]$entry,[int]$codec=0,[int]$offset=4096){
 $b=New-Object byte[] 4100;[Array]::Copy([Text.Encoding]::ASCII.GetBytes('POTATO70'),$b,8)
 foreach($p in @(@(8,4100),@(16,304),@(22,336))){[Array]::Copy([BitConverter]::GetBytes([uint32]$p[1]),0,$b,$p[0],4)}
 [Array]::Copy([BitConverter]::GetBytes([uint16]5),0,$b,20,2)
 $n=[Text.Encoding]::GetEncoding(28591).GetBytes($entry);[Array]::Copy($n,0,$b,32,$n.Length)
 foreach($p in @(@(272,$offset),@(280,4),@(284,4),@(292,$codec))){[Array]::Copy([BitConverter]::GetBytes([uint32]$p[1]),0,$b,32+$p[0],4)}
 $path=$fixture+'/'+$name;[IO.File]::WriteAllBytes($path,$b);return $path
}
$checks=0;$target='environment\textures_tileable\decals\human\human_footprint_shoe_left_mud.xbm'
$p=Fixture 'good.bundle' $target;$r=[WorldRouteBundleIndex]::Scan($p,$deadline)
if($r.matches.Count -ne 1 -or $r.matches[0].offset -ne 4096 -or $r.matches[0].bytes -ne 4 -or $r.tableBytes -ne 304 -or $r.archiveBytes -ne 4100){throw 'Actual source valid fixture failed'};$checks++
if($r.headerSHA256.Length -ne 64 -or $r.tableSHA256.Length -ne 64){throw 'Table provenance failed'};$checks++
$p=Fixture 'unrelated.bundle' 'other\foo.xbm';if(([WorldRouteBundleIndex]::Scan($p,$deadline)).matches.Count -ne 0){throw 'Unrelated match'};$checks++
foreach($case in @(@('codec',6,4096),@('offset',0,4199))){$p=Fixture ($case[0]+'.bundle') $target $case[1] $case[2];$rejected=$false;try{[void][WorldRouteBundleIndex]::Scan($p,$deadline)}catch{$rejected=$true};if(-not $rejected){throw 'Invalid row accepted'};$checks++}
$p=Fixture 'traversal.bundle' '..\evil.xbm';$rejected=$false;$charge=$null;try{[void][WorldRouteBundleIndex]::Scan($p,$deadline)}catch{$rejected=$true;$e=$_.Exception;for($depth=0;$depth -lt 8 -and $null -ne $e;$depth++){if($e.Data.Contains('tableBytesBudgeted')){$charge=$e.Data['tableBytesBudgeted'];break};$e=$e.InnerException}};if(-not $rejected){throw 'Traversal accepted'};$checks++
if($charge -isnot [uint32] -or $charge -ne 304){throw 'Actual failed-after-table charge missing'};$checks++
$accounted=0L
for($trial=0;$trial -lt 3;$trial++){
 $charge=$null;try{[void][WorldRouteBundleIndex]::Scan($p,$deadline,[int](608-$accounted));throw 'Malformed table unexpectedly accepted'}catch{$e=$_.Exception;for($depth=0;$depth -lt 8 -and $null -ne $e;$depth++){if($e.Data.Contains('tableBytesBudgeted')){$charge=$e.Data['tableBytesBudgeted'];break};$e=$e.InnerException}}
 if($charge -isnot [uint32]){throw 'Missing failed scan accounting'}
 if(($trial -lt 2 -and $charge -ne 304) -or ($trial -eq 2 -and $charge -ne 0)){throw 'Failed scan exceeded remaining table budget'}
 $accounted+=[long]$charge
}
if($accounted -ne 608){throw 'Failed scan aggregate accounting differs'};$checks++
foreach($at in @(0,20)){ $p=Fixture ('header'+$at+'.bundle') $target;$b=[IO.File]::ReadAllBytes($p);$b[$at]=0;[IO.File]::WriteAllBytes($p,$b);$rejected=$false;try{[void][WorldRouteBundleIndex]::Scan($p,$deadline)}catch{$rejected=$true};if(-not $rejected){throw 'Malformed header accepted'};$checks++}
$p=Fixture 'expired.bundle' $target;$rejected=$false;try{[void][WorldRouteBundleIndex]::Scan($p,[DateTime]::UtcNow.AddSeconds(-1))}catch{$rejected=$true};if(-not $rejected){throw 'Expired parser accepted'};$checks++
# Old 320-byte layout and shifted offsets must never be accepted as v5.
foreach($case in @(@('stride',16,320),@('data-start',22,337),@('size-low',8,4101),@('offset-high',308,1),@('reserved',328,1))){
 $p=Fixture ($case[0]+'.bundle') $target;$b=[IO.File]::ReadAllBytes($p);[Array]::Copy([BitConverter]::GetBytes([uint32]$case[2]),0,$b,$case[1],4);[IO.File]::WriteAllBytes($p,$b)
 $rejected=$false;try{[void][WorldRouteBundleIndex]::Scan($p,$deadline)}catch{$rejected=$true};if(!$rejected){throw ('Invalid v5 '+$case[0]+' accepted')};$checks++
}
# Cross a complete reusable block: the target is the 65th row, proving row indexing/hash.
$count=65;$table=New-Object byte[] ($count*304);$single=[IO.File]::ReadAllBytes((Fixture 'seed.bundle' 'other\foo.xbm'))
for($i=0;$i -lt $count;$i++){[Array]::Copy($single,32,$table,$i*304,304)}
$last=($count-1)*304;[Array]::Clear($table,$last,256);$name=[Text.Encoding]::ASCII.GetBytes($target);[Array]::Copy($name,0,$table,$last,$name.Length)
$offset=32+$table.Length;[Array]::Copy([BitConverter]::GetBytes([uint32]$offset),0,$table,$last+272,4)
$b=New-Object byte[] ($offset+4);[Array]::Copy($single,$b,32);foreach($pair in @(@(8,$b.Length),@(16,$table.Length),@(22,$offset))){[Array]::Copy([BitConverter]::GetBytes([uint32]$pair[1]),0,$b,$pair[0],4)};[Array]::Copy($table,0,$b,32,$table.Length)
$p=$fixture+'/block-boundary.bundle';[IO.File]::WriteAllBytes($p,$b);$r=[WorldRouteBundleIndex]::Scan($p,$deadline)
$sha=[Security.Cryptography.SHA256]::Create();try{$expected=([BitConverter]::ToString($sha.ComputeHash($table))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
if($r.matches.Count -ne 1 -or $r.matches[0].entryIndex -ne 64 -or $r.matches[0].offset -ne $offset -or $r.entryCount -ne 65 -or $r.tableSHA256 -cne $expected){throw 'Streaming row/hash boundary failed'};$checks++
[pscustomobject]@{schemaVersion=1;kind='actual_bundle_reader_synthetic_fixture';checks=$checks;fixtureRoot=$fixture;nativeFormatOnInstalledGameVerified=$false;stockWritten=$false}|ConvertTo-Json

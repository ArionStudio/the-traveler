param([Parameter(Mandatory=$true)][string]$Root,[Parameter(Mandatory=$true)][string]$TestRoot)
$ErrorActionPreference='Stop'
$plan=Get-Content -LiteralPath ($Root+'/plan.json') -Raw|ConvertFrom-Json
foreach($name in @('TextureCachePayload.cs','TextureCacheMetadata.cs')){$expected=if($name -ceq 'TextureCachePayload.cs'){$plan.readerSHA256}else{$plan.metadataReaderSHA256};if((Get-FileHash -LiteralPath ($Root+'/'+$name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expected){throw 'Reader hash'}}
if(Test-Path -LiteralPath $TestRoot){throw 'New owned fixture root required'}
[void][IO.Directory]::CreateDirectory($TestRoot)
Add-Type -Path @(($Root+'/TextureCacheMetadata.cs'),($Root+'/TextureCachePayload.cs'))
function SHA([byte[]]$b){$h=[Security.Cryptography.SHA256]::Create();try{[BitConverter]::ToString($h.ComputeHash($b)).Replace('-','').ToLowerInvariant()}finally{$h.Dispose()}}
$fixture=$Root+'/synthetic-v7.cache';$raw=[IO.File]::ReadAllBytes($fixture)
$pages=[BitConverter]::ToUInt32($raw,$raw.Length-24);$rows=$raw.Length-136
function Slice([int]$start,[int]$n){$b=New-Object byte[] $n;[Array]::Copy($raw,$start,$b,0,$n);return ,$b}
$footer=SHA (Slice ($raw.Length-32) 32);$table=SHA (Slice ($pages*4096) ($raw.Length-32-$pages*4096));$left=SHA (Slice $rows 52);$right=SHA (Slice ($rows+52) 52)
$cutoff=[DateTime]::UtcNow.AddSeconds(30);$n=0
function Check($ok,$reason){if(!$ok){throw $reason};$script:n++}
function Read([string]$p,[long]$budget,[DateTime]$d){[TravelerV7PayloadReader]::Read($p,$d,$budget,$raw.Length,$footer,$table,$left,$right)}
$r=Read $fixture 134217728 $cutoff
Check ($r.selected.Length -eq 2) 'Two selected entries'
Check ($r.selected[0].compression -eq 1 -and $r.selected[1].compression -eq 1) 'Native zlib selector'
Check ($r.selected[0].mipOffsets -eq 3 -and $r.selected[1].mipOffsets -eq 3) 'Packed count'
foreach($e in $r.selected){Check ($e.parts.Length -eq 4) 'Four parts';foreach($p in $e.parts){Check ((SHA $p.raw) -ceq $p.sha256 -and $p.raw.Length -eq $p.bytes) 'Pinned packet'}}
Check (!$r.nativeCookVerified -and !$r.cacheSnapshotAtomic) 'No native or atomic proof'
Check ($r.bytesRead -lt 134217728) 'Budget'
foreach($budget in @(64,134217728)){try{if($budget -eq 64){[void](Read $fixture $budget $cutoff)}else{[void](Read $fixture $budget ([DateTime]::UtcNow.AddSeconds(-1)))};throw 'Expected rejection missing'}catch{if($_.Exception.Message -ceq 'Expected rejection missing'){throw};$n++}}
'PASS '+$n+' actual payload reader checks'

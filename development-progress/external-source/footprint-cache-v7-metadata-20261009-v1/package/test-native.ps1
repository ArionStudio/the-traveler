param([Parameter(Mandatory=$true)][string]$Reader,[Parameter(Mandatory=$true)][string]$ExpectedSHA256,[Parameter(Mandatory=$true)][string]$Fixture,[Parameter(Mandatory=$true)][string]$TestRoot)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
function NoReparse([string]$p){$p=[IO.Path]::GetFullPath($p);while($p){if(Test-Path -LiteralPath $p){$v=Get-Item -LiteralPath $p -Force;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse fixture ancestry'}};$p=[IO.Path]::GetDirectoryName($p)}}
function SHA([byte[]]$b){$h=[Security.Cryptography.SHA256]::Create();try{return [BitConverter]::ToString($h.ComputeHash($b)).Replace('-','').ToLowerInvariant()}finally{$h.Dispose()}}
NoReparse $Reader;NoReparse $Fixture;NoReparse $TestRoot
if((Get-FileHash -LiteralPath $Reader -Algorithm SHA256).Hash.ToLowerInvariant() -cne $ExpectedSHA256){throw 'Pinned metadata reader required'}
$v=Get-Item -LiteralPath $Fixture -Force;if($v.PSIsContainer -or $v.Length -gt 32768){throw 'Bounded synthetic fixture required'}
if(Test-Path -LiteralPath $TestRoot){throw 'Fresh owned fixture output required'}
[void][IO.Directory]::CreateDirectory($TestRoot)
Add-Type -Path $Reader
$raw=[IO.File]::ReadAllBytes($Fixture);$footer=[byte[]]$raw[($raw.Length-32)..($raw.Length-1)];$footerSHA=SHA $footer
$cutoff=[DateTime]::UtcNow.AddSeconds(30);$count=0
function Check($value,[string]$why){if(!$value){throw $why};$script:count++}
function Rejected([string]$p,[long]$budget,[long]$bytes,[string]$footer,[DateTime]$d){try{[void][TravelerCacheMetadataReader]::Observe($p,$d,$budget,$bytes,$footer);return $false}catch{return $true}}
$r=[TravelerCacheMetadataReader]::Observe($Fixture,$cutoff,134217728,$raw.Length,$footerSHA)
Check ($r.version -eq 7 -and $r.selected.Length -eq 2) 'Two v7 diagnostic rows'
Check ($r.selected[0].cacheKey -ceq '569c9fec' -and $r.selected[1].cacheKey -ceq '4838523b') 'Exact keys'
Check ($r.selected[0].nameStartMatches -and $r.selected[1].nameStartMatches) 'Author start-offset fixture'
Check ($r.selected[0].firstIndexMipValues.Length -eq 3 -and $r.selected[1].firstIndexMipValues.Length -eq 3) 'Competing raw metadata observation'
Check ($r.selected[0].firstHeaderHex.Length -eq 18 -and $r.selected[1].firstHeaderHex.Length -eq 18) 'Only two raw9-byte headers'
Check (!$r.payloadExtracted -and !$r.version7DecoderVerified -and !$r.nativeTextureParserVerified) 'No decoder or native proof'
Check ($r.bytesRead -lt 3*$r.tableBytes+512) 'Metadata read budget'
Check (Rejected $Fixture 64 $raw.Length $footerSHA $cutoff) 'Low budget rejects'
Check (Rejected $Fixture 134217728 ($raw.Length+1) $footerSHA $cutoff) 'Wrong file size rejects'
Check (Rejected $Fixture 134217728 $raw.Length ('0'*64) $cutoff) 'Wrong footer rejects'
Check (Rejected $Fixture 134217728 $raw.Length $footerSHA ([DateTime]::UtcNow.AddSeconds(-1))) 'Expired deadline rejects'
'PASS '+$count+' actual metadata observer checks'

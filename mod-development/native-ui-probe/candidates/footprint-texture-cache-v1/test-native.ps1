param([Parameter(Mandatory=$true)][string]$Reader,[Parameter(Mandatory=$true)][string]$ExpectedSHA256,[Parameter(Mandatory=$true)][string]$Fixture,[Parameter(Mandatory=$true)][string]$TestRoot)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function NoReparse([string]$p){$p=[IO.Path]::GetFullPath($p);while($p){if(Test-Path -LiteralPath $p){$v=Get-Item -LiteralPath $p -Force;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse fixture ancestry'}};$p=[IO.Path]::GetDirectoryName($p)}}
NoReparse $Reader;NoReparse $Fixture;NoReparse $TestRoot
if((Get-FileHash -LiteralPath $Reader -Algorithm SHA256).Hash.ToLowerInvariant() -cne $ExpectedSHA256){throw 'Pinned actual cache reader required'}
if(Test-Path -LiteralPath $TestRoot){throw 'Fresh owned fixture output required'}
[void][IO.Directory]::CreateDirectory($TestRoot)
Add-Type -Path $Reader
Add-Type -TypeDefinition @'
using System;
public static class TravelerTextureCacheFixture {
 public static bool Rejected(Type reader,string path,DateTime cutoff,long budget){
  try{reader.GetMethod("Read").Invoke(null,new object[]{path,cutoff,budget});return false;}
  catch(System.Reflection.TargetInvocationException){return true;}
 }
}
'@
$raw=[IO.File]::ReadAllBytes($Fixture);if($raw.Length -gt 32768){throw 'Fixture size bound'}
$cutoff=[DateTime]::UtcNow.AddSeconds(30);$count=0
function Check($value,[string]$why){if(!$value){throw $why};$script:count++}
function WriteFixture([byte[]]$bytes){$name=Join-Path $TestRoot ([Guid]::NewGuid().ToString('N')+'.cache');$f=[IO.File]::Open($name,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length)}finally{$f.Dispose()};return $name}
function ReadFixture([byte[]]$bytes){return [TravelerTextureCacheReader]::Read((WriteFixture $bytes),$cutoff,134217728)}
$observed=ReadFixture $raw
Check ($observed.selected.Length -eq 2) 'Two selected entries required'
Check ($observed.selected[0].parts.Length -eq 4 -and $observed.selected[1].parts.Length -eq 4) 'Four selected mip blocks each'
Check ($observed.selected[0].cacheKey -ceq '569c9fec' -and $observed.selected[1].cacheKey -ceq '4838523b') 'Exact native cache keys'
Check ($observed.selected[0].parts[3].raw.Length -gt 9) 'Actual bounded compressed payload present'
$observed.selected[0].parts[0].outputPath='payloads/cache0-left-mip3.bin';$observed.selected[0].parts[0].raw=$null
$json=$observed|ConvertTo-Json -Depth 12
Check ($json.Contains('payloads/cache0-left-mip3.bin')) 'Typed-field output path must serialize'
Check (!$observed.footerChecksumVerified -and !$observed.wholeCacheHashVerified -and !$observed.nativeTextureParserVerified) 'Scope flags false'
$changed=[byte[]]$raw.Clone();[Array]::Copy([BitConverter]::GetBytes([uint32]7),0,$changed,$changed.Length-4,4);$r=ReadFixture $changed
Check ($r.selected.Length -eq 0 -and $r.bytesRead -eq 64 -and $r.reason -ceq 'unverified_cache_version') 'Unknown version no selected extraction'
$changed=[byte[]]$raw.Clone();$changed[0]=255;$failed=[TravelerTextureCacheFixture]::Rejected([TravelerTextureCacheReader],(WriteFixture $changed),$cutoff,134217728);Check $failed 'Malformed selected compressed header rejects'
$changed=[byte[]]$raw.Clone();[Array]::Copy([BitConverter]::GetBytes([uint32]1),0,$changed,8192,4);$failed=[TravelerTextureCacheFixture]::Rejected([TravelerTextureCacheReader],(WriteFixture $changed),$cutoff,134217728);Check $failed 'Actual mip offset table rejects drift'
$failed=[TravelerTextureCacheFixture]::Rejected([TravelerTextureCacheReader],$Fixture,[DateTime]::UtcNow.AddSeconds(-1),134217728);Check $failed 'Expired cutoff rejects'
'PASS '+$count+' actual C# cache fixture checks'

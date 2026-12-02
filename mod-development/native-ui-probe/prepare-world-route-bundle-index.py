#!/usr/bin/env python3
"""Prepare a new bounded read-only archive-index trial. No archive extraction/tool flags."""
import argparse, hashlib, json, uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PRIMARY='https://github.com/WolvenKit/WolvenKit-7/blob/c3c1c2028177de37c97a2706412b499a5c04cbf4/WolvenKit.Bundles/Bundle.cs'
PS=r'''param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='__REMOTE__'
$content='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content'
$deadline=[DateTime]::Parse($NotAfterUtc).ToUniversalTime()
$startedAt=[DateTime]::UtcNow
if($deadline -gt $startedAt.AddSeconds(180)){$deadline=$startedAt.AddSeconds(180)}
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Archive index cutoff expired'}}
function NoReparse([string]$p){$v=[IO.Path]::GetFullPath($p);while($v){$i=Get-Item -LiteralPath $v -Force;if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse path rejected'};$next=[IO.Path]::GetDirectoryName($v);if($next -eq $v){break};$v=$next}}
function WriteNew([string]$path,$value){Deadline;$b=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));if($b.Length -gt 4194304){throw 'Receipt bound'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($b,0,$b.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
Deadline;NoReparse $root;NoReparse $content
$source=$root+'/WorldRouteBundleIndex.cs';NoReparse $source
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne '__SOURCE_SHA__'){throw 'Pinned reader source mismatch'}
WriteNew ($root+'/index.started.json') ([pscustomobject]@{schemaVersion=1;operationId='__OP__';startedUtc=[DateTime]::UtcNow.ToString('o');readOnlyGameFiles=$true;extraction=$false})
Add-Type -LiteralPath $source
$queue=New-Object Collections.Queue;$queue.Enqueue($content)
$rows=New-Object Collections.ArrayList;$errors=New-Object Collections.ArrayList
$directories=0;$files=0;$bundleCount=0;$totalTables=0L;$totalMatches=0
while($queue.Count -gt 0){
 Deadline;$directory=[string]$queue.Dequeue();NoReparse $directory;$directories++;if($directories -gt 4096){throw 'Directory bound'}
 foreach($item in Get-ChildItem -LiteralPath $directory -Force){
  Deadline;if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse content item rejected'}
  if($item.PSIsContainer){if(($queue.Count+$directories) -ge 4096){throw 'Queued directory bound'};$queue.Enqueue($item.FullName);continue}
  $files++;if($files -gt 32768){throw 'Content file enumeration bound'}
  if($item.Extension -ine '.bundle'){continue};$bundleCount++;if($bundleCount -gt 1024){throw 'Bundle count bound'}
  NoReparse $item.FullName
  try {
   $budget=[int][Math]::Min([long]134217728,[long](536870912-$totalTables));$row=[WorldRouteBundleIndex]::Scan($item.FullName,$deadline,$budget);Deadline
   $totalTables+=$row.tableBytes;if($totalTables -gt 536870912){throw 'Aggregate table byte bound'}
   $totalMatches+=@($row.matches).Count;if($totalMatches -gt 64){throw 'Aggregate matching entry bound'}
   WriteNew ($root+'/index-'+$bundleCount.ToString('D4')+'.json') @{ok=$true;row=$row;tableBytesCharged=$row.tableBytes}
   [void]$rows.Add($row)
  } catch {
   $nativeError=$_.Exception;$charged=$false
   for($depth=0;$depth -lt 8 -and $null -ne $nativeError;$depth++){
    if($nativeError.Data.Contains('tableBytesBudgeted')){
     $charge=$nativeError.Data['tableBytesBudgeted'];if($charge -isnot [uint32] -or $charge -gt 134217728){throw 'Invalid native failure byte charge'}
     $totalTables+=[long]$charge;$charged=$true;break
    }
    $nativeError=$nativeError.InnerException
   }
   if(!$charged){throw 'Unaccounted native table read failure'}
   if($totalTables -gt 536870912){throw 'Aggregate failed table byte bound'}
   Deadline
   WriteNew ($root+'/index-'+$bundleCount.ToString('D4')+'.json') @{ok=$false;archive=$item.FullName;size=$item.Length;tableBytesCharged=$charge;reason=$_.Exception.Message}
   if($_.Exception.Message -match 'bound|cutoff'){throw}
   [void]$errors.Add([pscustomobject]@{archive=$item.FullName;size=$item.Length;lastWriteUtc=$item.LastWriteTimeUtc.ToString('o');reason=$_.Exception.Message})
  }
 }
}
Deadline
$r=[pscustomobject]@{schemaVersion=1;kind='world_route_archive_index_trial';operationId='__OP__';createdUtc=[DateTime]::UtcNow.ToString('o');gameContent=$content;directories=$directories;files=$files;bundles=$bundleCount;tableBytes=$totalTables;rows=@($rows);unsupported=@($errors);allEnumeratedBundlesParsed=($bundleCount -gt 0 -and $errors.Count -eq 0);matchingEntries=$totalMatches;archiveWholeHashVerified=$false;archiveSnapshotAtomic=$false;duplicateSelectionResolved=$false;extraction=$false;stockWritten=$false;nativeResourceParserVerified=$false}
WriteNew ($root+'/index.json') $r
$r|ConvertTo-Json -Depth 12
'''
NATIVE=r'''param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='__REMOTE__';$deadline=[DateTime]::Parse($NotAfterUtc).ToUniversalTime()
if([DateTime]::UtcNow -ge $deadline){throw 'Fixture cutoff'}
$source=$root+'/WorldRouteBundleIndex.cs'
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne '__SOURCE_SHA__'){throw 'Pinned source mismatch'}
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
'''
def prepare(out, operation=None):
 operation=uuid.uuid4().hex if operation is None else operation
 if len(operation)!=32 or any(c not in '0123456789abcdef' for c in operation):raise ValueError('Exact operation UUID required')
 out=Path(out);out.mkdir(parents=True,exist_ok=False)
 remote='C:/WitcherMod/verification/world-route-bundle-index-'+operation
 source=(ROOT/'WorldRouteBundleIndex.cs').read_bytes();sha=hashlib.sha256(source).hexdigest()
 for name,data in {'WorldRouteBundleIndex.cs':source,'inspect-bundles.ps1':PS.replace('__REMOTE__',remote).replace('__SOURCE_SHA__',sha).replace('__OP__',operation).encode(),'test-native.ps1':NATIVE.replace('__REMOTE__',remote).replace('__SOURCE_SHA__',sha).encode()}.items():
  (out/name).write_bytes(data)
 hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}
 manifest={'schemaVersion':1,'kind':'world_route_readonly_archive_index_trial','operationId':operation,'remoteRoot':remote,'hashes':hashes,'legacyPrimarySource':PRIMARY,'layoutGrounding':'captured installed version5 header prefixes; 304-byte rows; not legacy320','largeMatchedOffsetsVerified':False,'nativeFormatVerified':False,'extractorImplemented':False,'archiveWholeHashVerified':False,'stockWritten':False}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.output),indent=2))

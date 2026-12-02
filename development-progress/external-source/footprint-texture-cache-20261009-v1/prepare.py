#!/usr/bin/env python3
"""Prepare read-only exact-target cache extraction; never a cache copy or game hook."""
import argparse,hashlib,json,uuid,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
CONTENT='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content/content0'
PRIMARY=Path('/tmp/witcher-audit/texture-cache-primary-v1')
ORIGINAL={'left':'076216c080207732f8cdfe3e1d62bc9f1e66eed01ab0b9665601684f08ad283f','right':'0d9417893a6bd63e475a108aee599d127bae5abae43505078e490bca76200e29'}
PRIMARY_PINS={'CR2WReaderExtensions.cs':'4c0e406d305a2eb49adae5c186eadd276502a9ed3b8b0560f6b73ceca964cc4f','CommonImageTools.cs':'cec86b622109d806cd4a2832e798b62796d394450cfce816692699fa448778df','TextureManager.cs':'36c5413cc0d89d8fe632b835b07a7887de2dc11cc800ab469213b466116a3115','Texture_Cache.cs':'f249420d835dc7b39b1f1764beefd911fd8690d72c980ae94f7a3bbf7b10f9b3'}
SCRIPT=r'''param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='@ROOT@';$content='@CONTENT@'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$cutoff=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
$deadline=[DateTime]::UtcNow.AddSeconds(180);if($cutoff -lt $deadline){$deadline=$cutoff}
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Texture cache extraction cutoff expired'}}
function NoReparse([string]$path){$at=[IO.Path]::GetFullPath($path);while($at){if(Test-Path -LiteralPath $at){$v=Get-Item -LiteralPath $at -Force;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($at);if($parent -eq $at){break};$at=$parent}}
function Hash([string]$path,[long]$max){Deadline;NoReparse $path;$v=Get-Item -LiteralPath $path -Force;if($v.PSIsContainer -or $v.Length -lt 1 -or $v.Length -gt $max){throw 'Bounded regular file required'};$length=$v.Length;$mtime=$v.LastWriteTimeUtc;$digest=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();$v=Get-Item -LiteralPath $path -Force;Deadline;if($v.Length -ne $length -or $v.LastWriteTimeUtc -ne $mtime){throw 'File changed during hash'};return $digest}
function NewJSON([string]$path,$value){Deadline;NoReparse $path;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));if($bytes.Length -gt 1048576){throw 'Receipt byte bound'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
function CachePaths {
 Deadline;NoReparse $content;$queue=[Collections.Generic.Queue[string]]::new();$queue.Enqueue($content);$dirs=0;$entries=0;$paths=[Collections.Generic.List[string]]::new()
 while($queue.Count -gt 0){Deadline;$at=$queue.Dequeue();if(++$dirs -gt 32){throw 'Content directory bound'};NoReparse $at;$iterator=[IO.Directory]::EnumerateFileSystemEntries($at).GetEnumerator()
  try{while($true){Deadline;$more=$iterator.MoveNext();Deadline;if(!$more){break};if(++$entries -gt 1024){throw 'Content entry bound'};$path=[string]$iterator.Current;NoReparse $path;$item=Get-Item -LiteralPath $path -Force;Deadline
   if($item.PSIsContainer){if($queue.Count+$dirs -ge 32){throw 'Queued content directory bound'};$queue.Enqueue($path)}
   elseif($path.EndsWith('.cache',[StringComparison]::OrdinalIgnoreCase)){if($paths.Count -ge 32){throw 'Cache file count bound'};$paths.Add($path)}
  }}finally{$iterator.Dispose()}
 }
 Deadline;return @($paths.ToArray()|Sort-Object)
}
Deadline;NoReparse $root;NoReparse $content
if((Hash ($root+'/TextureCacheReader.cs') 65536) -cne '@READER_SHA@'){throw 'Pinned cache reader required'}
Add-Type -Path ($root+'/TextureCacheReader.cs');Deadline
if(Test-Path -LiteralPath ($root+'/payloads')){throw 'Fresh payload output required'}
NewJSON ($root+'/started.json') ([pscustomobject]@{schemaVersion=1;operationId='@OP@';kind='two_footprint_cache_read';createdUtc=[DateTime]::UtcNow.ToString('o');stockWritten=$false;gameHookInstalled=$false;replayAllowed=$false})
[void][IO.Directory]::CreateDirectory($root+'/payloads');Deadline
$paths=@(CachePaths);$records=[Collections.Generic.List[object]]::new();$remaining=[long]134217728;$bytesOut=[long]0;$matches=0
for($index=0;$index -lt $paths.Count;$index++){
 Deadline
 $read=[TravelerTextureCacheReader]::Read($paths[$index],$deadline,$remaining)
 if($read.bytesRead -lt 0 -or $read.bytesRead -gt $remaining){throw 'Native read budget mismatch'};$remaining-=$read.bytesRead
 foreach($entry in $read.selected){
  if(++$matches -gt 2){throw 'Multiple cache candidates need explicit priority review'}
  foreach($part in $entry.parts){Deadline;$raw=[byte[]]$part.raw;if($raw.Length -ne $part.bytes -or $raw.Length -gt 65545){throw 'Native payload size mismatch'};$bytesOut+=$raw.Length;if($bytesOut -gt 524288){throw 'Selected payload total bound'}
   $name='cache'+$index+'-'+$entry.side+'-mip'+$part.mipIndex+'.bin';$destination=$root+'/payloads/'+$name;NoReparse $destination
   $f=[IO.File]::Open($destination,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($raw,0,$raw.Length);$f.Flush()}finally{$f.Dispose()};Deadline
   if((Hash $destination 65545) -cne $part.sha256){throw 'Selected payload readback mismatch'};$part.raw=$null
   $part.outputPath='payloads/'+$name
  }
 }
 $records.Add($read)
 NewJSON ($root+'/cache'+$index+'-receipt.json') $read
}
$after=@(CachePaths);if($after.Count -ne $paths.Count){throw 'Cache membership changed'};for($i=0;$i -lt $paths.Count;$i++){if($after[$i] -cne $paths[$i]){throw 'Cache membership changed'};NoReparse $paths[$i];$item=Get-Item -LiteralPath $paths[$i] -Force;if($item.Length -ne $records[$i].bytes -or $item.LastWriteTimeUtc.ToString('o') -cne $records[$i].modifiedUtc){throw 'Cache path metadata changed'}}
if((Hash ($root+'/TextureCacheReader.cs') 65536) -cne '@READER_SHA@'){throw 'Reader source changed'}
$outputIterator=[IO.Directory]::EnumerateFileSystemEntries($root+'/payloads').GetEnumerator();$observedOutput=0
try{while($true){Deadline;$more=$outputIterator.MoveNext();Deadline;if(!$more){break};if(++$observedOutput -gt 8){throw 'Selected output membership bound'};$path=[string]$outputIterator.Current;NoReparse $path;$v=Get-Item -LiteralPath $path -Force;if($v.PSIsContainer){throw 'Unexpected output directory'}}}finally{$outputIterator.Dispose()}
if($observedOutput -ne $matches*4){throw 'Selected output membership mismatch'}
foreach($r in $records){foreach($e in $r.selected){foreach($part in $e.parts){if((Hash ($root+'/'+$part.outputPath) 65545) -cne $part.sha256){throw 'Selected output changed before publication'}}}}
Deadline
$result=[pscustomobject]@{schemaVersion=1;operationId='@OP@';kind='two_footprint_texture_cache_observation';sourceRoot=$content;readerSHA256='@READER_SHA@';cacheCount=$paths.Count;selectedEntries=$matches;selectedPayloadBytes=$bytesOut;nativeBytesRead=134217728-$remaining;records=$records.ToArray();stockWritten=$false;gameHookInstalled=$false;wholeCacheHashVerified=$false;cacheSnapshotAtomic=$false;originalUpperMipContentVerified=$false;nativeTextureParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false;offlineInflateAndResidentComparisonRequired=$true;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')}
NewJSON ($root+'/receipt.json') $result;$result|ConvertTo-Json -Depth 12
'''

def sha(b):return hashlib.sha256(b).hexdigest()
def prepare(output):
 output=Path(output)
 if output.exists():raise ValueError('New private output required')
 op=uuid.uuid4().hex;root='C:/WitcherMod/verification/footprint-cache-read-'+op
 reader=(HERE/'TextureCacheReader.cs').read_bytes();files={n:(HERE/n).read_bytes()for n in ('TextureCacheReader.cs','decode.py','texture_validation.py','test-native.ps1')}
 for side in ('left','right'):
  source=Path('/mnt/data/user/agent-state/the-traveler/world-route-native-fixtures-20261009-v1/observed-footprint-payloads')/('world_bob_startup.bundle-human_footprint_shoe_'+side+'_mud.xbm')
  # Known archived source bytes, never a caller-selected stock write path.
  if source.is_symlink() or not source.is_file() or source.stat().st_size!=1354:raise ValueError('Pinned original resource required')
  raw=source.read_bytes()
  if len(raw)!=1354 or sha(raw)!=ORIGINAL[side]:raise ValueError('Original native texture SHA mismatch')
  files['inputs/human_footprint_shoe_'+side+'_mud.xbm']=raw
 script=SCRIPT.replace('@ROOT@',root).replace('@CONTENT@',CONTENT).replace('@OP@',op).replace('@READER_SHA@',sha(reader))
 files['read-cache.ps1']=script.encode()
 primary={}
 for name,digest in PRIMARY_PINS.items():
  path=PRIMARY/name
  if path.is_symlink() or not path.is_file() or not 1<=path.stat().st_size<=131072:raise ValueError('Bounded pinned primary source required')
  raw=path.read_bytes()
  if sha(raw)!=digest:raise ValueError('Primary source changed')
  primary[name]=digest;files['primary/'+name]=raw
 for name in ('prepare.py','test-cache.py','test-prepare.py','README.md','native-uncook-observation.json'):files[name]=(HERE/name).read_bytes()
 plan={'schemaVersion':1,'operationId':op,'root':root,'sourceRoot':CONTENT,'readerSHA256':sha(reader),'action':'read_metadata_and_only_two_exact_texture_keys','sourcePrimaryCommit':'c3c1c2028177de37c97a2706412b499a5c04cbf4','primarySHA256':primary,'supportedLayout':'HCXT version6,52-byte rows,32-bit page indices and9-byte mip headers; all other versions/layouts fail closed without selected payloads','sourceNames':['environment\\textures_tileable\\decals\\human\\human_footprint_shoe_'+s+'_mud.xbm'for s in ('left','right')],'sourceKeys':['569c9fec','4838523b'],'limits':{'seconds':180,'directories':32,'entries':1024,'cacheFiles':32,'nativeBytes':134217728,'selectedEntries':2,'selectedPayloadBytes':524288},'command':'powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/read-cache.ps1 -NotAfterUtc <fresh explicit UTC cutoff>','wholeCacheHashVerified':False,'footerChecksumVerified':False,'cacheVersionObserved':False,'sourceStringOffsetConventionObserved':False,'nativeTextureParserVerified':False,'originalUpperMipContentVerified':False,'nativeCookVerified':False,'nativeRenderVerified':False,'WindowsOperationsPerformed':False,'wholeCacheCopyRequested':False,'gameRuntimeDLLRequested':False}
 spec=importlib.util.spec_from_file_location('cache_fixture',HERE/'test-cache.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);files['synthetic.cache']=module.fixture()
 files['plan.json']=(json.dumps(plan,indent=2)+'\n').encode();output.mkdir(parents=True)
 for name,b in files.items():
  (output/name).parent.mkdir(parents=True,exist_ok=True);(output/name).write_bytes(b)
 (output/'sha256-manifest.json').write_text(json.dumps({n:sha(b)for n,b in files.items()},indent=2)+'\n')
 return plan
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))

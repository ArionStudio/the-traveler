#!/usr/bin/env python3
"""Prepare a fresh, bounded header-only diagnostic after a refused archive scan."""
import argparse,hashlib,json,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent
HELPERS=r'''function Deadline {if([DateTimeOffset]::UtcNow -ge $deadline){throw 'Header diagnostic cutoff expired'}}
function NoReparse([string]$path){$p=[IO.Path]::GetFullPath($path);while($p){$i=Get-Item -LiteralPath $p -Force;if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse path rejected'};$next=[IO.Path]::GetDirectoryName($p);if($next -eq $p){break};$p=$next}}
function WriteNew([string]$path,$value){Deadline;$b=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 8));if($b.Length -gt 4194304){throw 'Receipt byte bound'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($b,0,$b.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
function ObserveHeader([string]$path){
 Deadline;NoReparse $path;$before=Get-Item -LiteralPath $path -Force
 if($before.PSIsContainer){throw 'Archive file required'}
 $f=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 try{
  if($f.Length -ne $before.Length){throw 'Archive size changed before read'}
  $n=[int][Math]::Min([long]672,[long]$f.Length);$prefix=New-Object byte[] $n;$at=0
  while($at -lt $n){Deadline;$read=$f.Read($prefix,$at,$n-$at);Deadline;if($read -eq 0){throw 'Short archive prefix'};$at+=$read}
  $sha=[Security.Cryptography.SHA256]::Create();try{$digest=([BitConverter]::ToString($sha.ComputeHash($prefix))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()};Deadline
  $after=Get-Item -LiteralPath $path -Force;NoReparse $path;Deadline
  if($after.Length -ne $before.Length -or $after.LastWriteTimeUtc.Ticks -ne $before.LastWriteTimeUtc.Ticks -or $f.Length -ne $before.Length){throw 'Archive changed during prefix observation'}
  $headerHex=$null;$signature=$null;$fields=$null;$name=$null
  if($n -ge 32){
   $headerHex=([BitConverter]::ToString($prefix,0,32)).Replace('-','').ToLowerInvariant();$signature=[Text.Encoding]::ASCII.GetString($prefix,0,8)
   $fields=@{offset8=[BitConverter]::ToUInt32($prefix,8);offset12=[BitConverter]::ToUInt32($prefix,12);offset16=[BitConverter]::ToUInt32($prefix,16);offset20=[BitConverter]::ToUInt32($prefix,20);offset24=[BitConverter]::ToUInt32($prefix,24);offset28=[BitConverter]::ToUInt32($prefix,28)}
   if($n -ge 288){$end=32;while($end -lt 288 -and $prefix[$end] -ne 0){$end++};$name=[Text.Encoding]::GetEncoding(28591).GetString($prefix,32,$end-32)}
  }
  return [pscustomobject]@{archive=$path;fileBytes=[long]$after.Length;lastWriteUtc=$after.LastWriteTimeUtc.ToString('o');prefixBytes=$n;prefixSHA256=$digest;prefixHex=([BitConverter]::ToString($prefix)).Replace('-','').ToLowerInvariant();headerHex=$headerHex;signatureAscii=$signature;uint32Fields=$fields;firstEntryNameCandidate=$name;observedAtUtc=[DateTimeOffset]::UtcNow.ToString('o');wholeArchiveRead=$false;tableLayoutVerified=$false}
 }finally{$f.Dispose()}
}
'''
INSPECT=r'''param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='__REMOTE__';$content='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content'
$deadline=[DateTimeOffset]::Parse($NotAfterUtc);if($deadline.Offset -ne [TimeSpan]::Zero){throw 'UTC cutoff required'}
$limit=[DateTimeOffset]::UtcNow.AddSeconds(180);if($deadline -gt $limit){$deadline=$limit}
__HELPERS__
Deadline;NoReparse $root;NoReparse $content
WriteNew ($root+'/headers.started.json') @{schemaVersion=1;operationId='__OP__';startedUtc=[DateTimeOffset]::UtcNow.ToString('o');extraction=$false;stockWritten=$false}
$queue=New-Object Collections.Queue;$queue.Enqueue($content);$rows=New-Object Collections.Generic.List[object];$errors=New-Object Collections.Generic.List[object]
$directories=0;$files=0;$archives=0;$readBytes=0L
while($queue.Count){
 Deadline;$folder=[string]$queue.Dequeue();NoReparse $folder;$directories++;if($directories -gt 4096){throw 'Directory bound'}
 foreach($i in Get-ChildItem -LiteralPath $folder -Force){
  Deadline;if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse content entry'}
  if($i.PSIsContainer){if($queue.Count+$directories -ge 4096){throw 'Queued directory bound'};$queue.Enqueue($i.FullName);continue}
  $files++;if($files -gt 32768){throw 'File enumeration bound'};if($i.Extension -ine '.bundle'){continue}
  $archives++;if($archives -gt 1024){throw 'Archive count bound'}
  # Charge the full admitted prefix even when the read/metadata check fails.
  $readBytes+=672;if($readBytes -gt 1048576){throw 'Aggregate prefix read bound'}
  $result=$null
  try{$row=ObserveHeader $i.FullName;$rows.Add($row);$result=@{ok=$true;row=$row}}
  catch{Deadline;$errorRow=[pscustomobject]@{archive=$i.FullName;reason=$_.Exception.Message};$errors.Add($errorRow);$result=@{ok=$false;failure=$errorRow}}
  WriteNew ($root+'/header-'+$archives.ToString('D4')+'.json') $result
 }
}
Deadline
$result=@{schemaVersion=1;kind='world_route_archive_header_diagnostic';operationId='__OP__';observedAtUtc=[DateTimeOffset]::UtcNow.ToString('o');gameContent=$content;directories=$directories;enumeratedFiles=$files;archives=$archives;chargedPrefixBytes=$readBytes;rows=@($rows.ToArray());failures=@($errors.ToArray());completeEnumeration=$true;allPrefixesObserved=($errors.Count -eq 0);maxPrefixBytesPerArchive=672;tableLayoutVerified=$false;extraction=$false;stockWritten=$false;wholeArchiveRead=$false}
WriteNew ($root+'/headers.json') $result
$result|ConvertTo-Json -Depth 8 -Compress
'''
NATIVE=r'''param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='__REMOTE__';$deadline=[DateTimeOffset]::Parse($NotAfterUtc)
__HELPERS__
Deadline;NoReparse $root;$fixture=$root+'/fixture-'+[Guid]::NewGuid().ToString('N');[void][IO.Directory]::CreateDirectory($fixture)
$data=New-Object byte[] 1024;[Array]::Copy([Text.Encoding]::ASCII.GetBytes('POTATO70'),$data,8);[Array]::Copy([BitConverter]::GetBytes([uint32]67108800),0,$data,16,4);[Array]::Copy([Text.Encoding]::ASCII.GetBytes('example\first.xbm'),0,$data,32,17)
$file=$fixture+'/large-table-header.bundle';[IO.File]::WriteAllBytes($file,$data)
$r=ObserveHeader $file;$checks=0
if($r.fileBytes -ne 1024 -or $r.prefixBytes -ne 672 -or $r.prefixHex.Length -ne 1344 -or $r.headerHex.Length -ne 64){throw 'Bounded prefix dimensions failed'};$checks++
if($r.uint32Fields.offset16 -ne 67108800 -or $r.signatureAscii -cne 'POTATO70'){throw 'Raw header fields failed'};$checks++
if($r.prefixSHA256 -cne '__FIXTURE_SHA__'){throw 'Actual prefix digest failed'};$checks++
if($r.firstEntryNameCandidate -cne 'example\first.xbm' -or $r.tableLayoutVerified -ne $false){throw 'Candidate interpretation scope failed'};$checks++
$file=$fixture+'/short.bundle';[IO.File]::WriteAllBytes($file,[byte[]](1,2,3));$r=ObserveHeader $file;if($r.prefixBytes -ne 3 -or $null -ne $r.headerHex){throw 'Short prefix failed'};$checks++
# Sparse, newly owned file tests the real Int64 Min overload without a >7GiB allocation.
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class HeaderSparseFixture {
 [DllImport("kernel32.dll", SetLastError=true)] [return:MarshalAs(UnmanagedType.Bool)]
 static extern bool DeviceIoControl(SafeFileHandle file,uint code,IntPtr input,uint inputBytes,IntPtr output,uint outputBytes,out uint returned,IntPtr overlapped);
 public static void Mark(SafeFileHandle file){uint n;if(!DeviceIoControl(file,0x000900c4,IntPtr.Zero,0,IntPtr.Zero,0,out n,IntPtr.Zero))throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());}
}
'@

$file=$fixture+'/over-7gib.bundle';$f=[IO.File]::Open($file,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{[HeaderSparseFixture]::Mark($f.SafeFileHandle);$f.Write($data,0,$data.Length);$f.SetLength([long]7680309920)}finally{$f.Dispose()}
$r=ObserveHeader $file;if($r.fileBytes -ne [long]7680309920 -or $r.prefixBytes -ne 672 -or $r.prefixSHA256 -cne '__FIXTURE_SHA__'){throw 'Large native archive prefix failed'};$checks++
$old=$deadline;$deadline=[DateTimeOffset]::UtcNow.AddSeconds(-1);$rejected=$false;try{[void](ObserveHeader $file)}catch{$rejected=$true};$deadline=$old;if(!$rejected){throw 'Expiry accepted'};$checks++
@{schemaVersion=1;kind='actual_header_diagnostic_fixture';checks=$checks;fixture=$fixture;stockWritten=$false;tableLayoutVerified=$false}|ConvertTo-Json
'''
def prepare(out,operation=None):
 operation=uuid.uuid4().hex if operation is None else operation
 if not isinstance(operation,str)or len(operation)!=32 or any(c not in '0123456789abcdef'for c in operation):raise ValueError('Exact new UUID required')
 out=Path(out);out.mkdir(parents=True,exist_ok=False);remote='C:/WitcherMod/verification/world-route-bundle-headers-'+operation
 fixture=bytearray(672);fixture[:8]=b'POTATO70';fixture[16:20]=(67108800).to_bytes(4,'little');fixture[32:49]=b'example\\first.xbm'
 for name,source in {'inspect-headers.ps1':INSPECT,'test-native.ps1':NATIVE}.items():
  s=source.replace('__HELPERS__',HELPERS).replace('__REMOTE__',remote).replace('__OP__',operation).replace('__FIXTURE_SHA__',hashlib.sha256(fixture).hexdigest());(out/name).write_text(s)
 m={'schemaVersion':1,'kind':'world_route_header_diagnostic_trial','operationId':operation,'remoteRoot':remote,'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in out.iterdir()},'prefixBytes':672,'totalPrefixBytesBound':1048576,'stockWritten':False,'extraction':False,'tableLayoutVerified':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.output),indent=2))

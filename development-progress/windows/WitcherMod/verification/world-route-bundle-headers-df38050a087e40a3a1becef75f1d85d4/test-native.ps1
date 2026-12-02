param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/world-route-bundle-headers-df38050a087e40a3a1becef75f1d85d4';$deadline=[DateTimeOffset]::Parse($NotAfterUtc)
function Deadline {if([DateTimeOffset]::UtcNow -ge $deadline){throw 'Header diagnostic cutoff expired'}}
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

Deadline;NoReparse $root;$fixture=$root+'/fixture-'+[Guid]::NewGuid().ToString('N');[void][IO.Directory]::CreateDirectory($fixture)
$data=New-Object byte[] 1024;[Array]::Copy([Text.Encoding]::ASCII.GetBytes('POTATO70'),$data,8);[Array]::Copy([BitConverter]::GetBytes([uint32]67108800),0,$data,16,4);[Array]::Copy([Text.Encoding]::ASCII.GetBytes('example\first.xbm'),0,$data,32,17)
$file=$fixture+'/large-table-header.bundle';[IO.File]::WriteAllBytes($file,$data)
$r=ObserveHeader $file;$checks=0
if($r.fileBytes -ne 1024 -or $r.prefixBytes -ne 672 -or $r.prefixHex.Length -ne 1344 -or $r.headerHex.Length -ne 64){throw 'Bounded prefix dimensions failed'};$checks++
if($r.uint32Fields.offset16 -ne 67108800 -or $r.signatureAscii -cne 'POTATO70'){throw 'Raw header fields failed'};$checks++
if($r.prefixSHA256 -cne 'fa5eb8df1fe31c8b801631bb9a29c14bc2fe6bf7c9aafee5fc0d88a335ed7c90'){throw 'Actual prefix digest failed'};$checks++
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
$r=ObserveHeader $file;if($r.fileBytes -ne [long]7680309920 -or $r.prefixBytes -ne 672 -or $r.prefixSHA256 -cne 'fa5eb8df1fe31c8b801631bb9a29c14bc2fe6bf7c9aafee5fc0d88a335ed7c90'){throw 'Large native archive prefix failed'};$checks++
$old=$deadline;$deadline=[DateTimeOffset]::UtcNow.AddSeconds(-1);$rejected=$false;try{[void](ObserveHeader $file)}catch{$rejected=$true};$deadline=$old;if(!$rejected){throw 'Expiry accepted'};$checks++
@{schemaVersion=1;kind='actual_header_diagnostic_fixture';checks=$checks;fixture=$fixture;stockWritten=$false;tableLayoutVerified=$false}|ConvertTo-Json

param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/world-route-native-parser-20261009-1f20ee2ddbd846f1a5c736301ff358f6'
$g0='C:/WitcherMod/verification/g0-isolated'
$stock='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit/r4data'
$gameContent='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content'
$deadline=[DateTime]::Parse($NotAfterUtc).ToUniversalTime()
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Dependency preparation cutoff expired'}}
function NoReparse([string]$p){$current=[IO.Path]::GetFullPath($p);while($current){if(Test-Path -LiteralPath $current){$item=Get-Item -LiteralPath $current;if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse source/destination rejected'}};$parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent}}
function Regular([string]$p){NoReparse $p;$i=Get-Item -LiteralPath $p;if($i.PSIsContainer){throw 'Expected file'};return $i}
function Relative([string]$p){if($p.Length -eq 0 -or $p.Length -gt 512 -or $p -match '[\x00-\x1f:"<>|?*]' -or $p.StartsWith('/') -or $p.StartsWith('\')){throw 'Invalid depot path'};$v=$p.Replace('\','/');foreach($part in $v.Split('/')){if($part -in @('','.','..')){throw 'Traversal/empty depot component'}};return $v}
function Reserve([string]$name){Deadline;$file=$root+'/logs/'+$name+'.reserved';$f=[IO.File]::Open($file,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.WriteByte(1);$f.Flush()}finally{$f.Dispose()}}
function Tool([string]$name,[string]$toolArguments){Deadline;$ms=[Math]::Min(180000,[Math]::Floor(($deadline-[DateTime]::UtcNow).TotalMilliseconds));if($ms -lt 1){throw 'No tool budget'};& ($root+'/run-tool.ps1') -Name $name -TimeoutMs ([int]$ms) -Arguments $toolArguments;Deadline}
function SHA([string]$p){[void](Regular $p);$h=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant();Deadline;return $h}
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
public static class TrailResourceImports {
 static uint U(byte[] b,int o){return BitConverter.ToUInt32(b,o);}
 static uint CRC(byte[] b){uint c=0xffffffff;foreach(byte v in b){c^=v;for(int k=0;k<8;k++)c=(c&1)!=0?(c>>1)^0xedb88320:c>>1;}return ~c;}
 static byte[] Read(BinaryReader r,int n){byte[] b=r.ReadBytes(n);if(b.Length!=n)throw new IOException("Short CR2W read");return b;}
 static string Text(byte[] b,uint o){if(o>=b.Length)throw new IOException("String bound");int end=(int)o;while(end<b.Length&&b[end]!=0)end++;if(end==b.Length)throw new IOException("Unterminated string");return Encoding.GetEncoding(28591).GetString(b,(int)o,end-(int)o);}
 static byte[] Table(BinaryReader r,byte[] h,int i,int width,long length){uint at=U(h,40+i*12),count=U(h,44+i*12),digest=U(h,48+i*12);long size=(long)count*width;if(size>1048576||count>65536||(size>0&&(at<160||at+size>length)))throw new IOException("CR2W table bound");if(size==0)return new byte[0];r.BaseStream.Position=at;byte[] b=Read(r,(int)size);if(CRC(b)!=digest)throw new IOException("CR2W table CRC");return b;}
 public static string[] ReadImports(string path){using(var fs=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read))using(var r=new BinaryReader(fs)){if(fs.Length<160||fs.Length>67108864)throw new IOException("Resource file bound");byte[] h=Read(r,160);if(Encoding.ASCII.GetString(h,0,4)!="CR2W"||U(h,4)<157||U(h,4)>163)throw new IOException("Unsupported resource format");uint expected=U(h,32);Array.Copy(BitConverter.GetBytes(0xdeadbeefu),0,h,32,4);if(CRC(h)!=expected)throw new IOException("CR2W header CRC");byte[] strings=Table(r,h,0,1,fs.Length),imports=Table(r,h,2,8,fs.Length);if(imports.Length>32768)throw new IOException("Too many imports");var result=new List<string>();for(int o=0;o<imports.Length;o+=8)result.Add(Text(strings,U(imports,o)));return result.ToArray();}}
 public static void CopyNew(string source,string target,DateTime deadline){using(var src=new FileStream(source,FileMode.Open,FileAccess.Read,FileShare.Read))using(var dst=new FileStream(target,FileMode.CreateNew,FileAccess.Write,FileShare.None)){byte[] buf=new byte[1048576];int n;while((n=src.Read(buf,0,buf.Length))>0){if(DateTime.UtcNow>=deadline)throw new IOException("Copy cutoff");dst.Write(buf,0,n);}dst.Flush();if(DateTime.UtcNow>=deadline)throw new IOException("Copy cutoff");}}
}
'@
Deadline
NoReparse $root;NoReparse $g0;NoReparse $stock;NoReparse $gameContent
if(-not (Test-Path -LiteralPath $gameContent -PathType Container)){throw 'Exact installed-game content absent'}
foreach($folder in @('logs','dependency-extract','tool-temp','outputs')){[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
Reserve 'dependency-preparation'
$expected=Get-Content -LiteralPath ($root+'/resource-hashes.json') -Raw|ConvertFrom-Json
if(@($expected.PSObject.Properties).Count -ne 3){throw 'Expected three generated assets'}
foreach($r in $expected.PSObject.Properties){if((SHA ($root+'/workspace/'+$r.Name)) -ne $r.Value){throw 'Generated input hash mismatch'}}
$tail=' -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/'
$extracted=@{};$rows=New-Object System.Collections.ArrayList;$seen=@{};$queue=New-Object System.Collections.Queue
foreach($r in $expected.PSObject.Properties){$queue.Enqueue((Relative $r.Name))}
$total=0L
while($queue.Count -gt 0){
 Deadline;$rel=Relative ([string]$queue.Dequeue());$key=$rel.ToLowerInvariant();if($seen.ContainsKey($key)){continue};$seen[$key]=$true
 if($seen.Count -gt 64){throw 'Dependency closure exceeds64 resources'}
 $target=$root+'/workspace/'+$rel
 if(-not (Test-Path -LiteralPath $target)){
  $source=$null
  foreach($base in @($stock,($g0+'/depot'))){$candidate=$base+'/'+$rel;if(Test-Path -LiteralPath $candidate -PathType Leaf){$source=$candidate;break}}
  if(-not $source){
   if([IO.Path]::GetExtension($rel) -ne '.xbm'){throw ('Missing nontexture dependency: '+$rel)}
   $folder=$rel.Substring(0,$rel.LastIndexOf('/'));$folderKey=$folder.ToLowerInvariant()
   if(-not $extracted.ContainsKey($folderKey)){
    if($extracted.Count -ge 8){throw 'More than8 texture directories required'}
    $index=$extracted.Count;$extract=$root+'/dependency-extract/'+$index;[void][IO.Directory]::CreateDirectory($extract);$extracted[$folderKey]=$extract
    $unbundled=$extract+'/unbundled';$uncooked=$extract+'/uncooked';[void][IO.Directory]::CreateDirectory($unbundled);[void][IO.Directory]::CreateDirectory($uncooked)
    Tool ('unbundle-textures-'+$index) ('uncook -indir="'+$gameContent+'/" -outdir='+$unbundled+'/ -targetdir="'+$folder+'" -uncookext=xbm -unbundleonly'+$tail)
    if(-not (Test-Path -LiteralPath ($unbundled+'/'+$rel) -PathType Leaf)){throw 'Exact requested unbundled texture absent; no broad fallback'}
    Tool ('uncook-textures-'+$index) ('uncook -indir='+$unbundled+'/ -outdir='+$uncooked+'/ -targetdir="'+$folder+'" -uncookext=xbm -imgfmt=tga -uncookonly'+$tail)
    $extracted[$folderKey]=$uncooked
   }
   $candidate=$extracted[$folderKey]+'/'+$rel
   if(-not (Test-Path -LiteralPath $candidate -PathType Leaf)){throw ('Exact texture was not extracted: '+$rel)}
   $source=$candidate
  }
  $item=Regular $source;$total+=$item.Length;if($item.Length -gt 67108864 -or $total -gt 268435456){throw 'Copied dependency bytes bound'}
  $before=SHA $source;if($rel -eq 'fx/environment/chimney_smoke/chimney_smoke_mat1.w2mi' -and $before -ne '39d1485168ca07d89597256a9d4f38a53a299f0b630a1a6233b9ffdc0d58a451'){throw 'Pinned stock material changed'};NoReparse $target;[void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target));[TrailResourceImports]::CopyNew($source,$target,$deadline)
  $after=SHA $source;$dest=SHA $target;if($before -ne $after -or $before -ne $dest){throw 'Dependency copy/readback mismatch'}
  [void]$rows.Add([pscustomobject]@{path=$rel;source=$source;size=$item.Length;sha256=$dest;sourceUnchanged=$true});Deadline
  $progress=$root+'/logs/dependency-file-'+$rows.Count+'.json';$f=[IO.File]::Open($progress,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$b=[Text.Encoding]::UTF8.GetBytes(($rows[$rows.Count-1]|ConvertTo-Json));$f.Write($b,0,$b.Length);$f.Flush()}finally{$f.Dispose()};Deadline
 }
 $bytes=Regular $target;Deadline;$imports=@([TrailResourceImports]::ReadImports($target));Deadline
 foreach($dep in $imports){$dep=Relative $dep;if([IO.Path]::GetExtension($dep) -notin @('.xbm','.w2mi','.w2mg','.texarray','.w2p','.w2ent')){throw ('Unreviewed dependency resource type: '+$dep)};$queue.Enqueue($dep)}
}
Deadline
foreach($r in $rows){if((SHA ($root+'/workspace/'+$r.path)) -ne $r.sha256){throw 'Final dependency readback differs'}}
foreach($r in $expected.PSObject.Properties){if((SHA ($root+'/workspace/'+$r.Name)) -ne $r.Value){throw 'Source generated resource differs'}}
Deadline
$result=[pscustomobject]@{schemaVersion=1;kind='world_route_dependency_preparation';root=$root;complete=$true;rows=@($rows);copiedBytes=$total;parsedResources=$seen.Count;createdUtc=[DateTime]::UtcNow.ToString('o');nativeCookVerified=$false;nativeRenderVerified=$false;stockWritten=$false;replayAllowed=$false}
$file=$root+'/dependency-receipt.json';$f=[IO.File]::Open($file,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$b=[Text.Encoding]::UTF8.GetBytes(($result|ConvertTo-Json -Depth 8));$f.Write($b,0,$b.Length);$f.Flush()}finally{$f.Dispose()}
Deadline
$result|ConvertTo-Json -Depth 8

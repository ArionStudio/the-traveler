param([int]$TimeoutMs=30000)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($TimeoutMs -lt 1000 -or $TimeoutMs -gt 30000){throw 'Bounded map lookup required'}
$map='C:\WitcherMod\verification\desktop-runner-v1\runtime\568ae3db125749a98cd6387147e5eaf9\bin\x64_RedKit\editor.map'
$expectedBytes=662641272
if(([IO.File]::GetAttributes($map) -band [IO.FileAttributes]::ReparsePoint) -ne 0){throw 'Map reparse file rejected'}
$before=Get-Item -LiteralPath $map
if($before.Length -ne $expectedBytes){throw 'Exact observed copied map size changed'}
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
public static class TravelerMapLookup {
 public sealed class Match {public string targetRva,symbol,absoluteAddress,symbolRva,distance,sourceTail;}
 public sealed class Result {public bool scanComplete;public long lines,matchedSymbolLines,elapsedMs;public string preferredBase,error;public List<Match> matches=new List<Match>();}
 public static Result Read(string path,ulong[] targets,int timeoutMs){
  Result result=new Result();Stopwatch watch=Stopwatch.StartNew();ulong preferred=0;bool foundBase=false;ulong[] best=new ulong[targets.Length];bool[] found=new bool[targets.Length];
  Match[] selected=new Match[targets.Length];
  Regex baseLine=new Regex(@"Preferred load address is\s+([0-9a-fA-F]{8,16})",RegexOptions.Compiled|RegexOptions.IgnoreCase);
  Regex symbolLine=new Regex(@"^\s*[0-9a-fA-F]{4}:[0-9a-fA-F]{8,16}\s+(\S+)\s+([0-9a-fA-F]{8,16})(.*)$",RegexOptions.Compiled);
  using(FileStream file=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read))
  using(StreamReader reader=new StreamReader(file)){
   string line;
   while((line=reader.ReadLine())!=null){
    result.lines++;
    if((result.lines&1023)==0&&watch.ElapsedMilliseconds>=timeoutMs){result.error="map_lookup_deadline";break;}
    if(line.Length>65536){result.error="map_line_bound";break;}
    if(!foundBase){System.Text.RegularExpressions.Match b=baseLine.Match(line);if(b.Success){preferred=ulong.Parse(b.Groups[1].Value,NumberStyles.HexNumber);foundBase=true;result.preferredBase="0x"+preferred.ToString("x");}}
    System.Text.RegularExpressions.Match s=symbolLine.Match(line);if(!s.Success)continue;
    result.matchedSymbolLines++;ulong address;if(!ulong.TryParse(s.Groups[2].Value,NumberStyles.HexNumber,CultureInfo.InvariantCulture,out address))continue;
    if(!foundBase||address<preferred)continue;ulong rva=address-preferred;
    for(int i=0;i<targets.Length;i++){
     if(rva<=targets[i]&&(!found[i]||rva>best[i])){
      found[i]=true;best[i]=rva;string tail=s.Groups[3].Value.Trim();
      selected[i]=new Match{targetRva="0x"+targets[i].ToString("x"),symbol=s.Groups[1].Value,absoluteAddress="0x"+address.ToString("x"),symbolRva="0x"+rva.ToString("x"),distance="0x"+(targets[i]-rva).ToString("x"),sourceTail=tail.Length>200?tail.Substring(0,200):tail};
     }
    }
   }
   result.scanComplete=line==null&&foundBase&&result.matchedSymbolLines>0;
   if(!foundBase&&result.error==null)result.error="map_preferred_base_missing";
  }
  result.elapsedMs=watch.ElapsedMilliseconds;foreach(Match m in selected)if(m!=null)result.matches.Add(m);return result;
 }
}
'@
$targets=[uint64[]]@(0x1801c7d,0x17e7c26,0x3aaca4d,0x3afd2e0,0x39dfed9,0x3a185cd,0x3a90865,0x3a918c8)
$result=[TravelerMapLookup]::Read($map,$targets,$TimeoutMs)
$after=Get-Item -LiteralPath $map
if($after.Length -ne $before.Length -or $after.LastWriteTimeUtc.Ticks -ne $before.LastWriteTimeUtc.Ticks){throw 'Copied map changed during lookup'}
@{schemaVersion=1;source='traveler-streaming-editor-map-lookup-v1';map=$map;bytes=$before.Length;lastWriteUtc=$before.LastWriteTimeUtc.ToString('o');result=$result;claims='nearest lower map symbol only; not a verified unwind';windowsWritesPerformed=$false;editorInputPerformed=$false}|ConvertTo-Json -Depth 8 -Compress

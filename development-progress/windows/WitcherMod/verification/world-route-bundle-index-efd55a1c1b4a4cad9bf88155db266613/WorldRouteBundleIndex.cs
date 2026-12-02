// Read-only POTATO70/320-byte TOC reader. Layout: pinned WolvenKit-7 Bundle.Read.
// This is a format trial, not a declaration that installed archives use this layout.
using System;
using System.IO;
using System.Text;
using System.Security.Cryptography;
using System.Collections.Generic;
public sealed class WorldRouteBundleEntry {
 public string depotPath; public uint offset, compressedBytes, bytes, compression, crc32;
 public int entryIndex;
}
public sealed class WorldRouteBundleTable {
 public string archive, headerSHA256, tableSHA256;
 public long archiveBytes, lastWriteUtcTicks; public int entryCount, tableBytes;
 public string layout="POTATO70_320_offset32";
 public WorldRouteBundleEntry[] matches;
}
public static class WorldRouteBundleIndex {
 public const int MaxTableBytes=33554432;
 static readonly string[] Targets={
  "environment/textures_tileable/decals/human/human_footprint_shoe_left_mud.xbm",
  "environment/textures_tileable/decals/human/human_footprint_shoe_right_mud.xbm"};
 static void Current(DateTime deadline){if(DateTime.UtcNow>=deadline)throw new IOException("Index cutoff expired");}
 static uint U(byte[] b,int o){return BitConverter.ToUInt32(b,o);}
 static string SHA(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static byte[] Read(FileStream f,int size,DateTime deadline){byte[] b=new byte[size];int at=0;while(at<size){Current(deadline);int n=f.Read(b,at,Math.Min(32768,size-at));if(n==0)throw new IOException("Short archive table");at+=n;Current(deadline);}return b;}
 static string PathName(byte[] b,int at){int end=at;while(end<at+256&&b[end]!=0)end++;if(end==at+256||end==at)throw new IOException("Unterminated/empty archive entry");string s=Encoding.GetEncoding(28591).GetString(b,at,end-at).Replace('\\','/');if(s.StartsWith("/")||s.IndexOf(':')>=0)throw new IOException("Absolute entry path");foreach(char c in s)if(c<32||c==127)throw new IOException("Control in entry path");foreach(string part in s.Split('/'))if(part==""||part=="."||part=="..")throw new IOException("Invalid entry components");return s;}
 public static WorldRouteBundleTable Scan(string path,DateTime deadline){return Scan(path,deadline,MaxTableBytes);}
 public static WorldRouteBundleTable Scan(string path,DateTime deadline,int tableBudget){
  if(tableBudget<0||tableBudget>MaxTableBytes)throw new IOException("Invalid table budget");
  uint admitted=0;try {
  Current(deadline);var before=new FileInfo(path);long length=before.Length,ticks=before.LastWriteTimeUtc.Ticks;
  using(var f=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read)){
   if(f.Length!=length||length<32)throw new IOException("Changed/short archive");byte[] header=Read(f,32,deadline);
   if(Encoding.ASCII.GetString(header,0,8)!="POTATO70")throw new IOException("Unsupported archive signature");
   uint tableBytes=U(header,16);if(tableBytes>MaxTableBytes||tableBytes>tableBudget)throw new IOException("Archive table byte bound");if(tableBytes==0||tableBytes%320!=0||32L+tableBytes>length)throw new IOException("Unsupported archive table layout");
   admitted=tableBytes;byte[] table=Read(f,(int)tableBytes,deadline);var found=new List<WorldRouteBundleEntry>();
   for(int at=0;at<table.Length;at+=320){Current(deadline);string name=PathName(table,at);bool match=false;foreach(string target in Targets)if(String.Equals(name,target,StringComparison.OrdinalIgnoreCase))match=true;
    if(!match)continue;uint size=U(table,at+276),zsize=U(table,at+280),offset=U(table,at+284),codec=U(table,at+316),crc=U(table,at+312);
    if(size==0||size>67108864||zsize==0||zsize>67108864||offset<32L+tableBytes||(long)offset+zsize>length||codec>5||(codec==0&&size!=zsize))throw new IOException("Unsupported matched entry metadata");
    if(found.Count>=64)throw new IOException("Too many matching entries");found.Add(new WorldRouteBundleEntry{depotPath=name,offset=offset,compressedBytes=zsize,bytes=size,compression=codec,crc32=crc,entryIndex=at/320});
   }
   Current(deadline);string headerHash=SHA(header),tableHash=SHA(table);Current(deadline);var after=new FileInfo(path);after.Refresh();
   if(after.Length!=length||after.LastWriteTimeUtc.Ticks!=ticks||f.Length!=length)throw new IOException("Archive changed during table observation");
   Current(deadline);return new WorldRouteBundleTable{archive=path,archiveBytes=length,lastWriteUtcTicks=ticks,headerSHA256=headerHash,tableSHA256=tableHash,entryCount=table.Length/320,tableBytes=table.Length,matches=found.ToArray()};
  }
  }catch(Exception error){error.Data["tableBytesBudgeted"]=admitted;throw;}
 }
}

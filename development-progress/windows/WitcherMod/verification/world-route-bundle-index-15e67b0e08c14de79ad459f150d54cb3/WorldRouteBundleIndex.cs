// Read-only observed POTATO70 version-5/304-byte shipping table trial.
// Grounding: exact captured installed header prefixes; legacy WolvenKit-7 uses 320.
// Large-archive matched offsets remain unverified: no wrap/high-word guesses.
using System;
using System.IO;
using System.Text;
using System.Security.Cryptography;
using System.Collections.Generic;
public sealed class WorldRouteBundleEntry {
 public string depotPath; public uint offset, compressedBytes, bytes, compression, crc32;
 public int entryIndex; public bool payloadOffsetVerified=true;
}
public sealed class WorldRouteBundleTable {
 public string archive, headerSHA256, tableSHA256;
 public long archiveBytes, lastWriteUtcTicks; public int entryCount, tableBytes;
 public uint archiveSizeLow, headerWord12;
 public string layout="POTATO70_v5_304_observed";
 public bool wholeArchiveHashVerified=false, payloadRead=false;
 public WorldRouteBundleEntry[] matches;
}
public static class WorldRouteBundleIndex {
 public const int MaxTableBytes=134217728, EntryBytes=304, BlockBytes=19456;
 static readonly string[] Targets={
  "environment/textures_tileable/decals/human/human_footprint_shoe_left_mud.xbm",
  "environment/textures_tileable/decals/human/human_footprint_shoe_right_mud.xbm"};
 static void Current(DateTime deadline){if(DateTime.UtcNow>=deadline)throw new IOException("Index cutoff expired");}
 static uint U(byte[] b,int o){return BitConverter.ToUInt32(b,o);}
 static string Hex(byte[] b){return BitConverter.ToString(b).Replace("-","").ToLowerInvariant();}
 static string SHA(byte[] b){using(var h=SHA256.Create())return Hex(h.ComputeHash(b));}
 static void Read(FileStream f,byte[] b,int size,DateTime deadline){int at=0;while(at<size){Current(deadline);int n=f.Read(b,at,size-at);if(n==0)throw new IOException("Short archive table");at+=n;Current(deadline);}}
 static string PathName(byte[] b,int at){int end=at;while(end<at+256&&b[end]!=0)end++;if(end==at+256||end==at)throw new IOException("Unterminated/empty archive entry");string s=Encoding.GetEncoding(28591).GetString(b,at,end-at).Replace('\\','/');if(s.StartsWith("/")||s.IndexOf(':')>=0)throw new IOException("Absolute entry path");foreach(char c in s)if(c<32||c==127)throw new IOException("Control in entry path");foreach(string part in s.Split('/'))if(part==""||part=="."||part=="..")throw new IOException("Invalid entry components");return s;}
 public static WorldRouteBundleTable Scan(string path,DateTime deadline){return Scan(path,deadline,MaxTableBytes);}
 public static WorldRouteBundleTable Scan(string path,DateTime deadline,int tableBudget){
  if(tableBudget<0||tableBudget>MaxTableBytes)throw new IOException("Invalid table budget");
  uint admitted=0;try {
   Current(deadline);var before=new FileInfo(path);long length=before.Length,ticks=before.LastWriteTimeUtc.Ticks;
   using(var f=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read)){
    if(f.Length!=length||length<32)throw new IOException("Changed/short archive");byte[] header=new byte[32];Read(f,header,32,deadline);
    if(Encoding.ASCII.GetString(header,0,8)!="POTATO70")throw new IOException("Unsupported archive signature");
    uint tableBytes=U(header,16);
    if(tableBytes>MaxTableBytes||tableBytes>tableBudget)throw new IOException("Archive table byte bound");
    if(tableBytes==0||tableBytes%EntryBytes!=0||32L+tableBytes>length||BitConverter.ToUInt16(header,20)!=5||U(header,22)!=32L+tableBytes||U(header,26)!=0||BitConverter.ToUInt16(header,30)!=0||U(header,8)!=(uint)((ulong)length&0xffffffffUL))throw new IOException("Unsupported observed v5 archive table layout");
    // Admit BEFORE any table read; failures retain the complete declared budget charge.
    admitted=tableBytes;byte[] block=new byte[BlockBytes];var found=new List<WorldRouteBundleEntry>();string tableHash;
    using(var hash=SHA256.Create()){
     for(int consumed=0;consumed<(int)tableBytes;){
      int count=Math.Min(BlockBytes,(int)tableBytes-consumed);Read(f,block,count,deadline);hash.TransformBlock(block,0,count,block,0);Current(deadline);
      for(int at=0;at<count;at+=EntryBytes){
       Current(deadline);string name=PathName(block,at);bool match=false;foreach(string target in Targets)if(String.Equals(name,target,StringComparison.OrdinalIgnoreCase))match=true;
       if(!match)continue;
       uint offset=U(block,at+272),high=U(block,at+276),size=U(block,at+280),zsize=U(block,at+284),crc=U(block,at+288),codec=U(block,at+292);
       if(length>UInt32.MaxValue||high!=0)throw new IOException("Matched large-archive payload offset unverified");
       if(size==0||size>67108864||zsize==0||zsize>67108864||offset<32L+tableBytes||(long)offset+zsize>length||codec>5||(codec==0&&size!=zsize)||U(block,at+296)!=0||U(block,at+300)!=0)throw new IOException("Unsupported matched entry metadata");
       if(found.Count>=64)throw new IOException("Too many matching entries");found.Add(new WorldRouteBundleEntry{depotPath=name,offset=offset,compressedBytes=zsize,bytes=size,compression=codec,crc32=crc,entryIndex=(consumed+at)/EntryBytes});
      }
      consumed+=count;
     }
     hash.TransformFinalBlock(new byte[0],0,0);tableHash=Hex(hash.Hash);
    }
    Current(deadline);string headerHash=SHA(header);Current(deadline);var after=new FileInfo(path);after.Refresh();
    if(after.Length!=length||after.LastWriteTimeUtc.Ticks!=ticks||f.Length!=length)throw new IOException("Archive changed during table observation");
    Current(deadline);return new WorldRouteBundleTable{archive=path,archiveBytes=length,lastWriteUtcTicks=ticks,headerSHA256=headerHash,tableSHA256=tableHash,entryCount=(int)tableBytes/EntryBytes,tableBytes=(int)tableBytes,archiveSizeLow=U(header,8),headerWord12=U(header,12),matches=found.ToArray()};
   }
  }catch(Exception error){error.Data["tableBytesBudgeted"]=admitted;throw;}
 }
}

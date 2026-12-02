using System;
using System.IO;
using System.Security.Cryptography;
using System.Collections.Generic;
// V7: ushort count at36, compression byte38. Native loader RVA2c816d2
// converts v6 to7; RVA2c8203b selects zlib for compression1. RVA2c83920
// uses table[mipIndex + part -1], then RVA2c82003 adds page*4096.
public sealed class TravelerV7Part {
 public int mipIndex,bytes,uncompressedBytes; public long offset;
 public string sha256,outputPath; public byte[] raw;
}
public sealed class TravelerV7Entry {
 public string side,depotName,cacheKey,tableRowSHA256;
 public ushort width,height,mips,slices;public byte format,format2,cube,compression;
 public uint uncompressedBytes;public int mipOffsets;public TravelerV7Part[] parts;
}
public sealed class TravelerV7Payload {
 public string path,state,modifiedUtc,tableSHA256,footerSHA256;public long bytes,bytesRead;
 public uint version;public TravelerV7Entry[] selected;
 public bool wholeCacheHashVerified=false,cacheSnapshotAtomic=false,footerChecksumVerified=false;
 public bool nativeTextureParserVerified=false,nativeCookVerified=false,nativeRenderVerified=false;
}
public static class TravelerV7PayloadReader {
 static void Deadline(DateTime d){if(DateTime.UtcNow>=d)throw new InvalidDataException("Payload cutoff expired");}
 static void Regular(string p){for(string at=Path.GetFullPath(p);at!=null;at=Path.GetDirectoryName(at))if((File.GetAttributes(at)&FileAttributes.ReparsePoint)!=0)throw new InvalidDataException("Payload reparse ancestor");if(!File.Exists(p))throw new InvalidDataException("Regular cache required");}
 static string SHA(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 sealed class Reader:IDisposable {
  readonly FileStream f;readonly DateTime deadline;readonly long budget;public long used;
  public Reader(string p,DateTime d,long b){f=new FileStream(p,FileMode.Open,FileAccess.Read,FileShare.Read,32768);deadline=d;budget=b;}
  public byte[] At(long at,int n){Deadline(deadline);if(at<0||n<0||n>32768||at>f.Length-n||used>budget-n)throw new InvalidDataException("Payload read bound");used+=n;f.Position=at;byte[] b=new byte[n];int done=0;while(done<n){Deadline(deadline);int k=f.Read(b,done,n-done);if(k==0)throw new EndOfStreamException();done+=k;}Deadline(deadline);return b;}
  public string Hash(long at,long n){using(var h=SHA256.Create()){while(n>0){int k=(int)Math.Min(32768,n);byte[] b=At(at,k);h.TransformBlock(b,0,k,null,0);n-=k;at+=k;}h.TransformFinalBlock(new byte[0],0,0);return BitConverter.ToString(h.Hash).Replace("-","").ToLowerInvariant();}}
  public void Dispose(){f.Dispose();}
 }
 public static TravelerV7Payload Read(string path,DateTime cutoff,long budget,long expectedBytes,string footerSHA,string tableSHA,string leftRowSHA,string rightRowSHA){
  if(budget<1||budget>134217728)throw new InvalidDataException("Payload budget");
  var meta=TravelerCacheMetadataReader.Observe(path,cutoff,budget,expectedBytes,footerSHA);
  if(meta.tableSHA256!=tableSHA)throw new InvalidDataException("Pinned native tables changed");
  var result=new TravelerV7Payload{path=meta.path,bytes=meta.bytes,modifiedUtc=meta.modifiedUtc,version=7,tableSHA256=tableSHA,footerSHA256=footerSHA,state="version7_native_layout_verified"};
  var selected=new TravelerV7Entry[2];var snapshots=new List<TravelerV7Part>();var mipRows=new List<byte[]>();long payloadBytes=0;
  using(var r=new Reader(path,cutoff,budget-meta.bytesRead)){
   for(int side=0;side<2;side++){
    var e=meta.selected[side];if(e.rowSHA256!=(side==0?leftRowSHA:rightRowSHA)||!e.nameStartMatches||!e.nameOrdinalMatches)throw new InvalidDataException("Pinned native target row/name changed");
    byte[] row=r.At(e.rowOffset,52);ushort count=BitConverter.ToUInt16(row,36);byte compression=row[38];
    if(count!=3||compression!=1||row[39]!=0||e.width!=256||e.height!=256||e.mips!=9||e.slices!=1||e.uncompressedBytes!=43704||e.format!=7||e.format2!=4||e.cube!=0||e.unknown!=0)throw new InvalidDataException("Exact supported v7 footprint shape/compression required");
    if(e.mipIndex<0||(long)e.mipIndex+count>meta.mipOffsets||e.compressedBytes<60||e.compressedBytes>32768||e.pageByteOffset>meta.tableStart-e.compressedBytes)throw new InvalidDataException("V7 selected entry bounds");
    byte[] offsets=r.At(meta.tableStart+(long)e.mipIndex*4,12);mipRows.Add(offsets);byte[] packet=r.At(e.pageByteOffset,(int)e.compressedBytes);
    var parts=new TravelerV7Part[4];int cursor=0;int[] plain={32768,8192,2048,696};
    for(int i=0;i<4;i++){
     if(i>0&&BitConverter.ToUInt32(offsets,(i-1)*4)!=(uint)cursor)throw new InvalidDataException("Native relative mip offset mismatch");
     if(cursor>packet.Length-9)throw new InvalidDataException("Mip header bound");uint z=BitConverter.ToUInt32(packet,cursor),n=BitConverter.ToUInt32(packet,cursor+4);
     if(z<6||z>32759||n!=plain[i]||packet[cursor+8]!=3-i||z>packet.Length-cursor-9)throw new InvalidDataException("Exact bounded mip header required");
     byte[] raw=new byte[(int)z+9];Array.Copy(packet,cursor,raw,0,raw.Length);
     parts[i]=new TravelerV7Part{mipIndex=3-i,bytes=raw.Length,uncompressedBytes=plain[i],offset=e.pageByteOffset+cursor,raw=raw,sha256=SHA(raw)};snapshots.Add(parts[i]);cursor+=raw.Length;
    }
    if(cursor!=packet.Length)throw new InvalidDataException("Complete selected packet size mismatch");payloadBytes+=packet.Length;if(payloadBytes>65536)throw new InvalidDataException("Two-entry payload bound");
    selected[side]=new TravelerV7Entry{side=e.side,depotName=e.depotName,cacheKey=e.cacheKey,tableRowSHA256=e.rowSHA256,width=e.width,height=e.height,mips=e.mips,slices=e.slices,format=e.format,format2=e.format2,cube=e.cube,compression=compression,uncompressedBytes=e.uncompressedBytes,mipOffsets=count,parts=parts};
   }
   if(r.Hash(meta.tableStart,meta.tableBytes)!=tableSHA)throw new InvalidDataException("Tables changed during payload read");
   for(int i=0;i<2;i++){var e=meta.selected[i];if(SHA(r.At(e.rowOffset,52))!=e.rowSHA256||SHA(r.At(meta.tableStart+(long)e.mipIndex*4,12))!=SHA(mipRows[i]))throw new InvalidDataException("Selected metadata changed");}
   foreach(var part in snapshots)if(SHA(r.At(part.offset,part.bytes))!=part.sha256)throw new InvalidDataException("Selected payload changed");
   if(SHA(r.At(meta.bytes-32,32))!=footerSHA)throw new InvalidDataException("Footer changed");result.bytesRead=meta.bytesRead+r.used;
  }
  Regular(path);var info=new FileInfo(path);Deadline(cutoff);if(info.Length!=meta.bytes||info.LastWriteTimeUtc.ToString("o")!=meta.modifiedUtc)throw new InvalidDataException("Cache identity changed after payload read");result.selected=selected;return result;
 }
}

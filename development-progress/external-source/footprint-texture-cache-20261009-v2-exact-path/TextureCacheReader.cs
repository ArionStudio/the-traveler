using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Security.Cryptography;

// Read-only implementation of the pinned WolvenKit-7 version6 cache layout.
// Unsupported versions do not produce selected payloads. No native-game hook.
public sealed class TravelerTexturePart {
 public long offset; public int bytes; public uint compressedBytes,uncompressedBytes;
 public byte mipIndex; public string sha256,outputPath; public byte[] raw;
}
public sealed class TravelerTextureEntry {
 public string side,depotName,cacheKey,tableRowSHA256;
 public int entryIndex; public long rowOffset,pageOffset;
 public uint compressedBytes,uncompressedBytes,alignment;
 public ushort width,height,mips,slices; public int mipOffsetIndex,mipOffsets;
 public byte format,format2,cube,unknown;
 public TravelerTexturePart[] parts;
}
public sealed class TravelerTextureCacheRead {
 public string path,state,reason,footerHex,footerSHA256,tableSHA256,modifiedUtc;
 public long bytes,bytesRead,tableStart,tableBytes; public uint version,usedPages,entries,stringBytes,mipOffsets;
 public bool wholeCacheHashVerified=false,cacheSnapshotAtomic=false,nativeTextureParserVerified=false,footerChecksumVerified=false;
 public TravelerTextureEntry[] selected=new TravelerTextureEntry[0];
}
public static class TravelerTextureCacheReader {
 public const int MaxTableBytes=67108864,MaxEntries=524288,MaxStringBytes=33554432,MaxMipOffsets=1048576;
 static readonly string[] Names={"environment\\textures_tileable\\decals\\human\\human_footprint_shoe_left_mud.xbm","environment\\textures_tileable\\decals\\human\\human_footprint_shoe_right_mud.xbm"};
 static readonly uint[] Keys={0x569c9fec,0x4838523b};
 static void Deadline(DateTime cutoff){if(DateTime.UtcNow>=cutoff)throw new InvalidDataException("Texture cache cutoff expired");}
 static void Regular(string path){for(string p=Path.GetFullPath(path);p!=null;p=Path.GetDirectoryName(p)){if((File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)throw new InvalidDataException("Texture cache reparse ancestor rejected");}if(!File.Exists(path))throw new InvalidDataException("Regular texture cache required");}
 static string Hex(byte[] b){return BitConverter.ToString(b).Replace("-","").ToLowerInvariant();}
 static string SHA(byte[] b){using(var h=SHA256.Create())return Hex(h.ComputeHash(b));}
 sealed class Reader:IDisposable {
  public readonly FileStream stream; readonly DateTime cutoff; readonly long budget;
  public long used; public Reader(string p,DateTime d,long b){cutoff=d;budget=b;stream=new FileStream(p,FileMode.Open,FileAccess.Read,FileShare.Read,32768);}
  public byte[] At(long at,int n){Deadline(cutoff);if(at<0||n<0||n>1048576||at>stream.Length-n)throw new InvalidDataException("Texture cache read bounds");if(used>budget-n)throw new InvalidDataException("Texture cache read budget");used+=n;stream.Position=at;byte[] b=new byte[n];int done=0;while(done<n){Deadline(cutoff);int got=stream.Read(b,done,Math.Min(32768,n-done));if(got==0)throw new EndOfStreamException("Texture cache short read");done+=got;}Deadline(cutoff);return b;}
  public void Dispose(){stream.Dispose();}
 }
 static uint U32(byte[] b,int i){return BitConverter.ToUInt32(b,i);}
 static int I32(byte[] b,int i){return BitConverter.ToInt32(b,i);}
 static ushort U16(byte[] b,int i){return BitConverter.ToUInt16(b,i);}
 static uint NameHash(string s){uint h=0;foreach(char c in s)h=unchecked(h*31+c);return h;}
 public static TravelerTextureCacheRead Read(string path,DateTime cutoff,long readBudget){
  Deadline(cutoff);Regular(path);var info=new FileInfo(path);long length=info.Length;DateTime modified=info.LastWriteTimeUtc;
  if(length<32||length>274877906944L||readBudget<32||readBudget>134217728)throw new InvalidDataException("Texture cache size/budget bounds");
  var result=new TravelerTextureCacheRead{path=Path.GetFullPath(path),bytes=length,modifiedUtc=modified.ToString("o"),state="unsupported"};
  using(var r=new Reader(path,cutoff,readBudget)){
   byte[] footer=r.At(length-32,32);result.footerHex=Hex(footer);result.footerSHA256=SHA(footer);
   result.usedPages=U32(footer,8);result.entries=U32(footer,12);result.stringBytes=U32(footer,16);result.mipOffsets=U32(footer,20);result.version=U32(footer,28);
   if(U32(footer,24)!=1415070536){result.reason="not_hcxt";}
   else if(result.version!=6){result.reason="unverified_cache_version";}
   else {
    if(result.entries<1||result.entries>MaxEntries||result.stringBytes>MaxStringBytes||result.mipOffsets>MaxMipOffsets)throw new InvalidDataException("Texture cache table count bounds");
    long rowBytes=(long)result.entries*52,mipBytes=(long)result.mipOffsets*4;
    long tables=rowBytes+result.stringBytes+mipBytes;
    if(tables>MaxTableBytes||tables>length-32||2*tables+96>readBudget)throw new InvalidDataException("Texture cache table byte bounds");
    long start=length-32-tables,stringsAt=start+mipBytes,rowsAt=stringsAt+result.stringBytes;
    if(start!=(long)result.usedPages*4096)throw new InvalidDataException("Texture cache version6 data/table boundary mismatch");
    result.tableStart=start;result.tableBytes=tables;
    // Stream all admitted metadata once; no all-name/all-row allocation.
    var nameIndices=new Dictionary<int,int>();int nameIndex=0,nameLength=0;StringBuilder name=new StringBuilder(256);
    int[] expectedOffsets={-1,-1};
    using(var hash=SHA256.Create()){
     for(long at=start;at<length-32;){Deadline(cutoff);int count=(int)Math.Min(32768,length-32-at);byte[] block=r.At(at,count);hash.TransformBlock(block,0,block.Length,null,0);
      for(int k=0;k<block.Length;k++){
       long location=at+k;if(location<stringsAt||location>=rowsAt)continue;
       byte value=block[k];if(value==0){if(nameIndex>=result.entries)throw new InvalidDataException("Too many texture cache names");string text=name.ToString();for(int side=0;side<2;side++)if(text==Names[side]){if(expectedOffsets[side]>=0)throw new InvalidDataException("Duplicate selected texture cache name");nameIndices.Add(nameIndex,side);expectedOffsets[side]=checked((int)(location-stringsAt+1));}nameIndex++;name.Clear();nameLength=0;}
       else{if(++nameLength>512||value<32||value==127)throw new InvalidDataException("Texture cache name encoding/bounds");name.Append((char)value);}
      }
      at+=count;
     }
     hash.TransformFinalBlock(new byte[0],0,0);result.tableSHA256=Hex(hash.Hash);
    }
    if(nameLength!=0||nameIndex!=result.entries)throw new InvalidDataException("Texture cache string table count/termination mismatch");
    var found=new List<TravelerTextureEntry>();
    foreach(var match in nameIndices){Deadline(cutoff);int side=match.Value;long at=rowsAt+(long)match.Key*52;byte[] row=r.At(at,52);
     if(U32(row,0)!=Keys[side]||NameHash(Names[side])!=Keys[side])throw new InvalidDataException("Selected texture name/key mismatch");
     int stringOffset=I32(row,4);
     // Pinned writer stores end-of-name offset; retain the observed value and
     // require that exact supported writer layout instead of guessing variants.
     if(stringOffset!=expectedOffsets[side])throw new InvalidDataException("Unverified texture name offset convention");
     var e=new TravelerTextureEntry{side=side==0?"left":"right",depotName=Names[side],cacheKey=Keys[side].ToString("x8"),entryIndex=match.Key,rowOffset=at,tableRowSHA256=SHA(row),pageOffset=U32(row,8),compressedBytes=U32(row,12),uncompressedBytes=U32(row,16),alignment=U32(row,20),width=U16(row,24),height=U16(row,26),mips=U16(row,28),slices=U16(row,30),mipOffsetIndex=I32(row,32),mipOffsets=I32(row,36),format=row[48],format2=row[49],cube=row[50],unknown=row[51]};
     if(e.width!=256||e.height!=256||e.mips!=9||e.slices!=1||e.format!=7||e.format2!=4||e.cube!=0||e.mipOffsets!=3||e.uncompressedBytes!=43704||e.compressedBytes<40||e.compressedBytes>262144)throw new InvalidDataException("Unverified footprint cache texture layout");
     if(e.mipOffsetIndex<3||e.mipOffsetIndex>result.mipOffsets)throw new InvalidDataException("Selected mip table index bounds");
     long position=e.pageOffset*4096L,begin=position;uint[] sizes={32768,8192,2048,696};var parts=new List<TravelerTexturePart>();
     for(int part=0;part<4;part++){
      Deadline(cutoff);if(position<0||position>start-9)throw new InvalidDataException("Selected payload overlaps metadata");byte[] header=r.At(position,9);uint z=U32(header,0),plain=U32(header,4);byte index=header[8];
      if(z<6||z>65536||plain!=sizes[part]||index!=(byte)(3-part)||position+9+z>start)throw new InvalidDataException("Selected mip payload bounds/layout");
      byte[] raw=r.At(position,checked((int)(9+z)));parts.Add(new TravelerTexturePart{offset=position,bytes=raw.Length,compressedBytes=z,uncompressedBytes=plain,mipIndex=index,sha256=SHA(raw),raw=raw});position+=9+z;
     }
     byte[] mipTable=r.At(start+(long)(e.mipOffsetIndex-3)*4,12);
     for(int i=0;i<3;i++)if(parts[i+1].offset>UInt32.MaxValue||U32(mipTable,i*4)!=(uint)parts[i+1].offset)throw new InvalidDataException("Selected mip table offset mismatch");
     if(position-begin!=e.compressedBytes)throw new InvalidDataException("Selected compressed texture length mismatch");
     // Exact footer/table/row observations are rechecked, including admitted
     // metadata even when no target matched. This is not a whole-cache hash.
     e.parts=parts.ToArray();found.Add(e);
    }
    found.Sort((a,b)=>String.CompareOrdinal(a.side,b.side));result.selected=found.ToArray();result.state="version6_metadata_verified";result.reason=found.Count==2?"two_selected_entries":"selected_entries_incomplete";
    using(var hash=SHA256.Create()){
     for(long at=start;at<length-32;){int n=(int)Math.Min(32768,length-32-at);byte[] block=r.At(at,n);hash.TransformBlock(block,0,n,null,0);at+=n;}hash.TransformFinalBlock(new byte[0],0,0);if(Hex(hash.Hash)!=result.tableSHA256)throw new InvalidDataException("Texture metadata changed during selected read");
    }
   }
   foreach(var e in result.selected){
    if(SHA(r.At(e.rowOffset,52))!=e.tableRowSHA256)throw new InvalidDataException("Selected texture row changed");
    foreach(var part in e.parts)if(SHA(r.At(part.offset,part.bytes))!=part.sha256)throw new InvalidDataException("Selected texture payload changed");
   }
   if(r.stream.Length!=length)throw new InvalidDataException("Texture cache length changed during read");
   if(SHA(r.At(length-32,32))!=result.footerSHA256)throw new InvalidDataException("Texture footer changed during read");
   result.bytesRead=r.used;
  }
  Regular(path);info.Refresh();Deadline(cutoff);if(info.Length!=length||info.LastWriteTimeUtc!=modified)throw new InvalidDataException("Texture cache path changed during read");
  return result;
 }
}

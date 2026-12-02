using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Security.Cryptography;

// Diagnostic observation only. The old primary 52-byte layout is a hypothesis
// checked against the exact observed footer, never an enabled v7 decoder.
public sealed class TravelerCacheMetadataEntry {
 public string side,depotName,cacheKey,rowHex,rowSHA256;
 public int rowIndex; public long rowOffset,pageByteOffset;
 public uint stringOffset,pageOffset,compressedBytes,uncompressedBytes;
 public ushort width,height,mips,slices; public int mipIndex,mipCount;
 public byte format,format2,cube,unknown;
 public int observedNameStart,observedNameEnd,observedNameOrdinal;
 public bool nameStartMatches,nameEndMatches,nameOrdinalMatches;
 public string firstHeaderHex,firstHeaderSHA256,firstHeaderState;
 public string firstIndexMipHex,firstIndexMipSHA256,endIndexMipHex,endIndexMipSHA256;
 public uint[] firstIndexMipValues,endIndexMipValues;
}
public sealed class TravelerCacheMetadata {
 public string path,state,footerHex,footerSHA256,tableSHA256,modifiedUtc;
 public long bytes,bytesRead,tableStart,tableBytes;
 public uint version,usedPages,entries,stringBytes,mipOffsets;
 public TravelerCacheMetadataEntry[] selected;
 public bool version7DecoderVerified=false,payloadExtracted=false;
 public bool wholeCacheHashVerified=false,cacheSnapshotAtomic=false,footerChecksumVerified=false;
 public bool nativeTextureParserVerified=false,nativeCookVerified=false,nativeRenderVerified=false;
}
public static class TravelerCacheMetadataReader {
 static readonly string[] Names={"environment\\textures_tileable\\decals\\human\\human_footprint_shoe_left_mud.xbm","environment\\textures_tileable\\decals\\human\\human_footprint_shoe_right_mud.xbm"};
 static readonly uint[] Keys={0x569c9fec,0x4838523b};
 static void Deadline(DateTime cutoff){if(DateTime.UtcNow>=cutoff)throw new InvalidDataException("Metadata cutoff expired");}
 static void Regular(string path){for(string p=Path.GetFullPath(path);p!=null;p=Path.GetDirectoryName(p)){if((File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)throw new InvalidDataException("Metadata reparse ancestor rejected");}if(!File.Exists(path))throw new InvalidDataException("Regular cache required");}
 static string Hex(byte[] b){return BitConverter.ToString(b).Replace("-","").ToLowerInvariant();}
 static string SHA(byte[] b){using(var h=SHA256.Create())return Hex(h.ComputeHash(b));}
 static uint U32(byte[] b,int i){return BitConverter.ToUInt32(b,i);}
 static int I32(byte[] b,int i){return BitConverter.ToInt32(b,i);}
 static ushort U16(byte[] b,int i){return BitConverter.ToUInt16(b,i);}
 sealed class Reader:IDisposable {
  public readonly FileStream stream; readonly DateTime cutoff;readonly long budget;public long used;
  public Reader(string path,DateTime d,long b){cutoff=d;budget=b;stream=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,32768);}
  public byte[] At(long at,int n){Deadline(cutoff);if(at<0||n<0||n>32768||at>stream.Length-n||used>budget-n)throw new InvalidDataException("Metadata read bounds/budget");used+=n;stream.Position=at;byte[] b=new byte[n];int done=0;while(done<n){Deadline(cutoff);int got=stream.Read(b,done,n-done);if(got==0)throw new EndOfStreamException("Metadata short read");done+=got;}Deadline(cutoff);return b;}
  public string Hash(long at,long n){using(var hash=SHA256.Create()){long end=checked(at+n);while(at<end){int count=(int)Math.Min(32768,end-at);byte[] b=At(at,count);hash.TransformBlock(b,0,count,null,0);at+=count;}hash.TransformFinalBlock(new byte[0],0,0);return Hex(hash.Hash);}}
  public void Dispose(){stream.Dispose();}
 }
 static uint[] Values(byte[] raw){return new uint[]{U32(raw,0),U32(raw,4),U32(raw,8)};}
 public static TravelerCacheMetadata Observe(string path,DateTime cutoff,long budget,long expectedBytes,string expectedFooterSHA256){
  Deadline(cutoff);Regular(path);var info=new FileInfo(path);long length=info.Length;DateTime modified=info.LastWriteTimeUtc;
  if(length!=expectedBytes||length<32||length>274877906944L||budget<32||budget>134217728||expectedFooterSHA256==null||expectedFooterSHA256.Length!=64)throw new InvalidDataException("Pinned cache size/budget required");
  var result=new TravelerCacheMetadata{path=Path.GetFullPath(path),bytes=length,modifiedUtc=modified.ToString("o"),state="diagnostic_old_layout_hypothesis"};
  using(var r=new Reader(path,cutoff,budget)){
   byte[] footer=r.At(length-32,32);result.footerHex=Hex(footer);result.footerSHA256=SHA(footer);
   if(result.footerSHA256!=expectedFooterSHA256)throw new InvalidDataException("Pinned native footer changed");
   result.version=U32(footer,28);result.usedPages=U32(footer,8);result.entries=U32(footer,12);result.stringBytes=U32(footer,16);result.mipOffsets=U32(footer,20);
   if(result.version!=7||U32(footer,24)!=1415070536)throw new InvalidDataException("Exact observed HCXT v7 required");
   if(result.entries<1||result.entries>524288||result.stringBytes>33554432||result.mipOffsets>1048576)throw new InvalidDataException("Metadata count bounds");
   long rowsBytes=(long)result.entries*52,mipsBytes=(long)result.mipOffsets*4;
   long tables=rowsBytes+mipsBytes+result.stringBytes;
   // Three complete observations plus bounded selected raw rows/headers.
   if(tables>67108864||tables>length-32||3*tables+512>budget)throw new InvalidDataException("Metadata byte bounds");
   long start=length-32-tables,stringsAt=start+mipsBytes,rowsAt=stringsAt+result.stringBytes;
   if(start!=(long)result.usedPages*4096)throw new InvalidDataException("Old-layout boundary hypothesis rejected");
   result.tableStart=start;result.tableBytes=tables;result.tableSHA256=r.Hash(start,tables);
   int[] nameStarts={-1,-1},nameEnds={-1,-1},ordinals={-1,-1};int ordinal=0,nameStart=0,nameLength=0;
   StringBuilder name=new StringBuilder(256);
   for(long at=stringsAt;at<rowsAt;){int n=(int)Math.Min(32768,rowsAt-at);byte[] block=r.At(at,n);for(int k=0;k<n;k++){
    long location=at+k;if(block[k]==0){if(ordinal>=result.entries)throw new InvalidDataException("Metadata name count bound");string text=name.ToString();for(int side=0;side<2;side++)if(text==Names[side]){if(nameStarts[side]>=0)throw new InvalidDataException("Duplicate target name");nameStarts[side]=nameStart;nameEnds[side]=checked((int)(location-stringsAt+1));ordinals[side]=ordinal;}ordinal++;nameStart=checked((int)(location-stringsAt+1));name.Clear();nameLength=0;}
    else{if(++nameLength>512||block[k]<32||block[k]==127)throw new InvalidDataException("Metadata name bounds/encoding");name.Append((char)block[k]);}
   }at+=n;}
   if(nameLength!=0||ordinal!=result.entries)throw new InvalidDataException("Old-layout string count hypothesis rejected");
   TravelerCacheMetadataEntry[] found=new TravelerCacheMetadataEntry[2];
   for(long at=rowsAt;at<length-32;){int count=(int)Math.Min(52*512,length-32-at);byte[] block=r.At(at,count);for(int offset=0;offset<count;offset+=52){uint key=U32(block,offset);int side=key==Keys[0]?0:key==Keys[1]?1:-1;if(side<0)continue;if(found[side]!=null)throw new InvalidDataException("Duplicate target key");
    byte[] row=new byte[52];Array.Copy(block,offset,row,0,52);int rowIndex=checked((int)((at+offset-rowsAt)/52));
    var e=new TravelerCacheMetadataEntry{side=side==0?"left":"right",depotName=Names[side],cacheKey=key.ToString("x8"),rowHex=Hex(row),rowSHA256=SHA(row),rowIndex=rowIndex,rowOffset=at+offset,stringOffset=U32(row,4),pageOffset=U32(row,8),compressedBytes=U32(row,12),uncompressedBytes=U32(row,16),width=U16(row,24),height=U16(row,26),mips=U16(row,28),slices=U16(row,30),mipIndex=I32(row,32),mipCount=I32(row,36),format=row[48],format2=row[49],cube=row[50],unknown=row[51],observedNameStart=nameStarts[side],observedNameEnd=nameEnds[side],observedNameOrdinal=ordinals[side]};
    e.nameStartMatches=nameStarts[side]>=0&&e.stringOffset==nameStarts[side];e.nameEndMatches=nameEnds[side]>=0&&e.stringOffset==nameEnds[side];e.nameOrdinalMatches=ordinals[side]==rowIndex;
    e.pageByteOffset=(long)e.pageOffset*4096;e.firstHeaderState="page_outside_old_data_boundary";
    if(e.pageByteOffset<=start-9){byte[] h=r.At(e.pageByteOffset,9);e.firstHeaderHex=Hex(h);e.firstHeaderSHA256=SHA(h);e.firstHeaderState="raw_header_observed_only";}
    // Observe both competing primary conventions. Never select or follow one.
    if(e.mipCount==3&&e.mipIndex>=0&&(long)e.mipIndex+3<=result.mipOffsets){byte[] raw=r.At(start+(long)e.mipIndex*4,12);e.firstIndexMipHex=Hex(raw);e.firstIndexMipSHA256=SHA(raw);e.firstIndexMipValues=Values(raw);}
    if(e.mipCount==3&&e.mipIndex>=3&&e.mipIndex<=result.mipOffsets){byte[] raw=r.At(start+(long)(e.mipIndex-3)*4,12);e.endIndexMipHex=Hex(raw);e.endIndexMipSHA256=SHA(raw);e.endIndexMipValues=Values(raw);}
    found[side]=e;
   }at+=count;}
   if(found[0]==null||found[1]==null||nameStarts[0]<0||nameStarts[1]<0)throw new InvalidDataException("Two exact target rows and names required for observation");
   if(r.Hash(start,tables)!=result.tableSHA256)throw new InvalidDataException("Metadata changed during observation");
   foreach(var e in found){if(SHA(r.At(e.rowOffset,52))!=e.rowSHA256)throw new InvalidDataException("Target row changed");if(e.firstHeaderSHA256!=null&&SHA(r.At(e.pageByteOffset,9))!=e.firstHeaderSHA256)throw new InvalidDataException("Raw header changed");if(e.firstIndexMipSHA256!=null&&SHA(r.At(start+(long)e.mipIndex*4,12))!=e.firstIndexMipSHA256)throw new InvalidDataException("First-index metadata changed");if(e.endIndexMipSHA256!=null&&SHA(r.At(start+(long)(e.mipIndex-3)*4,12))!=e.endIndexMipSHA256)throw new InvalidDataException("End-index metadata changed");}
   if(r.stream.Length!=length||SHA(r.At(length-32,32))!=result.footerSHA256)throw new InvalidDataException("Cache footer/size changed");result.bytesRead=r.used;result.selected=found;
  }
  Regular(path);info.Refresh();Deadline(cutoff);if(info.Length!=length||info.LastWriteTimeUtc!=modified)throw new InvalidDataException("Cache metadata changed after read");return result;
 }
}

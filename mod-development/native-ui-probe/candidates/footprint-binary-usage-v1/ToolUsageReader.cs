using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

public static class TravelerToolUsageReader
{
    const int BlockBytes=32768, OverlapBytes=2048, MaxHits=256, PerTermHits=16;
    static readonly string[] Terms={"uncookonly","uncookext","unbundleonly","targetfile","targetdir","imgfmt","uncook","texture.cache","texturecache","Usage:","-help","Command not found"};
    static void Deadline(long ticks) {if(DateTime.UtcNow.Ticks>=ticks)throw new TimeoutException("Read-only tool string cutoff expired");}
    public static Dictionary<string,object> Scan(string path,string expectedSHA,long deadlineTicks)
    {
        Deadline(deadlineTicks);
        FileInfo before=new FileInfo(path);
        if(!before.Exists || before.Length<1 || before.Length>536870912L || (before.Attributes&FileAttributes.ReparsePoint)!=0)
            throw new InvalidDataException("Bounded regular tool binary required");
        long size=before.Length,mtime=before.LastWriteTimeUtc.Ticks;
        List<Dictionary<string,object>> hits=new List<Dictionary<string,object>>();
        Dictionary<string,int> counts=new Dictionary<string,int>();
        HashSet<string> seen=new HashSet<string>();
        foreach(string term in Terms)counts[term]=0;
        byte[] block=new byte[BlockBytes],carry=new byte[OverlapBytes];
        int carrySize=0;long consumed=0;bool capped=false;
        string digest;
        using(SHA256 hash=SHA256.Create())
        using(FileStream stream=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read))
        {
            if(stream.Length!=size)throw new InvalidDataException("Tool changed before read");
            while(consumed<size)
            {
                Deadline(deadlineTicks);
                int wanted=(int)Math.Min(BlockBytes,size-consumed),n=stream.Read(block,0,wanted);
                if(n<1)throw new EndOfStreamException("Incomplete tool read");
                hash.TransformBlock(block,0,n,block,0);
                byte[] window=new byte[carrySize+n];
                Buffer.BlockCopy(carry,0,window,0,carrySize);Buffer.BlockCopy(block,0,window,carrySize,n);
                long start=consumed-carrySize;
                for(int encoding=0;encoding<3;encoding++)
                {
                    Deadline(deadlineTicks);
                    int skip=encoding==2?1:0;
                    int bytes=window.Length-skip;
                    string text=encoding==0?Encoding.GetEncoding(28591).GetString(window):Encoding.Unicode.GetString(window,skip,bytes-(bytes%2));
                    foreach(string term in Terms)
                    {
                        Deadline(deadlineTicks);
                        if(counts[term]>=PerTermHits){capped=true;continue;}
                        int at=0;
                        while(at<text.Length)
                        {
                            Deadline(deadlineTicks);
                            int found=text.IndexOf(term,at,StringComparison.OrdinalIgnoreCase);
                            if(found<0)break;at=found+term.Length;
                            long offset=start+skip+(encoding==0?found:2L*found);
                            if(consumed+n<size && offset+1024>consumed+n)continue;
                            string key=term+":"+(encoding==0?"ascii":"utf16le")+":"+offset;
                            // The overlap gives context without publishing duplicate hits.
                            if(!seen.Add(key))continue;
                            if(counts[term]>=PerTermHits || hits.Count>=MaxHits){capped=true;break;}
                            counts[term]++;
                            int from=Math.Max(0,found-128),length=Math.Min(512,text.Length-from);
                            StringBuilder safe=new StringBuilder(length);
                            for(int c=from;c<from+length;c++)
                            {
                                char v=text[c];safe.Append(v>=32&&v<=126?v:' ');
                            }
                            Dictionary<string,object> hit=new Dictionary<string,object>();
                            hit["term"]=term;hit["encoding"]=encoding==0?"ascii":"utf16le";
                            hit["byteOffset"]=offset;hit["context"]=safe.ToString();
                            hit["contextByteOffset"]=start+skip+(encoding==0?from:2L*from);
                            hits.Add(hit);
                        }
                    }
                }
                consumed+=n;carrySize=Math.Min(OverlapBytes,window.Length);
                Buffer.BlockCopy(window,window.Length-carrySize,carry,0,carrySize);
            }
            Deadline(deadlineTicks);
            if(stream.ReadByte()!=-1 || stream.Length!=size)throw new InvalidDataException("Tool length changed during read");
            hash.TransformFinalBlock(new byte[0],0,0);
            digest=BitConverter.ToString(hash.Hash).Replace("-","").ToLowerInvariant();
        }
        Deadline(deadlineTicks);FileInfo after=new FileInfo(path);
        if(after.Length!=size || after.LastWriteTimeUtc.Ticks!=mtime || (after.Attributes&FileAttributes.ReparsePoint)!=0 || digest!=expectedSHA)
            throw new InvalidDataException("Exact unchanged pinned tool binary required");
        Dictionary<string,object> result=new Dictionary<string,object>();
        result["sha256"]=digest;result["bytes"]=consumed;result["modifiedUtc"]=after.LastWriteTimeUtc.ToString("o");
        result["hits"]=hits;result["terms"]=Terms;result["boundedHitsTruncated"]=capped;
        result["blockBytes"]=BlockBytes;result["overlapBytes"]=OverlapBytes;result["maxHits"]=MaxHits;
        result["maxHitsPerTerm"]=PerTermHits;result["maxContextCharacters"]=512;
        Deadline(deadlineTicks);return result;
    }
}

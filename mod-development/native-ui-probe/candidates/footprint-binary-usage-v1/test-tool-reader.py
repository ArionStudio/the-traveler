import hashlib,json,os,subprocess,tempfile,unittest,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
DOTNET=Path('/home/user/.local/share/sage-toolkit/dotnet/dotnet')
PROGRAM=r'''
using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Security.Cryptography;
public class Program {
 static int checks=0;
 static void Require(bool v,string msg){if(!v)throw new Exception(msg);checks++;}
 static string Sha(byte[] b){using(SHA256 s=SHA256.Create())return BitConverter.ToString(s.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static Dictionary<string,object> Scan(string path,byte[] data){return TravelerToolUsageReader.Scan(path,Sha(data),DateTime.UtcNow.AddSeconds(10).Ticks);}
 public static void Main(){string root=Path.Combine(Path.GetTempPath(),"usage-reader-fixture-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(root);
 try{
  string p=Path.Combine(root,"fixture.bin");byte[] bytes=new byte[100000];
  byte[] a=Encoding.ASCII.GetBytes("uncookonly -indir -outdir Usage: uncook TARGETFILE");Buffer.BlockCopy(a,0,bytes,32763,a.Length);
  byte[] w=Encoding.Unicode.GetBytes("Usage: uncookext imgfmt texture.cache");Buffer.BlockCopy(w,0,bytes,65527,w.Length);File.WriteAllBytes(p,bytes);
  Dictionary<string,object> r=Scan(p,bytes);List<Dictionary<string,object>> hits=(List<Dictionary<string,object>>)r["hits"];
  Require((long)r["bytes"]==bytes.Length,"complete bounded hash");
  Require(hits.Exists(h=>(string)h["term"]=="uncookonly"&&(string)h["encoding"]=="ascii"&&(long)h["byteOffset"]==32763),"ASCII cross-block exact offset");
  Require(hits.Exists(h=>(string)h["term"]=="Usage:"&&(string)h["encoding"]=="utf16le"&&(long)h["byteOffset"]==65527),"odd-aligned UTF16 cross-block exact offset");
  Require(hits.Exists(h=>(string)h["term"]=="targetfile"),"case insensitive option");
  Require(hits.TrueForAll(h=>((string)h["context"]).Length<=512),"context bounds");
  Require(hits.FindAll(h=>(string)h["term"]=="uncookonly"&&(long)h["byteOffset"]==32763).Count==1,"overlap duplicates removed");
  try{TravelerToolUsageReader.Scan(p,new string('f',64),DateTime.UtcNow.AddSeconds(10).Ticks);throw new Exception("wrong hash accepted");}catch(InvalidDataException){checks++;}
  try{TravelerToolUsageReader.Scan(Path.Combine(root,"missing"),Sha(bytes),DateTime.UtcNow.AddSeconds(-1).Ticks);throw new Exception("expired accepted");}catch(TimeoutException){checks++;}
  byte[] many=Encoding.ASCII.GetBytes(new string(' ',150000).Replace(" ","uncook "));File.WriteAllBytes(p,many);r=Scan(p,many);hits=(List<Dictionary<string,object>>)r["hits"];
  Require(hits.FindAll(h=>(string)h["term"]=="uncook").Count==16 && (bool)r["boundedHitsTruncated"],"many hits remain bounded");
  using(FileStream f=new FileStream(p,FileMode.Create,FileAccess.Write)){f.SetLength(536870913L);}
  try{TravelerToolUsageReader.Scan(p,Sha(bytes),DateTime.UtcNow.AddSeconds(10).Ticks);throw new Exception("oversize accepted");}catch(InvalidDataException){checks++;}
  Console.WriteLine("ACTUAL_READER_CHECKS="+checks);
 }finally{Directory.Delete(root,true);}}
}
'''
class Reader(unittest.TestCase):
 def test_actual_csharp_streaming_reader_on_owned_synthetic_files(self):
  with tempfile.TemporaryDirectory(prefix='tool-usage-native-')as temp:
   root=Path(temp);(root/'Fixture.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><ImplicitUsings>disable</ImplicitUsings><Nullable>disable</Nullable></PropertyGroup></Project>')
   (root/'Program.cs').write_text(PROGRAM);(root/'ToolUsageReader.cs').write_bytes((HERE/'ToolUsageReader.cs').read_bytes())
   result=subprocess.run([str(DOTNET),'run','--project',str(root/'Fixture.csproj'),'--verbosity','quiet'],capture_output=True,text=True,timeout=90,env={**os.environ,'DOTNET_CLI_TELEMETRY_OPTOUT':'1'})
   self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('ACTUAL_READER_CHECKS=10',result.stdout)
 def test_owned_script_has_no_tool_execution_or_unbounded_binary_read(self):
  spec=importlib.util.spec_from_file_location('usage_prepare',HERE/'prepare.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  with tempfile.TemporaryDirectory()as temp:
   root=mod.prepare(Path(temp)/'candidate');script=(root/'read-tool-usage.ps1').read_text();source=(root/'ToolUsageReader.cs').read_text();plan=json.loads((root/'plan.json').read_text())
   self.assertIn('[IO.FileMode]::CreateNew',script);self.assertIn("536870912",source);self.assertIn('Deadline(deadlineTicks)',source);self.assertIn('finally{$f.Dispose()};Deadline',script)
   for bad in ('Start-Process','Process.Start','ReadAllBytes','Get-Content -LiteralPath $tool'):
    self.assertNotIn(bad,script+source)
   self.assertFalse(plan['nativeToolExecuted']);self.assertFalse(plan['uncookFlagsApproved'])
   manifest=json.loads((root/'sha256-manifest.json').read_text())
   for name,row in manifest.items():self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(),row['sha256'])
if __name__=='__main__':unittest.main()

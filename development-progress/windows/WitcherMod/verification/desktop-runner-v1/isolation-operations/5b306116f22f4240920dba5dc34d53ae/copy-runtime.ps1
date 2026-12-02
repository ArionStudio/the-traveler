param([Parameter(Mandatory=$true)][string]$OperationId,[Parameter(Mandatory=$true)][string]$ExpectedSpecSHA256)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Set-StrictMode -Version Latest
if ($OperationId -cnotmatch '^[0-9a-f]{32}$') {throw 'Invalid operation ID'}
if ($ExpectedSpecSHA256 -cnotmatch '^[0-9a-f]{64}$') {throw 'Pinned spec SHA256 required'}
Add-Type -AssemblyName System.Web.Extensions
Add-Type -TypeDefinition @'
// Owned automation executor only. No editor/game launch, save or profile writes.
using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Diagnostics;

public static class TravelerIsolatedCopy {
 const int Chunk=1048576,MaxFiles=300000,MaxEntries=600000,MaxJson=268435456;
 const long MaxBytes=171798691840,MaxFile=137438953472;
 static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
 static Dictionary<string,object> Obj(params object[] values){var d=new Dictionary<string,object>();for(int i=0;i<values.Length;i+=2)d.Add((string)values[i],values[i+1]);return d;}
 public static void Deadline(DateTimeOffset cutoff){if(DateTimeOffset.UtcNow>=cutoff)throw new IOException("Copy authorization expired");}
 static string Hex(byte[] value){return BitConverter.ToString(value).Replace("-","").ToLowerInvariant();}
 public static void NoReparse(string path){
  string cursor=Path.GetFullPath(path);
  while(!String.IsNullOrEmpty(cursor)){
   if(File.Exists(cursor)||Directory.Exists(cursor))if((File.GetAttributes(cursor)&FileAttributes.ReparsePoint)!=0)throw new IOException("Reparse ancestry forbidden");
   string parent=Path.GetDirectoryName(cursor);if(parent==cursor)break;cursor=parent;
  }
 }
 public static string HashBytes(byte[] value){using(var hash=SHA256.Create())return Hex(hash.ComputeHash(value));}
 public static string HashStream(Stream input,byte[] buffer,DateTimeOffset cutoff){
  using(var hash=SHA256.Create()){
   while(true){Deadline(cutoff);int n=input.Read(buffer,0,buffer.Length);Deadline(cutoff);if(n==0)break;hash.TransformBlock(buffer,0,n,buffer,0);}
   Deadline(cutoff);hash.TransformFinalBlock(new byte[0],0,0);return Hex(hash.Hash);
  }
 }
 public static string HashFile(string path,byte[] buffer,DateTimeOffset cutoff){
  Deadline(cutoff);NoReparse(path);
  using(var stream=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,4096,FileOptions.SequentialScan))return HashStream(stream,buffer,cutoff);
 }
 public static void WriteEvidence(string path,object value,DateTimeOffset cutoff,bool authorized){
  if(authorized)Deadline(cutoff);NoReparse(path);
  var serializer=new JavaScriptSerializer();serializer.MaxJsonLength=MaxJson;serializer.RecursionLimit=32;
  byte[] data=Utf8.GetBytes(serializer.Serialize(value));if(data.Length>MaxJson)throw new IOException("JSON evidence exceeds bound");
  if(authorized)Deadline(cutoff);
  string temporary=path+"."+Guid.NewGuid().ToString("N")+".tmp";
  using(var stream=new FileStream(temporary,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
   for(int i=0;i<data.Length;i+=Chunk){if(authorized)Deadline(cutoff);stream.Write(data,i,Math.Min(Chunk,data.Length-i));}
   stream.Flush(true);
  }
  if(authorized)Deadline(cutoff);
  // Literal CLR null avoids PowerShell5's null-to-empty-string marshaling.
  if(File.Exists(path))File.Replace(temporary,path,null);else File.Move(temporary,path);
 }
 public static string CompressEvidence(string path,byte[] buffer,DateTimeOffset cutoff){
  Deadline(cutoff);NoReparse(path);string destination=path+".gz";NoReparse(destination);
  using(var input=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,4096,FileOptions.SequentialScan))
  using(var output=new FileStream(destination,FileMode.CreateNew,FileAccess.Write,FileShare.None,4096,FileOptions.SequentialScan)){
   using(var gzip=new GZipStream(output,CompressionMode.Compress,true)){
    while(true){Deadline(cutoff);int n=input.Read(buffer,0,buffer.Length);Deadline(cutoff);if(n==0)break;gzip.Write(buffer,0,n);}
    Deadline(cutoff);
   }
   Deadline(cutoff);output.Flush(true);
  }
  return HashFile(destination,buffer,cutoff);
 }
 sealed class Entry {public string Full,Relative;public long Bytes;}
 static List<Entry> Inventory(string root,DateTimeOffset cutoff){
  Deadline(cutoff);NoReparse(root);string prefix=Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar;
  var folders=new Stack<string>();folders.Push(root);var files=new List<Entry>();var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);int count=0;
  while(folders.Count>0){
   Deadline(cutoff);string folder=folders.Pop();NoReparse(folder);
   foreach(string path in Directory.EnumerateFileSystemEntries(folder)){
    Deadline(cutoff);if(++count>MaxEntries)throw new IOException("Tree entry bound exceeded");
    var attrs=File.GetAttributes(path);if((attrs&FileAttributes.ReparsePoint)!=0)throw new IOException("Reparse tree entry forbidden");
    if((attrs&FileAttributes.Directory)!=0){folders.Push(path);continue;}
    string full=Path.GetFullPath(path);if(!full.StartsWith(prefix,StringComparison.OrdinalIgnoreCase))throw new IOException("Source escaped root");
    string relative=full.Substring(prefix.Length).Replace('\\','/');
    if(relative.Length>512||relative.IndexOf(':')>=0||!seen.Add(relative))throw new IOException("Invalid/duplicate relative path");
    long size=new FileInfo(full).Length;if(size<0||size>MaxFile)throw new IOException("Source file byte bound exceeded");
    files.Add(new Entry{Full=full,Relative=relative,Bytes=size});if(files.Count>MaxFiles)throw new IOException("Runtime file count bound exceeded");
   }
  }
  if(files.Count<1)throw new IOException("Empty runtime inventory");
  files.Sort((a,b)=>StringComparer.Ordinal.Compare(a.Full,b.Full));return files;
 }
 static object Row(string path,string hash,long bytes){return Obj("path",path,"sha256",hash,"bytes",bytes,"regular",true,"reparsePoint",false);}
 static byte[] ReadBounded(Stream stream,int maximum,DateTimeOffset cutoff){
  if(stream.Length>maximum)throw new IOException("Bounded gameconf required");
  var value=new byte[(int)stream.Length];int done=0;
  while(done<value.Length){Deadline(cutoff);int n=stream.Read(value,done,value.Length-done);Deadline(cutoff);if(n==0)throw new IOException("Short gameconf read");done+=n;}
  return value;
 }
 public static Dictionary<string,object> Copy(string source,string runtime,string operationRoot,string operationId,string title,string documents,string fixture,string fixtureHash,long fixtureBytes,string specHash,string executorHash,int pid,string started,DateTimeOffset cutoff){
  string phase="source_inventory";int copied=0;long total=0;byte[] buffer=new byte[Chunk];string receiptPath=operationRoot+"/copy.receipt.json";
  try{
   Deadline(cutoff);NoReparse(source);NoReparse(runtime);NoReparse(documents);NoReparse(fixture);
   if(File.Exists(runtime)||Directory.Exists(runtime))throw new IOException("Runtime destination must be new");
   string profile=documents+"/"+title;NoReparse(profile);if(File.Exists(profile)||Directory.Exists(profile))throw new IOException("Owned unique profile must be absent");
   if(new FileInfo(fixture).Length!=fixtureBytes||HashFile(fixture,buffer,cutoff)!=fixtureHash)throw new IOException("Fixture source changed");
   var files=Inventory(source,cutoff);foreach(var file in files){total+=file.Bytes;if(total>MaxBytes)throw new IOException("Total runtime byte bound exceeded");}
   var drive=new DriveInfo(Path.GetPathRoot(runtime));if(drive.AvailableFreeSpace<total+1073741824)throw new IOException("Insufficient owned-runtime free space");
   Deadline(cutoff);Directory.CreateDirectory(runtime);
   var sourceRows=new List<object>();var destinationRows=new List<object>();var sourceHashes=new List<string>();var destinationHashes=new List<string>();var destinationSizes=new List<long>();
   byte[] originalGameconf=null;phase="copying";
   foreach(var file in files){
    Deadline(cutoff);NoReparse(file.Full);string destination=runtime+"/"+file.Relative;NoReparse(destination);string sourceHash,destinationHash;long destinationSize;
    // FileShare.Read denies source write/delete during the single read/copy.
    using(var input=new FileStream(file.Full,FileMode.Open,FileAccess.Read,FileShare.Read,4096,FileOptions.SequentialScan)){
     if(input.Length!=file.Bytes)throw new IOException("Source metadata changed");
     Deadline(cutoff);Directory.CreateDirectory(Path.GetDirectoryName(destination));
     using(var output=new FileStream(destination,FileMode.CreateNew,FileAccess.Write,FileShare.None,4096,FileOptions.SequentialScan)){
      if(String.Equals(file.Relative,"bin/gameconf.cfg",StringComparison.OrdinalIgnoreCase)){
       originalGameconf=ReadBounded(input,65536,cutoff);sourceHash=HashBytes(originalGameconf);string text=Utf8.GetString(originalGameconf);
       var matches=Regex.Matches(text,"(?m)^([ \\t]*title[ \\t]+)\"([^\"\\r\\n]+)\"([ \\t]*\\r?$)");
       if(matches.Count!=1||matches[0].Groups[2].Value!="The Witcher 3")throw new IOException("Exactly one original gameconf title required");
       var value=matches[0].Groups[2];byte[] changed=Utf8.GetBytes(text.Substring(0,value.Index)+title+text.Substring(value.Index+value.Length));
       Deadline(cutoff);output.Write(changed,0,changed.Length);destinationHash=HashBytes(changed);destinationSize=changed.Length;
      }else{
       using(var hash=SHA256.Create()){
        while(true){Deadline(cutoff);int n=input.Read(buffer,0,buffer.Length);Deadline(cutoff);if(n==0)break;hash.TransformBlock(buffer,0,n,buffer,0);Deadline(cutoff);output.Write(buffer,0,n);}
        hash.TransformFinalBlock(new byte[0],0,0);sourceHash=Hex(hash.Hash);destinationHash=sourceHash;destinationSize=input.Length;
       }
      }
      Deadline(cutoff);output.Flush(true);
     }
    }
    sourceRows.Add(Row(file.Relative,sourceHash,file.Bytes));destinationRows.Add(Row(file.Relative,destinationHash,destinationSize));sourceHashes.Add(sourceHash);destinationHashes.Add(destinationHash);destinationSizes.Add(destinationSize);copied++;
    if(copied%4096==0)WriteEvidence(operationRoot+"/copy.progress.json",Obj("operationId",operationId,"pid",pid,"phase",phase,"filesCopied",copied,"filesTotal",files.Count,"observedUtc",DateTimeOffset.UtcNow.ToString("o")),cutoff,true);
   }
   phase="source_after";var after=Inventory(source,cutoff);if(after.Count!=files.Count)throw new IOException("Source membership changed");
   for(int i=0;i<files.Count;i++){Deadline(cutoff);if(after[i].Relative!=files[i].Relative||after[i].Bytes!=files[i].Bytes||HashFile(after[i].Full,buffer,cutoff)!=sourceHashes[i])throw new IOException("Source bytes/membership changed");}
   phase="destination_membership";var actual=Inventory(runtime,cutoff);if(actual.Count!=files.Count)throw new IOException("Destination membership changed");
   // This complete final byte readback is mandatory, not an expected-hash flag.
   for(int i=0;i<files.Count;i++){Deadline(cutoff);if(actual[i].Relative!=files[i].Relative||actual[i].Bytes!=destinationSizes[i]||HashFile(actual[i].Full,buffer,cutoff)!=destinationHashes[i])throw new IOException("Destination bytes/membership changed");}
   Deadline(cutoff);NoReparse(runtime);NoReparse(source);NoReparse(documents);NoReparse(profile);
   if(File.Exists(profile)||Directory.Exists(profile))throw new IOException("Owned profile appeared before bootstrap");
   if(new FileInfo(fixture).Length!=fixtureBytes||HashFile(fixture,buffer,cutoff)!=fixtureHash)throw new IOException("Fixture source changed after copy");
   if(originalGameconf==null)throw new IOException("Missing copied gameconf");
   phase="evidence";string inventoryPath=operationRoot+"/runtime-inventory.json",readbackPath=operationRoot+"/runtime-readback.json";
   WriteEvidence(inventoryPath,Obj("schemaVersion",1,"operationId",operationId,"sourceRoot",source,"documentsRoot",documents,"inventoryComplete",true,"sourceAfterVerified",true,"gameconfBase64",Convert.ToBase64String(originalGameconf),"files",sourceRows),cutoff,true);
   WriteEvidence(readbackPath,Obj("schemaVersion",1,"operationId",operationId,"runtimeRoot",runtime,"complete",true,"files",destinationRows,"sourceAncestorsVerified",true,"runtimeAncestorsVerified",true,"profileAncestorsVerified",true,"destinationCreatedNew",true,"personalProfileCopied",false,"fixtureCopied",false),cutoff,true);
   string inventoryHash=HashFile(inventoryPath,buffer,cutoff),readbackHash=HashFile(readbackPath,buffer,cutoff);
   string inventoryGzipHash=CompressEvidence(inventoryPath,buffer,cutoff),readbackGzipHash=CompressEvidence(readbackPath,buffer,cutoff);
   Deadline(cutoff);phase="completed";
   var receipt=Obj("schemaVersion",1,"operationId",operationId,"pid",pid,"startedUtc",started,"completedUtc",DateTimeOffset.UtcNow.ToString("o"),"phase",phase,"complete",true,"executorSHA256",executorHash,"specSHA256",specHash,"runtimeRoot",runtime,"filesCopied",copied,"sourceBytes",total,"inventorySHA256",inventoryHash,"readbackSHA256",readbackHash,"inventoryGzipSHA256",inventoryGzipHash,"readbackGzipSHA256",readbackGzipHash,"sourceAtomicityVerified",false,"editorLaunched",false,"fixtureCopied",false,"personalProfileCopied",false);
   WriteEvidence(receiptPath,receipt,cutoff,true);return receipt;
  }catch(Exception error){
   if(!File.Exists(receiptPath))WriteEvidence(receiptPath,Obj("schemaVersion",1,"operationId",operationId,"pid",pid,"phase","failed","failedStage",phase,"complete",false,"filesCopied",copied,"observedUtc",DateTimeOffset.UtcNow.ToString("o"),"error",error.Message,"editorLaunched",false,"fixtureCopied",false,"personalProfileCopied",false),cutoff,false);
   throw;
  }
 }
 public static string Smoke(string root){
  string prefix="C:/WitcherMod/verification/desktop-runner-v1/isolation-fixtures/";
  string normalized=Path.GetFullPath(root).Replace('\\','/');
  if(!normalized.StartsWith(prefix,StringComparison.Ordinal)||!Regex.IsMatch(normalized.Substring(prefix.Length),"^[0-9a-f]{32}$"))throw new IOException("New owned fixture root required");
  NoReparse(root);if(Directory.Exists(root)||File.Exists(root))throw new IOException("Fixture already attempted");
  Directory.CreateDirectory(root);string source=root+"/source",target=root+"/runtime",operation=root+"/operation",documents=root+"/Documents",fixture=root+"/fixture.sav";
  Directory.CreateDirectory(source+"/bin");Directory.CreateDirectory(source+"/r4data");Directory.CreateDirectory(operation);Directory.CreateDirectory(documents);
  File.WriteAllBytes(fixture,new byte[]{1,2,3});File.WriteAllBytes(source+"/bin/gameconf.cfg",Utf8.GetBytes("\uFEFFr4 {\r\n title \"The Witcher 3\"\r\n}\r\n"));
  byte[] small=Utf8.GetBytes("owned-small-copy-fixture\n");for(int i=0;i<1000;i++)File.WriteAllBytes(source+"/r4data/"+i.ToString("D4")+".txt",small);
  var cutoff=DateTimeOffset.UtcNow.AddMinutes(2);string repeated=operation+"/repeat.json";
  WriteEvidence(repeated,Obj("value",1),cutoff,true);WriteEvidence(repeated,Obj("value",2),cutoff,true);WriteEvidence(repeated,Obj("value",3),cutoff,true);
  if(File.ReadAllText(repeated)!="{\"value\":3}")throw new IOException("Repeated atomic replacement failed");
  var clock=Stopwatch.StartNew();var receipt=Copy(source,target,operation,new string('a',32),"TheTraveler-Fixture",documents,fixture,HashBytes(new byte[]{1,2,3}),3,new string('b',64),new string('c',64),Process.GetCurrentProcess().Id,DateTimeOffset.UtcNow.ToString("o"),cutoff);
  if((int)receipt["filesCopied"]!=1001||(bool)receipt["complete"]!=true||!File.Exists(source+"/bin/gameconf.cfg"))throw new IOException("Fixture copy verification failed");
  foreach(string name in new string[]{"runtime-inventory.json","runtime-readback.json"}){
   using(var input=File.OpenRead(operation+"/"+name+".gz"))using(var gzip=new GZipStream(input,CompressionMode.Decompress)){
    if(HashStream(gzip,new byte[Chunk],cutoff)!=(string)receipt[name=="runtime-inventory.json"?"inventorySHA256":"readbackSHA256"])throw new IOException("Compressed transport changed raw evidence");
   }
  }
  byte[] patched=File.ReadAllBytes(target+"/bin/gameconf.cfg");if(patched.Length<3||patched[0]!=239||patched[1]!=187||patched[2]!=191)throw new IOException("Fixture BOM was lost");
  var serializer=new JavaScriptSerializer();return serializer.Serialize(Obj("fixtureRoot",root,"gameconfBOMPreserved",true,"gzipRawHashesVerified",true,"repeatedAtomicReplacement",true,"filesCopied",1001,"elapsedMs",clock.ElapsedMilliseconds,"filesPerSecond",1001000.0/Math.Max(1,clock.ElapsedMilliseconds),"sourceAfterVerified",true,"completeDestinationReadback",true,"editorLaunched",false,"gameplayAuthorized",false,"profileCopied",false,"nativeFullRuntimeVerified",false));
 }
}

'@ -ReferencedAssemblies @([System.Web.Script.Serialization.JavaScriptSerializer].Assembly.Location,'System.dll','System.Core.dll')

$ownedBase='C:/WitcherMod/verification/desktop-runner-v1'
$official='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit'
$operationRoot=$ownedBase+'/isolation-operations/'+$OperationId
$runtime=$ownedBase+'/runtime/'+$OperationId
$specPath=$operationRoot+'/spec.json';$startedPath=$operationRoot+'/copy.started.json';$receiptPath=$operationRoot+'/copy.receipt.json'
$reservedByThis=$false
[TravelerIsolatedCopy]::NoReparse($operationRoot)
if (-not [IO.Directory]::Exists($operationRoot)) {throw 'Prepared operation directory required'}
if ([IO.File]::Exists($startedPath) -or [IO.File]::Exists($receiptPath)) {throw 'Operation already attempted; no replay'}
try {
 [TravelerIsolatedCopy]::NoReparse($PSCommandPath)
 if ((Get-Item -LiteralPath $PSCommandPath).Length -gt 65536) {throw 'Bounded executor source required'}
 $executorBytes=[IO.File]::ReadAllBytes($PSCommandPath)
 if ($executorBytes.Length -gt 65536) {throw 'Executor changed beyond bound'}
 $executorHash=[TravelerIsolatedCopy]::HashBytes($executorBytes)
 $started=[DateTimeOffset]::UtcNow.ToString('o')
 $reserved=[IO.File]::Open($startedPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 $reservedByThis=$true
 try {$bytes=[Text.Encoding]::UTF8.GetBytes((@{schemaVersion=1;operationId=$OperationId;pid=$PID;startedUtc=$started;executorSHA256=$executorHash;phase='copy_started';runtimeRoot=$runtime}|ConvertTo-Json -Compress));$reserved.Write($bytes,0,$bytes.Length);$reserved.Flush($true)} finally {$reserved.Dispose()}
 [TravelerIsolatedCopy]::NoReparse($specPath)
 if ((Get-Item -LiteralPath $specPath).Length -gt 65536) {throw 'Bounded prepared spec required'}
 $specBytes=[IO.File]::ReadAllBytes($specPath)
 if ($specBytes.Length -gt 65536) {throw 'Prepared spec changed beyond bound'}
 $specHash=[TravelerIsolatedCopy]::HashBytes($specBytes)
 if ($specHash -cne $ExpectedSpecSHA256) {throw 'Prepared spec SHA256 mismatch'}
 $spec=[Text.Encoding]::UTF8.GetString($specBytes)|ConvertFrom-Json
 if ($spec.schemaVersion -ne 1 -or $spec.operationId -cne $OperationId -or $spec.sourceRoot -cne $official -or $spec.runtimeRoot -cne $runtime -or $executorHash -cne $spec.executorSHA256) {throw 'Spec ownership/executor mismatch'}
 if ($spec.notAfterUtc -isnot [string] -or $spec.notAfterUtc -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$') {throw 'Explicit UTC copy cutoff required'}
 $deadline=[DateTimeOffset]::Parse($spec.notAfterUtc,[Globalization.CultureInfo]::InvariantCulture)
 [TravelerIsolatedCopy]::Deadline($deadline)
 if (@(Get-Process -Name editor -ErrorAction SilentlyContinue).Count -ne 0) {throw 'Editor must be absent before source capture'}
 $documents=[Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments).Replace('\','/').TrimEnd('/')
 if ([IO.Path]::GetFileName($documents) -ine 'Documents') {throw 'Observed Documents known folder required'}
 $fixture=[IO.Path]::GetFullPath([string]$spec.fixturePath).Replace('\','/')
 if (-not $fixture.StartsWith($ownedBase+'/baseline/',[StringComparison]::OrdinalIgnoreCase) -or -not $fixture.EndsWith('.sav',[StringComparison]::OrdinalIgnoreCase)) {throw 'Only owned baseline fixture permitted'}
 if (($spec.fixtureBytes -isnot [int] -and $spec.fixtureBytes -isnot [long]) -or $spec.fixtureBytes -le 0 -or $spec.fixtureBytes -gt 134217728 -or $spec.fixtureSHA256 -cnotmatch '^[0-9a-f]{64}$') {throw 'Invalid fixture observation'}
 # All file/hash/JSON loops execute once inside CLR, with one reused 1 MiB buffer.
 $receipt=[TravelerIsolatedCopy]::Copy($official,$runtime,$operationRoot,$OperationId,('TheTraveler-Verification-'+$OperationId),$documents,$fixture,[string]$spec.fixtureSHA256,[long]$spec.fixtureBytes,$specHash,$executorHash,$PID,$started,$deadline)
 $receipt|ConvertTo-Json -Depth 3 -Compress
} catch {
 if ($reservedByThis -and -not [IO.File]::Exists($receiptPath)) {
  $errorReceipt=@{schemaVersion=1;operationId=$OperationId;pid=$PID;phase='failed';failedStage='validation';complete=$false;filesCopied=0;observedUtc=[DateTimeOffset]::UtcNow.ToString('o');error=$_.Exception.Message;editorLaunched=$false;fixtureCopied=$false;personalProfileCopied=$false}
  [TravelerIsolatedCopy]::WriteEvidence($receiptPath,$errorReceipt,[DateTimeOffset]::MinValue,$false)
 }
 throw
}

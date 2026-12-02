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
using System.Runtime.InteropServices;
using System.ComponentModel;
using Microsoft.Win32.SafeHandles;

public static class TravelerIsolatedCopy {
 const int Chunk=1048576,MaxFiles=300000,MaxEntries=600000,MaxJson=268435456;
 const long MaxBytes=171798691840,MaxFile=137438953472;
 static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
 static Dictionary<string,object> Obj(params object[] values){var d=new Dictionary<string,object>();for(int i=0;i<values.Length;i+=2)d.Add((string)values[i],values[i+1]);return d;}
 public static void Deadline(DateTimeOffset cutoff){if(DateTimeOffset.UtcNow>=cutoff)throw new IOException("Copy authorization expired");}
 static string Hex(byte[] value){return BitConverter.ToString(value).Replace("-","").ToLowerInvariant();}
 public static void NoReparse(string path){
  string cursor=TravelerCopyFS.Canonical(path);
  while(!String.IsNullOrEmpty(cursor)){
   uint? attributes=TravelerCopyFS.Attributes(cursor);if(attributes.HasValue&&(attributes.Value&1024)!=0)throw new IOException("Reparse ancestry forbidden");
   string parent=TravelerCopyFS.Parent(cursor);if(parent==cursor)break;cursor=parent;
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
  using(var stream=TravelerCopyFS.Read(path))return HashStream(stream,buffer,cutoff);
 }
 public static void WriteEvidence(string path,object value,DateTimeOffset cutoff,bool authorized){
  if(authorized)Deadline(cutoff);NoReparse(path);
  var serializer=new JavaScriptSerializer();serializer.MaxJsonLength=MaxJson;serializer.RecursionLimit=32;
  byte[] data=Utf8.GetBytes(serializer.Serialize(value));if(data.Length>MaxJson)throw new IOException("JSON evidence exceeds bound");
  if(authorized)Deadline(cutoff);
  string temporary=path+"."+Guid.NewGuid().ToString("N")+".tmp";
  using(var stream=TravelerCopyFS.New(temporary)){
   for(int i=0;i<data.Length;i+=Chunk){if(authorized)Deadline(cutoff);stream.Write(data,i,Math.Min(Chunk,data.Length-i));}
   stream.Flush(true);
  }
  if(authorized)Deadline(cutoff);
  // Native ReplaceFileW passes literal CLR null, including extended paths.
  TravelerCopyFS.AtomicPublish(temporary,path,authorized?cutoff:DateTimeOffset.MaxValue);
 }
 public static string CompressEvidence(string path,byte[] buffer,DateTimeOffset cutoff){
  Deadline(cutoff);NoReparse(path);string destination=path+".gz";NoReparse(destination);
  using(var input=TravelerCopyFS.Read(path))
  using(var output=TravelerCopyFS.New(destination)){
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
  Deadline(cutoff);NoReparse(root);string prefix=TravelerCopyFS.Canonical(root).TrimEnd('\\')+'\\';
  var folders=new Stack<string>();folders.Push(root);var files=new List<Entry>();var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);int count=0;
  while(folders.Count>0){
   Deadline(cutoff);string folder=folders.Pop();NoReparse(folder);
   foreach(string path in TravelerCopyFS.Enumerate(folder)){
    Deadline(cutoff);if(++count>MaxEntries)throw new IOException("Tree entry bound exceeded");
    uint? observed=TravelerCopyFS.Attributes(path);if(!observed.HasValue)throw new IOException("Enumerated source entry disappeared: "+path);uint attrs=observed.Value;if((attrs&1024)!=0)throw new IOException("Reparse tree entry forbidden");
    if((attrs&16)!=0){folders.Push(path);continue;}
    string full=TravelerCopyFS.Canonical(path);if(!full.StartsWith(prefix,StringComparison.OrdinalIgnoreCase))throw new IOException("Source escaped root");
    string relative=full.Substring(prefix.Length).Replace('\\','/');
    if(relative.Length>512||relative.IndexOf(':')>=0||!seen.Add(relative))throw new IOException("Invalid/duplicate relative path");
    long size=TravelerCopyFS.Length(full);if(size<0||size>MaxFile)throw new IOException("Source file byte bound exceeded");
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
 static Dictionary<string,object> ReadReuseEvidence(string path,DateTimeOffset cutoff){
  Deadline(cutoff);NoReparse(path);
  using(var stream=TravelerCopyFS.Read(path)){
   byte[] raw=ReadBounded(stream,262144,cutoff);
   var serializer=new JavaScriptSerializer();serializer.MaxJsonLength=262144;serializer.RecursionLimit=16;
   return serializer.Deserialize<Dictionary<string,object>>(Utf8.GetString(raw));
  }
 }
 static Dictionary<string,Entry> ReuseInventory(string source,string runtime,string operationId,string documents,string reuseRoot,string reuseReceiptHash,int reuseExpectedFiles,List<Entry> current,DateTimeOffset cutoff,out int changedCacheCount,out int obsoleteCacheCount){
  changedCacheCount=0;obsoleteCacheCount=0;
  const string Base="C:/WitcherMod/verification/desktop-runner-v1";
  string oldPath=TravelerCopyFS.Canonical(reuseRoot).Replace('\\','/');
  string prefix=Base+"/runtime/";
  if(!oldPath.StartsWith(prefix,StringComparison.Ordinal)||!Regex.IsMatch(oldPath.Substring(prefix.Length),"^[0-9a-f]{32}$")||
     !Regex.IsMatch(operationId,"^[0-9a-f]{32}$")||reuseExpectedFiles<1||reuseExpectedFiles>MaxFiles||
     reuseReceiptHash==null||!Regex.IsMatch(reuseReceiptHash,"^[0-9a-f]{64}$"))throw new IOException("Exact owned retired partial reuse scope required");
  string oldId=oldPath.Substring(prefix.Length);
  if(oldId==operationId||TravelerCopyFS.Canonical(runtime).Replace('\\','/')!=prefix+operationId||
     String.Equals(TravelerCopyFS.Canonical(source),TravelerCopyFS.Canonical(oldPath),StringComparison.OrdinalIgnoreCase))throw new IOException("Reuse must target a distinct new owned runtime");
  string oldOperation=Base+"/isolation-operations/"+oldId;
  string receiptPath=oldOperation+"/copy.receipt.json";
  Dictionary<string,object> failed;
  Deadline(cutoff);NoReparse(receiptPath);
  using(var input=TravelerCopyFS.Read(receiptPath)){
   byte[] raw=ReadBounded(input,262144,cutoff);
   if(HashBytes(raw)!=reuseReceiptHash)throw new IOException("Pinned old failed receipt changed");
   var serializer=new JavaScriptSerializer();serializer.MaxJsonLength=262144;serializer.RecursionLimit=16;
   failed=serializer.Deserialize<Dictionary<string,object>>(Utf8.GetString(raw));
  }
  if(failed==null||!failed.ContainsKey("operationId")||!(failed["operationId"]is string)||(string)failed["operationId"]!=oldId||
     !failed.ContainsKey("phase")||!(failed["phase"]is string)||(string)failed["phase"]!="failed"||
     !failed.ContainsKey("failedStage")||!(failed["failedStage"]is string)||(string)failed["failedStage"]!="copying"||
     !failed.ContainsKey("complete")||!(failed["complete"]is bool)||(bool)failed["complete"]||
     !failed.ContainsKey("filesCopied")||!(failed["filesCopied"]is int)||(int)failed["filesCopied"]!=reuseExpectedFiles||
     !failed.ContainsKey("pid")||!(failed["pid"]is int)||(int)failed["pid"]<=0)throw new IOException("Exact incomplete copying receipt required");
  try{using(var previous=Process.GetProcessById((int)failed["pid"]))if(!previous.HasExited)throw new IOException("Old copy process must be gone before reuse");}catch(ArgumentException){}
  if(Process.GetProcessesByName("editor").Length!=0)throw new IOException("Any editor blocks partial reuse");
  string oldProfile=documents+"/TheTraveler-Verification-"+oldId;NoReparse(oldProfile);
  if(TravelerCopyFS.FileExists(oldProfile)||TravelerCopyFS.DirectoryExists(oldProfile))throw new IOException("Old partial profile must be absent");
  var retired=ReadReuseEvidence(oldOperation+"/reuse.retired.json",cutoff);
  if(retired==null||!retired.ContainsKey("oldOperationId")||!(retired["oldOperationId"]is string)||(string)retired["oldOperationId"]!=oldId||
     !retired.ContainsKey("newOperationId")||!(retired["newOperationId"]is string)||(string)retired["newOperationId"]!=operationId||
     !retired.ContainsKey("reuseReceiptHash")||!(retired["reuseReceiptHash"]is string)||(string)retired["reuseReceiptHash"]!=reuseReceiptHash||
     !retired.ContainsKey("reuseExpectedFiles")||!(retired["reuseExpectedFiles"]is int)||(int)retired["reuseExpectedFiles"]!=reuseExpectedFiles)throw new IOException("Old copy must be durably retired for this exact new operation");
  var old=Inventory(oldPath,cutoff);
  if(old.Count!=reuseExpectedFiles)throw new IOException("Retired partial membership differs from failed count");
  var sourceFiles=new Dictionary<string,Entry>(StringComparer.OrdinalIgnoreCase);foreach(var file in current)sourceFiles.Add(file.Relative,file);
  var result=new Dictionary<string,Entry>(StringComparer.OrdinalIgnoreCase);
  foreach(var file in old){
   Entry native;
   if(!sourceFiles.TryGetValue(file.Relative,out native)){obsoleteCacheCount++;continue;}
   if(!String.Equals(file.Relative,"bin/gameconf.cfg",StringComparison.OrdinalIgnoreCase)&&file.Bytes!=native.Bytes){changedCacheCount++;continue;}
   result.Add(file.Relative,file);
  }
  return result;
 }
 public static Dictionary<string,object> Copy(string source,string runtime,string operationRoot,string operationId,string title,string documents,string fixture,string fixtureHash,long fixtureBytes,string specHash,string executorHash,int pid,string started,DateTimeOffset cutoff,string reuseRoot=null,string reuseReceiptHash=null,int reuseExpectedFiles=0){
  string phase="source_inventory";int copied=0,reused=0,changedCacheCount=0,obsoleteCacheCount=0;long total=0,reuseBytes=0;byte[] buffer=new byte[Chunk];string receiptPath=operationRoot+"/copy.receipt.json";
  try{
   Deadline(cutoff);NoReparse(source);NoReparse(runtime);NoReparse(documents);NoReparse(fixture);
   if(TravelerCopyFS.FileExists(runtime)||TravelerCopyFS.DirectoryExists(runtime))throw new IOException("Runtime destination must be new");
   string profile=documents+"/"+title;NoReparse(profile);if(TravelerCopyFS.FileExists(profile)||TravelerCopyFS.DirectoryExists(profile))throw new IOException("Owned unique profile must be absent");
   if(TravelerCopyFS.Length(fixture)!=fixtureBytes||HashFile(fixture,buffer,cutoff)!=fixtureHash)throw new IOException("Fixture source changed");
   var files=Inventory(source,cutoff);foreach(var file in files){total+=file.Bytes;if(total>MaxBytes)throw new IOException("Total runtime byte bound exceeded");}
   var reuse=new Dictionary<string,Entry>(StringComparer.OrdinalIgnoreCase);
   if(reuseRoot!=null){
    if(title!="TheTraveler-Verification-"+operationId||TravelerCopyFS.Canonical(operationRoot).Replace('\\','/')!="C:/WitcherMod/verification/desktop-runner-v1/isolation-operations/"+operationId)throw new IOException("Reuse new operation/title must have exact owned scope");
    phase="reuse_validation";reuse=ReuseInventory(source,runtime,operationId,documents,reuseRoot,reuseReceiptHash,reuseExpectedFiles,files,cutoff,out changedCacheCount,out obsoleteCacheCount);
   }else if(reuseReceiptHash!=null||reuseExpectedFiles!=0)throw new IOException("Reuse metadata without an explicit retired root forbidden");
   var drive=new DriveInfo(TravelerCopyFS.Canonical(runtime).Substring(0,3));if(drive.AvailableFreeSpace<total+1073741824)throw new IOException("Insufficient owned-runtime free space");
   Deadline(cutoff);TravelerCopyFS.CreateDirectory(runtime);
   var sourceRows=new List<object>();var destinationRows=new List<object>();var sourceHashes=new List<string>();var destinationHashes=new List<string>();var destinationSizes=new List<long>();
   byte[] originalGameconf=null;phase="copying";
   foreach(var file in files){
    Deadline(cutoff);NoReparse(file.Full);bool moved=false;string destination=runtime+"/"+file.Relative;NoReparse(destination);string sourceHash="",destinationHash="";long destinationSize=0;
    // FileShare.Read denies source write/delete during the single read/copy.
    using(var input=TravelerCopyFS.Read(file.Full)){
     if(input.Length!=file.Bytes)throw new IOException("Source metadata changed");
     Deadline(cutoff);TravelerCopyFS.CreateDirectory(TravelerCopyFS.Parent(destination));
     Entry old;
     if(!String.Equals(file.Relative,"bin/gameconf.cfg",StringComparison.OrdinalIgnoreCase)&&reuse.TryGetValue(file.Relative,out old)){
      sourceHash=HashStream(input,buffer,cutoff);
      if(HashFile(old.Full,buffer,cutoff)==sourceHash){
      Deadline(cutoff);NoReparse(old.Full);NoReparse(destination);
      if(TravelerCopyFS.Length(old.Full)!=file.Bytes)throw new IOException("Retired file size changed before move");
      if(TravelerCopyFS.FileExists(destination)||TravelerCopyFS.DirectoryExists(destination))throw new IOException("Reuse destination must remain absent");
      TravelerCopyFS.MoveNew(old.Full,destination);
      Deadline(cutoff);NoReparse(destination);
      if(!TravelerCopyFS.FileExists(destination)||TravelerCopyFS.FileExists(old.Full)||TravelerCopyFS.Length(destination)!=file.Bytes)throw new IOException("Retired file move result invalid");
      destinationHash=sourceHash;destinationSize=file.Bytes;reused++;reuseBytes+=file.Bytes;moved=true;
      }else changedCacheCount++;
      if(!moved)input.Position=0;
     }
     if(!moved)using(var output=TravelerCopyFS.New(destination)){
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
    if(copied%4096==0)WriteEvidence(operationRoot+"/copy.progress.json",Obj("operationId",operationId,"pid",pid,"phase",phase,"filesCopied",copied,"filesReused",reused,"cacheChangedFiles",changedCacheCount,"cacheObsoleteFiles",obsoleteCacheCount,"filesTotal",files.Count,"observedUtc",DateTimeOffset.UtcNow.ToString("o")),cutoff,true);
   }
   phase="source_after";var after=Inventory(source,cutoff);if(after.Count!=files.Count)throw new IOException("Source membership changed");
   for(int i=0;i<files.Count;i++){Deadline(cutoff);if(after[i].Relative!=files[i].Relative||after[i].Bytes!=files[i].Bytes||HashFile(after[i].Full,buffer,cutoff)!=sourceHashes[i])throw new IOException("Source bytes/membership changed");}
   phase="destination_membership";var actual=Inventory(runtime,cutoff);if(actual.Count!=files.Count)throw new IOException("Destination membership changed");
   // This complete final byte readback is mandatory, not an expected-hash flag.
   for(int i=0;i<files.Count;i++){Deadline(cutoff);if(actual[i].Relative!=files[i].Relative||actual[i].Bytes!=destinationSizes[i]||HashFile(actual[i].Full,buffer,cutoff)!=destinationHashes[i])throw new IOException("Destination bytes/membership changed");}
   Deadline(cutoff);NoReparse(runtime);NoReparse(source);NoReparse(documents);NoReparse(profile);
   if(TravelerCopyFS.FileExists(profile)||TravelerCopyFS.DirectoryExists(profile))throw new IOException("Owned profile appeared before bootstrap");
   if(TravelerCopyFS.Length(fixture)!=fixtureBytes||HashFile(fixture,buffer,cutoff)!=fixtureHash)throw new IOException("Fixture source changed after copy");
   if(originalGameconf==null)throw new IOException("Missing copied gameconf");
   phase="evidence";string inventoryPath=operationRoot+"/runtime-inventory.json",readbackPath=operationRoot+"/runtime-readback.json";
   WriteEvidence(inventoryPath,Obj("schemaVersion",1,"operationId",operationId,"sourceRoot",source,"documentsRoot",documents,"inventoryComplete",true,"sourceAfterVerified",true,"gameconfBase64",Convert.ToBase64String(originalGameconf),"files",sourceRows),cutoff,true);
   WriteEvidence(readbackPath,Obj("schemaVersion",1,"operationId",operationId,"runtimeRoot",runtime,"complete",true,"files",destinationRows,"sourceAncestorsVerified",true,"runtimeAncestorsVerified",true,"profileAncestorsVerified",true,"destinationCreatedNew",true,"personalProfileCopied",false,"fixtureCopied",false),cutoff,true);
   string inventoryHash=HashFile(inventoryPath,buffer,cutoff),readbackHash=HashFile(readbackPath,buffer,cutoff);
   string inventoryGzipHash=CompressEvidence(inventoryPath,buffer,cutoff),readbackGzipHash=CompressEvidence(readbackPath,buffer,cutoff);
   Deadline(cutoff);phase="completed";
   var receipt=Obj("schemaVersion",1,"operationId",operationId,"pid",pid,"startedUtc",started,"completedUtc",DateTimeOffset.UtcNow.ToString("o"),"phase",phase,"complete",true,"executorSHA256",executorHash,"specSHA256",specHash,"runtimeRoot",runtime,"filesCopied",copied,"filesReused",reused,"cacheChangedFiles",changedCacheCount,"cacheObsoleteFiles",obsoleteCacheCount,"filesCopiedFresh",copied-reused,"reuseRoot",reuseRoot,"reuseReceiptHash",reuseReceiptHash,"reuseExpectedFiles",reuseExpectedFiles,"reusedBytes",reuseBytes,"sourceBytes",total,"inventorySHA256",inventoryHash,"readbackSHA256",readbackHash,"inventoryGzipSHA256",inventoryGzipHash,"readbackGzipSHA256",readbackGzipHash,"sourceAtomicityVerified",false,"editorLaunched",false,"fixtureCopied",false,"personalProfileCopied",false);
   WriteEvidence(receiptPath,receipt,cutoff,true);return receipt;
  }catch(Exception error){
   if(!TravelerCopyFS.FileExists(receiptPath))WriteEvidence(receiptPath,Obj("schemaVersion",1,"operationId",operationId,"pid",pid,"phase","failed","failedStage",phase,"complete",false,"filesCopied",copied,"filesReused",reused,"cacheChangedFiles",changedCacheCount,"cacheObsoleteFiles",obsoleteCacheCount,"reuseRoot",reuseRoot,"reuseReceiptHash",reuseReceiptHash,"reuseExpectedFiles",reuseExpectedFiles,"observedUtc",DateTimeOffset.UtcNow.ToString("o"),"error",error.Message,"editorLaunched",false,"fixtureCopied",false,"personalProfileCopied",false),cutoff,false);
   throw;
  }
 }
 public static string Smoke(string root){
  TravelerCopyFS.VerifyLayouts();
  string prefix="C:/WitcherMod/verification/desktop-runner-v1/isolation-fixtures/";
  string normalized=TravelerCopyFS.Canonical(root).Replace('\\','/');
  if(!normalized.StartsWith(prefix,StringComparison.Ordinal)||!Regex.IsMatch(normalized.Substring(prefix.Length),"^[0-9a-f]{32}$"))throw new IOException("New owned fixture root required");
  NoReparse(root);if(TravelerCopyFS.DirectoryExists(root)||TravelerCopyFS.FileExists(root))throw new IOException("Fixture already attempted");
  TravelerCopyFS.CreateDirectory(root);string source=root+"/source",target=root+"/runtime",operation=root+"/operation",documents=root+"/Documents",fixture=root+"/fixture.sav";
  TravelerCopyFS.CreateDirectory(source+"/bin");TravelerCopyFS.CreateDirectory(source+"/r4data");TravelerCopyFS.CreateDirectory(operation);TravelerCopyFS.CreateDirectory(documents);
  TravelerCopyFS.WriteBytes(fixture,new byte[]{1,2,3});TravelerCopyFS.WriteBytes(source+"/bin/gameconf.cfg",Utf8.GetBytes("\uFEFFr4 {\r\n title \"The Witcher 3\"\r\n}\r\n"));
  byte[] small=Utf8.GetBytes("owned-small-copy-fixture\n");for(int i=0;i<1000;i++)TravelerCopyFS.WriteBytes(source+"/r4data/"+i.ToString("D4")+".txt",small);
  string longRelative="r4data/"+new string('a',90)+"/"+new string('b',90)+"/"+new string('c',90)+"/\u6f22\u5b57_\u0142\u00f3d\u017a.txt";
  TravelerCopyFS.CreateDirectory(TravelerCopyFS.Parent(source+"/"+longRelative));TravelerCopyFS.WriteBytes(source+"/"+longRelative,small);
  if((source+"/"+longRelative).Length<=300||(target+"/"+longRelative).Length<=300)throw new IOException("Fixture must exceed legacy path bound");
  var cutoff=DateTimeOffset.UtcNow.AddMinutes(2);string repeated=operation+"/repeat.json";
  WriteEvidence(repeated,Obj("value",1),cutoff,true);WriteEvidence(repeated,Obj("value",2),cutoff,true);WriteEvidence(repeated,Obj("value",3),cutoff,true);
  if(Utf8.GetString(TravelerCopyFS.ReadBytes(repeated))!="{\"value\":3}")throw new IOException("Repeated atomic replacement failed");
  var clock=Stopwatch.StartNew();var receipt=Copy(source,target,operation,new string('a',32),"TheTraveler-Fixture",documents,fixture,HashBytes(new byte[]{1,2,3}),3,new string('b',64),new string('c',64),Process.GetCurrentProcess().Id,DateTimeOffset.UtcNow.ToString("o"),cutoff);
  if((int)receipt["filesCopied"]!=1002||(bool)receipt["complete"]!=true||!TravelerCopyFS.FileExists(source+"/bin/gameconf.cfg"))throw new IOException("Fixture copy verification failed");
  foreach(string name in new string[]{"runtime-inventory.json","runtime-readback.json"}){
   using(var input=TravelerCopyFS.Read(operation+"/"+name+".gz"))using(var gzip=new GZipStream(input,CompressionMode.Decompress)){
    if(HashStream(gzip,new byte[Chunk],cutoff)!=(string)receipt[name=="runtime-inventory.json"?"inventorySHA256":"readbackSHA256"])throw new IOException("Compressed transport changed raw evidence");
   }
  }
  byte[] patched=TravelerCopyFS.ReadBytes(target+"/bin/gameconf.cfg");if(patched.Length<3||patched[0]!=239||patched[1]!=187||patched[2]!=191)throw new IOException("Fixture BOM was lost");
  if(HashFile(source+"/"+longRelative,new byte[Chunk],cutoff)!=HashFile(target+"/"+longRelative,new byte[Chunk],cutoff))throw new IOException("Long Unicode fixture bytes changed");
  var serializer=new JavaScriptSerializer();return serializer.Serialize(Obj("fixtureRoot",root,"longUnicodePathVerified",true,"longSourcePathLength",(source+"/"+longRelative).Length,"longDestinationPathLength",(target+"/"+longRelative).Length,"gameconfBOMPreserved",true,"gzipRawHashesVerified",true,"repeatedAtomicReplacement",true,"filesCopied",1002,"elapsedMs",clock.ElapsedMilliseconds,"filesPerSecond",1002000.0/Math.Max(1,clock.ElapsedMilliseconds),"sourceAfterVerified",true,"completeDestinationReadback",true,"editorLaunched",false,"gameplayAuthorized",false,"profileCopied",false,"nativeFullRuntimeVerified",false));
 }
}

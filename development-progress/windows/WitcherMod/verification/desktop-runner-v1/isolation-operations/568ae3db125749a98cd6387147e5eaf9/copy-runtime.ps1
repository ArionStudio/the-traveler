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
using System.Runtime.InteropServices;
using System.ComponentModel;
using Microsoft.Win32.SafeHandles;

// Windows-wide filesystem boundary for the owned copy executor. No framework
// long-path switch, process config, registry, save/profile or launch changes.
static class TravelerCopyFS {
 [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)]
 struct FindData {
  public uint Attributes,CreationLow,CreationHigh,AccessLow,AccessHigh,WriteLow,WriteHigh,SizeHigh,SizeLow,Reserved0,Reserved1;
  [MarshalAs(UnmanagedType.ByValTStr,SizeConst=260)]public string Name;
  [MarshalAs(UnmanagedType.ByValTStr,SizeConst=14)]public string Alternate;
 }
 [StructLayout(LayoutKind.Sequential)]
 struct AttributeData {public uint Attributes,CreationLow,CreationHigh,AccessLow,AccessHigh,WriteLow,WriteHigh,SizeHigh,SizeLow;}
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]static extern uint GetFileAttributesW(string path);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]static extern bool GetFileAttributesExW(string path,int level,out AttributeData data);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]static extern IntPtr FindFirstFileW(string pattern,out FindData data);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]static extern bool FindNextFileW(IntPtr handle,out FindData data);
 [DllImport("kernel32.dll",SetLastError=true,ExactSpelling=true)]static extern bool FindClose(IntPtr handle);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]static extern SafeFileHandle CreateFileW(string path,uint access,uint share,IntPtr security,uint disposition,uint flags,IntPtr template);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]static extern bool CreateDirectoryW(string path,IntPtr security);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]static extern bool MoveFileExW(string source,string destination,uint flags);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true,ExactSpelling=true)]static extern bool ReplaceFileW(string destination,string source,string backup,uint flags,IntPtr exclude,IntPtr reserved);
 static IOException Error(string operation,string path,int code){return new IOException(operation+" failed (Win32 "+code+"): "+path,new Win32Exception(code));}
 public static void VerifyLayouts(){if(Marshal.SizeOf(typeof(FindData))!=592||Marshal.SizeOf(typeof(AttributeData))!=36)throw new IOException("Native wide filesystem layout mismatch");}
 public static string Canonical(string path){
  if(path==null)throw new IOException("Drive-absolute path required");
  string value=path.Replace('/','\\');if(value.StartsWith(@"\\?\",StringComparison.Ordinal))value=value.Substring(4);
  if(value.Length<3||!((value[0]>='A'&&value[0]<='Z')||(value[0]>='a'&&value[0]<='z'))||value[1]!=':'||value[2]!='\\'||value.Length>=32760)throw new IOException("Bounded drive-absolute path required");
  while(value.Length>3&&value.EndsWith("\\",StringComparison.Ordinal))value=value.Substring(0,value.Length-1);
  foreach(string part in value.Substring(3).Split('\\')){
   if(part.Length==0&&value.Length==3)continue;
   if(part.Length==0||part=="."||part==".."||part.IndexOfAny(new char[]{':','\0','*','?','"','<','>','|'})>=0)throw new IOException("Noncanonical path segment forbidden");
  }
  return value;
 }
 static string Wide(string path){return @"\\?\"+Canonical(path);}
 public static string Parent(string path){string value=Canonical(path);if(value.Length==3)return null;int at=value.LastIndexOf('\\');return at==2?value.Substring(0,3):value.Substring(0,at);}
 public static uint? Attributes(string path){
  uint value=GetFileAttributesW(Wide(path));if(value!=UInt32.MaxValue)return value;
  int code=Marshal.GetLastWin32Error();if(code==2||code==3)return null;throw Error("GetFileAttributesW",path,code);
 }
 public static bool FileExists(string path){uint? value=Attributes(path);return value.HasValue&&(value.Value&16)==0;}
 public static bool DirectoryExists(string path){uint? value=Attributes(path);return value.HasValue&&(value.Value&16)!=0;}
 public static long Length(string path){
  AttributeData data;if(!GetFileAttributesExW(Wide(path),0,out data))throw Error("GetFileAttributesExW",path,Marshal.GetLastWin32Error());
  if((data.Attributes&16)!=0)throw new IOException("Regular file required");return checked((long)(((ulong)data.SizeHigh<<32)|data.SizeLow));
 }
 public static IEnumerable<string> Enumerate(string folder){
  FindData data;string canonical=Canonical(folder);IntPtr handle=FindFirstFileW(Wide(canonical)+"\\*",out data);
  if(handle==new IntPtr(-1)){int code=Marshal.GetLastWin32Error();if(code==2)yield break;throw Error("FindFirstFileW",folder,code);}
  try{
   while(true){
    if(data.Name!="."&&data.Name!="..")yield return canonical.TrimEnd('\\')+"\\"+data.Name;
    if(!FindNextFileW(handle,out data)){int code=Marshal.GetLastWin32Error();if(code!=18)throw Error("FindNextFileW",folder,code);break;}
   }
  }finally{FindClose(handle);}
 }
 public static void CreateDirectory(string path){
  string canonical=Canonical(path);uint? attrs=Attributes(canonical);
  if(attrs.HasValue){if((attrs.Value&16)==0||(attrs.Value&1024)!=0)throw new IOException("Ordinary directory required");return;}
  string parent=Parent(canonical);if(parent==null)throw new IOException("Existing drive root required");CreateDirectory(parent);
  if(!CreateDirectoryW(Wide(canonical),IntPtr.Zero)){
   int code=Marshal.GetLastWin32Error();if(code!=183)throw Error("CreateDirectoryW",path,code);
   attrs=Attributes(canonical);if(!attrs.HasValue||(attrs.Value&16)==0||(attrs.Value&1024)!=0)throw new IOException("Directory changed during creation");
  }
 }
 public static FileStream Read(string path){return Open(path,false);}
 public static FileStream New(string path){return Open(path,true);}
 static FileStream Open(string path,bool createNew){
  // OPEN_EXISTING + FILE_SHARE_READ denies source write/delete; CREATE_NEW
  // + no sharing preserves non-overwriting owned destination semantics.
  SafeFileHandle handle=CreateFileW(Wide(path),createNew?0x40000000u:0x80000000u,createNew?0u:1u,IntPtr.Zero,createNew?1u:3u,0x08000080u,IntPtr.Zero);
  if(handle.IsInvalid){int code=Marshal.GetLastWin32Error();handle.Dispose();throw Error("CreateFileW",path,code);}
  try{return new FileStream(handle,createNew?FileAccess.Write:FileAccess.Read,4096,false);}catch{handle.Dispose();throw;}
 }
 public static void AtomicPublish(string temporary,string destination,DateTimeOffset cutoff){
  for(int attempt=0;;attempt++){
   if(DateTimeOffset.UtcNow>=cutoff)throw new IOException("Atomic publication authorization expired");
   bool okay=FileExists(destination)?ReplaceFileW(Wide(destination),Wide(temporary),null,0,IntPtr.Zero,IntPtr.Zero):MoveFileExW(Wide(temporary),Wide(destination),0);
   if(okay)return;
   int code=Marshal.GetLastWin32Error();
   // A read-only progress observer can briefly deny DELETE sharing. Retry
   // only that known non-mutating failure; never replay arbitrary IO errors.
   if((code!=32&&code!=33)||attempt>=20||!FileExists(temporary))throw Error("Atomic evidence publication",destination,code);
   System.Threading.Thread.Sleep(50);
  }
 }
 public static void MoveNew(string source,string destination){
  if(Attributes(destination).HasValue)throw new IOException("Reuse destination must be absent");
  if(!MoveFileExW(Wide(source),Wide(destination),0))throw Error("Owned verified file move",destination,Marshal.GetLastWin32Error());
 }
 public static void WriteBytes(string path,byte[] bytes){using(var output=New(path)){output.Write(bytes,0,bytes.Length);output.Flush(true);}}
 public static byte[] ReadBytes(string path){
  using(var input=Read(path)){if(input.Length>268435456)throw new IOException("Bounded fixture/evidence read required");byte[] bytes=new byte[(int)input.Length];int done=0;while(done<bytes.Length){int n=input.Read(bytes,done,bytes.Length-done);if(n==0)throw new IOException("Short native byte read");done+=n;}return bytes;}
 }
}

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
 $reuseRoot=$null;$reuseHash=$null;$reuseCount=0
 if($null -ne $spec.PSObject.Properties['reuse']) {
  $reuse=$spec.reuse;$oldId=[string]$reuse.operationId
  if($oldId -cnotmatch '^[0-9a-f]{32}$' -or $oldId -ceq $OperationId -or $reuse.failedReceiptSHA256 -cnotmatch '^[0-9a-f]{64}$' -or $reuse.filesCopied -isnot [int] -or $reuse.filesCopied -le 0 -or $reuse.filesCopied -gt 300000){throw 'Invalid explicit failed-copy reuse'}
  $oldOperation=$ownedBase+'/isolation-operations/'+$oldId;$oldReceipt=$oldOperation+'/copy.receipt.json'
  [TravelerIsolatedCopy]::NoReparse($oldReceipt)
  if((Get-Item -LiteralPath $oldReceipt).Length -gt 65536){throw 'Bounded old failure receipt required'}
  $oldBytes=[IO.File]::ReadAllBytes($oldReceipt)
  if([TravelerIsolatedCopy]::HashBytes($oldBytes) -cne $reuse.failedReceiptSHA256){throw 'Failed-copy receipt changed'}
  $failed=[Text.Encoding]::UTF8.GetString($oldBytes)|ConvertFrom-Json
  if($failed.operationId -cne $oldId -or $failed.phase -cne 'failed' -or $failed.complete -isnot [bool] -or $failed.complete -ne $false -or $failed.failedStage -cne 'copying' -or $failed.filesCopied -ne $reuse.filesCopied -or $failed.editorLaunched -ne $false -or $failed.fixtureCopied -ne $false -or $failed.personalProfileCopied -ne $false -or $failed.pid -isnot [int] -or $failed.pid -le 0){throw 'Unambiguous failed copy required'}
  if(Get-Process -Id $failed.pid -ErrorAction SilentlyContinue){throw 'Previous copy PID still exists'}
  $oldProfile=$documents+'/TheTraveler-Verification-'+$oldId
  [TravelerIsolatedCopy]::NoReparse($oldProfile)
  if(Test-Path -LiteralPath $oldProfile){throw 'Old copy profile must never have launched'}
  $newProfile=$documents+'/TheTraveler-Verification-'+$OperationId
  [TravelerIsolatedCopy]::NoReparse($newProfile)
  if(Test-Path -LiteralPath $newProfile){throw 'New copy profile must be absent'}
  $reuseRoot=$ownedBase+'/runtime/'+$oldId;$reuseHash=[string]$reuse.failedReceiptSHA256;$reuseCount=[int]$reuse.filesCopied
  [TravelerIsolatedCopy]::NoReparse($reuseRoot)
  $retirement=$oldOperation+'/reuse.retired.json';[TravelerIsolatedCopy]::NoReparse($retirement)
  [TravelerIsolatedCopy]::Deadline($deadline)
  $retired=[Text.Encoding]::UTF8.GetBytes((@{oldOperationId=$oldId;newOperationId=$OperationId;reuseReceiptHash=$reuseHash;reuseExpectedFiles=$reuseCount;createdUtc=[DateTimeOffset]::UtcNow.ToString('o')}|ConvertTo-Json -Compress))
  $claim=[IO.File]::Open($retirement,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  try{$claim.Write($retired,0,$retired.Length);$claim.Flush($true)}finally{$claim.Dispose()}
 }
 # All file/hash/JSON loops execute once inside CLR, with one reused 1 MiB buffer.
 $receipt=[TravelerIsolatedCopy]::Copy($official,$runtime,$operationRoot,$OperationId,('TheTraveler-Verification-'+$OperationId),$documents,$fixture,[string]$spec.fixtureSHA256,[long]$spec.fixtureBytes,$specHash,$executorHash,$PID,$started,$deadline,$reuseRoot,$reuseHash,$reuseCount)
 $receipt|ConvertTo-Json -Depth 3 -Compress
} catch {
 if ($reservedByThis -and -not [IO.File]::Exists($receiptPath)) {
  $errorReceipt=@{schemaVersion=1;operationId=$OperationId;pid=$PID;phase='failed';failedStage='validation';complete=$false;filesCopied=0;observedUtc=[DateTimeOffset]::UtcNow.ToString('o');error=$_.Exception.Message;editorLaunched=$false;fixtureCopied=$false;personalProfileCopied=$false}
  [TravelerIsolatedCopy]::WriteEvidence($receiptPath,$errorReceipt,[DateTimeOffset]::MinValue,$false)
 }
 throw
}

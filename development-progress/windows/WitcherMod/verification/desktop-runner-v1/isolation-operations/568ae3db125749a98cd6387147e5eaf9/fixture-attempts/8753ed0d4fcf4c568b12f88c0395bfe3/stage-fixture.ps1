param([Parameter(Mandatory=$true)][string]$OperationId,[Parameter(Mandatory=$true)][string]$AttemptId,[Parameter(Mandatory=$true)][string]$ExpectedSpecSHA256)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if ($OperationId -cnotmatch '^[0-9a-f]{32}$' -or $AttemptId -cnotmatch '^[0-9a-f]{32}$' -or $AttemptId -ceq $OperationId -or $ExpectedSpecSHA256 -cnotmatch '^[0-9a-f]{64}$') {throw 'Pinned distinct operation/attempt/spec required'}
Add-Type -AssemblyName System.Web.Extensions
Add-Type -TypeDefinition @'
// Opt-in automation fixture preparation. Copies one explicit baseline SAV only.
using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Diagnostics;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Runtime.InteropServices;
using System.ComponentModel;
using Microsoft.Win32.SafeHandles;
using System.Web.Script.Serialization;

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

public static class TravelerFixtureStage {
 delegate bool WindowVisitor(IntPtr hwnd,IntPtr unused);
 [DllImport("user32.dll")]static extern bool EnumWindows(WindowVisitor visit,IntPtr unused);
 [DllImport("user32.dll")]static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
 [DllImport("user32.dll")]static extern bool IsWindowVisible(IntPtr hwnd);
 [DllImport("user32.dll")]static extern bool IsWindowEnabled(IntPtr hwnd);
 [DllImport("user32.dll")]static extern bool IsIconic(IntPtr hwnd);
 [DllImport("user32.dll",CharSet=CharSet.Unicode,ExactSpelling=true)]static extern int GetWindowTextW(IntPtr hwnd,StringBuilder text,int count);
 static readonly string Base="C:/WitcherMod/verification/desktop-runner-v1";
 static readonly byte[] Buffer=new byte[1048576];
 static Dictionary<string,object> Obj(params object[] pairs){var d=new Dictionary<string,object>();for(int i=0;i<pairs.Length;i+=2)d.Add((string)pairs[i],pairs[i+1]);return d;}
 static string S(Dictionary<string,object> obj,string key){return (string)obj[key];}
 static string Hex(byte[] bytes){return BitConverter.ToString(bytes).Replace("-","").ToLowerInvariant();}
 public static void VerifyLayouts(){TravelerCopyFS.VerifyLayouts();}
 public static string HashBytes(byte[] bytes){using(var hash=SHA256.Create())return Hex(hash.ComputeHash(bytes));}
 static bool SamePath(string a,string b){return String.Equals(TravelerCopyFS.Canonical(a),TravelerCopyFS.Canonical(b),StringComparison.OrdinalIgnoreCase);}
 static void Deadline(DateTimeOffset cutoff){if(DateTimeOffset.UtcNow>=cutoff)throw new IOException("Fixture authorization expired");}
 public static void NoReparse(string path){for(string cursor=TravelerCopyFS.Canonical(path);cursor!=null;cursor=TravelerCopyFS.Parent(cursor)){uint? a=TravelerCopyFS.Attributes(cursor);if(a.HasValue&&(a.Value&1024)!=0)throw new IOException("Reparse ancestry forbidden");}}
 static string HashStream(Stream stream,DateTimeOffset deadline){using(var hash=SHA256.Create()){while(true){Deadline(deadline);int n=stream.Read(Buffer,0,Buffer.Length);Deadline(deadline);if(n==0)break;hash.TransformBlock(Buffer,0,n,Buffer,0);}hash.TransformFinalBlock(new byte[0],0,0);return Hex(hash.Hash);}}
 static string HashFile(string path,DateTimeOffset deadline){NoReparse(path);using(var stream=TravelerCopyFS.Read(path))return HashStream(stream,deadline);}
 static void Check(Dictionary<string,object> owner,DateTimeOffset deadline){
  Deadline(deadline);var rows=Process.GetProcessesByName("editor");try{
   if(rows.Length!=1||rows[0].Id!=Convert.ToInt32(owner["pid"])||rows[0].HasExited||
      rows[0].StartTime.ToUniversalTime().Ticks!=DateTimeOffset.Parse(S(owner,"startedUtc")).UtcDateTime.Ticks||
      !SamePath(rows[0].MainModule.FileName,S(owner,"executable")))throw new IOException("Copied editor identity changed");
  }finally{foreach(var process in rows)process.Dispose();}
  int welcome=0;bool other=false;
  bool enumerated=EnumWindows(delegate(IntPtr hwnd,IntPtr unused){uint pid;GetWindowThreadProcessId(hwnd,out pid);
   if(pid!=Convert.ToInt32(owner["pid"])||!IsWindowVisible(hwnd))return true;
   var text=new StringBuilder(2048);GetWindowTextW(hwnd,text,text.Capacity);
   if(text.ToString()=="Welcome"&&IsWindowEnabled(hwnd)&&!IsIconic(hwnd))welcome++;
   else if(text.Length!=0)other=true;
   return true;
  },IntPtr.Zero);
  if(!enumerated||welcome!=1||other)throw new IOException("Exact unblocked Welcome required; no game/project may be loaded");
  Deadline(deadline);
 }
 public static string Stage(string op,string attempt,string specHash){
  TravelerCopyFS.VerifyLayouts();
  if(!System.Text.RegularExpressions.Regex.IsMatch(op,"\\A[0-9a-f]{32}\\z")||!System.Text.RegularExpressions.Regex.IsMatch(attempt,"\\A[0-9a-f]{32}\\z")||attempt==op||!System.Text.RegularExpressions.Regex.IsMatch(specHash,"\\A[0-9a-f]{64}\\z"))throw new IOException("Pinned distinct operation/attempt/spec required");
  string root=Base+"/isolation-operations/"+op+"/fixture-attempts/"+attempt,specPath=root+"/fixture-spec.json";NoReparse(root);NoReparse(specPath);
  if(!TravelerCopyFS.DirectoryExists(root)||TravelerCopyFS.Length(specPath)>65536)throw new IOException("Bounded prepared operation required");
  byte[] raw=TravelerCopyFS.ReadBytes(specPath);if(raw.Length>65536||HashBytes(raw)!=specHash)throw new IOException("Fixture spec changed");
  var json=new JavaScriptSerializer();json.MaxJsonLength=65536;
  var spec=json.Deserialize<Dictionary<string,object>>(new UTF8Encoding(false,true).GetString(raw));
  DateTimeOffset deadline=DateTimeOffset.Parse(S(spec,"notAfterUtc"));Deadline(deadline);
  if(Convert.ToInt32(spec["schemaVersion"])!=2||S(spec,"operationId")!=op||S(spec,"attemptId")!=attempt||!(bool)spec["exclusiveDesktop"])throw new IOException("Spec scope mismatch");
  var owner=(Dictionary<string,object>)spec["process"];
  string docs=Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments).Replace('\\','/').TrimEnd('/');
  string profile=docs+"/TheTraveler-Verification-"+op,saveRoot=profile+"/gamesaves";
  string source=Base+"/baseline/gamesaves/AutoSave_11eed1_7ea49800_4ee2eca.sav";
  string destination=saveRoot+"/AutoSave_11eed1_7ea49800_4ee2eca.sav";
  string exe=Base+"/runtime/"+op+"/bin/x64_RedKit/editor.exe";
  if(!SamePath(S(spec,"documentsRoot"),docs)||!SamePath(S(spec,"profileRoot"),profile)||!SamePath(S(spec,"saveRoot"),saveRoot)||
     !SamePath(S(spec,"source"),source)||!SamePath(S(spec,"destination"),destination)||!SamePath(S(owner,"executable"),exe))throw new IOException("Native derived profile/fixture scope mismatch");
  long bytes=Convert.ToInt64(spec["bytes"]);if(bytes<=0||bytes>134217728)throw new IOException("Bounded explicit SAV required");
  NoReparse(source);NoReparse(destination);NoReparse(exe);Check(owner,deadline);
  string started=root+"/fixture.started.json",receipt=root+"/fixture.receipt.json";
  if(TravelerCopyFS.FileExists(started)||TravelerCopyFS.FileExists(receipt))throw new IOException("Fixture already attempted; reconcile without replay");
  if(TravelerCopyFS.Attributes(destination).HasValue)throw new IOException("Fixture destination must not exist");
  if(TravelerCopyFS.DirectoryExists(saveRoot)){foreach(string entry in TravelerCopyFS.Enumerate(saveRoot))throw new IOException("Owned save root must be empty before fixture staging");}
  if(HashFile(exe,deadline)!=S(owner,"executableSHA256"))throw new IOException("Copied executable hash mismatch");
  Deadline(deadline);TravelerCopyFS.WriteBytes(started,Encoding.UTF8.GetBytes(json.Serialize(Obj("schemaVersion",2,"phase","fixture_started","specSHA256",specHash,"operationId",op,"attemptId",attempt))));
  // No overwrite or automatic recovery of a partially written SAV.
  Check(owner,deadline);NoReparse(destination);TravelerCopyFS.CreateDirectory(saveRoot);NoReparse(destination);
  string hash;
  using(var input=TravelerCopyFS.Read(source)){
   if(input.Length!=bytes)throw new IOException("Source size changed");
   using(var digest=SHA256.Create())using(var output=TravelerCopyFS.New(destination)){
    long copied=0;while(true){Check(owner,deadline);int n=input.Read(Buffer,0,Buffer.Length);Check(owner,deadline);if(n==0)break;
     copied+=n;if(copied>bytes)throw new IOException("Source grew");digest.TransformBlock(Buffer,0,n,Buffer,0);output.Write(Buffer,0,n);}
    digest.TransformFinalBlock(new byte[0],0,0);hash=Hex(digest.Hash);if(copied!=bytes||hash!=S(spec,"sourceSHA256"))throw new IOException("Explicit baseline hash changed");output.Flush(true);
   }
   input.Position=0;if(HashStream(input,deadline)!=hash)throw new IOException("Source recheck changed");
  }
  NoReparse(destination);using(var readback=TravelerCopyFS.Read(destination)){if(readback.Length!=bytes||HashStream(readback,deadline)!=hash)throw new IOException("Complete fixture readback differs");}
  // Membership, executable and native Welcome are checked again at commit.
  var entries=TravelerCopyFS.Enumerate(saveRoot).ToArray();if(entries.Length!=1||!SamePath(entries[0],destination))throw new IOException("Owned save membership changed");
  if(HashFile(exe,deadline)!=S(owner,"executableSHA256"))throw new IOException("Executable changed");Check(owner,deadline);
  var result=Obj("schemaVersion",2,"phase","fixture_verified","complete",true,"operationId",op,"attemptId",attempt,
   "specSHA256",specHash,"executorSHA256",S(spec,"executorSHA256"),"manifestSHA256",S(spec,"manifestSHA256"),"proofSHA256",S(spec,"proofSHA256"),
   "process",owner,"source",source,"destination",destination,"sourceSHA256",hash,"destinationSHA256",hash,"bytes",bytes,
   "sourceAncestorsVerified",true,"destinationAncestorsVerified",true,"destinationCreatedNew",true,"welcomeBeforeAndAfter",true,
   "executableVerified",true,"completedUtc",DateTimeOffset.UtcNow.ToString("o"),"gameSaveInvoked",false,"personalProfileCopied",false);
  string serialized=json.Serialize(result);Deadline(deadline);TravelerCopyFS.WriteBytes(receipt,Encoding.UTF8.GetBytes(serialized));return serialized;
 }
}

'@ -ReferencedAssemblies @([System.Web.Script.Serialization.JavaScriptSerializer].Assembly.Location,'System.dll','System.Core.dll')
# The pinned prepared spec binds this exact generated executor source.
[TravelerFixtureStage]::NoReparse($PSCommandPath)
if ((Get-Item -LiteralPath $PSCommandPath).Length -gt 65536) {throw 'Bounded fixture executor required'}
$sourceBytes=[IO.File]::ReadAllBytes($PSCommandPath)
if ($sourceBytes.Length -gt 65536) {throw 'Bounded fixture executor required'}
$ownHash=[TravelerFixtureStage]::HashBytes($sourceBytes)
$specPath='C:/WitcherMod/verification/desktop-runner-v1/isolation-operations/'+$OperationId+'/fixture-attempts/'+$AttemptId+'/fixture-spec.json'
[TravelerFixtureStage]::NoReparse($PSCommandPath)
[TravelerFixtureStage]::NoReparse($specPath)
if ((Get-Item -LiteralPath $specPath).Length -gt 65536) {throw 'Bounded fixture spec required'}
$specBytes=[IO.File]::ReadAllBytes($specPath)
if ($specBytes.Length -gt 65536 -or [TravelerFixtureStage]::HashBytes($specBytes) -cne $ExpectedSpecSHA256) {throw 'Pinned fixture spec changed'}
$spec=[Text.Encoding]::UTF8.GetString($specBytes)|ConvertFrom-Json
if ($spec.executorSHA256 -cne $ownHash) {throw 'Fixture executor source changed'}
[TravelerFixtureStage]::Stage($OperationId,$AttemptId,$ExpectedSpecSHA256)

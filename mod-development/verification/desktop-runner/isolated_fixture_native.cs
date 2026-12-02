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

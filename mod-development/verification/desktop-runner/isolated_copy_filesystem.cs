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

$ErrorActionPreference='Stop'
$run='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
$env:TEMP="$run\diagnostic-temp"; $env:TMP=$env:TEMP
New-Item -ItemType Directory -Force $env:TEMP | Out-Null
$source=@'
using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
public class WccObserver {
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool DebugActiveProcess(int pid);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool DebugActiveProcessStop(int pid);
 [DllImport("kernel32.dll")] static extern bool DebugSetProcessKillOnExit(bool value);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool WaitForDebugEvent(IntPtr info, uint ms);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool ContinueDebugEvent(uint pid,uint tid,uint status);
 [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenThread(uint access,bool inherit,uint tid);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetThreadContext(IntPtr thread,IntPtr context);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool ReadProcessMemory(IntPtr process,IntPtr address,byte[] buffer,UIntPtr size,out UIntPtr read);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
 static string Hex(IntPtr p){return "0x"+p.ToInt64().ToString("x");}
 static string Memory(IntPtr process,long addr,int size) {byte[] b=new byte[size];UIntPtr n; bool ok=ReadProcessMemory(process,new IntPtr(addr),b,(UIntPtr)size,out n);return "address=0x"+addr.ToString("x")+" ok="+ok+" read="+n.ToUInt64()+" bytes="+BitConverter.ToString(b,0,(int)n.ToUInt64());}
 public static void Run(string root,string name,string args) {
  string log=Path.Combine(root,"logs",name+"-observer.txt");
  using(StreamWriter w=new StreamWriter(log,false)) {
   w.AutoFlush=true;
   ProcessStartInfo si=new ProcessStartInfo(Path.Combine(root,@"toolkit\bin\x64_RedKit\wcc_lite.exe"),args);
   si.WorkingDirectory=Path.GetDirectoryName(si.FileName);si.UseShellExecute=false;si.CreateNoWindow=true;si.RedirectStandardOutput=true;si.RedirectStandardError=true;
   using(Process p=Process.Start(si)) {
    var output=p.StandardOutput.ReadToEndAsync();var errors=p.StandardError.ReadToEndAsync();
    w.WriteLine("Owned pid="+p.Id+" UTC="+DateTime.UtcNow.ToString("o"));
    w.WriteLine("Attach="+DebugActiveProcess(p.Id)+" error="+Marshal.GetLastWin32Error());DebugSetProcessKillOnExit(false);
    w.WriteLine("ImageBase="+Hex(p.MainModule.BaseAddress));
    IntPtr evt=Marshal.AllocHGlobal(176);DateTime end=DateTime.UtcNow.AddSeconds(60);bool crash=false;
    try {while(DateTime.UtcNow<end && !p.HasExited) {
     if(!WaitForDebugEvent(evt,250))continue;
     uint kind=(uint)Marshal.ReadInt32(evt,0),pid=(uint)Marshal.ReadInt32(evt,4),tid=(uint)Marshal.ReadInt32(evt,8);uint status=0x10002;
     if(kind==1) {
      uint code=(uint)Marshal.ReadInt32(evt,16);w.WriteLine("Exception code=0x"+code.ToString("x")+" address="+Hex(Marshal.ReadIntPtr(evt,32))+" firstChance="+Marshal.ReadInt32(evt,168));
      if(code==0xc0000005) {
       w.WriteLine("Exception param0="+Hex(Marshal.ReadIntPtr(evt,48))+" param1="+Hex(Marshal.ReadIntPtr(evt,56)));
       IntPtr raw=Marshal.AllocHGlobal(2048),context=new IntPtr((raw.ToInt64()+15)&~15L),thread=OpenThread(0x8|0x40,false,tid);
       for(int i=0;i<1232;i++)Marshal.WriteByte(context,i,0);Marshal.WriteInt32(context,48,0x10001f);
       w.WriteLine("GetThreadContext="+GetThreadContext(thread,context)+" error="+Marshal.GetLastWin32Error());
       int[] offs={120,128,136,144,152,160,168,176,184,192,200,208,216,224,232,240,248};string[] regs={"Rax","Rcx","Rdx","Rbx","Rsp","Rbp","Rsi","Rdi","R8","R9","R10","R11","R12","R13","R14","R15","Rip"};
       for(int i=0;i<offs.Length;i++)w.WriteLine(regs[i]+"="+Hex(Marshal.ReadIntPtr(context,offs[i])));
       w.WriteLine("Stack "+Memory(p.Handle,Marshal.ReadInt64(context,152),2048));
       w.WriteLine("Source "+Memory(p.Handle,Marshal.ReadInt64(context,168),256));
       w.WriteLine("Destination "+Memory(p.Handle,Marshal.ReadInt64(context,176),256));
       CloseHandle(thread);Marshal.FreeHGlobal(raw);crash=true;status=0x80010001;
      }else if(code!=0x80000003)status=0x80010001;
     }
     ContinueDebugEvent(pid,tid,status);if(crash)break;
    }} finally {DebugActiveProcessStop(p.Id);Marshal.FreeHGlobal(evt);}
    if(!p.WaitForExit(10000)){p.Kill();p.WaitForExit();w.WriteLine("Owned process timeout stopped");}
    w.WriteLine("ExitCode="+p.ExitCode+" UTC="+DateTime.UtcNow.ToString("o"));
    File.WriteAllText(Path.Combine(root,"logs",name+"-stdout.txt"),output.Result);File.WriteAllText(Path.Combine(root,"logs",name+"-stderr.txt"),errors.Result);
   }
  }
 }
}
'@
Add-Type -TypeDefinition $source
$args='import -depot=local -file='+$run+'/ui-source/worldmap/panel_worldmap-pin-probe.swf -out=verification/panel_worldmap-pin-probe.redswf -agreetoterms -noasserts -noerrors -noninteractivecrash -uncookDir '+$run+'/depot/ -workspaceDir '+$run+'/workspace/'
[WccObserver]::Run($run,'ui-generic-sdk-observed',$args)
Get-Content "$run\logs\ui-generic-sdk-observed-observer.txt"

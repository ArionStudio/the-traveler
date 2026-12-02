import importlib.util,pathlib,json
s=importlib.util.spec_from_file_location('r','/tmp/witcher-audit/remote.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
script=r'''
Add-Type -TypeDefinition @'
using System;using System.Runtime.InteropServices;
public class TravelerConsoleReadOnlySampler {
[DllImport("kernel32.dll",SetLastError=true)]public static extern IntPtr OpenProcess(uint access,bool inherit,int pid);
[DllImport("kernel32.dll",SetLastError=true)]public static extern bool ReadProcessMemory(IntPtr h,IntPtr a,byte[] b,UIntPtr n,out UIntPtr read);
[DllImport("kernel32.dll")]public static extern bool CloseHandle(IntPtr h);
public static byte[] Read(IntPtr h,long a,int size){byte[] b=new byte[size];UIntPtr n;if(!ReadProcessMemory(h,new IntPtr(a),b,(UIntPtr)size,out n)||n.ToUInt64()!=(ulong)size)throw new Exception("Read failed");return b;}
}
'@
$p=Get-Process -Id 28476;$base=$p.MainModule.BaseAddress.ToInt64();$h=[TravelerConsoleReadOnlySampler]::OpenProcess(0x410,$false,28476);if($h -eq [IntPtr]::Zero){throw 'Read-only OpenProcess failed'}
try{
 $d=[BitConverter]::ToInt64([TravelerConsoleReadOnlySampler]::Read($h,$base+0xbef7248,8),0);
 $g=[BitConverter]::ToInt64([TravelerConsoleReadOnlySampler]::Read($h,$base+0xbee8d50,8),0);
 $changes=New-Object Collections.Generic.List[object];$timer=[Diagnostics.Stopwatch]::StartNew();$prior='';
 while($timer.ElapsedMilliseconds -lt 20000){
  $b=[TravelerConsoleReadOnlySampler]::Read($h,$d,128);$key=[BitConverter]::ToInt32($b,0x54);$sig="$($b[0x79]),$($b[0x7a]),$($b[0x7b]),$key";
  if($sig -ne $prior){$changes.Add(@{ms=$timer.ElapsedMilliseconds;utc=[DateTime]::UtcNow.ToString('o');visible=$b[0x79];shift=$b[0x7a];control=$b[0x7b];lastKey=$key});$prior=$sig};Start-Sleep -Milliseconds 10
 }
 [pscustomobject]@{pid=$p.Id;startedUtc=$p.StartTime.ToUniversalTime().ToString('o');base=$base;consoleAddress=$d;consoleVTable=[BitConverter]::ToInt64($b,0);expectedVTable=$base+0x6bd7d70;changes=$changes.ToArray()}|ConvertTo-Json -Depth 6 -Compress
}finally{[TravelerConsoleReadOnlySampler]::CloseHandle($h)|Out-Null}
'''
out=r.ps(script);d=json.loads(out);p=pathlib.Path('/tmp/witcher-audit/desktop-map-test/native-console-live-state.json');p.write_text(json.dumps(d,indent=2));print(out)

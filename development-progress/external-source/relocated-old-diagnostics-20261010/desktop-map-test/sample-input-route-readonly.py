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
 $mgr=[BitConverter]::ToInt64([TravelerConsoleReadOnlySampler]::Read($h,$base+0xbefbb98,8),0);$mb=[TravelerConsoleReadOnlySampler]::Read($h,$mgr,1280);$array=[BitConverter]::ToInt64($mb,0x4a8);$count=[BitConverter]::ToInt32($mb,0x4b0);if($count -lt 1 -or $count -gt 8){throw 'Invalid DirectInput count'};$ptrs=[TravelerConsoleReadOnlySampler]::Read($h,$array,$count*8);$keyboard=0;for($i=0;$i -lt $count;$i++){$q=[BitConverter]::ToInt64($ptrs,$i*8);$v=[BitConverter]::ToInt64([TravelerConsoleReadOnlySampler]::Read($h,$q,8),0);if($v-$base -eq 0x668d538){$keyboard=$q-8}};if($keyboard -eq 0){throw 'Keyboard interface not found'};$changes=New-Object Collections.Generic.List[object];$timer=[Diagnostics.Stopwatch]::StartNew();$prior='';
 while($timer.ElapsedMilliseconds -lt 20000){
  $b=[TravelerConsoleReadOnlySampler]::Read($h,$d,128);$kb=[TravelerConsoleReadOnlySampler]::Read($h,$keyboard,320);$gb=[TravelerConsoleReadOnlySampler]::Read($h,$g+0x118,2);$key=[BitConverter]::ToInt32($b,0x54);$sig="$($b[0x79]),$($b[0x7a]),$($b[0x7b]),$key,$($kb[0xd0]),$($kb[0x5d]),$($gb[0]),$($gb[1])";
  if($sig -ne $prior){$changes.Add(@{ms=$timer.ElapsedMilliseconds;utc=[DateTime]::UtcNow.ToString('o');visible=$b[0x79];shift=$b[0x7a];control=$b[0x7b];lastKey=$key;keyboardOem3=$kb[0xd0];keyboardM=$kb[0x5d];stopped=$gb[0];resumeRequested=$gb[1];keyboardCapture=[BitConverter]::ToInt32($kb,0x128);keyboardBlocked=$kb[0x12d]});$prior=$sig};Start-Sleep -Milliseconds 10
 }
 [pscustomobject]@{pid=$p.Id;startedUtc=$p.StartTime.ToUniversalTime().ToString('o');base=$base;consoleAddress=$d;consoleVTable=[BitConverter]::ToInt64($b,0);expectedVTable=$base+0x6bd7d70;changes=$changes.ToArray()}|ConvertTo-Json -Depth 6 -Compress
}finally{[TravelerConsoleReadOnlySampler]::CloseHandle($h)|Out-Null}
'''
out=r.ps(script);d=json.loads(out);p=pathlib.Path('/tmp/witcher-audit/desktop-map-test/native-input-route-live-state.json');p.write_text(json.dumps(d,indent=2));print(out)

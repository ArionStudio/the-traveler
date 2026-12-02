param([string]$JobFile = 'job.json')
$ErrorActionPreference='Stop'
$root=Split-Path $MyInvocation.MyCommand.Path
if ([IO.Path]::GetFileName($JobFile) -ne $JobFile) { throw 'Job file must be a basename' }
$job=Get-Content -LiteralPath (Join-Path $root $JobFile) -Raw | ConvertFrom-Json
$result=[ordered]@{Job=$job.id;AtUtc=[DateTime]::UtcNow.ToString('o');Success=$false}
if ([string]$job.id -notmatch '^[a-z]+-[a-f0-9]{8}$') { throw 'Invalid job id' }
$allowedActions=@('launch','snapshot','windows','menus','integrity','maximize','search','invoke','directclick','hover','focusgame','click','doubleclick','gamekey','key')
if ($job.action -notin $allowedActions) { throw 'Unsupported desktop action' }
try {
Add-Type -AssemblyName System.Windows.Forms,System.Drawing,UIAutomationClient,UIAutomationTypes
Add-Type -TypeDefinition @'
using System;using System.Text;using System.Runtime.InteropServices;
public class NativeMapDesktop {
 [DllImport("kernel32.dll")] public static extern IntPtr OpenProcess(uint access,bool inherit,uint pid);
 [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr h);
 [DllImport("advapi32.dll",SetLastError=true)] public static extern bool OpenProcessToken(IntPtr p,uint access,out IntPtr token);
 [DllImport("advapi32.dll",SetLastError=true)] public static extern bool GetTokenInformation(IntPtr token,int cls,IntPtr buf,int length,out int needed);
 public static string Integrity(uint pid) {
  IntPtr p=OpenProcess(0x1000,false,pid),tok=IntPtr.Zero,b=IntPtr.Zero;int n=0;
  try{if(p==IntPtr.Zero||!OpenProcessToken(p,8,out tok))return "denied";
   GetTokenInformation(tok,25,IntPtr.Zero,0,out n);b=Marshal.AllocHGlobal(n);if(!GetTokenInformation(tok,25,b,n,out n))return "denied-info";
   return new System.Security.Principal.SecurityIdentifier(Marshal.ReadIntPtr(b)).Value;
  }finally{if(b!=IntPtr.Zero)Marshal.FreeHGlobal(b);if(tok!=IntPtr.Zero)CloseHandle(tok);if(p!=IntPtr.Zero)CloseHandle(p);}
 }

 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h,StringBuilder text,int len);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr h);
 public static string[] EditorWindows(uint target) {
  System.Collections.Generic.List<string> rows=new System.Collections.Generic.List<string>();
  EnumWindows((h,d)=>{uint owner;GetWindowThreadProcessId(h,out owner);if(owner==target){Rect r;GetWindowRect(h,out r);StringBuilder text=new StringBuilder(256);GetWindowText(h,text,256);rows.Add(h.ToInt64()+"|"+IsWindowVisible(h)+"|"+IsWindowEnabled(h)+"|"+r.Left+","+r.Top+","+r.Right+","+r.Bottom+"|"+text.ToString());}return true;},IntPtr.Zero);return rows.ToArray();
 }
 [StructLayout(LayoutKind.Sequential)] public struct Point {public int X,Y;}
 [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(Point point);
 [DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr h,ref Point point);
 [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h,uint msg,IntPtr w,IntPtr l);
 [DllImport("user32.dll")] public static extern IntPtr GetMenu(IntPtr h);
 [DllImport("user32.dll")] public static extern int GetMenuItemCount(IntPtr h);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetMenuString(IntPtr h,uint item,StringBuilder text,int len,uint flags);
 [DllImport("user32.dll")] public static extern IntPtr GetSubMenu(IntPtr h,int pos);
 [DllImport("user32.dll")] public static extern uint GetMenuItemID(IntPtr h,int pos);
 public delegate bool EnumWindowProc(IntPtr h,IntPtr data);
 [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowProc proc,IntPtr data);
 public static IntPtr FindEditorWindow(uint target) {
  IntPtr best=IntPtr.Zero;long bestArea=0;
  EnumWindows((h,d)=>{uint owner;GetWindowThreadProcessId(h,out owner);if(owner==target && IsWindowVisible(h)){Rect r;if(GetWindowRect(h,out r)){long area=(long)(r.Right-r.Left)*(r.Bottom-r.Top);if(area>bestArea){best=h;bestArea=area;}}}return true;},IntPtr.Zero);return best;
 }
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
 [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool attach);
 [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint id);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int c);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out Rect r);
 [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code,uint mapType);
 [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte scan,uint flags,UIntPtr extra);
 [DllImport("user32.dll")] public static extern void mouse_event(uint flags,uint x,uint y,uint data,UIntPtr extra);
 [StructLayout(LayoutKind.Sequential)] public struct Rect {public int Left,Top,Right,Bottom;}
}
'@
$null=[NativeMapDesktop]::SetProcessDPIAware()
if($job.action -eq 'launch') {
 if(!(Get-Process editor -ErrorAction SilentlyContinue)) {
  $exe=[string]$job.editorPath
  if (!$exe -or !(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'REDkit editor path missing' }
  $p=Start-Process -FilePath $exe -ArgumentList '-forceshadercacheusage' -WorkingDirectory (Split-Path $exe) -PassThru
  $result.LaunchedPid=$p.Id
 }
 Start-Sleep -Seconds 8
}
$p=Get-Process editor -ErrorAction SilentlyContinue | Where-Object {$_.SessionId -eq [Diagnostics.Process]::GetCurrentProcess().SessionId} | Select-Object -First 1
if(!$p){throw 'No REDkit process in this desktop session'}
$result.ProcessId=$p.Id
if($job.expectedPid -and [int]$job.expectedPid -ne $p.Id){throw 'REDkit PID changed; inspect before input'}
$inputActions=@('maximize','key','gamekey','focusgame','hover','click','doubleclick','directclick','invoke','search')
if($job.action -in $inputActions -and !$job.expectedPid){throw 'Input requires an inspected expectedPid'}
if($job.keysAfter -and $job.action -notin $inputActions){throw 'Following keys require an input action and expectedPid'}
if($job.action -eq 'integrity'){$result.EditorIntegrity=[NativeMapDesktop]::Integrity([uint32]$p.Id);$result.HelperIntegrity=[NativeMapDesktop]::Integrity([uint32][Diagnostics.Process]::GetCurrentProcess().Id);$result.Success=$true;[IO.File]::WriteAllText(($root+'\'+$job.id+'.json'),($result|ConvertTo-Json));exit}
if($job.expectedTitle -and $p.MainWindowTitle -notlike [string]$job.expectedTitle){throw ('Window changed before input: '+$p.MainWindowTitle)}
$h=$p.MainWindowHandle
if(!$h){$h=[NativeMapDesktop]::FindEditorWindow([uint32]$p.Id)}
if($job.targetMain){$h=[NativeMapDesktop]::FindEditorWindow([uint32]$p.Id)}
if($job.windowHandle){$h=[IntPtr][long]$job.windowHandle;[uint32]$owner=0;$null=[NativeMapDesktop]::GetWindowThreadProcessId($h,[ref]$owner);if($owner -ne $p.Id){throw 'Chosen window belongs to another process'}}
if(!$h){throw 'REDkit has no desktop window yet'}
if($job.action -eq 'windows'){$result.Windows=[NativeMapDesktop]::EditorWindows([uint32]$p.Id);$result.Success=$true;[IO.File]::WriteAllText(($root+'\'+$job.id+'.json'),($result|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false));exit}
if($job.action -eq 'menus'){
 function MenuItems($m,$depth){if(!$m -or $depth -gt 3){return};for($i=0;$i -lt [NativeMapDesktop]::GetMenuItemCount($m);$i++){$text=New-Object Text.StringBuilder 256;$null=[NativeMapDesktop]::GetMenuString($m,$i,$text,256,0x400);$sub=[NativeMapDesktop]::GetSubMenu($m,$i);[pscustomobject]@{Name=$text.ToString();Id=[NativeMapDesktop]::GetMenuItemID($m,$i);Children=@(MenuItems $sub ($depth+1))}}}
 $result.MenuItems=@(MenuItems ([NativeMapDesktop]::GetMenu($h)) 0);$result.Success=$true;[IO.File]::WriteAllText(($root+'\'+$job.id+'.json'),($result|ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false));exit
}

function AssertEditorForeground {
 $front=[NativeMapDesktop]::GetForegroundWindow();[uint32]$frontPid=0
 $null=[NativeMapDesktop]::GetWindowThreadProcessId($front,[ref]$frontPid)
 if($frontPid -ne $p.Id){throw ('REDkit is not foreground; input blocked. Foreground PID='+$frontPid)}
}
function AssertEditorPoint([int]$x,[int]$y) {
 $point=New-Object NativeMapDesktop+Point;$point.X=$x;$point.Y=$y
 [uint32]$owner=0;$target=[NativeMapDesktop]::WindowFromPoint($point)
 $null=[NativeMapDesktop]::GetWindowThreadProcessId($target,[ref]$owner)
 if($owner -ne $p.Id){throw 'Point is covered by another process; click blocked'}
}
$fg=[NativeMapDesktop]::GetForegroundWindow();[uint32]$fgPid=0
$null=[NativeMapDesktop]::GetWindowThreadProcessId($fg,[ref]$fgPid)
if($job.action -in $inputActions) {
$null=[NativeMapDesktop]::ShowWindow($h,5)
if($job.action -eq "maximize"){$null=[NativeMapDesktop]::ShowWindow($h,3)}
$shell=New-Object -ComObject WScript.Shell
$null=$shell.AppActivate($p.Id)
$null=[NativeMapDesktop]::SetForegroundWindow($h)
Start-Sleep -Milliseconds 500
$fg=[NativeMapDesktop]::GetForegroundWindow();[uint32]$fgPid=0
$null=[NativeMapDesktop]::GetWindowThreadProcessId($fg,[ref]$fgPid)
AssertEditorForeground
}
if($job.action -in $inputActions){AssertEditorForeground}
if($job.action -in @('search','invoke')){$el=[System.Windows.Automation.AutomationElement]::FromHandle($h)}
if($job.action -eq 'search') {
 if($p.MainWindowTitle -ne 'Asset Browser'){throw 'Search requires Asset Browser'}
 $condition=New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty,[System.Windows.Automation.ControlType]::Edit)
 $edits=$el.FindAll([System.Windows.Automation.TreeScope]::Descendants,$condition)
 $target=$null
 foreach($edit in $edits){if($edit.Current.BoundingRectangle.X -gt 600){$target=$edit;break}}
 if(!$target){throw 'Search edit not exposed; no typing sent'}
 $target.SetFocus()
 $pattern=$target.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
 $pattern.SetValue([string]$job.text)
 AssertEditorForeground;[Windows.Forms.SendKeys]::SendWait('{ENTER}');Start-Sleep -Seconds 3
}
if($job.action -eq 'invoke') {
 $condition=New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty,[string]$job.name)
 $target=$el.FindFirst([System.Windows.Automation.TreeScope]::Descendants,$condition)
 if(!$target){throw ('Control not found: '+$job.name)}
 $pattern=$target.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
 $pattern.Invoke();Start-Sleep -Seconds 3
}

if($job.action -eq 'directclick') {
 $r=New-Object NativeMapDesktop+Rect;$null=[NativeMapDesktop]::GetWindowRect($h,[ref]$r);$point=New-Object NativeMapDesktop+Point;$point.X=$r.Left+[int]$job.x;$point.Y=$r.Top+[int]$job.y;$target=[NativeMapDesktop]::WindowFromPoint($point);[uint32]$owner=0;$null=[NativeMapDesktop]::GetWindowThreadProcessId($target,[ref]$owner);if($owner -ne $p.Id){throw 'Target belongs to another process'};$null=[NativeMapDesktop]::ScreenToClient($target,[ref]$point);$result.ClickClient=@($point.X,$point.Y);$result.TargetHandle=$target.ToInt64();$lparam=[IntPtr](($point.Y -shl 16) -bor ($point.X -band 65535));$null=[NativeMapDesktop]::PostMessage($target,0x201,[IntPtr]1,$lparam);$null=[NativeMapDesktop]::PostMessage($target,0x202,[IntPtr]0,$lparam);Start-Sleep -Seconds 3
}
if($job.action -eq 'hover'){
 $r=New-Object NativeMapDesktop+Rect;$null=[NativeMapDesktop]::GetWindowRect($h,[ref]$r);[Windows.Forms.Cursor]::Position=New-Object Drawing.Point(($r.Left+[int]$job.x),($r.Top+[int]$job.y));Start-Sleep -Seconds 3
}
if($job.action -eq 'focusgame'){
 $r=New-Object NativeMapDesktop+Rect;$null=[NativeMapDesktop]::GetWindowRect($h,[ref]$r);$x=$r.Left+[int]$job.x;$y=$r.Top+[int]$job.y;if($x -lt $r.Left -or $x -ge $r.Right -or $y -lt $r.Top -or $y -ge $r.Bottom){throw 'Outside REDkit'};AssertEditorForeground;AssertEditorPoint $x $y
 [Windows.Forms.Cursor]::Position=New-Object Drawing.Point($x,$y);[NativeMapDesktop]::mouse_event(8,0,0,0,[UIntPtr]::Zero);try{Start-Sleep -Milliseconds 100}finally{[NativeMapDesktop]::mouse_event(16,0,0,0,[UIntPtr]::Zero)};Start-Sleep -Seconds 3
}
if($job.action -in @('click','doubleclick')) {
 $r=New-Object NativeMapDesktop+Rect;$null=[NativeMapDesktop]::GetWindowRect($h,[ref]$r)
 $x=$r.Left+[int]$job.x;$y=$r.Top+[int]$job.y
 if($x -lt $r.Left -or $x -ge $r.Right -or $y -lt $r.Top -or $y -ge $r.Bottom){throw 'Click outside REDkit window'}
 AssertEditorForeground;AssertEditorPoint $x $y
 [Windows.Forms.Cursor]::Position=New-Object Drawing.Point($x,$y)
 [NativeMapDesktop]::mouse_event(2,0,0,0,[UIntPtr]::Zero);Start-Sleep -Milliseconds 80;[NativeMapDesktop]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
 if($job.action -eq 'doubleclick'){Start-Sleep -Milliseconds 100;[NativeMapDesktop]::mouse_event(2,0,0,0,[UIntPtr]::Zero);Start-Sleep -Milliseconds 80;[NativeMapDesktop]::mouse_event(4,0,0,0,[UIntPtr]::Zero)}
 Start-Sleep -Seconds 3
}
if($job.action -eq 'gamekey'){
 AssertEditorForeground
 $allowed=@{M=77;P=80;ENTER=13;ESC=27;UP=38;DOWN=40;F10=121};$key=([string]$job.key).ToUpper();if(!$allowed.ContainsKey($key)){throw 'Unsupported bounded game key'};[NativeMapDesktop]::keybd_event([byte]$allowed[$key],[byte][NativeMapDesktop]::MapVirtualKey([uint32]$allowed[$key],0),0,[UIntPtr]::Zero);try{Start-Sleep -Milliseconds 150}finally{[NativeMapDesktop]::keybd_event([byte]$allowed[$key],[byte][NativeMapDesktop]::MapVirtualKey([uint32]$allowed[$key],0),2,[UIntPtr]::Zero)};Start-Sleep -Seconds 3
}
if($job.action -eq 'key') {AssertEditorForeground;[Windows.Forms.SendKeys]::SendWait([string]$job.keys);Start-Sleep -Seconds 3}
if($job.keysAfter){$p.Refresh();[uint32]$owner=0;$null=[NativeMapDesktop]::GetWindowThreadProcessId($h,[ref]$owner);if($owner -ne $p.Id){throw 'Window changed before following keys'};AssertEditorForeground;[Windows.Forms.SendKeys]::SendWait([string]$job.keysAfter);Start-Sleep -Seconds 3}
if($job.waitSeconds){Start-Sleep -Seconds ([Math]::Min([int]$job.waitSeconds,15))}
$p.Refresh();$h=if($job.windowHandle){[IntPtr][long]$job.windowHandle}elseif($job.targetMain){[NativeMapDesktop]::FindEditorWindow([uint32]$p.Id)}else{$p.MainWindowHandle};if(!$h){$h=[NativeMapDesktop]::FindEditorWindow([uint32]$p.Id)};if($job.action -in @('search','invoke')){$el=[System.Windows.Automation.AutomationElement]::FromHandle($h)}
$rect=New-Object NativeMapDesktop+Rect;$null=[NativeMapDesktop]::GetWindowRect($h,[ref]$rect)
$screen=[Windows.Forms.SystemInformation]::VirtualScreen
$l=[Math]::Max($rect.Left,$screen.Left);$t=[Math]::Max($rect.Top,$screen.Top);$right=[Math]::Min($rect.Right,$screen.Right);$bottom=[Math]::Min($rect.Bottom,$screen.Bottom)
$w=$right-$l;$height=$bottom-$t
if($w -gt 0 -and $height -gt 0){$bmp=New-Object Drawing.Bitmap($w,$height);$g=[Drawing.Graphics]::FromImage($bmp);$g.CopyFromScreen($l,$t,0,0,$bmp.Size);$image=$root+'\'+$job.id+'.png';$bmp.Save($image,[Drawing.Imaging.ImageFormat]::Png);$g.Dispose();$bmp.Dispose();$result.Screenshot=$image}
$nodes=New-Object System.Collections.Generic.List[object]
function Walk($e,$depth){if($depth -gt 4 -or $nodes.Count -ge 180){return};try{$c=$e.Current;$b=$c.BoundingRectangle;$nodes.Add([pscustomobject]@{Name=$c.Name;Type=$c.ControlType.ProgrammaticName;Id=$c.AutomationId;X=$b.X;Y=$b.Y;Width=$b.Width;Height=$b.Height});$child=[System.Windows.Automation.TreeWalker]::ControlViewWalker.GetFirstChild($e);while($child){Walk $child ($depth+1);$child=[System.Windows.Automation.TreeWalker]::ControlViewWalker.GetNextSibling($child)}}catch{}}
if($job.includeControls){$el=[System.Windows.Automation.AutomationElement]::FromHandle($h);Walk $el 0}
$fg=[NativeMapDesktop]::GetForegroundWindow();[uint32]$fgPid=0;$null=[NativeMapDesktop]::GetWindowThreadProcessId($fg,[ref]$fgPid)
$result.WindowTitle=$p.MainWindowTitle;$result.Rect=@($rect.Left,$rect.Top,$rect.Right,$rect.Bottom);$result.Controls=$nodes.ToArray();$result.ForegroundPid=$fgPid;$result.Success=$true
}catch{$result.Error=$_.Exception.Message}
[IO.File]::WriteAllText(($root+'\'+$job.id+'.json'),($result|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))

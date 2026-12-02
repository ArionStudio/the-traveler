param([string]$Root = 'C:\WitcherMod\verification\desktop-runner-v1')
$ErrorActionPreference='Stop'
$mutex=New-Object Threading.Mutex($false,'Local\TravelerDesktopRunnerV1')
try{$owned=$mutex.WaitOne(0)}catch [Threading.AbandonedMutexException]{$owned=$true};if(!$owned){throw 'Worker already active'}
foreach($dir in @('inbox','outbox','captures','started')){[IO.Directory]::CreateDirectory((Join-Path $Root $dir))|Out-Null}
Add-Type -AssemblyName System.Windows.Forms,System.Drawing,UIAutomationClient,UIAutomationTypes
Add-Type -TypeDefinition @'
using System;using System.Text;using System.Runtime.InteropServices;using System.Collections.Generic;using System.Diagnostics;
public class TravelerDesktop {
 [StructLayout(LayoutKind.Sequential)] public struct RECT{public int Left,Top,Right,Bottom;}
 [StructLayout(LayoutKind.Sequential)] public struct POINT{public int X,Y;}
 [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT{public int dx,dy;public uint mouseData,dwFlags,time;public UIntPtr extra;}
 [StructLayout(LayoutKind.Sequential)] public struct KEYBDINPUT{public ushort vk,scan;public uint flags,time;public UIntPtr extra;}
 [StructLayout(LayoutKind.Explicit)] public struct UNION{[FieldOffset(0)]public MOUSEINPUT mouse;[FieldOffset(0)]public KEYBDINPUT key;}
 [StructLayout(LayoutKind.Sequential)] public struct INPUT{public uint type;public UNION data;}
 public delegate bool EnumProc(IntPtr h,IntPtr p);
 [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc p,IntPtr x);
 [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h,EnumProc p,IntPtr x);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h,StringBuilder b,int n);
 [DllImport("user32.dll")] public static extern int GetDlgCtrlID(IntPtr h);
 [DllImport("user32.dll",EntryPoint="GetWindowLongW",SetLastError=true)] public static extern int GetWindowStyle(IntPtr h,int index);
 [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW",CharSet=CharSet.Unicode,SetLastError=true)] static extern IntPtr TextLengthMessage(IntPtr h,uint m,UIntPtr w,IntPtr l,uint flags,uint timeout,out UIntPtr result);
 [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW",CharSet=CharSet.Unicode,SetLastError=true)] static extern IntPtr TextReadMessage(IntPtr h,uint m,UIntPtr w,StringBuilder l,uint flags,uint timeout,out UIntPtr result);
 [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW",CharSet=CharSet.Unicode,SetLastError=true)] static extern IntPtr TextWriteMessage(IntPtr h,uint m,UIntPtr w,string l,uint flags,uint timeout,out UIntPtr result);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsChild(IntPtr p,IntPtr c);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h,StringBuilder b,int n);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out RECT r);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern short GetAsyncKeyState(int key);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
 [StructLayout(LayoutKind.Sequential)] public struct GUITHREADINFO{public uint size,flags;public IntPtr active,focus,capture,menu,move,caret;public RECT caretRect;}
 [DllImport("user32.dll")] public static extern bool GetGUIThreadInfo(uint thread,ref GUITHREADINFO info);
 public static long Focused(IntPtr h){uint p;uint t=GetWindowThreadProcessId(h,out p);GUITHREADINFO g=new GUITHREADINFO();g.size=(uint)Marshal.SizeOf(g);if(!GetGUIThreadInfo(t,ref g))return 0;return g.focus.ToInt64();}
 public static void ChildFocus(IntPtr h){uint p;uint t=GetWindowThreadProcessId(h,out p);uint own=GetCurrentThreadId();bool a=false;try{if(t!=own)a=AttachThreadInput(own,t,true);SetFocus(h);}finally{if(a)AttachThreadInput(own,t,false);}}
 [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
 [DllImport("user32.dll",SetLastError=true)] public static extern bool AttachThreadInput(uint a,uint b,bool attach);
 [DllImport("user32.dll",SetLastError=true)] public static extern bool BringWindowToTop(IntPtr h);
 public class ActivationReport {
  public uint WorkerThread,ForegroundThread,TargetThread,ForegroundPid,TargetPid;
  public long Target,ForegroundBefore,ForegroundAfterCalls,ForegroundAfterWait;
  public bool AttachAttempted,AttachReturned,BringReturned,ForegroundReturned,DetachAttempted,DetachReturned;
  public int? AttachError,BringError,DetachError;
  public double WaitMs;public string Outcome="pending";
 }
 public static ActivationReport Activate(IntPtr h){
  ActivationReport r=new ActivationReport();r.Target=h.ToInt64();r.WorkerThread=GetCurrentThreadId();
  IntPtr foreground=GetForegroundWindow();r.ForegroundBefore=foreground.ToInt64();
  uint pid;r.ForegroundThread=GetWindowThreadProcessId(foreground,out pid);r.ForegroundPid=pid;
  r.TargetThread=GetWindowThreadProcessId(h,out pid);r.TargetPid=pid;
  try{
   if(r.ForegroundThread!=0&&r.ForegroundThread!=r.WorkerThread){r.AttachAttempted=true;r.AttachReturned=AttachThreadInput(r.WorkerThread,r.ForegroundThread,true);if(!r.AttachReturned)r.AttachError=Marshal.GetLastWin32Error();}
   r.BringReturned=BringWindowToTop(h);if(!r.BringReturned)r.BringError=Marshal.GetLastWin32Error();
   // SetForegroundWindow documents a boolean result, not GetLastError semantics.
   r.ForegroundReturned=SetForegroundWindow(h);r.ForegroundAfterCalls=GetForegroundWindow().ToInt64();
  }finally{if(r.AttachReturned){r.DetachAttempted=true;r.DetachReturned=AttachThreadInput(r.WorkerThread,r.ForegroundThread,false);if(!r.DetachReturned)r.DetachError=Marshal.GetLastWin32Error();}}
  return r;
 }
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int mode);
 [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr h,int mode);
 [DllImport("user32.dll",SetLastError=true)] public static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int width,int height,uint flags);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT point);
 [DllImport("user32.dll")] public static extern bool GetPhysicalCursorPos(out POINT point);
 [DllImport("user32.dll")] public static extern int GetSystemMetrics(int index);
 [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
 [DllImport("user32.dll",SetLastError=true)] public static extern uint SendInput(uint n,INPUT[] inputs,int size);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern short VkKeyScan(char c);
 [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint k,uint type);
 [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);
 [DllImport("user32.dll")] public static extern IntPtr GetMenu(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetSubMenu(IntPtr h,int index);
 [DllImport("user32.dll")] public static extern int GetMenuItemCount(IntPtr h);
 [DllImport("user32.dll")] public static extern uint GetMenuItemID(IntPtr h,int index);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)]public static extern int GetMenuString(IntPtr h,uint item,StringBuilder text,int length,uint flags);
 public static uint Owner(IntPtr h){uint p;GetWindowThreadProcessId(h,out p);return p;}
 public static string Title(IntPtr h){StringBuilder b=new StringBuilder(512);GetWindowText(h,b,512);return b.ToString();}
 public static string ClassName(IntPtr h){StringBuilder b=new StringBuilder(128);if(GetClassName(h,b,b.Capacity)==0)throw new Exception("Window class unavailable");return b.ToString();}
 public static void FilenameDialogGuard(IntPtr dialog,uint pid,string expectedTitle){
  if((expectedTitle!="Select a file"&&expectedTitle!="Load a game")||!IsWindow(dialog)||Owner(dialog)!=pid||Title(dialog)!=expectedTitle||ClassName(dialog)!="#32770"||!IsWindowEnabled(dialog)||GetForegroundWindow()!=dialog)throw new Exception("Exact foreground owned file dialog required");
 }
 public static void FilenameGuard(IntPtr dialog,IntPtr child,uint pid,string expectedTitle){
  FilenameDialogGuard(dialog,pid,expectedTitle);
  if(!IsWindow(child)||!IsChild(dialog,child)||Owner(child)!=pid||ClassName(child)!="Edit"||GetDlgCtrlID(child)!=1148||!IsWindowEnabled(child)||(GetWindowStyle(child,-16)&0x824)!=0)throw new Exception("Unique writable single-line filename Edit required");
 }
 public static IntPtr FilenameEdit(IntPtr dialog,uint pid,string expectedTitle){
  FilenameDialogGuard(dialog,pid,expectedTitle);
  List<IntPtr> matches=new List<IntPtr>();int visited=0;bool exceeded=false;
  EnumChildWindows(dialog,(h,p)=>{if(++visited>512){exceeded=true;return false;}StringBuilder name=new StringBuilder(128);if(GetClassName(h,name,name.Capacity)>0&&name.ToString()=="Edit"&&GetDlgCtrlID(h)==1148)matches.Add(h);return true;},IntPtr.Zero);
  if(exceeded||matches.Count!=1)throw new Exception("Filename Edit with control ID1148 absent or ambiguous");
  FilenameGuard(dialog,matches[0],pid,expectedTitle);return matches[0];
 }
 public static string FilenameRead(IntPtr dialog,IntPtr child,uint pid,string expectedTitle){
  FilenameGuard(dialog,child,pid,expectedTitle);UIntPtr count;
  if(TextLengthMessage(child,14,UIntPtr.Zero,IntPtr.Zero,0x23,500,out count)==IntPtr.Zero||count.ToUInt64()>2048)throw new Exception("Filename length read failed or exceeds2048");
  FilenameGuard(dialog,child,pid,expectedTitle);StringBuilder text=new StringBuilder(2050);
  if(TextReadMessage(child,13,new UIntPtr(2050),text,0x23,500,out count)==IntPtr.Zero||count.ToUInt64()>2048)throw new Exception("Filename text read failed or exceeds2048");
  string value=text.ToString();if(value.Length>2048||value.IndexOfAny(new char[]{'\r','\n','\0'})>=0)throw new Exception("Bounded single-line filename required");return value;
 }
 public static string FilenameWrite(IntPtr dialog,IntPtr child,uint pid,string expectedTitle,string value){
  if(value==null||value.Length>2048||value.IndexOfAny(new char[]{'\r','\n','\0'})>=0)throw new Exception("Bounded single-line filename required");
  FilenameGuard(dialog,child,pid,expectedTitle);UIntPtr changed;
  if(TextWriteMessage(child,12,UIntPtr.Zero,value,0x23,500,out changed)==IntPtr.Zero||changed.ToUInt64()==0)throw new Exception("Filename write failed or timed out; reconcile before new input");
  string actual=FilenameRead(dialog,child,pid,expectedTitle);if(!String.Equals(actual,value,StringComparison.Ordinal))throw new Exception("Filename readback mismatch");return actual;
 }
 public static long[] Windows(){List<long> rows=new List<long>();EnumWindows((h,d)=>{if(IsWindowVisible(h))rows.Add(h.ToInt64());return true;},IntPtr.Zero);return rows.ToArray();}
 public static void VirtualKey(ushort vk,bool up){INPUT i=new INPUT();i.type=1;i.data.key.vk=vk;i.data.key.scan=(ushort)MapVirtualKey(vk,0);i.data.key.flags=up?2u:0u;Send(new INPUT[]{i});}
 public static void Key(ushort vk,bool up){INPUT i=new INPUT();i.type=1;i.data.key.vk=vk;i.data.key.scan=(ushort)MapVirtualKey(vk,0);i.data.key.flags=(uint)(up?2:0);if((vk>=33&&vk<=46)||vk==163||vk==165)i.data.key.flags|=1;Send(new INPUT[]{i});}
 public static void ScanKey(ushort vk,bool up){INPUT i=new INPUT();i.type=1;i.data.key.scan=(ushort)MapVirtualKey(vk,0);i.data.key.flags=8u|(up?2u:0u);if((vk>=33&&vk<=46)||vk==163||vk==165)i.data.key.flags|=1;Send(new INPUT[]{i});}
 public static void Text(string text){List<INPUT> list=new List<INPUT>();foreach(char c in text){INPUT i=new INPUT();i.type=1;i.data.key.scan=c;i.data.key.flags=4;list.Add(i);i.data.key.flags=6;list.Add(i);}Send(list.ToArray());}
 public static void Mouse(uint flags,uint data){INPUT i=new INPUT();i.type=0;i.data.mouse.dwFlags=flags;i.data.mouse.mouseData=data;Send(new INPUT[]{i});}
 // BEGIN TravelerMouseEncoding
 public static uint WheelBits(int delta){if(delta!=120&&delta!=-120)throw new ArgumentException("One bounded wheel notch required");return unchecked((uint)delta);}
 public static int NormalizeAxis(int coordinate,int origin,int length){if(length<2||coordinate<origin||(long)coordinate>=((long)origin+length))throw new ArgumentException("Point outside virtual desktop");return (int)Math.Round((coordinate-origin)*65535.0/(length-1),MidpointRounding.AwayFromZero);}
 // END TravelerMouseEncoding
 public static void MoveMouseTo(int x,int y){INPUT i=new INPUT();i.type=0;i.data.mouse.dx=NormalizeAxis(x,GetSystemMetrics(76),GetSystemMetrics(78));i.data.mouse.dy=NormalizeAxis(y,GetSystemMetrics(77),GetSystemMetrics(79));i.data.mouse.dwFlags=0xC001u;Send(new INPUT[]{i});}
 public static void MoveMouseBy(int dx,int dy){if(dx < -32||dx > 32||dy < -32||dy > 32||Math.Abs(dx)+Math.Abs(dy)>32||(dx==0&&dy==0))throw new ArgumentException("Relative packet bounds rejected");INPUT i=new INPUT();i.type=0;i.data.mouse.dx=dx;i.data.mouse.dy=dy;i.data.mouse.dwFlags=0x0001u;Send(new INPUT[]{i});}
 static void Send(INPUT[] a){if(SendInput((uint)a.Length,a,Marshal.SizeOf(typeof(INPUT)))!=a.Length)throw new Exception("Input insertion failed: "+Marshal.GetLastWin32Error());}
}
// BEGIN TravelerGuardedInput: portable executor, native transport stays separate.
public interface ITravelerInputPort {
 TravelerCursorPosition CurrentPoint();void MoveRelative(int dx,int dy);void ButtonsUp();
 void Guard();void Move(int x,int y);void Wheel(int delta);void Left(bool up);void Key(int code,bool up);void Wait(int milliseconds);
 TravelerCursorObservation ObserveCursor(string phase,int increment,int requestedX,int requestedY);
}
public class TravelerCursorPosition {public int X,Y;}
public class TravelerCursorObservation {
 public string Phase;public int Increment;public long ElapsedMs;public bool Available,PhysicalAvailable;
 public int RequestedScreenX,RequestedScreenY,ActualScreenX,ActualScreenY,ActualPhysicalX,ActualPhysicalY;public long DriftX,DriftY;
}
public class TravelerInputProgress {
 public readonly List<TravelerCursorObservation> CursorObservations=new List<TravelerCursorObservation>();public bool CursorObservationTruncated;
 public int Completed;public bool InputAttempted;public bool InputDispatched;public bool PointerMoveAttempted;public bool PointerMoved;public bool ReleaseAttempted;public bool Released;
}
public static class TravelerInputExecutor {
 public static void ObserveCursor(ITravelerInputPort port,TravelerInputProgress progress,string phase,int increment,int requestedX,int requestedY) {
  // Two samples for initial settle plus two per step; diagnostics never inject.
  if(progress.CursorObservations.Count<66)progress.CursorObservations.Add(port.ObserveCursor(phase,increment,requestedX,requestedY));
  else progress.CursorObservationTruncated=true;
 }
 public static int KeyCode(string key) {
  switch(key) {case "M":return 77;case "P":return 80;case "ENTER":return 13;case "ESC":return 27;case "UP":return 38;case "DOWN":return 40;case "LEFT":return 37;case "RIGHT":return 39;case "TAB":return 9;case "SPACE":return 32;default:throw new ArgumentException("Sequence key outside allowlist");}
 }
 public static void Wheel(ITravelerInputPort port,TravelerInputProgress progress,int x,int y,int notches,int intervalMs) {
  if(notches==0||notches < -12||notches > 12||intervalMs<20||intervalMs>100)throw new ArgumentException("Wheel bounds rejected");
  int count=Math.Abs(notches);int delta=notches>0?120:-120;
  for(int i=0;i<count;i++) {
   port.Guard();progress.PointerMoveAttempted=true;port.Move(x,y);progress.PointerMoved=true;port.Guard();progress.InputAttempted=true;port.Wheel(delta);progress.InputDispatched=true;
   progress.Completed++;port.Wait(intervalMs);
  }
 }
 public static void Drag(ITravelerInputPort port,TravelerInputProgress progress,int x,int y,int endX,int endY,int durationMs,int steps) {
  if(durationMs<100||durationMs>2000||steps<2||steps>32||(x==endX&&y==endY))throw new ArgumentException("Drag bounds rejected");
  port.Guard();progress.PointerMoveAttempted=true;port.Move(x,y);progress.PointerMoved=true;
  // Let the native viewport consume the absolute jump before starting a drag.
  ObserveCursor(port,progress,"before_wait",0,x,y);port.Wait(60);ObserveCursor(port,progress,"after_wait",0,x,y);port.Guard();
  try {
   progress.InputAttempted=true;port.Left(false);progress.InputDispatched=true;int elapsed=0;int requestedX=x,requestedY=y;
   for(int i=1;i<=steps;i++) {
    int next=(int)Math.Round((double)i*durationMs/steps,MidpointRounding.AwayFromZero);
    ObserveCursor(port,progress,"before_wait",i,requestedX,requestedY);port.Wait(next-elapsed);ObserveCursor(port,progress,"after_wait",i,requestedX,requestedY);elapsed=next;port.Guard();
    int px=(int)Math.Round(x+(endX-x)*(double)i/steps,MidpointRounding.AwayFromZero);
    int py=(int)Math.Round(y+(endY-y)*(double)i/steps,MidpointRounding.AwayFromZero);
    port.Move(px,py);requestedX=px;requestedY=py;progress.Completed++;
   }
  } finally {progress.ReleaseAttempted=true;port.Left(true);progress.Released=true;}
 }
 public static void DragRelative(ITravelerInputPort port,TravelerInputProgress progress,int dx,int dy,int durationMs,int steps) {
  // Packet units are OS relative motion, not promised screen-pixel distances.
  if(dx < -256||dx > 256||dy < -256||dy > 256||Math.Abs(dx)+Math.Abs(dy)>256||(dx==0&&dy==0)||durationMs<100||durationMs>2000||steps<2||steps>32)throw new ArgumentException("Relative drag bounds rejected");
  int previousX=0,previousY=0;
  // Reject the entire schedule before any guard, cursor read, or button input.
  for(int i=1;i<=steps;i++) {
   int nextX=(int)Math.Round(dx*(double)i/steps,MidpointRounding.AwayFromZero);int nextY=(int)Math.Round(dy*(double)i/steps,MidpointRounding.AwayFromZero);
   if(Math.Abs(nextX-previousX)+Math.Abs(nextY-previousY)>32)throw new ArgumentException("Relative step exceeds32");previousX=nextX;previousY=nextY;
  }
  port.Guard();TravelerCursorPosition start=port.CurrentPoint();ObserveCursor(port,progress,"start",0,start.X,start.Y);
  try {
   progress.InputAttempted=true;port.Left(false);progress.InputDispatched=true;int elapsed=0;previousX=0;previousY=0;
   for(int i=1;i<=steps;i++) {
    port.Guard();TravelerCursorPosition before=port.CurrentPoint();
    int nextX=(int)Math.Round(dx*(double)i/steps,MidpointRounding.AwayFromZero);int nextY=(int)Math.Round(dy*(double)i/steps,MidpointRounding.AwayFromZero);
    int packetX=nextX-previousX,packetY=nextY-previousY;previousX=nextX;previousY=nextY;
    if(packetX!=0||packetY!=0){progress.PointerMoveAttempted=true;port.MoveRelative(packetX,packetY);}
    TravelerCursorPosition moved=port.CurrentPoint();
    if(moved.X!=before.X||moved.Y!=before.Y)progress.PointerMoved=true;
    ObserveCursor(port,progress,"before_wait",i,before.X+packetX,before.Y+packetY);
    int next=(int)Math.Round((double)i*durationMs/steps,MidpointRounding.AwayFromZero);port.Wait(next-elapsed);elapsed=next;
    ObserveCursor(port,progress,"after_wait",i,before.X+packetX,before.Y+packetY);
    port.Guard();TravelerCursorPosition after=port.CurrentPoint();
    if(Math.Abs((long)after.X-moved.X)>1||Math.Abs((long)after.Y-moved.Y)>1)throw new Exception("Relative drag cursor changed during wait");
    progress.Completed++;
   }
   TravelerCursorPosition end=port.CurrentPoint();ObserveCursor(port,progress,"end",steps,end.X,end.Y);
  } finally {progress.ReleaseAttempted=true;port.Left(true);progress.Released=true;}
 }
 public static void MoveRelative(ITravelerInputPort port,TravelerInputProgress progress,int dx,int dy,int durationMs,int steps) {
  // Relative motion only; never warp or inject a button. A caller must inspect
  // fresh native pixels before another request; OS deltas are not game pixels.
  if(dx < -256||dx > 256||dy < -256||dy > 256||Math.Abs(dx)+Math.Abs(dy)>256||(dx==0&&dy==0)||durationMs<100||durationMs>2000||steps<2||steps>32)throw new ArgumentException("Relative move bounds rejected");
  int previousX=0,previousY=0;
  for(int i=1;i<=steps;i++) {
   int nextX=(int)Math.Round(dx*(double)i/steps,MidpointRounding.AwayFromZero);int nextY=(int)Math.Round(dy*(double)i/steps,MidpointRounding.AwayFromZero);
   if(Math.Abs(nextX-previousX)+Math.Abs(nextY-previousY)>32)throw new ArgumentException("Relative step exceeds32");previousX=nextX;previousY=nextY;
  }
  port.Guard();port.ButtonsUp();TravelerCursorPosition start=port.CurrentPoint();ObserveCursor(port,progress,"start",0,start.X,start.Y);
  int elapsed=0;previousX=0;previousY=0;
  for(int i=1;i<=steps;i++) {
   port.Guard();TravelerCursorPosition before=port.CurrentPoint();
   int nextX=(int)Math.Round(dx*(double)i/steps,MidpointRounding.AwayFromZero);int nextY=(int)Math.Round(dy*(double)i/steps,MidpointRounding.AwayFromZero);
   int packetX=nextX-previousX,packetY=nextY-previousY;previousX=nextX;previousY=nextY;
   port.ButtonsUp();
   if(packetX!=0||packetY!=0){progress.PointerMoveAttempted=true;progress.InputAttempted=true;port.MoveRelative(packetX,packetY);progress.InputDispatched=true;}
   TravelerCursorPosition moved=port.CurrentPoint();
   if(moved.X!=before.X||moved.Y!=before.Y)progress.PointerMoved=true;
   ObserveCursor(port,progress,"before_wait",i,before.X+packetX,before.Y+packetY);
   int next=(int)Math.Round((double)i*durationMs/steps,MidpointRounding.AwayFromZero);port.Wait(next-elapsed);elapsed=next;
   ObserveCursor(port,progress,"after_wait",i,before.X+packetX,before.Y+packetY);
   port.Guard();port.ButtonsUp();TravelerCursorPosition after=port.CurrentPoint();
   if(Math.Abs((long)after.X-moved.X)>1||Math.Abs((long)after.Y-moved.Y)>1)throw new Exception("Relative move cursor changed during wait");
   progress.Completed++;
  }
  TravelerCursorPosition end=port.CurrentPoint();ObserveCursor(port,progress,"end",steps,end.X,end.Y);
 }
 public static void KeySequence(ITravelerInputPort port,TravelerInputProgress progress,string[] keys,int[] holds,int[] gaps) {
  if(keys==null||holds==null||gaps==null||keys.Length<1||keys.Length>16||holds.Length!=keys.Length||gaps.Length!=keys.Length)throw new ArgumentException("Sequence arrays rejected");
  int total=0;
  for(int i=0;i<keys.Length;i++) {
   KeyCode(keys[i]);if(holds[i]<20||holds[i]>500||gaps[i]<0||gaps[i]>500)throw new ArgumentException("Sequence timing rejected");total+=holds[i]+gaps[i];
  }
  if(total>5000)throw new ArgumentException("Sequence exceeds5000ms");
  for(int i=0;i<keys.Length;i++) {
   int code=KeyCode(keys[i]);port.Guard();progress.Released=false;
   try {progress.InputAttempted=true;port.Key(code,false);progress.InputDispatched=true;port.Wait(holds[i]);}
   finally {progress.ReleaseAttempted=true;port.Key(code,true);progress.Released=true;}
   progress.Completed++;port.Wait(gaps[i]);
  }
 }
}
// END TravelerGuardedInput
public class TravelerNativeInputPort:ITravelerInputPort {
 readonly int pid;readonly int session;readonly IntPtr window;readonly string started;readonly int[] rect;readonly DateTimeOffset cutoff;
 readonly Stopwatch elapsed=Stopwatch.StartNew();
 public TravelerNativeInputPort(int processId,long hwnd,string startedUtc,int[] expectedRect,string notAfterUtc,bool exclusiveDesktop,bool requireForeground) {
  if(!exclusiveDesktop||!requireForeground||processId<=0||hwnd<=0||String.IsNullOrEmpty(startedUtc)||expectedRect==null||expectedRect.Length!=4)throw new ArgumentException("Explicit exclusive target/foreground/rect required");
  DateTimeOffset parsed;if(String.IsNullOrEmpty(notAfterUtc)||!(notAfterUtc.EndsWith("Z",StringComparison.Ordinal)||notAfterUtc.EndsWith("+00:00",StringComparison.Ordinal))||!DateTimeOffset.TryParse(notAfterUtc,System.Globalization.CultureInfo.InvariantCulture,System.Globalization.DateTimeStyles.None,out parsed)||parsed.Offset!=TimeSpan.Zero)throw new ArgumentException("Explicit UTC cutoff required");
  if(expectedRect[2]<=expectedRect[0]||expectedRect[3]<=expectedRect[1]||(long)expectedRect[2]-expectedRect[0]>32768||(long)expectedRect[3]-expectedRect[1]>32768)throw new ArgumentException("Window bounds rejected");
  pid=processId;window=new IntPtr(hwnd);started=startedUtc;rect=(int[])expectedRect.Clone();cutoff=parsed;
  using(Process current=Process.GetCurrentProcess()){session=current.SessionId;}Guard();
 }
 public void Guard() {
  if(DateTimeOffset.UtcNow>=cutoff||elapsed.ElapsedMilliseconds>=5000)throw new Exception("Guarded input deadline expired");
  using(Process p=Process.GetProcessById(pid)) {
   if(p.ProcessName!="editor"||p.SessionId!=session||p.StartTime.ToUniversalTime().ToString("o")!=started)throw new Exception("Guarded input process changed");
  }
  if(!TravelerDesktop.IsWindow(window)||TravelerDesktop.Owner(window)!=(uint)pid||!TravelerDesktop.IsWindowEnabled(window)||TravelerDesktop.IsIconic(window)||TravelerDesktop.GetForegroundWindow()!=window)throw new Exception("Guarded input target/focus changed");
  if(!TravelerDesktop.Title(window).StartsWith("traveler_automation - The Witcher 3 REDkit",StringComparison.Ordinal))throw new Exception("Verification clone main required");
  TravelerDesktop.RECT current;if(!TravelerDesktop.GetWindowRect(window,out current)||current.Left!=rect[0]||current.Top!=rect[1]||current.Right!=rect[2]||current.Bottom!=rect[3])throw new Exception("Guarded input geometry changed");
 }
 public void Point(int x,int y) {
  Guard();if(x<0||y<0||x>=rect[2]-rect[0]||y>=rect[3]-rect[1])throw new ArgumentException("Relative point outside target");
  TravelerDesktop.POINT point;point.X=rect[0]+x;point.Y=rect[1]+y;
  TravelerDesktop.NormalizeAxis(point.X,TravelerDesktop.GetSystemMetrics(76),TravelerDesktop.GetSystemMetrics(78));
  TravelerDesktop.NormalizeAxis(point.Y,TravelerDesktop.GetSystemMetrics(77),TravelerDesktop.GetSystemMetrics(79));IntPtr hit=TravelerDesktop.WindowFromPoint(point);
  if(TravelerDesktop.Owner(hit)!=(uint)pid||(hit!=window&&!TravelerDesktop.IsChild(window,hit)))throw new Exception("Pointer point covered or outside owned main");
 }
 public void Move(int x,int y) {
  Point(x,y);TravelerDesktop.MoveMouseTo(rect[0]+x,rect[1]+y);Guard();
  TravelerDesktop.POINT actual;if(!TravelerDesktop.GetCursorPos(out actual)||Math.Abs(actual.X-(rect[0]+x))>1||Math.Abs(actual.Y-(rect[1]+y))>1)throw new Exception("Pointer was clamped or moved");
  Point(x,y);
 }
 public TravelerCursorPosition CurrentPoint() {
  Guard();TravelerDesktop.POINT actual;if(!TravelerDesktop.GetCursorPos(out actual))throw new Exception("Current cursor unavailable");
  int x=actual.X-rect[0],y=actual.Y-rect[1];Point(x,y);
  TravelerCursorPosition result=new TravelerCursorPosition();result.X=x;result.Y=y;return result;
 }
 public void MoveRelative(int dx,int dy) {
  if(dx < -32||dx > 32||dy < -32||dy > 32||Math.Abs(dx)+Math.Abs(dy)>32||(dx==0&&dy==0))throw new ArgumentException("Relative packet bounds rejected");
  TravelerCursorPosition before=CurrentPoint();
  // An experiment bound, not a measured OS acceleration factor: reserve an
  // owned reach envelope before sending, then inspect the actual cursor.
  int marginX=dx==0?1:129,marginY=dy==0?1:129;
  Point(before.X-marginX,before.Y-marginY);Point(before.X+marginX,before.Y-marginY);
  Point(before.X-marginX,before.Y+marginY);Point(before.X+marginX,before.Y+marginY);
  Point(before.X+dx,before.Y+dy);Guard();TravelerDesktop.MoveMouseBy(dx,dy);Guard();
  TravelerCursorPosition after=CurrentPoint();
  if(Math.Abs((long)after.X-before.X)>marginX||Math.Abs((long)after.Y-before.Y)>marginY)throw new Exception("Relative cursor displacement exceeded experiment bound");
 }
 public void ButtonsUp() {
  Guard();
  // GetAsyncKeyState high bit is current physical state; ignore its unreliable
  // low bit. Check both physical sides regardless of swapped-button settings.
  // https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getasynckeystate
  if((TravelerDesktop.GetAsyncKeyState(1)&0x8000)!=0||(TravelerDesktop.GetAsyncKeyState(2)&0x8000)!=0||(TravelerDesktop.GetAsyncKeyState(4)&0x8000)!=0||(TravelerDesktop.GetAsyncKeyState(5)&0x8000)!=0||(TravelerDesktop.GetAsyncKeyState(6)&0x8000)!=0)throw new Exception("Relative move requires all mouse buttons up");
  Guard();
 }
 public TravelerCursorObservation ObserveCursor(string phase,int increment,int requestedX,int requestedY) {
  // Read-only sample; no guard/input/focus/settings change. API failure is data,
  // not an invented (0,0) measurement or a new input-abort condition.
  TravelerCursorObservation sample=new TravelerCursorObservation();
  sample.Phase=phase;sample.Increment=increment;sample.ElapsedMs=elapsed.ElapsedMilliseconds;
  sample.RequestedScreenX=rect[0]+requestedX;sample.RequestedScreenY=rect[1]+requestedY;
  TravelerDesktop.POINT actual;sample.Available=TravelerDesktop.GetCursorPos(out actual);
  if(sample.Available){sample.ActualScreenX=actual.X;sample.ActualScreenY=actual.Y;sample.DriftX=(long)actual.X-sample.RequestedScreenX;sample.DriftY=(long)actual.Y-sample.RequestedScreenY;}
  TravelerDesktop.POINT physical;sample.PhysicalAvailable=TravelerDesktop.GetPhysicalCursorPos(out physical);
  if(sample.PhysicalAvailable){sample.ActualPhysicalX=physical.X;sample.ActualPhysicalY=physical.Y;}
  return sample;
 }
 public void Wheel(int delta) {Guard();TravelerDesktop.Mouse(0x0800u,TravelerDesktop.WheelBits(delta));}
 public void Left(bool up) {if(!up)Guard();TravelerDesktop.Mouse(up?4u:2u,0);}
 public void Key(int code,bool up) {if(!up)Guard();TravelerDesktop.Key((ushort)code,up);}
 public void Wait(int milliseconds) {
  Guard();Stopwatch wait=Stopwatch.StartNew();while(wait.ElapsedMilliseconds<milliseconds) {Guard();System.Threading.Thread.Sleep((int)Math.Min(10,Math.Max(1,milliseconds-wait.ElapsedMilliseconds)));}Guard();
 }
}
'@
[TravelerDesktop]::SetProcessDPIAware()|Out-Null
$utf8=New-Object Text.UTF8Encoding($false)
function WriteJson($path,$data){$temp=$path+'.tmp';[IO.File]::WriteAllText($temp,($data|ConvertTo-Json -Depth 12 -Compress),$utf8);[IO.File]::Move($temp,$path)}
function EditorProcessRow($process){
 try{
  if(!$process -or $process.HasExited -or $process.ProcessName -ne 'editor'){return $null}
  $started=$process.StartTime
  if($started -isnot [DateTime]){return $null}
  $row=[pscustomobject]@{pid=$process.Id;startedUtc=$started.ToUniversalTime().ToString('o');session=$process.SessionId}
  if($process.HasExited){return $null}
  return $row
 }catch{return $null}
}
function EditorProcessRows {
 foreach($process in @(Get-Process editor -ErrorAction SilentlyContinue)){
  $row=EditorProcessRow $process
  if($row){$row}
 }
}
function WindowRows {
 foreach($handle in [TravelerDesktop]::Windows()){
  $h=[IntPtr]$handle;$owner=[TravelerDesktop]::Owner($h);$p=Get-Process -Id $owner -ErrorAction SilentlyContinue
  $row=EditorProcessRow $p
  if($row){
   try{
    $r=New-Object TravelerDesktop+RECT
    if(![TravelerDesktop]::GetWindowRect($h,[ref]$r)){continue}
    $window=[pscustomobject]@{hwnd=$handle;pid=$owner;startedUtc=$row.startedUtc;title=[TravelerDesktop]::Title($h);enabled=[TravelerDesktop]::IsWindowEnabled($h);minimized=[TravelerDesktop]::IsIconic($h);rect=@($r.Left,$r.Top,$r.Right,$r.Bottom)}
    if(!$p.HasExited -and [TravelerDesktop]::IsWindow($h) -and [TravelerDesktop]::Owner($h) -eq $owner){$window}
   }catch{continue}
  }
 }
}
function StatusRows {
 $windows=@(WindowRows);$processes=@(EditorProcessRows)
 $current=@{}
 foreach($row in $processes){$current[[string]$row.pid]=$row.startedUtc}
 $freshWindows=@($windows|Where-Object {$current.ContainsKey([string]$_.pid) -and $current[[string]$_.pid] -eq $_.startedUtc})
 return [pscustomobject]@{windows=$freshWindows;editorProcesses=$processes}
}
# Only status observation runs here. Input guards still use fresh native queries.
function ReadStatusRowsBounded {
 $clock=[Diagnostics.Stopwatch]::StartNew()
 # Never accumulate collectors and never adopt an old request's late snapshot.
 if($null -ne $script:statusCollection){
  if(!$script:statusCollection.pending.IsCompleted){throw ('Status collection still blocked; phase='+$script:statusCollection.progress.phase+'; status unavailable')}
  $script:statusCollection.shell.Dispose();$script:statusCollection=$null
 }
 $progress=[hashtable]::Synchronized(@{phase='starting'})
 $code='param($progress)' + "`n" + '$ErrorActionPreference="Stop"' + "`n"
 foreach($name in @('EditorProcessRow','EditorProcessRows','WindowRows','StatusRows')){
  $body=(Get-Item ('Function:\'+$name)).ScriptBlock.ToString()
  if($name -eq 'StatusRows'){$body=$body.Replace('$windows=@(WindowRows);$processes=@(EditorProcessRows)','$progress.phase="WindowRows";$windows=@(WindowRows);$progress.phase="EditorProcessRows";$processes=@(EditorProcessRows)')}
  $code+='function '+$name+' {'+"`n"+$body+"`n}"+"`n"
 }
 $code+='$snapshot=StatusRows;$progress.phase="GetForegroundWindow";$snapshot|Add-Member NoteProperty foreground ([TravelerDesktop]::GetForegroundWindow().ToInt64());$progress.phase="CurrentSession";$snapshot|Add-Member NoteProperty session ([Diagnostics.Process]::GetCurrentProcess().SessionId);$snapshot' 
 $shell=[Management.Automation.PowerShell]::Create()
 try{
  [void]$shell.AddScript($code);[void]$shell.AddArgument($progress)
  $pending=$shell.BeginInvoke()
 }catch{$shell.Dispose();throw}
 $script:statusCollection=[pscustomobject]@{shell=$shell;pending=$pending;progress=$progress}
 while(!$pending.IsCompleted -and $clock.ElapsedMilliseconds -lt 2000){Start-Sleep -Milliseconds 10}
 if(!$pending.IsCompleted -or $clock.ElapsedMilliseconds -ge 2000){
  # Stop/Dispose/EndInvoke can block on native code. Retain one abandoned read;
  # future status requests fail promptly until it completes. No cache fallback.
  throw ('Status collection exceeded 2000ms; phase='+$progress.phase+'; status unavailable')
 }
 try{
  $values=@($shell.EndInvoke($pending))
  if($shell.HadErrors -or $values.Count -ne 1){throw 'Status collection failed; status unavailable'}
  return $values[0]
 }finally{$shell.Dispose();$script:statusCollection=$null}
}

function ConsoleKeyPlan($text){
 if($text -isnot [string] -or $text.Length -gt 160 -or $text -cnotmatch '\A[a-zA-Z0-9_(), ."-]+\z'){throw 'Bounded console command required'}
 $codes=New-Object 'Collections.Generic.List[int]'
 foreach($char in $text.ToCharArray()){
  $code=[TravelerDesktop]::VkKeyScan($char)
  if($code -lt 0 -or ($code -band 0xFE00)){throw 'Unsupported console character'}
  $codes.Add($code)
 }
 return $codes.ToArray()
}
function Target($job){
 if(!$job.pid -or !$job.hwnd -or !$job.startedUtc){throw 'pid, hwnd and startedUtc required'}
 $p=Get-Process -Id ([int]$job.pid) -ErrorAction Stop
 if($p.ProcessName -ne 'editor' -or $p.SessionId -ne [Diagnostics.Process]::GetCurrentProcess().SessionId -or $p.StartTime.ToUniversalTime().ToString('o') -ne $job.startedUtc){throw 'Target process changed'}
 $h=[IntPtr][long]$job.hwnd
 if(![TravelerDesktop]::IsWindow($h) -or [TravelerDesktop]::Owner($h) -ne $p.Id){throw 'Target window changed'}
 return $h
}
function AssertDeadline(){if($null -ne $script:inputNotAfter -and [DateTimeOffset]::UtcNow -ge $script:inputNotAfter){throw 'Desktop authorization expired; no further input'}}
function FocusTarget($h,$requireForeground=$false){
 AssertDeadline
 if($requireForeground -and [TravelerDesktop]::GetForegroundWindow() -ne $h){throw 'Desktop lease lost; input stopped without refocusing'}
 if(![TravelerDesktop]::IsWindowEnabled($h)){throw 'Target disabled by a modal dialog'}
 if([TravelerDesktop]::IsIconic($h)){[TravelerDesktop]::ShowWindow($h,9)|Out-Null}
 if([TravelerDesktop]::GetForegroundWindow() -ne $h){
  if($requireForeground){throw 'Desktop lease lost; input stopped without refocusing'}
  $script:focusDiagnostics=[TravelerDesktop]::Activate($h)
 }
 $limit=[Diagnostics.Stopwatch]::StartNew()
 while([TravelerDesktop]::GetForegroundWindow() -ne $h -and $limit.ElapsedMilliseconds -lt 400){Start-Sleep -Milliseconds 10}
 $foregroundAfter=[TravelerDesktop]::GetForegroundWindow().ToInt64()
 if($null -ne $script:focusDiagnostics){$script:focusDiagnostics.ForegroundAfterWait=$foregroundAfter;$script:focusDiagnostics.WaitMs=$limit.Elapsed.TotalMilliseconds;$script:focusDiagnostics.Outcome=if($foregroundAfter -eq $h.ToInt64()){'foreground_confirmed'}else{'activation_not_confirmed'}}
 if($foregroundAfter -ne $h.ToInt64()){throw 'Target did not become foreground'}
 AssertDeadline
}
function FocusInput($job,$h){FocusTarget $h ([bool]$job.requireForeground);if($job.childHwnd){$c=[IntPtr][long]$job.childHwnd;if(![TravelerDesktop]::IsChild($h,$c) -or [TravelerDesktop]::Owner($c) -ne $job.pid){throw 'Input child changed'};if([TravelerDesktop]::Focused($h) -ne $c.ToInt64()){[TravelerDesktop]::ChildFocus($c)};if([TravelerDesktop]::Focused($h) -ne $c.ToInt64()){throw 'Input child did not focus'}}}
function HoldForeground($h,$milliseconds){$deadline=[Diagnostics.Stopwatch]::StartNew();do{AssertForeground $h;Start-Sleep -Milliseconds ([Math]::Min(10,[Math]::Max(1,$milliseconds-$deadline.ElapsedMilliseconds)))}while($deadline.ElapsedMilliseconds -lt $milliseconds);AssertForeground $h}
function AssertForeground($h){AssertDeadline;if([TravelerDesktop]::GetForegroundWindow() -ne $h){throw 'Focus changed before input'}}
function InputInteger($value,$minimum,$maximum,$name){
 if(($value -isnot [int] -and $value -isnot [long]) -or $value -lt $minimum -or $value -gt $maximum){throw ('Integer bounds rejected: '+$name)}
 return [int]$value
}
function GuardedInputPort($job){
 if($job.exclusiveDesktop -isnot [bool] -or !$job.exclusiveDesktop -or $job.requireForeground -isnot [bool] -or !$job.requireForeground){throw 'Explicit exclusiveDesktop and requireForeground required'}
 if($job.expectedRect -isnot [Array] -or $job.expectedRect.Count -ne 4){throw 'Exact expectedRect required'}
 $rect=New-Object 'int[]' 4
 for($i=0;$i -lt 4;$i++){$rect[$i]=InputInteger $job.expectedRect[$i] -100000 100000 'expectedRect'}
 $pidValue=InputInteger $job.pid 1 2147483647 'pid';$hwndValue=$job.hwnd
 if(($hwndValue -isnot [int] -and $hwndValue -isnot [long]) -or $hwndValue -le 0){throw 'Positive integer hwnd required'}
 return [TravelerNativeInputPort]::new($pidValue,[long]$hwndValue,[string]$job.startedUtc,$rect,[string]$job.notAfterUtc,$true,$true)
}
function GuardedProgress($progress,$result,$complete){
 $result.inputAttempted=$progress.InputAttempted;$result.inputDispatched=$progress.InputDispatched
 $result.pointerMoveAttempted=$progress.PointerMoveAttempted;$result.pointerMoved=$progress.PointerMoved
 $result.cursorObservationSchema=1;$result.cursorCoordinateSpace='dpi-aware-screen-drift;physical-cursor-also-recorded';$result.cursorObservations=@($progress.CursorObservations.ToArray());$result.cursorObservationTruncated=$progress.CursorObservationTruncated
 $result.completedIncrements=$progress.Completed;$result.releaseAttempted=$progress.ReleaseAttempted;$result.buttonOrKeyReleased=$progress.Released
 $result.partialDispatched=(!$complete -and ($progress.InputAttempted -or $progress.PointerMoveAttempted))
 $result.inputOutcomeUnknown=$result.partialDispatched;$result.applicationEffectVerified=$false
}
function IsolatedNoReparse([string]$path){
 $cursor=[IO.Path]::GetFullPath($path)
 while($cursor){if([IO.File]::Exists($cursor) -or [IO.Directory]::Exists($cursor)){if(([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint) -ne 0){throw 'Isolated path reparse ancestry forbidden'}};$parent=[IO.Path]::GetDirectoryName($cursor);if($parent -eq $cursor){break};$cursor=$parent}
}
function IsolatedHash([string]$path,[long]$maximum){
 AssertDeadline;IsolatedNoReparse $path
 $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 $sha=[Security.Cryptography.SHA256]::Create();$buffer=New-Object byte[] 1048576
 try{if($stream.Length -gt $maximum){throw 'Isolated evidence byte bound exceeded'};while($true){AssertDeadline;$n=$stream.Read($buffer,0,$buffer.Length);AssertDeadline;if($n -eq 0){break};$sha.TransformBlock($buffer,0,$n,$buffer,0)|Out-Null};$sha.TransformFinalBlock([byte[]]@(),0,0)|Out-Null;return ([BitConverter]::ToString($sha.Hash)).Replace('-','').ToLowerInvariant()}
 finally{$stream.Dispose();$sha.Dispose()}
}
function IsolatedJSON([string]$path,[string]$expected){
 AssertDeadline;IsolatedNoReparse $path
 $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 $memory=New-Object IO.MemoryStream;$sha=[Security.Cryptography.SHA256]::Create()
 try{if($stream.Length -gt 65536){throw 'Bounded isolated JSON required'};$stream.CopyTo($memory);AssertDeadline;$bytes=$memory.ToArray();$hash=([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant();if($hash -cne $expected){throw 'Copy artifact bytes changed before parse'};return ([Text.Encoding]::UTF8.GetString($bytes)|ConvertFrom-Json)}finally{$stream.Dispose();$memory.Dispose();$sha.Dispose()}
}
function AssertInstalledLaunchSafe {
 # A persistence-only patch can release its own save lock. Ordinary installed
 # editor launch waits until the controller verifies exact probe removal.
 $probe='C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/scripts/local/travelerprobes/traveler_isolated_persistence.ws'
 if(Test-Path -LiteralPath $probe -ErrorAction Stop){throw 'Isolated persistence probe present; installed editor launch blocked'}
}
function LaunchIsolated($job,$result){
 $ownedBase='C:/WitcherMod/verification/desktop-runner-v1'
 if($job.operationId -isnot [string] -or $job.operationId -cnotmatch '^[0-9a-f]{32}$'){throw 'Exact isolated operation ID required'}
 if($job.exclusiveDesktop -isnot [bool] -or !$job.exclusiveDesktop -or $null -eq $script:inputNotAfter){throw 'Explicit exclusive desktop and UTC cutoff required'}
 foreach($name in @('manifestSHA256','copyReceiptSHA256','specSHA256','sourceInventorySHA256','copyReadbackSHA256','executableSHA256','gameconfSHA256')){if($job.$name -isnot [string] -or $job.$name -cnotmatch '^[0-9a-f]{64}$'){throw 'Exact isolated proof hash required'}}
 $fileCount=InputInteger $job.filesVerified 1 300000 'filesVerified'
 $runtime=$ownedBase+'/runtime/'+$job.operationId;$operation=$ownedBase+'/isolation-operations/'+$job.operationId
 $exe=$runtime+'/bin/x64_RedKit/editor.exe';$gameconf=$runtime+'/bin/gameconf.cfg'
 $reservation=$operation+'/welcome.launch.started.json'
 foreach($path in @($operation,$runtime,$reservation)){IsolatedNoReparse $path}
 if([IO.File]::Exists($reservation)){throw 'Isolated launch already attempted; recover existing result, no replay'}
 if(@(Get-Process -Name editor -ErrorAction SilentlyContinue).Count -ne 0){throw 'An editor process already exists'}
 foreach($pair in @(@('copy.receipt.json',$job.copyReceiptSHA256,65536),@('spec.json',$job.specSHA256,65536),@('runtime-inventory.json',$job.sourceInventorySHA256,268435456),@('runtime-readback.json',$job.copyReadbackSHA256,268435456))){if((IsolatedHash ($operation+'/'+$pair[0]) ([long]$pair[2])) -cne $pair[1]){throw 'Copy artifact hash mismatch'}}
 $receipt=IsolatedJSON ($operation+'/copy.receipt.json') $job.copyReceiptSHA256
 $spec=IsolatedJSON ($operation+'/spec.json') $job.specSHA256
 if($receipt.schemaVersion -ne 1 -or $receipt.operationId -cne $job.operationId -or $receipt.runtimeRoot -cne $runtime -or $receipt.phase -cne 'completed' -or $receipt.complete -isnot [bool] -or !$receipt.complete -or $receipt.filesCopied -ne $fileCount -or $receipt.specSHA256 -cne $job.specSHA256 -or $receipt.inventorySHA256 -cne $job.sourceInventorySHA256 -or $receipt.readbackSHA256 -cne $job.copyReadbackSHA256){throw 'Complete exact native copy receipt required'}
 foreach($name in @('editorLaunched','fixtureCopied','personalProfileCopied','sourceAtomicityVerified')){if($receipt.$name -isnot [bool] -or $receipt.$name){throw 'Unexpected copy scope'}}
 if($spec.operationId -cne $job.operationId -or $spec.runtimeRoot -cne $runtime -or $spec.sourceRoot -cne 'C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit' -or $spec.notAfterUtc -cne $job.notAfterUtc){throw 'Exact copy cutoff and source ownership required'}
 $documents=[Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments).Replace('\','/').TrimEnd('/')
 $profile=$documents+'/TheTraveler-Verification-'+$job.operationId
 if($job.profileRoot -isnot [string] -or $job.profileRoot -cne $profile -or [IO.Path]::GetFileName($documents) -ine 'Documents'){throw 'Exact native Documents profile required'}
 IsolatedNoReparse $profile
 if([IO.File]::Exists($profile) -or [IO.Directory]::Exists($profile)){throw 'Unique isolated profile already exists'}
 foreach($pair in @(@($exe,$job.executableSHA256,$job.executableBytes),@($gameconf,$job.gameconfSHA256,$job.gameconfBytes))){if(($pair[2] -isnot [int] -and $pair[2] -isnot [long]) -or $pair[2] -le 0 -or $pair[2] -gt 1073741824){throw 'Bounded critical runtime bytes required'};if((IsolatedHash $pair[0] 1073741824) -cne $pair[1] -or (Get-Item -LiteralPath $pair[0]).Length -ne $pair[2]){throw 'Critical copied runtime bytes changed'}}
 # Atomic reservation survives interrupted Start-Process or lost receipts.
 AssertDeadline
 $stream=[IO.File]::Open($reservation,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try{$bytes=[Text.Encoding]::UTF8.GetBytes((@{schemaVersion=1;operationId=$job.operationId;requestId=$job.id;manifestSHA256=$job.manifestSHA256;copyReceiptSHA256=$job.copyReceiptSHA256;atUtc=[DateTime]::UtcNow.ToString('o');phase='launch_reserved';welcomeOnly=$true;gameplayAuthorized=$false;saveTrialAuthorized=$false}|ConvertTo-Json -Compress));$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true)}finally{$stream.Dispose()}
 $result.launchReservationCreated=$true;$result.launchReservation=$reservation
 AssertDeadline
 if(@(Get-Process -Name editor -ErrorAction SilentlyContinue).Count -ne 0){throw 'Editor appeared at isolated launch boundary'}
 IsolatedNoReparse $exe;IsolatedNoReparse $gameconf;IsolatedNoReparse $profile
 if([IO.File]::Exists($profile) -or [IO.Directory]::Exists($profile)){throw 'Unique isolated profile appeared before launch'}
 $result.launchAttempted=$true;$result.launchOutcomeUnknown=$true
 $p=Start-Process -FilePath $exe -ArgumentList '-forceshadercacheusage' -WorkingDirectory (Split-Path $exe) -PassThru
 $p.Refresh();if($p.HasExited -or $p.MainModule.FileName.Replace('\','/') -ine $exe){throw 'Copied editor exited or executable identity changed; reconcile without replay'}
 $result.launchedPid=$p.Id;$result.startedUtc=$p.StartTime.ToUniversalTime().ToString('o');$result.executable=$exe;$result.operationId=$job.operationId
 $result.launchOutcomeUnknown=$false;$result.welcomeOnly=$true;$result.nativePathsVerified=$false;$result.gameplayAuthorized=$false;$result.saveTrialAuthorized=$false
}
# Separate copied-runtime relaunch action. Original installed launch is unchanged.
function RelaunchRelative([string]$value){
 if(!$value -or $value.Length -gt 512 -or $value -match '[\\:]' -or $value.StartsWith('/') -or $value.EndsWith('/') -or $value -match '[\x00-\x1f*?"<>|]'){throw 'Strict bounded relative inventory path required'}
 foreach($part in $value.Split('/')){if(!$part -or $part -in @('.','..') -or $part.EndsWith('.') -or $part.EndsWith(' ') -or $part -match '^(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)'){throw 'Noncanonical inventory segment'}}
 return $value
}
function RelaunchJSON([string]$path,[string]$hash){
 AssertDeadline;IsolatedNoReparse $path
 $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 $memory=New-Object IO.MemoryStream;$sha=[Security.Cryptography.SHA256]::Create();$buffer=New-Object byte[] 32768
 try{
  if($stream.Length -gt 4194304){throw 'Relaunch spec exceeds byte bound'}
  while($true){AssertDeadline;$n=$stream.Read($buffer,0,$buffer.Length);AssertDeadline;if(!$n){break};$memory.Write($buffer,0,$n)}
  $bytes=$memory.ToArray();if(([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant() -cne $hash){throw 'Relaunch spec raw bytes changed'}
  return ([Text.Encoding]::UTF8.GetString($bytes)|ConvertFrom-Json)
 }finally{$stream.Dispose();$memory.Dispose();$sha.Dispose()}
}
function RelaunchTree([string]$root){
 AssertDeadline;IsolatedNoReparse $root
 if(![IO.Directory]::Exists($root)){throw 'Previously owned profile/config directory required'}
 $root=[IO.Path]::GetFullPath($root).Replace('\','/').TrimEnd('/');$files=New-Object Collections.Generic.List[object];$dirs=New-Object Collections.Generic.List[string]
 $pending=New-Object Collections.Generic.Queue[string];$pending.Enqueue($root);$bytes=0L;$entries=0
 while($pending.Count){
  AssertDeadline;$folder=$pending.Dequeue();IsolatedNoReparse $folder
  foreach($item in @(Get-ChildItem -LiteralPath $folder -Force -ErrorAction Stop)){
   AssertDeadline;$entries++;if($entries -gt 8192){throw 'Relaunch directory entry bound exceeded'}
   IsolatedNoReparse $item.FullName;$relative=$item.FullName.Replace('\','/').Substring($root.Length+1);RelaunchRelative $relative|Out-Null
   if($item.PSIsContainer){$dirs.Add($relative);$pending.Enqueue($item.FullName)}else{
    if($files.Count -ge 4096 -or $item.Length -gt 268435456){throw 'Relaunch file/count bound exceeded'}
    $bytes+=[long]$item.Length;if($bytes -gt 8589934592){throw 'Relaunch inventory byte bound exceeded'}
    $hash=IsolatedHash $item.FullName 268435456;$after=Get-Item -LiteralPath $item.FullName
    if($after.Length -ne $item.Length -or $after.LastWriteTimeUtc.Ticks -ne $item.LastWriteTimeUtc.Ticks){throw 'Inventory file changed during hash'}
    $files.Add([pscustomobject]@{path=$relative;sha256=$hash;bytes=[long]$item.Length;regular=$true;reparsePoint=$false})
   }
  }
 }
 return @{files=@($files.ToArray()|Sort-Object path);directories=@($dirs.ToArray()|Sort-Object);bytes=$bytes}
}
function RelaunchSameFiles($actual,$expected){
 if(@($actual).Count -ne @($expected).Count){throw 'Exact inventory membership changed'}
 $index=@{};foreach($row in @($expected)){
  $name=RelaunchRelative ([string]$row.path);$key=$name.ToLowerInvariant()
  if($index.ContainsKey($key) -or $row.sha256 -isnot [string] -or $row.sha256 -cnotmatch '^[0-9a-f]{64}$' -or $row.regular -isnot [bool] -or !$row.regular -or $row.reparsePoint -isnot [bool] -or $row.reparsePoint){throw 'Exact expected regular-file metadata required'}
  $size=InputInteger $row.bytes 0 268435456 'inventory bytes';$index[$key]=@($row.sha256,[long]$size)
 }
 foreach($row in @($actual)){$key=([string]$row.path).ToLowerInvariant();if(!$index.ContainsKey($key) -or $row.sha256 -cne $index[$key][0] -or [long]$row.bytes -ne $index[$key][1]){throw 'Exact inventory bytes changed'};$index.Remove($key)}
 if($index.Count){throw 'Inventory membership incomplete'}
}
function RelaunchOverlays($spec){
 $shared=@('bin/config/base/the_traveler_shared.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_shared.xml')
 $library=@('bin/config/base/the_traveler_library.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_library.xml')
 $presets=@('bin/config/base/the_traveler_presets.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_presets.xml')
 $branchPlans=@('bin/config/base/the_traveler_branch_plans.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_branch_plans.xml')
 $runCopies=@('bin/config/base/the_traveler_run_copies.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_run_copies.xml')
 $rows=@($spec.runtimeOverlays);$seen=@{}
 if($rows.Count -notin @(0,2,4,6,8,10)){throw 'Exact shared pair, shared-library four, shared-library-preset six or complete eight or ten overlay set required'}
 foreach($row in $rows){
  if($row.path -isnot [string] -or $row.path -cnotin @($shared+$library+$presets+$branchPlans+$runCopies) -or $seen.ContainsKey($row.path)){throw 'Unknown or repeated runtime overlay'}
  $seen[$row.path]=$true
 }
 $required=if($rows.Count -eq 2){$shared}elseif($rows.Count -eq 4){@($shared+$library)}elseif($rows.Count -eq 6){@($shared+$library+$presets)}elseif($rows.Count -eq 8){@($shared+$library+$presets+$branchPlans)}elseif($rows.Count -eq 10){@($shared+$library+$presets+$branchPlans+$runCopies)}else{@()}
 foreach($path in $required){if(!$seen.ContainsKey($path)){throw 'Complete shared/library/preset base required before complete branch-plan pair'}}
 $pinned=@($spec.configFiles|Where-Object{$seen.ContainsKey([string]$_.path)})
 RelaunchSameFiles $rows $pinned
 RelaunchSameFiles $pinned $rows
}
function RelaunchConfig($spec){
 RelaunchOverlays $spec
 $actual=New-Object Collections.Generic.List[object]
 foreach($group in @('bin/config/base','bin/config/r4game/user_config_matrix/pc')){
  $tree=RelaunchTree ($spec.runtimeRoot+'/'+$group)
  foreach($row in @($tree.files)){$actual.Add([pscustomobject]@{path=$group+'/'+$row.path;sha256=$row.sha256;bytes=$row.bytes;regular=$true;reparsePoint=$false})}
 }
 RelaunchSameFiles @($actual.ToArray()) @($spec.configFiles)
}
function RelaunchCritical($spec){
 foreach($pair in @(@($spec.executable,$spec.executableSHA256,$spec.executableBytes),@(($spec.runtimeRoot+'/bin/gameconf.cfg'),$spec.gameconfSHA256,$spec.gameconfBytes))){
  if($pair[1] -isnot [string] -or $pair[1] -cnotmatch '^[0-9a-f]{64}$'){throw 'Pinned critical hash required'}
  $size=InputInteger $pair[2] 1 1073741824 'critical runtime bytes'
  if((IsolatedHash $pair[0] 1073741824) -cne $pair[1] -or (Get-Item -LiteralPath $pair[0]).Length -ne $size){throw 'Critical copied runtime bytes changed'}
 }
 $config=$spec.runtimeRoot+'/bin/gameconf.cfg';IsolatedNoReparse $config
 if((Get-Item -LiteralPath $config).Length -gt 65536){throw 'Bounded copied gameconf required'}
 $text=[Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($config))
 $titles=@([regex]::Matches($text,'(?m)^\s*title\s+"([^"\r\n]+)"'))
 if($titles.Count -ne 1 -or $titles[0].Groups[1].Value -cne ('TheTraveler-Verification-'+$spec.operationId)){throw 'Exact existing profile title required'}
}
function RelaunchProbe($spec){
 $path='C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/scripts/local/travelerprobes/traveler_isolated_persistence.ws'
 if($spec.projectProbe.path -cne $path -or $spec.projectProbe.present -isnot [bool]){throw 'Exact verification-only probe observation required'}
 IsolatedNoReparse $path;$present=[IO.File]::Exists($path)
 if($present -ne $spec.projectProbe.present -or [IO.Directory]::Exists($path)){throw 'Verification-only probe presence changed'}
 if($present){$size=InputInteger $spec.projectProbe.bytes 1 268435456 'probe bytes';if((IsolatedHash $path 268435456) -cne $spec.projectProbe.sha256 -or (Get-Item -LiteralPath $path).Length -ne $size){throw 'Verification-only project probe changed'}}
}
function RelaunchProfile($spec){
 $tree=RelaunchTree $spec.profileRoot;RelaunchSameFiles @($tree.files) @($spec.profileFiles)
 $expected=@($spec.profileDirectories|ForEach-Object {(RelaunchRelative ([string]$_)).ToLowerInvariant()}|Sort-Object)
 $actual=@($tree.directories|ForEach-Object {$_.ToLowerInvariant()}|Sort-Object)
 if(@($expected|Select-Object -Unique).Count -ne $expected.Count -or (($actual -join "`n") -cne ($expected -join "`n"))){throw 'Exact owned profile directory membership changed'}
 IsolatedNoReparse ($spec.profileRoot+'/editoruser.settings');IsolatedNoReparse ($spec.profileRoot+'/profile.settings');IsolatedNoReparse $spec.saveRoot
}
function RelaunchWERValue([string]$text,[string]$key){
 $values=@([regex]::Matches($text,'(?m)^'+[regex]::Escape($key)+'=([^\r\n]*)\r?$'))
 if($values.Count -ne 1){throw 'Exact unique native WER field required'}
 return $values[0].Groups[1].Value
}
function RelaunchNativeCrash($spec,$session,$previous,$currentOwner=$null){
 $receipt=$spec.nativeCrash;$wer=$receipt.wer
 if($receipt.schemaVersion -ne 1 -or $receipt.state -cne 'native_crash' -or $receipt.terminationKind -cne 'native_crash' -or
    $receipt.nativeCrashVerified -isnot [bool] -or !$receipt.nativeCrashVerified -or $receipt.cleanCloseVerified -isnot [bool] -or $receipt.cleanCloseVerified -or
    $receipt.forcedTermination -isnot [bool] -or $receipt.forcedTermination -or $receipt.editorAbsentObserved -isnot [bool] -or !$receipt.editorAbsentObserved -or
    $receipt.operationId -cne $spec.operationId -or $receipt.manifestSHA256 -cne $spec.manifestSHA256 -or
    $receipt.previousProcess.pid -ne $previous.pid -or $receipt.previousProcess.startedUtc -cne $previous.startedUtc -or
    $receipt.previousProcess.executable -cne $spec.executable -or $receipt.previousProcess.executableSHA256 -cne $spec.executableSHA256){throw 'Exact native crash termination receipt required'}
 if($spec.nativeCrashSHA256 -isnot [string] -or $spec.nativeCrashSHA256 -cnotmatch '^[0-9a-f]{64}$' -or
    $receipt.previousSessionSHA256 -isnot [string] -or $receipt.previousSessionSHA256 -cnotmatch '^[0-9a-f]{64}$'){throw 'Pinned crash/session provenance required'}
 if($wer.path -isnot [string] -or $wer.path -cnotmatch '^C:/ProgramData/Microsoft/Windows/WER/ReportArchive/AppCrash_editor[.]exe_[A-Za-z0-9_.-]{1,220}/Report[.]wer$' -or
    $wer.sha256 -isnot [string] -or $wer.sha256 -cnotmatch '^[0-9a-f]{64}$' -or $wer.encoding -cnotin @('utf-16-le','utf-16-be','utf-8') -or
    $wer.pidCorrelation -cne 'observed_app_session_guid_prefix'){throw 'Pinned allowlisted native WER required'}
 $size=InputInteger $wer.bytes 2 1048576 'native WER bytes'
 AssertDeadline;IsolatedNoReparse $wer.path
 $stream=[IO.File]::Open($wer.path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 $sha=[Security.Cryptography.SHA256]::Create()
 try{
  if($stream.Length -ne $size){throw 'Native WER size changed'}
  $bytes=New-Object byte[] $size;$offset=0
  while($offset -lt $size){AssertDeadline;$count=$stream.Read($bytes,$offset,$size-$offset);if($count -le 0){throw 'Native WER truncated'};$offset+=$count}
  AssertDeadline
  $hash=([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()
  if($hash -cne $wer.sha256){throw 'Pinned native WER bytes changed'}
  switch($wer.encoding){
   'utf-16-le'{if($bytes[0] -ne 255 -or $bytes[1] -ne 254 -or ($size%2)){throw 'Native WER UTF16LE BOM required'};$decoder=New-Object Text.UnicodeEncoding($false,$false,$true);$text=$decoder.GetString($bytes,2,$size-2)}
   'utf-16-be'{if($bytes[0] -ne 254 -or $bytes[1] -ne 255 -or ($size%2)){throw 'Native WER UTF16BE BOM required'};$decoder=New-Object Text.UnicodeEncoding($true,$false,$true);$text=$decoder.GetString($bytes,2,$size-2)}
   'utf-8'{$decoder=New-Object Text.UTF8Encoding($false,$true);$skip=0;if($size -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191){$skip=3};$text=$decoder.GetString($bytes,$skip,$size-$skip)}
  }
 }finally{$stream.Dispose();$sha.Dispose()}
 $lines=@($text -split '\r?\n');if($text.IndexOf([char]0) -ge 0 -or $lines.Count -gt 8192){throw 'Bounded native WER lines required'}
 $fields=@{};foreach($line in $lines){$equals=$line.IndexOf('=');if($equals -lt 0){continue};$key=$line.Substring(0,$equals);if($fields.ContainsKey($key)){throw 'Duplicate native WER field'};$fields[$key]=$line.Substring($equals+1)}
 foreach($pair in @(@('EventType',$wer.eventType),@('EventTime',$wer.eventTime),@('AppSessionGuid',$wer.appSessionGuid),@('AppPath',$wer.appPath),@('ReportIdentifier',$wer.reportIdentifier))){
  if((RelaunchWERValue $text $pair[0]) -cne $pair[1]){throw 'Native WER metadata changed'}
 }
 foreach($pair in @(@('Exception Code',$wer.exceptionCode),@('Exception Offset',$wer.faultOffset))){
  $names=@($fields.Keys|Where-Object {$_ -cmatch '^Sig\[[0-9]{1,2}\][.]Name$' -and $fields[$_] -ceq $pair[0]})
  if($names.Count -ne 1){throw 'Exact native WER exception signature required'}
  $valueKey=$names[0].Substring(0,$names[0].Length-5)+'.Value'
  if(!$fields.ContainsKey($valueKey) -or $fields[$valueKey].ToLowerInvariant() -cne $pair[1]){throw 'Native WER exception signature changed'}
 }
 if($wer.eventType -cne 'APPCRASH' -or $wer.eventTime -isnot [string] -or $wer.eventTime -cnotmatch '^[1-9][0-9]{1,18}$' -or
    $wer.appSessionGuid -cnotmatch '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$' -or
    $wer.exceptionCode -cnotmatch '^[0-9a-fA-F]{8}$' -or $wer.faultOffset -cnotmatch '^[0-9a-fA-F]{8,16}$' -or $wer.reportIdentifier -cnotmatch '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$' -or
    ![String]::Equals(([string]$wer.appPath).Replace('\','/'),$spec.executable,[StringComparison]::OrdinalIgnoreCase) -or
    [Convert]::ToInt64($wer.appSessionGuid.Substring(0,8),16) -ne $previous.pid){throw 'Native WER copied-process correlation failed'}
 $crashOccurredUtc=[DateTime]::FromFileTimeUtc([long]$wer.eventTime)
 if($crashOccurredUtc -lt [DateTimeOffset]::Parse($previous.startedUtc).UtcDateTime -or
    $crashOccurredUtc -gt [DateTimeOffset]::Parse($receipt.observedAtUtc).UtcDateTime -or $crashOccurredUtc -gt [DateTime]::UtcNow){throw 'Native WER event outside prior process observation'}
 AssertDeadline
 $processes=@(Get-Process editor -ErrorAction SilentlyContinue)
 if($null -eq $currentOwner){if($processes.Count){throw 'Editor present during prelaunch native crash verification'}}
 else{
  $ownedPid=InputInteger $currentOwner.pid 1 2147483647 'current crash-recovery pid'
  if($processes.Count -ne 1 -or $processes[0].Id -ne $ownedPid -or
     $processes[0].StartTime.ToUniversalTime().ToString('o') -cne $currentOwner.startedUtc -or
     $processes[0].MainModule.FileName.Replace('\','/') -ine $spec.executable){throw 'Exact current crash-recovery process required'}
 }

}
function RelaunchClockObservation($spec,$currentOwner=$null){
 $bridge=$spec.absenceClockObservation
 if($null -eq $bridge){return $null}
 $keys=@($bridge.PSObject.Properties.Name|Sort-Object)
 if(($keys -join ',') -cne 'attemptId,clientReceivedAtUtc,clientRequestElapsedSeconds,nativeObservedAtUtc,operationId,requestId,responseSHA256,schemaVersion' -or
    $bridge.schemaVersion -ne 1 -or $bridge.attemptId -cne $spec.attemptId -or $bridge.operationId -cne $spec.operationId -or
    $bridge.requestId -isnot [string] -or $bridge.requestId -cnotmatch '^[0-9a-f]{32}$' -or
    $bridge.responseSHA256 -isnot [string] -or $bridge.responseSHA256 -cnotmatch '^[0-9a-f]{64}$' -or
    ($bridge.clientRequestElapsedSeconds -isnot [double] -and $bridge.clientRequestElapsedSeconds -isnot [decimal] -and $bridge.clientRequestElapsedSeconds -isnot [int] -and $bridge.clientRequestElapsedSeconds -isnot [long]) -or
    [double]::IsNaN([double]$bridge.clientRequestElapsedSeconds) -or [double]::IsInfinity([double]$bridge.clientRequestElapsedSeconds) -or
    $bridge.clientRequestElapsedSeconds -lt 0 -or $bridge.clientRequestElapsedSeconds -gt 120){throw 'Exact bounded dual-clock observation required'}
 # Read native originals by a validated request UUID. The client digest remains
 # a client binding; it is not mislabeled as a raw native JSON hash.
 $records=@()
 foreach($area in @('outbox','started')){
  $path=Join-Path (Join-Path $script:Root $area) ($bridge.requestId+'.json')
  AssertDeadline;IsolatedNoReparse $path
  $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
  try{
   if($stream.Length -lt 2 -or $stream.Length -gt 4194304){throw 'Bounded native clock record required'}
   $reader=New-Object IO.StreamReader($stream,[Text.Encoding]::UTF8)
   try{$records+=($reader.ReadToEnd()|ConvertFrom-Json)}finally{$reader.Dispose()}
  }finally{$stream.Dispose()}
 }
 $native=$records[0];$started=$records[1]
 if($started.id -cne $bridge.requestId -or $started.action -cne 'inspectIsolatedRelaunch' -or
    $native.id -cne $bridge.requestId -or $native.ok -isnot [bool] -or !$native.ok -or
    $native.operationId -cne $spec.operationId -or $native.attemptId -cne $spec.attemptId -or $native.profileRoot -cne $spec.profileRoot -or
    $native.complete -isnot [bool] -or !$native.complete -or $native.editorAbsent -isnot [bool] -or !$native.editorAbsent -or
    $native.ancestorsVerified -isnot [bool] -or !$native.ancestorsVerified -or
    $native.observedAtUtc -cne $bridge.nativeObservedAtUtc -or $native.observedAtUtc -cne $spec.profileObservedAtUtc){throw 'Original native inventory clock binding changed'}
 RelaunchSameFiles $native.files $spec.profileFiles
 if((@($native.directories|Sort-Object)-join "`n") -cne (@($spec.profileDirectories|Sort-Object)-join "`n")){throw 'Native clock inventory directories changed'}
 $observed=[DateTimeOffset]::Parse($native.observedAtUtc).UtcDateTime
 $received=[DateTimeOffset]::Parse($bridge.clientReceivedAtUtc).UtcDateTime
 $absence=[DateTimeOffset]::Parse($spec.observedAbsent.observedAtUtc).UtcDateTime
 $clientAge=($received-$absence).TotalSeconds
 $nativeAge=([DateTime]::UtcNow-$observed).TotalSeconds
 if($clientAge -lt 0 -or $clientAge+$bridge.clientRequestElapsedSeconds -gt 120 -or $nativeAge -lt 0){throw 'Dual-clock absence observation stale/future'}
 if($null -eq $currentOwner){
  if($nativeAge -gt 120 -or $clientAge+$bridge.clientRequestElapsedSeconds+$nativeAge -gt 120){throw 'Prelaunch dual-clock absence observation stale'}
 }elseif($observed -gt [DateTimeOffset]::Parse($currentOwner.startedUtc).UtcDateTime){throw 'Native absence observation must precede current process'}
 if([DateTimeOffset]::Parse($started.atUtc).UtcDateTime -gt $observed -or $observed -lt [DateTimeOffset]::Parse($spec.previousProcess.startedUtc).UtcDateTime){throw 'Native observation/process order invalid'}
 return @{nativeObserved=$observed;clientReceived=$received}
}
function RelaunchObservedAbsent($spec,$session,$previous,$currentOwner=$null){
 if($session.state -ceq 'closed'){throw 'Observed absence requires unchanged interrupted session'}
 $receipt=$spec.observedAbsent;$attachment=$receipt.priorAttachment;$owner=$attachment.owner
 $clock=RelaunchClockObservation $spec $currentOwner
 if($receipt.schemaVersion -ne 1 -or $receipt.state -cne 'observed_absent' -or $receipt.terminationKind -cne 'observed_absent' -or
    $receipt.nativeCrashVerified -isnot [bool] -or $receipt.nativeCrashVerified -or $receipt.cleanCloseVerified -isnot [bool] -or $receipt.cleanCloseVerified -or
    $receipt.forcedTermination -isnot [bool] -or $receipt.editorAbsentObserved -isnot [bool] -or !$receipt.editorAbsentObserved -or
    $receipt.operationId -cne $spec.operationId -or $receipt.manifestSHA256 -cne $spec.manifestSHA256 -or $null -ne $receipt.wer -or
    $receipt.previousProcess.pid -ne $previous.pid -or $receipt.previousProcess.startedUtc -cne $previous.startedUtc -or
    $receipt.previousProcess.executable -cne $spec.executable -or $receipt.previousProcess.executableSHA256 -cne $spec.executableSHA256){throw 'Exact observed absence receipt required'}
 if($receipt.forcedTermination){
  $force=$receipt.forceTerminationReceipt
  $keys=@($force.PSObject.Properties.Name | Sort-Object)
  if(($keys -join ',') -cne 'executable,exited,forced,observedAtUtc,pid,startUtc' -or
     ($force.pid -isnot [int] -and $force.pid -isnot [long]) -or $force.pid -ne $previous.pid -or
     $force.forced -isnot [bool] -or !$force.forced -or $force.exited -isnot [bool] -or !$force.exited -or
     $receipt.cause -cne 'authorized_termination' -or $receipt.forceTerminationSHA256 -isnot [string] -or $receipt.forceTerminationSHA256 -cnotmatch '^[0-9a-f]{64}$' -or
     ([string]$force.startUtc).Replace('+00:00','Z') -cne ([string]$previous.startedUtc).Replace('+00:00','Z') -or
     ([regex]::Replace(([string]$force.executable).Replace('\','/'),'/+','/')) -ine $spec.executable){throw 'Exact authorized force-termination receipt required'}
  $forcedAt=[DateTimeOffset]::Parse($force.observedAtUtc).UtcDateTime
  if($forcedAt -lt [DateTimeOffset]::Parse($previous.startedUtc).UtcDateTime -or $forcedAt -gt $(if($null -ne $clock){$clock.nativeObserved}else{[DateTimeOffset]::Parse($receipt.observedAtUtc).UtcDateTime})){throw 'Force termination outside process/absence observation'}
 }elseif($receipt.cause -cne 'unverified' -or $null -ne $receipt.forceTerminationReceipt -or $null -ne $receipt.forceTerminationSHA256){throw 'Unforced absence cannot claim authorized termination'}
 foreach($hash in @($spec.observedAbsentSHA256,$receipt.previousSessionSHA256,$receipt.attachmentSHA256,$attachment.profileReceiptSHA256,$attachment.initialProofSHA256)){
  if($hash -isnot [string] -or $hash -cnotmatch '^[0-9a-f]{64}$'){throw 'Pinned absence/session/attachment provenance required'}
 }
 if($attachment.schemaVersion -ne 2 -or $attachment.manifestSHA256 -cne $spec.manifestSHA256 -or
    $attachment.proofSHA256 -cne $session.isolatedProofSHA256 -or $attachment.relaunchSpecSHA256 -cne $session.isolatedRelaunchSpecSHA256 -or
    $attachment.initialProofSHA256 -cne $spec.initialProofSHA256 -or $attachment.saveTrialAuthorized -isnot [bool] -or $attachment.saveTrialAuthorized -or
    $attachment.requireProtectionHeld -isnot [bool] -or !$attachment.requireProtectionHeld -or
    $session.isolatedSaveTrialAuthorized -isnot [bool] -or $session.isolatedSaveTrialAuthorized -or $session.isolatedRequireProtectionHeld -isnot [bool] -or !$session.isolatedRequireProtectionHeld -or
    $owner.operationId -cne $spec.operationId -or $owner.manifestSHA256 -cne $spec.manifestSHA256 -or $owner.relaunchAttemptId -cne $session.isolatedRelaunchAttemptId -or
    $owner.pid -ne $previous.pid -or $owner.startedUtc -cne $previous.startedUtc -or $owner.executable -cne $spec.executable -or $owner.executableSHA256 -cne $spec.executableSHA256){throw 'Exact prior copied-process attachment required'}
 $observed=[DateTimeOffset]::Parse($receipt.observedAtUtc).UtcDateTime
 $attached=[DateTimeOffset]::Parse($attachment.createdUtc).UtcDateTime
 if($null -ne $clock){
  # Attachment and absence are original client UTC; process identities and
  # native observation remain native UTC. Never compare the two clocks.
  if($attached -gt $observed -or $observed -gt $clock.clientReceived){throw 'Client absence/attachment time invalid'}
 }elseif($attached -lt [DateTimeOffset]::Parse($previous.startedUtc).UtcDateTime -or $attached -gt $observed -or $observed -gt [DateTime]::UtcNow){throw 'Observed absence/attachment time invalid'}
 AssertDeadline
 $processes=@(Get-Process editor -ErrorAction SilentlyContinue)
 if($null -eq $currentOwner){
  if($null -eq $clock -and ([DateTime]::UtcNow-$observed).TotalSeconds -gt 120){throw 'Prelaunch absence observation stale'}
  if($processes.Count){throw 'Any editor presence blocks observed-absence retry'}
 }else{
  $ownedPid=InputInteger $currentOwner.pid 1 2147483647 'current absence-recovery pid'
  if($processes.Count -ne 1 -or $processes[0].Id -ne $ownedPid -or
     $processes[0].StartTime.ToUniversalTime().ToString('o') -cne $currentOwner.startedUtc -or
     $processes[0].MainModule.FileName.Replace('\','/') -ine $spec.executable){throw 'Exact current absence-recovery process required'}
 }
}
function RelaunchSpec($job,$currentOwner=$null){
 $base='C:/WitcherMod/verification/desktop-runner-v1'
 foreach($name in @('operationId','attemptId')){if($job.$name -isnot [string] -or $job.$name -cnotmatch '^[0-9a-f]{32}$'){throw 'Exact distinct copy/attempt UUID required'}}
 if($job.specSHA256 -isnot [string] -or $job.specSHA256 -cnotmatch '^[0-9a-f]{64}$' -or $job.exclusiveDesktop -isnot [bool] -or !$job.exclusiveDesktop -or $null -eq $script:inputNotAfter){throw 'Explicit pinned relaunch/exclusive/cutoff required'}
 $root=$base+'/isolation-operations/'+$job.operationId+'/relaunch/'+$job.attemptId
 $spec=RelaunchJSON ($root+'/spec.json') $job.specSHA256
 $runtime=$base+'/runtime/'+$job.operationId
 $documents=[Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments).Replace('\','/').TrimEnd('/')
 $profile=$documents+'/TheTraveler-Verification-'+$job.operationId
 if($spec.schemaVersion -ne 1 -or $spec.operationId -cne $job.operationId -or $spec.attemptId -cne $job.attemptId -or $spec.notAfterUtc -cne $job.notAfterUtc -or
    $spec.exclusiveDesktop -isnot [bool] -or !$spec.exclusiveDesktop -or $spec.runtimeRoot -cne $runtime -or $spec.executable -cne ($runtime+'/bin/x64_RedKit/editor.exe') -or
    $spec.documentsRoot -cne $documents -or $spec.profileRoot -cne $profile -or $spec.saveRoot -cne ($profile+'/gamesaves') -or
    $spec.settingsEvidencePolicy -cne 'initial_native_paths_plus_exact_current_title_and_profile_ancestry' -or $spec.saveTrialAuthorized -isnot [bool] -or $spec.saveTrialAuthorized){throw 'Exact copied runtime/profile relaunch scope required'}
 $proof=$spec.initialProof
 if($proof.schemaVersion -ne 1 -or $proof.manifestSHA256 -cne $spec.manifestSHA256 -or $proof.nativePathsVerified -isnot [bool] -or !$proof.nativePathsVerified -or $proof.settingsPathsVerified -isnot [bool] -or !$proof.settingsPathsVerified -or
    $proof.personalIntegrityVerified -isnot [bool] -or !$proof.personalIntegrityVerified -or $proof.welcomeOnly -isnot [bool] -or !$proof.welcomeOnly -or
    $proof.process.executable -cne $spec.executable -or $proof.process.executableSHA256 -cne $spec.executableSHA256){throw 'Previously proven exact Welcome profile required'}
 $previous=$spec.previousProcess
 $crashed=($spec.priorTermination -ceq 'native_crash');$absent=($spec.priorTermination -ceq 'observed_absent')
 if($crashed -or $absent){$session=$spec.previousSession;if($session.state -ceq 'closed'){throw 'Interrupted branch requires unchanged non-closed session'};if($null -ne $spec.normalClose -or $null -ne $spec.closedSession){throw 'Interrupted termination cannot claim normal close'}}
 else{$session=$spec.closedSession;if($null -ne $spec.priorTermination -and $spec.priorTermination -cne 'normal_close'){throw 'Unknown previous termination kind'};if($session.state -cne 'closed'){throw 'Normal close requires closed previous session'}}
 if($absent -and ($null -ne $spec.nativeCrash -or $null -ne $spec.nativeCrashSHA256)){throw 'Observed absence cannot claim native crash'}
 if(!$absent -and ($null -ne $spec.observedAbsent -or $null -ne $spec.observedAbsentSHA256)){throw 'Unexpected observed-absence evidence'}
 if($session.project -cne ($base+'/project/traveler_automation/traveler_automation.w3edit') -or $session.pid -ne $previous.pid -or $session.startedUtc -cne $previous.startedUtc -or
    $session.isolatedOperationId -cne $spec.operationId -or $session.isolatedManifestSHA256 -cne $spec.manifestSHA256 -or $session.isolatedSaveRoot -cne $spec.saveRoot -or
    $session.isolatedExecutable -cne $spec.executable -or $session.isolatedExecutableSHA256 -cne $spec.executableSHA256){throw 'Exact previous copied session required'}
 if($crashed){RelaunchNativeCrash $spec $session $previous $currentOwner}
 elseif($absent){RelaunchObservedAbsent $spec $session $previous $currentOwner}
 elseif($spec.normalClose.state -cne 'closed' -or $spec.normalClose.cleanCloseVerified -isnot [bool] -or !$spec.normalClose.cleanCloseVerified -or
    $spec.normalClose.operationId -cne $spec.operationId -or $spec.normalClose.manifestSHA256 -cne $spec.manifestSHA256 -or
    $spec.normalClose.previousProcess.pid -ne $previous.pid -or $spec.normalClose.previousProcess.startedUtc -cne $previous.startedUtc -or
    $spec.normalClose.previousProcess.executable -cne $spec.executable -or $spec.normalClose.previousProcess.executableSHA256 -cne $spec.executableSHA256 -or
    $spec.normalClose.editorAbsentObserved -isnot [bool] -or !$spec.normalClose.editorAbsentObserved -or
    $spec.normalClose.forcedTermination -isnot [bool] -or $spec.normalClose.forcedTermination){throw 'Exact normally closed prior copied session required'}
 return $spec
}
function WaitRelaunchModuleIdentity($launchedProcess,$expectedExecutable){
 # Retain exactly the Process returned by the one Start-Process call. Holding
 # its native handle prevents PID reuse from being mistaken for this launch.
 $ownedHandle=$launchedProcess.Handle
 $ownedPid=$launchedProcess.Id
 $ownedStarted=$launchedProcess.StartTime.ToUniversalTime().ToString('o')
 $moduleWatch=[Diagnostics.Stopwatch]::StartNew()
 try{
  while($true){
   AssertDeadline
   if($moduleWatch.ElapsedMilliseconds -ge 3000){throw 'Copied editor module readiness timed out; reconcile without replay'}
   $launchedProcess.Refresh()
   if($launchedProcess.HasExited -or $launchedProcess.Id -ne $ownedPid -or $launchedProcess.StartTime.ToUniversalTime().ToString('o') -cne $ownedStarted){throw 'Copied editor exited/identity changed; reconcile without replay'}
   $moduleFile=$null
   # Only module availability is retried; process identity errors fail closed.
   try{$module=$launchedProcess.MainModule;if($null -ne $module){$moduleFile=$module.FileName}}catch{$moduleFile=$null}
   if(![string]::IsNullOrWhiteSpace($moduleFile)){
    if($moduleFile.Replace('\','/') -ine $expectedExecutable){throw 'Copied editor executable identity changed; reconcile without replay'}
    $launchedProcess.Refresh()
    if($launchedProcess.HasExited -or $launchedProcess.Id -ne $ownedPid -or $launchedProcess.StartTime.ToUniversalTime().ToString('o') -cne $ownedStarted){throw 'Copied editor exited/identity changed; reconcile without replay'}
    AssertDeadline
    if($moduleWatch.ElapsedMilliseconds -ge 3000){throw 'Copied editor module readiness timed out; reconcile without replay'}
    return @{pid=$ownedPid;startedUtc=$ownedStarted}
   }
   Start-Sleep -Milliseconds 50
  }
 }finally{$moduleWatch.Stop()}
}
function LaunchIsolatedAgain($job,$result){
 $spec=RelaunchSpec $job
 $operation='C:/WitcherMod/verification/desktop-runner-v1/isolation-operations/'+$job.operationId+'/relaunch/'+$job.attemptId
 $reservation=$operation+'/launch.started.json';IsolatedNoReparse $reservation
 if([IO.File]::Exists($reservation)){throw 'Relaunch already attempted; recover same job, never replay'}
 if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Any editor presence blocks cold relaunch'}
 RelaunchCritical $spec;RelaunchConfig $spec;RelaunchProbe $spec;RelaunchProfile $spec
 AssertDeadline
 $reservationStream=[IO.File]::Open($reservation,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try{$bytes=[Text.Encoding]::UTF8.GetBytes((@{phase='relaunch_reserved';operationId=$job.operationId;attemptId=$job.attemptId;requestId=$job.id;specSHA256=$job.specSHA256;atUtc=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json -Compress));$reservationStream.Write($bytes,0,$bytes.Length);$reservationStream.Flush($true)}finally{$reservationStream.Dispose()}
 $result.launchReservationCreated=$true;$result.launchReservation=$reservation
 # Recheck after the durable reservation, before the only process launch.
 AssertDeadline
 if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor appeared before relaunch'}
 RelaunchCritical $spec;RelaunchConfig $spec;RelaunchProbe $spec;RelaunchProfile $spec
 AssertDeadline
 if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor appeared at relaunch boundary'}
 $result.launchAttempted=$true;$result.launchOutcomeUnknown=$true
 $process=Start-Process -FilePath $spec.executable -ArgumentList '-forceshadercacheusage -useGpuByVendorId=1' -WorkingDirectory (Split-Path $spec.executable) -PassThru
 $launchIdentity=WaitRelaunchModuleIdentity $process $spec.executable
 $result.launchedPid=$launchIdentity.pid;$result.startedUtc=$launchIdentity.startedUtc;$result.executable=$spec.executable;$result.operationId=$spec.operationId;$result.attemptId=$spec.attemptId
 $result.relaunchSpecSHA256=$job.specSHA256;$result.launchOutcomeUnknown=$false;$result.profileInventoryVerified=$true;$result.criticalRuntimeVerified=$true;$result.configInventoryVerified=$true;$result.projectProbeVerified=$true
 $result.welcomeOnly=$true;$result.nativePathsVerified=$false;$result.freshNativeSettingsReadVerified=$false;$result.wholeRuntimeUnchangedVerified=$false;$result.gameplayAuthorized=$false;$result.saveTrialAuthorized=$false
}
function InspectIsolatedRelaunch($job,$result){
 if($job.attemptId -isnot [string] -or $job.attemptId -cnotmatch '^[0-9a-f]{32}$'){throw 'Exact inventory relaunch attempt required'}
 $base='C:/WitcherMod/verification/desktop-runner-v1'
 if($job.operationId -isnot [string] -or $job.operationId -cnotmatch '^[0-9a-f]{32}$' -or $null -eq $script:inputNotAfter){throw 'Bounded exact isolated profile inspection required'}
 $documents=[Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments).Replace('\','/').TrimEnd('/')
 $profile=$documents+'/TheTraveler-Verification-'+$job.operationId
 if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Prelaunch profile observation requires no editor'}
 $tree=RelaunchTree $profile
 AssertDeadline
 if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor appeared during prelaunch inspection'}
 $result.operationId=$job.operationId;$result.attemptId=$job.attemptId;$result.profileRoot=$profile;$result.files=@($tree.files);$result.directories=@($tree.directories);$result.complete=$true;$result.ancestorsVerified=$true;$result.editorAbsent=$true;$result.observedAtUtc=[DateTime]::UtcNow.ToString('o')
}

function AssertRelaunchWelcome($spec,$job){
 $pidValue=InputInteger $job.pid 1 2147483647 'owned relaunched pid'
 $processes=@(Get-Process editor -ErrorAction SilentlyContinue)
 if($processes.Count -ne 1 -or $processes[0].Id -ne $pidValue -or $processes[0].StartTime.ToUniversalTime().ToString('o') -cne $job.startedUtc -or $processes[0].MainModule.FileName.Replace('\','/') -ine $spec.executable){throw 'Exact current copied process required'}
 $rows=@(WindowRows|Where-Object {$_.pid -eq $pidValue -and $_.startedUtc -ceq $job.startedUtc -and $_.title -ceq 'Welcome' -and $_.enabled -and !$_.minimized})
 if($rows.Count -ne 1){throw 'Fresh current Welcome required'}
 AssertDeadline
}
function InspectIsolatedRelaunchCurrent($job,$result){
 $spec=RelaunchSpec $job $job;AssertRelaunchWelcome $spec $job
 RelaunchCritical $spec;RelaunchConfig $spec;RelaunchProbe $spec
 $tree=RelaunchTree $spec.profileRoot
 AssertRelaunchWelcome $spec $job
 $result.operationId=$spec.operationId;$result.attemptId=$spec.attemptId;$result.relaunchSpecSHA256=$job.specSHA256;$result.profileRoot=$spec.profileRoot;$result.files=@($tree.files);$result.directories=@($tree.directories)
 $result.process=@{pid=$job.pid;startedUtc=$job.startedUtc;executable=$spec.executable;executableSHA256=$spec.executableSHA256}
 $result.complete=$true;$result.ancestorsVerified=$true;$result.criticalRuntimeVerified=$true;$result.configInventoryVerified=$true;$result.projectProbeVerified=$true;$result.observedAtUtc=[DateTime]::UtcNow.ToString('o')
 $result.freshNativeSettingsReadVerified=$false;$result.wholeRuntimeUnchangedVerified=$false;$result.gameplayAuthorized=$false;$result.saveTrialAuthorized=$false
}

function Menus($m,$depth=0){if(!$m -or $depth -gt 5){return};for($i=0;$i -lt [TravelerDesktop]::GetMenuItemCount($m);$i++){$b=New-Object Text.StringBuilder 256;[TravelerDesktop]::GetMenuString($m,$i,$b,256,1024)|Out-Null;$sub=[TravelerDesktop]::GetSubMenu($m,$i);[pscustomobject]@{name=$b.ToString();command=[TravelerDesktop]::GetMenuItemID($m,$i);children=@(Menus $sub ($depth+1))}}}
function CommandExists($items,$id){foreach($i in $items){if($i.command -eq $id){return $true};if(CommandExists $i.children $id){return $true}};return $false}
$health=Join-Path $Root 'health.json';if(Test-Path $health){Remove-Item $health};WriteJson $health @{pid=$PID;session=[Diagnostics.Process]::GetCurrentProcess().SessionId;startedUtc=[DateTime]::UtcNow.ToString('o');version=1}
try {
 while(!(Test-Path (Join-Path $Root 'stop.request'))){
  $files=@(Get-ChildItem (Join-Path $Root 'inbox') -Filter '*.json'|Sort-Object LastWriteTimeUtc)
  if(!$files.Count){Start-Sleep -Milliseconds 15;continue}
  foreach($f in $files){
   $id=$f.BaseName;if($id -notmatch '^[a-f0-9]{32}$'){continue};$out=Join-Path $Root ('outbox\'+$id+'.json');if(Test-Path $out){Remove-Item $f.FullName;continue}
   $timer=[Diagnostics.Stopwatch]::StartNew();$result=@{id=$id;ok=$false;elapsedMs=0;workerPid=$PID};$script:focusDiagnostics=$null
   try {
    $job=Get-Content $f.FullName -Raw -Encoding UTF8|ConvertFrom-Json;if($job.id -ne $id){throw 'Request ID mismatch'}
    $started=Join-Path $Root ('started\'+$id+'.json');if(Test-Path $started){throw 'Prior attempt interrupted; reconcile state before retry'};WriteJson $started @{id=$id;action=$job.action;atUtc=[DateTime]::UtcNow.ToString('o')}
    if($job.action -notin @('ping','status','windows','capture','menus','inspect') -and ([DateTime]::UtcNow-$f.LastWriteTimeUtc).TotalSeconds -gt 5){throw 'Queued input expired; inspect current state before new request'}
    $script:inputNotAfter=$null
    if($job.action -notin @('ping','status','windows','capture','winappCapture','menus','inspect','focused','keymap') -and $null -ne $job.PSObject.Properties['notAfterUtc']){
     if($job.notAfterUtc -isnot [string] -or $job.notAfterUtc -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'notAfterUtc must be an explicit UTC timestamp'}
     $script:inputNotAfter=[DateTimeOffset]::Parse($job.notAfterUtc,[Globalization.CultureInfo]::InvariantCulture)
     AssertDeadline
    }
    switch([string]$job.action){
     'releaseModifiers' {$h=Target $job;FocusInput $job $h;AssertForeground $h;foreach($k in @(16,160,161,17,162,163,18,164,165)){[TravelerDesktop]::Key($k,$true);[TravelerDesktop]::VirtualKey($k,$true);Start-Sleep -Milliseconds 10};$result.inputDispatched=$true}
     'consoleMessage' {$h=Target $job;FocusInput $job $h;$c=[IntPtr][long]$job.childHwnd;if(!$job.childHwnd -or ![TravelerDesktop]::IsChild($h,$c)){throw 'Child required'};AssertForeground $h;[TravelerDesktop]::PostMessage($c,256,[IntPtr]192,[IntPtr]2686977)|Out-Null;Start-Sleep -Milliseconds 100;[TravelerDesktop]::PostMessage($c,257,[IntPtr]192,[IntPtr]3223912449)|Out-Null;$result.inputDispatched=$true}
     'keymap' {$result.scan=[TravelerDesktop]::MapVirtualKey(192,0)}
     'ping' {$result.session=[Diagnostics.Process]::GetCurrentProcess().SessionId}
     'status' {$snapshot=ReadStatusRowsBounded;$result.windows=@($snapshot.windows);$result.editorProcesses=@($snapshot.editorProcesses);$result.foreground=$snapshot.foreground;$result.session=$snapshot.session}
     'windows' {$result.windows=@(WindowRows);$fg=[TravelerDesktop]::GetForegroundWindow();$result.foreground=$fg.ToInt64();$result.foregroundTitle=[TravelerDesktop]::Title($fg);$result.foregroundPid=[TravelerDesktop]::Owner($fg)}
     'focus' {$h=Target $job;if($null -ne $job.PSObject.Properties['expectedForeground'] -and [TravelerDesktop]::GetForegroundWindow().ToInt64() -ne [long]$job.expectedForeground){throw 'Foreground changed before owned-window transition'};FocusTarget $h ([bool]$job.requireForeground);$result.foreground=[TravelerDesktop]::GetForegroundWindow().ToInt64()}
     'testWindowLayout' {
      # Resize only the foreground verification editor, on its current monitor.
      # OS window geometry avoids game-captured mouse events on the title bar.
      $h=Target $job;AssertDeadline;AssertForeground $h
      if(![TravelerDesktop]::Title($h).StartsWith('traveler_automation - The Witcher 3 REDkit')){throw 'Verification project main window required'}
      $before=New-Object TravelerDesktop+RECT
      if(![TravelerDesktop]::GetWindowRect($h,[ref]$before)){throw 'Window geometry unavailable'}
      if(!$job.expectedRect -or $job.expectedRect.Count -ne 4 -or ($job.expectedRect -join ',') -cne (@($before.Left,$before.Top,$before.Right,$before.Bottom) -join ',')){throw 'Window geometry changed before layout'}
      $area=[Windows.Forms.Screen]::FromHandle($h).WorkingArea
      $width=[Math]::Min(1600,$area.Width-40);$height=[Math]::Min(1000,$area.Height-80)
      if($width -lt 1000 -or $height -lt 700){throw 'Current monitor is too small for test layout'}
      $left=$area.Left+20;$top=$area.Top+40
      $result.beforeRect=@($before.Left,$before.Top,$before.Right,$before.Bottom)
      $result.requestedRect=@($left,$top,($left+$width),($top+$height))
      AssertDeadline;AssertForeground $h
      if(![TravelerDesktop]::ShowWindowAsync($h,9)){throw 'Restore request rejected'}
      Start-Sleep -Milliseconds 150
      $h=Target $job;AssertDeadline;AssertForeground $h
      if(![TravelerDesktop]::SetWindowPos($h,[IntPtr]::Zero,$left,$top,$width,$height,0x14)){throw 'Window layout request failed; reconcile geometry'}
      Start-Sleep -Milliseconds 150
      $h=Target $job;AssertDeadline;AssertForeground $h
      $actual=New-Object TravelerDesktop+RECT
      if(![TravelerDesktop]::GetWindowRect($h,[ref]$actual)){throw 'Window layout readback unavailable'}
      $result.actualRect=@($actual.Left,$actual.Top,$actual.Right,$actual.Bottom)
      $result.layoutVerified=(($result.actualRect -join ',') -ceq ($result.requestedRect -join ','))
      if(!$result.layoutVerified){throw 'Window layout readback mismatch; no automatic retry'}
     }
     'capture' {
      $h=Target $job;$r=New-Object TravelerDesktop+RECT;[TravelerDesktop]::GetWindowRect($h,[ref]$r)|Out-Null
      $s=[Windows.Forms.SystemInformation]::VirtualScreen;$l=[Math]::Max($r.Left,$s.Left);$t=[Math]::Max($r.Top,$s.Top);$w=[Math]::Min($r.Right,$s.Right)-$l;$height=[Math]::Min($r.Bottom,$s.Bottom)-$t
      if($w -le 0 -or $height -le 0){throw 'Window outside visible desktop'}
      $bmp=New-Object Drawing.Bitmap($w,$height);$g=[Drawing.Graphics]::FromImage($bmp)
      try{$g.CopyFromScreen($l,$t,0,0,$bmp.Size);$name=$id+'.png';$bmp.Save((Join-Path $Root ('captures\'+$name)),[Drawing.Imaging.ImageFormat]::Png);$result.filename=$name;$result.rect=@($l,$t,$w,$height);$result.foreground=[TravelerDesktop]::GetForegroundWindow().ToInt64();$result.captureMode='visible-screen-region';$result.targetPixelsVerified=$false}finally{$g.Dispose();$bmp.Dispose()}
     }
     'childfocus' {$h=Target $job;FocusTarget $h ([bool]$job.requireForeground);$child=[IntPtr][long]$job.childHwnd;if(![TravelerDesktop]::IsWindow($child) -or [TravelerDesktop]::Owner($child) -ne $job.pid){throw 'Invalid child'};[TravelerDesktop]::ChildFocus($child);$result.focused=[TravelerDesktop]::Focused($h)}
     'focused' {$h=Target $job;$result.focused=[TravelerDesktop]::Focused($h)}
     'gamefocus' {
      $h=Target $job;FocusTarget $h ([bool]$job.requireForeground);$el=[Windows.Automation.AutomationElement]::FromHandle($h);$cond=New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::NameProperty,'EditorViewport');$all=$el.FindAll([Windows.Automation.TreeScope]::Descendants,$cond);if($all.Count -ne 1){throw 'Viewport absent or ambiguous'};$b=$all[0].Current.BoundingRectangle;$x=[int]($b.X+$b.Width/2);$y=[int]($b.Y+$b.Height/2);$pt=New-Object TravelerDesktop+POINT;$pt.X=$x;$pt.Y=$y;if([TravelerDesktop]::Owner([TravelerDesktop]::WindowFromPoint($pt)) -ne $job.pid){throw 'Viewport covered'};[TravelerDesktop]::SetCursorPos($x,$y)|Out-Null;AssertForeground $h;try{[TravelerDesktop]::Mouse(8,0);Start-Sleep -Milliseconds 60}finally{[TravelerDesktop]::Mouse(16,0)};$result.inputDispatched=$true
     }
     'winappConsole' {$h=Target $job;FocusTarget $h ([bool]$job.requireForeground);$pi=New-Object Diagnostics.ProcessStartInfo;$pi.FileName=Join-Path $Root 'tools\winapp-0.7.1\winapp.exe';$pi.Arguments='ui send-keys vk=0xC0 -w '+$h.ToInt64()+' --via post-message --json';$pi.UseShellExecute=$false;$pi.CreateNoWindow=$true;$pi.RedirectStandardOutput=$true;$pi.RedirectStandardError=$true;$p=[Diagnostics.Process]::Start($pi);try{if(!$p.WaitForExit(8000)){$p.Kill();throw 'Owned input tool timed out'};$result.toolOutput=$p.StandardOutput.ReadToEnd();$result.toolError=$p.StandardError.ReadToEnd();$result.toolExit=$p.ExitCode;if($p.ExitCode -ne 0){throw 'Winapp input failed'}}finally{$p.Dispose()}}
     'winappCapture' {
      $h=Target $job;$name=$id+'.png';$png=Join-Path $Root ('captures\'+$name);$pi=New-Object Diagnostics.ProcessStartInfo;$pi.FileName=Join-Path $Root 'tools\winapp-0.7.1\winapp.exe';$pi.Arguments='ui screenshot -w '+$h.ToInt64()+' --output "'+$png+'" --json';$pi.UseShellExecute=$false;$pi.CreateNoWindow=$true;$pi.RedirectStandardOutput=$true;$pi.RedirectStandardError=$true;$proc=[Diagnostics.Process]::Start($pi);try{if(!$proc.WaitForExit(8000)){$proc.Kill();throw 'Owned winapp capture timed out'};$result.toolOutput=$proc.StandardOutput.ReadToEnd();$result.toolError=$proc.StandardError.ReadToEnd();$result.toolExit=$proc.ExitCode;if($proc.ExitCode -ne 0 -or !(Test-Path $png)){throw 'winapp capture failed'};$result.filename=$name;$result.captureMode='winapp-wgc'}finally{$proc.Dispose()}
     }
     'key' {
      $h=Target $job;FocusInput $job $h;$keys=@{M=77;P=80;N=78;F=70;C=67;ENTER=13;ESC=27;UP=38;DOWN=40;LEFT=37;RIGHT=39;F10=121;F6=117;TAB=9;CONSOLE=192;TILDE=192;SPACE=32;BACKSPACE=8;F1=112;X=88;Y=89;PAGEUP=33;PAGEDOWN=34;COMMA=188;PERIOD=190}
      $key=([string]$job.key).ToUpperInvariant();if(!$keys.ContainsKey($key)){throw 'Unsupported key'};$held=if($job.holdMs){[int]$job.holdMs}else{60};if($held -lt 20 -or $held -gt 500){throw 'holdMs outside20..500'}
      AssertForeground $h;if($job.prime){try{[TravelerDesktop]::Key(160,$false);Start-Sleep -Milliseconds 80}finally{[TravelerDesktop]::Key(160,$true)};Start-Sleep -Milliseconds 80};try{if($key -eq 'TILDE'){[TravelerDesktop]::Key(16,$false)};if($job.scanCode){[TravelerDesktop]::ScanKey($keys[$key],$false)}elseif($key -eq 'CONSOLE'){[TravelerDesktop]::VirtualKey(192,$false)}else{[TravelerDesktop]::Key($keys[$key],$false)};HoldForeground $h $held}finally{if($job.scanCode){[TravelerDesktop]::ScanKey($keys[$key],$true)}elseif($key -eq 'CONSOLE'){[TravelerDesktop]::VirtualKey(192,$true)}else{[TravelerDesktop]::Key($keys[$key],$true)};if($key -eq 'TILDE'){[TravelerDesktop]::Key(16,$true)}};$result.inputDispatched=$true
     }
     'wheel' {
      $progress=New-Object TravelerInputProgress;$complete=$false
      try{$port=GuardedInputPort $job;$x=InputInteger $job.x 0 32767 'x';$y=InputInteger $job.y 0 32767 'y';$notches=InputInteger $job.notches -12 12 'notches';$interval=40
       if($null -ne $job.PSObject.Properties['intervalMs']){$interval=InputInteger $job.intervalMs 20 100 'intervalMs'}
       $port.Point($x,$y);[TravelerInputExecutor]::Wheel($port,$progress,$x,$y,$notches,$interval);$complete=$true
      }finally{GuardedProgress $progress $result $complete}
     }
     'drag' {
      $progress=New-Object TravelerInputProgress;$complete=$false
      try{$port=GuardedInputPort $job;$x=InputInteger $job.x 0 32767 'x';$y=InputInteger $job.y 0 32767 'y';$endX=InputInteger $job.endX 0 32767 'endX';$endY=InputInteger $job.endY 0 32767 'endY';$duration=InputInteger $job.durationMs 100 2000 'durationMs';$steps=InputInteger $job.steps 2 32 'steps'
       $port.Point($x,$y);$port.Point($endX,$endY);[TravelerInputExecutor]::Drag($port,$progress,$x,$y,$endX,$endY,$duration,$steps);$complete=$true
      }finally{GuardedProgress $progress $result $complete}
     }
     'dragRelative' {
      $progress=New-Object TravelerInputProgress;$complete=$false
      try{$port=GuardedInputPort $job;$dx=InputInteger $job.dx -256 256 'dx';$dy=InputInteger $job.dy -256 256 'dy';$duration=InputInteger $job.durationMs 100 2000 'durationMs';$steps=InputInteger $job.steps 2 32 'steps'
       $result.relativePacketUnits='OS-relative-motion';$result.requestedDelta=@($dx,$dy);[TravelerInputExecutor]::DragRelative($port,$progress,$dx,$dy,$duration,$steps);$complete=$true
      }finally{GuardedProgress $progress $result $complete}
     }
     'moveRelative' {
      $progress=New-Object TravelerInputProgress;$complete=$false
      try{$port=GuardedInputPort $job;$dx=InputInteger $job.dx -256 256 'dx';$dy=InputInteger $job.dy -256 256 'dy';$duration=InputInteger $job.durationMs 100 2000 'durationMs';$steps=InputInteger $job.steps 2 32 'steps'
       $result.relativePacketUnits='OS-relative-motion';$result.requestedDelta=@($dx,$dy);$result.requireButtonsUp=$true;$result.buttonDownInjected=$false;$result.nativeCursorVerified=$false;[TravelerInputExecutor]::MoveRelative($port,$progress,$dx,$dy,$duration,$steps);$complete=$true
      }finally{GuardedProgress $progress $result $complete}
     }
     'keySequence' {
      $progress=New-Object TravelerInputProgress;$complete=$false
      try{$port=GuardedInputPort $job;if($job.keys -isnot [Array] -or $job.keys.Count -lt 1 -or $job.keys.Count -gt 16){throw 'Bounded keys array required'}
       $names=New-Object 'Collections.Generic.List[string]';$holds=New-Object 'Collections.Generic.List[int]';$gaps=New-Object 'Collections.Generic.List[int]'
       foreach($item in $job.keys){if($item.key -isnot [string] -or $null -ne $item.PSObject.Properties['text']){throw 'Only allowlisted key entries required'};$names.Add($item.key.ToUpperInvariant());$holds.Add((InputInteger $item.holdMs 20 500 'holdMs'));$gaps.Add((InputInteger $item.gapMs 0 500 'gapMs'))}
       [TravelerInputExecutor]::KeySequence($port,$progress,$names.ToArray(),$holds.ToArray(),$gaps.ToArray());$complete=$true
      }finally{GuardedProgress $progress $result $complete}
     }
     'typekeys' {
      # Validate the complete key plan before any focus or keyboard side effect.
      $result.inputAttempted=$false;$result.inputDispatched=$false
      try{$codes=@(ConsoleKeyPlan $job.text)}catch{$result.inputValidationRejected=$true;throw}
      $h=Target $job;FocusInput $job $h
      foreach($code in $codes){AssertForeground $h;$shift=($code -band 0x100) -ne 0;$result.inputAttempted=$true;try{if($shift){[TravelerDesktop]::Key(16,$false)};[TravelerDesktop]::Key(($code -band 255),$false);Start-Sleep -Milliseconds 25}finally{[TravelerDesktop]::Key(($code -band 255),$true);if($shift){[TravelerDesktop]::Key(16,$true)}};Start-Sleep -Milliseconds 10};$result.inputDispatched=$true
     }
     'text' {$h=Target $job;FocusInput $job $h;$text=[string]$job.text;if($text.Length -gt 1024 -or $text.Contains("`n") -or $text.Contains("`r")){throw 'Bounded single line required'};AssertForeground $h;for($i=0;$i -lt $text.Length;$i+=8){AssertForeground $h;[TravelerDesktop]::Text($text.Substring($i,[Math]::Min(8,$text.Length-$i)));Start-Sleep -Milliseconds 10};$result.inputDispatched=$true}
     'hover' {$h=Target $job;FocusTarget $h ([bool]$job.requireForeground);$r=New-Object TravelerDesktop+RECT;[TravelerDesktop]::GetWindowRect($h,[ref]$r)|Out-Null;$x=$r.Left+[int]$job.x;$y=$r.Top+[int]$job.y;if($x -lt $r.Left -or $x -ge $r.Right -or $y -lt $r.Top -or $y -ge $r.Bottom){throw 'Outside target'};$point=New-Object TravelerDesktop+POINT;$point.X=$x;$point.Y=$y;if([TravelerDesktop]::Owner([TravelerDesktop]::WindowFromPoint($point)) -ne $job.pid){throw 'Point covered by another process'};[TravelerDesktop]::SetCursorPos($x,$y)|Out-Null;$result.pointerMoved=$true}
     'click' {$h=Target $job;FocusTarget $h ([bool]$job.requireForeground);$r=New-Object TravelerDesktop+RECT;[TravelerDesktop]::GetWindowRect($h,[ref]$r)|Out-Null;$x=$r.Left+[int]$job.x;$y=$r.Top+[int]$job.y;if($x -lt $r.Left -or $x -ge $r.Right -or $y -lt $r.Top -or $y -ge $r.Bottom){throw 'Outside target'};$point=New-Object TravelerDesktop+POINT;$point.X=$x;$point.Y=$y;if([TravelerDesktop]::Owner([TravelerDesktop]::WindowFromPoint($point)) -ne $job.pid){throw 'Point covered by another process'};[TravelerDesktop]::SetCursorPos($x,$y)|Out-Null;AssertForeground $h;try{[TravelerDesktop]::Mouse(2,0);Start-Sleep -Milliseconds 40}finally{[TravelerDesktop]::Mouse(4,0)};$result.inputDispatched=$true}
     'doubleclick' {$h=Target $job;FocusTarget $h ([bool]$job.requireForeground);$r=New-Object TravelerDesktop+RECT;[TravelerDesktop]::GetWindowRect($h,[ref]$r)|Out-Null;$x=$r.Left+[int]$job.x;$y=$r.Top+[int]$job.y;if($x -lt $r.Left -or $x -ge $r.Right -or $y -lt $r.Top -or $y -ge $r.Bottom){throw 'Outside target'};$point=New-Object TravelerDesktop+POINT;$point.X=$x;$point.Y=$y;if([TravelerDesktop]::Owner([TravelerDesktop]::WindowFromPoint($point)) -ne $job.pid){throw 'Point covered by another process'};[TravelerDesktop]::SetCursorPos($x,$y)|Out-Null;AssertForeground $h;try{[TravelerDesktop]::Mouse(2,0);Start-Sleep -Milliseconds 40}finally{[TravelerDesktop]::Mouse(4,0)};Start-Sleep -Milliseconds 80;AssertForeground $h;try{[TravelerDesktop]::Mouse(2,0);Start-Sleep -Milliseconds 40}finally{[TravelerDesktop]::Mouse(4,0)};$result.inputDispatched=$true}
     'menus' {$h=Target $job;$result.menus=@(Menus ([TravelerDesktop]::GetMenu($h)))}
     'menu' {$h=Target $job;$items=@(Menus ([TravelerDesktop]::GetMenu($h)));if(!(CommandExists $items ([uint32]$job.command))){throw 'Command not in current menu'};FocusTarget $h ([bool]$job.requireForeground);if(![TravelerDesktop]::PostMessage($h,273,[IntPtr][long]$job.command,[IntPtr]::Zero)){throw 'Menu dispatch failed'};$result.inputDispatched=$true}
     'inspect' {$h=Target $job;$e=[Windows.Automation.AutomationElement]::FromHandle($h);$nodes=New-Object Collections.Generic.List[object];function Walk($el,$depth){if($depth -gt 5 -or $nodes.Count -ge 250){return};$c=$el.Current;$b=$c.BoundingRectangle;$node=@{name=$c.Name;nativeHandle=$c.NativeWindowHandle;id=$c.AutomationId;type=$c.ControlType.ProgrammaticName;rect=@($b.X,$b.Y,$b.Width,$b.Height);isPassword=$c.IsPassword};if($c.ControlType -eq [Windows.Automation.ControlType]::Edit -and !$c.IsPassword){try{$v=$el.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).Current;$node.value=$v.Value;$node.readOnly=$v.IsReadOnly}catch{}};$nodes.Add($node);$child=[Windows.Automation.TreeWalker]::ControlViewWalker.GetFirstChild($el);while($child -and $nodes.Count -lt 250){Walk $child ($depth+1);$child=[Windows.Automation.TreeWalker]::ControlViewWalker.GetNextSibling($child)}};Walk $e 0;$result.controls=$nodes.ToArray()}
     'setValue' {$h=Target $job;FocusTarget $h ([bool]$job.requireForeground);$child=[IntPtr][long]$job.childHwnd;if(!$job.childHwnd -or ![TravelerDesktop]::IsWindow($child) -or ![TravelerDesktop]::IsChild($h,$child) -or [TravelerDesktop]::Owner($child) -ne $job.pid){throw 'Exact owned child required'};$e=[Windows.Automation.AutomationElement]::FromHandle($child);if($e.Current.ControlType -ne [Windows.Automation.ControlType]::Edit -or $e.Current.IsPassword){throw 'Non-password edit required'};$p=$e.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern);if($p.Current.IsReadOnly){throw 'Edit is readonly'};$value=[string]$job.value;if($value.Length -gt 2048 -or $value.Contains("`n") -or $value.Contains("`r")){throw 'Bounded single line required'};AssertForeground $h;$p.SetValue($value);$result.valueSet=($p.Current.Value -eq $value);if(!$result.valueSet){throw 'Edit value readback mismatch'}}
     'nativeFilename' {$h=Target $job;AssertForeground $h;$title=[string]$job.expectedTitle;$child=[TravelerDesktop]::FilenameEdit($h,[uint32]$job.pid,$title);if($null -ne $job.PSObject.Properties['value']){if($job.value -isnot [string]){throw 'Filename value must be a string'};$result.filenameValue=[TravelerDesktop]::FilenameWrite($h,$child,[uint32]$job.pid,$title,$job.value);$result.filenameValueSet=$true}else{$result.filenameValue=[TravelerDesktop]::FilenameRead($h,$child,[uint32]$job.pid,$title);$result.filenameValueSet=$false};$result.filenameHwnd=$child.ToInt64();$result.filenameClass='Edit';$result.filenameControlId=1148;$result.filenameDialogTitle=$title}
     'invoke' {$h=Target $job;FocusTarget $h ([bool]$job.requireForeground);$e=[Windows.Automation.AutomationElement]::FromHandle($h);$cond=New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::NameProperty,[string]$job.name);$all=$e.FindAll([Windows.Automation.TreeScope]::Descendants,$cond);if($all.Count -ne 1){throw 'Control absent or ambiguous'};$pattern=$all[0].GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern);$pattern.Invoke();$result.inputDispatched=$true}
     'launch' {AssertInstalledLaunchSafe;if(Get-Process editor -ErrorAction SilentlyContinue){throw 'An editor process already exists'};$exe='C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3 REDkit\bin\x64_RedKit\editor.exe';$p=Start-Process -FilePath $exe -ArgumentList '-forceshadercacheusage' -WorkingDirectory (Split-Path $exe) -PassThru;$result.launchedPid=$p.Id}
     'launchIsolated' {LaunchIsolated $job $result}
     'launchIsolatedAgain' {LaunchIsolatedAgain $job $result}
     'inspectIsolatedRelaunch' {InspectIsolatedRelaunch $job $result}
     'inspectIsolatedRelaunchCurrent' {InspectIsolatedRelaunchCurrent $job $result}
     'close' {$h=Target $job;FocusTarget $h ([bool]$job.requireForeground);if(![TravelerDesktop]::PostMessage($h,16,[IntPtr]::Zero,[IntPtr]::Zero)){throw 'Close dispatch failed'};$result.closeRequested=$true}
     default {throw 'Unsupported action'}
    };$result.ok=$true
   }catch{$result.error=$_.Exception.Message}
   if($null -ne $script:focusDiagnostics){$result.focusDiagnostics=$script:focusDiagnostics}
   $result.elapsedMs=$timer.Elapsed.TotalMilliseconds;WriteJson $out $result;Remove-Item $f.FullName
  }
 }
}finally{$mutex.ReleaseMutex();$mutex.Dispose()}

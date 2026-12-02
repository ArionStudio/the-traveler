using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;
public sealed class TravelerOwnedContextResult {
 public uint ProcessId, ThreadId, SuspendPreviousCount, ResumePreviousCount;
 public bool Suspended, ResumeAttempted, ResumeSucceeded, StackReadSucceeded;
 public string Rip, Rsp, Rcx, ContextBase64, StackBase64, Error, ResumeError;
 public int StackBytes, StackReadError;
}
public static class TravelerOwnedThreadContext {
 [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenProcess(uint access, bool inherit, uint id);
 [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenThread(uint access, bool inherit, uint id);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool CloseHandle(IntPtr handle);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetProcessTimes(IntPtr process, out long creation, out long exit, out long kernel, out long user);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern bool QueryFullProcessImageName(IntPtr process, uint flags, StringBuilder image, ref uint size);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool IsWow64Process(IntPtr process, out bool wow64);
 [DllImport("kernel32.dll", SetLastError=true)] static extern uint GetProcessIdOfThread(IntPtr thread);
 [DllImport("kernel32.dll", SetLastError=true)] static extern uint SuspendThread(IntPtr thread);
 [DllImport("kernel32.dll", SetLastError=true)] static extern uint ResumeThread(IntPtr thread);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetThreadContext(IntPtr thread, IntPtr context);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool ReadProcessMemory(IntPtr process, IntPtr address, byte[] buffer, UIntPtr length, out UIntPtr read);
 static void Require(bool ok, string operation) { if(!ok) throw new Win32Exception(Marshal.GetLastWin32Error(), operation); }
 public static TravelerOwnedContextResult Capture(uint processId, uint threadId, long expectedCreationFileTime, string expectedImage) {
  TravelerOwnedContextResult result=new TravelerOwnedContextResult();result.ProcessId=processId;result.ThreadId=threadId;
  IntPtr process=IntPtr.Zero, thread=IntPtr.Zero, allocation=IntPtr.Zero;bool suspended=false;
  try {
   if(IntPtr.Size!=8) throw new InvalidOperationException("64-bit sampler required");
   process=OpenProcess(0x410,false,processId);Require(process!=IntPtr.Zero,"OpenProcess QUERY_INFORMATION|VM_READ");
   long creation,exit,kernel,user;Require(GetProcessTimes(process,out creation,out exit,out kernel,out user),"GetProcessTimes");
   if(creation!=expectedCreationFileTime) throw new InvalidOperationException("Owned process creation time changed");
   StringBuilder image=new StringBuilder(32768);uint imageSize=(uint)image.Capacity;Require(QueryFullProcessImageName(process,0,image,ref imageSize),"QueryFullProcessImageName");
   if(!String.Equals(image.ToString().Replace('/','\\'),expectedImage.Replace('/','\\'),StringComparison.OrdinalIgnoreCase)) throw new InvalidOperationException("Owned process image changed");
   bool wow64;Require(IsWow64Process(process,out wow64),"IsWow64Process");if(wow64) throw new InvalidOperationException("X64 target required");
   thread=OpenThread(0x4A,false,threadId);Require(thread!=IntPtr.Zero,"OpenThread SUSPEND_RESUME|GET_CONTEXT|QUERY_INFORMATION");
   allocation=Marshal.AllocHGlobal(1232+15);IntPtr context=new IntPtr((allocation.ToInt64()+15)&~15L);
   byte[] raw=new byte[1232];Marshal.Copy(raw,0,context,raw.Length);Marshal.WriteInt32(context,0x30,0x100003);
   byte[] stack=new byte[512];
   try {
    if(GetProcessIdOfThread(thread)!=processId) throw new InvalidOperationException("Thread belongs to another process");
    uint previous=SuspendThread(thread);Require(previous!=UInt32.MaxValue,"SuspendThread");suspended=true;result.Suspended=true;result.SuspendPreviousCount=previous;
    Require(GetThreadContext(thread,context),"GetThreadContext X64 CONTROL|INTEGER");
    long rip=Marshal.ReadInt64(context,0xF8),rsp=Marshal.ReadInt64(context,0x98);
    result.Rcx=unchecked((ulong)Marshal.ReadInt64(context,0x80)).ToString("X16");
    result.Rip=unchecked((ulong)rip).ToString("X16");result.Rsp=unchecked((ulong)rsp).ToString("X16");
    Marshal.Copy(context,raw,0,raw.Length);
    UIntPtr read;bool readOk=ReadProcessMemory(process,new IntPtr(rsp),stack,new UIntPtr(512),out read);result.StackReadError=readOk?0:Marshal.GetLastWin32Error();result.StackReadSucceeded=readOk;
    ulong length=read.ToUInt64();if(length>512) throw new InvalidOperationException("Unexpected stack read length");result.StackBytes=(int)length;
   } finally {
    if(suspended) { result.ResumeAttempted=true;uint previous=ResumeThread(thread);int resumeError=previous==UInt32.MaxValue?Marshal.GetLastWin32Error():0;result.ResumePreviousCount=previous;result.ResumeSucceeded=previous!=UInt32.MaxValue;if(!result.ResumeSucceeded)result.ResumeError=new Win32Exception(resumeError).Message; }
   }
   result.ContextBase64=Convert.ToBase64String(raw);result.StackBase64=Convert.ToBase64String(stack,0,result.StackBytes);
  } catch(Exception error) { result.Error=error.Message; }
  finally { if(allocation!=IntPtr.Zero)Marshal.FreeHGlobal(allocation);if(thread!=IntPtr.Zero)CloseHandle(thread);if(process!=IntPtr.Zero)CloseHandle(process); }
  return result;
 }
}

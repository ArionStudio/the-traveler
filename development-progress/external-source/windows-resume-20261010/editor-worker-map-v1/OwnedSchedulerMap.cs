using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
public sealed class TravelerSchedulerWorker {
 public int Index;
 public string ObjectAddress, Name, TargetHandle, RawObjectBase64;
 public uint ThreadId;
}
public sealed class TravelerSchedulerMapResult {
 public uint ProcessId;
 public string ImageBase, ManagerAddress, SchedulerAddress, ArrayAddress, NativeUtc;
 public TravelerSchedulerWorker[] Workers;
 public long ElapsedMilliseconds;
 public int ReadCount, BytesRead;
}
public static class TravelerOwnedSchedulerMap {
 [DllImport("kernel32.dll",SetLastError=true)] static extern IntPtr OpenProcess(uint access,bool inherit,uint id);
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool CloseHandle(IntPtr handle);
 [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool DuplicateHandle(IntPtr sourceProcess,IntPtr sourceHandle,IntPtr targetProcess,out IntPtr targetHandle,uint access,bool inherit,uint options);
 [DllImport("kernel32.dll",SetLastError=true)] static extern uint GetThreadId(IntPtr thread);
 [DllImport("kernel32.dll",SetLastError=true)] static extern uint GetProcessIdOfThread(IntPtr thread);
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool GetProcessTimes(IntPtr process,out long creation,out long exit,out long kernel,out long user);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool QueryFullProcessImageName(IntPtr process,uint flags,StringBuilder image,ref uint size);
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool IsWow64Process(IntPtr process,out bool wow64);
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool ReadProcessMemory(IntPtr process,IntPtr address,byte[] buffer,UIntPtr length,out UIntPtr read);
 static void Require(bool ok,string what){if(!ok)throw new Win32Exception(Marshal.GetLastWin32Error(),what);}
 static void Check(bool ok,string what){if(!ok)throw new InvalidOperationException(what);}
 static void Pointer(ulong p){Check(p>=0x10000 && p<=0x00007FFFFFFEFFFFUL,"Pointer outside bounded user address space");}
 static ulong Add(ulong p,ulong offset){Pointer(p);ulong x=checked(p+offset);Pointer(x);return x;}
 static string Hex(ulong p){return p.ToString("X16");}
 static byte[] Read(IntPtr process,ulong p,int count,Stopwatch clock,TravelerSchedulerMapResult result){
  Check(clock.ElapsedMilliseconds<=10000,"Mapping time budget exceeded");Pointer(p);Add(p,(ulong)count);Check(count>0&&count<=512,"Read size bound");
  result.ReadCount++;result.BytesRead+=count;Check(result.ReadCount<=100&&result.BytesRead<=16384,"Total read bound");
  byte[] b=new byte[count];UIntPtr n;Require(ReadProcessMemory(process,new IntPtr((long)p),b,new UIntPtr((uint)count),out n),"ReadProcessMemory");Check(n.ToUInt64()==(ulong)count,"Partial remote read");return b;
 }
 static ulong Q(IntPtr p,ulong a,Stopwatch c,TravelerSchedulerMapResult r){return BitConverter.ToUInt64(Read(p,a,8,c,r),0);}
 static void Identity(IntPtr p,long expected,string path){
  long creation,exit,kernel,user;Require(GetProcessTimes(p,out creation,out exit,out kernel,out user),"GetProcessTimes");Check(creation==expected&&exit==0,"Exact live process time changed");
  var b=new StringBuilder(32768);uint n=(uint)b.Capacity;Require(QueryFullProcessImageName(p,0,b,ref n),"QueryFullProcessImageName");Check(String.Equals(b.ToString().Replace('/','\\'),path.Replace('/','\\'),StringComparison.OrdinalIgnoreCase),"Exact process image changed");
 }
 public static TravelerSchedulerMapResult Capture(uint processId,long creation,string image,ulong imageBase){
  Check(IntPtr.Size==8,"64-bit sampler required");var clock=Stopwatch.StartNew();var r=new TravelerSchedulerMapResult();r.ProcessId=processId;r.ImageBase=Hex(imageBase);r.NativeUtc=DateTime.UtcNow.ToString("o");IntPtr process=IntPtr.Zero;
  try{
   process=OpenProcess(0x450,false,processId);Require(process!=IntPtr.Zero,"OpenProcess QUERY_INFORMATION|VM_READ|DUP_HANDLE");Identity(process,creation,image);
   bool wow;Require(IsWow64Process(process,out wow),"IsWow64Process");Check(!wow,"64-bit target required");
   // Exact instruction sentinels prevent applying offsets to another mapped build.
   byte[] sentinel=Read(process,Add(imageBase,0x3b76a90),11,clock,r);Check(BitConverter.ToString(sentinel)=="48-8B-41-28-8B-10-3B-51-38-72-F5","Fence instruction mismatch");
   ulong manager=Q(process,Add(imageBase,0xbf3d090),clock,r);ulong scheduler=Q(process,Add(manager,8),clock,r);
   byte[] header=Read(process,Add(scheduler,0xbb8a8),12,clock,r);ulong array=BitConverter.ToUInt64(header,0);uint count=BitConverter.ToUInt32(header,8);Check(count==16,"Expected exact 16-worker scheduler");Pointer(array);
   byte[] entries=Read(process,array,checked((int)count*8),clock,r);r.ManagerAddress=Hex(manager);r.SchedulerAddress=Hex(scheduler);r.ArrayAddress=Hex(array);
   var workers=new List<TravelerSchedulerWorker>();var ids=new HashSet<uint>();var objects=new HashSet<ulong>();
   for(int i=0;i<(int)count;i++){
    ulong obj=BitConverter.ToUInt64(entries,i*8);Check(objects.Add(obj),"Duplicate worker object");byte[] b=Read(process,obj,88,clock,r);
    Check(BitConverter.ToUInt64(b,0)==Add(imageBase,0x6ef3ca8),"Worker vtable mismatch");Check(BitConverter.ToUInt64(b,0x40)==scheduler,"Worker scheduler owner mismatch");Check(BitConverter.ToUInt32(b,0x50)==(uint)i,"Worker index mismatch");
    int end=Array.IndexOf<byte>(b,0,0x20,32);Check(end>=0x20,"Worker name not terminated");for(int k=0x20;k<end;k++)Check(b[k]>=32&&b[k]<=126,"Non-ASCII worker name");
    ulong target=BitConverter.ToUInt64(b,0x18);Check(target!=0&&target<0x7FFFFFFFFFFFFFFFUL,"Invalid target thread handle");IntPtr duplicate=IntPtr.Zero;uint tid;
    try{
     // options=0: do not close source handle or inherit its broader rights.
     Require(DuplicateHandle(process,new IntPtr((long)target),GetCurrentProcess(),out duplicate,0x800,false,0),"DuplicateHandle QUERY_LIMITED_INFORMATION");
     Check(GetProcessIdOfThread(duplicate)==processId,"Target handle is not an owned thread");tid=GetThreadId(duplicate);Check(tid!=0&&ids.Add(tid),"Missing or duplicate thread ID");
    }finally{if(duplicate!=IntPtr.Zero)CloseHandle(duplicate);}
    byte[] verify=Read(process,obj,88,clock,r);Check(BitConverter.ToUInt64(verify,0)==BitConverter.ToUInt64(b,0)&&BitConverter.ToUInt64(verify,0x18)==target&&BitConverter.ToUInt64(verify,0x40)==scheduler&&BitConverter.ToUInt32(verify,0x50)==(uint)i,"Worker identity changed during mapping");
    workers.Add(new TravelerSchedulerWorker{Index=i,ObjectAddress=Hex(obj),Name=Encoding.ASCII.GetString(b,0x20,end-0x20),TargetHandle=Hex(target),ThreadId=tid,RawObjectBase64=Convert.ToBase64String(b)});
   }
   byte[] last=Read(process,Add(scheduler,0xbb8a8),12,clock,r);Check(BitConverter.ToUInt64(last,0)==array&&BitConverter.ToUInt32(last,8)==count,"Scheduler array changed");
   byte[] entriesLast=Read(process,array,checked((int)count*8),clock,r);for(int i=0;i<entries.Length;i++)Check(entries[i]==entriesLast[i],"Worker array changed");
   Check(Q(process,Add(imageBase,0xbf3d090),clock,r)==manager&&Q(process,Add(manager,8),clock,r)==scheduler,"Scheduler owner changed");Identity(process,creation,image);r.Workers=workers.ToArray();r.ElapsedMilliseconds=clock.ElapsedMilliseconds;return r;
  }finally{if(process!=IntPtr.Zero)CloseHandle(process);}
 }
}

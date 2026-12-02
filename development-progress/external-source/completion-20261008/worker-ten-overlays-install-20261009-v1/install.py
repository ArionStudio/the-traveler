#!/usr/bin/env python3
"""Install/update the owned interactive worker without touching REDkit's process.
Run from Linux with existing verified OpenSSH keys. No network listener is created.
"""
import argparse,base64,hashlib,json,pathlib,subprocess
ROOT='C:/WitcherMod/verification/desktop-runner-v1'
TASK='TravelerPersistentDesktopV1'
def task_settings_code():
 return f"""$existing=Get-ScheduledTask -TaskName '{TASK}' -ErrorAction SilentlyContinue;
if(!$existing){{
 $a=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoLogo -NoProfile -STA -WindowStyle Hidden -File C:\\WitcherMod\\verification\\desktop-runner-v1\\worker.ps1';
 $p=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited;
 $s=New-ScheduledTaskSettingsSet -Priority 4 -ExecutionTimeLimit (New-TimeSpan -Hours 8) -MultipleInstances IgnoreNew;
 Register-ScheduledTask -TaskName '{TASK}' -Action $a -Principal $p -Settings $s|Out-Null
}}else{{
 $s=$existing.Settings;$s.Priority=4;
 Set-ScheduledTask -TaskName '{TASK}' -Settings $s|Out-Null
}};
$verified=Get-ScheduledTask -TaskName '{TASK}';
if(!$verified -or [int]$verified.Settings.Priority -ne 4){{throw 'Worker task priority readback mismatch'}};
"""
def ps(target,code):
 c=base64.b64encode(("$ErrorActionPreference='Stop';"+code).encode('utf-16le')).decode()
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10',target,'powershell.exe -NoLogo -NoProfile -NonInteractive -EncodedCommand '+c],capture_output=True,text=True,timeout=30,check=True)
 return p.stdout.strip()
def install(target):
 source=pathlib.Path(__file__).with_name('worker.ps1');sha=hashlib.sha256(source.read_bytes()).hexdigest()
 ps(target,f"$null=New-Item -ItemType Directory -Force -Path '{ROOT}';if(Get-ScheduledTask -TaskName '{TASK}' -ErrorAction SilentlyContinue){{[IO.File]::WriteAllText('{ROOT}/stop.request','update');$limit=[DateTime]::UtcNow.AddSeconds(8);while((Get-ScheduledTask -TaskName '{TASK}').State -eq 'Running' -and [DateTime]::UtcNow -lt $limit){{Start-Sleep -Milliseconds 100}};if((Get-ScheduledTask -TaskName '{TASK}').State -eq 'Running'){{throw 'Worker busy; reconcile before update'}}}}")
 subprocess.run(['scp','-o','BatchMode=yes',str(source),target+':'+ROOT+'/worker.ps1'],check=True,capture_output=True,timeout=30)
 result=ps(target,f"if((Get-FileHash '{ROOT}/worker.ps1').Hash.ToLowerInvariant() -ne '{sha}'){{throw 'Worker hash mismatch'}};"+task_settings_code()+f"if(Test-Path '{ROOT}/stop.request'){{Remove-Item '{ROOT}/stop.request'}};Start-ScheduledTask -TaskName '{TASK}';@{{task='{TASK}';sourceSHA256='{sha}';taskPriority=[int]$verified.Settings.Priority;priorityVerified=$true;editorControlled=$false}}|ConvertTo-Json -Compress")
 receipt=json.loads(result)
 if receipt.get('task')!=TASK or type(receipt.get('taskPriority')) is not int or receipt['taskPriority']!=4 or receipt.get('priorityVerified') is not True:
  raise RuntimeError('Worker task priority receipt mismatch')
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--target',default='user@windows-pc');a=p.parse_args();print(install(a.target))

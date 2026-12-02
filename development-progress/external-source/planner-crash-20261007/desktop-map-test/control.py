import sys,pathlib,json,subprocess,time,uuid
sys.path.insert(0,'/tmp/witcher-audit');from remote import ps,read
LOCAL=pathlib.Path('/tmp/witcher-audit/desktop-map-test')
REMOTE='C:/WitcherMod/verification/desktop-map-test-20261007/'
TASK='TravelerDesktopMapTest-20261007'
def upload(local,remote):
 r=subprocess.run(['scp','-o','BatchMode=yes','-o','ConnectTimeout=10',str(local),'user@windows-pc:'+remote],capture_output=True,text=True,timeout=30)
 if r.returncode:raise RuntimeError(r.stderr[:1000])
def setup():
 print(ps("$p='"+REMOTE+"';New-Item -ItemType Directory -Path $p -Force|Out-Null; 'Desktop helper directory ready'"))
 upload(LOCAL/'worker.ps1',REMOTE+'worker.ps1')
 s="$ErrorActionPreference='Stop';$name='"+TASK+"';if(Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue){throw 'Task already exists; inspect first'};$a=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoLogo -NoProfile -STA -WindowStyle Hidden -File C:\\WitcherMod\\verification\\desktop-map-test-20261007\\worker.ps1';$p=New-ScheduledTaskPrincipal -UserId 'WINDOWS-PC\\user' -LogonType Interactive -RunLevel Limited;$s=New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 2);Register-ScheduledTask -TaskName $name -Action $a -Principal $p -Settings $s|Select-Object TaskName,State|ConvertTo-Json -Compress"
 print(ps(s))
def run(action,**kwargs):
 ident=action+'-'+uuid.uuid4().hex[:8];job={'id':ident,'action':action,**kwargs};(LOCAL/'job.json').write_text(json.dumps(job));upload(LOCAL/'job.json',REMOTE+'job.json')
 state=ps("(Get-ScheduledTask -TaskName '"+TASK+"').State.ToString()")
 if state=='Running':raise RuntimeError('Previous desktop action still running')
 ps("Start-ScheduledTask -TaskName '"+TASK+"'; 'started'")
 for i in range(25):
  time.sleep(1)
  v=ps("Test-Path -LiteralPath '"+REMOTE+ident+".json'")
  if v=='True':
   j=json.loads(read(REMOTE+ident+'.json'));(LOCAL/(ident+'.json')).write_text(json.dumps(j,indent=2))
   if j.get('Screenshot'):
    x=subprocess.run(['scp','-o','BatchMode=yes','user@windows-pc:'+REMOTE+ident+'.png',str(LOCAL/(ident+'.png'))],capture_output=True,text=True,timeout=30)
    if x.returncode:raise RuntimeError(x.stderr[:500])
   brief={k:v for k,v in j.items() if k!='Controls'};brief['ControlNames']=[c['Name'] for c in j.get('Controls',[]) if 'redgame' in (c.get('Name') or '')];print(json.dumps(brief));print('LOCAL_IMAGE',str(LOCAL/(ident+'.png')));return j
 raise RuntimeError('Desktop action did not finish within bounded wait')
if __name__=='__main__':
 if sys.argv[1]=='setup':setup()
 else:run(sys.argv[1],**json.loads(sys.argv[2] if len(sys.argv)>2 else '{}'))

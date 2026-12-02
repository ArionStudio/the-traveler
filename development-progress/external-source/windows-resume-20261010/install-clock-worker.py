"""Root-only, explicit CAS installation of the reviewed clock worker."""
import argparse, hashlib, json, sys, time
from pathlib import Path
sys.path.insert(0, '/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
sys.path.insert(0, '/tmp/witcher-audit')
from client import DesktopRunner
from remote import ps

ap=argparse.ArgumentParser()
ap.add_argument('--source',required=True)
ap.add_argument('--sha256',required=True)
ap.add_argument('--evidence',required=True)
ap.add_argument('--before-sha256',required=True)
a=ap.parse_args()
expected=a.before_sha256
if len(expected)!=64 or any(c not in '0123456789abcdef' for c in expected):raise ValueError('Invalid before hash')
source=Path(a.source).read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
if sha(source)!=a.sha256:raise ValueError('Reviewed source hash mismatch')
out=Path(a.evidence);out.mkdir(exist_ok=False)
root='C:/WitcherMod/verification/desktop-runner-v1'
def record(name,v):
    (out/name).write_text(json.dumps(v,indent=2))
def native(script):return json.loads(ps("$ErrorActionPreference='Stop';$root='"+root+"';"+script))
with DesktopRunner('windows-pc',username='user').connect() as r:
    s=r.request('status');record('status-before.json',s)
    if not s.get('ok') or s.get('editorProcesses')!=[]:raise ValueError('Require fresh zero-editor status')
    with r.sftp.open(root+'/worker.ps1','rb') as f:old=f.read()
    (out/'worker-before.ps1').write_bytes(old)
    if sha(old)!=expected:raise ValueError('Installed worker differs')
    pre=native("$t=Get-ScheduledTask -TaskName 'TravelerPersistentDesktopV1';if($t.State -ne 'Running' -or $t.Principal.UserId -ne 'user' -or $t.Principal.LogonType -ne 'Interactive' -or $t.Principal.RunLevel -ne 'Limited'){throw 'Unexpected task'};if(@($t.Actions).Count -ne 1 -or $t.Actions[0].Execute -ne 'powershell.exe' -or $t.Actions[0].Arguments -ne '-NoLogo -NoProfile -STA -WindowStyle Hidden -File C:\\WitcherMod\\verification\\desktop-runner-v1\\worker.ps1'){throw 'Unexpected action'};if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor appeared'};if(@(Get-ChildItem -LiteralPath ($root+'/inbox') -Filter '*.json').Count){throw 'Pending request'};[pscustomobject]@{state=$t.State.ToString();priority=$t.Settings.Priority}|ConvertTo-Json -Compress")
    record('task-before.json',pre)
    staged=root+'/worker-clock-'+a.sha256[:16]+'-'+out.name+'.ps1'
    with r.sftp.open(staged,'wx') as f:f.write(source)
    parsed=native("$e=$null;$t=$null;[System.Management.Automation.Language.Parser]::ParseFile('"+staged+"',[ref]$t,[ref]$e)|Out-Null;if(@($e).Count){throw ($e|Out-String)};[pscustomobject]@{parseVerified=$true}|ConvertTo-Json -Compress")
    record('parse.json',parsed)
    before_stop=native("if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor appeared'};if(@(Get-ChildItem -LiteralPath ($root+'/inbox') -File | Where-Object {$_.Extension -in @('.json','.tmp')}).Count){throw 'Pending request'};[pscustomobject]@{clear=$true}|ConvertTo-Json -Compress")
    record('before-stop.json',before_stop)
    with r.sftp.open(root+'/stop.request','wx') as f:f.write(b'root reviewed clock worker replacement')
    end=time.monotonic()+25
    while True:
        state=native("$t=Get-ScheduledTask -TaskName 'TravelerPersistentDesktopV1';[pscustomobject]@{state=$t.State.ToString();priorAlive=[bool](Get-Process -Id "+str(s['workerPid'])+" -ErrorAction SilentlyContinue)}|ConvertTo-Json -Compress")
        if state['state']=='Ready' and not state['priorAlive']:break
        if time.monotonic()>=end:raise TimeoutError('Worker did not stop; no replacement performed')
        time.sleep(.2)
    record('stopped.json',state)
    result=native("if(@(Get-ChildItem -LiteralPath ($root+'/inbox') -File | Where-Object {$_.Extension -in @('.json','.tmp')}).Count){throw 'Pending request'};if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'Editor appeared'};if((Get-FileHash -LiteralPath ($root+'/worker.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '"+expected+"'){throw 'CAS worker changed'};if((Get-FileHash -LiteralPath '"+staged+"' -Algorithm SHA256).Hash.ToLowerInvariant() -ne '"+a.sha256+"'){throw 'Staging changed'};Copy-Item -LiteralPath ($root+'/worker.ps1') -Destination ($root+'/worker-before-clock-"+a.sha256[:16]+".ps1');if((Get-FileHash -LiteralPath ($root+'/worker-before-clock-"+a.sha256[:16]+".ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '"+expected+"'){throw 'Backup mismatch'};Copy-Item -LiteralPath '"+staged+"' -Destination ($root+'/worker.ps1') -Force;if((Get-FileHash -LiteralPath ($root+'/worker.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne '"+a.sha256+"'){throw 'Installed hash mismatch'};if(@(Get-ChildItem -LiteralPath ($root+'/inbox') -File | Where-Object {$_.Extension -in @('.json','.tmp')}).Count){throw 'Pending request before start'};Remove-Item -LiteralPath ($root+'/stop.request');Start-ScheduledTask -TaskName 'TravelerPersistentDesktopV1';[pscustomobject]@{installed=$true;sha256='"+a.sha256+"'}|ConvertTo-Json -Compress")
    record('installed.json',result)
    status=r.request('status',timeout=40);record('status-after.json',status)
    if not status.get('ok') or status.get('editorProcesses')!=[] or status.get('workerPid')==s['workerPid']:raise ValueError('New worker health unconfirmed')
    print(json.dumps({'complete':True,'workerPid':status['workerPid'],'sha256':a.sha256,'evidence':str(out)}))

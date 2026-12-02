from pathlib import Path
import sys,json,hashlib,subprocess,datetime
sys.path.insert(0,'/tmp/witcher-audit')
from remote import ps,read
ROOT=Path('/mnt/data/user/agent-state/the-traveler/completion-20261011')
S=ROOT/'native69-next-window20-v1';O=ROOT/'compile69-next-window20-v1'
p=json.loads((S/'preparation.json').read_text());remote=p['windowsRoot']
assert datetime.datetime.now(datetime.timezone.utc)<datetime.datetime.fromisoformat('2026-10-11T02:45:00+00:00')
assert ps('@(Get-Process -Name editor,wcc_lite -ErrorAction SilentlyContinue).Count')=='0'
assert ps("(Get-FileHash -LiteralPath '"+p['wccPath']+"' -Algorithm SHA256).Hash.ToLower()") == p['wccSHA256']
expected=json.loads(Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/native67-v2/expected-protected-before.json').read_text())
installed=json.loads(Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/package67-install-v1/receipt.json').read_text())
for f in installed['files']:
 if f['destination'] in expected: expected[f['destination']]=f['installedSHA256']
def check_protected():
 rows=','.join("'"+x+"'" for x in expected)
 actual=json.loads(ps("$h=@{};foreach($p in @("+rows+")){$h[$p]=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower()};$h|ConvertTo-Json -Compress"))
 assert actual==expected
 return actual
before=check_protected()
O.mkdir(exist_ok=False);(O/'protected-before.json').write_text(json.dumps(before,indent=2))
ps("if(Test-Path -LiteralPath '"+remote+"'){throw 'Operation already exists'};$null=New-Item -ItemType Directory -Path '"+remote+"/source' -Force")
for name in ('compile.ps1','run-tool.ps1','native-staged-source-hashes.json','source'):
 subprocess.run(['scp','-q','-r',str(S/name),'user@windows-pc:'+remote+'/'],check=True)
(O/'invocation.json').write_bytes((S/'invocation.json').read_bytes())
result=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','user@windows-pc',json.loads((S/'invocation.json').read_text())['command']],capture_output=True,text=True,timeout=220)
(O/'stdout.txt').write_text(result.stdout);(O/'stderr.txt').write_text(result.stderr);(O/'exit.json').write_text(json.dumps({'exitCode':result.returncode}))
subprocess.run(['scp','-q','-r','user@windows-pc:'+remote+'/logs',str(O)+'/'],check=True)
subprocess.run(['scp','-q','-r','user@windows-pc:'+remote+'/outputs',str(O)+'/'],check=True)
(O/'protected-after.json').write_text(json.dumps(check_protected(),indent=2))
print(json.dumps({'exitCode':result.returncode,'evidence':str(O),'stdoutTail':result.stdout[-2000:],'stderr':result.stderr[-1000:]}))

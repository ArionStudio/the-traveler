from pathlib import Path
import sys,json,re,hashlib
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
from client import DesktopRunner
p=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/import66-deterministic/ingamemenu')
plan=json.loads((p/'native-import-plan.json').read_text());log=(p/(plan['operation']+'-stdout.txt')).read_text();receipt=json.loads((p/(plan['operation']+'-receipt.json')).read_text())
assert receipt['Status']=='timeout-owned-process-stopped'
gfx=re.search("Saving stripped SWF file as '([^']+)'",log)[1].replace('\\','/');lst=re.search("Saving list of generated files as '([^']+)'",log)[1].replace('\\','/')
assert gfx.startswith('C:/WitcherMod/verification/g0-isolated/tool-temp/gfximport{') and lst.startswith('C:/WitcherMod/verification/g0-isolated/tool-temp/gfximport{')
out=p/'forensic-output';out.mkdir(exist_ok=False);r=DesktopRunner('windows-pc',username='user').connect();rows=[]
try:
 for remote in (plan['output'],gfx,lst):
  stat=r.sftp.stat(remote);assert 0<stat.st_size<134217728
  dest=out/remote.split('/')[-1];r.sftp.get(remote,str(dest));after=r.sftp.stat(remote);assert(stat.st_size,stat.st_mtime)==(after.st_size,after.st_mtime)
  rows.append({'remote':remote,'local':str(dest),'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
 (out/'receipt.json').write_text(json.dumps({'diagnosticOnly':True,'officialImportSucceeded':False,'rows':rows},indent=2));print(json.dumps(rows),flush=True)
finally:r.close()

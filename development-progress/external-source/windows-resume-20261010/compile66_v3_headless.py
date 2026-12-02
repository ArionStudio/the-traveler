from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
import client
root=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/native66-v3')
report=json.loads((root/'preparation.json').read_text());remote=report['windowsRoot'];pins=json.loads((root/'bundle-sha256.json').read_text())
for name,want in pins.items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==want
out=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/compile66-v3');out.mkdir(exist_ok=False)
r=client.DesktopRunner('windows-pc',username='user').connect()
try:
 r.sftp.mkdir(remote);r.sftp.mkdir(remote+'/source')
 for f in [root/'run-tool.ps1',root/'compile.ps1',root/'native-staged-source-hashes.json',*sorted((root/'source').glob('*.ws'))]:
  name=f.relative_to(root).as_posix();data=f.read_bytes()
  with r.sftp.open(remote+'/'+name,'wx') as target:target.write(data)
  with r.sftp.open(remote+'/'+name,'rb') as target:assert target.read()==data
 (out/'invocation.json').write_text(json.dumps({'command':'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File '+remote+'/compile.ps1','preparation':report,'desktopInput':False},indent=2))
 stdin,stdout,stderr=r.ssh.exec_command('powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File '+remote+'/compile.ps1',timeout=240)
 print('HEADLESS_COMPILE_STARTED',remote,flush=True)
 text=stdout.read().decode('utf-8','replace');err=stderr.read().decode('utf-8','replace');code=stdout.channel.recv_exit_status();stdout.channel.close()
 (out/'stdout.txt').write_text(text);(out/'stderr.txt').write_text(err);(out/'exit.json').write_text(json.dumps({'exitCode':code}))
 for directory in ('logs','outputs/v1'):
  dest=out/directory;dest.mkdir(parents=True,exist_ok=True)
  for stat in r.sftp.listdir_attr(remote+'/'+directory):
   if stat.st_size<=134217728 and not stat.st_mode&0o040000:r.sftp.get(remote+'/'+directory+'/'+stat.filename,str(dest/stat.filename))
 print('HEADLESS_COMPILE_FINISHED',code,text[-3000:],err[-1000:],flush=True)
finally:r.close()

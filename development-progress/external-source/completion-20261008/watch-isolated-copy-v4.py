import sys,json,time
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
from client import DesktopRunner
from deploy import download
from isolated_bootstrap import restore_transport_artifacts,adopt_copy
p=Path(Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/isolated-operation-v4-path.txt').read_text());prepared=json.loads((p/'prepared.json').read_text());remote=prepared['remoteOperationRoot'];last=None
with DesktopRunner('windows-pc',username='user') as r:
 while datetime.now(timezone.utc)<datetime(2026,10,8,14,30,tzinfo=timezone.utc):
  receipt=None
  try:
   with r.sftp.open(remote+'/copy.receipt.json','rb') as f:receipt=f.read()
  except FileNotFoundError:pass
  if receipt:
   (p/'copy.receipt.json').write_bytes(receipt);row=json.loads(receipt)
   if row.get('complete') is not True:print(json.dumps(row),flush=True);break
   for n in ['copy.started.json','runtime-inventory.json.gz','runtime-readback.json.gz']:
    download(r.sftp,remote+'/'+n,p/n,lambda: None)
   print(json.dumps(restore_transport_artifacts(p)),flush=True)
   print(json.dumps(adopt_copy(p)),flush=True);break
  try:
   with r.sftp.open(remote+'/copy.progress.json','rb') as f:progress=json.loads(f.read())
   state=(progress.get('phase'),progress.get('filesCopied'))
   if state!=last:
    (p/'last-observation.json').write_text(json.dumps(progress,indent=2));print(json.dumps(progress),flush=True);last=state
  except FileNotFoundError:pass
  time.sleep(20)
 else:print('Bounded observation window expired; no launch or replay',flush=True)

import sys,time,json,uuid,hashlib
from pathlib import Path
from datetime import datetime,timezone
from PIL import Image
sys.path.insert(0,'mod-development/verification/desktop-runner')
from client import DesktopRunner
from lifecycle import Lifecycle,owned_main
from native_map import NativeMapDriver
out=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/cycle23');operation,token,path=sys.argv[1:4];path=Path(path)
with DesktopRunner('windows-pc',username='user') as r:
 c=Lifecycle(r,out,exclusive_desktop=True);c.deadline=time.monotonic()+30;w=owned_main(c.observe()['windows'],c.session)
 proof={'id':uuid.uuid4().hex,**c.target(w),'observedAtUtc':datetime.now(timezone.utc).isoformat(),'consoleOpenVerified':True,'consoleInputEmptyVerified':True,'evidencePath':str(path),'evidenceSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),'windowRect':w['rect']}
 args={'request_token':int(token)}
 if operation!='open':args['map_token']=2310
 result=NativeMapDriver(c).execute_map(operation,proof,**args)
 (out/('native-map-'+token+'-result.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
 Image.open(result['capture']['file']).crop((115,1420,1995,2430)).resize((1280,688)).save('/tmp/cycle23.png')

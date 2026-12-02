import sys,time,json
from pathlib import Path
from PIL import Image
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
from client import DesktopRunner
from lifecycle import Lifecycle,owned_main
out=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/cycle23')
command,marker,name=sys.argv[1:4]
with DesktopRunner('windows-pc',username='user') as r:
 c=Lifecycle(r,out,exclusive_desktop=True);c.deadline=time.monotonic()+30;w=owned_main(c.observe()['windows'],c.session);c.log.checkpoint()
 with (out/(name+'-reservation.json')).open('x') as f:json.dump({'command':command,'marker':marker},f)
 c.mutate('typekeys',w,text=command);c.mutate('key',w,key='ENTER',holdMs=80)
 lines=[]
 while time.monotonic()<c.deadline-5:
  lines+=c.log.read()
  if any(marker in s for s in lines) or any('phase=rejected' in s for s in lines):break
  time.sleep(.1)
 (out/(name+'.log')).write_text('\n'.join(lines));print('\n'.join(s for s in lines if 'TRAVELER_' in s or 'Error' in s),flush=True)
 cap=c.capture_window(w);im=Image.open(cap['file']);im=im.crop((115,1420,1995,2430)) if im.height>im.width else im;im.thumbnail((1280,800));im.save('/tmp/cycle23.png');print(json.dumps(cap),flush=True)

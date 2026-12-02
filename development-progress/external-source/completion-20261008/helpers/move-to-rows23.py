import sys,time,json
from pathlib import Path
from PIL import Image
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
from client import DesktopRunner
from lifecycle import Lifecycle,owned_main
out=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/cycle23')
with DesktopRunner('windows-pc',username='user') as r:
 c=Lifecycle(r,out,exclusive_desktop=True);c.deadline=time.monotonic()+30;w=owned_main(c.observe()['windows'],c.session)
 c.log.checkpoint()
 
 for i in range(4):
  w=owned_main(c.observe()['windows'],c.session)
  print(json.dumps(c.mutate('moveRelative',w,dx=212,dy=-44,durationMs=500,steps=16,exclusiveDesktop=True,expectedRect=[-10,-10,2170,3790])));time.sleep(.2)
 cap=c.capture_window(w);im=Image.open(cap['file']);im=im.crop((115,1420,1995,2430)) if im.height>im.width else im;im.thumbnail((1280,800));im.save('/tmp/cycle23.png');print(json.dumps(cap),flush=True)
 lines=c.log.read();Path(cap['file']).with_suffix('.log').write_text('\n'.join(lines));print('\n'.join(x for x in lines if 'TRAVELER_' in x),flush=True)

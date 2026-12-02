import sys,json,time,uuid
from pathlib import Path
sys.path.insert(0,'mod-development/verification/desktop-runner')
from client import DesktopRunner
from lifecycle import Lifecycle,owned_main,same_process
from deploy import durable_json
base=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/copied-cycle-v6-interactive-attempt/lifecycle')
s=json.loads((base/'session.json').read_text())
assert s['pid']==21984 and s['startedUtc']=='2026-10-08T14:07:17.5007129Z' and s['state']=='project_open'
with DesktopRunner('windows-pc',username='user') as r:
 life=Lifecycle(r,base,exclusive_desktop=True,not_after='2026-10-08T14:30:00Z');life.session=s;life.deadline=time.monotonic()+60
 status=life.observe();main=owned_main(status['windows'],s)
 assert main and main['enabled'] and len(status['editorProcesses'])==1
 controls=life.inspect(main)
 assert not [c for c in controls if c.get('type')=='ControlType.Window' and c.get('name')!=main['title']]
 durable_json(base/'explicit-close-focus-before.json',status)
 if status['foreground']!=main['hwnd']:
  response=life.request('focus',**life.target(main),expectedForeground=status['foreground'])
  durable_json(base/'explicit-close-focus-result.json',response)
 result=life.close(timeout=45)
 print(json.dumps(result))

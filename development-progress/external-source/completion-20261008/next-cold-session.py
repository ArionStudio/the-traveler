"""Prepared local driver. Call start(cutoff) only after user releases Windows."""
import sys,json,uuid,hashlib
from pathlib import Path
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
from client import DesktopRunner
import isolated_prepare as prepare
import isolated_cold_prepare as cold
import isolated_session as session
from smoke import ConsoleReceiptDriver
from lifecycle import utc_now,utc_text
BASE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
PREVIOUS=BASE/'copied-cycle-v6-interactive-attempt'
COPY=BASE/'isolated-runtime/568ae3db125749a98cd6387147e5eaf9'
def read(path):return json.loads(Path(path).read_text())
def out(value):print(json.dumps(value,ensure_ascii=False),flush=True)
def start(cutoff):
 global r,life,result,directory,health,started
 if globals().get('started'):raise RuntimeError('Attempt already made; reconcile existing receipt, never replay')
 started=True
 m=prepare.adopted_manifest(COPY)
 attempt=uuid.uuid4().hex;directory=BASE/('cold-session-'+attempt)
 r=DesktopRunner('windows-pc',username='user').connect()
 result,life=cold.run_cycle(r,directory,m,read(PREVIOUS/'proof.json'),read(PREVIOUS/'lifecycle/session.json'),read(PREVIOUS/'lifecycle/1791469743897141534-0020-close-complete.json'),BASE/'current-personal-save-snapshot/save-snapshot-before-launch.json',attempt_id=attempt,exclusive=True,cutoff=cutoff)
 health=ConsoleReceiptDriver(life,source_token='test-session-paused-v2')
 out(result)
def capture():
 global last
 last=session.capture(life,timeout=20);out(last);return last
print('LOCAL_DRIVER_READY: no Windows connection or input until start(cutoff)',flush=True)

import sys,json,time,uuid,hashlib
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,"/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner")
from client import DesktopRunner
import isolated_lifecycle as bridge
import isolated_session as session
from smoke import ConsoleReceiptDriver
from lifecycle import owned_main,utc_now,utc_text
from acceptance import Acceptance
from manual_acceptance import ManualAcceptance
base=Path("/mnt/data/user/agent-state/the-traveler/completion-20261008")
copy=base/"isolated-runtime/568ae3db125749a98cd6387147e5eaf9"
cycle=base/"copied-cycle-v6-native-welcome"
def read(path):return json.loads(Path(path).read_text())
m=read(copy/"manifest.json");owner=read(base/"copied-welcome-v6/launched.json");proof=read(cycle/"proof.json");spec=read(cycle/"fixture/fixture-spec.json");receipt=read(cycle/"fixture.receipt.native.json")
r=DesktopRunner("windows-pc",username="user").connect()
life=bridge.load_attached(r,cycle/"lifecycle",m,owner,proof,spec,receipt,exclusive=True,not_after="2026-10-08T14:30:00Z")
health=ConsoleReceiptDriver(life,source_token="test-session-paused-v2")
def out(value):print(json.dumps(value,ensure_ascii=False),flush=True)
def capture():
 global last
 last=session.capture(life,timeout=20);out(last);return last
print("ATTACHED_PERSISTENT_SESSION "+json.dumps(life.session),flush=True)

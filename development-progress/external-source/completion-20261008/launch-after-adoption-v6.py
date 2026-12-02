import sys,json,time
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,"/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner")
from client import DesktopRunner
from isolated_launch import IsolatedWelcome,observe_welcome
import isolated_prepare
base=Path("/mnt/data/user/agent-state/the-traveler/completion-20261008")
copy=base/"isolated-runtime/568ae3db125749a98cd6387147e5eaf9"
launch=base/"copied-welcome-v6"
cycle=base/"copied-cycle-v6"
if launch.exists() or cycle.exists():raise RuntimeError("Existing launch/cycle requires reconciliation; no replay")
while not (copy/"adopted.json").is_file():
 if datetime.now(timezone.utc)>=datetime(2026,10,8,14,15,tzinfo=timezone.utc):raise RuntimeError("Launch queue cutoff reached; no launch")
 receipt=copy/"copy.receipt.json"
 if receipt.is_file() and json.loads(receipt.read_text()).get("complete") is not True:raise RuntimeError("Native copy failed; no launch")
 time.sleep(5)
with DesktopRunner("windows-pc",username="user") as r:
 owner=IsolatedWelcome(r,copy,launch).launch(exclusive=True)
 print(json.dumps({"stage":"copied_editor_launched","owner":owner}),flush=True)
 deadline=time.monotonic()+90
 while True:
  status=r.request("status",timeout=15)
  observed=observe_welcome(owner,status)
  if observed["welcomeObserved"]:break
  if time.monotonic()>=deadline:raise RuntimeError("Owned Welcome not observed; inspect launched process without replay")
  time.sleep(.5)
 print(json.dumps({"stage":"copied_welcome_observed","observation":observed}),flush=True)
isolated_prepare.main(["stage-and-load","--copy-directory",str(copy),"--owner",str(launch/"launched.json"),"--evidence-dir",str(cycle),"--personal-snapshot",str(base/"current-personal-save-snapshot/save-snapshot-before-launch.json"),"--exclusive-desktop","--not-after","2026-10-08T14:30:00Z"])

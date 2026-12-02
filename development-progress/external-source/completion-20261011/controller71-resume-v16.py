"""Explicit interactive controller; root owns all Windows calls. Import does not launch."""
from pathlib import Path
import sys,json,time,uuid,hashlib
CANDIDATE=Path('/mnt/data/user/agent-state/the-traveler/created-save-repeat-history-v16')
RUNNER=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
BASE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
OUT=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010')
ARCHIVE=Path('/mnt/data/user/agent-state/the-traveler/combined66-choice-diagnostics-20261010-v1')
PRIOR=OUT/'cold69-intel-next-window20-9c8127fa335949ff9ab0f508f8623445'
SELECTION=PRIOR/'repeat-selection-v15.json'
sys.path[:0]=[str(CANDIDATE),str(RUNNER),str(BASE/'owned-graphics-seed-candidate')]
import bootstrap_chain
bootstrap_chain.load_private_modules(CANDIDATE)
import client,lifecycle,isolated_relaunch,isolated_cold_prepare as cold,isolated_session,smoke,console_state
from fxaa_hassetup_gate import gate as graphics_gate
read=lambda p:json.loads(Path(p).read_text())
m=read(BASE/'isolated-runtime/568ae3db125749a98cd6387147e5eaf9/manifest.json')
cutoff='2026-10-11T14:00:00Z' # Internal operation deadline; continuing user authorization.
personal_snapshot=BASE/'personal-save-snapshot-after-cloud/save-snapshot-before-launch.json'
r=None;life=None;directory=None

def gate(active):
    result=graphics_gate(active)
    main=lifecycle.owned_main(active.observe()['windows'],active.session)
    if main['rect']!=[20,40,1620,1040]:
        result2=active.mutate('testWindowLayout',main,expectedRect=main['rect']);print('LAYOUT',result2.get('layoutVerified'),result2.get('actualRect'),flush=True)
    return result

def start():
    global r,life,directory
    if r is not None:raise ValueError('Resume already attempted; reconcile existing operation')
    directory=OUT/'cold71-authored-ac5b1c77a8dd406d9a0356745c2dc294'
    if (directory/'loaded-result.json').exists():raise ValueError('Load result already exists')
    session=read(directory/'lifecycle/session.json')
    if session['state']!='project_open':raise ValueError('Only recorded project_open can continue')
    r=client.DesktopRunner('windows-pc',username='user').connect()
    base=lifecycle.Lifecycle(r,directory/'lifecycle',exclusive_desktop=True,log=lifecycle.FreshLog(r,path=m['runtimeRoot']+'/bin/editor.log'),not_after=cutoff)
    if base.session!=session:raise ValueError('Session changed before attachment')
    import created_save_load
    life=created_save_load.adopt_bound(base)
    with (directory/'v16-resume-continuation.json').open('x') as f:
        json.dump({'priorResumeAttempt':str(directory/'lifecycle/isolated-resume-attempt.json'),'session':session,'helper':str(CANDIDATE),'loadNotStartedVerified':session['state']=='project_open','newColdLaunch':False,'workerChanged':False},f,indent=2)
    loaded=life.resume(timeout=600,before_fixture_load=gate)
    with (directory/'loaded-result.json').open('x') as f:json.dump(loaded,f,indent=2)
    print('LOADED',str(directory),flush=True)
    return loaded

def capture():
    life.deadline=time.monotonic()+40
    cap=isolated_session.capture(life,timeout=20);print('FRESH_IMAGE',cap['capture']['file'],flush=True);return cap

def keys(sequence):
    life.deadline=time.monotonic()+45;main=lifecycle.owned_main(life.observe()['windows'],life.session)
    if len(sequence)!=1:raise ValueError('One observed action per call')
    key=sequence[0];life.mutate('key',main,key=key,holdMs=20 if key=='M' else 60)
    return capture()

def proof(cap):
    # Call only after visually inspecting the exact capture as open empty console.
    path=Path(cap['capture']['file'])
    return dict(cap['identity'],id=path.stem,observedAtUtc=lifecycle.utc_text(lifecycle.utc_now()),capturedAtUtc=cap['capturedAtUtc'],consoleOpenVerified=True,consoleInputEmptyVerified=True,evidencePath=str(path),windowRect=cap['windowRect'],evidenceSHA256=cap['captureSHA256'])
print('READY: start() explicitly resumes recorded project_open; no editor launch.',flush=True)

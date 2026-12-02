"""Explicit interactive controller; root owns all Windows calls. Import does not launch."""
from pathlib import Path
import sys,json,time,uuid,hashlib
CANDIDATE=Path('/mnt/data/user/agent-state/the-traveler/created-save-launch-module-v14')
RUNNER=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
BASE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
OUT=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010')
ARCHIVE=Path('/mnt/data/user/agent-state/the-traveler/combined66-choice-diagnostics-20261010-v1')
PRIOR=OUT/'cold66-intel-dda120d6187a44049089c4e3dc9c2815'
sys.path[:0]=[str(CANDIDATE),str(RUNNER),str(BASE/'owned-graphics-seed-candidate')]
import bootstrap_chain
bootstrap_chain.load_private_modules(CANDIDATE)
import client,lifecycle,isolated_relaunch,isolated_cold_prepare as cold,isolated_session,smoke,console_state
from fxaa_hassetup_gate import gate as graphics_gate
read=lambda p:json.loads(Path(p).read_text())
m=read(BASE/'isolated-runtime/568ae3db125749a98cd6387147e5eaf9/manifest.json')
cutoff='2026-10-11T02:49:50Z' # Renewed two-hour user authorization.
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
    if r is not None:raise ValueError('Start already attempted; reconcile existing operation')
    r=client.DesktopRunner('windows-pc',username='user').connect()
    previous=read(PRIOR/'lifecycle/session.json');closed=read(PRIOR/'normal-close.json')
    spec=read(PRIOR/'spec.json');attempt=uuid.uuid4().hex;directory=OUT/('cold67-intel-wait-'+attempt)
    selection=read(PRIOR/'observed-save660101/selection.json')
    print('ATTEMPT',attempt,str(directory),flush=True)
    loaded,life=cold.run_cycle(r,directory,m,spec['initialProof'],previous,closed,personal_snapshot,attempt_id=attempt,exclusive=True,cutoff=cutoff,timeout=600,load_timeout=600,before_fixture_load=gate,created_save=selection)
    (directory/'loaded-result.json').write_text(json.dumps(loaded,indent=2))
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
print('READY: start() is explicit; no editor launched.',flush=True)

def resume_preload():
    global r,life,directory
    if r is not None:raise ValueError('Already connected; reconcile')
    directory=OUT/'cold67-intel-wait-744df9c25c92435b865d1198ec6f3f68'
    if read(directory/'lifecycle/session.json')['state']!='project_open':raise ValueError('Exact pre-load state required')
    r=client.DesktopRunner('windows-pc',username='user').connect()
    life=lifecycle.Lifecycle(r,directory/'lifecycle',exclusive_desktop=True,log=lifecycle.FreshLog(r,path=m['runtimeRoot']+'/bin/editor.log'),not_after=cutoff)
    import created_save_load
    life=created_save_load.adopt_bound(life)
    life._loading_deadlines(600)
    main=lifecycle.owned_main(life.observe()['windows'],life.session)
    main=life._project_transition_focus(main)
    if life.session['state']!='project_open':raise ValueError('No pending load can resume')
    life.record('preload-verifier-repaired',dict(oldLimit=103835,newLimit=105487,workerSHA256='21fd06885009bce9c873a0b181b32b26db689949d0ca7304b7059b426d90b1e9',nativeLoadPreviouslyDispatched=False))
    gate(life)
    loaded=life._load_fixture(main,'preload-verifier-resume-complete')
    (directory/'loaded-result.json').write_text(json.dumps(loaded,indent=2))
    print('LOADED',json.dumps(loaded),flush=True)
    return loaded

"""Explicit interactive controller; root owns all Windows calls. Import does not launch."""
from pathlib import Path
import sys,json,time,uuid,hashlib
CANDIDATE=Path('/mnt/data/user/agent-state/the-traveler/created-save-list-intel-v11')
RUNNER=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
BASE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
OUT=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010')
ARCHIVE=Path('/mnt/data/user/agent-state/the-traveler/combined66-choice-diagnostics-20261010-v1')
PRIOR=OUT/'cold66-4a991310cb77489992a925b5ff4cfa72'
sys.path[:0]=[str(CANDIDATE),str(RUNNER),str(BASE/'owned-graphics-seed-candidate')]
import bootstrap_chain
bootstrap_chain.load_private_modules(CANDIDATE)
import client,lifecycle,isolated_relaunch,isolated_cold_prepare as cold,isolated_session,smoke,console_state
from fxaa_hassetup_gate import gate as graphics_gate
read=lambda p:json.loads(Path(p).read_text())
m=read(BASE/'isolated-runtime/568ae3db125749a98cd6387147e5eaf9/manifest.json')
cutoff='2026-10-10T21:30:00Z' # Operational batch cutoff; user set no new time limit.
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
    previous=read(PRIOR/'lifecycle/session.json');attachment=read(PRIOR/'lifecycle/isolated-relaunch-attachment.json')
    status=r.request('status');absence=isolated_relaunch.absent_evidence(m,previous,status,attachment=attachment,observed_at=lifecycle.utc_text(lifecycle.utc_now()),force_termination=read(OUT/'stalled2448-close/force-receipt.json'))
    spec=read(PRIOR/'spec.json');attempt=uuid.uuid4().hex;directory=OUT/('cold66-intel-'+attempt)
    print('ATTEMPT',attempt,str(directory),flush=True)
    loaded,life=cold.run_cycle(r,directory,m,spec['initialProof'],previous,None,personal_snapshot,attempt_id=attempt,exclusive=True,cutoff=cutoff,timeout=600,load_timeout=600,before_fixture_load=gate,created_save=None,absence_evidence=absence)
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

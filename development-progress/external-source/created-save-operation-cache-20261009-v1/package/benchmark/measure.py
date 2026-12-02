import sys,json,time,cProfile,pstats,io
from pathlib import Path
from types import SimpleNamespace
package=Path(sys.argv[1]);label=sys.argv[2]
sys.path[:0]=[str(package),'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner']
from bootstrap_chain import load_private_modules
modules=load_private_modules(package);load=modules['created_save_load']
D=Path('/tmp/witcher-audit/created-save-cache-real-benchmark/session');life=SimpleNamespace(directory=D,session=json.loads((D/'session.json').read_text()))
prof=cProfile.Profile();profiled='wall'not in label;timings=[]
if profiled:prof.enable()
for i in range(1 if label=='before-wall' else 3):
 t=time.perf_counter();target=load.load_target(life);timings.append(time.perf_counter()-t)
s=io.StringIO()
if profiled:
 prof.disable();pstats.Stats(prof,stream=s).sort_stats('cumtime').print_stats(25)
report=dict(profiled=profiled,label=label,package=str(package),seconds=timings,target=target,contextBytes=(D/load.CONTEXT).stat().st_size,nativeCalls=0,scope='pure guarded local load_target refresh=False over exact copied actual cold58 context/session/attachment')
Path('/tmp/witcher-audit/created-save-cache-real-benchmark/'+label+'.json').write_text(json.dumps(report,indent=2)+'\n');Path('/tmp/witcher-audit/created-save-cache-real-benchmark/'+label+'-profile.txt').write_text(s.getvalue());print(json.dumps(report))

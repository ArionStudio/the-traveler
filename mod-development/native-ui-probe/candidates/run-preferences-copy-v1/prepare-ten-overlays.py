#!/usr/bin/env python3
"""Pinned future ten-overlay automation; no shared edits or native operations."""
from pathlib import Path
import argparse,hashlib,json
PINS={'worker.ps1':'2be7da33ebeb022976215135017242adc2b0e70894b3113a2c83d1dbbd012a97','isolated_relaunch.py':'49784f6b5302e297bf3a36b2630964b5704864cd8f516d1253cc684ad9f6cede','isolated_cold_prepare.py':'44220b771d7633cdd38eec20d0a6b4ac33175f65493432cfe1c2f264c755af23'}
PAIR=('bin/config/base/the_traveler_run_copies.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_run_copies.xml')
def once(s,old,new):
 if s.count(old)!=1:raise ValueError('Exact single seam required '+old[:80])
 return s.replace(old,new)
def relaunch(s):
 s=once(s,'ALL_OVERLAYS=BASE_OVERLAYS+BRANCH_PLAN_OVERLAYS','EIGHT_OVERLAYS=BASE_OVERLAYS+BRANCH_PLAN_OVERLAYS\nRUN_COPY_OVERLAYS='+repr(PAIR)+'\nALL_OVERLAYS=EIGHT_OVERLAYS+RUN_COPY_OVERLAYS')
 s=once(s,'overlay_rows=file_rows(overlays,limit=8)','overlay_rows=file_rows(overlays,limit=10)')
 s=once(s,'set(BASE_OVERLAYS),set(ALL_OVERLAYS))','set(BASE_OVERLAYS),set(EIGHT_OVERLAYS),set(ALL_OVERLAYS))')
 return once(s,'or all eight including branch-plan overlays may be declared','eight including branch plans, or ten including run preference captures may be declared')
def worker(s):
 old=" $branchPlans=@('bin/config/base/the_traveler_branch_plans.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_branch_plans.xml')"
 s=once(s,old,old+"\n $runCopies=@('"+PAIR[0]+"','"+PAIR[1]+"')")
 s=once(s,'$rows.Count -notin @(0,2,4,6,8)','$rows.Count -notin @(0,2,4,6,8,10)')
 s=once(s,'$row.path -cnotin @($shared+$library+$presets+$branchPlans)','$row.path -cnotin @($shared+$library+$presets+$branchPlans+$runCopies)')
 s=once(s,'elseif($rows.Count -eq 8){@($shared+$library+$presets+$branchPlans)}else{@()}','elseif($rows.Count -eq 8){@($shared+$library+$presets+$branchPlans)}elseif($rows.Count -eq 10){@($shared+$library+$presets+$branchPlans+$runCopies)}else{@()}')
 return once(s,'complete eight overlay set required','complete eight or ten overlay set required')
def prepare(source,out):
 source=Path(source);out=Path(out)
 if out.exists()or out.is_symlink():raise ValueError('New private output required')
 raw={k:(source/k).read_bytes()for k in PINS}
 for k,v in raw.items():
  if hashlib.sha256(v).hexdigest()!=PINS[k]:raise ValueError('Pinned eight-overlay input required '+k)
 data={'worker.ps1':worker(raw['worker.ps1'].decode()).encode(),'isolated_relaunch.py':relaunch(raw['isolated_relaunch.py'].decode()).encode(),'isolated_cold_prepare.py':raw['isolated_cold_prepare.py']}
 out.mkdir(parents=True)
 for k,v in data.items():(out/k).write_bytes(v)
 r={'schemaVersion':1,'sourcePins':PINS,'candidatePins':{k:hashlib.sha256(v).hexdigest()for k,v in data.items()},'acceptedExactCounts':[0,2,4,6,8,10],'newPair':PAIR,'nativeExecuted':False,'sharedSourceEdited':False,'coldByteIdentical':True};(out/'manifest.json').write_text(json.dumps(r,indent=2)+'\n');return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=Path('/tmp/witcher-audit/branch-plans-eight-overlays-v1'));p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.source,a.out),indent=2))

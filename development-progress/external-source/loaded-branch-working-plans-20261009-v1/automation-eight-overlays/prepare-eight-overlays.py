#!/usr/bin/env python3
"""Prepare a pinned private automation variant; never install or use transport."""
from pathlib import Path
import argparse, hashlib, json
ROOT=Path(__file__).resolve().parents[5]
RUNNER=ROOT/'mod-development/verification/desktop-runner'
PINS={'worker.ps1':'4d3271a759d08b9a3da904be8242d4a3c953827b3241851b35e59e22c14ff68b','isolated_relaunch.py':'403ca807d649c2f137d137fa0719bcba881d8c114cc505c0caf0fc2c5da2c32b','isolated_cold_prepare.py':'44220b771d7633cdd38eec20d0a6b4ac33175f65493432cfe1c2f264c755af23'}
PAIR=('bin/config/base/the_traveler_branch_plans.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_branch_plans.xml')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(source,old,new):
 if source.count(old)!=1:raise ValueError('Exact baseline seam required: '+old[:100])
 return source.replace(old,new)
def relaunch(source):
 source=once(source,'ALL_OVERLAYS=OVERLAYS+LIBRARY_OVERLAYS+PRESET_OVERLAYS',"BASE_OVERLAYS=OVERLAYS+LIBRARY_OVERLAYS+PRESET_OVERLAYS\nBRANCH_PLAN_OVERLAYS=('"+PAIR[0]+"',\n                      '"+PAIR[1]+"')\nALL_OVERLAYS=BASE_OVERLAYS+BRANCH_PLAN_OVERLAYS")
 source=once(source,'overlay_rows=file_rows(overlays,limit=6)','overlay_rows=file_rows(overlays,limit=8)')
 source=once(source,'(set(OVERLAYS),set(OVERLAYS+LIBRARY_OVERLAYS),set(ALL_OVERLAYS))','(set(OVERLAYS),set(OVERLAYS+LIBRARY_OVERLAYS),set(BASE_OVERLAYS),set(ALL_OVERLAYS))')
 return once(source,'Only exact shared pair, shared-plus-library four files, or all six shared/library/preset overlays may be declared','Only exact shared pair, shared/library four, shared/library/preset six, or all eight including branch-plan overlays may be declared')
def worker(source):
 old=" $presets=@('bin/config/base/the_traveler_presets.ini','bin/config/r4game/user_config_matrix/pc/the_traveler_presets.xml')"
 source=once(source,old,old+"\n $branchPlans=@('"+PAIR[0]+"','"+PAIR[1]+"')")
 source=once(source,'$rows.Count -notin @(0,2,4,6)','$rows.Count -notin @(0,2,4,6,8)')
 source=once(source,'Exact shared pair, shared-plus-library or all six overlay set required','Exact shared pair, shared-library four, shared-library-preset six or complete eight overlay set required')
 source=once(source,'$row.path -cnotin @($shared+$library+$presets)','$row.path -cnotin @($shared+$library+$presets+$branchPlans)')
 source=once(source,'elseif($rows.Count -eq 6){@($shared+$library+$presets)}else{@()}','elseif($rows.Count -eq 6){@($shared+$library+$presets)}elseif($rows.Count -eq 8){@($shared+$library+$presets+$branchPlans)}else{@()}')
 return once(source,'Complete shared/library base required before complete preset pair','Complete shared/library/preset base required before complete branch-plan pair')
def prepare(source,output):
 source,output=Path(source),Path(output)
 if output.exists():raise ValueError('New output required')
 raw={name:(source/name).read_bytes()for name in PINS}
 for name,h in PINS.items():
  if sha(raw[name])!=h:raise ValueError('Baseline source pin mismatch: '+name)
 generated={'worker.ps1':worker(raw['worker.ps1'].decode()).encode(),'isolated_relaunch.py':relaunch(raw['isolated_relaunch.py'].decode()).encode(),'isolated_cold_prepare.py':raw['isolated_cold_prepare.py']}
 output.mkdir(parents=True)
 for name,data in generated.items():(output/name).write_bytes(data)
 receipt=dict(schemaVersion=1,scope='private eight-overlay automation variant',sourcePins=PINS,candidatePins={n:sha(v)for n,v in generated.items()},newPair=list(PAIR),exactAcceptedCounts=[0,2,4,6,8],coldCoordinatorByteIdentical=True,nativePSExecuted=False,installed=False,WindowsOperationsPerformed=False)
 (output/'manifest.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=RUNNER);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.source,a.output),indent=2))

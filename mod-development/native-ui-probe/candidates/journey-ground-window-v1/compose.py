#!/usr/bin/env python3
"""Add the companion to a caller-chosen assembled MapMenu, writing only new /tmp output."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
s=importlib.util.spec_from_file_location('window_journey_composer',ROOT/'compose-journey-planner.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
def compose(base):
 if 'private var jwModel:' in base:raise ValueError('Already composed')
 before=J.R.methods(base)
 required=['dfInit','dfDispose','jpReset','GetTravelerJourneyPlan','GetTravelerRouteCandidateProjection','dfCacheCurrent','ndNonce','wjUsable']
 if not all(x in before for x in required):raise ValueError('Assembled journey/deferrals/next-destination baseline required')
 changed=['dfInit','dfDispose','jpReset'];result=base
 for name,call in [('dfInit','jwInit();'),('dfDispose','jwDispose();'),('jpReset','jwReset();')]:
  old=before[name];start=old.index('{')+1;new=old[:start]+'\n            '+call+old[start:];result=J.R.J.once(result,old,new)
 anchor='\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;'
 result=J.R.J.once(result,anchor,(HERE/'PlannerJourneyGroundWindow.as.inc').read_text()+'\n'+anchor)
 after=J.R.methods(result)
 for name,method in before.items():
  if name not in changed and after[name]!=method:raise ValueError('Unexpected change '+name)
 return result,changed
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();out=a.out_dir.resolve()
 if not out.is_relative_to(Path('/tmp')) or out.exists():raise ValueError('Choose a new /tmp directory')
 text,changed=compose(a.base.read_text(encoding='utf-8-sig'));out.mkdir(parents=True)
 (out/'MapMenu.as').write_text(text)
 for name in ['TravelerJourneyGroundWindow.as','planner_journey_ground_window.ws']:(out/name).write_bytes((HERE/name).read_bytes())
 manifest={'base':str(a.base.resolve()),'baseSha256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'changedMethods':changed,'additionalSupportClass':'TravelerJourneyGroundWindow.as','nativeDependencies':'See README.md: existing lookahead and its entire verified producer chain are required','files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()},'nativeCompileVerified':False,'nativeInstallVerified':False,'runtimeVerified':False,'standaloneInstallable':False}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()

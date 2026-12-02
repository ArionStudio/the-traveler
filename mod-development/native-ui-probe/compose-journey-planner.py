#!/usr/bin/env python3
"""Add cost/order planning to actual policy acceptance, in a new private candidate."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('journey_policy_composer',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
SUPPORTS=R.SUPPORTS+['TravelerItinerary.as','TravelerJourneyPlanner.as']
def compose(base,fragment):
 if 'private var jpPlanner:'in base:raise ValueError('Already composed')
 before=R.methods(base)
 if not all(x in before for x in ['rpReceive','rpCancel','GetTravelerRouteCandidateProjection']):raise ValueError('Actual route-policy baseline required')
 receive=before['rpReceive'];anchor='            removeEventListener(Event.ENTER_FRAME,rpFrame);'
 if receive.count(anchor)!=1:raise ValueError('Unique accepted policy retirement required')
 updated=receive.replace(anchor,anchor+'\n            jpConsumeProjection(projection,data);')
 cancel=before['rpCancel'];start=cancel.index('{')+1;changedCancel=cancel[:start]+'\n            jpReset();'+cancel[start:]
 result=R.J.once(base,receive,updated);result=R.J.once(result,cancel,changedCancel)
 result=R.J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
 after=R.methods(result)
 for name,method in before.items():
  if name not in ['rpReceive','rpCancel'] and after[name]!=method:raise ValueError('Unexpected method change '+name)
 return result,['rpReceive','rpCancel']
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 if not out.is_relative_to(Path('/tmp'))or out.exists():raise ValueError('New private output required')
 targets=[out]+[out.parent/x for x in SUPPORTS]
 if any(x.exists()for x in targets):raise ValueError('Refusing overwrite')
 text,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerJourney.as.inc').read_text());out.parent.mkdir(parents=True,exist_ok=True);out.write_text(text)
 for name in SUPPORTS:(out.parent/name).write_bytes((ROOT/'source'/name).read_bytes())
 print(json.dumps({'output':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'changedMethods':changed,'supportCompileOrder':SUPPORTS,'nativeRuntimeVerified':False,'liveFilesChanged':False},indent=2))
if __name__=='__main__':main()

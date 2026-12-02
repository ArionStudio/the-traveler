#!/usr/bin/env python3
"""Private frame-budgeted endpoint route producer, existing rendering unchanged."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('ground_composer',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(s);s.loader.exec_module(R)
def compose(base,fragment):
 if 'private var grPending:'in base:raise ValueError('Already composed')
 before=R.methods(base)
 if not all(n in before for n in ['epInit','epCancel','epReceive','GetTravelerObjectiveEndpoints']):raise ValueError('Actual endpoint baseline required')
 changed={};result=base
 for name,call in [('epInit','grInit();'),('epCancel','grReset();')]:
  old=before[name];at=old.index('{')+1;new=old[:at]+'\n            '+call+old[at:];changed[name]=new;result=R.J.once(result,old,new)
 old=before['epReceive'];anchor='            epPending=null;removeEventListener(Event.ENTER_FRAME,epFrame);'
 new=R.J.once(old,anchor,anchor+'\n            grQueue();');result=R.J.once(result,old,new);changed['epReceive']=new
 result=R.J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
 after=R.methods(result)
 for name,body in before.items():
  if name not in changed and after[name]!=body:raise ValueError('Unexpected method change '+name)
 return result,sorted(changed)
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 if not out.is_relative_to(Path('/tmp'))or out.exists():raise ValueError('New private output only')
 text,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerGroundRoute.as.inc').read_text());out.parent.mkdir(parents=True,exist_ok=True);out.write_text(text)
 print(json.dumps({'output':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'changedMethods':changed,'nativeRuntimeVerified':False,'existingRenderingUnchanged':True},indent=2))
if __name__=='__main__':main()

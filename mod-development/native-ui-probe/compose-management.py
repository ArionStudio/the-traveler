#!/usr/bin/env python3
"""Compose Planner management into a private native IngameMenu candidate."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,re
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('management_seams',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
def compose(base,fragment):
 if 'private var mgSerial:' in base:raise ValueError('Already composed')
 before=R.methods(base);out=base;changed={}
 def edit(name,old,new):
  nonlocal out
  body=R.methods(out)[name];modified=R.J.once(body,old,new);out=R.J.once(out,body,modified);changed[name]=modified
 edit('configUI','super.configUI();','super.configUI();\n            mgInit();')
 parameter=re.search(r'handleEntriesSet\s*\(\s*(\w+)\s*:',before['handleEntriesSet'])[1]
 edit('handleEntriesSet','rootData = '+parameter+';','rootData = mgAppend('+parameter+');')
 body=before['handleEntrySelected'];at=body.index('{')+1
 parameter=re.search(r'handleEntrySelected\s*\(\s*(\w+)\s*:',body)[1]
 edit('handleEntrySelected',body,body[:at]+'\n            if(mgSelect('+parameter+'))return true;'+body[at:])
 # The stock handler's native popups/disabled-entry checks still run first.
 # The native Back handler and all global key handlers remain byte-for-byte.
 anchor='public static const IGMActionType_CommonMenu'
 if anchor not in out:raise ValueError('Native declaration anchor absent')
 out=out.replace(anchor,fragment+'\n'+anchor,1)
 if 'import flash.utils.getTimer;' not in out:out=R.J.once(out,'import flash.events.Event;','import flash.events.Event;\n   import flash.utils.getTimer;')
 after=R.methods(out)
 for name,body in before.items():
  if name not in changed and after[name]!=body:raise ValueError('Unrelated native method changed '+name)
 return out,sorted(changed)
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if not a.out.resolve().is_relative_to(Path('/tmp'))or a.out.exists():raise ValueError('New private /tmp candidate required')
 s,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerManagement.as.inc').read_text());a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(s)
 print(json.dumps(dict(output=str(a.out),sha256=hashlib.sha256(a.out.read_bytes()).hexdigest(),changedMethods=changed,nativeRuntimeVerified=False),indent=2))
if __name__=='__main__':main()

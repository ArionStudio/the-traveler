#!/usr/bin/env python3
"""Compose preset management into a library/text-editor composed private menu."""
from pathlib import Path
import argparse, hashlib, importlib.util, json
ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('preset_seams', ROOT/'compose-route-candidates.py')
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)

def compose(base, fragment):
    if 'private var psSerial:' in base: raise ValueError('Already composed')
    if 'private function teOpen(' not in base or 'private function lbInit(' not in base:
        raise ValueError('Management, library and shared text editor must be composed first')
    before=R.methods(base); out=base; changed=[]
    def edit(name, old, new):
        nonlocal out
        body=R.methods(out)[name]; out=R.J.once(out,body,R.J.once(body,old,new)); changed.append(name)
    edit('mgInit','lbInit();','lbInit();\n            psInit();')
    edit('mgCancel','lbCancel();','lbCancel();\n            psCancel();')
    edit('mgHome','mgEntry.subElements=[settings,unavailable];','psEntry=psNode("home",psText("title"));\n            mgEntry.subElements=[settings,unavailable,psEntry];')
    edit('handleEntrySelected','if(lbSelect(param1))return true;','if(psSelect(param1))return true;\n         if(lbSelect(param1))return true;')
    out=R.J.once(out,'public static const IGMActionType_CommonMenu',fragment+'\npublic static const IGMActionType_CommonMenu')
    after=R.methods(out)
    for name,body in before.items():
        if name not in changed and after[name]!=body: raise ValueError('Unrelated method changed '+name)
    return out,sorted(changed)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if not a.out.resolve().is_relative_to(Path('/tmp')) or a.out.exists(): raise ValueError('New private /tmp output required')
    value,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerSettingsPresets.as.inc').read_text())
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(value)
    print(json.dumps(dict(output=str(a.out),sha256=hashlib.sha256(value.encode()).hexdigest(),changedMethods=changed,nativeRuntimeVerified=False),indent=2))
if __name__=='__main__':main()

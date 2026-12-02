#!/usr/bin/env python3
"""Compose the shared Scaleform keyboard editor into a private complete menu."""
from pathlib import Path
import argparse, importlib.util, json, hashlib
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('text_seams',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(s);s.loader.exec_module(R)
def compose(base,kind):
    if 'private var teContext:' in base:raise ValueError('Text editor already composed')
    before=R.methods(base);out=base;changed=[]
    fragment=ROOT/'source'/('PlannerCheckpointOverview.as.inc' if kind=='map' else 'PlannerCheckpointLibrary.as.inc')
    prefix='co' if kind=='map' else 'lb'
    for name,body in R.methods(fragment.read_text()).items():
        if name in before:
            if body!=before[name]:out=R.J.once(out,before[name],body);changed.append(name)
        else:
            out=R.J.once(out,before[prefix+'Init'],body+'\n'+before[prefix+'Init'])
    name='handleInput' if kind=='map' else 'handleInputNavigate'
    body=R.methods(out)[name];at=body.index('{')+1;argument='event' if kind=='map' else 'param1'
    out=R.J.once(out,body,body[:at]+'\n            if(teHandle('+argument+'))return;'+body[at:]);changed.append(name)
    anchor=R.methods(out)[prefix+'Init']
    out=R.J.once(out,anchor,(ROOT/'source/PlannerTextEditor.as.inc').read_text()+'\n'+anchor)
    imports=['flash.display.Sprite','flash.events.TextEvent','flash.events.KeyboardEvent','flash.text.TextFormat','flash.desktop.Clipboard','flash.desktop.ClipboardFormats','scaleform.clik.managers.InputDelegate','scaleform.clik.ui.InputDetails','flash.utils.getTimer']
    for imported in imports:
        if 'import '+imported+';' not in out:out=R.J.once(out,'import flash.display.MovieClip;','import flash.display.MovieClip;\n   import '+imported+';')
    after=R.methods(out)
    for name,body in before.items():
        if name not in changed and after[name]!=body:raise ValueError('Unexpected method change '+name)
    return out,changed
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--kind',choices=['map','menu'],required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():raise ValueError('New output required')
    out,changed=compose(a.base.read_text(),a.kind);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(out)
    print(json.dumps(dict(changedMethods=changed,SHA256=hashlib.sha256(out.encode()).hexdigest(),nativeRuntimeVerified=False)))

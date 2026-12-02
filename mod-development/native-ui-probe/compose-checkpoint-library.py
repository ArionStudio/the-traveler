#!/usr/bin/env python3
"""Add independent save library to a private management-composed native menu."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('library_seams',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
def compose(base,fragment):
    if 'private var lbSerial:'in base:raise ValueError('Already composed')
    before=R.methods(base);out=base;changed=[]
    def edit(name,old,new):
        nonlocal out
        method=R.methods(out)[name];out=R.J.once(out,method,R.J.once(method,old,new));changed.append(name)
    edit('mgInit','dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.management",[mgReceive]));','lbInit();\n            dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.management",[mgReceive]));')
    edit('mgHome','var unavailable:Object=mgNode("archives",mgText("archive_unavailable"));unavailable.unavailable=true;','lbEntry=lbNode("home",lbText("library"));\n            var unavailable:Object=lbEntry;')
    edit('mgCancel','var token:int=','lbCancel();\n            var token:int=')
    edit('handleEntrySelected','if(mgSelect(', 'if(lbSelect(param1))return true;\n         if(mgSelect(')
    # Parameter name is checked because private candidate must match real menu.
    if 'handleEntrySelected(param1:Object)'not in out:raise ValueError('Native entry parameter differs')
    anchor='public static const IGMActionType_CommonMenu'
    out=R.J.once(out,anchor,fragment+'\n'+anchor)
    after=R.methods(out)
    for name,body in before.items():
        if name not in changed and after[name]!=body:raise ValueError('Unrelated method changed '+name)
    spec=importlib.util.spec_from_file_location('library_text_editor',ROOT/'compose-text-editor.py');editor=importlib.util.module_from_spec(spec);spec.loader.exec_module(editor)
    out,text_changes=editor.compose(out,'menu');changed.extend(text_changes)
    return out,sorted(set(changed))
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if not a.out.resolve().is_relative_to(Path('/tmp'))or a.out.exists():raise ValueError('New private /tmp output required')
    text,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerCheckpointLibrary.as.inc').read_text());a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(text)
    print(json.dumps(dict(output=str(a.out),sha256=hashlib.sha256(a.out.read_bytes()).hexdigest(),changedMethods=changed,nativeRuntimeVerified=False),indent=2))
if __name__=='__main__':main()

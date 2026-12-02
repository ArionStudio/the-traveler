#!/usr/bin/env python3
"""Compose native Details pointer parity into a new private Map candidate."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('details_scroll_methods',ROOT/'compose-route-candidates.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
def compose(source):
    before=R.methods(source)
    if 'dsDraw' in before:raise ValueError('Already composed')
    changed=['wpEnsurePanel','wpDraw','wpLayoutHints','wpHandleInput']
    if not all(n in before for n in changed):raise ValueError('Actual Planner Map baseline required')
    result=source
    old=before['wpEnsurePanel'];anchor='wpBackHint = wpMakeHint(wpFooter,NavigationCode.GAMEPAD_B,KeyCode.ESCAPE,wpText("map"));'
    result=R.J.once(result,old,R.J.once(old,anchor,anchor+'\n            dsInit();'))
    old=before['wpDraw'];anchor='wpInfo.y = offset + 2;'
    result=R.J.once(result,old,R.J.once(old,anchor,anchor+'\n            dsDraw();'))
    old=before['wpLayoutHints'];anchor='var left:Number = wpFooter["mcBackground"].x - 420 + 16;'
    result=R.J.once(result,old,R.J.once(old,anchor,'dsHints();\n            '+anchor))
    old=before['wpHandleInput'];new=R.J.once(old,'(wpInfo["tfObjective"] as TextField).scrollV--;','dsScroll(-1);')
    new=R.J.once(new,'(wpInfo["tfObjective"] as TextField).scrollV++;','dsScroll(1);')
    result=R.J.once(result,old,new)
    anchor='\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;'
    result=R.J.once(result,anchor,(HERE/'PlannerDetailsScroll.as.inc').read_text()+'\n'+anchor)
    after=R.methods(result)
    for name,body in before.items():
        if name not in changed and after[name]!=body:raise ValueError('Unrelated method changed '+name)
    return result,changed
def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists() or not a.out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private /tmp output required')
    source,changed=compose(a.baseline.read_text(encoding='utf-8-sig'));a.out.mkdir(parents=True)
    (a.out/'MapMenu.as').write_text(source)
    (a.out/'composition.json').write_text(json.dumps(dict(baseline=str(a.baseline),baselineSHA256=hashlib.sha256(a.baseline.read_bytes()).hexdigest(),sourceSHA256=hashlib.sha256(source.encode()).hexdigest(),changedMethods=changed,nativeAssetsReused=True,newBindings=False,nativeCompileVerified=False,nativeRuntimeVerified=False),indent=2)+'\n')
if __name__=='__main__':main()

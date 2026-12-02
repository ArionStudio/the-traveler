#!/usr/bin/env python3
"""Add the authored browser to a pinned integrated Map candidate."""
from pathlib import Path
import argparse, hashlib, importlib.util, json

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('region_compose', ROOT / 'prepare-region-visits.py')
region = importlib.util.module_from_spec(spec)
spec.loader.exec_module(region)


def compose(base, fragment):
    before = region.R.methods(base)
    text = base
    changed = set()

    def edit(name, old, new):
        nonlocal text
        body = region.R.methods(text)[name]
        revised = region.R.J.once(body, old, new)
        text = region.R.J.once(text, body, revised)
        changed.add(name)

    edit('wjInit', 'wjLive = true;', 'wjLive = true;\n            acInit();')
    edit('wjSelectCurrent', 'if(wjRendering ||', 'if(acActive || wjRendering ||')
    edit('wpClose', 'cfReset(true);', 'acClose();\n            cfReset(true);')
    edit('wpUpdatePlacement', 'wpRequestTick(getTimer());', 'wpRequestTick(getTimer());\n            acFrame();')
    edit('wpHandleInput', 'if(cpHandleInput(event))return true;', 'if(acHandleInput(event))return true;\n            if(cpHandleInput(event))return true;')
    edit('cfActions', 'var visible:Array=[];', 'if(acEntry!=null && acEntry.visible)all.push({key:"authoredCatalogue",button:acEntry,label:"authoredCatalogue"});\n            var visible:Array=[];')
    edit('cfActivate', 'if(key.indexOf("choice")==0)', 'if(key=="authoredCatalogue")acOpen();\n            else if(key.indexOf("choice")==0)')
    marker = '        private var cpView:Object=null;'
    text = region.R.J.once(text, marker, fragment + '\n' + marker)
    after = region.R.methods(text)
    added = sorted(set(after) - set(before))
    expected_added = sorted(region.R.methods(fragment))
    if added != expected_added or any(after[name] != body for name, body in before.items() if name not in changed):
        raise ValueError('Unowned Map method or unexpected authored browser addition')
    return text, sorted(changed), added


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise ValueError('Fresh composed output required')
    source, changed, added = compose(a.base.read_text(), (ROOT / 'source/PlannerAuthoredCatalogue.as.inc').read_text())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(source)
    print(json.dumps(dict(changedMethods=changed, addedMethods=added, sourceSHA256=hashlib.sha256(a.out.read_bytes()).hexdigest())))

#!/usr/bin/env python3
"""Give native plain action labels a bounded allowance for field fitting.

Changes only ndSetAction on a supplied private full MapMenu source.
The native formatter, controls, inputs and asset library remain unchanged.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('action_width_seams', ROOT / 'compose-route-candidates.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

def repair(source):
    methods = R.methods(source)
    before = methods['ndSetAction']
    old = 'Number(row["tfObjective"].textWidth)+32'
    new = 'Math.ceil(Number(row["tfObjective"].textWidth))+36'
    if before.count(old) != 1 or new in before:
        raise ValueError('Exact unrepaired native action measurement required')
    after = before.replace(old, new)
    result = source.replace(before, after, 1)
    changed = [name for name, body in R.methods(result).items() if body != methods.get(name)]
    if changed != ['ndSetAction']:
        raise ValueError('Only native action fitting may change')
    return result, changed

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError('New private source output required')
    text, changed = repair(args.base.read_text(encoding='utf-8-sig'))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
    print(json.dumps(dict(output=str(args.out), sha256=hashlib.sha256(text.encode()).hexdigest(), changedMethods=changed, nativeRenderingVerified=False), indent=2))

if __name__ == '__main__':
    main()

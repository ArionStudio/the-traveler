#!/usr/bin/env python3
"""Actual full Planner composition and controller/metadata control paths."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parent

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/file);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
C=load('completion_composer','compose-checkpoint-routing.py')
T=load('completion_metadata_tests','test-checkpoint-overview-composed.py')
BASE=Path('/tmp/witcher-audit/planner-controller-focus-geometry-v1/source/ui/MapMenu.as')
FROZEN=Path('/tmp/witcher-audit/planner-metadata-journey-ground-v1/source/ui/MapMenu.as')
def main():
    base=BASE.read_text();output,changes=C.compose(base)
    assert output==FROZEN.read_text()
    before=C.CO.R.methods(base);after=C.CO.R.methods(output)
    allowed=set(changes['metadata']+changes['journey']+changes['ground'])
    for key,body in before.items():
        if key not in allowed:assert after[key]==body,key
    assert C.CO.R.J.methods(base,r'wp\w+',None)==C.CO.R.J.methods(output,r'wp\w+',None)
    assert C.CO.R.J.methods(base,C.CO.R.J.ROUTE_METHODS,None)==C.CO.R.J.methods(output,C.CO.R.J.ROUTE_METHODS,None)
    assert changes['journey']==['rpReceive','rpCancel'] and set(changes['ground'])=={'epInit','epCancel','epReceive'}
    result=T.run(output);print(result.stdout,end='');print(result.stderr,end='');assert not result.returncode
    print('PASS exact combined source reproduces frozen artifact source; only declared existing methods changed')
    print('PASS stock formatter/route/input reservation preserved through all three composers')
if __name__=='__main__':main()

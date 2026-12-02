#!/usr/bin/env python3
"""Compose loaded metadata, policy planning and endpoint routing on a full Planner.
Writes a new private source only; compilation/import/runtime are separate gates.
"""
import argparse,hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
CO=load('completion_metadata','compose-checkpoint-overview.py')
JP=load('completion_journey','compose-journey-planner.py')
GR=load('completion_ground','compose-ground-route.py')
def digest(value):return hashlib.sha256(value).hexdigest()
def compose(base):
    metadata,co=CO.compose(base,(ROOT/'source/PlannerCheckpointOverview.as.inc').read_text())
    journey,jp=JP.compose(metadata,(ROOT/'source/PlannerJourney.as.inc').read_text())
    output,gr=GR.compose(journey,(ROOT/'source/PlannerGroundRoute.as.inc').read_text())
    return output,dict(metadata=co,journey=jp,ground=gr)
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    destination=args.out.resolve()
    if not destination.is_relative_to(Path('/tmp')) or destination.exists():raise ValueError('New private output required')
    raw=args.base.read_bytes();output,changes=compose(raw.decode('utf-8-sig'))
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_text(output)
    print(json.dumps(dict(baseline=str(args.base.resolve()),baselineSHA256=digest(raw),source=str(destination),sourceSHA256=digest(destination.read_bytes()),changedMethods=changes,nativeCompilationVerified=False,nativeRuntimeVerified=False),indent=2))
if __name__=='__main__':main()

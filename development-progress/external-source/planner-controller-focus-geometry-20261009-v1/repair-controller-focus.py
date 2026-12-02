#!/usr/bin/env python3
"""Repair only native selection-art registration in a private Planner candidate."""
import argparse, hashlib, importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('focus_repair_methods',ROOT/'compose-route-candidates.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
OLD='''            cfFrame["mcSelection"].width=box.width+8;cfFrame["mcSelection"].height=box.height+8;
            cfFrame.visible=true;'''
NEW='''            cfFrame["mcSelection"].width=box.width+8;cfFrame["mcSelection"].height=box.height+8;
            // Native selection artwork has an offset registration point. Align
            // its measured bounds, rather than assuming its origin is top-left.
            var frameBox:Rectangle=cfFrame["mcSelection"].getBounds(wpPanel);
            cfFrame.x+=box.x-4-frameBox.x;cfFrame.y+=box.y-4-frameBox.y;
            cfFrame.visible=true;'''
def repair(source):
 before=R.methods(source)
 if 'cfDraw' not in before:raise ValueError('Controller-focus candidate required')
 body=before['cfDraw']
 if body.count(OLD)!=1:raise ValueError('Exact unrepaired focus geometry required')
 result=R.J.once(source,body,body.replace(OLD,NEW))
 after=R.methods(result)
 if set(before)!=set(after) or any(after[n]!=body for n,body in before.items() if n!='cfDraw'):
  raise ValueError('Unexpected method change')
 return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve()
 if not out.is_relative_to(Path('/tmp')) or out.exists():raise ValueError('New private output required')
 source=a.base.read_text();result=repair(source);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(result)
 print(json.dumps({'baseline':str(a.base),'baselineSHA256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'source':str(out),'sourceSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'changedMethods':['cfDraw'],'nativeRenderingVerified':False,'compiled':False},indent=2))
if __name__=='__main__':main()

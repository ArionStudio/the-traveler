#!/usr/bin/env python3
"""Private actual Selected Next -> native ground role seam. No input bindings."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SPEC=importlib.util.spec_from_file_location('selected_ground_composer',ROOT/'compose-ground-route.py');G=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(G)
CANDIDATE=ROOT/'candidates/ground-selected-origin-v1'
GUIDE_SHA='8a33fd09da7f94aa249e5c3764570692d16dbc1d4d65b76d3d8ca21b3bf7cb83'
def guidance_variant(source):
 if hashlib.sha256(source.encode()).hexdigest()!=GUIDE_SHA:raise ValueError('Frozen native guidance required')
 old='struct TravelerGroundGuidance\n{\n    var active : bool;'
 new=old+'\n    var nextContentVerified : bool;'
 result=G.R.J.once(source,old,new)
 assert result.replace(new,old,1)==source
 return result

def compose(base,fragment):
 if 'function gsAuthorizeNext('in base:raise ValueError('Already composed')
 before=G.R.methods(base)
 old=before.get('ndFrame','')
 if 'dfGuide(rpProjection'not in old:raise ValueError('Actual deferral-aware Next required')
 anchor='                if(endpointToken==0 || !RequestTravelerObjectiveEndpoints(endpointToken))'
 inserted='''                if(endpointToken!=0 && intent.tab=="selected" && !gsAuthorizeNext(intent,endpointToken,chosen.destination.orderIndex)) {ndEnd(intent,"destinationBlocked","selected_origin_unavailable");return;}
                if(ndFlow!==intent || !ndCurrent(intent)) return;
'''
 new=G.R.J.once(old,anchor,inserted+anchor)
 result=G.R.J.once(base,old,new)
 result=G.R.J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
 after=G.R.methods(result)
 for name,body in before.items():
  if name!='ndFrame'and after[name]!=body:raise ValueError('Unexpected method change '+name)
 return result,['ndFrame']
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
 if not a.out_dir.resolve().is_relative_to(Path('/tmp'))or a.out_dir.exists():raise ValueError('New private output only')
 source,changed=compose(a.base.read_text(encoding='utf-8-sig'),(CANDIDATE/'PlannerGroundSelectedOrigin.as.inc').read_text());a.out_dir.mkdir(parents=True)
 (a.out_dir/'MapMenu.as').write_text(source);(a.out_dir/'planner_ground_guidance.ws').write_text(guidance_variant((ROOT/'source/planner_ground_guidance.ws').read_text()))
 (a.out_dir/'planner_ground_selected_origin.ws').write_bytes((CANDIDATE/'planner_ground_selected_origin.ws').read_bytes())
 print(json.dumps({'changedMethods':changed,'nativeRuntimeVerified':False,'scope':'selected_order_origin_not_prerequisite_or_global_route_proof','files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in a.out_dir.iterdir()}},indent=2))
if __name__=='__main__':main()

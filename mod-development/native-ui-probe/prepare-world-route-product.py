#!/usr/bin/env python3
"""Compose a private Selected-Next-only transient trail from exact source methods.

The diagnostic renderer stays unchanged. This package substitutes its renderer
and the role-aware Guidance definition; it never adds both definitions.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('trail_selected_origin',ROOT/'compose-ground-selected-origin.py')
ROLE=importlib.util.module_from_spec(spec);spec.loader.exec_module(ROLE)
PRODUCT='''// Product activation is only the authenticated first remaining Selected stop.
// Unknown prerequisites remain unknown. No itinerary/global geometry claim.
@wrapMethod(CR4Game)
function OnTick()
{
    wrappedMethod();
    TravelerWorldTrailTick(true);
}
'''
def once(source,old,new):
 if source.count(old)!=1:raise ValueError('Exact renderer seam differs: '+old)
 return source.replace(old,new)
def renderer_variant(source):
 source=once(source,'// No automatic tick activation: an authoritative next-content producer is absent.','// Product wrapper requires the independently validated Selected-Next role.')
 source=once(source,'function TravelerWorldTrailCurrent(snapshot : TravelerGroundGuidance, epoch : int, started : int)', 'function TravelerWorldTrailCurrent(snapshot : TravelerGroundGuidance, epoch : int, started : int, optional requireNextContent : bool)')
 source=once(source,'function TravelerTrailShow(game : CR4Game, snapshot : TravelerGroundGuidance, epoch : int, started : int)', 'function TravelerTrailShow(game : CR4Game, snapshot : TravelerGroundGuidance, epoch : int, started : int, optional requireNextContent : bool)')
 source=once(source,'function TravelerWorldTrailRenderCurrent()', 'function TravelerWorldTrailRenderCurrent(optional requireNextContent : bool)')
 source=once(source,'function TravelerWorldTrailTick()', 'function TravelerWorldTrailTick(optional requireNextContent : bool)')
 source=source.replace('TravelerWorldTrailCurrent(snapshot, epoch, started)', 'TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)')
 source=once(source,'footprint.TravelerTrailShow(this, snapshot, epoch, started)', 'footprint.TravelerTrailShow(this, snapshot, epoch, started, requireNextContent)')
 source=once(source,'TravelerWorldTrailRenderCurrent();', 'TravelerWorldTrailRenderCurrent(requireNextContent);')
 source=once(source,'snapshot.scope != "verified_local_corridor"', '(requireNextContent && !snapshot.nextContentVerified) || snapshot.scope != "verified_local_corridor"')
 source=once(source,'snapshot.player == thePlayer && TravelerGroundGuidanceIntent(snapshot.serial);', 'snapshot.player == thePlayer && TravelerGroundGuidanceIntent(snapshot.serial) &&\n        (!requireNextContent || (snapshot.nextContentVerified && TravelerGroundGuidanceNextContentIntent(snapshot.serial)));')
 return source

def prepare(out):
 out=Path(out)
 if out.exists() or not out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private /tmp output required')
 source=ROOT/'source/planner_world_route_trail.ws';guide=ROOT/'source/planner_ground_guidance.ws';origin=ROLE.CANDIDATE/'planner_ground_selected_origin.ws'
 if hashlib.sha256(origin.read_bytes()).hexdigest()!='1f6b44f0fbe327d2ae34eefe2fb79e051133312f174ce0f90dcb6820d4ea0e66':raise ValueError('Reviewed Selected-origin source changed')
 files={'planner_world_route_trail.ws':renderer_variant(source.read_text()),'planner_world_route_product.ws':PRODUCT,'planner_ground_guidance.ws':ROLE.guidance_variant(guide.read_text()),'planner_ground_selected_origin.ws':origin.read_text()}
 out.mkdir(parents=True)
 hashes={}
 for name,text in files.items():
  path=out/name;path.write_text(text);hashes[name]=hashlib.sha256(path.read_bytes()).hexdigest()
 result={'schemaVersion':1,'sourceToken':'selected-next-world-trail-v1','files':hashes,'baseRendererSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'definitionSubstitutions':['planner_world_route_trail.ws','planner_ground_guidance.ws'],'definitionAdditions':['planner_ground_selected_origin.ws','planner_world_route_product.ws'],'scope':'verified_local_corridor','requiresAuthenticatedSelectedNext':True,'unknownDependenciesVerified':False,'nativeCompileVerified':False,'nativeParserVerified':False,'nativeRenderVerified':False,'nativeSaveSafetyVerified':False,'nativeAssetPaths':['gameplay/the_traveler/world_route/traveler_route_left.w2ent','gameplay/the_traveler/world_route/traveler_route_right.w2ent'],'probeCanRunWithoutNextRole':True}
 (out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.out),indent=2))

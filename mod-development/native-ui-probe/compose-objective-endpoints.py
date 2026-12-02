#!/usr/bin/env python3
"""New private endpoint receiver after manual+route-policy candidate; no live writes."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('endpoint_composer_seams',ROOT/'compose-route-candidates.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
def compose(base,fragment):
    if 'private var epPending:' in base:raise ValueError('Already composed endpoint receiver')
    before=R.methods(base)
    if not all(x in before for x in ['rpInit','rpCancel','RequestTravelerRouteCandidatePolicy','wmBind','wjClose']):raise ValueError('Verified browser/manual/route-policy baseline required')
    result=base;changed={}
    for name,call in [('rpInit','epInit();'),('rpCancel','epCancel();')]:
        old=before[name];at=old.index('{')+1;new=old[:at]+'\n            '+call+old[at:];result=R.J.once(result,old,new);changed[name]=new
    getter=before['GetTravelerRouteCandidateProjection']
    old='return {applied:true,rows:rows,nextCandidate:rpProjection.nextCandidate,mode:rpProjection.mode,checkpointLoadSerial:rpProjection.checkpointLoadSerial,checkpointRevision:rpProjection.checkpointRevision,canNavigate:false,optimized:false,fullCatalogue:false,policyFreshnessVerified:false,requiresFreshPolicyRequest:true};'
    new=R.J.once(getter,old,old.replace('return {','return epDecorateProjection({').replace('};','});'))
    result=R.J.once(result,getter,new);changed['GetTravelerRouteCandidateProjection']=new
    result=R.J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
    after=R.methods(result)
    for name,body in before.items():
        if name not in changed and after[name]!=body:raise ValueError('Unexpected existing-method change '+name)
    if R.J.methods(base,r'wp\w+',None)!=R.J.methods(result,r'wp\w+',None):raise ValueError('Native planner formatter/renderer changed')
    if R.J.methods(base,R.J.ROUTE_METHODS,None)!=R.J.methods(result,R.J.ROUTE_METHODS,None):raise ValueError('Existing route drawing/protocol changed')
    return result,sorted(changed)
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(Path('/tmp')) or out.exists() or out==a.base.resolve():raise ValueError('New private /tmp output required')
    candidate,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerObjectiveEndpoints.as.inc').read_text());out.parent.mkdir(parents=True,exist_ok=True,mode=0o700);out.write_text(candidate);out.chmod(0o600)
    print(json.dumps({'kind':'private-explicit-native-endpoint-candidate','baseline':str(a.base),'baselineSHA256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'output':str(out),'outputSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'changedMethods':changed,'allWpMethodsUnchanged':True,'existingRouteMethodsUnchanged':True,'nativeRuntimeVerified':False,'liveFilesChanged':False},indent=2))
if __name__=='__main__':main()

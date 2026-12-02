#!/usr/bin/env python3
"""Private exact deferral cache repair over a fully composed Planner Map."""
import argparse, hashlib, importlib.util, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('deferral_cache_seams', ROOT / 'compose-route-candidates.py')
R = importlib.util.module_from_spec(spec);spec.loader.exec_module(R)

def repair(base):
    before = R.methods(base);out = base;changed = set()
    def edit(name, old, new):
        nonlocal out
        body = R.methods(out)[name]
        out = R.J.once(out, body, R.J.once(body, old, new));changed.add(name)
    edit('dfBinding', 'view.known.requestId===intent.catalogueRequest && view.known.context===intent.catalogueContext &&',
         'view.known.requestId===intent.catalogueRequest && view.known.context===intent.catalogueContext &&\n                view.runtimeEpoch===intent.epoch && view.revision===intent.membershipRevision && view.selectedFresh===intent.selectedFresh &&')
    edit('dfCurrent', 'if(intent.purpose=="next") return ndFlow',
         'var current:Boolean=true;\n            if(intent.purpose=="next") current=ndFlow')
    edit('dfCurrent', '            if(intent.kind=="apply")', '            else if(intent.kind=="apply")')
    edit('dfCurrent', 'return wmTab=="selected"', 'current=wmTab=="selected"')
    edit('dfCurrent', '            return true;',
         '            return current && dfPending===intent && intent.serial===dfSerial;')
    edit('dfCacheCurrent', 'view.known.requestId===dfSnapshot.catalogueRequest && view.known.context===dfSnapshot.catalogueContext;',
         'view.known.requestId===dfSnapshot.catalogueRequest && view.known.context===dfSnapshot.catalogueContext &&\n                view.runtimeEpoch===dfSnapshot.epoch && view.revision===dfSnapshot.membershipRevision && view.selectedFresh===dfSnapshot.selectedFresh;')
    cache=R.methods(out)['dfCacheCurrent']
    safe=cache.replace('if(dfSnapshot==null', 'var saved:Object=dfSnapshot;var serial:int=dfSerial;\n            if(saved==null').replace('return view.owner', 'var current:Boolean=view.owner').replace('dfSnapshot.', 'saved.')
    safe=R.J.once(safe, 'saved.selectedFresh;', 'saved.selectedFresh;\n            return current && dfSnapshot===saved && dfSerial===serial && wjUsable() && !rsActive;')
    out=R.J.once(out,cache,safe)
    edit('dfRequestRead', 'dfSeenRequest=view.known.requestId;',
         'dfSeenRequest=view.known.requestId;dfSeenEpoch=view.runtimeEpoch;dfSeenMembershipRevision=view.revision;dfSeenFresh=view.selectedFresh;')
    edit('dfRequestRead', 'revision:purpose=="next"?rpProjection.checkpointRevision:0,questId:"",id:""};',
         'revision:purpose=="next"?rpProjection.checkpointRevision:0,questId:"",id:"",epoch:view.runtimeEpoch,membershipRevision:view.revision,selectedFresh:view.selectedFresh};')
    edit('dfApply', 'epoch:view.runtimeEpoch,membershipRevision:view.revision};',
         'epoch:view.runtimeEpoch,membershipRevision:view.revision,selectedFresh:view.selectedFresh};')
    edit('dfReceive', 'readRequest:intent.kind=="read"?intent.token:0};',
         'readRequest:intent.kind=="read"?intent.token:0,epoch:intent.epoch,membershipRevision:intent.membershipRevision,selectedFresh:intent.selectedFresh};')
    edit('dfReceive', 'dfPending=null;dfResultToken=intent.token;dfSnapshot=success?snapshot:null;',
         'dfPending=null;dfResultToken=intent.token;dfSnapshot=success?snapshot:null;\n            if(intent.kind=="apply") dfSeenRequest=0;')
    edit('dfReceive', '// Native Apply consumes read authority. A later explicit read is\n            // required before another mutation; never retry an uncertain write.',
         '// Native Apply consumes read authority. A later redraw requests fresh\n            // metadata once before another action; never retry an uncertain write.')
    edit('dfReset', 'dfSeenRequest=dfResultToken=0;dfMessage="";',
         'dfSeenRequest=dfResultToken=0;dfSeenEpoch=dfSeenMembershipRevision=-1;dfSeenFresh=false;dfMessage="";')
    edit('dfDrawControls', 'dfSeenRequest!==view.known.requestId)',
         '(dfSeenRequest!==view.known.requestId || dfSeenEpoch!==view.runtimeEpoch || dfSeenMembershipRevision!==view.revision || dfSeenFresh!==view.selectedFresh))')
    edit('rsReceive', '            rsPending=null;\n            if(!success)',
         '            rsPending=null;\n            if(intent.kind=="apply" || success) dfCheckpointObserved(int(load),int(revision),intent.kind=="apply");\n            if(!success)')
    edit('coReceive', '            coPending=null;\n            if(!success)',
         '            coPending=null;\n            if(kind=="apply" || success) dfCheckpointObserved(int(load),int(revision),kind=="apply");\n            if(!success)')
    out = R.J.once(out, '        private var dfSeenRequest:int = 0;', '''        private var dfSeenRequest:int = 0;
        private var dfSeenEpoch:int = -1;
        private var dfSeenMembershipRevision:int = -1;
        private var dfSeenFresh:Boolean = false;''')
    out = R.J.once(out, '        private function dfCacheCurrent():Boolean', '''        // Other owned checkpoint writers only invalidate local authority here.
        // A later selected-pane redraw queues a fresh read; no callback dispatch.
        private function dfCheckpointObserved(load:int,revision:int,changed:Boolean):void
        {
            if(changed || (dfSnapshot!=null && (dfSnapshot.loadSerial!==load || dfSnapshot.checkpointRevision!==revision))) dfReset();
        }
        private function dfCacheCurrent():Boolean''')
    after = R.methods(out)
    for name, body in before.items():
        if name not in changed and after[name] != body:raise ValueError('Unexpected method change '+name)
    return out, sorted(changed)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists() or not a.out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private output required')
    result,changed=repair(a.base.read_text(encoding='utf-8-sig'));a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(result)
    print(json.dumps({'baselineSHA256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'candidateSHA256':hashlib.sha256(a.out.read_bytes()).hexdigest(),'changedMethods':changed,'nativeRuntimeVerified':False,'installedSourceChanged':False},indent=2))
if __name__=='__main__':main()

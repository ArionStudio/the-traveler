#!/usr/bin/env python3
"""Actual owned Follow WS handshake/publication through actual product AS controls.

Native engine, Flash primitive serialization, InputFeedbackButton and pixels are
mocked boundaries. This executes source control flow, not the game or AVM2.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


D = load("destination_controls_pipeline", ROOT / "test-destination-glue.py")
F = load("destination_native_follow_pipeline", ROOT / "test-objective-follow.py")


def native_bridge():
    m = F.M
    collector = m.NATIVE.CAT.transpile(
        m.NATIVE.CAT.SOURCE.read_text().replace(
            "OnPlannerRequestJournalCatalogue", "NativeCatalogueEvent"
        )
    )
    owned = (
        m.PREAMBLE
        + m.NATIVE.transpile(m.NATIVE.OWNER_SOURCE.read_text())
        + m.NATIVE.transpile(m.NATIVE.SOURCE.read_text())
        + m.transpile(m.SOURCE.read_text())
        + m.transpile(m.PROBE.read_text())
        + collector
        + F.transpile(F.SOURCE.read_text())
        + F.transpile(F.PROBE.read_text().replace("theGame == this", "theGame == protectedProbeGame"))
        + F.FIXTURE
    )
    return "function nativeFollowBridge(){\n" + owned + r'''
reset();twoGoals();checkpointRevision=0;
let asDriver=null,publishing=false,recursiveCalls=[];
const publicationStorage=GetMenuFlashValueStorage;
GetMenuFlashValueStorage=function(){
 const s=publicationStorage();
 return {...s,SetFlashObject(k,v){
  s.SetFlashObject(k,v);
  if(k==='map.planner.objective.follow'){
   // Native Flash wrappers cross the boundary as primitive values, as modeled
   // by the existing actual-source publisher fixture's SetFlashObject.
   publishing=true;try{asDriver.ndReceiveFollow(publications.at(-1).data);}finally{publishing=false;}
  }
 }};
};
configureHook=()=>{const c=configureCalls.at(-1);asDriver.ConfigureTravelerObjectiveFollow(...c.values);};
return {
 owner:()=>travelerJournalBrowserOwner,generation:()=>travelerJournalBrowserGeneration,
 bind(d){asDriver=d;},
 catalogue(c){OnPlannerRequestJournalCatalogue(c.requestId,c.context);return publications.filter(x=>x.event==='map.planner.journal.catalogue').at(-1).data;},
 event(e){
  if(publishing)recursiveCalls.push(e.name);
  if(e.name==='OnPlannerBeginObjectiveFollow')OnPlannerBeginObjectiveFollow(...e.args);
  else if(e.name==='OnPlannerCancelObjectiveFollow')OnPlannerCancelObjectiveFollow(...e.args);
  else if(e.name==='OnPlannerRequestObjectiveFollow'){
   OnPlannerRequestObjectiveFollow(...e.args);
  }
 },
 effects:()=>writeCalls.map(x=>[x[0],x[1].tag]),active:()=>travelerFollowActive,recursive:()=>recursiveCalls,
 failHighlight(){highlightAccepted=false;highlighted=entries.get('a');},
 complete(){statuses.set(entries.get('a'),JS_Success);},
 cancelDuringTrack(){trackHook=()=>OnPlannerCancelObjectiveFollow(travelerFollowLastRequest,travelerFollowContext);},
 last:()=>publications.filter(x=>x.event==='map.planner.objective.follow').at(-1)?.data
};
}
'''


def main():
    tests = D.C.FIXTURES + D.C.M.FIXTURE + r'''
function livePair(){
 const native=nativeFollowBridge(),a=makeManualSelection();
 assert.equal(a.open(native.owner(),native.generation()).applied,true);
 const c=a.beginCatalogue(1);assert.equal(a.acceptCatalogue(native.catalogue(c)).applied,true);
 const d=destinationDriver(a);d.hold('follow');native.bind(d);d.setHook(e=>native.event(e));
 return {native,a,d};
}
test('actual native qualified catalogue -> AS explicit Follow -> native setters -> AS confirmed outcome',()=>{
 const {native,a,d}=livePair();
 assert.deepEqual(native.effects(),[]);d.details();assert.equal(d.RequestTravelerObjectiveFollow(),true);
 assert.deepEqual(native.effects(),[]);assert.equal(d.state().follow.queued,true);
 d.pump();assert.deepEqual(native.effects(),[['track','q'],['highlight','a']]);
 assert.equal(native.last().catalogueContext,a.getView().known.context);
 assert.equal(native.last().catalogueRequestId,a.getView().known.requestId);
 assert.equal(native.last().questId,'quest:q');assert.equal(native.last().objectiveId,'journal:a');
 assert.equal(d.state().message,'destinationFollowed');assert.equal(d.state().follow,null);
 assert.equal(native.active(),false);assert.deepEqual(native.recursive(),[]);
 assert.equal(d.state().detailWanted,true);d.pump();assert.equal(native.effects().length,2);
});
test('actual native false highlight acceptance retains partial effect and truthful failed UI without replay',()=>{
 const {native,d}=livePair();native.failHighlight();d.details();d.RequestTravelerObjectiveFollow();d.pump();
 assert.equal(native.last().highlightAccepted,false);assert.equal(native.last().highlightObserved,true);
 assert.equal(native.last().success,false);assert.equal(d.state().message,'destinationFollowFailed');
 assert.equal(native.effects().length,2);for(let i=0;i<10;i++)d.pump();assert.equal(native.effects().length,2);
});
test('actual native completion after accepted catalogue rejects tracking, preserving selected current goal',()=>{
 const {native,d}=livePair();native.complete();d.details();d.RequestTravelerObjectiveFollow();d.pump();
 assert.deepEqual(native.effects(),[]);assert.equal(native.last().success,false);
 assert.equal(d.state().message,'destinationFollowFailed');assert.equal(d.state().rows[d.state().index].id,'journal:a');
});
test('actual AS queued selection cancellation reaches native intent before any setter',()=>{
 const {native,d}=livePair();d.details();d.RequestTravelerObjectiveFollow();d.select(1);d.pump();
 assert.deepEqual(native.effects(),[]);assert.equal(native.active(),false);assert.equal(native.last(),undefined);
});
test('actual native cancellation during first setter cannot produce stale confirmed AS outcome',()=>{
 const {native,d}=livePair();native.cancelDuringTrack();d.details();d.RequestTravelerObjectiveFollow();d.pump();
 assert.deepEqual(native.effects(),[['track','q']]);assert.equal(native.last(),undefined);
 assert.notEqual(d.state().message,'destinationFollowed');d.time(6101);d.pump();
 assert.equal(d.state().message,'destinationBlocked');assert.equal(d.state().follow,null);assert.equal(native.effects().length,1);
});
if(failed)process.exit(1);console.log(passed+' actual WS Follow -> product AS cases passed');
'''
    program = (
        D.C.program(D.C.POLICY.read_text(), D.C.ADAPTER.read_text())
        + D.C.transpile(D.N.SOURCE.read_text(), "TravelerNextDestination")
        + native_bridge()
        + D.driver(D.SOURCE.read_text())
        + tests
    )
    result = D.C.execute(program)
    print(result.stdout, end="")
    print(result.stderr, end="")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())

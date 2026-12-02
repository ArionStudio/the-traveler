#!/usr/bin/env python3
"""Actual accepted policy handler -> journey planner; no synthetic route producer."""
import argparse,importlib.util,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
J=load('journey_glue_core',ROOT/'test-journey-planner.py')
R=load('journey_glue_policy',ROOT/'test-route-policy-glue.py')
C=load('journey_glue_composer',ROOT/'compose-journey-planner.py')
FRAGMENT=ROOT/'source/PlannerJourney.as.inc'
def fragment(source=None):
 base=R.AS.read_text();methods=C.R.methods(base)
 receive=methods['rpReceive'];anchor='            removeEventListener(Event.ENTER_FRAME,rpFrame);'
 base=base.replace(receive,receive.replace(anchor,anchor+'\n            jpConsumeProjection(projection,data);'))
 cancel=methods['rpCancel'];start=cancel.index('{')+1;base=base.replace(cancel,cancel[:start]+'\n            jpReset();'+cancel[start:])
 return base+'\n'+(source or FRAGMENT.read_text())
def driver(text):
 text=re.sub(r':TravelerJourneyPlanner(?=[\s,)=;{])','',text)
 text=text.replace('int(', 'Math.trunc(')
 return R.driver(text)
TESTS=R.C.FIXTURES+R.C.M.FIXTURE+r'''
function request(d,token=1,manual=false){d.RequestTravelerRouteCandidatePolicy(token,manual);d.ConfigureTravelerRoutePolicyRequest(token,manual,1,0);d.rpFrame({});}
function payload(d,extra={}){const e=d.events.filter(e=>e.name==='OnPlannerRequestRoutePolicy').at(-1);return {schemaVersion:1,requestId:e.args[0],context:e.args[1],owner:e.args[2],bindingGeneration:e.args[3],success:true,reason:'',checkpointLoadSerial:1,checkpointRevision:0,geraltLevel:10,respectLevels:true,levelMargin:5,includeRevealedLocations:false,informationScope:0,fastTravelMode:0,fastTravelThresholdMetres:0,ordinaryTravelMode:0,allowBoatShortcuts:true,preserveDestination:true,...extra};}
test('actual accepted policy invokes actual journey core with honest unknown graph',()=>{const d=makeDriver(ready());request(d);d.rpReceive(payload(d));const r=d.GetTravelerJourneyPlan();assert.equal(r.applied,true);assert.deepEqual(r.rows.map(x=>x.id),['journal:a','journal:b']);assert.equal(r.dependencyCoverage,'unknown');assert.equal(r.travelCostKnown,false);assert.equal(r.travelSeconds,null);assert.equal(r.canNavigate,false);assert.equal(r.nativeTraversalProducerAvailable,false);assert.equal(r.policyFreshnessVerified,false);assert.equal(d.events.filter(e=>e.name==='OnPlannerBeginRoutePolicy').length,1);assert.match(d.events.filter(e=>e.trace&&e.trace.startsWith('TRAVELER_JOURNEY_UI')).at(-1).trace,/cost_known=false/);});
test('transport preferences missing or malformed never inferred from ordinary policy defaults',()=>{for(const patch of [{fastTravelMode:undefined},{allowBoatShortcuts:'true'},{ordinaryTravelMode:4},{fastTravelMode:1,fastTravelThresholdMetres:0}]){const d=makeDriver(ready());request(d);d.rpReceive(payload(d,patch));assert.equal(d.GetTravelerJourneyPlan().reason,'invalid_options');}});
test('manual membership order and completion survive invoked planning',()=>{const a=ready();addOne(a,'b');addOne(a,'a',5,[stop('b'),stop('a')]);const read=a.read(6);a.accept(reply(a,read,[stop('b','q','completed'),stop('a')]));const d=makeDriver(a);request(d,1,true);d.rpReceive(payload(d));const r=d.GetTravelerJourneyPlan();assert.deepEqual(r.rows.map(x=>x.id),['journal:b','journal:a']);assert.equal(r.rows[0].completed,true);assert.deepEqual(r.legs.map(x=>x.id),['journal:a']);assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:b','journal:a']);});
test('caller cannot modify cached journey or membership',()=>{const d=makeDriver(ready());request(d);d.rpReceive(payload(d));const r=d.GetTravelerJourneyPlan();r.rows[0].id='bad';r.rows.pop();assert.deepEqual(d.GetTravelerJourneyPlan().rows.map(x=>x.id),['journal:a','journal:b']);});
test('close/catalogue refresh/new request hide cached journey without querying',()=>{for(const kind of ['close','refresh','new']){const a=ready(),d=makeDriver(a);request(d);d.rpReceive(payload(d));if(kind==='close')d.hide();else if(kind==='refresh')a.beginCatalogue(4);else d.RequestTravelerRouteCandidatePolicy(2,false);assert.equal(d.GetTravelerJourneyPlan().applied,false);assert.equal(d.events.filter(e=>e.name==='OnPlannerRequestRoutePolicy').length,1);}});
test('transport getter reentry with newer request cannot publish old journey',()=>{const d=makeDriver(ready());request(d);const p=payload(d);Object.defineProperty(p,'fastTravelMode',{get(){d.RequestTravelerRouteCandidatePolicy(2,false);return 0;}});d.rpReceive(p);assert.equal(d.GetTravelerJourneyPlan().applied,false);assert.equal(d.ConfigureTravelerRoutePolicyRequest(2,false,1,0),true);});
test('pending membership change invalidates manual journey',()=>{const a=ready();addOne(a);const d=makeDriver(a);request(d,1,true);d.rpReceive(payload(d));a.add(5,'quest:q','journal:b');assert.equal(d.GetTravelerJourneyPlan().applied,false);});
if(failed)process.exit(1);console.log(passed+' invoked journey glue cases passed');
'''
def execute(source=None):return J.C.execute(J.support()+J.C.program(J.C.POLICY.read_text(),J.C.ADAPTER.read_text())+driver(fragment(source))+TESTS)
def native():
 captured=[];original=R.C.execute;R.C.execute=lambda text:captured.append(text)
 try:R.native(R.WS.read_text(),R.AS.read_text())
 finally:R.C.execute=original
 text=captured[0].replace(R.driver(R.AS.read_text()),J.support()+driver(fragment()))
 text+=r'''
bind();nativeDriver.RequestTravelerRouteCandidatePolicy(11,false);nativeDriver.rpFrame({});const nativePayload=routePublished().at(-1).data;assert.equal(nativePayload.fastTravelMode,0);assert.equal(nativePayload.ordinaryTravelMode,0);assert.equal(nativePayload.allowBoatShortcuts,true);nativeDriver.rpReceive(nativePayload);const journey=nativeDriver.GetTravelerJourneyPlan();assert.equal(journey.applied,true);assert.equal(journey.rows.length,2);assert.equal(journey.travelSeconds,null);assert.equal(journey.canNavigate,false);assert.equal(journey.dependencyCoverage,'unknown');assert.ok(!calls.includes('GetTrackedQuest'));console.log('PASS actual native checkpoint prefs -> correlated policy -> manual candidate -> invoked journey core');
'''
 return J.C.execute(text)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');args=p.parse_args()
 for r in [execute(),native()]:print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if args.mutations:
  for name,old,new in [('mutable cache','var result:Object=jpCopy(jpResult,0);','var result:Object=jpResult;'),('source freshness ignored','var projected:Object=GetTravelerRouteCandidateProjection();','var projected:Object={applied:true,checkpointLoadSerial:jpProjection.checkpointLoadSerial,checkpointRevision:jpProjection.checkpointRevision};')]:
   assert old in FRAGMENT.read_text();r=execute(FRAGMENT.read_text().replace(old,new,1));assert r.returncode!=0 and 'FAIL' in r.stdout and 'SyntaxError'not in r.stderr,name;print('PASS mutation detects',name)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Actual deferral-aware Next ndFrame -> private native role event, no fake queue."""
import argparse,hashlib,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
U=load('selected_deferral_ui',ROOT/'test-deferral-ui.py')
C=load('selected_ui_composer',ROOT/'compose-ground-selected-origin.py')
SOURCE=C.CANDIDATE/'PlannerGroundSelectedOrigin.as.inc'
def program(fragment):
 base=U.BASE.read_text();df=U.SOURCE.read_text()
 deferred,_=U.C.compose(base,df);composed,_=C.compose(deferred,fragment)
 before=U.C.R.methods(deferred);after=U.C.R.methods(composed)
 original=U.D.lower(before['ndFrame']);current=U.D.lower(after['ndFrame'])
 text=U.program(df,base)
 assert text.count(original)==1
 text=text.replace(original,U.D.lower(fragment)+'\n'+current,1)
 return text.replace("return {ndReceipt,", "return {RequestTravelerObjectiveEndpoints,tryOrigin(ordinal,token=100){return gsAuthorizeNext(ndFlow,token,ordinal);},ndReceipt,",1)
TESTS=U.D.C.FIXTURES+U.D.C.M.FIXTURE+r'''
function opened(manual=true){const a=ready();if(manual){addOne(a);addOne(a,'b',5,[stop('a'),stop('b')]);}return {a,d:destinationDriver(a,manual)};}
function pump(d,n=16){for(let i=0;i<n;i++)d.pump();}
function events(d,name){return d.events.filter(x=>x.name===name);}
function rule(id='a',condition='manual'){return {questId:'quest:q',objectiveId:'journal:'+id,condition,level:10,regionId:'',visitSerial:0};}
test('actual Selected Next emits exact role before endpoint read on a later frame',()=>{const {d}=opened();d.RequestTravelerNextDestination();assert.equal(events(d,'OnPlannerMarkSelectedGroundOrigin').length,0);pump(d);const marks=events(d,'OnPlannerMarkSelectedGroundOrigin');assert.equal(marks.length,1);const m=marks[0],e=events(d,'OnPlannerRequestObjectiveEndpoints')[0];assert.ok(d.events.indexOf(m)<d.events.indexOf(e));assert.equal(m.args[0],e.args[0]);assert.deepEqual(m.args.slice(1,4),['quest:q','journal:a',0]);assert.equal(m.args[4],events(d,'OnPlannerBeginRoutePolicy')[0].args[0]);assert.deepEqual(m.args.slice(5,9),e.args.slice(3,7));assert.deepEqual(m.args.slice(9),[1,0,0]);});
test('Known Next and direct Known Details endpoints never declare Selected origin',()=>{const {d}=opened(false);d.RequestTravelerNextDestination();pump(d);assert.equal(events(d,'OnPlannerMarkSelectedGroundOrigin').length,0);assert.equal(events(d,'OnPlannerRequestObjectiveEndpoints').length,1);const x=opened(false).d;x.RequestTravelerNextDestination();pump(x);x.details();assert.equal(x.RequestTravelerObjectiveEndpoints(99),true);pump(x);assert.equal(events(x,'OnPlannerMarkSelectedGroundOrigin').length,0);});
test('actual saved manual rule changes chosen pair but preserves ordinal and order',()=>{const {a,d}=opened();d.rules([rule()]);d.RequestTravelerNextDestination();pump(d);const m=events(d,'OnPlannerMarkSelectedGroundOrigin')[0];assert.deepEqual(m.args.slice(1,4),['quest:q','journal:b',1]);assert.deepEqual(m.args.slice(9),[1,1,1]);assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:a','journal:b']);});
test('reached native level returns original first ordinal without rewriting saved rule',()=>{const {d}=opened();d.rules([rule('a','next_level')],11);d.RequestTravelerNextDestination();pump(d);const m=events(d,'OnPlannerMarkSelectedGroundOrigin')[0];assert.deepEqual(m.args.slice(1,4),['quest:q','journal:a',0]);assert.equal(d.dfState().records.length,1);});
test('cancel during role dispatch stops old endpoint request',()=>{const {d}=opened();d.setHook(e=>{if(e.name==='OnPlannerMarkSelectedGroundOrigin')d.close();});d.RequestTravelerNextDestination();pump(d);assert.equal(events(d,'OnPlannerMarkSelectedGroundOrigin').length,1);assert.equal(events(d,'OnPlannerRequestObjectiveEndpoints').length,0);});
test('newer Next during role dispatch retains new intent and blocks old endpoint',()=>{const {d}=opened();let once=false;d.setHook(e=>{if(!once&&e.name==='OnPlannerMarkSelectedGroundOrigin'){once=true;assert.equal(d.RequestTravelerNextDestination(),true);}});d.RequestTravelerNextDestination();pump(d,32);const m=events(d,'OnPlannerMarkSelectedGroundOrigin'),e=events(d,'OnPlannerRequestObjectiveEndpoints');assert.equal(m.length,2);assert.equal(e.length,1);assert.equal(e[0].args[0],m[1].args[0]);assert.notEqual(e[0].args[0],m[0].args[0]);});
test('failed metadata cannot mark or fall back to ordinary selector',()=>{const {d}=opened();d.holdDeferrals();d.RequestTravelerNextDestination();pump(d,5);d.readDeferrals({success:false,reason:'stale_checkpoint',records:[]});pump(d);assert.equal(events(d,'OnPlannerMarkSelectedGroundOrigin').length,0);assert.equal(events(d,'OnPlannerRequestObjectiveEndpoints').length,0);});
test('exact ordinal/checkpoint typed boundary refuses a forged origin before dispatch',()=>{const {d}=opened();d.hold('endpoint');d.RequestTravelerNextDestination();pump(d);const before=events(d,'OnPlannerMarkSelectedGroundOrigin').length;for(const ordinal of [-1,1,64,'0',NaN])assert.equal(d.tryOrigin(ordinal),false);assert.equal(events(d,'OnPlannerMarkSelectedGroundOrigin').length,before);});
test('helper observes dispatch cancellation before returning acceptance',()=>{const {d}=opened();d.hold('endpoint');d.RequestTravelerNextDestination();pump(d);d.setHook(e=>{if(e.name==='OnPlannerMarkSelectedGroundOrigin')d.close();});assert.equal(d.tryOrigin(0),false);});
if(failed)process.exit(1);console.log(passed+' actual Selected Next composition cases passed');
'''
def run(fragment=None):return U.D.C.execute(program(fragment or SOURCE.read_text())+TESTS)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();r=run();print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  for name,old,new in [('postdispatch intent fence','return ndFlow===intent &&','return true || ndFlow===intent &&'),('ordered ordinal check','chosen.destination.orderIndex!==ordinal','false'),('actual native mark dispatch','dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerMarkSelectedGroundOrigin",','trace(new GameEvent(GameEvent.CALL,"OnPlannerMarkSelectedGroundOrigin",')]:
   src=SOURCE.read_text();assert old in src;r=run(src.replace(old,new,1));assert r.returncode and 'FAIL ' in (r.stdout+r.stderr) and 'SyntaxError'not in r.stderr,name;print('PASS mutation detects',name)
 print('SOURCE SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest())
if __name__=='__main__':main()

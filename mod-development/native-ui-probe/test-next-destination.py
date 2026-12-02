#!/usr/bin/env python3
"""Actual AS ordered destination selector; native progression is mocked explicitly."""
import argparse,hashlib,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/TravelerNextDestination.as'
spec=importlib.util.spec_from_file_location('next_candidate_core',ROOT/'test-route-candidates.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
TESTS=r'''
const assert=require('node:assert/strict');let passed=0,failed=0;
function test(name,fn){try{fn();passed++;console.log('PASS',name);}catch(e){failed++;console.log('FAIL',name,e.stack);}}
function row(id,extra={}){return {questId:'quest:q',id:'journal:'+id,completed:false,nativeAvailable:true,postponed:false,conditional:false,automaticSelectable:true,reason:'candidate',...extra};}
function projection(rows,mode='manual'){return {applied:true,rows,mode};}
function pick(rows,mode='manual'){return new TravelerNextDestination().select(projection(rows,mode));}
test('completed and genuine unavailable/deferred rows skipped without list edits',()=>{const rows=[row('a',{completed:true,automaticSelectable:false,reason:'completed'}),row('b',{nativeAvailable:false,automaticSelectable:false,reason:'native_unavailable'}),row('c',{postponed:true,automaticSelectable:false,reason:'postponed_level'}),row('d')];const before=JSON.stringify(rows);const r=pick(rows);assert.deepEqual(r.destination,{questId:'quest:q',id:'journal:d',orderIndex:3});assert.equal(r.skippedCompleted,1);assert.equal(r.skippedUnavailable,1);assert.equal(r.skippedDeferred,1);assert.equal(JSON.stringify(rows),before);assert.equal(r.canNavigate,false);});
test('completion refresh advances and older state restores earlier candidate',()=>{const rows=[row('a'),row('b')];assert.equal(pick(rows).destination.id,'journal:a');rows[0]=row('a',{completed:true,automaticSelectable:false,reason:'completed'});assert.equal(pick(rows).destination.id,'journal:b');rows[0]=row('a');assert.equal(pick(rows).destination.id,'journal:a');});
test('unknown prerequisites and no pin do not discard acquired current goal',()=>{const r=pick([row('a',{hasNativePin:false,prerequisiteState:'unknown',locationVerified:false}),row('b')]);assert.equal(r.destination.id,'journal:a');assert.equal(r.groundVerified,false);});
test('conditional choice and verified constraint never auto-select later row',()=>{for(const patch of [{conditional:true,automaticSelectable:false},{automaticSelectable:false,reason:'verified_constraint_blocked'},{automaticSelectable:false,reason:'outside_knowledge_scope'}]){const r=pick([row('a',patch),row('b')]);assert.equal(r.destination,null);assert.notEqual(r.reason,'no_remaining_candidate');}});
test('empty/completed/unavailable list returns no destination',()=>{for(const rows of [[],[row('a',{completed:true,automaticSelectable:false,reason:'completed'})],[row('a',{nativeAvailable:false,automaticSelectable:false,reason:'native_unavailable'})]])assert.equal(pick(rows).destination,null);});
test('native enumeration has no nearest-point or optimization fallback',()=>{const r=pick([row('far',{x:10000}),row('near',{x:1})],'automatic_candidates');assert.equal(r.destination.id,'journal:far');assert.equal(r.optimized,false);assert.equal(r.manualOrderPreserved,false);});
test('malformed last row rejects whole output before a valid first row selected',()=>{const bad=row('b',{completed:'false'});assert.equal(pick([row('a'),bad]).applied,false);});
test('strict booleans and contradictory policy rows reject coercion',()=>{for(const patch of [{nativeAvailable:1},{postponed:'false'},{conditional:0},{automaticSelectable:'true'},{reason:[]},{completed:true},{nativeAvailable:false},{postponed:true},{conditional:true}])assert.equal(pick([row('a',patch)]).applied,false);});
test('native completed/unavailable reasons require matching actual booleans',()=>{for(const reason of ['completed','native_unavailable'])assert.equal(pick([row('a',{automaticSelectable:false,reason})]).applied,false);const blocked=pick([row('a',{conditional:true,automaticSelectable:false,reason:'verified_constraint_blocked'}),row('b')]);assert.equal(blocked.reason,'verified_constraint_blocked');assert.equal(blocked.destination,null);});
test('exact opaque identity and separate pairs avoid delimiter collisions',()=>{const tag="Ciri's | : 東京 😀";const r=pick([row(tag,{questId:'quest:'+tag})]);assert.equal(r.destination.id,'journal:'+tag);assert.equal(r.destination.questId,'quest:'+tag);assert.equal(pick([row('a'),row('a')]).reason,'duplicate_pair');assert.equal(pick([row('a',{questId:'quest:x|journal:y'}),row('y|journal:a',{questId:'quest:x'})]).applied,true);});
test('manual64/automatic4096 and aggregate identity bounds fail closed',()=>{assert.equal(pick(Array.from({length:64},(_,i)=>row('n'+i))).applied,true);assert.equal(pick(Array.from({length:65},(_,i)=>row('n'+i))).applied,false);assert.equal(pick(Array.from({length:4096},(_,i)=>row('n'+i)),'automatic_candidates').applied,true);assert.equal(pick(Array.from({length:4097},(_,i)=>row('n'+i)),'automatic_candidates').applied,false);assert.equal(pick(Array.from({length:200},(_,i)=>row('x'.repeat(1000)+i,{questId:'quest:'+'q'.repeat(1000)})),'automatic_candidates').reason,'identity_payload_bound');});
test('result cannot mutate source rows or subsequent choice',()=>{const rows=[row('a')],r=pick(rows);r.destination.id='bad';assert.equal(rows[0].id,'journal:a');assert.equal(pick(rows).destination.id,'journal:a');});
test('closed/partial/noncanonical projection gives no selection',()=>{for(const p of [null,[],{applied:false,rows:[row('a')],mode:'manual'},projection([row('a')],'optimized'),projection(null)])assert.equal(new TravelerNextDestination().select(p).applied,false);});
if(failed)process.exit(1);console.log(passed+' actual next-destination source cases passed');
'''
def run(source):return C.execute(C.transpile(source,'TravelerNextDestination')+TESTS)
def pipeline(source):
 m=C.M; b=m.BRIDGE; n=b.MANUAL
 script=n.PREAMBLE+n.NATIVE.transpile(n.NATIVE.OWNER_SOURCE.read_text())+n.NATIVE.transpile(n.NATIVE.SOURCE.read_text())+m.COLLECTOR.transpile(m.COLLECTOR.SOURCE.read_text())+n.transpile(n.SOURCE.read_text())+n.transpile(n.PROBE.read_text())+b.transpile(b.SOURCE.read_text())+b.FIXTURE+C.program(C.POLICY.read_text(),C.ADAPTER.read_text())+C.transpile(source,'TravelerNextDestination')
 script+=r'''
reset();twoGoals();const a=makeManualSelection();a.open(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);
const handlers={OnPlannerDescribeManualSelection,OnPlannerBeginManualSelection,OnPlannerReadManualSelection,OnPlannerAddManualSelection};
function send(c){handlers[c.event](...c.args);assert.equal(a.accept(publications.at(-1).data).applied,true);}
const catalogue=a.beginCatalogue(1);assert.equal(a.acceptCatalogue(catalogueRequest(catalogue.requestId,catalogue.context)).applied,true);
send(a.describe(2));send(a.beginEmpty(3,false));send(a.add(4,'quest:q','journal:b'));send(a.add(5,'quest:q','journal:a'));
const policy=new TravelerRouteCandidateAdapter(),next=new TravelerNextDestination();
const settings={informationScope:0,respectLevels:true,includeRevealedLocations:false,geraltLevel:10,levelMargin:5};
function pick(){return next.select(policy.project(a,settings,[],true));}
assert.equal(pick().destination.id,'journal:b');
statuses.set(entries.get('b'),JS_Success);send(a.read(6));assert.equal(pick().destination.id,'journal:a');assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:b','journal:a']);
statuses.set(entries.get('b'),JS_Failed);send(a.read(7));assert.equal(pick().destination.id,'journal:a');assert.equal(pick().skippedUnavailable,1);assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:b','journal:a']);
statuses.set(entries.get('b'),JS_Active);send(a.read(8));assert.equal(pick().destination.id,'journal:b');
a.close();assert.equal(pick().applied,false);assert.ok(!calls.includes('GetTrackedQuest'));console.log('PASS actual WS progress -> manual read -> candidate policy -> completion-aware destination');
'''
 return C.execute(script)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');args=p.parse_args();source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 r=pipeline(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if args.mutations:
  mutations=[('completed not skipped',source.replace('if(row.completed) {completedCount++;continue;}','if(false) {completedCount++;continue;}')),('unavailable guidance blocked',source.replace('if(!row.available) {unavailableCount++;continue;}','if(!row.available) {outcome="blocked";break;}')),('conditional auto-selected',source.replace('if(row.conditional) {outcome="choice_required";break;}','if(false) {outcome="choice_required";break;}').replace('if(!row.selectable)','if(!row.selectable && !row.conditional)')),('tail invalid row ignored',source.replace('return fail("invalid_row");','continue;')),('pair collision admitted',source.replace('if(seen["$"+questId]["$"+id]===true)','if(false)')),('native navigation falsely claimed',source.replace('optimized:false,canNavigate:false','optimized:false,canNavigate:true'))]
  for name,changed in mutations:
   assert changed!=source;r=run(changed);assert r.returncode!=0 and 'FAIL ' in r.stdout and 'SyntaxError' not in r.stderr,name;print('PASS mutation detects',name)
 print('SOURCE SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest())
if __name__=='__main__':main()

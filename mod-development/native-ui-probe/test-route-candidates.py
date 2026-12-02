#!/usr/bin/env python3
"""Actual AS3 policy/adapter with actual collector/store/bridge pipeline.
Syntax lowering checks control flow, not AVM2/native game or policy evidence truth.
"""
import argparse, hashlib, importlib.util, re, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
POLICY=ROOT/'source/TravelerRouteEligibility.as'
ADAPTER=ROOT/'source/TravelerRouteCandidateAdapter.as'
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
M=load('candidate_manual',ROOT/'test-manual-selection-adapter.py')
def transpile(source,name):
 start=source.index('{',source.index('public final class '+name));body=source[start+1:source.rfind('}')].rstrip();assert body.endswith('}');body=body[:-1]
 methods=re.findall(r'public function (\w+)\(',body);methods.remove(name)
 body=re.sub(r'/\*.*?\*/','',body,flags=re.S).replace('super();','/* Object.super boundary */')
 body=re.sub(r'\b(public|private)\s+(?=(?:function|var)\b)','',body)
 body=re.sub(r':(?:void|Boolean|String|Number|Object|Array|int|TravelerManualSelection|TravelerRouteEligibility)(?=[\s,)=;{])','',body)
 body=re.sub(r'(\w+(?:\.\w+)*) is Array',r'Array.isArray(\1)',body)
 return 'function '+name+'(){\n'+body+'\n'+name+'();return {'+','.join(methods)+'};}\n'
FIXTURES=r'''
const assert=require('node:assert/strict');let passed=0,failed=0;
function test(name,fn){try{fn();passed++;console.log('PASS',name);}catch(e){failed++;console.log('FAIL',name,e.stack);}}
function settings(extra={}){return {informationScope:0,respectLevels:true,includeRevealedLocations:false,geraltLevel:10,levelMargin:5,...extra};}
function facts(extra={}){return {activityLevel:null,activityLevelVerified:false,transitLevel:null,transitLevelVerified:false,prerequisiteState:'unknown',forcedState:'unknown',...extra};}
function nativeRow(extra={}){return {available:true,completed:false,acquired:true,revealedOnly:false,mutuallyExclusive:false,...extra};}
function project(a,s=settings(),f=[],manual=false){return new TravelerRouteCandidateAdapter().project(a,s,f,manual);}
function proof(a,id='a',extra={}){const v=a.getView();return {questId:'quest:q',id:'journal:'+id,owner:v.owner,generation:v.bindingGeneration,catalogueRequestId:v.known.requestId,catalogueContext:v.known.context,sourceReference:'owned-audited-fixture:policy',...facts(),...extra};}
'''
TESTS=FIXTURES+M.FIXTURE+r'''
test('unknown acquired current objective stays candidate with no fake safety',()=>{const r=new TravelerRouteEligibility().evaluate(nativeRow(),settings(),facts());assert.equal(r.candidateIncluded,true);assert.equal(r.activityLevelStatus,'unknown');assert.equal(r.prerequisiteState,'unknown');assert.equal(r.dependencyCertified,false);assert.equal(r.canNavigate,false);});
test('level margin is inclusive and above margin only postpones activity',()=>{const p=new TravelerRouteEligibility();for(const [level,included] of [[15,true],[16,false]]){const r=p.evaluate(nativeRow(),settings(),facts({activityLevel:level,activityLevelVerified:true}));assert.equal(r.candidateIncluded,included);assert.equal(r.postponed,!included);}assert.equal(p.evaluate(nativeRow(),settings({respectLevels:false}),facts({activityLevel:99,activityLevelVerified:true})).candidateIncluded,true);});
test('unknown player level does not become zero or exclude known activity',()=>{const r=new TravelerRouteEligibility().evaluate(nativeRow(),settings({geraltLevel:null}),facts({activityLevel:50,activityLevelVerified:true}));assert.equal(r.candidateIncluded,true);assert.equal(r.activityLevelStatus,'unknown');});
test('above margin incidental transit does not alter candidate or impose detour',()=>{const r=new TravelerRouteEligibility().evaluate(nativeRow(),settings(),facts({transitLevel:100,transitLevelVerified:true}));assert.equal(r.candidateIncluded,true);assert.equal(r.transitRisk,'above_margin');assert.equal(r.transitChangesEligibility,false);});
test('known actual constraints block even with ignored activity levels',()=>{const p=new TravelerRouteEligibility();for(const f of [{prerequisiteState:'blocked'},{forcedState:'blocked'}]){const r=p.evaluate(nativeRow(),settings({respectLevels:false}),facts(f));assert.equal(r.candidateIncluded,false);assert.equal(r.reason,'verified_constraint_blocked');}});
test('optional reveal and acquisition remain distinct',()=>{const p=new TravelerRouteEligibility(),row=nativeRow({acquired:false,revealedOnly:true});assert.equal(p.evaluate(row,settings(),facts()).candidateIncluded,false);assert.equal(p.evaluate(row,settings({includeRevealedLocations:true}),facts()).candidateIncluded,true);assert.equal(p.evaluate(nativeRow({acquired:false}),settings({includeRevealedLocations:true}),facts()).candidateIncluded,false);});
test('manual ordering and information scope are separate axes',()=>{const p=new TravelerRouteEligibility();assert.equal(p.evaluate(nativeRow({acquired:false}),settings({informationScope:1}),facts()).candidateIncluded,true);const a=ready();addOne(a,'b');addOne(a,'a',5,[stop('b'),stop('a')]);const r=project(a,settings({informationScope:1}),[],true);assert.equal(r.mode,'manual');assert.equal(r.fullCatalogue,false);assert.deepEqual(r.rows.map(x=>x.id),['journal:b','journal:a']);assert.equal(new TravelerRouteCandidateAdapter().project(a,settings(),[],1).applied,false);});
test('native inactive and completed goals are not automatic actions',()=>{const p=new TravelerRouteEligibility();for(const row of [nativeRow({available:false}),nativeRow({completed:true})])assert.equal(p.evaluate(row,settings(),facts()).candidateIncluded,false);});
test('mutual exclusion remains conditional and not automatically mandatory',()=>{const r=new TravelerRouteEligibility().evaluate(nativeRow({mutuallyExclusive:true}),settings(),facts());assert.equal(r.candidateIncluded,true);assert.equal(r.conditional,true);assert.equal(r.automaticSelectable,false);});
test('known stage readiness does not certify safe mission interruption',()=>{const r=new TravelerRouteEligibility().evaluate(nativeRow(),settings(),facts({prerequisiteState:'met',forcedState:'ready'}));assert.equal(r.dependencyCertified,true);assert.equal(r.stageConstraintsKnown,true);assert.equal(r.interruptionCertified,false);assert.equal(r.canNavigate,false);});
test('strict policy primitives reject coercion and fabricated level zero',()=>{const p=new TravelerRouteEligibility();for(const patch of [{geraltLevel:0},{geraltLevel:'10'},{respectLevels:'true'},{levelMargin:101},{levelMargin:1.5},{includeRevealedLocations:1},{informationScope:'1'},{geraltLevel:NaN}])assert.equal(p.evaluate(nativeRow(),settings(patch),facts()).applied,false);for(const patch of [{activityLevel:1},{activityLevel:0,activityLevelVerified:true},{transitLevel:Infinity,transitLevelVerified:true},{prerequisiteState:[]},{forcedState:'safe'}])assert.equal(p.evaluate(nativeRow(),settings(),facts(patch)).applied,false);});
test('actual fresh Known goals project without implicit Selected begin',()=>{const a=setup();known(a);const r=project(a);assert.equal(r.applied,true);assert.deepEqual(r.rows.map(x=>x.id),['journal:a','journal:b']);assert.equal(r.nextCandidate,'journal:a');assert.equal(a.getView().initialized,null);assert.equal(r.optimized,false);});
test('no pin preserves acquired candidate and unknown location',()=>{const a=setup(),goals=[{...goal('a'),hasPin:false}];known(a,1,goals);const r=project(a);assert.equal(r.rows[0].candidateIncluded,true);assert.equal(r.rows[0].hasNativePin,false);assert.equal(r.rows[0].locationVerified,false);assert.equal(r.canNavigate,false);});
test('manual native order retained, completed guidance skips without reorder',()=>{const a=ready();addOne(a,'b');addOne(a,'a',5,[stop('b'),stop('a')]);const read=a.read(6);a.accept(reply(a,read,[stop('b','q','completed'),stop('a')]));const before=a.getView();const r=project(a,settings(),[],true);assert.deepEqual(r.rows.map(x=>x.id),['journal:b','journal:a']);assert.equal(r.rows[0].completed,true);assert.equal(r.nextCandidate,'journal:a');assert.equal(a.getView().revision,before.revision);});
test('unavailable first unfinished manual stop cannot be silently skipped',()=>{const a=ready();addOne(a,'a');addOne(a,'b',5,[stop('a'),stop('b')]);const read=a.read(6);a.accept(reply(a,read,[stop('a','q','failed'),stop('b')]));const r=project(a,settings(),[],true);assert.deepEqual(r.rows.map(x=>x.id),['journal:a','journal:b']);assert.equal(r.nextCandidate,'');});
test('hard manual activity retained in place and cannot redirect to later easy stop',()=>{const a=ready();addOne(a);addOne(a,'b',5,[stop('a'),stop('b')]);const r=project(a,settings(),[proof(a,'a',{activityLevel:30,activityLevelVerified:true})],true);assert.deepEqual(r.rows.map(x=>x.id),['journal:a','journal:b']);assert.equal(r.rows[0].postponed,true);assert.equal(r.nextCandidate,'');});
test('foreign stale duplicate metadata cannot contaminate projection',()=>{const a=ready();for(const patch of [{owner:'foreign'},{generation:2},{catalogueRequestId:2},{catalogueContext:'foreign'},{sourceReference:''},{id:'journal:unknown'}])assert.equal(project(a,settings(),[proof(a,'a',patch)]).applied,false);assert.equal(project(a,settings(),[proof(a),proof(a)]).reason,'duplicate_metadata');});
test('read-only result arrays cannot mutate native membership or policy',()=>{const a=ready();addOne(a);const r=project(a,settings(),[],true);r.rows[0].id='bad';r.rows.pop();assert.deepEqual(project(a,settings(),[],true).rows.map(x=>x.id),['journal:a']);});
test('closed refreshed or incomplete catalogue gives no stale candidates',()=>{const a=ready();a.close();assert.equal(project(a).applied,false);const b=ready();const q=b.beginCatalogue(4);assert.equal(project(b).applied,false);b.failCatalogue(q.requestId,q.context);assert.equal(project(b).applied,false);});
test('pending Selected write hides manual candidates but fresh Known remains browsable',()=>{const a=ready();a.add(4,'quest:q','journal:a');assert.equal(project(a,settings(),[],true).reason,'fresh_selection_required');assert.equal(project(a).applied,true);});
test('metadata getter closing owner is fenced before output publication',()=>{const a=ready(),f=proof(a);Object.defineProperty(f,'activityLevel',{get(){a.close();return null;}});assert.equal(project(a,settings(),[f]).reason,'superseded_projection');});
test('exact native opaque names and delimiter pairs survive identity join',()=>{const a=setup(),id="Ciri's | : 東京 😀";known(a,1,[goal(id)]);const r=project(a);assert.equal(r.rows[0].id,'journal:'+id);assert.equal(r.rows[0].questId,'quest:q');});
test('maximum catalogue is bounded and never truncated at manual64',()=>{const a=setup();known(a,1,Array.from({length:4096},(_,i)=>goal('n'+i)));const r=project(a);assert.equal(r.rows.length,4096);assert.equal(r.rows[4095].id,'journal:n4095');assert.equal(project(a,settings(),Array.from({length:4097},()=>proof(a,'n0'))).applied,false);});
if(failed)process.exit(1);console.log(passed+' route candidate checks passed');
'''
def execute(program):return M.execute(program)
def program(policy,adapter):return M.BROWSER.transpile(M.BROWSER.SOURCE.read_text())+M.transpile(M.SOURCE.read_text())+transpile(policy,'TravelerRouteEligibility')+transpile(adapter,'TravelerRouteCandidateAdapter')
def pipeline(policy,adapter):
 b=M.BRIDGE;m=b.MANUAL
 src=(m.PREAMBLE+m.NATIVE.transpile(m.NATIVE.OWNER_SOURCE.read_text())+m.NATIVE.transpile(m.NATIVE.SOURCE.read_text())+M.COLLECTOR.transpile(M.COLLECTOR.SOURCE.read_text())+m.transpile(m.SOURCE.read_text())+m.transpile(m.PROBE.read_text())+b.transpile(b.SOURCE.read_text())+b.FIXTURE+program(policy,adapter))
 src+=r'''
reset();twoGoals();const a=makeManualSelection();a.open(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);
const handlers={OnPlannerDescribeManualSelection,OnPlannerBeginManualSelection,OnPlannerReadManualSelection,OnPlannerAddManualSelection,OnPlannerMoveManualSelection};
function send(c){handlers[c.event](...c.args);assert.equal(a.accept(publications.at(-1).data).applied,true);}
const c=a.beginCatalogue(1);assert.equal(a.acceptCatalogue(catalogueRequest(c.requestId,c.context)).applied,true);
send(a.describe(2));send(a.beginEmpty(3,false));send(a.add(4,'quest:q','journal:a'));send(a.add(5,'quest:q','journal:b'));send(a.move(6,'quest:q','journal:a',1));
const p=new TravelerRouteCandidateAdapter(),s={informationScope:0,respectLevels:true,includeRevealedLocations:false,geraltLevel:10,levelMargin:5};
const projected=p.project(a,s,[],true);assert.equal(projected.applied,true);assert.deepEqual(projected.rows.map(x=>x.id),['journal:b','journal:a']);assert.equal(projected.nextCandidate,'journal:b');assert.ok(projected.rows.every(x=>x.prerequisiteState==='unknown'&&x.activityLevelStatus==='unknown'&&!x.canNavigate));
statuses.set(entries.get('b'),JS_Success);send(a.read(7));assert.equal(p.project(a,s,[],true).nextCandidate,'journal:a');assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:b','journal:a']);
statuses.set(entries.get('b'),JS_Active);send(a.read(8));assert.equal(p.project(a,s,[],true).nextCandidate,'journal:b');
assert.ok(!calls.includes('GetTrackedQuest'));console.log('PASS actual WS catalogue/store/bridge to AS3 manual selection and route policy');
'''
 return execute(src)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--mutations',action='store_true');args=ap.parse_args();p=POLICY.read_text();a=ADAPTER.read_text()
 for r in [execute(program(p,a)+TESTS),pipeline(p,a)]:
  print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if args.mutations:
  mutations=[('unknown goals excluded',p.replace('&& knowledge && !blocked','&& knowledge && evidence.prerequisiteState == "met" && !blocked'),a),('strict margin changed',p.replace('evidence.activityLevel <= Number','evidence.activityLevel < Number'),a),('transit wrongly postpones',p.replace('settings.respectLevels && !suitable','settings.respectLevels && (!suitable || evidence.transitLevel > 15)'),a),('manual skip blocked',p,a.replace('reachedFirst = true;','reachedFirst = decision.automaticSelectable;')),('metadata context ignored',p,a.replace('item.catalogueContext !== current.known.context','false')),('final owner fence removed',p,a.replace('if (!same(source, current, manual))','if (false)')),('conditional blindly mandatory',p.replace('candidate && !row.mutuallyExclusive','candidate'),a)]
  for name,mp,ma in mutations:
   assert mp!=p or ma!=a,name;r=execute(program(mp,ma)+TESTS);assert r.returncode!=0 and 'FAIL ' in r.stdout and 'SyntaxError' not in r.stderr,name;print('PASS mutation detects',name)
 for f in [POLICY,ADAPTER]:print(f.name,hashlib.sha256(f.read_bytes()).hexdigest())
if __name__=='__main__':main()

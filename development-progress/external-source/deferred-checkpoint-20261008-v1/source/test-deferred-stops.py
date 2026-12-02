#!/usr/bin/env python3
"""Execute actual activity-deferral AS plus the real native policy pipeline.
Native progress/region evidence are explicit fixtures, not detected game visits.
"""
import argparse,hashlib,importlib.util,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/TravelerDeferredStops.as'
spec=importlib.util.spec_from_file_location('deferred_next',ROOT/'test-next-destination.py')
N=importlib.util.module_from_spec(spec);spec.loader.exec_module(N)
def transpile(source):
    return re.sub(r'\bint\(', 'Math.trunc(', N.C.transpile(source,'TravelerDeferredStops').replace(':TravelerNextDestination',''))
def program(source):return N.C.transpile(N.SOURCE.read_text(),'TravelerNextDestination')+transpile(source)
TESTS=r'''
const assert=require('node:assert/strict');let passed=0,failed=0;
function test(name,fn){try{fn();passed++;console.log('PASS',name);}catch(e){failed++;console.log('FAIL',name,e.stack);}}
function row(id,extra={}){return {questId:'quest:q',id:'journal:'+id,completed:false,nativeAvailable:true,postponed:false,conditional:false,automaticSelectable:true,reason:'candidate',...extra};}
function snap(sequence=1,extra={}){return {runOwner:'declared-run:a',loadSerial:1,sequence,projection:{applied:true,mode:'manual',rows:[row('a'),row('b'),row('c')]},playerLevel:10,regionVisits:[],constraints:[],...extra};}
function setup(extra={}){const d=new TravelerDeferredStops();assert.equal(d.start('declared-run:a',1).applied,true);assert.equal(d.refresh(snap(1,extra)).applied,true);return d;}
function defer(d,id='a',condition='manual',questId='quest:q'){const v=d.getView();return d.deferActivity(questId,'journal:'+id,condition,v.sequence,v.revision);}
function guidance(d){const v=d.getView();return d.guidance(v.sequence,v.revision);}
function fact(id='a',extra={}){return {questId:'quest:q',id:'journal:'+id,prerequisite:'clear',forced:'interruptible',regionId:null,regionVerified:false,sourceReference:'audited-fixture:constraints',...extra};}
function region(serial,id='region:Novigrad'){return {regionId:id,visitSerial:serial,sourceReference:'audited-native-visit-fixture'};}
test('activity deferral skips guidance only and preserves exact membership/order/status',()=>{const d=setup();assert.equal(defer(d).applied,true);const r=guidance(d);assert.deepEqual(r.rows.map(x=>x.id),['journal:a','journal:b','journal:c']);assert.equal(r.rows[0].completed,false);assert.equal(r.rows[0].nativeAvailable,true);assert.equal(r.rows[0].deferred,true);assert.deepEqual(r.destination,{questId:'quest:q',id:'journal:b',orderIndex:1});assert.equal(r.gameFactsChanged,false);assert.equal(r.manualOrderPreserved,true);assert.equal(r.canNavigate,false);assert.equal(r.optimized,false);});
test('unknown prerequisites can defer but remain explicitly unknown and uncertified',()=>{const d=setup();const r=defer(d);assert.equal(r.constraintCoverage,'unknown');const g=guidance(d);assert.equal(g.unknownConstraintCount,1);assert.equal(g.rows[0].constraintsUnknown,true);assert.equal(g.dependencyCertified,false);assert.equal(g.destination.id,'journal:b');});
test('verified forced/prerequisite conflicts reject without deleting current metadata',()=>{for(const f of [fact('a',{forced:'required'}),fact('a',{prerequisite:'conflict'})]){const d=setup({constraints:[f]});const before=d.getView();assert.equal(defer(d).reason,'verified_constraint_conflict');assert.deepEqual(d.getView(),before);assert.equal(guidance(d).destination.id,'journal:a');}});
test('new verified conflict prevents an old deferral from suppressing the barrier',()=>{const d=setup();defer(d);assert.equal(d.refresh(snap(2,{constraints:[fact('a',{forced:'required'})]})).applied,true);const r=guidance(d);assert.equal(r.destination,null);assert.equal(r.reason,'verified_constraint_blocked');assert.equal(r.rows[0].constraintConflict,true);assert.equal(r.rows[0].skippedForGuidance,false);});
test('conditional choice cannot be deferred as a safe mandatory bypass',()=>{const d=setup({projection:{applied:true,mode:'manual',rows:[row('a',{conditional:true,automaticSelectable:false}),row('b')]}});assert.equal(defer(d).reason,'choice_required');assert.equal(guidance(d).reason,'choice_required');});
test('next player level restores only after actual greater known level',()=>{const d=setup();defer(d,'a','next_level');d.refresh(snap(2,{playerLevel:10}));assert.equal(guidance(d).destination.id,'journal:b');d.refresh(snap(3,{playerLevel:null}));assert.equal(guidance(d).destination.id,'journal:b');const r=d.refresh(snap(4,{playerLevel:11}));assert.equal(r.restored,1);assert.equal(guidance(d).destination.id,'journal:a');assert.equal(d.getView().records.length,0);});
test('unknown initial level cannot create a fabricated next-level rule',()=>{const d=setup({playerLevel:null});assert.equal(defer(d,'a','next_level').reason,'player_level_unknown');assert.equal(d.getView().records.length,0);});
test('region return needs verified exact activity-region and visit serial, not world name',()=>{const d=setup({regionVisits:[region(7)],constraints:[fact('a',{regionId:'region:Novigrad',regionVerified:true})]});assert.equal(defer(d,'a','next_region_visit').applied,true);d.refresh(snap(2,{worldName:'novigrad',regionVisits:[region(7)],constraints:[fact('a',{regionId:'region:Novigrad',regionVerified:true})]}));assert.equal(guidance(d).destination.id,'journal:b');d.refresh(snap(3,{regionVisits:[region(99,'region:Skellige')]}));assert.equal(guidance(d).destination.id,'journal:b');assert.equal(d.refresh(snap(4,{regionVisits:[region(8)]})).restored,1);assert.equal(guidance(d).destination.id,'journal:a');});
test('unknown region and regressed visit evidence fail closed',()=>{const d=setup();assert.equal(defer(d,'a','next_region_visit').reason,'verified_region_visit_required');const e=setup({regionVisits:[region(9)]});const before=e.getView();assert.equal(e.refresh(snap(2,{regionVisits:[region(8)]})).reason,'region_visit_regressed');assert.deepEqual(e.getView(),before);});
test('explicit manual restoration remains possible and no elapsed snapshot auto-restores it',()=>{const d=setup();defer(d);d.refresh(snap(2,{playerLevel:99,regionVisits:[region(100)]}));assert.equal(guidance(d).destination.id,'journal:b');let v=d.getView();assert.equal(d.restoreActivity('quest:q','journal:a',v.sequence,v.revision).applied,true);assert.equal(guidance(d).destination.id,'journal:a');});
test('completion and later native failure do not become deferral or reorder history',()=>{const d=setup();defer(d);d.refresh(snap(2,{projection:{applied:true,mode:'manual',rows:[row('a',{completed:true,automaticSelectable:false,reason:'completed'}),row('b')]}}));let r=guidance(d);assert.equal(r.rows[0].completed,true);assert.equal(r.rows[0].deferred,true);assert.equal(r.rows[0].skippedForGuidance,false);assert.equal(r.destination.id,'journal:b');d.refresh(snap(3,{projection:{applied:true,mode:'manual',rows:[row('a',{nativeAvailable:false,automaticSelectable:false,reason:'native_unavailable'}),row('b')]}}));r=guidance(d);assert.equal(r.rows[0].nativeAvailable,false);assert.equal(r.rows[0].deferred,true);assert.equal(r.destination.id,'journal:b');});
test('cutoff warning objects stay entirely outside deferral filtering',()=>{const warnings=[{id:'loss-of-content:unfinished-a',questId:'quest:q',idOfActivity:'journal:a',verified:true}];const s=snap(1,{warnings}),before=JSON.stringify(s);const d=setup(s);defer(d);assert.equal(guidance(d).warningsUnaffected,true);assert.equal(JSON.stringify(s),before);assert.equal(warnings.length,1);});
test('foreign owner/load and old sequence never adopt a different save metadata',()=>{const d=setup();defer(d);for(const s of [snap(2,{runOwner:'other-run'}),snap(2,{loadSerial:2}),snap(1),snap(0)]){const before=d.getView();assert.equal(d.refresh(s).applied,false);assert.deepEqual(d.getView(),before);}assert.equal(d.getView().persistenceVerified,false);});
test('stale revision/sequence and explicit invalidation prevent commands or guidance',()=>{const d=setup(),v=d.getView();defer(d);assert.equal(d.deferActivity('quest:q','journal:b','manual',v.sequence,v.revision).reason,'stale_context');assert.equal(d.guidance(v.sequence,v.revision).applied,false);d.invalidate();assert.equal(guidance(d).applied,false);assert.equal(defer(d,'b').applied,false);assert.equal(d.getView().records.length,1);});
test('exact opaque pair identity preserves Unicode/control/delimiter collision',()=>{const a=row("Ciri's | : 東京 😀\u0001",{questId:'quest:STORY | journal:b'}),b=row("b|journal:Ciri's | : 東京 😀\u0001",{questId:'quest:STORY'});const d=setup({projection:{applied:true,mode:'manual',rows:[a,b]}});assert.equal(d.deferActivity(a.questId,a.id,'manual',1,d.getView().revision).applied,true);const r=guidance(d);assert.equal(r.destination.id,b.id);assert.equal(r.destination.questId,b.questId);assert.equal(r.rows[0].id,a.id);});
test('failed duplicate/malformed tail snapshot does not mutate earlier deferrals',()=>{const d=setup();defer(d);for(const projection of [{applied:true,mode:'manual',rows:[row('a'),row('a')]},{applied:true,mode:'manual',rows:[row('a'),row('b',{completed:'false'})]}]){const before=d.getView();assert.equal(d.refresh(snap(2,{projection})).applied,false);assert.deepEqual(d.getView(),before);}});
test('constraints and visit evidence are bounded exact nonduplicated and not inferred',()=>{const d=setup();for(const extra of [{constraints:[fact(),fact()]},{constraints:[fact('unknown')]},{constraints:[fact('a',{forced:'safe'})]},{constraints:[fact('a',{regionVerified:1})]},{constraints:[fact('a',{sourceReference:''})]},{regionVisits:[region(1),region(1)]},{regionVisits:[region(-1)]},{playerLevel:NaN}]){const before=d.getView();assert.equal(d.refresh(snap(2,extra)).applied,false);assert.deepEqual(d.getView(),before);}});
test('maximum64 deferrals independent of4096 Known projection bound',()=>{const rows=Array.from({length:65},(_,i)=>row('s'+i));const d=setup({projection:{applied:true,mode:'automatic_candidates',rows}});for(let i=0;i<64;i++)assert.equal(defer(d,'s'+i).applied,true);assert.equal(defer(d,'s64').reason,'deferral_capacity');const v=d.getView();d.restoreActivity('quest:q','journal:s0',v.sequence,v.revision);assert.equal(defer(d,'s64').applied,true);assert.equal(guidance(d).destination.id,'journal:s0');});
test('returned objects and supplied snapshots cannot edit core metadata',()=>{const s=snap(),d=setup(s);defer(d);s.projection.rows[0].id='bad';s.playerLevel=99;let v=d.getView();v.records[0].id='bad';v.records.pop();let g=guidance(d);g.rows[0].id='bad';g.destination.id='bad';assert.equal(d.getView().records[0].id,'journal:a');assert.equal(guidance(d).destination.id,'journal:b');});
test('reentrant snapshot getter invalidation cannot commit stale copied rows',()=>{const d=setup();defer(d);const before=d.getView(),s=snap(2);Object.defineProperty(s,'loadSerial',{get(){d.invalidate();return 1;}});assert.equal(d.refresh(s).applied,false);assert.equal(d.getView().sequence,before.sequence);assert.equal(d.getView().records[0].id,'journal:a');assert.equal(d.getView().ready,false);});
test('getters appending projection/visit/constraint arrays cannot extend bounded work or commit',()=>{for(const kind of ['rows','visits','facts']){const d=setup(),s=snap(2),before=d.getView();let reads=0,appendedReads=0;
 if(kind==='rows'){Object.defineProperty(s.projection.rows[0],'questId',{get(){reads++;const extra=row('extra'+reads);Object.defineProperty(extra,'id',{get(){appendedReads++;return 'journal:extra';}});s.projection.rows.push(extra);return 'quest:q';}});}
 if(kind==='visits'){s.regionVisits=[region(1)];Object.defineProperty(s.regionVisits[0],'regionId',{get(){reads++;const extra=region(1,'extra'+reads);Object.defineProperty(extra,'visitSerial',{get(){appendedReads++;return 1;}});s.regionVisits.push(extra);return 'region:Novigrad';}});}
 if(kind==='facts'){s.constraints=[fact()];Object.defineProperty(s.constraints[0],'questId',{get(){reads++;const extra=fact('b');Object.defineProperty(extra,'sourceReference',{get(){appendedReads++;return 'fixture';}});s.constraints.push(extra);return 'quest:q';}});}
 assert.equal(d.refresh(s).applied,false,kind);assert.equal(reads,1,kind);assert.equal(appendedReads,0,kind);assert.deepEqual(d.getView(),before,kind);
}});
test('region serial regression stays rejected after missing-progress snapshots',()=>{const d=setup({regionVisits:[region(9)]});assert.equal(d.refresh(snap(2,{regionVisits:[]})).applied,true);const before=d.getView();assert.equal(d.refresh(snap(3,{regionVisits:[region(8)]})).reason,'region_visit_regressed');assert.deepEqual(d.getView(),before);});
test('grouped visit actions are not invented from native objective order or map world',()=>{const d=setup({worldName:'novigrad'});assert.equal(d.getView().groupedVisitsSupported,false);assert.equal(typeof d.deferVisit,'undefined');assert.equal(defer(d,'a','next_region_visit').reason,'verified_region_visit_required');});
if(failed)process.exit(1);console.log(passed+' actual activity-deferral source cases passed');
'''
def run(source):return N.C.execute(program(source)+TESTS)
def pipeline(source):
    # Execute the existing actual-source native progression -> policy pipeline,
    # replacing its final pass statement with a consumer of those actual rows.
    original=N.C.execute
    try:
        captured=[]
        N.C.execute=lambda script:captured.append(script)
        N.pipeline(N.SOURCE.read_text())
    finally:N.C.execute=original
    script=captured[0]+transpile(source)+r'''
const deferred=new TravelerDeferredStops();deferred.start('explicit-test-run',1);
const live=policy.project(a,settings,[],true); // Previous pipeline closes a; reopen a fresh exact native catalogue/list below.
a.open(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);
const refreshed=a.beginCatalogue(20);assert.equal(a.acceptCatalogue(catalogueRequest(refreshed.requestId,refreshed.context)).applied,true);
send(a.describe(21));send(a.read(22));
function update(token,level){return deferred.refresh({runOwner:'explicit-test-run',loadSerial:1,sequence:token,projection:policy.project(a,settings,[],true),playerLevel:level,regionVisits:[],constraints:[]});}
assert.equal(update(1,10).applied,true);let v=deferred.getView();assert.equal(deferred.deferActivity('quest:q','journal:b','next_level',v.sequence,v.revision).applied,true);
v=deferred.getView();assert.equal(deferred.guidance(v.sequence,v.revision).destination.id,'journal:a');assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:b','journal:a']);
statuses.set(entries.get('a'),JS_Success);send(a.read(23));assert.equal(update(2,10).applied,true);v=deferred.getView();assert.equal(deferred.guidance(v.sequence,v.revision).destination,null);
assert.equal(update(3,11).restored,1);v=deferred.getView();assert.equal(deferred.guidance(v.sequence,v.revision).destination.id,'journal:b');
assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:b','journal:a']);assert.ok(!calls.includes('GetTrackedQuest'));console.log('PASS actual native collector/store/bridge -> manual policy -> activity deferral -> original destination selector');
'''
    return original(script)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');args=p.parse_args();source=SOURCE.read_text()
    for result in (run(source),pipeline(source)):
        print(result.stdout,end='');print(result.stderr,end='');assert result.returncode==0
    if args.mutations:
        mutations=[('completion inferred from deferral','completed:row.completed,nativeAvailable:row.nativeAvailable,\n                    deferred:deferred','completed:deferred,nativeAvailable:row.nativeAvailable,\n                    deferred:deferred'),
            ('level return prematurely at same level','nextLevel>value.level','nextLevel>=value.level'),
            ('region visit auto-return on unrelated region','visit(nextVisits,value.regionId)','nextVisits.length?nextVisits[0]:null'),
            ('manual restore ignored','records.splice(at,1);revision++;','revision++;'),
            ('known forced conflict swallowed','fact.forced===\"required\"','false'),
            ('old load adopted','snapshot.loadSerial!==loadSerial || !positive','false || !positive'),
            ('stale command revision ignored','expectedRevision===revision','true'),
            ('final reentry fence omitted','revision!==before || finalOwner!==owner','false || finalOwner!==owner'),
            ('bounded captured row loop replaced by live length','i<rowCount','i<projectionRows.length'),
            ('unsafe navigation claimed','optimized:false,canNavigate:false,persistenceVerified:false','optimized:false,canNavigate:true,persistenceVerified:false')]
        for name,old,new in mutations:
            assert old in source,name;changed=source.replace(old,new)
            if name=='old load adopted':changed=changed.replace('finalLoad!==loadSerial','false')
            result=run(changed);assert result.returncode!=0 and 'FAIL 'in result.stdout and 'SyntaxError'not in result.stderr,name;print('PASS mutation detects',name)
    print('SOURCE SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest());print('Native deferral/persistence/visit detection verified: false')
if __name__=='__main__':main()

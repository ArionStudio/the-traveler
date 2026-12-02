#!/usr/bin/env python3
"""Actual owned AS3 browser control flow with syntax-only Node translation.
No AVM2/game/UI, save identity, focus, deployment or persistence proof.
"""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source/TravelerJournalBrowser.as"


def transpile(source):
    start = source.index('{', source.index('public final class TravelerJournalBrowser'))
    body = source[start + 1:source.rfind('}')].rstrip()
    assert body.endswith('}')
    body = body[:-1]
    public = re.findall(r'public function (\w+)\(', body)
    body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
    body = re.sub(r'\b(public|private)\s+(?=(?:function|var)\b)', '', body)
    body = re.sub(r':(?:void|Boolean|String|Number|Object|Array|int|uint)(?=[\s,)=;\{])', '', body)
    body = re.sub(r'(\w+(?:\.\w+)*) is Array', r'Array.isArray(\1)', body)
    assert not re.search(r'\b(?:public|private|package|is)\b', re.sub(r'//[^\n]*', '', body))
    return 'function int(value){return value|0;}\nfunction makeBrowser(){\n' + body + '\nreturn {' + ','.join(public) + '};\n}\n'


FIXTURES = r'''
function setup(){const b=makeBrowser();assert.equal(b.open('run:one',1).applied,true);return b;}
function goal(id,quest='one',state='active',parent='active',extra={}){
 return {id:'journal:'+id,questId:'quest:'+quest,title:'PL: '+id,state,nativeStatus:{active:1,completed:2,failed:3}[state],
 completed:state==='completed',nativeActive:state==='active',eligible:state==='active'&&parent==='active',hasPin:true,mutuallyExclusive:false,dependencyCoverage:'unknown',...extra};
}
function envelope(b,objectives=[goal('a'),goal('b','two')],extra={}){
 const v=b.getView();return {schemaVersion:1,requestId:v.requestId,context:v.context,scope:'activated_quests_revealed_objectives',dependencyCoverage:'unknown',eligibilityMeaning:'native_active_only',maxQuests:256,maxObjectives:4096,complete:true,reason:'',
 quests:[{id:'quest:one',title:'Zadanie pierwsze',state:'active',nativeStatus:1},{id:'quest:two',title:'Zadanie drugie',state:'active',nativeStatus:1}],objectives,...extra};
}
function refresh(b,objectives,nonce=1,extra={}){assert.equal(b.beginRefresh(nonce).applied,true);return b.acceptSnapshot(envelope(b,objectives,extra));}
function detail(req,extra={}){return {schemaVersion:1,requestId:req.requestId,context:req.context,questId:req.questId,id:req.objectiveId,success:true,reason:'',questTitle:'Zadanie pierwsze',title:'Natywny cel',description:'Zażółć gęślą jaźń. 原文 <br> العربية',state:'active',questState:'active',nativeStatus:1,hasPin:true,tracked:false,focusRequested:false,focusSubmitted:false,...extra};}
function ids(b){return b.getPage(0,16).rows.map(x=>x.id);}
'''


TESTS = r'''
const assert=require('node:assert/strict');let passed=0,failed=0;
function test(name,fn){try{fn();passed++;console.log('PASS',name);}catch(e){failed++;console.log('FAIL',name,e.stack);}}
''' + FIXTURES + r'''
test('closed helper exposes no data or native actions',()=>{const b=makeBrowser();assert.equal(b.beginRefresh(1).reason,'closed');assert.equal(b.select('quest:one','journal:a').reason,'fresh_snapshot_required');assert.deepEqual(b.getPage(0,4).rows,[]);assert.equal(b.getView().nativeFocusVerified,false);assert.equal(b.getView().itineraryChanged,false);});
test('owner and generation primitives are checked before state change',()=>{for(const owner of ['',null,42,{},'a b','x'.repeat(81)])assert.equal(makeBrowser().open(owner,1).applied,false);for(const gen of [0,-1,1.5,'1',true,NaN,Infinity,2147483648])assert.equal(makeBrowser().open('run',gen).applied,false);const b=setup();assert.equal(b.open('run:one',2).applied,true);assert.equal(b.open('run:one',1).reason,'stale_generation');assert.equal(b.getView().generation,2);});
test('all qualified objectives and parent localized titles retained',()=>{const b=setup();assert.equal(refresh(b).applied,true);assert.deepEqual(ids(b),['journal:a','journal:b']);const rows=b.getPage(0,4).rows;assert.equal(rows[1].questId,'quest:two');assert.equal(rows[1].questTitle,'Zadanie drugie');assert.equal(rows[0].title,'PL: a');assert.equal(rows[0].nativeActive,true);assert.equal(b.getView().fullQuestCoverage,false);});
test('strict nonce primitive and monotonic reuse checks survive close reopen',()=>{const b=setup();for(const n of [0,-1,1.25,'1',true,NaN,Infinity,2147483648])assert.equal(b.beginRefresh(n).applied,false);refresh(b);b.close();b.open('run:one',1);assert.equal(b.beginRefresh(1).reason,'stale_nonce');assert.equal(b.beginRefresh(2).applied,true);});
test('refresh hides stale data immediately and retains selected qualified identity',()=>{const b=setup();refresh(b);b.select('quest:two','journal:b');b.beginRefresh(2);const v=b.getView();assert.equal(v.selectedId,'journal:b');assert.equal(v.selected,null);assert.equal(v.count,null);assert.equal(v.canRequestDetails,false);assert.deepEqual(b.getPage(0,4).rows,[]);assert.equal(b.select('quest:one','journal:a').applied,false);});
test('qualified selection survives changed order counters and locale',()=>{const b=setup();refresh(b);b.select('quest:two','journal:b');refresh(b,[goal('b','two','completed','active',{title:'FR: objectif'}),goal('a')],2);const v=b.getView();assert.equal(v.selectedId,'journal:b');assert.equal(v.selectedQuestId,'quest:two');assert.equal(v.selected.state,'completed');assert.equal(v.selected.completed,true);assert.equal(v.selected.title,'FR: objectif');});
test('selection never uses objective title or unqualified id',()=>{const b=setup();refresh(b,[goal('a','one','active','active',{title:'Same'}),goal('b','two','active','active',{title:'Same'})]);assert.equal(b.select('quest:two','journal:a').reason,'unknown_selection');assert.equal(b.select('quest:one','a').reason,'invalid_selection');assert.equal(b.select('quest:two','journal:b').applied,true);});
test('empty complete query clears absent selection without pretending completion',()=>{const b=setup();refresh(b);refresh(b,[],2,{quests:[]});assert.equal(b.getView().count,0);assert.equal(b.getView().selectedId,'');assert.equal(b.getView().selected,null);});
test('foreign nonce context and types never fail newer refresh',()=>{const b=setup();b.beginRefresh(1);const old=envelope(b);b.beginRefresh(2);for(const e of [old,null,[],{...envelope(b),requestId:'2'},{...envelope(b),context:'run:other'},{...envelope(b),requestId:3}])assert.equal(b.acceptSnapshot(e).reason,'foreign_snapshot');assert.equal(b.getView().phase,'refreshing');assert.equal(b.acceptSnapshot(envelope(b)).applied,true);});
test('matching failure hides old state and stale failure cannot poison newer read',()=>{const b=setup();refresh(b);b.beginRefresh(2);const req=b.getView();b.beginRefresh(3);assert.equal(b.failRefresh(req.requestId,req.context).reason,'foreign_failure');const now=b.getView();assert.equal(b.failRefresh(now.requestId,now.context).reason,'refresh_failed');assert.equal(b.getView().fresh,false);assert.equal(b.getView().selectedId,'journal:a');});
test('partial snapshot is never interpreted as absent or successful empty query',()=>{const b=setup();refresh(b);b.beginRefresh(2);assert.equal(b.acceptSnapshot(envelope(b,[],{complete:false,reason:'identity_mismatch'})).reason,'incomplete_snapshot');assert.equal(b.getView().selectedId,'journal:a');assert.equal(b.getView().selected,null);assert.equal(b.getView().count,null);});
test('malformed schema scope coverage arrays and contradictory success fail atomically',()=>{for(const patch of [{schemaVersion:'1'},{scope:'tracked_only'},{dependencyCoverage:'verified'},{eligibilityMeaning:'route_safe'},{maxQuests:255},{maxObjectives:64},{complete:1},{reason:1},{quests:{}},{objectives:{}},{reason:'error'}]){const b=setup();b.beginRefresh(1);assert.equal(b.acceptSnapshot(envelope(b,undefined,patch)).applied,false);assert.equal(b.getView().fresh,false);}});
test('duplicate and cross-kind native tags reject entire publication',()=>{for(const e of [b=>envelope(b,[goal('a'),goal('a','two')]),b=>envelope(b,undefined,{quests:[{id:'quest:one',title:'a',state:'active',nativeStatus:1},{id:'quest:one',title:'b',state:'active',nativeStatus:1}]}),b=>envelope(b,[goal('one')])]){const b=setup();b.beginRefresh(1);assert.equal(b.acceptSnapshot(e(b)).applied,false);assert.equal(b.getView().count,null);}});
test('unresolved parent and invalid qualified tag formats reject',()=>{for(const patch of [{questId:'quest:missing'},{questId:'one'},{id:'journal:'},{id:'journal:'+'x'.repeat(1025)}]){const b=setup();b.beginRefresh(1);assert.equal(b.acceptSnapshot(envelope(b,[goal('a','one','active','active',patch)])).reason,'invalid_objective');}});
test('actual native72unit STORY tag survives exact qualified selection and details',()=>{const q="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476";const o="Ciri's footsteps | 日本語: étapes";const b=setup();const qs=[{id:'quest:'+q,title:'Native mission',state:'active',nativeStatus:1}];assert.equal(q.length,72);assert.equal(refresh(b,[goal(o,q)],1,{quests:qs}).applied,true);assert.equal(b.select('quest:'+q,'journal:'+o).applied,true);const req=b.beginDetails(2);assert.equal(req.questId,'quest:'+q);assert.equal(req.objectiveId,'journal:'+o);assert.equal(b.acceptDetails(JSON.parse(JSON.stringify(detail(req)))).applied,true);assert.equal(b.getView().details.questId,'quest:'+q);});
test('opaque punctuation Unicode and escaped controls preserve identity without normalization',()=>{const q='Żądanie 日本語 😀 | quest:quoted "x"';const o='目标\nstep:part/one\t\0';const b=setup();const qs=[{id:'quest:'+q,title:'Opaque mission',state:'active',nativeStatus:1}];const payload=JSON.parse(JSON.stringify(envelope(b,[goal(o,q)],{quests:qs})));b.beginRefresh(1);payload.requestId=b.getView().requestId;payload.context=b.getView().context;assert.equal(b.acceptSnapshot(payload).applied,true);assert.equal(b.getView().selectedQuestId,'quest:'+q);assert.equal(b.getView().selectedId,'journal:'+o);assert.equal(b.select('quest:'+q.normalize('NFD'),'journal:'+o).applied,false);});
test('full1024unit tags accepted and aggregate identity payload rejects atomically',()=>{const q='Q'.repeat(1024),qs=[{id:'quest:'+q,title:'q',state:'active',nativeStatus:1}],goals=Array.from({length:127},(_,i)=>goal(('n'+i).padEnd(1024,'x'),q));const b=setup();assert.equal(refresh(b,goals.slice(0,126),1,{quests:qs}).applied,true);assert.equal(b.getPage(0,1).rows[0].id.length,1032);assert.equal(b.select('quest:'+q,goals[125].id).applied,true);goals[126]=goal('n126'.padEnd(264,'x'),q);assert.equal(qs[0].id.length+goals.reduce((n,row)=>n+row.id.length+row.questId.length,0),262144);assert.equal(refresh(b,goals,2,{quests:qs}).applied,true);goals[126]=goal('n126'.padEnd(265,'x'),q);assert.equal(refresh(b,goals,3,{quests:qs}).reason,'identity_payload_bound');assert.equal(b.getView().count,null);assert.equal(b.getView().selectedId,goals[125].id);assert.equal(b.getView().selected,null);});
test('state fields are strict primitives and mutually exclusive remains diagnostic',()=>{for(const patch of [{state:'future'},{nativeStatus:'1'},{completed:1},{eligible:'true'},{nativeActive:null},{hasPin:1},{mutuallyExclusive:0},{dependencyCoverage:'verified'},{title:1}]){const b=setup();b.beginRefresh(1);assert.equal(b.acceptSnapshot(envelope(b,[goal('a','one','active','active',patch)])).applied,false);}const b=setup();refresh(b,[goal('a','one','active','active',{mutuallyExclusive:true})]);assert.equal(b.getView().selected.mutuallyExclusive,true);assert.equal(b.getView().canNavigate,false);});
test('active child under completed parent is unavailable without altered child status',()=>{const b=setup();const qs=[{id:'quest:one',title:'Finished',state:'completed',nativeStatus:2}];refresh(b,[goal('a','one','active','completed')],1,{quests:qs});const row=b.getView().selected;assert.equal(row.nativeActive,true);assert.equal(row.state,'active');assert.equal(row.available,false);assert.equal(row.questState,'completed');const c=setup();c.beginRefresh(1);assert.equal(c.acceptSnapshot(envelope(c,[goal('a')],{quests:qs})).reason,'inconsistent_state');});
test('opaque native enum values are retained rather than guessed',()=>{const b=setup();refresh(b,[goal('a','one','active','active',{nativeStatus:401})],1,{quests:[{id:'quest:one',title:'a',state:'active',nativeStatus:400}]});assert.equal(b.getView().selected.nativeStatus,401);assert.equal(b.getView().selected.questNativeStatus,400);assert.equal(b.getView().nativeStatusSemantics,'opaque_native_enum');});
test('more than64 and exact4096 objectives remain available without itinerary truncation',()=>{const b=setup();const goals=Array.from({length:4096},(_,i)=>goal('n'+i));assert.equal(refresh(b,goals).applied,true);assert.equal(b.getView().count,4096);assert.equal(b.select('quest:one','journal:n4095').applied,true);assert.equal(b.getPage(4092,4).rows.at(-1).id,'journal:n4095');});
test('global objective quest and page bounds reject rather than silently truncate',()=>{const b=setup();b.beginRefresh(1);assert.equal(b.acceptSnapshot(envelope(b,Array.from({length:4097},(_,i)=>goal('n'+i)))).reason,'snapshot_bounds');const c=setup();c.beginRefresh(1);assert.equal(c.acceptSnapshot(envelope(c,[],{quests:Array.from({length:257},(_,i)=>({id:'quest:q'+i,title:'',state:'active',nativeStatus:1}))})).reason,'snapshot_bounds');const d=setup();refresh(d);for(const [offset,count] of [[-1,4],[0,0],[0,17],['0',4],[0,'4'],[0,1.5],[Infinity,4]])assert.equal(d.getPage(offset,count).reason,'invalid_page');assert.deepEqual(d.getPage(100,4).rows,[]);});
test('bounded text rejects unbounded native payload and keeps unicode exact',()=>{const b=setup();refresh(b,[goal('a','one','active','active',{title:'日本語 العربية Zażółć'})]);assert.equal(b.getView().selected.title,'日本語 العربية Zażółć');const c=setup();c.beginRefresh(1);assert.equal(c.acceptSnapshot(envelope(c,[goal('a','one','active','active',{title:'x'.repeat(4097)})])).applied,false);const d=setup();d.beginRefresh(1);assert.equal(d.acceptSnapshot(envelope(d,Array.from({length:257},(_,i)=>goal('n'+i,'one','active','active',{title:'x'.repeat(4096)})))).reason,'text_bound');});
test('returned pages views and input envelopes cannot mutate owned rows',()=>{const b=setup();b.beginRefresh(1);const e=envelope(b);b.acceptSnapshot(e);e.objectives[0].title='bad';const v=b.getView();v.selected.title='bad';v.selected.id='journal:bad';const page=b.getPage(0,4);page.rows[0].title='bad';page.rows.pop();assert.equal(b.getView().selected.title,'PL: a');assert.deepEqual(ids(b),['journal:a','journal:b']);});
test('close reopening and later generation reject cached earlier publication',()=>{const b=setup();b.beginRefresh(1);const old=envelope(b);b.close();assert.equal(b.acceptSnapshot(old).reason,'no_pending_refresh');b.open('run:one',1);b.beginRefresh(2);assert.equal(b.acceptSnapshot({...old,requestId:2}).reason,'foreign_snapshot');assert.equal(b.acceptSnapshot(envelope(b)).applied,true);b.open('run:one',2);assert.equal(b.getView().selectedId,'journal:a');assert.equal(b.getView().selected,null);});
test('different owner drops prior run membership and selected identity',()=>{const b=setup();refresh(b);b.select('quest:two','journal:b');b.open('run:two',1);assert.equal(b.getView().selectedId,'');assert.equal(b.getView().selected,null);assert.equal(b.getView().ownerIdentityDetected,false);});
test('details request preserves exact qualified identity and bounds context',()=>{const b=makeBrowser();b.open('x'.repeat(80),2147483647);refresh(b);b.select('quest:two','journal:b');const req=b.beginDetails(2);assert.equal(req.questId,'quest:two');assert.equal(req.objectiveId,'journal:b');assert.ok(req.context.length<=128);assert.equal(b.getView().canRequestFocus,false);assert.equal(b.beginRefresh(2).reason,'stale_nonce');});
test('detail prose and parent title preserved exactly without map focus claims',()=>{const b=setup();refresh(b);const req=b.beginDetails(2);const e=detail(req);assert.equal(b.acceptDetails(e).applied,true);const v=b.getView();assert.equal(v.details.description,e.description);assert.equal(v.details.title,'Natywny cel');assert.equal(v.details.tracked,false);assert.equal(v.nativeFocusVerified,false);assert.equal(v.canNavigate,false);e.description='bad';v.details.description='bad';assert.notEqual(b.getView().details.description,'bad');});
test('wrong parent objective nonce or context cannot replace pending detail',()=>{const b=setup();refresh(b);const req=b.beginDetails(2);for(const patch of [{questId:'quest:two'},{id:'journal:b'},{requestId:'2'},{requestId:3},{context:'wrong'}])assert.equal(b.acceptDetails(detail(req,patch)).reason,'foreign_details');assert.equal(b.getView().detailsPhase,'pending');assert.equal(b.acceptDetails(detail(req)).applied,true);});
test('selection change invalidates queued old details and matching new goal works',()=>{const b=setup();refresh(b);const old=b.beginDetails(2);b.select('quest:two','journal:b');const current=b.beginDetails(3);assert.equal(b.acceptDetails(detail(old)).reason,'foreign_details');assert.equal(b.acceptDetails(detail(current,{questTitle:'Zadanie drugie'})).applied,true);assert.equal(b.getView().details.id,'journal:b');});
test('selection change clears already displayed prose before another request',()=>{const b=setup();refresh(b);const req=b.beginDetails(2);b.acceptDetails(detail(req));assert.notEqual(b.getView().details,null);b.select('quest:two','journal:b');assert.equal(b.getView().details,null);assert.equal(b.getView().detailsPhase,'unrequested');});
test('refresh close and reopen invalidate pending prose',()=>{for(const action of [b=>b.beginRefresh(3),b=>b.close(),b=>b.open('run:one',2)]){const b=setup();refresh(b);const req=b.beginDetails(2);action(b);assert.equal(b.acceptDetails(detail(req)).applied,false);assert.equal(b.getView().details,null);}});
test('matching native detail failure preserves exact bounded reason and retries explicitly',()=>{const b=setup();refresh(b);const req=b.beginDetails(2);assert.equal(b.acceptDetails({schemaVersion:1,requestId:req.requestId,context:req.context,questId:req.questId,id:req.objectiveId,success:false,reason:'objective_absent'}).reason,'native_details_failed');assert.equal(b.getView().detailsNativeReason,'objective_absent');assert.equal(b.getView().fresh,true);assert.equal(b.beginDetails(3).applied,true);});
test('detail timeout cannot fail newer selection request',()=>{const b=setup();refresh(b);const old=b.beginDetails(2);const now=b.beginDetails(3);assert.equal(b.failDetailsRefresh(old.requestId,old.context).reason,'foreign_details_failure');assert.equal(b.failDetailsRefresh(now.requestId,now.context).reason,'details_failed');assert.equal(b.getView().details,null);});
test('malformed detail fields never publish body',()=>{for(const patch of [{schemaVersion:'1'},{success:1},{reason:5},{reason:'error'},{title:null},{questTitle:1},{description:1},{description:'x'.repeat(262145)},{state:'future'},{questState:'future'},{nativeStatus:'1'},{hasPin:1},{tracked:1},{focusRequested:1},{focusSubmitted:1},{focusSubmitted:true,focusRequested:false}]){const b=setup();refresh(b);const req=b.beginDetails(2);assert.equal(b.acceptDetails(detail(req,patch)).applied,false);assert.equal(b.getView().details,null);}});
test('native status or pin drift requires full refresh instead of stale actionable rows',()=>{for(const patch of [{state:'completed'},{questState:'failed'},{nativeStatus:2},{hasPin:false}]){const b=setup();refresh(b);const req=b.beginDetails(2);assert.equal(b.acceptDetails(detail(req,patch)).reason,'selection_changed');assert.equal(b.getView().fresh,false);assert.equal(b.getView().selected,null);assert.equal(b.getView().details,null);}});
test('future focus submitted diagnostic is not rendered or verified navigation',()=>{const b=setup();refresh(b);const req=b.beginDetails(2);assert.equal(b.acceptDetails(detail(req,{focusRequested:true,focusSubmitted:true})).applied,true);assert.equal(b.getView().details.focusSubmitted,true);assert.equal(b.getView().nativeFocusVerified,false);assert.equal(b.getView().canRequestFocus,false);});
test('reentrant close during catalogue validation cannot resurrect ready state',()=>{const b=setup();b.beginRefresh(1);const e=envelope(b);Object.defineProperty(e.objectives[0],'title',{get(){b.close();return 'safe';}});assert.equal(b.acceptSnapshot(e).reason,'superseded_snapshot');assert.equal(b.getView().phase,'closed');assert.equal(b.getView().count,null);});
test('reentrant selection during detail validation cannot publish different goal prose',()=>{const b=setup();refresh(b);const req=b.beginDetails(2);const e=detail(req);Object.defineProperty(e,'description',{get(){b.select('quest:two','journal:b');return 'old';}});assert.equal(b.acceptDetails(e).reason,'superseded_details');assert.equal(b.getView().selectedId,'journal:b');assert.equal(b.getView().details,null);});
test('revision counter boundaries fail atomically without context wrap',()=>{const b=setup();refresh(b,undefined,2147483647);assert.equal(b.beginDetails(2147483648).reason,'stale_nonce');assert.equal(b.beginRefresh(2147483647).reason,'stale_nonce');const c=makeBrowserWithExhaustedEpoch();assert.equal(c.open('run',1).reason,'epoch_exhausted');assert.equal(c.getView().phase,'closed');});
if(failed)process.exit(1);console.log(JSON.stringify({passed,failed,nativeAVM2:false,nativeUI:false,focusVerified:false}));
'''


def test_script(source):
    translated = transpile(source)
    exhausted = translated.replace('function makeBrowser()', 'function makeBrowserWithExhaustedEpoch()', 1)
    assert 'var epoch = 0;' in exhausted
    exhausted = exhausted.replace('var epoch = 0;', 'var epoch = 2147483647;', 1)
    return translated + exhausted + TESTS


def run(source):
    with tempfile.TemporaryDirectory(prefix='traveler-journal-browser-') as directory:
        path = Path(directory) / 'test.js'
        path.write_text(test_script(source))
        return subprocess.run(['node', str(path)], capture_output=True, text=True, timeout=40)


def pipeline_script(source):
    spec = importlib.util.spec_from_file_location('collector', ROOT / 'test-journal-catalogue.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    collector_source = module.SOURCE.read_text()
    detail_spec = importlib.util.spec_from_file_location('detail_adapter', ROOT / 'test-objective-details.py')
    detail_module = importlib.util.module_from_spec(detail_spec)
    detail_spec.loader.exec_module(detail_module)
    # Actual WS collector and detail handler share the same native-boundary fixtures.
    return detail_module.PREAMBLE + module.transpile(collector_source) + detail_module.transpile(detail_module.OWNER_SOURCE.read_text()) + detail_module.transpile(detail_module.SOURCE.read_text()) + transpile(source) + r'''
reset();locale='PL';catalogueQuest('first',[catalogueGoal('a')]);catalogueQuest('second',[catalogueGoal('b')]);
const nativeOwner=configureCalls.at(-1);const b=makeBrowser();assert.equal(b.open(nativeOwner.owner,nativeOwner.generation).applied,true);const req=b.beginRefresh(1);
const data=catalogueRequest(req.requestId,req.context);assert.equal(b.acceptSnapshot(data).applied,true);
assert.deepEqual(b.getPage(0,4).rows.map(x=>x.id),['journal:a','journal:b']);
assert.equal(b.select('quest:second','journal:b').applied,true);assert.equal(b.getView().selected.questTitle,'PL:title-second');
assert.equal(b.getView().canNavigate,false);assert.ok(!calls.includes('GetTrackedQuest'));
console.log('PASS actual WS collector to browser two-quest pipeline');
const selectedRequest=b.beginDetails(2);
OnPlannerRequestObjectiveDetails(selectedRequest.questId,selectedRequest.objectiveId,selectedRequest.requestId,selectedRequest.context);
const selectedResponse=publications.at(-1).data;assert.equal(selectedResponse.success,true);
assert.equal(b.acceptDetails(selectedResponse).applied,true);assert.equal(b.getView().details.questId,'quest:second');
assert.equal(b.getView().details.title,'PL:title-b');assert.equal(b.getView().details.description,'PL:panel_journal_quest_empty_description');
assert.equal(b.getView().details.tracked,false);assert.equal(b.getView().details.focusSubmitted,false);
assert.ok(!publications.some(x=>x.event==='map.show.pin.from.list'));
console.log('PASS actual WS explicit untracked detail to browser pipeline');
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mutations', action='store_true')
    args = parser.parse_args()
    source = SOURCE.read_text()
    result = run(source)
    print(result.stdout, end='')
    if result.returncode:
        print(result.stderr)
        raise SystemExit(result.returncode)
    # Source-only guarantees supplement behavior, not a native proof.
    assert not re.search(r'\b(?:GameEvent|dispatchEvent|SetFlashObject|OnTrackQuest|GetTrackedQuest|TravelerItinerary|TravelerJournalSession)\b', source)
    with tempfile.TemporaryDirectory(prefix='traveler-browser-pipeline-') as directory:
        path = Path(directory) / 'pipeline.js'
        path.write_text(pipeline_script(source))
        pipeline = subprocess.run(['node', str(path)], capture_output=True, text=True, timeout=40)
        print(pipeline.stdout, end='')
        if pipeline.returncode:
            print(pipeline.stderr)
            raise SystemExit(pipeline.returncode)
    if args.mutations:
        mutations = {
            'accept foreign catalogue context':('envelope.context !== expectedContext) return reject("foreign_snapshot");','false) return reject("foreign_snapshot");'),
            'truncate full journal to64':('i < envelope.objectives.length;','i < Math.min(64, envelope.objectives.length);'),
            'activate failed parent child':('var available:Boolean = active && parent.state == "active";','var available:Boolean = active;'),
            'accept wrong detail parent':('envelope.questId !== questId || envelope.id !== objectiveId','false'),
            'leak returned page records':('page.push(copyRow(rows[i]))','page.push(rows[i])'),
            'omit aggregate parent identity budget':('totalIdentity += row.id.length + row.questId.length;','totalIdentity += row.id.length;'),
            'reject native opaque punctuation':('String(value).indexOf(prefix) == 0;','String(value).indexOf(prefix) == 0 && /^[A-Za-z0-9_.:\\/-]+$/.test(String(value));'),
            'retain stale details across selection':('if (selectedId !== objectiveId || selectedQuestId !== questId) cancelDetails();','if (false) cancelDetails();'),
        }
        for name, (before, after) in mutations.items():
            assert before in source, name
            result = run(source.replace(before, after, 1))
            assert result.returncode != 0 and 'FAIL ' in result.stdout and 'SyntaxError' not in result.stderr, name
            print('PASS mutation detects', name)
    print('SOURCE SHA256', hashlib.sha256(SOURCE.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()

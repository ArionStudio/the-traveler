#!/usr/bin/env python3
"""Execute actual owned AS3 and native WS protocol sources with explicit boundaries.
Syntax-only Node lowering is not AVM2/WCC, native UI or persistence proof.
"""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source/TravelerManualSelection.as'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BROWSER = load('manual_browser_fixture', ROOT / 'test-journal-browser.py')
BRIDGE = load('manual_bridge_fixture', ROOT / 'test-manual-selection-bridge.py')
COLLECTOR = load('manual_catalogue_fixture', ROOT / 'test-journal-catalogue.py')


def transpile(source):
    start = source.index('{', source.index('public final class TravelerManualSelection'))
    body = source[start + 1:source.rfind('}')].rstrip()
    assert body.endswith('}')
    body = body[:-1]
    exports = re.findall(r'public function (\w+)\(', body)
    constructor = 'TravelerManualSelection' in exports
    if constructor:
        exports.remove('TravelerManualSelection')
        assert body.count('super();') == 1
        # Native Object.super has no journal/protocol fixture behavior. Execute
        # the remaining actual constructor once; never expose it as an API.
        body = body.replace('super();', '/* native Object.super boundary */')
    body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
    body = re.sub(r'\b(public|private)\s+(?=(?:function|var)\b)', '', body)
    body = re.sub(r':(?:void|Boolean|String|Number|Object|Array|int|uint|TravelerJournalBrowser)(?=[\s,)=;\{])', '', body)
    body = re.sub(r'(\w+(?:\.\w+)*) is Array', r'Array.isArray(\1)', body)
    assert not re.search(r'\b(?:public|private|package|is)\b', re.sub(r'//[^\n]*', '', body))
    return 'function TravelerJournalBrowser(){return makeBrowser();}\nfunction makeManualSelection(){\n' + body + ('\nTravelerManualSelection();' if constructor else '') + '\nreturn {' + ','.join(exports) + '};\n}\n'


FIXTURE = r'''
function setup(){const a=makeManualSelection();assert.equal(a.open('owner:one',1).applied,true);return a;}
function goal(id='a',quest='q',state='active',parent='active'){
return {id:'journal:'+id,questId:'quest:'+quest,title:'TITLE '+id,state,nativeStatus:1,completed:state==='completed',nativeActive:state==='active',eligible:state==='active'&&parent==='active',hasPin:true,mutuallyExclusive:false,dependencyCoverage:'unknown'};}
function known(a,nonce=1,goals=[goal('a'),goal('b')],quests=null){
const r=a.beginCatalogue(nonce);assert.equal(r.applied,true);
const data={schemaVersion:1,requestId:r.requestId,context:r.context,scope:'activated_quests_revealed_objectives',dependencyCoverage:'unknown',eligibilityMeaning:'native_active_only',maxQuests:256,maxObjectives:4096,complete:true,reason:'',quests:quests||[{id:'quest:q',title:'QUEST',state:'active',nativeStatus:1}],objectives:goals};
assert.equal(a.acceptCatalogue(data).applied,true);return data;}
function stop(id='a',quest='q',state='active',parent='active',extra={}){return {questId:'quest:'+quest,id:'journal:'+id,state,questState:parent,resolved:state!=='unrevealed'&&parent!=='unrevealed',completed:state==='completed'&&parent!=='unrevealed',available:state==='active'&&parent==='active',nativeStatusKnown:true,nativeStatus:1,questNativeStatus:1,...extra};}
function reply(a,r,rows=[],extra={}){
const action=r.event.match(/OnPlanner(\w+)ManualSelection/)[1].toLowerCase();
const mutation=!['describe','read'].includes(action),e=action==='describe'?-1:r.args[2],v=action==='describe'?-1:r.args[3];
return {schemaVersion:1,scope:'selected_stops_same_gui_session',action,requestId:r.requestId,context:r.context,owner:a.getView().owner,bindingGeneration:a.getView().bindingGeneration,requestEpoch:e,requestRevision:v,runtimeEpoch:e<0?0:e+(action==='begin'?1:0),revision:v<0?0:v+(mutation?1:0),initialized:action!=='describe',selectedCount:rows.length,snapshotKind:action==='describe'?'metadata':'rows',complete:true,reason:'',mutationApplied:mutation,maxStops:64,dependencyCoverage:'unknown',navigationAvailable:false,rows,...extra};}
function metadata(a,nonce=2,extra={}){const r=a.describe(nonce);assert.equal(r.applied,true);assert.equal(a.accept(reply(a,r,[],extra)).applied,true);return r;}
function begun(a,nonce=3){const r=a.beginEmpty(nonce,false);assert.equal(r.applied,true);assert.equal(a.accept(reply(a,r)).applied,true);}
function ready(){const a=setup();known(a);metadata(a);begun(a);return a;}
function addOne(a,id='a',nonce=4,rows=null,quest='q'){const r=a.add(nonce,'quest:'+quest,'journal:'+id);assert.equal(r.applied,true);assert.equal(a.accept(reply(a,r,rows||[stop(id,quest)])).applied,true);return r;}
function selectedIds(a){return a.getView().selected.map(x=>x.id);}
'''

TESTS = r'''
const assert=require('node:assert/strict');let passed=0,failed=0;
function test(name,fn){try{fn();passed++;console.log('PASS',name);}catch(e){failed++;console.log('FAIL',name,e.stack);}}
''' + FIXTURE + r'''
test('closed adapter emits nothing and never certifies navigation',()=>{const a=makeManualSelection();assert.equal(a.describe(1).reason,'closed');assert.equal(a.beginCatalogue(1).reason,'closed');assert.equal(a.getView().canNavigate,false);assert.deepEqual(a.getView().selected,[]);});
test('binding owner generation and strictly increasing request primitives',()=>{const a=setup();for(const n of [0,-1,1.2,'1',true,null,NaN,Infinity,2147483648])assert.equal(a.describe(n).applied,false);known(a);const r=a.describe(2);assert.equal(a.describe(3).reason,'request_pending');a.cancel();assert.equal(a.describe(2).reason,'stale_nonce');assert.equal(a.describe(3).applied,true);});
test('open binds only no implicit native begin or discard',()=>{const a=setup();assert.equal(a.getView().metadataFresh,false);assert.equal(a.beginEmpty(1,false).reason,'describe_required');assert.equal(a.read(1).reason,'describe_required');assert.equal(a.getView().known.count,null);});
test('metadata command uses exact native primitive protocol',()=>{const a=setup(),r=a.describe(1);assert.deepEqual(r.args,[1,'owner:one:e:1:g:1:manual']);assert.equal(a.accept(reply(a,r)).applied,true);assert.equal(a.getView().phase,'metadata');assert.equal(a.getView().selectedFresh,false);assert.equal(a.read(2).reason,'explicit_begin_required');});
test('begin must be explicitly chosen and does not happen during catalogue',()=>{const a=setup();known(a);metadata(a);assert.equal(a.beginEmpty(3).reason,'explicit_discard_choice_required');assert.equal(a.beginEmpty(3,'false').applied,false);begun(a);assert.equal(a.getView().initialized,true);assert.equal(a.getView().runtimeEpoch,1);assert.equal(a.getView().revision,1);});
test('invalidated hidden membership needs explicit discard consent',()=>{const a=setup();metadata(a,1,{runtimeEpoch:2,revision:7,initialized:false,selectedCount:3});assert.equal(a.beginEmpty(2,false).reason,'discard_confirmation_required');const r=a.beginEmpty(2,true);assert.deepEqual(r.args.slice(2),[2,7,true]);assert.equal(a.accept(reply(a,r)).applied,true);assert.equal(a.getView().runtimeEpoch,3);assert.equal(a.getView().selectedCount,0);});
test('active nonempty cannot be silently discarded even with consent',()=>{const a=setup();metadata(a,1,{runtimeEpoch:2,revision:7,initialized:true,selectedCount:1});assert.equal(a.beginEmpty(2,true).reason,'selection_not_empty');assert.equal(a.getView().revision,7);});
test('Known is not truncated to selected64 and does not auto insert',()=>{const a=setup();known(a,1,Array.from({length:70},(_,i)=>goal('s'+i)));metadata(a);begun(a);assert.equal(a.getView().known.count,70);assert.equal(a.getKnownPage(64,6).rows.length,6);assert.deepEqual(selectedIds(a),[]);});
test('add requires native fresh known active or completed stop',()=>{const a=ready();assert.equal(a.add(4,'quest:q','journal:unknown').reason,'fresh_known_stop_required');addOne(a);assert.equal(a.getView().selected[0].title,'TITLE a');assert.equal(a.getView().selected[0].proseFresh,true);assert.equal(a.getView().selected[0].dependencyReady,false);});
test('failed stop and active goal under failed parent cannot be added',()=>{for(const [s,p] of [['failed','active'],['active','failed']]){const a=setup();known(a,1,[goal('a','q',s,p)],[{id:'quest:q',title:'QUEST',state:p,nativeStatus:1}]);metadata(a);begun(a);assert.equal(a.add(4,'quest:q','journal:a').reason,'unavailable_stop');}});
test('native selected order and membership separate from journal order',()=>{const a=ready();addOne(a,'b');addOne(a,'a',5,[stop('b'),stop('a')]);assert.deepEqual(selectedIds(a),['journal:b','journal:a']);assert.equal(a.getView().known.count,2);});
test('move/remove exact primitive pairs and CAS keep native order',()=>{const a=ready();addOne(a);addOne(a,'b',5,[stop('a'),stop('b')]);const m=a.move(6,'quest:q','journal:a',1);assert.deepEqual(m.args.slice(2),[1,3,'quest:q','journal:a',1]);assert.equal(a.accept(reply(a,m,[stop('b'),stop('a')])).applied,true);const r=a.remove(7,'quest:q','journal:b');assert.equal(a.accept(reply(a,r,[stop('a')])).applied,true);assert.deepEqual(selectedIds(a),['journal:a']);assert.equal(a.getView().revision,5);});
test('native result must match intended mutation order and exact version increment',()=>{for(const extra of [{revision:99},{runtimeEpoch:9},{mutationApplied:false}]){const a=ready(),r=a.add(4,'quest:q','journal:a');assert.equal(a.accept(reply(a,r,[stop('a')],extra)).applied,false);assert.equal(a.getView().metadataFresh,false);}const a=ready(),r=a.add(4,'quest:q','journal:a');assert.equal(a.accept(reply(a,r,[stop('b')])).reason,'unexpected_selection_order');});
test('refresh pending failed and timeout hide selected and disallow mutation',()=>{const a=ready();addOne(a);const r=a.read(5);assert.deepEqual(selectedIds(a),[]);assert.equal(a.remove(6,'quest:q','journal:a').reason,'request_pending');assert.equal(a.failRequest(99,r.context).reason,'foreign_failure');assert.equal(a.failRequest(r.requestId,r.context).applied,false);assert.equal(a.add(6,'quest:q','journal:b').reason,'describe_required');assert.equal(a.getView().mutationMayHaveApplied,false);});
test('failed followup read reports applied mutation without replay/reliable CAS',()=>{const a=ready(),r=a.add(4,'quest:q','journal:a');const data=reply(a,r,[],{complete:false,reason:'partial_quest_query',mutationApplied:true,selectedCount:1});assert.equal(a.accept(data).reason,'native_request_failed');assert.equal(a.getView().mutationMayHaveApplied,true);assert.equal(a.getView().revision,null);assert.equal(a.add(5,'quest:q','journal:a').reason,'describe_required');});
test('cancel primitive targets exact pending request and late success cannot apply',()=>{const a=ready(),r=a.add(4,'quest:q','journal:a');const c=a.cancel();assert.deepEqual(c.args,[r.requestId,r.context]);assert.equal(c.event,'OnPlannerCancelManualSelectionRequest');assert.equal(a.accept(reply(a,r,[stop('a')])).reason,'no_pending_request');const d=a.describe(5);assert.equal(a.accept(reply(a,r,[stop('a')])).reason,'foreign_response');assert.equal(a.getView().requestId,5);assert.equal(a.accept(reply(a,d)).applied,true);});
test('close returns cancellation and reopen changes epoch without reusing nonce',()=>{const a=ready(),r=a.add(4,'quest:q','journal:a');assert.equal(a.open('owner:one',1).reason,'cancel_pending_first');const c=a.close();assert.equal(c.event,'OnPlannerCancelManualSelectionRequest');assert.equal(a.open('owner:one',1).applied,true);assert.equal(a.describe(4).reason,'stale_nonce');const d=a.describe(5);assert.notEqual(d.context,r.context);assert.equal(a.accept(reply(a,r,[stop('a')])).reason,'foreign_response');});
test('foreign request context owner generation action does not consume current pending',()=>{const a=setup(),r=a.describe(1);for(const extra of [{requestId:2},{context:r.context+'x'},{owner:'foreign'},{bindingGeneration:2},{action:'read'}])assert.equal(a.accept(reply(a,r,[],extra)).reason,'foreign_response');assert.equal(a.getView().requestId,1);assert.equal(a.accept(reply(a,r)).applied,true);});
test('malformed matching envelope fails atomically',()=>{for(const extra of [{schemaVersion:2},{scope:'all'},{maxStops:65},{dependencyCoverage:'verified'},{navigationAvailable:true},{selectedCount:65},{runtimeEpoch:'0'},{revision:-1},{snapshotKind:'rows'},{complete:true,reason:'failed'},{complete:false,reason:''},{rows:[stop()]}]){const a=setup(),r=a.describe(1);assert.equal(a.accept(reply(a,r,[],extra)).applied,false);assert.equal(a.getView().metadataFresh,false);assert.deepEqual(a.getView().selected,[]);}});
test('unresolved rows retain exact membership but no stale titles/status assumptions',()=>{const a=ready();addOne(a);const r=a.read(5);const unresolved=stop('a','q','unrevealed','unrevealed',{resolved:false,completed:false,available:false,nativeStatusKnown:false});delete unresolved.nativeStatus;delete unresolved.questNativeStatus;assert.equal(a.accept(reply(a,r,[unresolved])).applied,true);const v=a.getView().selected[0];assert.equal(v.id,'journal:a');assert.equal(v.title,'');assert.equal(v.proseFresh,false);assert.equal(v.nativeAvailable,false);});
test('older save status refresh reopens completion without changing manual order',()=>{const a=ready();addOne(a,'a',4,[stop('a','q','completed')]);const r=a.read(5);assert.equal(a.accept(reply(a,r,[stop('a')])).applied,true);assert.equal(a.getView().selected[0].completed,false);assert.deepEqual(selectedIds(a),['journal:a']);});
test('prose disappears during catalogue refresh and failure without removing membership',()=>{const a=ready();addOne(a);const r=a.beginCatalogue(5);assert.equal(a.getView().selected[0].title,'');assert.equal(a.getView().selected[0].proseFresh,false);a.failCatalogue(r.requestId,r.context);assert.deepEqual(selectedIds(a),['journal:a']);assert.equal(a.getView().selected[0].title,'');assert.equal(a.add(6,'quest:q','journal:b').reason,'fresh_known_stop_required');});
test('opaque full1024 Unicode control tags and delimiter collisions preserve exact pairs',()=>{const a=setup();const q='a|journal:b',o='c',q2='a',o2='b|journal:c';known(a,1,[goal(o,q),goal(o2,q2)],[{id:'quest:'+q,title:'one',state:'active',nativeStatus:1},{id:'quest:'+q2,title:'two',state:'active',nativeStatus:1}]);metadata(a);begun(a);addOne(a,o,4,[stop(o,q)],q);addOne(a,o2,5,[stop(o,q),stop(o2,q2)],q2);assert.equal(a.getView().selected.length,2);const r=a.remove(6,'quest:'+q,'journal:'+o);assert.equal(a.accept(reply(a,r,[stop(o2,q2)])).applied,true);assert.equal(a.getView().selected[0].questId,'quest:a');const b=setup(),qq='東京\n|😀'.padEnd(1024,'q'),oo='原文\n'.padEnd(1024,'o');known(b,1,[goal(oo,qq)],[{id:'quest:'+qq,title:'unicode',state:'active',nativeStatus:1}]);metadata(b);begun(b);addOne(b,oo,4,[stop(oo,qq)],qq);assert.equal(b.getView().selected[0].id.length,1032);assert.equal(b.add(5,'quest:'+qq+'x','journal:'+oo).reason,'invalid_pair');});
test('duplicate objective wrong parent contradictory row statuses reject whole response',()=>{for(const mutate of [r=>r.id='journal:b',r=>r.questId='quest:wrong',r=>r.completed=true,r=>r.available=false,r=>r.resolved=false,r=>r.nativeStatusKnown=false,r=>r.nativeStatus='1']){const a=ready(),c=a.add(4,'quest:q','journal:a'),row=stop();mutate(row);assert.equal(a.accept(reply(a,c,[row])).applied,false);assert.deepEqual(selectedIds(a),[]);}const a=setup();metadata(a,1,{runtimeEpoch:1,revision:1,initialized:true,selectedCount:2});const r=a.read(2);assert.equal(a.accept(reply(a,r,[stop(),stop()])).reason,'invalid_row');});
test('64 selected bound preserves all64 native rows and rejects65 without command',()=>{const a=setup();known(a,1,Array.from({length:65},(_,i)=>goal('s'+i)));metadata(a);begun(a);const rows=[];for(let i=0;i<64;i++){rows.push(stop('s'+i));addOne(a,'s'+i,i+4,rows.slice());}assert.equal(a.getView().selected.length,64);assert.equal(a.add(68,'quest:q','journal:s64').reason,'selection_bound');assert.equal(a.getView().requestId,0);});
test('returned pages views and command args cannot mutate private state',()=>{const a=ready();const r=a.add(4,'quest:q','journal:a');r.args[4]='quest:forged';assert.equal(a.accept(reply(a,r,[stop()])).applied,true);a.getView().selected[0].id='forged';a.getKnownPage(0,16).rows[0].title='FORGED';assert.deepEqual(selectedIds(a),['journal:a']);assert.equal(a.getView().selected[0].title,'TITLE a');});
test('matching response getter cancellation cannot commit old selection',()=>{const a=ready(),r=a.add(4,'quest:q','journal:a'),data=reply(a,r,[stop()]);Object.defineProperty(data.rows[0],'available',{get(){a.cancel();return true;}});assert.equal(a.accept(data).applied,false);assert.equal(a.getView().metadataFresh,false);assert.deepEqual(selectedIds(a),[]);});
test('read-only failed replies cannot falsely claim a native mutation',()=>{const a=setup(),r=a.describe(1);assert.equal(a.accept(reply(a,r,[],{complete:false,reason:'failure',mutationApplied:true})).reason,'inconsistent_mutation');assert.equal(a.getView().metadataFresh,false);});
test('exhausted version remains readable but all edits fail before emitting',()=>{const a=setup();metadata(a,1,{runtimeEpoch:2147483647,revision:2147483647,initialized:true,selectedCount:1});assert.equal(a.beginEmpty(2,true).reason,'version_exhausted');const r=a.read(2);assert.equal(r.applied,true);assert.equal(a.accept(reply(a,r,[stop()])).applied,true);assert.equal(a.remove(3,'quest:q','journal:a').reason,'version_exhausted');assert.equal(a.getView().revision,2147483647);});
test('uncertain write recovery requires describe and read not a replay or new begin',()=>{const a=ready(),r=a.add(4,'quest:q','journal:a');a.failRequest(r.requestId,r.context);metadata(a,5,{runtimeEpoch:1,revision:2,initialized:true,selectedCount:1});assert.deepEqual(selectedIds(a),[]);assert.equal(a.add(6,'quest:q','journal:b').reason,'fresh_selection_required');assert.equal(a.beginEmpty(6,true).reason,'selection_not_empty');const read=a.read(6);assert.equal(a.accept(reply(a,read,[stop()])).applied,true);assert.deepEqual(selectedIds(a),['journal:a']);});
test('late metadata getter supersession is fenced before committing cached fields',()=>{const a=setup(),r=a.describe(1),d=reply(a,r);let count=0;Object.defineProperty(d,'selectedCount',{get(){if(++count===3){a.cancel();a.describe(2);}return 0;}});assert.equal(a.accept(d).applied,false);assert.equal(a.getView().requestId,2);assert.equal(a.getView().metadataFresh,false);});
test('matching malformed write outcomes remain uncertain until describe/read recovery',()=>{for(const change of [{schemaVersion:2},{revision:99},{mutationApplied:false}]){const a=ready(),r=a.add(4,'quest:q','journal:a');assert.equal(a.accept(reply(a,r,[stop('a')],change)).applied,false);assert.equal(a.getView().mutationMayHaveApplied,true);assert.equal(a.getView().revision,null);assert.equal(a.add(5,'quest:q','journal:a').reason,'describe_required');metadata(a,5,{runtimeEpoch:1,revision:2,initialized:true,selectedCount:1});assert.equal(a.getView().selectedFresh,false);const read=a.read(6);assert.equal(a.accept(reply(a,read,[stop('a')])).applied,true);assert.deepEqual(selectedIds(a),['journal:a']);}const a=ready(),r=a.add(4,'quest:q','journal:a');assert.equal(a.accept(reply(a,r,[stop('b')])).reason,'unexpected_selection_order');assert.equal(a.getView().mutationMayHaveApplied,true);});
test('validated rejected native write keeps explicit not-applied outcome',()=>{const a=ready(),r=a.add(4,'quest:q','journal:a');assert.equal(a.accept(reply(a,r,[],{complete:false,reason:'stale_revision',mutationApplied:false})).reason,'native_request_failed');assert.equal(a.getView().mutationMayHaveApplied,false);assert.equal(a.getView().metadataFresh,false);});
test('maximum Known and Selected join scans catalogue once not once per stop',()=>{const original=makeBrowser;let cloned=0;makeBrowser=function(){const b=original(),page=b.getPage;b.getPage=function(...args){const result=page(...args);cloned+=result.rows.length;return result;};return b;};try{const a=setup();known(a,1,Array.from({length:4096},(_,i)=>goal('s'+i)));metadata(a,2,{runtimeEpoch:1,revision:1,initialized:true,selectedCount:64});const r=a.read(3),rows=Array.from({length:64},(_,i)=>stop('s'+(4032+i)));assert.equal(a.accept(reply(a,r,rows)).applied,true);for(let i=0;i<3;i++){const v=a.getView();assert.equal(v.selected.length,64);assert.equal(v.selected[63].title,'TITLE s4095');}assert.ok(cloned<=4096,'copied '+cloned+' catalogue rows');}finally{makeBrowser=original;}});
test('failed mutation getter cannot taint a newer describe request outcome',()=>{const a=ready(),r=a.add(4,'quest:q','journal:a'),data=reply(a,r,[],{complete:false,reason:'partial_quest_query'});let reads=0;Object.defineProperty(data,'mutationApplied',{get(){if(++reads===2){a.cancel();a.describe(5);}return true;}});assert.equal(a.accept(data).reason,'superseded_response');assert.equal(a.getView().requestId,5);assert.equal(a.getView().mutationMayHaveApplied,false);});
if(failed)process.exit(1);console.log(passed+' actual AS3 manual adapter tests passed');
'''


def execute(program):
    with tempfile.TemporaryDirectory(prefix='traveler-manual-adapter-') as directory:
        path = Path(directory) / 'test.cjs'
        path.write_text(program)
        return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=40)


def run(source):
    return execute(BROWSER.transpile(BROWSER.SOURCE.read_text()) + transpile(source) + TESTS)


def pipeline(source):
    m = BRIDGE.MANUAL
    program = (m.PREAMBLE + m.NATIVE.transpile(m.NATIVE.OWNER_SOURCE.read_text()) +
               m.NATIVE.transpile(m.NATIVE.SOURCE.read_text()) + COLLECTOR.transpile(COLLECTOR.SOURCE.read_text()) +
               m.transpile(m.SOURCE.read_text()) + m.transpile(m.PROBE.read_text()) +
               BRIDGE.transpile(BRIDGE.SOURCE.read_text()) + BRIDGE.FIXTURE +
               BROWSER.transpile(BROWSER.SOURCE.read_text()) + transpile(source))
    program += r'''
reset();twoGoals();const a=makeManualSelection();assert.equal(a.open(travelerJournalBrowserOwner,travelerJournalBrowserGeneration).applied,true);
// WS top-level declarations are module scoped in Node, so resolve exact handlers.
const handlers={OnPlannerDescribeManualSelection,OnPlannerBeginManualSelection,OnPlannerReadManualSelection,OnPlannerAddManualSelection,OnPlannerRemoveManualSelection,OnPlannerMoveManualSelection};
function sendNative(command){assert.equal(command.applied,true);handlers[command.event](...command.args);const d=publications.at(-1).data;assert.equal(a.accept(d).applied,true,d.reason);return d;}
const c=a.beginCatalogue(1);assert.equal(a.acceptCatalogue(catalogueRequest(c.requestId,c.context)).applied,true);
sendNative(a.describe(2));sendNative(a.beginEmpty(3,false));sendNative(a.add(4,'quest:q','journal:a'));sendNative(a.add(5,'quest:q','journal:b'));
assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:a','journal:b']);
sendNative(a.move(6,'quest:q','journal:a',1));assert.deepEqual(a.getView().selected.map(x=>x.id),['journal:b','journal:a']);
const target=entries.get('a');statuses.set(target,JS_Success);sendNative(a.read(7));assert.equal(a.getView().selected[1].completed,true);
statuses.set(target,JS_Active);sendNative(a.read(8));assert.equal(a.getView().selected[1].completed,false);
questFixtures=[];sendNative(a.read(9));assert.ok(a.getView().selected.every(x=>!x.resolved&&x.title===''));
assert.equal(a.getView().canNavigate,false);assert.ok(!calls.includes('GetTrackedQuest'));console.log('PASS actual WS catalogue/store/bridge to AS3 selection pipeline');
'''
    return execute(program)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mutations',action='store_true')
    args=parser.parse_args()
    source=SOURCE.read_text()
    for result in [run(source),pipeline(source)]:
        print(result.stdout,end='');print(result.stderr,end='')
        if result.returncode:raise SystemExit(result.returncode)
    assert not re.search(r'\b(?:GameEvent|dispatchEvent|SetFlashObject|HideMenu|RequestMenuWithBackground|TravelerItinerary)\b',source)
    if args.mutations:
        changes={
          'foreign owner accepted':('envelope.owner !== owner ||',''),
          'wrong CAS revision accepted':('envelope.revision !== p.revision + (mutation ? 1 : 0)','false'),
          'discard consent removed':('selectedCount > 0 && !discard','selectedCount > 0 && false'),
          'native order accepted without expected identity':('row.questId !== p.expected[i].questId || row.id !== p.expected[i].id','false'),
          'cancel keeps live intent':('mutationMayHaveApplied = pending.action != "describe" && pending.action != "read";\n            pending = null;', 'mutationMayHaveApplied = pending.action != "describe" && pending.action != "read";'),
          'unresolved prose leaked':('row.resolved ? knownRow(row.questId, row.id) : null','knownRow(row.questId, row.id)'),
          'malformed matching write claims no commit':('if (!trustedOutcome && request.action != "describe" && request.action != "read") mutationMayHaveApplied = true;','if (false) mutationMayHaveApplied = true;'),
        }
        for name,(before,after) in changes.items():
            assert before in source,name
            result=run(source.replace(before,after,1))
            assert result.returncode!=0 and 'FAIL ' in result.stdout and 'SyntaxError' not in result.stderr,name
            print('PASS mutation detects',name)
    print('SOURCE SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest())


if __name__=='__main__':main()

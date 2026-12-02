#!/usr/bin/env python3
"""Execute actual owned session + itinerary AS3 with syntax-only translation.
No AVM2, native snapshots, persistence or navigation are certified by this suite.
Importable translated()/FIXTURES support collector-to-session integration tests.
"""
import argparse
import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source/TravelerJournalSession.as'
CORE = ROOT / 'source/TravelerItinerary.as'


def transpile_session(source):
    start = source.index('{', source.index('public final class TravelerJournalSession'))
    body = source[start + 1:source.rfind('}')].rstrip()
    assert body.endswith('}')
    body = body[:-1]
    public = re.findall(r'public function (\w+)\(', body)
    body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
    body = re.sub(r'\b(public|private)\s+(?=(?:function|var)\b)', '', body)
    body = re.sub(r':(?:void|Boolean|String|Number|Object|Array|int|uint|TravelerItinerary)(?=[\s,)=;\{])', '', body)
    body = re.sub(r'(\w+(?:\.\w+)*) is Array', r'Array.isArray(\1)', body)
    assert not re.search(r'\b(?:public|private|package|is)\b', re.sub(r'//[^\n]*', '', body))
    return 'function makeJournalSession(){\n' + body + '\nreturn {' + ','.join(public) + '};\n}\n'


def transpile(source):
    """Standalone session factory; compose after actual core's makeItinerary()."""
    return ('function TravelerItinerary(){return makeItinerary();}\nfunction int(value){return value|0;}\n' +
            transpile_session(source) + '\nfunction makeSession(){return makeJournalSession();}\n')


def translated(source=None, core_source=None):
    spec = importlib.util.spec_from_file_location('traveler_itinerary_test', ROOT / 'test-itinerary.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return (module.transpile(CORE.read_text() if core_source is None else core_source) +
            transpile(SOURCE.read_text() if source is None else source))


FIXTURES = r'''
const cat=[{id:'journal:a',prerequisites:[]},{id:'journal:b',prerequisites:['journal:a']},{id:'journal:c',prerequisites:[]}];
const verified={verifiedMandatoryEdges:true,coverage:'verified'};
function setup(policy=verified){const s=makeJournalSession();assert.equal(s.configure('run:one',cat,policy).applied,true);return s;}
function envelope(s,states={a:'active',b:'active',c:'active'},extra={}){
 const view=s.getView();
 return {schemaVersion:1,requestId:view.requestId,context:view.context,scope:'activated_quests_revealed_objectives',complete:true,
  reason:'',dependencyCoverage:'unknown',eligibilityMeaning:'native_active_only',maxQuests:256,maxObjectives:4096,
  quests:[{id:'quest:q',title:'Native quest',state:'active',nativeStatus:1}],
  objectives:Object.entries(states).map(([id,state])=>({id:'journal:'+id,questId:'quest:q',title:'Native '+id,state,
   completed:state==='completed',eligible:state==='active',nativeActive:state==='active',nativeStatus:{active:1,completed:2,failed:3}[state],
   hasPin:true,mutuallyExclusive:false,dependencyCoverage:'unknown'})),...extra};
}
function refresh(s,states,gen=1,nonce=1){assert.equal(s.beginRefresh(gen,nonce).applied,true);return s.acceptSnapshot(envelope(s,states));}
function ids(s){return s.getView().rows.map(r=>r.id);}
function offered(s){return s.add('journal:b').proposal;}
'''

TESTS = r'''
const assert=require('node:assert/strict');let passed=0,failed=0;
function test(name,fn){try{fn();passed++;console.log('PASS',name);}catch(e){failed++;console.log('FAIL',name,e.stack);}}
''' + FIXTURES + r'''
test('unconfigured and refresh-pending sessions expose no actions or core bypass',()=>{const s=makeJournalSession();assert.equal(s.beginRefresh(1,1).applied,false);assert.deepEqual(Object.keys(s).sort(),['acceptProposal','acceptSnapshot','add','beginRefresh','configure','failRefresh','getView','move','remove'].sort());const v=s.getView();assert.equal(v.canEdit,false);assert.equal(v.next,'');});
test('configuration requires explicit verified-edge and overall-coverage policy',()=>{for(const policy of [null,{}, {verifiedMandatoryEdges:true},{verifiedMandatoryEdges:false,coverage:'verified'}]){const s=makeJournalSession();assert.equal(s.configure('run',cat,policy).applied,false);}const s=setup({verifiedMandatoryEdges:true,coverage:'unknown'});assert.equal(s.getView().configuredDependencyCoverage,'unknown');});
test('empty prerequisites never establish verified independence implicitly',()=>{const s=setup({verifiedMandatoryEdges:true,coverage:'unknown'});refresh(s);s.add('journal:a');const v=s.getView();assert.equal(v.rows[0].nativeActive,true);assert.equal(v.rows[0].dependencyReady,false);assert.equal(v.next,'');assert.equal(v.canSuggestNext,false);assert.equal(v.nativeDependencyCoverage,'unknown');});
test('valid native active availability is separate from dependencies and physical navigation',()=>{const s=setup();refresh(s);s.add('journal:a');s.add('journal:b');const v=s.getView();assert.equal(v.rows[0].dependencyReady,true);assert.equal(v.rows[1].nativeActive,true);assert.equal(v.rows[1].dependencyReady,false);assert.equal(v.next,'journal:a');assert.equal(v.canSuggestNext,true);assert.equal(v.canNavigate,false);assert.equal(v.nativeNavigationVerified,false);});
test('completed active failed and absent projection are authoritative only after complete envelope',()=>{const s=setup();refresh(s,{a:'completed',b:'active',c:'failed'});assert.equal(s.add('journal:b').applied,true);assert.equal(s.getView().next,'journal:b');assert.equal(s.add('journal:c').reason,'unavailable_stop');refresh(s,{b:'active'},1,2);assert.equal(s.getView().absentCount,2);assert.equal(s.getView().next,'');assert.equal(s.getView().rows[0].completed,false);});
test('manual membership order preserved across older save reopening',()=>{const s=setup();refresh(s,{a:'completed',b:'active',c:'active'});s.add('journal:b');s.add('journal:c');refresh(s,undefined,2,2);assert.deepEqual(ids(s),['journal:b','journal:c']);assert.equal(s.getView().next,'');const p=s.add('journal:a').proposal;assert.deepEqual(p.order,['journal:a','journal:b','journal:c']);assert.equal(s.acceptProposal(p.id,p.revision,p.context).applied,true);assert.equal(s.getView().next,'journal:a');});
test('refresh immediately hides old completion availability offers and navigation',()=>{const s=setup();refresh(s);s.add('journal:a');s.beginRefresh(2,2);const v=s.getView();assert.deepEqual(ids(s),['journal:a']);assert.equal(v.rows[0].completed,null);assert.equal(v.rows[0].nativeActive,null);assert.equal(v.rows[0].hasPin,null);assert.equal(v.rows[0].stale,true);assert.deepEqual(v.suggestions,[]);assert.equal(v.next,'');assert.equal(v.absentAuthoritative,false);for(const call of [()=>s.add('journal:c'),()=>s.remove('journal:a'),()=>s.move('journal:a',0),()=>s.acceptProposal(1,1,'configured')])assert.equal(call().reason,'fresh_snapshot_required');});
test('incomplete current response retains membership but leaves all actions gated',()=>{const s=setup();refresh(s);s.add('journal:a');s.beginRefresh(2,2);const result=s.acceptSnapshot(envelope(s,{}, {complete:false,reason:'read_failed'}));assert.equal(result.reason,'incomplete_snapshot');assert.equal(s.getView().phase,'failed');assert.deepEqual(ids(s),['journal:a']);assert.equal(s.getView().rows[0].completed,null);assert.equal(s.add('journal:c').applied,false);});
test('stale wrong run context wrong nonce and wrong primitive identity cannot replace pending refresh',()=>{const s=setup();s.beginRefresh(1,1);const old=envelope(s);s.beginRefresh(2,2);for(const data of [old,{...envelope(s),context:'run:other'},{...envelope(s),requestId:99},{...envelope(s),requestId:'2'},null,[]]){assert.equal(s.acceptSnapshot(data).reason,'foreign_snapshot');assert.equal(s.getView().phase,'refreshing');}assert.equal(s.acceptSnapshot(envelope(s)).applied,true);});
test('stale failure does not fail a newer refresh and matching failure gates stale data',()=>{const s=setup();refresh(s);s.add('journal:a');s.beginRefresh(2,2);const old=s.getView();s.beginRefresh(3,3);assert.equal(s.failRefresh(old.requestId,old.context).reason,'foreign_failure');assert.equal(s.getView().phase,'refreshing');const v=s.getView();assert.equal(s.failRefresh(v.requestId,v.context).reason,'refresh_failed');assert.equal(s.getView().canEdit,false);});
test('duplicate external native IDs invalidate whole envelope instead of truncating',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s,{outside:'active'});e.objectives.push({...e.objectives[0]});assert.equal(s.acceptSnapshot(e).reason,'invalid_objective');assert.equal(s.getView().fresh,false);});
test('extra native objectives beyond selected64 are explicitly ignored without losing late selected IDs',()=>{const s=setup();s.beginRefresh(1,1);const states={};for(let i=0;i<100;i++)states['outside'+i]='active';Object.assign(states,{a:'active',b:'active',c:'active'});assert.equal(s.acceptSnapshot(envelope(s,states)).applied,true);const v=s.getView();assert.equal(v.knownObjectiveCount,103);assert.equal(v.extraObjectiveCount,100);assert.equal(v.matchedCount,3);assert.deepEqual(v.suggestions,['journal:a','journal:b','journal:c']);});
test('complete empty journal proves selected absence without clearing manual route',()=>{const s=setup();refresh(s);s.add('journal:a');s.beginRefresh(2,2);assert.equal(s.acceptSnapshot(envelope(s,{}, {quests:[]})).applied,true);const v=s.getView();assert.equal(v.absentCount,3);assert.equal(v.rows[0].state,'unrevealed');assert.equal(v.rows[0].nativeActive,false);assert.equal(v.absentAuthoritative,true);assert.deepEqual(ids(s),['journal:a']);});
test('current schema bounds coverage and parent lookup malformed responses fail atomically',()=>{for(const patch of [{schemaVersion:2},{scope:'tracked_only'},{dependencyCoverage:'verified'},{eligibilityMeaning:'route_ready'},{maxObjectives:64},{complete:'true'},{quests:{}},{objectives:null}]){const s=setup();s.beginRefresh(1,1);assert.equal(s.acceptSnapshot(envelope(s,undefined,patch)).applied,false);assert.equal(s.getView().phase,'failed');}const s=setup();s.beginRefresh(1,1);const e=envelope(s);e.objectives[0].questId='quest:missing';assert.equal(s.acceptSnapshot(e).reason,'invalid_objective');});
test('active objective under completed parent retains nativeActive but is unavailable',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s);e.quests[0].state='completed';for(const row of e.objectives)row.eligible=false;assert.equal(s.acceptSnapshot(e).applied,true);assert.deepEqual(s.getView().suggestions,[]);assert.equal(s.add('journal:a').reason,'unavailable_stop');});
test('state and boolean mismatches reject otherwise complete response',()=>{for(const change of [{completed:true},{eligible:false},{nativeActive:false},{nativeStatus:NaN},{hasPin:1},{mutuallyExclusive:'false'},{state:'inactive'}]){const s=setup();s.beginRefresh(1,1);const e=envelope(s);Object.assign(e.objectives[0],change);assert.equal(s.acceptSnapshot(e).applied,false);assert.equal(s.getView().fresh,false);}});
test('pin absence never becomes physical navigation verification',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s);e.objectives[0].hasPin=false;e.objectives[0].mutuallyExclusive=true;s.acceptSnapshot(e);s.add('journal:a');const v=s.getView();assert.equal(v.rows[0].hasPin,false);assert.equal(v.rows[0].mutuallyExclusive,true);assert.equal(v.canNavigate,false);});
test('new native active suggestions do not automatically join manual route',()=>{const s=setup();refresh(s,{a:'active'});s.add('journal:a');refresh(s,undefined,1,2);assert.deepEqual(ids(s),['journal:a']);assert.deepEqual(s.getView().suggestions,['journal:b','journal:c']);});
test('proposal revision and refreshed context prevent stale acceptance',()=>{const s=setup();refresh(s);const p=offered(s);s.beginRefresh(2,2);assert.equal(s.acceptProposal(p.id,p.revision,p.context).reason,'fresh_snapshot_required');s.acceptSnapshot(envelope(s));assert.equal(s.acceptProposal(p.id,p.revision,p.context).reason,'stale_proposal');});
test('view reports current revision after add remove move and accepted repair',()=>{const s=setup();refresh(s);for(const result of [s.add('journal:a'),s.add('journal:c'),s.move('journal:c',0),s.remove('journal:c')])assert.equal(result.applied,true);assert.equal(s.getView().revision,6);const p=s.add('journal:b');assert.equal(s.getView().revision,p.revision);});
test('returned rows suggestions metadata and policy cannot mutate session core',()=>{const policy={...verified},s=setup(policy);refresh(s);s.add('journal:a');const v=s.getView();v.rows[0].completed=true;v.suggestions.push('journal:evil');policy.coverage='unknown';assert.equal(s.getView().rows[0].completed,false);assert.equal(s.getView().configuredDependencyCoverage,'verified');});
test('snapshot and catalogue objects are copied defensively',()=>{const entries=JSON.parse(JSON.stringify(cat)),s=makeJournalSession();s.configure('run',entries,verified);entries[1].prerequisites=[];s.beginRefresh(1,1);const e=envelope(s);s.acceptSnapshot(e);e.objectives[0].completed=true;assert.deepEqual(s.add('journal:b').proposal.order,['journal:a','journal:b']);});
test('bad catalogue policy cycles identity and bounds preserve old route atomically',()=>{const s=setup();refresh(s);s.add('journal:a');for(const entries of [[{id:'not_native',prerequisites:[]}],[{id:'journal:a',prerequisites:['journal:a']}],Array.from({length:65},(_,i)=>({id:'journal:x'+i,prerequisites:[]}))])assert.equal(s.configure('other',entries,verified).applied,false);assert.deepEqual(ids(s),['journal:a']);assert.equal(s.getView().fresh,true);});
test('reconfiguration owns new epoch even for same playthrough and reused load/request',()=>{const s=setup();s.beginRefresh(1,1);const old=envelope(s);s.configure('run:one',cat,verified);s.beginRefresh(1,1);assert.notEqual(old.context,s.getView().context);assert.equal(s.acceptSnapshot(old).reason,'foreign_snapshot');assert.equal(s.acceptSnapshot(envelope(s)).applied,true);assert.deepEqual(ids(s),[]);});
test('old core proposal cannot authorize new configuration with reused serial revision load and request',()=>{const s=setup();refresh(s);const old=offered(s);s.configure('run:one',cat,verified);refresh(s);const current=offered(s);assert.equal(current.id,old.id);assert.equal(current.revision,old.revision);assert.notEqual(current.context,old.context);assert.equal(s.acceptProposal(old.id,old.revision,old.context).reason,'stale_proposal');assert.deepEqual(ids(s),[]);assert.equal(s.acceptProposal(current.id,current.revision,current.context).applied,true);assert.deepEqual(ids(s),['journal:a','journal:b']);});
test('refresh identities are positive bounded monotonic and cannot reopen stale data',()=>{const s=setup();refresh(s);for(const [gen,nonce] of [[0,2],[1,1],[1,0],[0,3],[2,NaN],[2,'2'],[2,2147483648]])assert.equal(s.beginRefresh(gen,nonce).applied,false);assert.equal(s.getView().fresh,true);s.beginRefresh(2,2);assert.equal(s.beginRefresh(1,3).applied,false);assert.equal(s.getView().requestId,2);});
test('maximum run load and request context fits native128 envelope bound',()=>{const s=makeJournalSession();s.configure('r'.repeat(96),cat,verified);const request=s.beginRefresh(2147483647,2147483647);assert.equal(request.applied,true);assert.ok(request.context.length<=128);});
test('newer refresh during native getter cannot accept old geometry or fail newer context',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s);Object.defineProperty(e.objectives[0],'title',{get(){s.beginRefresh(2,2);return 'old';}});assert.equal(s.acceptSnapshot(e).reason,'superseded_snapshot');assert.equal(s.getView().phase,'refreshing');assert.equal(s.getView().requestId,2);assert.equal(s.acceptSnapshot(envelope(s)).applied,true);});
test('malformed getter after reentrant refresh cannot poison newer pending identity',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s);Object.defineProperty(e.objectives[0],'title',{get(){s.beginRefresh(2,2);return 9;}});assert.equal(s.acceptSnapshot(e).reason,'superseded_snapshot');assert.equal(s.getView().phase,'refreshing');});
test('complete response cannot carry a native failure reason',()=>{const s=setup();s.beginRefresh(1,1);assert.equal(s.acceptSnapshot(envelope(s,undefined,{reason:'partial_quest_query'})).reason,'contradictory_completion');assert.equal(s.getView().fresh,false);});
test('native tag prefixes require nonempty bounded suffixes',()=>{const s=makeJournalSession();assert.equal(s.configure('run',[{id:'journal:',prerequisites:[]}],verified).applied,false);for(const field of ['quest','objective']){const model=setup();model.beginRefresh(1,1);const e=envelope(model);if(field==='quest')e.quests[0].id='quest:';else e.objectives[0].id='journal:';assert.equal(model.acceptSnapshot(e).applied,false);}});
test('native enum integers remain opaque diagnostics rather than guessed status mapping',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s);e.quests[0].nativeStatus=400;e.objectives[0].nativeStatus=401;assert.equal(s.acceptSnapshot(e).applied,true);s.add('journal:a');assert.equal(s.getView().rows[0].nativeStatus,401);assert.equal(s.getView().nativeStatusSemantics,'opaque_native_enum');});
test('native global objective bound is enforced without weakening selected64 configuration',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s);e.objectives=Array.from({length:4097},(_,i)=>({...e.objectives[0],id:'journal:x'+i}));assert.equal(s.acceptSnapshot(e).reason,'snapshot_bounds');assert.equal(s.getView().fresh,false);});

test('opaque native names and full1024 suffix survive typed JSON without normalization',()=>{
 const raw="Ciri's step | : / \\ \u0000\n 東京 😀",id='journal:'+raw,qid='quest:'+"STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476";
 const s=makeJournalSession();assert.equal(s.configure('run',[{id,prerequisites:[]}],verified).applied,true);s.beginRefresh(1,1);
 const e=envelope(s,{a:'active'});e.quests[0].id=qid;e.objectives[0].id=id;e.objectives[0].questId=qid;
 assert.equal(s.acceptSnapshot(JSON.parse(JSON.stringify(e))).applied,true);assert.equal(s.add(id).applied,true);assert.deepEqual(ids(s),[id]);
 const bounded=makeJournalSession();assert.equal(bounded.configure('run',[{id:'journal:'+'x'.repeat(1024),prerequisites:[]}],verified).applied,true);
 assert.equal(bounded.configure('run',[{id:'journal:'+'x'.repeat(1025),prerequisites:[]}],verified).applied,false);
});
test('native names do not loosen run token grammar or native parent prefix',()=>{const s=setup();assert.equal(s.configure('opaque run',cat,verified).applied,false);s.beginRefresh(1,1);const e=envelope(s);e.quests[0].id='quest:q';e.objectives[0].questId='q';assert.equal(s.acceptSnapshot(e).reason,'invalid_objective');});
test('native raw tag duplication across quest and objective fails entire snapshot',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s);e.quests[0].id='quest:a';for(const row of e.objectives)row.questId='quest:a';assert.equal(s.acceptSnapshot(e).reason,'duplicate_identity');assert.equal(s.getView().fresh,false);});
function identityBoundEnvelope(s,extra=0){const qid='quest:'+'q'.repeat(1024),e=envelope(s,{});e.quests[0].id=qid;e.objectives=Array.from({length:127},(_,i)=>({...envelope(s,{a:'active'}).objectives[0],questId:qid,id:'journal:'+String(i).padStart(3,'0')+'x'.repeat((i<2?1019:1018)-3+(i===0?extra:0))}));return e;}
test('exact262144 identity payload accepted while one extra unit fails atomically',()=>{
 for(const extra of [0,1]){const s=setup();refresh(s);s.add('journal:a');s.beginRefresh(2,2);const e=identityBoundEnvelope(s,extra);
 assert.equal(e.quests.reduce((n,q)=>n+q.id.length,0)+e.objectives.reduce((n,o)=>n+o.id.length+o.questId.length,0),262144+extra);
 const result=s.acceptSnapshot(e);assert.equal(result.applied,extra===0);if(extra){assert.equal(result.reason,'identity_payload_bound');assert.equal(s.getView().fresh,false);}assert.deepEqual(ids(s),['journal:a']);}
});
test('complete4096 objective snapshot is distinct from64 selected catalogue capacity',()=>{const s=setup();s.beginRefresh(1,1);const e=envelope(s,{});e.objectives=Array.from({length:4096},(_,i)=>({...envelope(s,{a:'active'}).objectives[0],id:'journal:o'+i}));assert.equal(s.acceptSnapshot(e).applied,true);assert.equal(s.getView().knownObjectiveCount,4096);assert.equal(s.getView().configuredCount,3);});
console.log(`${passed}/${passed+failed} journal session tests passed; native AVM2/navigation/persistence not verified`);if(failed)process.exit(1);
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mutations',action='store_true')
    args=parser.parse_args()
    source=SOURCE.read_text()
    with tempfile.TemporaryDirectory(prefix='traveler-journal-session-') as directory:
        path=Path(directory)/'test.cjs'
        path.write_text(translated(source)+TESTS)
        result=subprocess.run(['node',str(path)],text=True)
        if result.returncode:raise SystemExit(result.returncode)
        if args.mutations:
            mutations={
                'ignore aggregate identity cap':('if (identityUnits > 262144)', 'if (identityUnits > 262145)'),
                'ignore cross-kind native duplicate':('if (nativeTags["$" + String(row.id).substr(8)] === true)', 'if (false)'),
                'gate bypass':('return core != null && phase == "ready";','return core != null;'),
                'drop configuration epoch':('context = runId + ":e:" + configurationEpoch + ":g:" + loadGeneration;','context = runId + ":g:" + loadGeneration;'),
                'reuse stale proposal context':('"epoch:" + configurationEpoch + ":load:" + loadGeneration + ":request:" + requestId','"load:" + loadGeneration + ":request:" + requestId'),
                'truncate global native objectives':('i < envelope.objectives.length;','i < Math.min(64, envelope.objectives.length);'),
                'infer unknown dependencies':('policyCoverage != "verified" || acceptedStates','false || acceptedStates'),
                'accept superseded snapshot':('if (!currentSnapshot(nonce, expectedContext, owner)) return reject("superseded_snapshot");',''),
            }
            for name,(before,after) in mutations.items():
                assert before in source,name
                path.write_text(translated(source.replace(before,after))+TESTS)
                result=subprocess.run(['node',str(path)],text=True,capture_output=True)
                assert result.returncode!=0 and 'FAIL ' in result.stdout and 'SyntaxError' not in result.stderr,name
            print(f'{len(mutations)}/{len(mutations)} behavioral mutation controls rejected')


if __name__=='__main__':main()

#!/usr/bin/env python3
"""Exercise actual WS collector -> actual AS3 session -> actual itinerary logic.

Only native API/storage boundaries are fixtures. Syntax translation is not an
AVM2 or WitcherScript runtime, and no game resources are loaded or deployed.
"""
import importlib.util
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SCENARIOS = r'''
const policy={verifiedMandatoryEdges:true,coverage:'verified'};
const selected=[{id:'journal:a',prerequisites:[]},{id:'journal:b',prerequisites:['journal:a']}];
function sessionFor(entries=selected,coverage=policy){
 const s=makeJournalSession();assert.equal(s.configure('playthrough:one',entries,coverage).applied,true);return s;
}
function collectInto(s,generation=1,nonce=1){
 const req=s.beginRefresh(generation,nonce);assert.equal(req.applied,true);
 const data=catalogueRequest(req.requestId,req.context);
 return {data,result:s.acceptSnapshot(data)};
}
function orderOf(s){return s.getView().rows.map(x=>x.id);}
function twoQuests(){
 const a=catalogueGoal('a'),b=catalogueGoal('b');
 catalogueQuest('first',[a]);catalogueQuest('second',[b]);return {a,b};
}
test('multiple native quests feed dependency correction without a tracked-quest query',()=>{
 twoQuests();const s=sessionFor();assert.equal(collectInto(s).result.applied,true);
 const proposal=s.add('journal:b').proposal;assert.deepEqual(proposal.order,['journal:a','journal:b']);
 assert.deepEqual(orderOf(s),[]);s.acceptProposal(proposal.id,proposal.revision,proposal.context);
 assert.deepEqual(orderOf(s),['journal:a','journal:b']);assert.equal(s.getView().next,'journal:a');
 assert.ok(!calls.includes('GetTrackedQuest'));assert.equal(s.getView().canNavigate,false);
});
test('real completion and older-load refresh preserve membership but reopen progress',()=>{
 const {a}=twoQuests();const s=sessionFor();collectInto(s);s.add('journal:a');s.add('journal:b');
 statuses.set(a,JS_Success);collectInto(s,1,2);assert.equal(s.getView().next,'journal:b');
 assert.equal(s.getView().rows[0].completed,true);
 statuses.set(a,JS_Active);collectInto(s,2,3);assert.equal(s.getView().next,'journal:a');
 assert.equal(s.getView().rows[0].completed,false);assert.deepEqual(orderOf(s),['journal:a','journal:b']);
});
test('older-load absence is unavailable without deleting the manually selected stop',()=>{
 const {a}=twoQuests();const s=sessionFor();collectInto(s);s.add('journal:a');s.add('journal:b');
 statuses.set(a,JS_Inactive);const {data,result}=collectInto(s,2,2);
 assert.equal(data.complete,true);assert.equal(result.applied,true);assert.equal(s.getView().rows[0].state,'unrevealed');
 assert.equal(s.getView().next,'');assert.deepEqual(orderOf(s),['journal:a','journal:b']);
});
test('partial native read never clears route or exposes stale completion',()=>{
 twoQuests();const s=sessionFor();collectInto(s);s.add('journal:a');truncated=true;
 const {data,result}=collectInto(s,1,2);assert.equal(data.reason,'partial_quest_query');assert.equal(result.reason,'incomplete_snapshot');
 assert.deepEqual(orderOf(s),['journal:a']);assert.equal(s.getView().rows[0].completed,null);
 assert.equal(s.getView().canEdit,false);assert.equal(s.getView().candidateNext,'');
});
test('delayed real publication cannot satisfy a newer load request',()=>{
 twoQuests();const s=sessionFor();const old=s.beginRefresh(1,1);const oldData=catalogueRequest(old.requestId,old.context);
 const current=s.beginRefresh(2,2);assert.equal(s.acceptSnapshot(oldData).reason,'foreign_snapshot');
 assert.equal(s.getView().phase,'refreshing');assert.equal(s.acceptSnapshot(catalogueRequest(current.requestId,current.context)).applied,true);
});
test('native failed objective and active objective under completed quest remain distinct',()=>{
 catalogueQuest('failed',[catalogueGoal('a',JS_Failed)]);
 catalogueQuest('finished',[catalogueGoal('b')],JS_Success);
 const s=sessionFor();const {result}=collectInto(s);assert.equal(result.applied,true);
 assert.deepEqual(s.getView().suggestions,[]);assert.equal(s.add('journal:a').applied,false);assert.equal(s.add('journal:b').applied,false);
});
test('large known journal projects selected subset without pretending global64 coverage',()=>{
 const goals=Array.from({length:100},(_,i)=>catalogueGoal('extra'+i));
 goals.push(catalogueGoal('a'),catalogueGoal('b'));catalogueQuest('q',goals);
 const s=sessionFor();assert.equal(collectInto(s).result.applied,true);const v=s.getView();
 assert.equal(v.knownObjectiveCount,102);assert.equal(v.matchedCount,2);assert.equal(v.extraObjectiveCount,100);
 assert.equal(v.configuredCount,2);assert.deepEqual(v.suggestions,['journal:a','journal:b']);
});
test('locale and native enumeration order cannot change manual identity or order',()=>{
 twoQuests();const s=sessionFor();collectInto(s);s.add('journal:a');s.add('journal:b');
 locale='PL';questFixtures.reverse();const {data}=collectInto(s,1,2);
 assert.ok(data.objectives.every(x=>x.title.startsWith('PL:')));assert.deepEqual(orderOf(s),['journal:a','journal:b']);
});
test('unknown dependency coverage permits manual planning without certified next guidance',()=>{
 twoQuests();const s=sessionFor(selected,{verifiedMandatoryEdges:true,coverage:'unknown'});
 assert.equal(collectInto(s).result.applied,true);s.add('journal:a');const v=s.getView();
 assert.equal(v.rows[0].nativeActive,true);assert.equal(v.rows[0].available,true);assert.equal(v.rows[0].dependencyReady,false);
 assert.equal(v.candidateNext,'journal:a');assert.equal(v.canSuggestNext,false);assert.equal(v.canNavigate,false);
});
test('native publication from previous configuration cannot enter recreated same-run session',()=>{
 twoQuests();const s=sessionFor();const req=s.beginRefresh(1,1);const old=catalogueRequest(req.requestId,req.context);
 s.configure('playthrough:one',selected,policy);const next=s.beginRefresh(1,1);
 assert.notEqual(next.context,old.context);assert.equal(s.acceptSnapshot(old).reason,'foreign_snapshot');
 assert.equal(s.acceptSnapshot(catalogueRequest(next.requestId,next.context)).applied,true);
});
test('correction acceptance from previous configuration cannot approve a new correction',()=>{
 twoQuests();const s=sessionFor();collectInto(s);const old=s.add('journal:b').proposal;
 s.configure('playthrough:one',selected,policy);collectInto(s);const current=s.add('journal:b').proposal;
 assert.equal(s.acceptProposal(old.id,old.revision,old.context).reason,'stale_proposal');
 assert.deepEqual(orderOf(s),[]);
 assert.equal(s.acceptProposal(current.id,current.revision,current.context).applied,true);
});

// The quest tag below is captured from native diagnostic request602. Objective
// names here are deliberately synthetic boundary fixtures, not live mission IDs.
const observedQuestTag="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476";
test('observed72unit native quest tag and opaque fixture stops survive whole pipeline',()=>{
 assert.equal(observedQuestTag.length,72);
 const aTag="Find Ciri's trail | : \\ \u0000\n東京 😀",bTag="Continue | another:branch",aId='journal:'+aTag,bId='journal:'+bTag;
 const a=catalogueGoal(aTag),b=catalogueGoal(bTag);catalogueQuest(observedQuestTag,[a,b]);
 const s=sessionFor([{id:aId,prerequisites:[]},{id:bId,prerequisites:[aId]}]);
 const req=s.beginRefresh(1,1),data=JSON.parse(JSON.stringify(catalogueRequest(req.requestId,req.context)));
 assert.equal(data.quests[0].id,'quest:'+observedQuestTag);assert.equal(data.objectives[0].id,aId);
 assert.equal(s.acceptSnapshot(data).applied,true);const proposal=s.add(bId).proposal;
 assert.deepEqual(orderOf(s),[]);assert.deepEqual(proposal.order,[aId,bId]);
 s.acceptProposal(proposal.id,proposal.revision,proposal.context);assert.deepEqual(orderOf(s),[aId,bId]);
 statuses.set(a,JS_Success);collectInto(s,1,2);assert.equal(s.getView().next,bId);
 statuses.set(a,JS_Active);collectInto(s,2,3);assert.equal(s.getView().next,aId);
 assert.deepEqual(orderOf(s),[aId,bId]);assert.equal(s.getView().canNavigate,false);
});
test('delimiter-colliding parent objective pairs remain separate exact identities',()=>{
 const qa='left|journal:middle',qb='left',oa='right',ob='middle|journal:right';
 assert.equal('quest:'+qa+'|journal:'+oa,'quest:'+qb+'|journal:'+ob);
 catalogueQuest(qa,[catalogueGoal(oa)]);catalogueQuest(qb,[catalogueGoal(ob)],JS_Success);
 const s=sessionFor([{id:'journal:'+oa,prerequisites:[]},{id:'journal:'+ob,prerequisites:[]}]);
 const {data,result}=collectInto(s);assert.equal(result.applied,true);
 assert.equal(data.objectives[0].questId,'quest:'+qa);assert.equal(data.objectives[1].questId,'quest:'+qb);
 assert.equal(s.add('journal:'+oa).applied,true);assert.equal(s.add('journal:'+ob).reason,'unavailable_stop');
 assert.deepEqual(orderOf(s),['journal:'+oa]);assert.equal(s.getView().next,'journal:'+oa);
});
test('full1024unit selected stop survives collector and older-load absence without insertion',()=>{
 const tag='Ω'.repeat(1024),id='journal:'+tag,g=catalogueGoal(tag);catalogueQuest('opaque quest',[g]);
 const s=sessionFor([{id,prerequisites:[]}],{verifiedMandatoryEdges:true,coverage:'unknown'});
 assert.equal(collectInto(s).result.applied,true);assert.equal(s.add(id).applied,true);
 assert.equal(s.getView().canSuggestNext,false);statuses.set(g,JS_Inactive);collectInto(s,2,2);
 assert.deepEqual(orderOf(s),[id]);assert.equal(s.getView().rows[0].state,'unrevealed');assert.equal(s.getView().next,'');
 statuses.set(g,JS_Active);collectInto(s,2,3);assert.deepEqual(orderOf(s),[id]);assert.equal(s.getView().rows[0].available,true);assert.equal(s.getView().canSuggestNext,false);
});
test('exact262144 native identity payload reconciles selected subset but overflow fails whole read',()=>{
 for(const extra of [0,1]){
  reset();const qTag='q'.repeat(1024),tags=Array.from({length:127},(_,i)=>String(i).padStart(3,'0')+'x'.repeat((i<2?1019:1018)-3+(i===0?extra:0)));
  catalogueQuest(qTag,tags.map(t=>catalogueGoal(t)));const id='journal:'+tags[126],s=sessionFor([{id,prerequisites:[]}]);
  const {data,result}=collectInto(s);assert.equal(result.applied,extra===0);
  if(extra){assert.equal(data.complete,false);assert.equal(data.reason,'identity_payload_bound');assert.equal(result.reason,'incomplete_snapshot');assert.equal(s.getView().fresh,false);}
  else{assert.equal(data.quests[0].id.length+data.objectives.reduce((n,o)=>n+o.id.length+o.questId.length,0),262144);assert.equal(s.add(id).applied,true);assert.deepEqual(orderOf(s),[id]);assert.equal(s.getView().extraObjectiveCount,126);}
 }
});
test('opaque-ID correction cannot be accepted after authoritative older load changes',()=>{
 const aTag="Step A | Ciri's",bTag='Step B:続き',aId='journal:'+aTag,bId='journal:'+bTag;
 catalogueQuest(observedQuestTag,[catalogueGoal(aTag),catalogueGoal(bTag)]);
 const s=sessionFor([{id:aId,prerequisites:[]},{id:bId,prerequisites:[aId]}]);collectInto(s);
 const old=s.add(bId).proposal;collectInto(s,2,2);const current=s.add(bId).proposal;
 assert.equal(s.acceptProposal(old.id,old.revision,old.context).reason,'stale_proposal');assert.deepEqual(orderOf(s),[]);
 assert.equal(s.acceptProposal(current.id,current.revision,current.context).applied,true);assert.deepEqual(orderOf(s),[aId,bId]);
 assert.equal(s.remove(aId).reason,'dependent_stop');assert.deepEqual(orderOf(s),[aId,bId]);
});
if(failed)process.exit(1);console.log(passed+' journal pipeline scenarios passed');
'''


def main():
    collector = load('pipeline_collector', 'test-journal-catalogue.py')
    session = load('pipeline_session', 'test-journal-session.py')
    program = (collector.PREAMBLE + collector.transpile(collector.SOURCE.read_text()) +
               session.translated() + SCENARIOS)
    with tempfile.TemporaryDirectory(prefix='traveler-journal-pipeline-') as directory:
        script = Path(directory) / 'pipeline.js'
        script.write_text(program)
        result = subprocess.run(['node', str(script)], timeout=30)
        return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())

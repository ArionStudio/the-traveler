"""Execute actual isolated WS detail/focus source against bounded native fixtures.
Native compilation, shown-map pin availability, and runtime centering are separate proofs.
"""
from pathlib import Path
import importlib.util
import subprocess
import tempfile
import sys
import hashlib
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_objective_details.ws'
spec=importlib.util.spec_from_file_location('catalogue_test',ROOT/'test-journal-catalogue.py')
CAT=importlib.util.module_from_spec(spec);spec.loader.exec_module(CAT)
def transpile(source):
    return CAT.transpile(source).replace(': EJournalStatus','')
PREAMBLE=CAT.PREAMBLE+r'''
nativeReads.GetTrackedQuest=function(){calls.push('GetTrackedQuest');return tracked;};
function details(q='q1',o='o1',id=31,context='browse:1',focus=false){
 (focus?OnPlannerFocusCatalogueObjective:OnPlannerRequestObjectiveDetails)('quest:'+q,'journal:'+o,id,context);
 return publications.at(-1)?.data;
}
function setup(status=JS_Active,pins=[pin('pin-high')],parentStatus=JS_Active){return catalogueQuest('q1',[catalogueGoal('o1',status,pins)],parentStatus);}
function failure(reason,focus=false){const d=details('q1','o1',31,'browse:1',focus);assert.equal(d.success,false);assert.equal(d.reason,reason);assert.equal(d.focusSubmitted,false);assert.equal(d.title,'');assert.ok(!publications.some(x=>x.event==='map.show.pin.from.list'));return d;}
'''
TESTS=r'''
test('explicit untracked objective returns correlated native localized details',()=>{const q=setup();const g=q.children[0].children[0];counts.set(g,' 2/7');q.children.unshift(group([description('late',3,JS_Success),description('early',1),description('hidden',0,JS_Inactive)]));locale='PL';const d=details();assert.equal(d.success,true);assert.equal(d.schemaVersion,1);assert.equal(d.requestId,31);assert.equal(d.context,'browse:1');assert.equal(d.questId,'quest:q1');assert.equal(d.id,'journal:o1');assert.equal(d.questTitle,'PL:title-q1');assert.equal(d.title,'PL:title-o1 2/7');assert.equal(d.description,'PL:early<br>PL:late<br>');assert.equal(d.tracked,false);assert.equal(d.hasPin,true);assert.equal(d.focusRequested,false);assert.equal(d.focusSubmitted,false);});
test('first description group only and equal order retain native child order',()=>{const q=setup();q.children.unshift(group([description('a',2),description('b',2)]),group([description('ignored',0)]));assert.equal(details().description,'EN:a<br>EN:b<br>');});
test('native empty description localization is retained',()=>{setup();assert.equal(details().description,'EN:panel_journal_quest_empty_description');});
test('completed and failed objective details are readable without focus',()=>{for(const [status,state] of [[JS_Success,'completed'],[JS_Failed,'failed']]){reset();setup(status);const d=details();assert.equal(d.success,true);assert.equal(d.state,state);assert.equal(d.nativeStatus,status);assert.equal(d.questState,'active');}});
test('native tracked flag is actual GUID equality, not focus intent',()=>{const q=setup();tracked=q;assert.equal(details().tracked,true);tracked=catalogueQuest('other',[]);assert.equal(details().tracked,false);});
test('active explicit focus sends stock unique pins and truthful untracked fallback',()=>{setup(JS_Active,[pin('pin-high'),pin('pin-high'),pin(''),pin('pin-low')]);const d=details('q1','o1',90,'browse:focus',true);assert.equal(d.success,true);assert.equal(d.focusRequested,true);assert.equal(d.focusSubmitted,true);assert.deepEqual(publications.map(x=>x.event),['map.show.pin.from.list','map.planner.objective.details']);const p=publications[0].data;assert.deepEqual(p.array,[-1,17]);assert.equal(p.fallbackData.tracked,false);assert.equal(p.travelerDetailRequestId,90);assert.equal(p.travelerDetailContext,'browse:focus');assert.ok(!calls.some(x=>x.includes('SetTracked')));});
test('completed failed or completed-parent focus cannot submit',()=>{for(const [s,qs] of [[JS_Success,JS_Active],[JS_Failed,JS_Active],[JS_Active,JS_Success]]){reset();setup(s,undefined,qs);failure('not_active',true);}});
test('pinless focus is truthful unavailable without stock tooltip side effects',()=>{setup(JS_Active,[pin('')]);failure('no_pin',true);});
test('inactive native quest or objective is never revealed by details',()=>{for(const [s,qs] of [[JS_Inactive,JS_Active],[JS_Active,JS_Inactive]]){reset();setup(s,undefined,qs);failure('not_revealed');}});
test('unsupported native statuses fail closed',()=>{setup(99);failure('unsupported_status');});
test('explicit foreign parent rejects before focus',()=>{const q=setup();q.children[0].children[0].parent=catalogueQuest('foreign',[]);failure('parent_mismatch',true);});
test('missing objective never falls back to tracked selection',()=>{setup();tracked=questFixtures[0];const d=details('q1','missing');assert.equal(d.reason,'not_found');assert.equal(d.id,'journal:missing');assert.ok(!calls.includes('GetTrackedQuest'));});
test('duplicate objective tags across native activated quests reject focus',()=>{setup();catalogueQuest('q2',[catalogueGoal('o1',JS_Inactive)]);failure('duplicate_identity',true);});
test('duplicate quest tags or quest/objective tag collision reject',()=>{setup();catalogueQuest('q1',[]);failure('duplicate_identity');reset();setup();catalogueQuest('o1',[]);failure('duplicate_identity');});
test('native tag roundtrip must preserve requested GUID',()=>{setup();entries.set('o1',catalogueGoal('foreign'));failure('identity_mismatch',true);});
test('partial activation results cannot resolve a request',()=>{setup();truncated=true;failure('partial_quest_query');});
test('positive token and bounded context guard all native reads',()=>{details('q1','o1',0);details('q1','o1',-1);assert.deepEqual(publications,[]);assert.deepEqual(calls,[]);for(const c of ['', 'x'.repeat(129)]){const d=details('q1','o1',1,c);assert.equal(d.reason,'invalid_context');assert.equal(d.context,'');}assert.deepEqual(calls,[]);});
test('malformed qualified IDs never coerce strings into native names',()=>{for(const [q,o] of [['bad','journal:o1'],['quest:q1','wrong:o1'],['quest:a b','journal:o1'],['quest:'+ 'x'.repeat(89),'journal:o1'],['quest:q1','journal:q1']]){OnPlannerRequestObjectiveDetails(q,o,1,'browse');assert.equal(publications.at(-1).data.reason,'invalid_identity');}assert.deepEqual(calls,[]);});
test('session or native manager loss rejects read before pin-list publication',()=>{for(const mode of ['lost','replaced']){reset();const q=setup();statusReadHook=e=>{if(e===q)theGame=mode==='lost'?null:{GetJournalManager(){return {};}};};failure('session_changed',true);}});
test('status drift and count drift invalidate fresh details',()=>{const q=setup();const g=q.children[0].children[0];let count=0;statusReadHook=e=>{if(e===g&&++count===2)statuses.set(g,JS_Success);};failure('journal_changed',true);reset();setup();queryCounts=[1,2];failure('journal_changed');});
test('inactive description becoming revealed invalidates stale prose',()=>{const q=setup();const e=description('later',0,JS_Inactive);q.children.unshift(group([e]));let count=0;statusReadHook=x=>{if(x===e&&++count===2)statuses.set(e,JS_Active);};failure('journal_changed');});
test('bounds reject oversized native query hierarchy descriptions and pins',()=>{queryCounts=[257];failure('quest_bound');reset();const q=setup();q.GetNumChildren=()=>257;failure('hierarchy_bound');reset();const q2=setup();q2.children.unshift(group(Array.from({length:257},()=>description('x'))));failure('description_bound');reset();const q3=setup();q3.children[0].children[0].GetNumChildren=()=>129;failure('pin_bound');});
test('frozen journal and tracking remain unchanged by explicit focus',()=>{const q=setup();lockGraph(q);const before=JSON.stringify(q,(k,v)=>k==='parent'?v?.guid:v);assert.equal(details('q1','o1',1,'browse',true).success,true);assert.equal(JSON.stringify(q,(k,v)=>k==='parent'?v?.guid:v),before);});
if(failed)process.exit(1);console.log(passed+' explicit objective detail tests passed');
'''
def run(source):
    with tempfile.TemporaryDirectory(prefix='traveler-objective-details-') as directory:
        path=Path(directory)/'test.js';path.write_text(PREAMBLE+transpile(source)+TESTS)
        return subprocess.run(['node',str(path)],text=True,capture_output=True,timeout=30)
def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='')
    if r.returncode:raise SystemExit(r.returncode)
    if '--mutations' in sys.argv:
        mutations={
          'parent ownership ignored':('!parentQuest || parentQuest.guid != selectedQuest.guid','!parentQuest'),
          'foreign objective duplication accepted':('questMatches > 1 || objectiveMatches > 1','questMatches > 1'),
          'tracked falsely forced':('tracked = false;\n            if (trackedQuest) tracked = trackedQuest.guid == selectedQuest.guid;','tracked = true;'),
          'completed focus accepted':('if (reason == "" && focus && (questStatus != JS_Active || objectiveStatus != JS_Active))','if (false)'),
          'native tracking mutation':('trackedQuest = journal.GetTrackedQuest();','trackedQuest = journal.GetTrackedQuest(); journal.SetTrackedQuest(selectedQuest);'),
        }
        for name,(before,after) in mutations.items():
            assert before in source,name;r=run(source.replace(before,after));assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,name
        print(str(len(mutations))+' detail/focus behavioral mutations rejected')
    print('Source SHA256 '+hashlib.sha256(source.encode()).hexdigest())
if __name__=='__main__':main()

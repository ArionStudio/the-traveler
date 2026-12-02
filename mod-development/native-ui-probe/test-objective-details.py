"""Execute actual isolated WS detail/focus source against bounded native fixtures.
Native compilation, shown-map pin availability, and runtime centering are separate proofs.
"""
from pathlib import Path
import importlib.util
import subprocess
import tempfile
import sys
import hashlib
import re
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_objective_details.ws'
OWNER_SOURCE=ROOT/'source/planner_journal_browser_owner.ws'
spec=importlib.util.spec_from_file_location('catalogue_test',ROOT/'test-journal-catalogue.py')
CAT=importlib.util.module_from_spec(spec);spec.loader.exec_module(CAT)
def transpile(source):
    source=re.sub(r'@add(?:Field|Method)\(CR4GuiManager\)', '', source)
    source=re.sub(r'@addField\(CR4MapMenu\)', '', source).replace('private var ', 'var ')
    return CAT.transpile(source).replace(': EJournalStatus','').replace('NULL','null')
PREAMBLE=CAT.PREAMBLE+r'''
const BROWSE_CONTEXT='journal-browser:1:e:1:g:1:details';
let worldFixture,configureCalls,trackedReadHook;
const FlashArgString=x=>x,FlashArgInt=x=>x;
function GetMenuFlash(){return {GetMemberFlashFunction(name){assert.equal(name,'ConfigureTravelerJournalBrowser');return {InvokeSelfThreeArgs(seed,owner,generation){configureCalls.push({seed,owner,generation});}};}};}
function resetMapOwner(){travelerJournalBrowserOwner='';travelerJournalBrowserGeneration=0;travelerJournalBrowserLastRequest=0;travelerJournalBrowserActive=false;travelerJournalBrowserRequestActive=false;travelerJournalBrowserWorld=null;travelerJournalBrowserJournal=null;travelerJournalBrowserGUI=null;}
const detailResetBase=reset;
reset=function(){detailResetBase();worldFixture={};configureCalls=[];trackedReadHook=null;travelerJournalBrowserOwnerSerial=0;resetMapOwner();guiFixture={TravelerJournalBrowserAllocateOwner};theGame=Object.freeze({...fixtureGame,GetWorld(){return worldFixture;}});OnPlannerOpenJournalBrowser('seed:1');};
nativeReads.GetTrackedQuest=function(){calls.push('GetTrackedQuest');if(trackedReadHook)trackedReadHook();return tracked;};
function details(q='q1',o='o1',id=31,context=BROWSE_CONTEXT,focus=false){
 (focus?OnPlannerFocusCatalogueObjective:OnPlannerRequestObjectiveDetails)('quest:'+q,'journal:'+o,id,context);
 return publications.at(-1)?.data;
}
function setup(status=JS_Active,pins=[pin('pin-high')],parentStatus=JS_Active){return catalogueQuest('q1',[catalogueGoal('o1',status,pins)],parentStatus);}
function failure(reason,focus=false){const d=details('q1','o1',31,BROWSE_CONTEXT,focus);assert.equal(d.success,false);assert.equal(d.reason,reason);assert.equal(d.focusSubmitted,false);assert.equal(d.title,'');assert.ok(!publications.some(x=>x.event==='map.show.pin.from.list'));return d;}
'''
TESTS=r'''
test('explicit untracked objective returns correlated native localized details',()=>{const q=setup();const g=q.children[0].children[0];counts.set(g,' 2/7');q.children.unshift(group([description('late',3,JS_Success),description('early',1),description('hidden',0,JS_Inactive)]));locale='PL';const d=details();assert.equal(d.success,true);assert.equal(d.schemaVersion,1);assert.equal(d.requestId,31);assert.equal(d.context,BROWSE_CONTEXT);assert.equal(d.questId,'quest:q1');assert.equal(d.id,'journal:o1');assert.equal(d.questTitle,'PL:title-q1');assert.equal(d.title,'PL:title-o1 2/7');assert.equal(d.description,'PL:early<br>PL:late<br>');assert.equal(d.tracked,false);assert.equal(d.hasPin,true);assert.equal(d.focusRequested,false);assert.equal(d.focusSubmitted,false);});
test('first description group only and equal order retain native child order',()=>{const q=setup();q.children.unshift(group([description('a',2),description('b',2)]),group([description('ignored',0)]));assert.equal(details().description,'EN:a<br>EN:b<br>');});
test('native empty description localization is retained',()=>{setup();assert.equal(details().description,'EN:panel_journal_quest_empty_description');});
test('completed and failed objective details are readable without focus',()=>{for(const [status,state] of [[JS_Success,'completed'],[JS_Failed,'failed']]){reset();setup(status);const d=details();assert.equal(d.success,true);assert.equal(d.state,state);assert.equal(d.nativeStatus,status);assert.equal(d.questState,'active');}});
test('native tracked flag is actual GUID equality, not focus intent',()=>{const q=setup();tracked=q;assert.equal(details().tracked,true);tracked=catalogueQuest('other',[]);assert.equal(details('q1','o1',32).tracked,false);});
test('active explicit focus sends stock unique pins and truthful untracked fallback',()=>{setup(JS_Active,[pin('pin-high'),pin('pin-high'),pin(''),pin('pin-low')]);const d=details('q1','o1',90,BROWSE_CONTEXT,true);assert.equal(d.success,true);assert.equal(d.focusRequested,true);assert.equal(d.focusSubmitted,true);assert.deepEqual(publications.map(x=>x.event),['map.show.pin.from.list','map.planner.objective.details']);const p=publications[0].data;assert.deepEqual(p.array,[-1,17]);assert.equal(p.fallbackData.tracked,false);assert.equal(p.travelerDetailRequestId,90);assert.equal(p.travelerDetailContext,BROWSE_CONTEXT);assert.ok(!calls.some(x=>x.includes('SetTracked')));});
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
test('malformed qualified IDs never coerce strings into native names',()=>{for(const [q,o] of [['bad','journal:o1'],['quest:q1','wrong:o1'],['quest:'+ 'x'.repeat(1025),'journal:o1'],['quest:q1','journal:q1']]){OnPlannerRequestObjectiveDetails(q,o,1,BROWSE_CONTEXT);assert.equal(publications.at(-1).data.reason,'invalid_identity');}assert.deepEqual(calls,[]);});
test('session or native manager loss rejects read before pin-list publication',()=>{for(const mode of ['lost','replaced']){reset();const q=setup();statusReadHook=e=>{if(e===q)theGame=mode==='lost'?null:{...theGame,GetJournalManager(){return {};}};};failure('session_changed',true);}});
test('status drift and count drift invalidate fresh details',()=>{const q=setup();const g=q.children[0].children[0];let count=0;statusReadHook=e=>{if(e===g&&++count===2)statuses.set(g,JS_Success);};failure('journal_changed',true);reset();setup();queryCounts=[1,2];failure('journal_changed');});
test('inactive description becoming revealed invalidates stale prose',()=>{const q=setup();const e=description('later',0,JS_Inactive);q.children.unshift(group([e]));let count=0;statusReadHook=x=>{if(x===e&&++count===2)statuses.set(e,JS_Active);};failure('journal_changed');});
test('bounds reject oversized native query hierarchy descriptions and pins',()=>{queryCounts=[257];failure('quest_bound');reset();const q=setup();q.GetNumChildren=()=>257;failure('hierarchy_bound');reset();const q2=setup();q2.children.unshift(group(Array.from({length:257},()=>description('x'))));failure('description_bound');reset();const q3=setup();q3.children[0].children[0].GetNumChildren=()=>129;failure('pin_bound');});
test('frozen journal and tracking remain unchanged by explicit focus',()=>{const q=setup();lockGraph(q);const before=JSON.stringify(q,(k,v)=>k==='parent'?v?.guid:v);assert.equal(details('q1','o1',1,BROWSE_CONTEXT,true).success,true);assert.equal(JSON.stringify(q,(k,v)=>k==='parent'?v?.guid:v),before);});
test('native owner is allocated once per map with incrementing binding generation',()=>{assert.deepEqual(configureCalls,[{seed:'seed:1',owner:'journal-browser:1',generation:1}]);OnPlannerCloseJournalBrowser('journal-browser:1',1);OnPlannerOpenJournalBrowser('seed:2');assert.deepEqual(configureCalls.at(-1),{seed:'seed:2',owner:'journal-browser:1',generation:2});resetMapOwner();OnPlannerOpenJournalBrowser('seed:3');assert.deepEqual(configureCalls.at(-1),{seed:'seed:3',owner:'journal-browser:2',generation:1});});
test('closed old map generation and foreign owner cannot read or center',()=>{setup();OnPlannerCloseJournalBrowser('journal-browser:1',1);failure('browser_not_bound',true);assert.deepEqual(calls,[]);OnPlannerOpenJournalBrowser('newseed');assert.equal(details().reason,'foreign_owner');assert.equal(details('q1','o1',32,'journal-browser:2:e:1:g:2:details').reason,'foreign_owner');assert.deepEqual(calls,[]);});
test('older repeated request cannot center even when its objective remains active',()=>{setup();assert.equal(details('q1','o1',32).success,true);assert.equal(details('q1','o1',31,BROWSE_CONTEXT,true).reason,'stale_request');assert.equal(details('q1','o1',32,BROWSE_CONTEXT,true).reason,'stale_request');assert.ok(!publications.some(x=>x.event==='map.show.pin.from.list'));});
test('matching cancel burns queued nonce and stale close cannot invalidate new binding',()=>{setup();OnPlannerCancelJournalBrowserRequest(41,BROWSE_CONTEXT);assert.equal(details('q1','o1',41,BROWSE_CONTEXT,true).reason,'stale_request');OnPlannerOpenJournalBrowser('seed:2');OnPlannerCloseJournalBrowser('journal-browser:1',1);assert.equal(details('q1','o1',42,'journal-browser:1:e:2:g:2:details').success,true);});
test('owner world and GUI replacement reject before native query',()=>{setup();worldFixture={};failure('owner_changed',true);assert.deepEqual(calls,[]);reset();setup();guiFixture={TravelerJournalBrowserAllocateOwner};failure('owner_changed',true);assert.deepEqual(calls,[]);});
test('GUI serial and map generation exhaustion fail without wrap/configuration',()=>{OnPlannerCloseJournalBrowser('journal-browser:1',1);resetMapOwner();travelerJournalBrowserOwnerSerial=2147483647;const before=configureCalls.length;OnPlannerOpenJournalBrowser('seed');assert.equal(configureCalls.length,before);assert.equal(travelerJournalBrowserOwner,'');reset();travelerJournalBrowserGeneration=2147483647;const count=configureCalls.length;OnPlannerOpenJournalBrowser('seed');assert.equal(configureCalls.length,count);});
test('reentrant close or newer request during read prevents stock centering',()=>{for(const action of [()=>OnPlannerCloseJournalBrowser('journal-browser:1',1),()=>OnPlannerCancelJournalBrowserRequest(100,BROWSE_CONTEXT)]){reset();const q=setup();statusReadHook=e=>{if(e===q)action();};failure('owner_changed',true);}});
test('matching active cancellation retires request and foreign cancellation cannot retire newer one',()=>{assert.equal(TravelerJournalBrowserAcceptRequest(10,BROWSE_CONTEXT),'');assert.equal(TravelerJournalBrowserRequestCurrent(10,BROWSE_CONTEXT),true);OnPlannerCancelJournalBrowserRequest(10,BROWSE_CONTEXT);assert.equal(TravelerJournalBrowserRequestCurrent(10,BROWSE_CONTEXT),false);assert.equal(TravelerJournalBrowserAcceptRequest(11,BROWSE_CONTEXT),'');OnPlannerCancelJournalBrowserRequest(10,BROWSE_CONTEXT);assert.equal(TravelerJournalBrowserRequestCurrent(11,BROWSE_CONTEXT),true);OnPlannerCancelJournalBrowserRequest(11,'foreign');assert.equal(TravelerJournalBrowserRequestCurrent(11,BROWSE_CONTEXT),true);});
test('late matching cancellation during native tracked read cannot submit focus',()=>{setup();trackedReadHook=()=>OnPlannerCancelJournalBrowserRequest(31,BROWSE_CONTEXT);failure('owner_changed',true);});
test('consumed read retires only matching intent without clearing newer one',()=>{setup();assert.equal(details().success,true);assert.equal(TravelerJournalBrowserRequestCurrent(31,BROWSE_CONTEXT),false);assert.equal(TravelerJournalBrowserAcceptRequest(32,BROWSE_CONTEXT),'');TravelerJournalBrowserCompleteRequest(31,BROWSE_CONTEXT);assert.equal(TravelerJournalBrowserRequestCurrent(32,BROWSE_CONTEXT),true);});
test('rejected duplicate request cannot retire an accepted current intent',()=>{setup();assert.equal(TravelerJournalBrowserAcceptRequest(32,BROWSE_CONTEXT),'');assert.equal(details('q1','o1',32).reason,'stale_request');assert.equal(TravelerJournalBrowserRequestCurrent(32,BROWSE_CONTEXT),true);});
test('actual native spaces apostrophe GUID suffix and Unicode IDs roundtrip exact details',()=>{const qtag="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476";const otag='目标 | phase:one\nstep "quote"';catalogueQuest(qtag,[catalogueGoal(otag)]);const d=details(qtag,otag);assert.equal(d.success,true);assert.equal(d.questId,'quest:'+qtag);assert.equal(d.id,'journal:'+otag);});
test('full1024unit native tags remain untruncated in explicit detail correlation',()=>{const qtag='q'.repeat(1024),otag='o'.repeat(1024);catalogueQuest(qtag,[catalogueGoal(otag)]);const d=details(qtag,otag);assert.equal(d.success,true);assert.equal(d.questId.length,1030);assert.equal(d.id.length,1032);});

test('owner diagnostics show attempt and native configure submission without claiming AS acceptance',()=>{assert.equal(diagnostics.length,2);assert.match(diagnostics[0],/stage=owner_open_attempt\|schema=1\|request=0\|context=seed:1\|/);assert.match(diagnostics[1],/stage=owner_configure_submitted\|schema=1\|request=0\|context=seed:1\|owner=journal-browser:1\|generation=1\|active=true\|/);});
test('successful detail and focus receipts correlate and identify each transport stage',()=>{setup();diagnostics=[];const d=details('q1','o1',90,BROWSE_CONTEXT,true);assert.equal(d.success,true);const stages=diagnostics.map(x=>x.match(/stage=([^|]+)/)[1]);assert.deepEqual(stages,['detail_attempt','request_attempt','request_accepted','focus_list_submitted','detail_published','request_retired']);for(const line of diagnostics)assert.match(line,/\|request=90\|context=journal-browser:1:e:1:g:1:details\|owner=journal-browser:1\|generation=1\|/);assert.match(diagnostics.find(x=>x.includes('stage=detail_published')),/\|reason=\|quests=1\|objectives=1\|focus_requested=true\|focus_submitted=true$/);});
test('receipt publication stage follows actual native Flash publication',()=>{setup();diagnostics=[];const original=LogChannel;let witnessed=false;LogChannel=(channel,text)=>{if(text.includes('|stage=detail_published|')){assert.equal(publications.at(-1).event,'map.planner.objective.details');witnessed=true;}original(channel,text);};try{details();assert.equal(witnessed,true);}finally{LogChannel=original;}});
test('missing objective and stale request report exact reasons without native prose',()=>{setup();diagnostics=[];details('q1','missing',31);assert.match(diagnostics.find(x=>x.includes('stage=detail_published')),/\|reason=not_found\|/);details('q1','o1',31,BROWSE_CONTEXT,true);assert.match(diagnostics.find(x=>x.includes('stage=request_rejected')),/\|reason=stale_request\|/);assert.ok(!diagnostics.some(x=>x.includes('stage=focus_list_submitted')));});
test('diagnostics redact delimiter/newline contexts and omit full tags or localized titles',()=>{const qtag="SECRET quest's title | full tag",otag='SECRET objective tag';catalogueQuest(qtag,[catalogueGoal(otag)]);diagnostics=[];details(qtag,otag,31,'bad\n|injected=1');assert.ok(diagnostics.length>0);for(const line of diagnostics){assert.ok(line.length<=600);assert.ok(!/[\r\n]/.test(line));assert.ok(!line.includes('SECRET'));assert.ok(!line.includes('injected'));assert.ok(!line.includes('title-'));}assert.match(diagnostics[0],/\|context=redacted\|/);});
test('invalid token diagnostic remains read-only and never publishes a Flash response',()=>{diagnostics=[];details('q1','o1',0);assert.deepEqual(calls,[]);assert.deepEqual(publications,[]);assert.equal(diagnostics.length,1);assert.match(diagnostics[0],/stage=detail_rejected\|schema=1\|request=0\|/);assert.match(diagnostics[0],/\|reason=invalid_request\|/);});
test('close cancellation and stale close retain truthful structural receipts',()=>{assert.equal(TravelerJournalBrowserAcceptRequest(4,BROWSE_CONTEXT),'');diagnostics=[];OnPlannerCancelJournalBrowserRequest(4,BROWSE_CONTEXT);assert.match(diagnostics[0],/stage=request_cancelled.*\|intent_active=false\|/);OnPlannerCloseJournalBrowser('journal-browser:1',1);assert.match(diagnostics[1],/stage=owner_closed.*\|active=false\|intent_active=false\|/);OnPlannerCloseJournalBrowser('foreign',1);assert.match(diagnostics[2],/stage=owner_close_rejected.*\|reason=stale_or_foreign\|/);});
test('bound diagnostics remain a fixed small count per explicit operation',()=>{setup();diagnostics=[];details('q1','o1',31);assert.equal(diagnostics.length,5);diagnostics=[];details('q1','o1',32,BROWSE_CONTEXT,true);assert.equal(diagnostics.length,6);assert.ok(diagnostics.every(x=>x.startsWith('TRAVELER_JOURNAL_BROWSER|')&&x.length<=600));});
if(failed)process.exit(1);console.log(passed+' explicit objective detail tests passed');
'''
def run(source,owner_source=None):
    with tempfile.TemporaryDirectory(prefix='traveler-objective-details-') as directory:
        path=Path(directory)/'test.js';path.write_text(PREAMBLE+transpile(OWNER_SOURCE.read_text() if owner_source is None else owner_source)+transpile(source)+TESTS)
        return subprocess.run(['node',str(path)],text=True,capture_output=True,timeout=30)
def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='')
    if r.returncode:raise SystemExit(r.returncode)
    if '--mutations' in sys.argv:
        mutations={
          'detail publication receipt removed':('TravelerJournalBrowserReceipt("detail_published", requestId, context, reason, focus, focusSubmitted, activated.Size(), objectiveCount);', ''),
          'parent ownership ignored':('!parentQuest || parentQuest.guid != selectedQuest.guid','!parentQuest'),
          'foreign objective duplication accepted':('questMatches > 1 || objectiveMatches > 1','questMatches > 1'),
          'tracked falsely forced':('tracked = false;\n            if (trackedQuest) tracked = trackedQuest.guid == selectedQuest.guid;','tracked = true;'),
          'completed focus accepted':('if (reason == "" && focus && (questStatus != JS_Active || objectiveStatus != JS_Active))','if (false)'),
          'native tracking mutation':('trackedQuest = journal.GetTrackedQuest();','trackedQuest = journal.GetTrackedQuest(); journal.SetTrackedQuest(selectedQuest);'),
        }
        for name,(before,after) in mutations.items():
            assert before in source,name;r=run(source.replace(before,after));assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,name
        owner_source=OWNER_SOURCE.read_text();assert not re.search(r'\bsaved\s+var\b',owner_source)
        owner_mutations={
          'owner configure submission receipt removed':('TravelerJournalBrowserReceipt("owner_configure_submitted", 0, seed, "", false, false, -1, -1);', ''),
          'raw context receipt injection':('TravelerJournalBrowserReceiptContext(context)', 'context'),
          'stale native request accepted':('requestId <= 0 || requestId <= travelerJournalBrowserLastRequest','requestId <= 0'),
          'owner generation ignored':(' && StrMid(context, StrLen(context) - StrLen(suffix), StrLen(suffix)) == suffix',''),
          'native close ignored':('if (travelerJournalBrowserActive && owner == travelerJournalBrowserOwner && generation == travelerJournalBrowserGeneration)','if (false)'),
        }
        for name,(before,after) in owner_mutations.items():
            assert before in owner_source,name;r=run(source,owner_source.replace(before,after));assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,name
        print(str(len(mutations)+len(owner_mutations))+' detail/focus/owner behavioral mutations rejected')
    print('Source SHA256 '+hashlib.sha256(source.encode()).hexdigest())
if __name__=='__main__':main()

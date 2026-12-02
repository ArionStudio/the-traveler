#!/usr/bin/env python3
"""Execute actual candidate WS membership/store/lifecycle logic with native fixtures.
Syntax lowering preserves source control flow; native classes/struct value semantics
and clocks are explicit boundaries. No editor/AVM2/load/save/runtime proof.
"""
import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile
import sys

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_manual_selection.ws'
PROBE=ROOT.parent/'verification/probes/traveler_manual_selection_probe.ws'
spec=importlib.util.spec_from_file_location('manual_owner_test',ROOT/'test-objective-details.py')
NATIVE=importlib.util.module_from_spec(spec);spec.loader.exec_module(NATIVE)

def transpile(source):
    # WitcherScript optional primitives receive their zero value when omitted;
    # JavaScript needs an explicit default to model the native string boundary.
    # This lowering changes declarations only, never mutation/guard logic.
    source=re.sub(r"\boptional\s+(\w+)\s*:\s*string(?=\s*[,)])", r'\1 : string = ""', source)
    source=re.sub(r"\boptional\s+", "", source)
    factories=[]
    def structure(match):
        name,body=match.groups(); fields=[]
        for declaration in re.finditer(r'var\s+([^:;]+)\s*:\s*(array<\w+>|\w+)\s*;',body):
            kind=declaration.group(2)
            default='new WSArray()' if kind.startswith('array<') else {'int':'0','bool':'false','string':'""','EJournalStatus':'0'}.get(kind,'null')
            fields += [n.strip()+':'+default for n in declaration.group(1).split(',')]
        factories.append('function '+name+'(){return {'+','.join(fields)+'};}')
        return ''
    source=re.sub(r'struct (TravelerManual\w+)\s*\{([^}]+)\}',structure,source)
    source=re.sub(r'var\s+(\w+)\s*:\s*(TravelerManual\w+)\s*;',r'var \1 : \2 = \2();',source)
    source=re.sub(r'@wrapMethod\(CR4GuiManager\)', '',source)
    source=re.sub(r':\s*array<TravelerManual\w+>(?=[\s,)\{])', '', source)
    lowered=NATIVE.transpile(source)
    lowered=re.sub(r':\s*(?:TravelerManual\w+|CWorld|EJournalStatus)(?=[\s,)\{])','',lowered)
    # One native GUI instance in this fixture; this is a class-ownership boundary,
    # not a substitute implementation of membership or request validation.
    lowered=re.sub(r'\bthis\b','guiFixture',lowered)
    assert not re.search(r'@|\bstruct\b|:\s*TravelerManual',lowered)
    return '\n'.join(factories)+'\n'+lowered

PREAMBLE=NATIVE.PREAMBLE+r'''
let wrappedCalls;
function wrappedMethod(...args){wrappedCalls.push(args);}
WSArray.prototype.Erase=function(index){this.splice(index,1);};
WSArray.prototype.Clear=function(){this.length=0;};
const manualResetBase=reset;
function bindMethods(){
 guiFixture.GetRootMenu=()=>mapFixture;
 Object.assign(guiFixture,{TravelerManualSelectionCheck,TravelerManualSelectionInvalidate,TravelerManualSelectionReceipt,TravelerManualSelectionGetEpoch,TravelerManualSelectionGetRevision,TravelerManualSelectionGetCount,TravelerManualSelectionBeginEmpty,TravelerManualSelectionRead,TravelerManualSelectionAdd,TravelerManualSelectionRemove,TravelerManualSelectionMove,TravelerManualProbePhaseReceipt,TravelerManualProbePhaseCheck,TravelerManualProbePhaseCleanup,TravelerManualProbeHold,TravelerManualProbeResume});
}
const mapFixture={kind:"CR4MapMenu",GetSubMenu(){return null;},TravelerManualSelectionBrowserCurrent,TravelerManualSelectionGetOwner,TravelerManualSelectionGetGeneration};
reset=function(){manualResetBase();travelerManualSelectionPairs=new WSArray();travelerManualSelectionEpoch=0;travelerManualSelectionRevision=0;travelerManualSelectionActive=false;travelerManualSelectionWorld=travelerManualSelectionJournal=null;wrappedCalls=[];travelerManualProbePairs=new WSArray();travelerManualProbeToken=travelerManualProbeLastToken=travelerManualProbeEpoch=travelerManualProbeRevision=0;travelerManualProbeOwner="";travelerManualProbeActive=travelerManualProbeReady=false;bindMethods();theGame=Object.freeze({...theGame,GetLocalTimeAsMilliseconds(){return localClocks.length?localClocks.shift():100;}});diagnostics=[];};
function args(token=1,epoch=travelerManualSelectionEpoch,revision=travelerManualSelectionRevision,owner=travelerJournalBrowserOwner,generation=travelerJournalBrowserGeneration){return [mapFixture,owner,generation,epoch,revision,token];}
function begin(){return TravelerManualSelectionBeginEmpty(...args());}
function add(q='q',o='a',token=1){return TravelerManualSelectionAdd(...args(token),'quest:'+q,'journal:'+o);}
function remove(q='q',o='a',token=1){return TravelerManualSelectionRemove(...args(token),'quest:'+q,'journal:'+o);}
function move(q='q',o='a',target=0,token=1){return TravelerManualSelectionMove(...args(token),'quest:'+q,'journal:'+o,target);}
function read(token=1){return TravelerManualSelectionRead(...args(token));}
function members(){return Array.from(travelerManualSelectionPairs,p=>[p.questId,p.objectiveId]);}
function twoGoals(){const a=catalogueGoal('a'),b=catalogueGoal('b');catalogueQuest('q',[a,b]);return {a,b};}
'''

TESTS=r'''
test('explicit empty epoch required before any read or edit',()=>{twoGoals();assert.equal(read().reason,'selection_invalidated');assert.equal(add(),'selection_invalidated');assert.equal(begin(),'');assert.equal(travelerManualSelectionEpoch,1);assert.equal(read().success,true);assert.equal(travelerManualSelectionPairs.length,0);});
test('add remove never changes native completion or tracking',()=>{const {a}=twoGoals();begin();assert.equal(add(),'');assert.equal(read().rows[0].completed,false);assert.equal(remove(),'');assert.equal(statuses.get(a),JS_Active);assert.deepEqual(members(),[]);assert.ok(!calls.includes('GetTrackedQuest'));});
test('manual move preserves exact order and never certifies unknown dependencies',()=>{twoGoals();begin();add();add('q','b');assert.equal(move('q','a',1),'');assert.deepEqual(members(),[['quest:q','journal:b'],['quest:q','journal:a']]);assert.equal(read().rows[1].completed,false);assert.ok(diagnostics.every(x=>x.includes('|dependencies=unknown|navigation=false')));});
test('fresh completion older statuses inactive and failed retain selected rows',()=>{const {a}=twoGoals();begin();add();add('q','b');statuses.set(a,JS_Success);assert.equal(read().rows[0].completed,true);statuses.set(a,JS_Active);assert.equal(read().rows[0].completed,false);statuses.set(a,JS_Inactive);assert.equal(read().rows[0].resolved,false);statuses.set(a,JS_Failed);assert.equal(read().rows[0].objectiveState,'failed');assert.deepEqual(members(),[['quest:q','journal:a'],['quest:q','journal:b']]);});
test('new eligible objectives never auto insert',()=>{twoGoals();begin();add();read();assert.deepEqual(members(),[['quest:q','journal:a']]);});
test('complete absent row remains unrevealed and does not delete selection',()=>{twoGoals();begin();add();questFixtures=[];const r=read();assert.equal(r.success,true);assert.equal(r.rows[0].objectiveState,'unrevealed');assert.deepEqual(members(),[['quest:q','journal:a']]);});
test('opaque1024 tags Unicode controls and delimiter collision stay separate',()=>{const q="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476",o="東京😀\n|Ciri's step";catalogueQuest(q,[catalogueGoal(o)]);begin();assert.equal(add(q,o),'');assert.deepEqual(members(),[['quest:'+q,'journal:'+o]]);assert.equal(read().rows[0].objectiveId,'journal:'+o);assert.equal(remove(q,o),'');reset();const qa='left|journal:middle',qb='left',oa='right',ob='middle|journal:right';assert.equal('quest:'+qa+'|journal:'+oa,'quest:'+qb+'|journal:'+ob);catalogueQuest(qa,[catalogueGoal(oa)]);catalogueQuest(qb,[catalogueGoal(ob)]);begin();add(qa,oa);add(qb,ob);assert.equal(remove(qa,oa),'');assert.deepEqual(members(),[['quest:'+qb,'journal:'+ob]]);});
test('per tag and64 membership bounds reject atomically',()=>{const goals=Array.from({length:65},(_,i)=>catalogueGoal('g'+i));catalogueQuest('q',goals);begin();for(let i=0;i<64;i++)assert.equal(add('q','g'+i),'');const before=members();assert.equal(add('q','g64'),'selection_bound');assert.deepEqual(members(),before);reset();catalogueQuest('q',[catalogueGoal('x'.repeat(1024))]);begin();assert.equal(add('q','x'.repeat(1024)),'');assert.equal(add('q','x'.repeat(1025)),'invalid_identity');});
test('duplicate stop cannot change parent or duplicate membership',()=>{twoGoals();begin();add();const before=members();assert.equal(add(),'duplicate_stop');assert.equal(add('other','a'),'duplicate_stop');assert.deepEqual(members(),before);});
test('GUID roundtrip and actual parent mismatch reject add without membership',()=>{const {a}=twoGoals();begin();a.parent=catalogueQuest('foreign',[]);assert.equal(add(),'parent_mismatch');assert.deepEqual(members(),[]);reset();twoGoals();begin();entries.set('a',catalogueGoal('foreign'));assert.equal(add(),'identity_mismatch');assert.deepEqual(members(),[]);});
test('duplicate native identities and cross kind tag collision fail add',()=>{twoGoals();catalogueQuest('other',[catalogueGoal('a')]);begin();assert.equal(add(),'duplicate_identity');assert.deepEqual(members(),[]);reset();catalogueQuest('q',[catalogueGoal('q')]);begin();assert.equal(add('q','q'),'invalid_identity');});
test('missing failed and inactive native objectives cannot join new selection',()=>{const {a}=twoGoals();begin();assert.equal(add('q','missing'),'unavailable_stop');statuses.set(a,JS_Failed);assert.equal(add(),'unavailable_stop');statuses.set(a,JS_Inactive);assert.equal(add(),'unavailable_stop');statuses.set(a,JS_Success);assert.equal(add(),'');});
test('partial and malformed native reads fail with empty output but retain membership',()=>{twoGoals();begin();add();truncated=true;assert.equal(read().reason,'partial_quest_query');assert.equal(read().rows.length,0);assert.equal(members().length,1);truncated=false;queryCounts=[257];assert.equal(read().reason,'quest_bound');assert.equal(members().length,1);});
test('expected revision and runtime epoch reject stale mutations',()=>{twoGoals();begin();const old=args();add();assert.equal(TravelerManualSelectionAdd(...old,'quest:q','journal:b'),'stale_revision');const wrong=args();wrong[3]++;assert.equal(TravelerManualSelectionRemove(...wrong,'quest:q','journal:a'),'stale_revision');assert.deepEqual(members(),[['quest:q','journal:a']]);});
test('foreign browser owner generation and closed map cannot change selection',()=>{twoGoals();begin();add();for(const patch of [[1,'foreign'],[2,2]]){const values=args();values[patch[0]]=patch[1];assert.equal(TravelerManualSelectionRemove(...values,'quest:q','journal:a'),'browser_not_bound');}OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);assert.equal(remove(),'browser_not_bound');assert.equal(members().length,1);});
test('same GUI sameworld panel and new MapMenu binding retain membership',()=>{twoGoals();begin();add();OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);resetMapOwner();OnPlannerOpenJournalBrowser('seed:next');assert.equal(read().success,true);assert.deepEqual(members(),[['quest:q','journal:a']]);});
test('load worldend gameend wrappers invalidate before preserving original callbacks',()=>{for(const event of [()=>OnGameStart(true),()=>OnWorldEnd(),()=>OnGameEnd()]){reset();twoGoals();begin();add();event();assert.equal(travelerManualSelectionActive,false);assert.equal(read().reason,'selection_invalidated');assert.equal(members().length,1);assert.equal(wrappedCalls.length,1);assert.equal(begin(),'');assert.deepEqual(members(),[]);assert.equal(travelerManualSelectionEpoch,2);}});
test('new native world journal or GUI cannot adopt old selection automatically',()=>{const replacedJournal={};for(const action of [()=>worldFixture={},()=>theGame={...theGame,GetJournalManager(){return replacedJournal;}}]){reset();twoGoals();begin();add();action();assert.equal(read().reason,'browser_not_bound');resetMapOwner();OnPlannerOpenJournalBrowser('new');assert.equal(read().reason,'context_changed');assert.equal(travelerManualSelectionActive,false);assert.deepEqual(members(),[['quest:q','journal:a']]);}reset();twoGoals();begin();add();guiFixture={};assert.equal(read().reason,'browser_not_bound');});
test('reentrant cancellation world or lifecycle invalidation prevents add commit',()=>{for(const action of [()=>OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration),()=>OnGameStart(true),()=>worldFixture={}]){reset();const {a}=twoGoals();begin();statusReadHook=e=>{if(e===a)action();};assert.notEqual(add(),'');assert.deepEqual(members(),[]);}});
test('status drift invalidates reads and additions before commit',()=>{const {a}=twoGoals();begin();let n=0;statusReadHook=e=>{if(e===a&&++n===2)statuses.set(a,JS_Success);};assert.equal(add(),'journal_changed');assert.deepEqual(members(),[]);});
test('bounded clocks fail closed before and during native enumeration',()=>{for(const clocks of [[-1], [100,99], [100,100,126]]){reset();twoGoals();begin();localClocks=clocks;const reason=add();assert.ok(['invalid_clock','time_budget'].includes(reason),reason);assert.deepEqual(members(),[]);}});
test('invalid token and invalid targets never query or mutate journal',()=>{twoGoals();begin();const before=calls.length;assert.equal(TravelerManualSelectionAdd(...args(0),'quest:q','journal:a'),'invalid_request');assert.equal(calls.length,before);add();assert.equal(move('q','a',-1),'invalid_target');assert.equal(move('q','a',1),'invalid_target');assert.deepEqual(members(),[['quest:q','journal:a']]);});
test('revision epoch exhaustion cannot wrap or lose selected membership',()=>{twoGoals();begin();add();travelerManualSelectionRevision=2147483647;assert.equal(remove(),'revision_exhausted');assert.equal(move(),'revision_exhausted');assert.equal(add('q','b'),'selection_bound');assert.equal(begin(),'selection_not_empty');assert.equal(members().length,1);OnGameEnd();assert.equal(travelerManualSelectionRevision,2147483647);travelerManualSelectionEpoch=2147483647;assert.equal(begin(),'revision_exhausted');});
test('returned rows are separate from stored membership and native graph untouched',()=>{const q=catalogueQuest('q',[catalogueGoal('a')]);lockGraph(q);const before=JSON.stringify(q,(k,v)=>k==='parent'?v?.guid:v);begin();add();const r=read();r.rows[0].objectiveId='journal:forged';assert.deepEqual(members(),[['quest:q','journal:a']]);assert.equal(JSON.stringify(q,(k,v)=>k==='parent'?v?.guid:v),before);assert.deepEqual(publications,[]);});
test('bounded receipts omit all tags/prose and identify unverified reorder',()=>{catalogueQuest('SECRET quest',[catalogueGoal('SECRET objective')]);begin();add('SECRET quest','SECRET objective');move('SECRET quest','SECRET objective',0);read();remove('SECRET quest','SECRET objective');assert.equal(diagnostics.length,5);for(const line of diagnostics){assert.ok(line.length<=400);assert.ok(!line.includes('SECRET'));assert.ok(!/[\n\r]/.test(line));assert.match(line,/^TRAVELER_MANUAL_SELECTION\|schema=1\|/);}assert.ok(diagnostics.some(x=>x.includes('|operation=move_unverified|')));});

test('optin console probe exercises native pair selection and restores empty start',()=>{twoGoals();traveler_probe_manual_selection(51);assert.equal(travelerManualSelectionEpoch,1);assert.equal(travelerManualSelectionRevision,6);assert.deepEqual(members(),[]);assert.match(diagnostics.at(-1),/^TRAVELER_MANUAL_PROBE\|schema=1\|request=51\|result=ok\|tested=true\|cleanup=true\|count=0\|/);assert.deepEqual(publications,[]);assert.ok(!calls.includes('GetTrackedQuest'));});
test('console probe refuses existing selections without edits or query',()=>{twoGoals();begin();add();const before=calls.length;traveler_probe_manual_selection(52);assert.deepEqual(members(),[['quest:q','journal:a']]);assert.equal(calls.length,before);assert.match(diagnostics.at(-1),/result=selection_not_empty\|cleanup=false$/);});
test('console invalidtoken no map and closedbrowser paths never begin or add',()=>{twoGoals();traveler_probe_manual_selection(0);assert.equal(calls.length,0);assert.equal(travelerManualSelectionEpoch,0);guiFixture.GetRootMenu=()=>null;traveler_probe_manual_selection(1);assert.match(diagnostics.at(-1),/result=map_unavailable/);reset();twoGoals();OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);const before=calls.length;traveler_probe_manual_selection(53);assert.equal(calls.length,before);assert.equal(travelerManualSelectionEpoch,0);assert.match(diagnostics.at(-1),/result=browser_not_bound/);});
test('console insufficient candidates leaves uninitialized empty store unchanged',()=>{catalogueQuest('q',[catalogueGoal('a')]);traveler_probe_manual_selection(54);assert.equal(travelerManualSelectionEpoch,0);assert.deepEqual(members(),[]);assert.match(diagnostics.at(-1),/result=two_candidates_unavailable/);});
test('console failed second add removes only first owned pair and reports actual failure',()=>{const {b}=twoGoals();let n=0;statusReadHook=e=>{if(e===b&&++n===3)statuses.set(b,JS_Failed);};traveler_probe_manual_selection(55);assert.deepEqual(members(),[]);assert.match(diagnostics.at(-1),/result=journal_changed\|tested=false\|cleanup=true\|count=0/);});
test('console context loss reports failure without claiming unsafe cleanup',()=>{const {a}=twoGoals();let n=0;statusReadHook=e=>{if(e===a&&++n===2)OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);};traveler_probe_manual_selection(56);assert.deepEqual(members(),[]);assert.match(diagnostics.at(-1),/result=browser_not_bound\|tested=false\|cleanup=false/);});

test('lifecycle during first binding getter cannot reactivate empty store',()=>{twoGoals();let fired=false;theGame={...theGame,GetWorld(){if(!fired){fired=true;OnWorldEnd();}return worldFixture;}};assert.equal(begin(),'stale_revision');assert.equal(travelerManualSelectionActive,false);assert.equal(travelerManualSelectionEpoch,0);});
test('native getter rebind to newer browser generation rejects old mutation',()=>{twoGoals();begin();let fired=false;theGame={...theGame,GetWorld(){if(!fired){fired=true;OnPlannerOpenJournalBrowser('nextseed');}return worldFixture;}};assert.equal(add(),'browser_not_bound');assert.deepEqual(members(),[]);});
test('quest GUID roundtrip drift after initial validation fails before membership commit',()=>{const {a}=twoGoals();begin();let n=0;statusReadHook=e=>{if(e===a&&++n===1)entries.set('q',quest('foreign',[]));};assert.equal(add(),'journal_changed');assert.deepEqual(members(),[]);});
test('fresh receipt counts complete older absent and failed query distinctly without prose',()=>{const {a}=twoGoals();begin();add();add('q','b');statuses.set(a,JS_Success);read(71);assert.match(diagnostics.at(-1),/operation=read\|request=71\|.*\|resolved=2\|completed=1\|available=1\|visited=\d+\|local_ms=0\|/);statuses.set(a,JS_Active);read(72);assert.match(diagnostics.at(-1),/\|completed=0\|available=2\|/);const originalQuests=questFixtures;questFixtures=[];read(73);assert.match(diagnostics.at(-1),/\|resolved=0\|completed=0\|available=0\|/);questFixtures=originalQuests;truncated=true;read(74);assert.match(diagnostics.at(-1),/\|reason=partial_quest_query\|resolved=-1\|completed=-1\|available=-1\|/);assert.equal(members().length,2);});

test('hold retains exactly two reordered rows without native state changes',()=>{const {a,b}=twoGoals();traveler_probe_manual_selection_hold(81);assert.deepEqual(members(),[['quest:q','journal:b'],['quest:q','journal:a']]);assert.equal(travelerManualProbeActive,true);assert.equal(travelerManualProbeReady,true);assert.equal(travelerManualSelectionRevision,4);assert.equal(statuses.get(a),JS_Active);assert.equal(statuses.get(b),JS_Active);assert.match(diagnostics.at(-1),/phase=hold\|request=81\|result=ok\|held=true\|ready=true\|rebound=false\|cleanup=false\|count=2/);assert.deepEqual(publications,[]);assert.ok(!calls.includes('GetTrackedQuest'));});
test('resume requires new MapMenu owner not merely a panel generation',()=>{twoGoals();traveler_probe_manual_selection_hold(82);const n=calls.length;traveler_probe_manual_selection_resume(82);assert.match(diagnostics.at(-1),/result=map_reopen_unconfirmed/);assert.equal(calls.length,n);OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration);OnPlannerOpenJournalBrowser('panel');traveler_probe_manual_selection_resume(82);assert.match(diagnostics.at(-1),/result=map_reopen_unconfirmed/);assert.equal(members().length,2);});
test('map reopen fresh read preserves order and authoritative completed status then cleans owned rows',()=>{const {a}=twoGoals();traveler_probe_manual_selection_hold(83);const oldOwner=travelerJournalBrowserOwner;OnPlannerCloseJournalBrowser(oldOwner,travelerJournalBrowserGeneration);resetMapOwner();OnPlannerOpenJournalBrowser('reopened');assert.notEqual(travelerJournalBrowserOwner,oldOwner);statuses.set(a,JS_Success);traveler_probe_manual_selection_resume(83);assert.match(diagnostics.at(-1),/phase=resume\|request=83\|result=ok\|held=false\|ready=false\|rebound=true\|cleanup=true\|count=0/);assert.ok(diagnostics.some(x=>x.includes('|operation=read|request=83|')&&x.includes('|resolved=2|completed=1|available=1|')));assert.deepEqual(members(),[]);assert.equal(travelerManualSelectionRevision,6);assert.equal(travelerManualProbePairs.length,0);});
test('foreign token stale revision and replacement membership never trigger held cleanup',()=>{twoGoals();traveler_probe_manual_selection_hold(84);let n=calls.length;traveler_probe_manual_selection_resume(85);traveler_probe_manual_selection_cleanup(85);assert.equal(calls.length,n);assert.deepEqual(members(),[['quest:q','journal:b'],['quest:q','journal:a']]);catalogueQuest('other',[catalogueGoal('foreign')]);remove('q','a');add('other','foreign');const before=members();n=calls.length;resetMapOwner();OnPlannerOpenJournalBrowser('newmap');traveler_probe_manual_selection_resume(84);traveler_probe_manual_selection_cleanup(84);assert.match(diagnostics.at(-1),/result=stale_revision/);assert.equal(calls.length,n);assert.deepEqual(members(),before);});
test('explicit cleanup on original map removes own two pairs and old nonce cannot start another hold',()=>{twoGoals();traveler_probe_manual_selection_hold(86);traveler_probe_manual_selection_cleanup(86);assert.deepEqual(members(),[]);assert.match(diagnostics.at(-1),/phase=cleanup\|request=86\|result=\|held=false.*cleanup=true/);const revision=travelerManualSelectionRevision;traveler_probe_manual_selection_hold(86);assert.match(diagnostics.at(-1),/result=stale_hold_request/);assert.equal(travelerManualSelectionRevision,revision);traveler_probe_manual_selection_hold(87);assert.equal(members().length,2);});
test('failed hold partial add cleans only acquired owned pair',()=>{const {b}=twoGoals();let n=0;statusReadHook=e=>{if(e===b&&++n===3)statuses.set(b,JS_Failed);};traveler_probe_manual_selection_hold(88);assert.deepEqual(members(),[]);assert.equal(travelerManualProbeActive,false);assert.match(diagnostics.at(-1),/phase=hold\|request=88\|result=journal_changed\|held=false\|ready=false.*cleanup=true/);});
test('normal game end hides held rows without clearing progress or claiming cleanup',()=>{twoGoals();traveler_probe_manual_selection_hold(89);OnGameEnd();assert.ok(diagnostics.at(-1).includes('|operation=invalidate|request=0|')&&diagnostics.at(-1).includes('|reason=game_end|'));assert.equal(travelerManualSelectionActive,false);assert.equal(members().length,2);assert.equal(read().rows.length,0);const before=members();traveler_probe_manual_selection_resume(89);traveler_probe_manual_selection_cleanup(89);assert.deepEqual(members(),before);assert.match(diagnostics.at(-1),/result=stale_revision.*cleanup=false/);assert.equal(wrappedCalls.length,1);});
test('world or manager replacement and closed browser never erase held pairs',()=>{for(const action of [()=>worldFixture={},()=>theGame={...theGame,GetJournalManager(){return {}; }},()=>OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration)]){reset();twoGoals();traveler_probe_manual_selection_hold(90);action();traveler_probe_manual_selection_resume(90);traveler_probe_manual_selection_cleanup(90);assert.equal(members().length,2);assert.match(diagnostics.at(-1),/result=browser_not_bound.*cleanup=false/);}});
test('pending hold nonempty existing plan and no session reject without auto reset',()=>{twoGoals();traveler_probe_manual_selection_hold(91);const before=members(),revision=travelerManualSelectionRevision;traveler_probe_manual_selection_hold(92);assert.match(diagnostics.at(-1),/result=phase_pending/);assert.deepEqual(members(),before);assert.equal(travelerManualSelectionRevision,revision);reset();twoGoals();begin();add();traveler_probe_manual_selection_hold(93);assert.match(diagnostics.at(-1),/result=selection_not_empty/);assert.equal(members().length,1);theGame=null;traveler_probe_manual_selection_resume(93);assert.match(diagnostics.at(-1),/result=no_session/);});
test('phase receipts bounded structural only with opaque native identity payloads',()=>{catalogueQuest('SECRET | quest',[catalogueGoal('SECRET\nA'),catalogueGoal('SECRET\nB')]);traveler_probe_manual_selection_hold(94);traveler_probe_manual_selection_cleanup(94);const receipts=diagnostics.filter(x=>x.startsWith('TRAVELER_MANUAL_PROBE_PHASE|'));assert.equal(receipts.length,2);assert.ok(receipts.every(x=>x.length<400&&!x.includes('SECRET')&&!/[\n\r]/.test(x)));});
test('cleanup does not adopt an intervening mutation revision after removing first own row',()=>{twoGoals();traveler_probe_manual_selection_hold(95);catalogueQuest('other',[catalogueGoal('foreign')]);const nativeRemove=TravelerManualSelectionRemove;let once=true;TravelerManualSelectionRemove=function(...params){const result=nativeRemove(...params);if(once&&result===''){once=false;add('other','foreign');}return result;};try{traveler_probe_manual_selection_cleanup(95);assert.match(diagnostics.at(-1),/result=stale_revision.*cleanup=false/);assert.deepEqual(members(),[['quest:q','journal:a'],['quest:other','journal:foreign']]);assert.equal(travelerManualProbeActive,true);}finally{TravelerManualSelectionRemove=nativeRemove;}});
if(failed)process.exit(1);console.log(passed+' actual manual-selection tests passed');
'''

def run(source, probe_source=None):
    with tempfile.TemporaryDirectory(prefix='traveler-manual-selection-') as directory:
        path=Path(directory)/'test.cjs';path.write_text(PREAMBLE+NATIVE.transpile(NATIVE.OWNER_SOURCE.read_text())+NATIVE.transpile(NATIVE.SOURCE.read_text())+transpile(source)+transpile(PROBE.read_text() if probe_source is None else probe_source)+TESTS)
        return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=30)

def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='')
    if r.returncode:return r.returncode
    assert not re.search(r'\bsaved\s+var\b|\b(?:SetTrackedQuest|SetGameTime|FactsAdd|FactsSet|SaveGame)\s*\(',source)
    if '--mutations' in sys.argv:
        mutations={
            'final quest identity drift ignored':('if (!resolved || resolved.guid != nativeQuest.guid) { result.reason = "journal_changed"; break; }',''),
            'stale revision accepted':('epoch != travelerManualSelectionEpoch || revision != travelerManualSelectionRevision','epoch != travelerManualSelectionEpoch'),
            'parent ignored':('!parentQuest || parentQuest.guid != nativeQuest.guid','!parentQuest'),
            'duplicate stop admitted':('if (travelerManualSelectionPairs[i].objectiveId == objectiveId) reason = "duplicate_stop";',''),
            'lifecycle leaves active selection':('travelerManualSelectionActive = false;','travelerManualSelectionActive = true;'),
            'drop final add ownership check':('if (reason == "") reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);',''),
            'fabricate completion':('result.rows[i].completed = result.rows[i].resolved && result.rows[i].objectiveStatus == JS_Success;','result.rows[i].completed = true;'),
            'hide world mismatch':('theGame.GetWorld() != travelerManualSelectionWorld || theGame.GetJournalManager() != travelerManualSelectionJournal','false'),
        }
        for name,(before,after) in mutations.items():
            assert before in source,name;r=run(source.replace(before,after));assert r.returncode!=0 and ('FAIL ' in r.stdout or 'AssertionError' in r.stderr) and 'SyntaxError' not in r.stderr,name
        probe_source=PROBE.read_text()
        phase_mutations={
            'allow same MapMenu as reopen proof':('rebound = mapMenu.TravelerManualSelectionGetOwner() != travelerManualProbeOwner;', 'rebound = true;'),
            'ignore foreign held token':('!travelerManualProbeActive || token != travelerManualProbeToken', '!travelerManualProbeActive'),
            'adopt foreign revision before cleanup':('travelerManualProbeEpoch, travelerManualProbeRevision, token, true);','travelerManualProbeEpoch, TravelerManualSelectionGetRevision(), token, true);'),
            'drop own pair list before cleanup':('travelerManualProbeActive = false;','travelerManualProbeActive = true;'),
            'adopt revision after own remove':('if (reason == "") travelerManualProbeRevision += 1;', 'if (reason == "") travelerManualProbeRevision = TravelerManualSelectionGetRevision();'),
        }
        for name,(before,after) in phase_mutations.items():
            assert before in probe_source,name;r=run(source,probe_source.replace(before,after));assert r.returncode!=0 and ('FAIL ' in r.stdout or 'AssertionError' in r.stderr) and 'SyntaxError' not in r.stderr,name
        print(str(len(mutations)+len(phase_mutations))+' behavioral mutations rejected')
    return 0
if __name__=='__main__':raise SystemExit(main())

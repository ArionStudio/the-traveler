"""Run PRIVATE schema2 registry WS logic; mock only native reads/Flash boundary.
Session IDs never represent persistent journal identities or itinerary membership.
Native compilation and synchronous read/runtime performance are separate evidence.
"""
from pathlib import Path
import importlib.util, subprocess, tempfile, sys, hashlib, re
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_journal_session_registry.ws'
spec=importlib.util.spec_from_file_location('detail_test',ROOT/'test-objective-details.py')
BASE=importlib.util.module_from_spec(spec);spec.loader.exec_module(BASE)
def transpile(source):
    source=BASE.transpile(source).replace(': EJournalStatus', '')
    source=re.sub(r':\s*CJournalQuestObjective(?=[\s,)\{])','',source)
    source=re.sub(r':\s*CJournalBase(?=[\s,)\{])','',source)
    source=source.replace('(CJournalQuest)TravelerSessionJournalResolve(questId, "quest")','cast("CJournalQuest", TravelerSessionJournalResolve(questId, "quest"))')
    source=source.replace('(CJournalQuestObjective)TravelerSessionJournalResolve(objectiveId, "objective")','cast("CJournalQuestObjective", TravelerSessionJournalResolve(objectiveId, "objective"))')
    return source
PREAMBLE=BASE.CAT.PREAMBLE+r'''
let worldFixture,configureCalls,trackedReadHook,guidReadHook,guidEntries;
const FlashArgString=x=>x,FlashArgInt=x=>x;
WSArray.prototype.Clear=function(){this.length=0;};
function GetMenuFlash(){return {GetMemberFlashFunction(name){assert.equal(name,'ConfigureTravelerSessionJournalBrowser');return {InvokeSelfThreeArgs(seed,owner,generation){configureCalls.push({seed,owner,generation});}};}};}
const registryResetBase=reset;
reset=function(){registryResetBase();worldFixture={};configureCalls=[];trackedReadHook=null;guidReadHook=null;guidEntries=new Map();travelerSessionJournalOwnerSerial=0;travelerSessionJournalOwner='';travelerSessionJournalGeneration=0;travelerSessionJournalLastRequest=0;travelerSessionJournalRequestActive=false;travelerSessionJournalActive=false;travelerSessionJournalWorld=null;travelerSessionJournalManager=null;travelerSessionJournalGUI=null;TravelerSessionJournalClearRegistry();guiFixture={TravelerSessionJournalAllocateOwner};theGame=Object.freeze({...fixtureGame,GetWorld(){return worldFixture;}});OnPlannerOpenSessionJournalBrowser('seed:1');};
nativeReads.GetTrackedQuest=function(){calls.push('GetTrackedQuest');if(trackedReadHook)trackedReadHook();return tracked;};
nativeReads.GetEntryByGuid=function(guid){calls.push('GetEntryByGuid');if(guidReadHook)guidReadHook(guid);return guidEntries.get(guid)??null;};
nativeReads.GetEntryByTag=function(){throw Error('Tag identity is forbidden in session registry');};
function ownGoal(guid,tag='',status=JS_Active,pins=[]){const g=catalogueGoal(tag,status,pins);g.guid=guid;guidEntries.set(guid,g);return g;}
function ownQuest(guid,goals,tag='',status=JS_Active){const q=catalogueQuest(tag,goals,status);q.guid=guid;guidEntries.set(guid,q);return q;}
function ctx(){return travelerSessionJournalOwner+':g:'+travelerSessionJournalGeneration+':request';}
function snapshot(id=1,context=ctx()){OnPlannerRequestSessionJournalCatalogue(id,context);return publications.at(-1)?.data;}
function detail(q,o,id=2,context=ctx(),focus=false){(focus?OnPlannerFocusSessionCatalogueObjective:OnPlannerRequestSessionObjectiveDetails)(q,o,id,context);return publications.at(-1)?.data;}
function setup(){const g=ownGoal('guid-o','',JS_Active,[pin('pin-high')]);const q=ownQuest('guid-q',[g]);const s=snapshot();return {q,g,s};}
function failSnapshot(reason,id=1,context=ctx()){const s=snapshot(id,context);assert.equal(s.complete,false);assert.equal(s.reason,reason);assert.deepEqual(s.quests,[]);assert.deepEqual(s.objectives,[]);return s;}
'''
TESTS=r'''
test('untagged native quest/objective produce explicit session-only schema2 handles',()=>{const {s}=setup();assert.equal(s.complete,true);assert.equal(s.schemaVersion,2);assert.equal(s.identityScope,'session_only');assert.equal(s.owner,'session-journal:1');assert.equal(s.bindingGeneration,1);assert.match(s.quests[0].id,/^session-quest:session-journal:1:g:1:h:1$/);assert.match(s.objectives[0].id,/^session-objective:session-journal:1:g:1:h:2$/);assert.equal(s.objectives[0].questId,s.quests[0].id);assert.equal(s.dependencyCoverage,'unknown');});
test('tag collision does not collide typed native GUID identities',()=>{ownQuest('g-q1',[ownGoal('g-o1','same')],'same');ownQuest('g-q2',[ownGoal('g-o2','same')],'same');const s=snapshot();assert.equal(s.complete,true);assert.equal(new Set([...s.quests,...s.objectives].map(x=>x.id)).size,4);});
test('GUID handles stay stable across reorder localization and subsequent reads',()=>{const a=ownGoal('a'),b=ownGoal('b');const q=ownQuest('q',[a,b]);const first=snapshot();q.children[0].children.reverse();locale='PL';const next=snapshot(2);assert.deepEqual(first.objectives.map(x=>x.id).sort(),next.objectives.map(x=>x.id).sort());assert.equal(next.objectives[0].title,'PL:title-');});
test('completion and older-load reopening never changes identity',()=>{const {g,s}=setup();statuses.set(g,JS_Success);const completed=snapshot(2);assert.equal(completed.objectives[0].completed,true);statuses.set(g,JS_Active);const reopened=snapshot(3);assert.equal(reopened.objectives[0].id,s.objectives[0].id);assert.equal(reopened.objectives[0].completed,false);});
test('close clears typed registries and new generation cannot resolve old IDs',()=>{const {s}=setup();OnPlannerCloseSessionJournalBrowser(s.owner,1);assert.equal(travelerSessionJournalGuids.Size(),0);assert.equal(travelerSessionJournalPublished.Size(),0);OnPlannerOpenSessionJournalBrowser('seed:2');const next=snapshot(1);assert.equal(next.bindingGeneration,2);assert.notEqual(next.objectives[0].id,s.objectives[0].id);assert.equal(detail(s.quests[0].id,s.objectives[0].id).reason,'foreign_or_unpublished_identity');});
test('foreign close never clears live registry',()=>{const {s}=setup();OnPlannerCloseSessionJournalBrowser('foreign',1);OnPlannerCloseSessionJournalBrowser(s.owner,2);assert.equal(detail(s.quests[0].id,s.objectives[0].id).success,true);});
test('old and foreign owner contexts fail before native reads',()=>{const {s}=setup();calls=[];assert.equal(detail(s.quests[0].id,s.objectives[0].id,2,'session-journal:2:g:1:x').reason,'foreign_owner');assert.equal(detail(s.quests[0].id,s.objectives[0].id,3,'session-journal:1:g:2:x').reason,'foreign_owner');assert.deepEqual(calls,[]);});
test('GUID round-trip missing entry rejects whole query not tagged fallback',()=>{ownQuest('q',[ownGoal('o')]);guidEntries.delete('o');failSnapshot('registry_identity_unavailable');assert.equal(travelerSessionJournalCatalogueComplete,false);});
test('duplicate same GUID in query rejects authoritative publication',()=>{const a=ownGoal('o');ownQuest('q',[a,a]);failSnapshot('duplicate_identity');});
test('same GUID used for quest and objective rejects type alias',()=>{const g=ownGoal('same');ownQuest('same',[g]);failSnapshot('registry_identity_unavailable');});
test('objective GUID cannot silently change registered parent between reads',()=>{const {q,g}=setup();questFixtures=[];ownQuest('other',[g]);failSnapshot('registry_identity_unavailable',2);});
test('duplicate quest GUID rejects even when title/tag differ',()=>{const q=ownQuest('q',[]);questFixtures.push(q);failSnapshot('duplicate_identity');});
test('registry never resolves guessed unqueried or wrong-kind IDs',()=>{const {s}=setup();const q=s.quests[0].id,o=s.objectives[0].id;assert.equal(TravelerSessionJournalResolve(q,"objective"),null);assert.equal(detail(q,q).reason,'foreign_or_unpublished_identity');assert.equal(detail(o,o,3).reason,'foreign_or_unpublished_identity');assert.equal(detail(q,o+'0',4).reason,'foreign_or_unpublished_identity');});
test('failed refresh disables old catalogue actions without leaking partial rows',()=>{const {s}=setup();truncated=true;failSnapshot('partial_quest_query',2);truncated=false;assert.equal(detail(s.quests[0].id,s.objectives[0].id,3).reason,'foreign_or_unpublished_identity');});
test('inactive rows are absent and not resolvable; revealed status retained',()=>{ownQuest('q',[ownGoal('a'),ownGoal('b','',JS_Success),ownGoal('c','',JS_Failed),ownGoal('d','',JS_Inactive)]);const s=snapshot();assert.deepEqual(s.objectives.map(x=>x.state),['active','completed','failed']);assert.equal(travelerSessionJournalGuids.Size(),4);});
test('status drift during query invalidates candidate registry publication',()=>{const g=ownGoal('o');ownQuest('q',[g]);let n=0;statusReadHook=e=>{if(e===g&&++n===2)statuses.set(g,JS_Success);};failSnapshot('journal_changed');});
test('inactive status drift is observed and cannot look like complete absence',()=>{const g=ownGoal('o','',JS_Inactive);ownQuest('q',[g]);let n=0;statusReadHook=e=>{if(e===g&&++n===2)statuses.set(g,JS_Active);};failSnapshot('journal_changed');});
test('world GUI and journal replacements invalidate query or detail',()=>{for(const mode of ['world','gui','journal']){reset();const {s,q}=setup();if(mode==='world')worldFixture={};else if(mode==='gui')guiFixture={};else theGame={...theGame,GetJournalManager(){return {};}};calls=[];assert.equal(detail(s.quests[0].id,s.objectives[0].id).reason,'owner_changed');assert.deepEqual(calls,[]);}});
test('reentrant owner close cannot publish complete candidate',()=>{const q=ownQuest('q',[]);statusReadHook=e=>{if(e===q)OnPlannerCloseSessionJournalBrowser(travelerSessionJournalOwner,1);};failSnapshot('owner_changed');assert.equal(travelerSessionJournalGuids.Size(),0);});
test('nonpositive tokens and stale requests never repeat native query',()=>{snapshot(0);snapshot(-1);assert.deepEqual(publications,[]);snapshot(3);calls=[];failSnapshot('stale_request',3);failSnapshot('stale_request',2);assert.deepEqual(calls,[]);});
test('bounded registry exhaustion fails empty without serial reuse',()=>{for(let i=0;i<4352;i++){travelerSessionJournalGuids.PushBack('old'+i);travelerSessionJournalParents.PushBack('old-parent');travelerSessionJournalKinds.PushBack('objective');travelerSessionJournalIds.PushBack('old-id'+i);}ownQuest('new',[]);failSnapshot('registry_identity_unavailable');assert.equal(travelerSessionJournalGuids.Size(),4352);});
test('quest count bound and partial read stay incomplete',()=>{queryCounts=[257];failSnapshot('quest_bound');reset();ownQuest('q',[]);truncated=true;failSnapshot('partial_quest_query');});
test('registered explicit untracked details remain localized and parent-validated',()=>{const {s,q,g}=setup();q.children.unshift(group([description('late',3,JS_Success),description('early',1)]));locale='AR';counts.set(g,' 2/7');const d=detail(s.quests[0].id,s.objectives[0].id);assert.equal(d.success,true);assert.equal(d.schemaVersion,2);assert.equal(d.identityScope,'session_only');assert.equal(d.owner,s.owner);assert.equal(d.bindingGeneration,1);assert.equal(d.title,'AR:title- 2/7');assert.equal(d.description,'AR:early<br>AR:late<br>');assert.equal(d.tracked,false);});
test('registered detail revalidates current activated graph membership',()=>{const {s}=setup();questFixtures=[];assert.equal(detail(s.quests[0].id,s.objectives[0].id).reason,'not_found');});
test('native status and parent changes reject explicit focus',()=>{for(const mode of ['inactive','completed','parent']){reset();const {s,g}=setup();if(mode==='inactive')statuses.set(g,JS_Inactive);else if(mode==='completed')statuses.set(g,JS_Success);else g.parent=ownQuest('foreign',[]);const d=detail(s.quests[0].id,s.objectives[0].id,2,ctx(),true);assert.equal(d.success,false);assert.ok(!publications.some(x=>x.event==='map.show.pin.from.list'));}});
test('focus sends distinct correlated stock payload without tracking writes',()=>{const {s}=setup();const d=detail(s.quests[0].id,s.objectives[0].id,2,ctx(),true);assert.equal(d.focusSubmitted,true);const data=publications.find(x=>x.event==='map.show.pin.from.list').data;assert.equal(data.travelerSessionDetailRequestId,2);assert.equal(data.travelerSessionDetailQuestId,s.quests[0].id);assert.equal(data.fallbackData.tracked,false);assert.deepEqual(data.array,[-1]);});
test('late cancel invalidates registered focus before native pin publication',()=>{const {s}=setup();trackedReadHook=()=>OnPlannerCancelSessionJournalRequest(2,ctx());assert.equal(detail(s.quests[0].id,s.objectives[0].id,2,ctx(),true).reason,'owner_changed');assert.ok(!publications.some(x=>x.event==='map.show.pin.from.list'));});
test('GUID mutation is detected instead of rebinding existing handle',()=>{const {s,g}=setup();g.guid='changed';assert.equal(detail(s.quests[0].id,s.objectives[0].id).reason,'foreign_or_unpublished_identity');});
test('owner and binding serial overflow never wrap or configure',()=>{OnPlannerCloseSessionJournalBrowser('session-journal:1',1);travelerSessionJournalGeneration=2147483647;const n=configureCalls.length;OnPlannerOpenSessionJournalBrowser('seed');assert.equal(configureCalls.length,n);travelerSessionJournalGeneration=0;travelerSessionJournalOwner='';travelerSessionJournalOwnerSerial=2147483647;OnPlannerOpenSessionJournalBrowser('seed');assert.equal(configureCalls.length,n);});
test('no native journal writes exist on available fixture interface',()=>{const {s,q}=setup();lockGraph(q);assert.equal(detail(s.quests[0].id,s.objectives[0].id).success,true);assert.throws(()=>journal.SetTrackedQuest(q),/Forbidden/);});
test('GUID lookup returning wrong native type rejects registry registration',()=>{const q=ownQuest('q',[]);guidEntries.set('q',node('CJournalQuestObjective',{guid:'q',parent:q}));failSnapshot('registry_identity_unavailable');});
test('close during GUID lookup cannot repopulate cleared registry',()=>{ownQuest('q',[ownGoal('o')]);guidReadHook=()=>OnPlannerCloseSessionJournalBrowser(travelerSessionJournalOwner,1);failSnapshot('owner_changed');assert.equal(travelerSessionJournalGuids.Size(),0);});
test('late status change during tracking read cannot publish actionable details or pins',()=>{for(const focus of [false,true]){reset();const {s,g}=setup();trackedReadHook=()=>statuses.set(g,JS_Success);assert.equal(detail(s.quests[0].id,s.objectives[0].id,2,ctx(),focus).reason,'journal_changed');assert.ok(!publications.some(x=>x.event==='map.show.pin.from.list'));}});
test('parent drift during tracking read invalidates session detail pair',()=>{const {s,g}=setup();const foreign=ownQuest('foreign',[]);trackedReadHook=()=>g.parent=foreign;assert.equal(detail(s.quests[0].id,s.objectives[0].id).reason,'journal_changed');});
test('context nonce cancellation never retires a newer accepted native request',()=>{const {s}=setup();assert.equal(TravelerSessionJournalAcceptRequest(10,ctx()),'');OnPlannerCancelSessionJournalRequest(9,ctx());OnPlannerCancelSessionJournalRequest(10,'foreign');assert.equal(TravelerSessionJournalRequestCurrent(10,ctx()),true);OnPlannerCancelSessionJournalRequest(10,ctx());assert.equal(TravelerSessionJournalRequestCurrent(10,ctx()),false);});
test('malformed context never publishes complete rows',()=>{for(const context of ['', 'x'.repeat(129)]){reset();failSnapshot('invalid_context',1,context);assert.deepEqual(calls,[]);}});
test('session loss during enumeration cannot publish complete rows',()=>{const q=ownQuest('q',[]);statusReadHook=e=>{if(e===q)theGame=null;};failSnapshot('owner_changed');});
if(failed)process.exit(1);console.log(passed+' session registry tests passed');
'''
def run(source):
    with tempfile.TemporaryDirectory(prefix='traveler-session-registry-') as directory:
        path=Path(directory)/'test.js';path.write_text(PREAMBLE+transpile(source)+TESTS)
        return subprocess.run(['node',str(path)],text=True,capture_output=True,timeout=30)
def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='')
    if r.returncode:raise SystemExit(r.returncode)
    if '--mutations' in sys.argv:
        mutations={
            'GUID duplicate accepted':('if (duplicate) { reason = "duplicate_identity"; break; }','if (false) { reason = "duplicate_identity"; break; }'),
            'typed registry capacity unbounded':('travelerSessionJournalGuids.Size() >= 4352','travelerSessionJournalGuids.Size() >= 5000'),
            'unpublished registry handle resolved':('!travelerSessionJournalCatalogueComplete || !travelerSessionJournalPublished.Contains(id) ||',''),
            'wrong-kind handle resolved':(' && travelerSessionJournalKinds[i] == kind',''),
            'old generation admitted':(' && StrMid(context, 0, StrLen(prefix)) == prefix',''),
            'tracking write':('trackedQuest = journal.GetTrackedQuest();','trackedQuest = journal.GetTrackedQuest(); journal.SetTrackedQuest(selectedQuest);'),
        }
        for name,(a,b) in mutations.items():
            assert a in source,name;r=run(source.replace(a,b));assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,name
        print(str(len(mutations))+' registry behavioral mutations rejected')
    print('Source SHA256 '+hashlib.sha256(source.encode()).hexdigest())
if __name__=='__main__':main()

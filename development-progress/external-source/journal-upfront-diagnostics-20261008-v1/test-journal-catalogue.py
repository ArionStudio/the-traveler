"""Execute actual isolated WS catalogue source with read-only native fixtures.
No REDkit compilation/runtime proof. The native activated query is a bounded source
universe, not the full authored quest catalogue or prerequisite graph.
"""
from pathlib import Path
import hashlib
import importlib.util
import re
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source/planner_journal_catalogue.ws'
PROBE_SOURCE = ROOT.parent / 'verification/probes/traveler_journal_catalogue_probe.ws'
spec = importlib.util.spec_from_file_location('journal_adapter_test', ROOT/'test-journal-adapter.py')
BASE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BASE)

def transpile(source):
    source = BASE.transpile(source).replace('NULL','null')
    source = re.sub(r"\bexec\s+function\b", "function", source)
    source = re.sub(r":\s*(?:CR4GuiManager|CR4MapMenu|CWitcherJournalManager|CJournalBase)(?=[\s,)\{])", "", source)
    source = re.sub(r':\s*bool(?=[\s,)\{])', '', source)
    source = re.sub(r'\((CJournal\w+|CR4MapMenu|CR4Menu)\)\s*(\w+(?:\[\w+\])?)(?![\w(])', lambda m: f'cast("{m[1]}", {m[2]})', source)
    assert not re.search(r'\(CJournal\w+\)|:\s*bool', source)
    return source

PREAMBLE = BASE.PREAMBLE.replace("const theGame=", "let theGame=") + r'''
let questFixtures, queryCounts, truncated, statusReadHook, diagnostics, localClocks, clockReads, guiFixture;
let thePlayer={};
const resetBase=reset;
const fixtureGame=Object.freeze({...theGame,GetLocalTimeAsMilliseconds(){return localClocks.length?localClocks.shift():100+(clockReads++)*3;},GetGuiManager(){return guiFixture;}});
theGame=fixtureGame;
reset=function(){resetBase();theGame=fixtureGame;questFixtures=[];queryCounts=[];truncated=false;statusReadHook=null;diagnostics=[];localClocks=[];clockReads=0;guiFixture=null;thePlayer={};};
delete nativeReads.GetTrackedQuest;
nativeReads.GetNumberOfActivatedOfType=function(type){assert.equal(type,'CJournalQuest');calls.push('GetNumberOfActivatedOfType');return queryCounts.length?queryCounts.shift():questFixtures.length;};
nativeReads.GetActivatedOfType=function(type,out){assert.equal(type,'CJournalQuest');calls.push('GetActivatedOfType');for(const q of questFixtures.slice(0,truncated?Math.max(0,questFixtures.length-1):undefined))out.PushBack(q);};
nativeReads.GetEntryStatus=function(entry){assert.ok(entry instanceof Entry);calls.push('status:'+entry.tag);if(statusReadHook)statusReadHook(entry);return statuses.get(entry)??JS_Inactive;};
FlashArray.prototype.GetLength=function(){return this.value.length;};
function LogChannel(channel,text){assert.equal(channel,"TheTravelerProbe");assert.equal(typeof text,"string");if(text.startsWith("TRAVELER_JOURNAL|")){assert.ok(publications.length>0,"Receipt must follow publication");assert.equal(Number(text.match(/request=(\d+)/)[1]),publications.at(-1).data.requestId);}diagnostics.push(text);}
const IntToString=value=>String(value);
nativeReads.GetEntryByGuid=function(guid){calls.push('GetEntryByGuid');return [...entries.values()].find(entry=>entry.guid===guid)??null;};
Entry.prototype.baseName='fixture-native-base';
const StrReplaceAll=(value,match,replacement)=>value.split(match).join(replacement);
WSArray.prototype.Contains=function(value){return this.includes(value);};
Entry.prototype.IsMutuallyExclusive=function(){return this.mutuallyExclusive??false;};
function NameToString(tag){assert.equal(typeof tag,'string');return tag;}
const StrLen=s=>s.length;
const StrMid=(s,index,length)=>s.substr(index,length);
const StrFindFirst=(s,part)=>s.indexOf(part);
function catalogueGoal(tag,status=JS_Active,pins=[]){const result=goal(tag,status,pins);result.guid='guid-'+tag;return result;}
function catalogueQuest(tag,goals,status=JS_Active){const result=quest(tag,[phase(goals)]);statuses.set(result,status);entries.set(tag,result);questFixtures.push(result);return result;}
function catalogueRequest(id=71,context='run:one:load:1'){OnPlannerRequestJournalCatalogue(id,context);return publications.at(-1)?.data;}
function rejected(reason){const data=catalogueRequest();assert.equal(data.complete,false);assert.equal(data.reason,reason);assert.deepEqual(data.quests,[]);assert.deepEqual(data.objectives,[]);return data;}
'''

TESTS = r'''
test('enumerates objectives from multiple activated quests without tracked-query reads',()=>{
 catalogueQuest('q1',[catalogueGoal('o1')]);catalogueQuest('q2',[catalogueGoal('o2',JS_Success)]);
 const data=catalogueRequest();assert.equal(data.complete,true);assert.deepEqual(data.quests.map(x=>x.id),['quest:q1','quest:q2']);assert.deepEqual(data.objectives.map(x=>x.id),['journal:o1','journal:o2']);assert.ok(!calls.includes('GetTrackedQuest'));
});
test('complete empty activated query is authoritative only for declared native scope',()=>{const data=catalogueRequest();assert.equal(data.complete,true);assert.equal(data.scope,'activated_quests_revealed_objectives');assert.deepEqual(data.objectives,[]);assert.equal(data.dependencyCoverage,'unknown');});
test('schema request and context correlation are explicit',()=>{const d=catalogueRequest(19,'run-a:load:2');assert.equal(d.schemaVersion,1);assert.equal(d.requestId,19);assert.equal(d.context,'run-a:load:2');assert.equal(d.maxQuests,256);assert.equal(d.maxObjectives,4096);assert.equal(d.eligibilityMeaning,'native_active_only');});
test('nonpositive request never reads or publishes',()=>{catalogueRequest(0);catalogueRequest(-1);assert.deepEqual(publications,[]);assert.deepEqual(calls,[]);});
test('context is bounded with malformed context never echoed',()=>{for(const context of ['', 'x'.repeat(129)]){const d=catalogueRequest(1,context);assert.equal(d.complete,false);assert.equal(d.reason,'invalid_context');assert.equal(d.context,'');}assert.deepEqual(calls,[]);assert.equal(catalogueRequest(2,'x'.repeat(128)).complete,true);});
test('all revealed statuses preserve native state and completion',()=>{catalogueQuest('q',[catalogueGoal('a'),catalogueGoal('b',JS_Success),catalogueGoal('c',JS_Failed),catalogueGoal('hidden',JS_Inactive)]);const d=catalogueRequest();assert.deepEqual(d.objectives.map(x=>[x.state,x.completed,x.eligible,x.nativeActive,x.nativeStatus]),[['active',false,true,true,JS_Active],['completed',true,false,false,JS_Success],['failed',false,false,false,JS_Failed]]);});
test('inactive quests and objectives remain outside revealed universe',()=>{catalogueQuest('inactive',[catalogueGoal('hidden')],JS_Inactive);catalogueQuest('active',[catalogueGoal('o',JS_Inactive)]);const d=catalogueRequest();assert.equal(d.complete,true);assert.deepEqual(d.quests.map(x=>x.id),['quest:active']);assert.deepEqual(d.objectives,[]);});
test('objective native-active is distinct from parent availability',()=>{catalogueQuest('q',[catalogueGoal('o')],JS_Success);const row=catalogueRequest().objectives[0];assert.equal(row.nativeActive,true);assert.equal(row.eligible,false);assert.equal(row.state,'active');});
test('titles counters and locale come from stock native helpers',()=>{const goal=catalogueGoal('o');counts.set(goal,' 2/7');catalogueQuest('q',[goal]);locale='PL';const d=catalogueRequest();assert.equal(d.quests[0].title,'PL:title-q');assert.equal(d.objectives[0].title,'PL:title-o 2/7');assert.ok(calls.includes('counter:o'));});
test('stable string IDs survive localization and hierarchy changes',()=>{const q=catalogueQuest('q',[catalogueGoal('o1'),catalogueGoal('o2')]);const first=catalogueRequest();q.children[0].children.reverse();locale='AR';const second=catalogueRequest();assert.deepEqual(first.objectives.map(x=>x.id).sort(),second.objectives.map(x=>x.id).sort());assert.equal(second.quests[0].id,'quest:q');});
test('native mutual exclusion remains raw metadata and never becomes prerequisites',()=>{const g=catalogueGoal('o');g.mutuallyExclusive=true;catalogueQuest('q',[g]);const row=catalogueRequest().objectives[0];assert.equal(row.mutuallyExclusive,true);assert.equal(row.dependencyCoverage,'unknown');assert.equal(row.prerequisites,undefined);});
test('hasPin reads native pin IDs without claiming coordinates',()=>{catalogueQuest('q',[catalogueGoal('none',JS_Active,[pin('')]),catalogueGoal('yes',JS_Active,[pin('native-pin')])]);assert.deepEqual(catalogueRequest().objectives.map(x=>x.hasPin),[false,true]);});
test('duplicate quest identity rejects all candidate rows',()=>{catalogueQuest('q',[catalogueGoal('o')]);catalogueQuest('q',[]);rejected('duplicate_identity');});
test('duplicate objectives across quests reject whole snapshot',()=>{catalogueQuest('q1',[catalogueGoal('o')]);catalogueQuest('q2',[catalogueGoal('o')]);rejected('duplicate_identity');});
test('quest and objective tag collision rejects',()=>{catalogueQuest('q',[catalogueGoal('q')]);rejected('duplicate_identity');});
test('empty identity rejects while full opaque native names are preserved',()=>{catalogueQuest('q',[catalogueGoal('')]);rejected('invalid_identity');reset();catalogueQuest('q',[catalogueGoal('white space')]);assert.equal(catalogueRequest().objectives[0].id,'journal:white space');});
test('short stable native ID can remain core-compatible without restricting browser',()=>{catalogueQuest('q',[catalogueGoal('x'.repeat(88))]);assert.equal(catalogueRequest().objectives[0].id.length,96);});
test('missing or foreign native tag lookup rejects identity',()=>{catalogueQuest('q',[catalogueGoal('o')]);entries.delete('o');rejected('identity_mismatch');reset();catalogueQuest('q',[catalogueGoal('o')]);entries.set('o',catalogueGoal('foreign'));rejected('identity_mismatch');});
test('objective parent must match owning native quest GUID',()=>{const g=catalogueGoal('o');catalogueQuest('q',[g]);g.parent=quest('foreign',[]);rejected('parent_mismatch');});
test('null objective parent rejects',()=>{const g=catalogueGoal('o');catalogueQuest('q',[g]);g.parent=null;rejected('parent_mismatch');});
test('null and wrong-type activated entries reject malformed query',()=>{for(const bad of [null,phase([])]){reset();questFixtures=[bad];rejected('invalid_quest');}});
test('null hierarchy and nonobjective phase entries reject partial data',()=>{for(const bad of [null,pin('p')]){reset();catalogueQuest('q',[bad]);rejected('invalid_hierarchy');}});
test('legitimate description groups do not create invented stops',()=>{const q=catalogueQuest('q',[catalogueGoal('o')]);q.children.unshift(group([description('prose')]));assert.equal(catalogueRequest().objectives.length,1);});
test('unsupported objective or quest status rejects',()=>{catalogueQuest('q',[catalogueGoal('o',99)]);rejected('unsupported_status');reset();catalogueQuest('q',[],99);rejected('unsupported_status');});
test('query count bound rejects before unbounded activated allocation',()=>{queryCounts=[257];rejected('quest_bound');assert.ok(!calls.includes('GetActivatedOfType'));reset();queryCounts=[-1];rejected('quest_bound');});
test('partial activated result cannot mean complete absence',()=>{catalogueQuest('q1',[]);catalogueQuest('q2',[]);truncated=true;rejected('partial_quest_query');});
test('native activated count change invalidates collected rows',()=>{catalogueQuest('q',[catalogueGoal('o')]);queryCounts=[1,2];rejected('journal_changed');});
test('status change during final validation invalidates collected rows',()=>{const g=catalogueGoal('o');catalogueQuest('q',[g]);let reads=0;statusReadHook=e=>{if(e===g&&++reads===2)statuses.set(g,JS_Success);};rejected('journal_changed');});
test('inactive objective becoming active invalidates full read',()=>{const g=catalogueGoal('hidden',JS_Inactive);catalogueQuest('q',[g]);let reads=0;statusReadHook=e=>{if(e===g&&++reads===2)statuses.set(g,JS_Active);};rejected('journal_changed');});
test('inactive quest becoming active invalidates full read',()=>{const q=catalogueQuest('hidden',[],JS_Inactive);let reads=0;statusReadHook=e=>{if(e===q&&++reads===2)statuses.set(q,JS_Active);};rejected('journal_changed');});
test('identity change during final validation invalidates collected rows',()=>{const g=catalogueGoal('o');catalogueQuest('q',[g]);let reads=0;statusReadHook=e=>{if(e===g&&++reads===2)entries.delete('o');};rejected('journal_changed');});
test('hierarchy limits reject without native writes',()=>{const q=catalogueQuest('q',[]);q.GetNumChildren=()=>257;rejected('hierarchy_bound');reset();const q2=catalogueQuest('q',[]);q2.children[0].GetNumChildren=()=>513;rejected('hierarchy_bound');reset();const g=catalogueGoal('o');catalogueQuest('q',[g]);g.GetNumChildren=()=>129;rejected('hierarchy_bound');});
test('objective count cap is whole-read failure not truncated success',()=>{for(let qi=0;qi<9;qi++)catalogueQuest('q'+qi,Array.from({length:qi<8?512:1},(_,i)=>catalogueGoal('o'+qi+'_'+i)));rejected('objective_bound');});
test('shared traversal budget rejects before unbounded hierarchy scan',()=>{for(let qi=0;qi<32;qi++){const q=catalogueQuest('q'+qi,[]);q.children=Array.from({length:256},()=>group([]));}questFixtures[0].children.push(group([]));rejected('hierarchy_bound');reset();for(let qi=0;qi<33;qi++){const q=catalogueQuest('q'+qi,[]);q.children=Array.from({length:256},()=>group([]));}rejected('visit_bound');});
test('session loss during read invalidates complete publication',()=>{const q=catalogueQuest('q',[]);statusReadHook=e=>{if(e===q)theGame=null;};rejected('session_changed');});
test('native manager replacement invalidates complete publication',()=>{const q=catalogueQuest('q',[]);statusReadHook=e=>{if(e===q)theGame=Object.freeze({GetJournalManager(){return {};}});};rejected('session_changed');});
test('missing initial session reports no-session without native queries',()=>{theGame=null;rejected('no_session');assert.deepEqual(calls,[]);});
test('missing initial journal reports no-journal without native queries',()=>{theGame=Object.freeze({...fixtureGame,GetJournalManager(){return null;}});rejected('no_journal');assert.deepEqual(calls,[]);});
test('frozen native graph remains unchanged and no tracking writes are available',()=>{const q=catalogueQuest('q',[catalogueGoal('o')]);lockGraph(q);const serialized=()=>JSON.stringify(q,(key,value)=>key==='parent'?value?.guid:value);const before=serialized();assert.equal(catalogueRequest().complete,true);assert.equal(serialized(),before);assert.throws(()=>journal.SetTrackedQuest(q),/Forbidden/);assert.deepEqual(publications.map(x=>x.event),['map.planner.journal.catalogue']);});

test('successful receipt follows publication with truthful counts and bounded time',()=>{catalogueQuest('q',[catalogueGoal('o')]);catalogueRequest(9,'test:load:1');assert.equal(diagnostics.length,1);assert.match(diagnostics[0],/^TRAVELER_JOURNAL\|request=9\|context=test:load:1\|result=ok\|quests=1\|objectives=1\|visited=2\|local_ms=3$/);});
test('failed receipt never reports candidate rows as published',()=>{catalogueQuest('q',[catalogueGoal('o')]);truncated=true;rejected('partial_quest_query');assert.match(diagnostics[0],/\|result=partial_quest_query\|quests=0\|objectives=0\|/);});
test('receipt redacts newline and delimiter injection without changing envelope context',()=>{const d=catalogueRequest(1,'line\n|forged=1');assert.equal(d.context,'line\n|forged=1');assert.match(diagnostics[0],/\|context=redacted\|/);assert.ok(!/[\r\n]/.test(diagnostics[0]));assert.ok(!diagnostics[0].includes('forged'));});
test('receipt remains one bounded line per request and omits titles',()=>{catalogueQuest('q',[catalogueGoal('o')]);catalogueRequest(1,'x'.repeat(128));catalogueRequest(2,'native-probe:2');assert.equal(diagnostics.length,2);assert.ok(diagnostics.every(x=>x.length<=320&&!/[\r\n]/.test(x)&&!x.includes('title-')));assert.equal(publications.length,2);});
test('invalid or reversed native clock never fabricates elapsed timing',()=>{for(const clock of [[-1],[100,99]]){reset();localClocks=clock;catalogueRequest();assert.match(diagnostics[0],/\|local_ms=-1$/);}});
test('session loss receipt has unavailable timing and zero publication counts',()=>{const q=catalogueQuest('q',[]);statusReadHook=e=>{if(e===q)theGame=null;};rejected('session_changed');assert.match(diagnostics[0],/\|quests=0\|objectives=0\|visited=1\|local_ms=-1$/);});
test('invalid native quest tag emits bounded structural identity proof without titles',()=>{catalogueQuest('',[]);rejected('invalid_identity');const d=diagnostics.find(x=>x.startsWith('TRAVELER_JOURNAL_IDENTITY|'));assert.match(d,/\|kind=quest\|ordinal=0\|tag_length=0\|tag=\|tag_valid=false/);assert.match(d,/\|guid_roundtrip=true\|parent_present=false\|parent_match=false\|guid_text_available=false\|failure_reason=invalid_identity$/);assert.ok(!d.includes('title-'));assert.ok(calls.includes('GetEntryByGuid'));});
test('diagnostic metadata escapes line breaks delimiters and bounds raw tag prefix',()=>{const tag='bad\n|tag';const q=catalogueQuest(tag,[]);TravelerCatalogueIdentityReceipt(1,journal,q,'quest',0,null,'test_diagnostic');const d=diagnostics.find(x=>x.startsWith('TRAVELER_JOURNAL_IDENTITY|'));assert.ok(!/[\r\n]/.test(d));assert.ok(d.includes('bad\\n%7Ctag'));reset();catalogueQuest('x'.repeat(1025),[]);rejected('identity_bound');const long=diagnostics.find(x=>x.startsWith('TRAVELER_JOURNAL_IDENTITY|'));assert.match(long,/\|tag_length=1025\|/);assert.match(long,/\|tag_truncated=true\|/);assert.ok(long.length<=900);});
test('invalid objective identity diagnostic validates typed GUID and parent read only',()=>{catalogueQuest('q',[catalogueGoal('')]);rejected('invalid_identity');const d=diagnostics.find(x=>x.startsWith('TRAVELER_JOURNAL_IDENTITY|'));assert.match(d,/\|kind=objective\|/);assert.match(d,/\|guid_roundtrip=true\|parent_present=true\|parent_match=true\|/);assert.ok(!d.includes('title-'));});
test('actual native STORY tag with spaces apostrophe and GUID suffix survives unchanged',()=>{const tag="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476";catalogueQuest(tag,[catalogueGoal('actual objective')]);const d=catalogueRequest();assert.equal(d.complete,true);assert.equal(d.quests[0].id,'quest:'+tag);assert.equal(d.objectives[0].questId,'quest:'+tag);assert.ok(!diagnostics.some(x=>x.startsWith('TRAVELER_JOURNAL_IDENTITY|')));});
test('opaque Unicode punctuation and delimiters never become normalized identity',()=>{const qtag='Żądanie 日本語 😀 | quest:quoted "x"';const otag='目标\nstep:part/one';catalogueQuest(qtag,[catalogueGoal(otag)]);const d=catalogueRequest();assert.equal(d.complete,true);assert.equal(d.quests[0].id,'quest:'+qtag);assert.equal(d.objectives[0].id,'journal:'+otag);});
test('tag bound supports full1024units and rejects larger fulltag without truncation',()=>{const tag='x'.repeat(1024);catalogueQuest(tag,[catalogueGoal(tag+'o')]);rejected('identity_bound');reset();catalogueQuest(tag,[catalogueGoal('o'.repeat(1024))]);const d=catalogueRequest();assert.equal(d.complete,true);assert.equal(d.quests[0].id.length,1030);assert.equal(d.objectives[0].id.length,1032);});
test('aggregate identity payload bound rejects whole read, never partial catalogue',()=>{const qtag='q'.repeat(1024);catalogueQuest(qtag,Array.from({length:128},(_,i)=>catalogueGoal(String(i).padStart(4,'0')+'o'.repeat(1020))));rejected('identity_payload_bound');});
test('exact aggregate identity cap succeeds and one extra code unit rejects all rows',()=>{const qtag='q'.repeat(1024);const goals=Array.from({length:127},(_,i)=>catalogueGoal(String(i).padStart(4,'0')+'o'.repeat((i<2?1019:1018)-4)));catalogueQuest(qtag,goals);const d=catalogueRequest();assert.equal(d.complete,true);const total=d.quests.reduce((n,q)=>n+q.id.length,0)+d.objectives.reduce((n,o)=>n+o.id.length+o.questId.length,0);assert.equal(total,262144);const g=goals[0];entries.delete(g.tag);g.tag+='x';entries.set(g.tag,g);rejected('identity_payload_bound');});
if(failed)process.exit(1);console.log(passed+' journal catalogue tests passed');
'''


PROBE_PREAMBLE = r'''
const originalCast=cast;
cast=function(kind,value){if(kind==='CR4Menu')return value?.menuKind?value:null;if(kind==='CR4MapMenu')return value?.menuKind==='map'?value:null;return originalCast(kind,value);};
function menu(next=null,kind='other'){return {menuKind:kind,GetSubMenu(){return next;}};}
function fixtureMap(){return {menuKind:'map',OnPlannerRequestJournalCatalogue(id,context){OnPlannerRequestJournalCatalogue(id,context);}};}
'''
PROBE_TESTS = r'''
test('probe invokes the actual collector on the existing map',()=>{catalogueQuest('q',[catalogueGoal('o')]);guiFixture={GetRootMenu(){return menu(fixtureMap());}};traveler_probe_journal_catalogue(41);assert.equal(publications.length,1);assert.equal(publications[0].data.context,'native-probe:41');assert.equal(publications[0].data.requestId,41);assert.equal(publications[0].data.complete,true);assert.equal(diagnostics.length,1);});
test('probe rejects missing map without launching menus or reading journal',()=>{guiFixture={GetRootMenu(){return menu();}};traveler_probe_journal_catalogue(3);assert.deepEqual(calls,[]);assert.deepEqual(publications,[]);assert.match(diagnostics[0],/result=map_unavailable$/);});
test('probe menu walk is bounded and cycles cannot hang',()=>{let reads=0;const cyclic=menu();cyclic.GetSubMenu=()=>{reads++;return cyclic;};guiFixture={GetRootMenu(){return cyclic;}};traveler_probe_journal_catalogue(3);assert.equal(reads,8);assert.deepEqual(publications,[]);});
test('probe invalid token and absent player never query journal',()=>{traveler_probe_journal_catalogue(0);assert.match(diagnostics[0],/result=invalid_token$/);thePlayer=null;traveler_probe_journal_catalogue(1);assert.match(diagnostics[1],/result=no_session$/);assert.deepEqual(calls,[]);assert.deepEqual(publications,[]);});
if(failed)process.exit(1);console.log(passed+' journal probe tests passed');
'''

def run(source, probe=False):
    with tempfile.TemporaryDirectory(prefix='traveler-journal-catalogue-') as directory:
        path=Path(directory)/'test.js'
        program = PREAMBLE+transpile(source)
        program += PROBE_PREAMBLE+transpile(PROBE_SOURCE.read_text())+PROBE_TESTS if probe else TESTS
        path.write_text(program)
        return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=30)

def main():
    source=SOURCE.read_text()
    print('Catalogue source SHA256 '+hashlib.sha256(source.encode()).hexdigest())
    result=run(source)
    print(result.stdout,end='');print(result.stderr,end='')
    if result.returncode:raise SystemExit(result.returncode)
    probe_result=run(source,probe=True)
    print(probe_result.stdout,end='');print(probe_result.stderr,end='')
    if probe_result.returncode:raise SystemExit(probe_result.returncode)
    if '--mutations' in sys.argv:
        mutations={
          'aggregate identity payload ignored':('if (identityPayload > 262144)', 'if (false)'),
          'opaque native names rejected':('return StrLen(value) >= 1 && StrLen(value) <= 1024;', 'return StrLen(value) >= 1 && StrLen(value) <= 88 && StrFindFirst(value, " ") < 0;'),
          'partial query accepted':('if (activated.Size() != countBefore)','if (false)'),
          'duplicate identities accepted':('if (duplicate)','if (false)'),
          'failed query leaks authoritative partial rows':('if (reason != "")\n        {\n            // A rejected/partial read','if (false)\n        {\n            // A rejected/partial read'),
          'parent ownership ignored':('!parentQuest || parentQuest.guid != currentQuest.guid','!parentQuest'),
          'native tracking write':('journal.GetActivatedOfType(\'CJournalQuest\', activated);',"journal.GetActivatedOfType('CJournalQuest', activated); journal.SetTrackedQuest(null);"),
        }
        for name,(before,after) in mutations.items():
            assert before in source,name
            result=run(source.replace(before,after))
            assert result.returncode!=0 and 'FAIL ' in result.stderr and 'SyntaxError' not in result.stderr,name
        print(str(len(mutations))+' behavioral mutations rejected')

if __name__=='__main__':main()

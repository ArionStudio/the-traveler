#!/usr/bin/env python3
"""Execute actual WS reader against native table/journal boundaries; no runtime claim."""
import hashlib,importlib.util,re,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_quest_recommendation.ws'
PROBE=ROOT.parent/'verification/probes/traveler_quest_recommendation_probe.ws'
s=importlib.util.spec_from_file_location('recommendation_native_boundary',ROOT/'test-objective-endpoints.py');E=importlib.util.module_from_spec(s);s.loader.exec_module(E)
def transpile(source):
 source=re.sub(r'\bTravelerQuestRecommendation\b','TravelerObjectiveEndpointRecommendation',source)
 return re.sub(r':\s*W3GameParams(?=[\s,)\{])','',E.transpile(source))
PREFIX=E.PREFIX+E.transpile(E.SOURCE.read_text())+E.transpile(E.PROBE.read_text())+E.FIXTURE
FIXTURE=r'''
let ngp,offset,maxLevel,tableHook,tableReads,factHook;
class NativeName {constructor(text){this.text=text;}}
const nativeNames=new Map();
function nameValue(text){if(!nativeNames.has(text))nativeNames.set(text,new NativeName(text));return nativeNames.get(text);}
function NameToString(value){if(value instanceof NativeName)return value.text;assert.equal(typeof value,'string');return value;}

function GetWitcherPlayer(){return {GetMaxLevel(){return maxLevel;}};}
function FactsQuerySum(name){assert.equal(name,'NewGamePlus');if(factHook)factHook();return ngp;}
class NativeTable {constructor(rows){this.rows=rows;}GetNumRows(){if(tableHook)tableHook('count',this,-1);return this.rows.length;}GetValueAtAsName(col,row){tableReads++;if(tableHook)tableHook('value',this,row);return nameValue(this.rows[row][col]);}}
function table(rows){return new NativeTable(rows);}
const levelReset=reset;reset=function(){levelReset();ngp=offset=0;maxLevel=100;tableReads=0;tableHook=factHook=null;theGame={...theGame,params:{GetNewGamePlusLevel(){return offset;}},questLevelsContainer:new WSArray()};mapFixture.TravelerReadQuestRecommendation=TravelerReadQuestRecommendation;mapFixture.TravelerQuestRecommendationProbeCurrent=TravelerQuestRecommendationProbeCurrent;};
function levelSetup(rows=[['quest_base','12']]){const x=setup();x.q.baseName='quest_base';theGame.questLevelsContainer.PushBack(table(rows));return x;}
function recommendation(q='q',o='o',owner=travelerJournalBrowserOwner,generation=travelerJournalBrowserGeneration){return TravelerReadQuestRecommendation('quest:'+q,'journal:'+o,owner,generation,1,0);}
function bad(reason){const x=recommendation();assert.equal(x.success,false);assert.equal(x.reason,reason);assert.equal(x.known,false);assert.equal(x.suggestedLevel,0);return x;}
'''
TESTS=r'''
test('real parent recommendation remains distinct from objective activity level',()=>{levelSetup();const r=recommendation();assert.equal(r.success,true);assert.equal(r.known,true);assert.equal(r.baseLevel,12);assert.equal(r.suggestedLevel,12);assert.equal(r.scope,'parent_quest');assert.equal(r.activityLevelVerified,false);assert.equal(r.matches,1);assert.equal(r.questId,'quest:q');assert.equal(r.objectiveId,'journal:o');});
test('missing table row and hidden level0/1 remain unknown rather than guessed',()=>{for(const rows of [[],[['other','50']],[['quest_base','0']],[['quest_base','1']]]){reset();levelSetup(rows);const r=recommendation();assert.equal(r.success,true);assert.equal(r.known,false);assert.equal(r.activityLevelVerified,false);}});
test('stock NGplus offset and player max cap applied only above1',()=>{levelSetup();ngp=1;offset=95;const r=recommendation();assert.equal(r.suggestedLevel,100);assert.equal(r.baseLevel,12);assert.equal(r.newGamePlus,true);reset();levelSetup([['quest_base','1']]);ngp=1;offset=30;assert.equal(recommendation().suggestedLevel,1);});
test('exact baseName not script tag/title or objective tag joins native rows',()=>{levelSetup([['q','30'],['o','40'],['quest_base','7']]);assert.equal(recommendation().suggestedLevel,7);});
test('valid72unit quest tag and unicode objective identity preserved',()=>{const q="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476",o='Żółć | "native"';const x=setup(q,o);x.q.baseName='native base | q';theGame.questLevelsContainer.PushBack(table([['native base | q','9']]));const r=recommendation(q,o);assert.equal(r.success,true);assert.equal(r.questId,'quest:'+q);assert.equal(r.objectiveId,'journal:'+o);assert.equal(r.suggestedLevel,9);});
test('duplicate matching rows reject ambiguity rather than last-match or invented level',()=>{levelSetup([['quest_base','12'],['quest_base','12']]);bad('ambiguous_quest_level');reset();levelSetup();theGame.questLevelsContainer.PushBack(table([['quest_base','30']]));bad('ambiguous_quest_level');});
test('malformed negative overflow partial numeric rows reject',()=>{for(const value of ['','-2','12x','1.5','1001','NaN','99999']){reset();levelSetup([['quest_base',value]]);bad('invalid_quest_level');}});
test('tablecount rowcount and totalquery bounds stop before unbounded reads',()=>{levelSetup();for(let i=0;i<32;i++)theGame.questLevelsContainer.PushBack(table([]));bad('table_bound');assert.equal(tableReads,0);reset();levelSetup(Array.from({length:4097},()=>['other','1']));bad('row_bound');assert.equal(tableReads,0);reset();levelSetup([]);theGame.questLevelsContainer.PushBack(null);bad('invalid_table');});
test('NGplus bad parameters fail without offering parent recommendation',()=>{for(const field of ['offset','max']){reset();levelSetup();ngp=1;if(field==='offset')offset=-1;else maxLevel=0;bad('invalid_level_context');}});
test('cross-parent duplicate and inactive identity fail native resolver',()=>{const {o}=levelSetup();o.parent=catalogueQuest('foreign',[]);bad('parent_mismatch');reset();levelSetup();catalogueQuest('foreign',[catalogueGoal('o')]);bad('duplicate_identity');reset();const x=levelSetup();statuses.set(x.o,JS_Inactive);bad('objective_not_revealed');});
test('completed objective metadata remains read-only, not an active activity',()=>{const {o}=levelSetup();statuses.set(o,JS_Success);const r=recommendation();assert.equal(r.success,true);assert.equal(r.known,true);assert.equal(r.activityLevelVerified,false);});
test('matched value or table identity drift during final read rejects',()=>{levelSetup();let seen=0;tableHook=(stage,t)=>{if(stage==='count'&&++seen===2)t.rows[0][1]='30';};bad('tables_changed');reset();levelSetup();factHook=()=>{factHook=null;theGame.questLevelsContainer[0]=table([['quest_base','12']]);};bad('tables_changed');});
test('last native context/version/clock changes cannot publish usable level',()=>{for(const action of [()=>worldFixture={},()=>savedRevision++,()=>OnPlannerCloseJournalBrowser(travelerJournalBrowserOwner,travelerJournalBrowserGeneration)]){reset();levelSetup();factHook=()=>{factHook=null;action();};bad('context_changed');}reset();levelSetup();theGame={...theGame,GetLocalTimeAsMilliseconds(){return endpointClockReads++>1?126:100;}};bad('time_budget');});
test('native GUI replacement during level read fails exact owner context',()=>{levelSetup();factHook=()=>{factHook=null;guiFixture={};};bad('context_changed');});
test('NGplus context changing after level reads invalidates recommendation',()=>{levelSetup();ngp=1;offset=20;let n=0;factHook=()=>{if(++n===2)ngp=0;};bad('level_context_changed');});
test('no tracking save membership localization tutorialfacts or pin reads',()=>{levelSetup();const before=[travelerManualSelectionEpoch,travelerManualSelectionRevision,travelerManualSelectionPairs.length];recommendation();assert.deepEqual([travelerManualSelectionEpoch,travelerManualSelectionRevision,travelerManualSelectionPairs.length],before);assert.equal(queryCount,0);assert.equal(publications.length,0);assert.ok(!calls.includes('GetTrackedQuest'));});
test('protected explicit probe has bounded structural receipt and exact pair',()=>{levelSetup();traveler_probe_quest_recommendation(712,'quest:q','journal:o');assert.match(diagnostics.at(-1),/TRAVELER_QUEST_LEVEL\|schema=1\|request=712\|reason=\|success=true\|known=true/);assert.match(diagnostics.at(-1),/scope=parent_quest.*suggested_level=12.*activity_level_verified=false/);assert.ok(diagnostics.at(-1).length<600);assert.ok(!diagnostics.at(-1).includes('quest:q'));});
test('probe last safety reentry cannot emit stale GUI recommendation',()=>{levelSetup();let n=0;theGame={...theGame,TravelerTestMapSafety(){if(++n===2)guiFixture={};return '';}};traveler_probe_quest_recommendation(714,'quest:q','journal:o');assert.match(diagnostics.at(-1),/reason=context_changed\|success=false\|known=false/);});
test('unsafe invalid probe never touches table or emits usable recommendation',()=>{levelSetup();probeSafety='owned_lock_unavailable';traveler_probe_quest_recommendation(713,'quest:q','journal:o');assert.equal(tableReads,0);assert.match(diagnostics.at(-1),/reason=unsafe_session\|success=false/);traveler_probe_quest_recommendation(0,'quest:q','journal:o');assert.match(diagnostics.at(-1),/reason=invalid_request\|success=false/);});
if(failed)process.exit(1);console.log(passed+' actual quest-recommendation cases passed');
'''
def validate_native_types(source):
 # Imported baseName is String; C2dArray returns CName, whose conversion must
 # remain visible even though the executable fixture lowers WS declarations.
 journal=Path('/tmp/witcher-audit/planner-real-data/journal.ws').read_text()
 table=Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts/core/2DArray.ws').read_text()
 assert re.search(r'baseName\s*:\s*string',journal)
 assert re.search(r'GetValueAtAsName\([^)]*\)\s*:\s*name',table)
 assert re.search(r'var targetName\s*:\s*string\s*;',source),'native baseName String assigned to non-String local'
 assert 'NameToString(table.GetValueAtAsName(0, j))' in source,'table CName must be explicitly converted'

def run(source):
 validate_native_types(source)
 with tempfile.TemporaryDirectory(prefix='traveler-level-') as d:
  p=Path(d)/'test.cjs';p.write_text(PREFIX+transpile(source)+transpile(PROBE.read_text())+FIXTURE+TESTS);return subprocess.run(['node',str(p)],text=True,capture_output=True,timeout=30)
def main():
 source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if '--mutations' in sys.argv:
  mutants=[('parent falsely activity','result.scope = "parent_quest";','result.scope = "parent_quest"; result.activityLevelVerified = true;'),('duplicate last-wins','result.matches > 1','result.matches > 999'),('NGplus omitted','result.suggestedLevel += offset;',''),('lowlevel falsely known','result.known = result.suggestedLevel > 1;','result.known = true;'),('unknown guessed','if (result.reason == "") result.success = true;','if (result.reason == "") { result.success = true; if (result.matches == 0) result.known = true; }'),('matched table drift ignored','if (result.matches == 1 && (NameToString(tables[matchedTable].GetValueAtAsName(0, matchedRow)) != targetName || tables[matchedTable].GetValueAtAsName(1, matchedRow) != levelValue)) result.reason = "tables_changed";','')]
  for label,a,b in mutants:
   assert a in source;r=run(source.replace(a,b,1));assert r.returncode and 'FAIL ' in (r.stdout+r.stderr) and 'SyntaxError' not in r.stderr,label;print('PASS mutation',label)
 try:
  validate_native_types(source.replace('var targetName : string;','var targetName : name;'))
 except AssertionError:print('PASS native imported type regression catches v16 mismatch')
 else:raise AssertionError('v16 native type mismatch erased')
 assert not re.search(r'\b(?:SetTrackedQuest|SetHighlightedObjective|GameplayFactsAdd|SaveGame|LoadGame|SetVarValue|LoadCSV)\s*\(',source)
 print('Source SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest())
if __name__=='__main__':main()

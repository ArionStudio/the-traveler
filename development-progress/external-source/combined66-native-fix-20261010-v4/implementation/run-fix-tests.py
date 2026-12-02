from pathlib import Path
import json,os,re,subprocess,sys
OUT=Path(__file__).resolve().parents[1]
ROOT=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe/candidates')
os.environ['TMPDIR']=str(OUT/'temp')
# Load existing syntax-lowering code with its actual repository dependency paths.
def load_test(kind,text):
 ns={'__file__':str(ROOT/kind/'test-native.py'),'__name__':'fix_tests'};exec(compile(text,str(ROOT/kind/'test-native.py'),'exec'),ns);ns['SOURCE']=OUT/'source'/('planner_decision_diagnostic.ws'if kind=='decision-lodge-v1'else'planner_journal_acquisition.ws');return ns
s=(ROOT/'decision-lodge-v1/test-native.py').read_text()
s=s.replace('StringToName=x=>x,','').replace('journal,quest,objective,load','journal,quest,objective,phase,load')
s=s.replace('const otag=', 'const ptag="Q310 Gather Lodge 3931F3E4-4B2E6D1B-7CB47CB7-09154FE5";\nconst otag=')
s=s.replace("journal={GetEntryByTag(tag){return tag===qtag?quest:tag===otag?objective:null;}","phase={GetLinkedParentGUID(){return quest.guid;},GetNumChildren(){return 1;},GetChild(i){return objective;}};journal={GetEntryByTag(tag){return tag===qtag?quest:tag===ptag?phase:tag===otag?objective:null;}")
# This fixture models casts at the API return boundary, not on the journal owner.
start=s.index('    source=re.sub(',s.index('def run(source):'));end=s.index('    lowered=C.transpile',start)
s=s[:start]+'''    source=re.sub(r'\\((CJournalQuest|CJournalQuestObjective|CJournalQuestPhase)\\)', '',source)
'''+s[end:]
s=s.replace("console.log(count+' native diagnostic source cases passed');", """test('native phase scan is bounded and rejects absent duplicated or changing children',()=>{for(const kind of ['missing','zero','overflow','duplicate','drift','parent']){reset();if(kind==='missing')phase=null;if(kind==='parent')phase.GetLinkedParentGUID=()=>"other";if(kind==='zero')phase.GetNumChildren=()=>0;if(kind==='overflow')phase.GetNumChildren=()=>65;if(kind==='duplicate')phase.GetNumChildren=()=>2;if(kind==='drift'){let n=0;phase.GetNumChildren=()=>++n;}assert.equal(TravelerDecisionDiagnostic(1).candidateOptionId,'');assert.equal(reads.length,0);}});
console.log(count+' native diagnostic source cases passed');""")
(OUT/'implementation/decision-lodge-v1-test-native.py').write_text(s)
n=load_test('decision-lodge-v1',s);n['main']()
s=(ROOT/'journal-acquisition-v1/test-native.py').read_text()
s=s.replace('const NameToString=s=>s,StringToName=s=>s,StrLen=s=>s.length,StrMid=(s,a)=>s.slice(a);','const names=new Map();function nativeName(text){if(!names.has(text))names.set(text,Object.freeze({text}));return names.get(text);}const NameToString=s=>{assert.equal(typeof s,"object");return s.text;},StrLen=s=>s.length,StrMid=(s,a)=>s.slice(a);')
s=s.replace('tag:id,','tag:nativeName(id),')
s=s.replace('return entries.get(t);','assert.equal(typeof t,"object");return entries.get(t.text);')
s=s.replace("assert.deepEqual(TravelerAcquisitionReadPending().pairs,[{questId:'quest:q',objectiveId:'journal:new'}]);", "assert.deepEqual(TravelerAcquisitionReadPending().pairs.map(x=>({questId:x.questId,objectiveId:x.objectiveId})),[{questId:'quest:q',objectiveId:'journal:new'}]);")
s=s.replace(" source=source.replace('.Size()'"," source=source.replace('pair = travelerAcquisitionPending[i];','pair = {...travelerAcquisitionPending[i]};')\n source=source.replace('.Size()'")
s=s.replace("console.log(passed+' native acquisition cases');", """test('pending resolution retains opaque native names and original GUIDs',()=>{const q=quest('q');OnTick();const o=goal(q,'o');OnQuestObjectiveEvent(q,o);assert.equal(travelerAcquisitionPending[0].questTag,q.tag);assert.equal(travelerAcquisitionPending[0].objectiveTag,o.tag);assert.equal(TravelerAcquisitionReadPending().pairs.length,1);entries.set('o',{...o,guid:'replaced'});assert.equal(TravelerAcquisitionReadPending().pairs.length,0);});
test('changed current tag cannot replace the originally observed pair',()=>{const q=quest('q');OnTick();const o=goal(q,'o');OnQuestObjectiveEvent(q,o);o.tag=nativeName('alias');entries.set('alias',o);assert.equal(TravelerAcquisitionReadPending().pairs.length,0);assert.equal(travelerAcquisitionPending[0].objectiveId,'journal:o');});
test('tampered qualified identity cannot publish a different pair',()=>{const q=quest('q');OnTick();OnQuestObjectiveEvent(q,goal(q,'o'));travelerAcquisitionPending[0].objectiveId='journal:other';assert.equal(TravelerAcquisitionReadPending().pairs.length,0);});
console.log(passed+' native acquisition cases');""")
(OUT/'implementation/journal-acquisition-v1-test-native.py').write_text(s)
n=load_test('journal-acquisition-v1',s);source=n['SOURCE'].read_text(encoding='utf-8-sig');r=n['run'](source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
for name,old,new in [('stored GUID','nativeQuest.guid != pair.questGuid || objective.guid != pair.objectiveGuid','false'),('stored qualified identity','if (pair.questId != expectedQuestId || pair.objectiveId != expectedObjectiveId) continue;','')]:
 assert old in source;r=n['run'](source.replace(old,new));assert r.returncode and 'FAIL'in r.stderr and 'SyntaxError'not in r.stderr,name;print('REJECTED '+name)
for file in ['planner_journal_acquisition.ws','planner_decision_diagnostic.ws']:
 assert 'StringToName('not in (OUT/'source'/file).read_text(encoding='utf-8-sig')
print('PASS no unsupported converter in either source')

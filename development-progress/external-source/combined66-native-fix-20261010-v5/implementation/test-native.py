#!/usr/bin/env python3
"""Run real WS bodies with native API fixtures; no REDengine/runtime claim."""
import importlib.util,re,subprocess,tempfile,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('checkpoint',HERE.parents[1]/'test-checkpoint-state.py');C=importlib.util.module_from_spec(s);s.loader.exec_module(C)
SOURCE=HERE/'planner_decision_diagnostic.ws'
PRE=r'''
class WSArray extends Array {Size(){return this.length;}}
const assert=require('node:assert/strict');
const JS_Active=1,JS_Success=2,JS_Failed=3,JS_Inactive=0;
let gameFixture,theGame,world,journal,quest,objective,phase,load,revision,values,reads,logs,hooks,path,qstate,ostate;
const qtag="STORY - Chapter 3 - Preparations in Novigrad EDCCCDF6-49D327D0-307CDABA-D4DB1F8A";
const ptag="Q310 Gather Lodge 3931F3E4-4B2E6D1B-7CB47CB7-09154FE5";
const otag="Head back to Dandelion's to meet with the Lodge 5251FB1B-4C949B48-69522180-4A9930EE";
const facts=['q310_geralt_helped_ciri_talk','q310_ciri_faced_lodge','q310_lodge_talk_done'];
const cast=(kind,x)=>x, NameToString=x=>x,StrLen=x=>x.length;
function TravelerPlannerCheckpointState(){return {};}
function GetWorld(){return world;}
function GetJournalManager(){return journal;}
function TravelerPlannerCheckpointRead(){return {success:true,loadSerial:load,revision};}
function TravelerPlannerCheckpointCurrent(l,r){return l>0&&l===load&&r===revision;}
function LogChannel(channel,line){assert.equal(channel,'TheTravelerProbe');logs.push(line);}
function FactsQuerySum(name){assert.ok(facts.includes(name));reads.push(name);if(hooks[reads.length])hooks[reads.length]();return values[(reads.length-1)%6];}
function reset(v=[1,0,0,1,0,0]){load=3;revision=4;values=v;reads=[];logs=[];hooks={};path='fixture/world';qstate=ostate=JS_Active;world={GetDepotPath(){return path;}};quest={guid:'q',GetNumChildren(){return 1;},GetChild(i){return phase;},GetUniqueScriptTag(){return qtag;}};objective={guid:'o',GetUniqueScriptTag(){return otag;},GetParentQuest(){return quest;}};phase={guid:'p',GetUniqueScriptTag(){return ptag;},GetLinkedParentGUID(){return quest.guid;},GetNumChildren(){return 1;},GetChild(i){return objective;}};journal={GetNumberOfActivatedOfType(t){assert.equal(t,'CJournalQuest');return quest?1:0;},GetActivatedOfType(t,out){assert.equal(t,'CJournalQuest');if(quest)out.push(quest);},GetEntryByTag(tag){return tag===qtag?quest:tag===ptag?phase:tag===otag?objective:null;},GetEntryStatus(e){return e===quest?qstate:ostate;}};gameFixture=theGame={TravelerDecisionDiagnostic};}
let count=0;
function test(name,fn){reset();fn();count++;console.log('PASS '+name);}
'''
TESTS=r'''
test('both opposite positive examples remain candidates with exact raw logs',()=>{for(const [v,opt]of [[[1,0,0,1,0,0],'together'],[[0,1,1,0,1,1],'alone']]){reset(v);const r=TravelerDecisionDiagnostic(99);assert.equal(r.candidateOptionId,opt);assert.equal(r.reason,'static_branch_fact_match');assert.equal(reads.length,6);assert.equal(logs.length,1);assert.match(logs[0],/rule=ciri-lodge:scene28:phase5810:v1/);assert.match(logs[0],/phase_sha256=335eec3f/);assert.match(logs[0],/scene_sha256=5be1df6b/);assert.match(logs[0],/token=99\|load=3\|revision=4\|world=fixture\/world/);assert.match(logs[0],/runtime_verified=false\|route_authority=false\|history_changed=false/);assert.ok(logs[0].includes('|helped_before='+v[0]+'|faced_before='+v[1]+'|completed_before='+v[2]));}});
test('zero and common completion never establish option',()=>{for(const x of [0,1,2147483647]){reset([0,0,x,0,0,x]);const r=TravelerDecisionDiagnostic(1);assert.equal(r.candidateOptionId,'');assert.equal(r.reason,'no_distinguishing_branch_fact');}});
test('both positive remains conflict',()=>{reset([1,2,0,1,2,0]);const r=TravelerDecisionDiagnostic(1);assert.equal(r.candidateOptionId,'');assert.equal(r.reason,'contradictory_branch_facts');});
test('negative and changed samples have no candidate',()=>{for(let i=0;i<6;i++){reset();values[i]=-1;assert.equal(TravelerDecisionDiagnostic(1).reason,'unsupported_fact_value');}reset([0,0,0,1,0,0]);assert.equal(TravelerDecisionDiagnostic(1).reason,'facts_changed');});
test('inactive or absent subject blocks all fact reads',()=>{for(const kind of ['quest','objective','qhidden','ohidden','qtag','otag','parent']){reset();if(kind==='quest')quest=null;if(kind==='objective')objective=null;if(kind==='qhidden')qstate=JS_Inactive;if(kind==='ohidden')ostate=JS_Inactive;if(kind==='qtag')quest.GetUniqueScriptTag=()=>otag;if(kind==='otag')objective.GetUniqueScriptTag=()=>qtag;if(kind==='parent')objective.GetParentQuest=()=>({guid:'other'});assert.equal(TravelerDecisionDiagnostic(1).candidateOptionId,'');assert.equal(reads.length,0);}});
test('revealed completed or failed subject allowed without completion inference',()=>{for(const state of [JS_Success,JS_Failed]){qstate=ostate=state;assert.equal(TravelerDecisionDiagnostic(1).candidateOptionId,'together');}});
test('invalid request and absent context are bounded and logged',()=>{for(const kind of ['token','owner','world','journal','load','path']){reset();if(kind==='owner')theGame={};if(kind==='world')world=null;if(kind==='journal')journal=null;if(kind==='load')load=0;if(kind==='path')path='';const r=TravelerDecisionDiagnostic(kind==='token'?0:1);assert.equal(reads.length,0);assert.equal(logs.length,1);assert.equal(r.candidateOptionId,'');assert.match(logs[0],/helped_before=-1/);}});
test('every read boundary rejects world load revision manager subject or owner replacement',()=>{for(let at=1;at<=6;at++)for(const kind of ['world','load','revision','journal','subject','owner','path']){reset();hooks[at]=()=>{if(kind==='world')world={GetDepotPath(){return path;}};if(kind==='load')load++;if(kind==='revision')revision++;if(kind==='journal')journal={...journal};if(kind==='subject')ostate=JS_Inactive;if(kind==='owner')theGame={};if(kind==='path')path='changed';};const r=TravelerDecisionDiagnostic(1);assert.equal(r.candidateOptionId,'',kind+at);assert.equal(r.reason,'scope_changed');assert.ok(reads.length<=6);assert.equal(logs.length,1);}});
test('journal getters reentry rejected before any sample',()=>{const original=journal.GetEntryStatus;journal.GetEntryStatus=e=>{load++;return original(e);};assert.equal(TravelerDecisionDiagnostic(1).candidateOptionId,'');assert.equal(reads.length,0);});
test('console entry explicit only, no cached prior candidate',()=>{traveler_decision_diagnostic(7);assert.equal(reads.length,6);assert.match(logs[0],/token=7/);reset([0,0,0,0,0,0]);assert.equal(TravelerDecisionDiagnostic(8).candidateOptionId,'');});
test('native phase scan is bounded and rejects absent duplicated or changing children',()=>{for(const kind of ['missing','zero','overflow','duplicate','drift','parent']){reset();if(kind==='missing')phase=null;if(kind==='parent')phase.GetLinkedParentGUID=()=>"other";if(kind==='zero')phase.GetNumChildren=()=>0;if(kind==='overflow')phase.GetNumChildren=()=>65;if(kind==='duplicate')phase.GetNumChildren=()=>2;if(kind==='drift'){let n=0;phase.GetNumChildren=()=>++n;}assert.equal(TravelerDecisionDiagnostic(1).candidateOptionId,'');assert.equal(reads.length,0);}});
test('activated quest query bounds partial duplicate and drift fail before facts',()=>{for(const kind of ['zero','negative','overflow','partial','duplicate','drift']){reset();let calls=0;journal.GetActivatedOfType=(t,out)=>{calls++;if(kind!=='partial'){out.push(quest);if(kind==='duplicate')out.push(quest);}};if(kind==='zero')journal.GetNumberOfActivatedOfType=()=>0;if(kind==='negative')journal.GetNumberOfActivatedOfType=()=>-1;if(kind==='overflow')journal.GetNumberOfActivatedOfType=()=>257;if(kind==='duplicate')journal.GetNumberOfActivatedOfType=()=>2;if(kind==='drift'){let n=0;journal.GetNumberOfActivatedOfType=()=>++n;}assert.equal(TravelerDecisionDiagnostic(1).candidateOptionId,'');assert.equal(reads.length,0);if(['zero','negative','overflow'].includes(kind))assert.equal(calls,0);}});
test('quest phase bounds duplicate drift and exact native roundtrips fail closed',()=>{for(const kind of ['zero','overflow','duplicate','drift','wrongtag','qroundtrip','proundtrip','oroundtrip']){reset();if(kind==='zero')quest.GetNumChildren=()=>0;if(kind==='overflow')quest.GetNumChildren=()=>257;if(kind==='duplicate')quest.GetNumChildren=()=>2;if(kind==='drift'){let n=0;quest.GetNumChildren=()=>++n;}if(kind==='wrongtag')phase.GetUniqueScriptTag=()=>qtag;if(kind.endsWith('roundtrip')){const lookup=journal.GetEntryByTag;const tag=kind==='qroundtrip'?qtag:kind==='proundtrip'?ptag:otag;journal.GetEntryByTag=n=>n===tag?{guid:'foreign'}:lookup(n);}assert.equal(TravelerDecisionDiagnostic(1).candidateOptionId,'');assert.equal(reads.length,0);}});
console.log(count+' native diagnostic source cases passed');
'''
def run(source):
    source=re.sub(r'\((CJournalQuest|CJournalQuestObjective|CJournalQuestPhase)\)', '',source)
    lowered=C.transpile(source.replace('exec function','function'))
    lowered=re.sub(r':\s*CWitcherJournalManager(?=[\s,)\{])','',lowered)
    with tempfile.TemporaryDirectory()as d:
        p=Path(d)/'native.js';p.write_text(PRE+lowered+TESTS);return subprocess.run(['node',str(p)],text=True,capture_output=True)
def main():
    source=SOURCE.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    mutants=[('subject gate','if (!TravelerDecisionDiagnosticSubject(journal)) return false;',''),('scope fence','return theGame == this && TravelerPlannerCheckpointCurrent(load, revision);','return true;'),('conflict','result.helpedAfter > 0 && result.facedAfter > 0','false'),('absence','result.helpedAfter == 0 && result.facedAfter == 0','false'),('log runtime','|runtime_verified=false','|runtime_verified=true')]
    for name,before,after in mutants:
        assert before in source;assert run(source.replace(before,after)).returncode!=0,name;print('REJECTED '+name)
if __name__=='__main__':main()

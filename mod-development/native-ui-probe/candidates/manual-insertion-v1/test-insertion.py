#!/usr/bin/env python3
"""Actual private AS adapter/native store+bridge+saved-capture pipeline. No WCC/AVM2 proof."""
import argparse,importlib.util,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
A=load('insert_adapter',ROOT/'test-manual-selection-adapter.py');CP=load('insert_checkpoint',ROOT/'test-checkpoint-state.py');F=load('insert_follow',ROOT/'test-objective-follow.py');B=A.BRIDGE;M=CP.MANUAL
AS=HERE/'TravelerManualSelection.as';CORE=HERE/'planner_manual_insertion.ws';BRIDGE=HERE/'planner_manual_selection_bridge.ws'
def execute(s):
 with tempfile.TemporaryDirectory(prefix='traveler-insertion-')as d:
  p=Path(d)/'test.cjs';p.write_text(s);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=60)
def lower(s):return A.transpile(s)
AS_CASES=r'''
const assert=require('node:assert/strict');let passed=0,failed=0;function test(n,f){try{f();passed++;console.log('PASS',n);}catch(e){failed++;console.error('FAIL',n,e.stack);}}
'''+A.FIXTURE+r'''
function offered(){const a=ready();addOne(a,'a');return a;}
test('first catalogue permits explicit suggestion without any acquisition-time or dependency claim',()=>{const a=offered(),p=a.insertionSuggestion('quest:q','journal:b');assert.equal(p.target,1);assert.equal(p.reason,'after_same_quest');assert.equal(p.acquisitionTimeVerified,false);assert.equal(p.routeCostVerified,false);assert.equal(p.dependencyCoverage,'unknown');assert.equal(a.getView().revision,2);assert.deepEqual(selectedIds(a),['journal:a']);});
test('explicit insert at chosen position preserves every existing relative position and completion',()=>{const a=offered();known(a,5,[goal('a'),goal('b'),goal('c')]);addOne(a,'c',6,[stop('a','q','completed'),stop('c')]);const p=a.insertionSuggestion('quest:q','journal:b');assert.equal(p.target,2);const r=a.insert(7,'quest:q','journal:b',1);assert.equal(r.event,'OnPlannerInsertManualSelection');assert.deepEqual(r.args.slice(2),[1,3,'quest:q','journal:b',1,5,a.getView().known.context]);assert.deepEqual(a.getView().selected,[]);assert.equal(a.accept(reply(a,r,[stop('a','q','completed'),stop('b'),stop('c')])).applied,true);assert.deepEqual(selectedIds(a),['journal:a','journal:b','journal:c']);assert.equal(a.getView().selected[0].completed,true);});
test('ordinary Add still appends, no automatic insertion on catalogue refresh',()=>{const a=offered();known(a,5,[goal('a'),goal('b'),goal('c')]);assert.deepEqual(selectedIds(a),['journal:a']);addOne(a,'b',6,[stop('a'),stop('b')]);assert.deepEqual(selectedIds(a),['journal:a','journal:b']);assert.equal(a.insertionSuggestion('quest:q','journal:b'),null);});
test('different quest and empty list suggest end only, no nearest or prerequisite inference',()=>{const a=setup();known(a,1,[goal('a'),goal('b','r')],[{id:'quest:q',title:'Q',state:'active',nativeStatus:1},{id:'quest:r',title:'R',state:'active',nativeStatus:1}]);metadata(a);begun(a);assert.equal(a.insertionSuggestion('quest:r','journal:b').target,0);addOne(a);assert.equal(a.insertionSuggestion('quest:r','journal:b').reason,'append_preserving_order');assert.equal(a.insertionSuggestion('quest:r','journal:b').target,1);});
test('completed failed stale and foreign candidates never become an insertion command',()=>{for(const state of ['completed','failed']){const a=setup();known(a,1,[goal('a','q',state)]);metadata(a);begun(a);assert.equal(a.insertionSuggestion('quest:q','journal:a'),null);assert.equal(a.insert(4,'quest:q','journal:a',0).applied,false);}const a=offered();for(const t of [-1,2,1.5,'1',NaN])assert.equal(a.insert(5,'quest:q','journal:b',t).applied,false);const r=a.beginCatalogue(5);assert.equal(a.insertionSuggestion('quest:q','journal:b'),null);assert.equal(a.insert(6,'quest:q','journal:b',0).applied,false);});
test('returned proposal mutation does not mutate selected state and confirmation uses fresh CAS',()=>{const a=offered(),p=a.insertionSuggestion('quest:q','journal:b');p.revision=999;p.target=0;assert.equal(a.getView().revision,2);const r=a.insert(5,'quest:q','journal:b',0);assert.equal(r.args[3],2);const d=reply(a,r,[stop('b'),stop('a')]);d.revision++;assert.equal(a.accept(d).applied,false);assert.equal(a.getView().mutationMayHaveApplied,true);});
test('cancellation consumes unknown insert and requires describe/read, not replay',()=>{const a=offered(),r=a.insert(5,'quest:q','journal:b',0);a.cancel();assert.equal(a.accept(reply(a,r,[stop('b'),stop('a')])).applied,false);assert.equal(a.insert(5,'quest:q','journal:b',0).applied,false);assert.equal(a.getView().mutationMayHaveApplied,true);});
test('last catalogue getter closing adapter vetoes reservation',()=>{const original=makeBrowser;let instance;makeBrowser=()=>{instance=original();return instance;};try{const a=offered();const get=instance.getView;let n=0;instance.getView=function(){const result=get();if(++n===5)a.close();return result;};assert.equal(a.insert(5,'quest:q','journal:b',0).applied,false);assert.equal(a.getView().phase,'closed');}finally{makeBrowser=original;}});
if(failed)process.exit(1);console.log(passed+' actual AS insertion cases');
'''
def run_as(s=None):return execute(A.BROWSER.transpile(A.BROWSER.SOURCE.read_text())+lower(s or AS.read_text())+AS_CASES)
def native_program(core=None,bridge=None):
 cp=CP.SOURCE.read_text();manual=M.SOURCE.read_text()
 for n in re.findall(r'@wrapMethod\(CR4GuiManager\)\s*function\s+(TravelerManual\w+|OnGameStart)\(',cp):manual=re.sub(r'function\s+'+n+r'\(','function '+('stock_'+n if n=='OnGameStart'else'wrapped_'+n)+'(',manual)
 fields=re.findall(r'@addField\(CR4Game\)\s*private saved var (\w+)\s*:',cp)
 collector=M.NATIVE.CAT.transpile(M.NATIVE.CAT.SOURCE.read_text().replace('OnPlannerRequestJournalCatalogue','NativeCatalogueEvent'))
 return CP.PREAMBLE+M.NATIVE.transpile(M.NATIVE.OWNER_SOURCE.read_text())+M.NATIVE.transpile(M.NATIVE.SOURCE.read_text())+M.transpile(manual)+M.transpile(M.PROBE.read_text())+CP.transpile(cp)+'\nconst SAVED_FIELDS='+repr(fields)+';\n'+collector+F.transpile(F.SOURCE.read_text())+B.transpile(bridge or BRIDGE.read_text())+M.transpile(core or CORE.read_text())+B.FIXTURE+r'''
wrappedMethod=function(...args){if(args.length===2 && typeof args[0]==='number')NativeCatalogueEvent(...args);else wrappedCalls.push(args);};
const insertionResetBase=reset;reset=function(){insertionResetBase();Object.assign(mapFixture,{TravelerManualInsertionIntentMatches});Object.assign(guiFixture,{TravelerManualSelectionInsert});travelerFollowCatalogueRequest=travelerFollowCatalogueGeneration=travelerManualInsertionCatalogueRequest=0;travelerFollowCatalogueContext=travelerFollowCatalogueOwner=travelerManualInsertionCatalogueContext='';travelerFollowCatalogueReady=false;m_menuState='GlobalMap';m_configUICalled=true;};
let m_menuState,m_configUICalled;
function insertCatalogue(token=40){OnPlannerRequestJournalCatalogue(token,travelerJournalBrowserOwner+':e:1:g:'+travelerJournalBrowserGeneration+':catalogue');assert.equal(travelerFollowCatalogueReady,true);}
function insertSetup(){twoGoals();initialize();add();catalogueQuest('r',[catalogueGoal('c')]);add('r','c');insertCatalogue();}
function inserted(token=50,q='q',o='b',target=1,e=travelerManualSelectionEpoch,r=travelerManualSelectionRevision){OnPlannerInsertManualSelection(token,context(),e,r,'quest:'+q,'journal:'+o,target,travelerFollowCatalogueRequest,travelerFollowCatalogueContext);return publications.at(-1)?.data;}
'''
NATIVE_CASES=r'''
test('native Insert changes membership once and actual checkpoint capture preserves old order/progress',()=>{insertSetup();statuses.set(entries.get('a'),JS_Success);const before=travelerPlannerCheckpointRevision;const data=inserted();assert.equal(data.complete,true);assert.equal(data.action,'insert');assert.equal(data.mutationApplied,true);assert.deepEqual(members(),[['quest:q','journal:a'],['quest:q','journal:b'],['quest:r','journal:c']]);assert.equal(data.rows[0].completed,true);assert.deepEqual(Array.from(TravelerPlannerCheckpointRead().stops,p=>[p.questId,p.objectiveId]),members());assert.equal(travelerPlannerCheckpointRevision,before+1);assert.ok(!calls.includes('GetTrackedQuest'));});
test('stale list version invalid target duplicate and wrongparent reject before insertion',()=>{for(const mode of ['revision','target','duplicate','parent','completed']){reset();insertSetup();const before=members(),r=travelerManualSelectionRevision;if(mode==='parent')entries.get('b').parent=catalogueQuest('foreign',[]);if(mode==='completed')statuses.set(entries.get('b'),JS_Success);const d=inserted(50,'q',mode==='duplicate'?'a':'b',mode==='target'?3:0,travelerManualSelectionEpoch,mode==='revision'?r-1:r);assert.equal(d.mutationApplied,false);assert.deepEqual(members(),before);assert.equal(travelerManualSelectionRevision,r);}});
test('matching cancellation and newer read during native resolve veto old insert without removing any row',()=>{for(const kind of ['cancel','newer']){reset();insertSetup();const before=members();let once=true;statusReadHook=()=>{if(!once)return;once=false;if(kind==='cancel')OnPlannerCancelManualSelectionRequest(50,context());else runBridge('describe',51);};inserted();assert.deepEqual(members(),before);assert.equal(travelerManualBridgeLastRequest,kind==='cancel'?50:51);}});
test('native catalogue refresh during resolver vetoes old captured Known authority',()=>{insertSetup();const before=members();let once=true;statusReadHook=()=>{if(once){once=false;insertCatalogue(41);}};const d=inserted();assert.deepEqual(members(),before);assert.ok(!d || d.action!=='insert' || d.mutationApplied===false);});
test('old catalogue token or foreign context cannot even start current insert',()=>{insertSetup();const before=members(),n=publications.length;OnPlannerInsertManualSelection(50,context(),1,3,'quest:q','journal:b',1,39,travelerFollowCatalogueContext);OnPlannerInsertManualSelection(50,context(),1,3,'quest:q','journal:b',1,40,'foreign');assert.deepEqual(members(),before);assert.equal(publications.length,n);});
test('confirmed insert token cannot replay or overwrite a newer user order',()=>{insertSetup();inserted();const r=travelerManualSelectionRevision;inserted();assert.equal(travelerManualSelectionRevision,r);assert.equal(members().length,3);});
test('checkpoint capture failure does not lie about committed transient membership or disk',()=>{insertSetup();factReadHook=()=>{factReadHook=null;gameFixture.GetGuiManager=()=>({});};inserted();assert.equal(members().length,3);assert.ok(diagnostics.some(s=>s.includes('stage=capture_insert')&&s.includes('reason=selection_changed')));});
if(failed)process.exit(1);console.log(passed+' actual native insertion cases');
'''
def run_native(core=None,bridge=None):return execute(native_program(core,bridge)+NATIVE_CASES)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
 for r in [A.run(AS.read_text()),run_as(),run_native()]:
  print(r.stdout,end='');print(r.stderr,end='');assert not r.returncode
 if a.mutations:
  for n,x,y in [('preserved target','travelerManualSelectionPairs.Insert(target, pair)','travelerManualSelectionPairs.PushBack(pair)'),('catalogue commit fence','!mapMenu.TravelerManualInsertionIntentMatches(token, bridgeContext)','false'),('active candidate','(!resolved.rows[0].available || resolved.rows[0].completed)','false')]:
   text=CORE.read_text();assert x in text;nresult=run_native(text.replace(x,y));assert nresult.returncode and 'FAIL' in nresult.stderr and 'SyntaxError'not in nresult.stderr,n;print('PASS native mutant',n)
  for n,x,y in [('expected order','expected.splice(target,0,{questId:questId,id:id});','expected.push({questId:questId,id:id});'),('unavailable offers','row.available!==true || row.completed!==false','false'),('fresh insert reservation','pending!=null || !selectedFresh || !initialized','false'),('no navigation claim','routeCostVerified:false','routeCostVerified:true')]:
   text=AS.read_text();assert x in text;r=run_as(text.replace(x,y));assert r.returncode and 'FAIL' in r.stderr and 'SyntaxError'not in r.stderr,n;print('PASS AS mutant',n)
if __name__=='__main__':main()

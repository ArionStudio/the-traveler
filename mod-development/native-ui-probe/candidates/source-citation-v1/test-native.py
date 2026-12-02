from pathlib import Path
import importlib.util,subprocess,re
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('citation_detail_tests',HERE.parents[1]/'test-objective-details.py');D=importlib.util.module_from_spec(s);s.loader.exec_module(D)
s=importlib.util.spec_from_file_location('citation_composer',HERE/'compose.py');C=importlib.util.module_from_spec(s);s.loader.exec_module(C)
FIXTURE=r'''
let articleSubject=null,loadHook=null,loads=0;
const citationReset=reset;reset=function(){citationReset();articleSubject=null;loadHook=null;loads=0;};
function LoadResource(path,sync){assert.equal(path,'gameplay\\journal\\quests\\q002healingwoman.journal');assert.equal(sync,true);loads++;if(loadHook)loadHook();return articleSubject?{GetEntry(){return articleSubject;}}:null;}
FlashArray.prototype.PushBackFlashString=function(x){this.value.push(x);};
'''
CASES=r'''
test('exact reviewed subject GUID gets real bundled citation with no cutoff assertion',()=>{const q=setup();articleSubject=q;const d=details();assert.equal(d.success,true);assert.deepEqual(d.visibleClaimIds,['lena-boundary']);assert.equal(d.claimSources[0].canonicalHttps,'https://witcher.fandom.com/wiki/On_Death%27s_Bed');assert.equal(d.claimSources[0].verificationState,'source-conflict');assert.equal(loads,1);assert.equal(d.focusSubmitted,false);});
test('same title or related quest with different GUID never gets article',()=>{setup();articleSubject=catalogueQuest('related',[]);const d=details();assert.equal(d.success,true);assert.equal(d.claimSources,undefined);});
test('unavailable resource leaves native detail usable without citation',()=>{setup();const d=details();assert.equal(d.success,true);assert.equal(d.claimSources,undefined);assert.equal(loads,1);});
test('inactive quest or objective never loads or projects source',()=>{for(const mode of ['quest','objective']){reset();const q=setup(mode==='objective'?JS_Inactive:JS_Active,undefined,mode==='quest'?JS_Inactive:JS_Active);articleSubject=q;const d=details();assert.equal(d.success,false);assert.equal(loads,0);assert.equal(d.claimSources,undefined);}});
test('load changing native status suppresses prose and source together',()=>{const q=setup();articleSubject=q;loadHook=()=>statuses.set(q,JS_Inactive);const d=details();assert.equal(d.success,false);assert.equal(d.claimSources,undefined);assert.equal(d.description,'');});
test('load changing owner generation suppresses source',()=>{const q=setup();articleSubject=q;loadHook=()=>OnPlannerCloseJournalBrowser('journal-browser:1',1);const d=details();assert.equal(d.success,false);assert.equal(d.claimSources,undefined);});
test('active detail focus still carries matching citation and preserves native focus result',()=>{const q=setup();articleSubject=q;const d=details('q1','o1',90,BROWSE_CONTEXT,true);assert.equal(loads,1);assert.equal(d.focusSubmitted,true);assert.equal(d.claimSources[0].claimId,'lena-boundary');});
if(failed)process.exit(1);console.log(passed+' native detail/citation cases; engine execution pending');
'''
def program(source):
 # Preserve WS path escapes as JS literal escapes for the semantic harness.
 source=source.replace('(CJournalResource)','').replace('"gameplay\\journal\\quests\\q002healingwoman.journal"','"gameplay\\\\journal\\\\quests\\\\q002healingwoman.journal"')
 return D.PREAMBLE+FIXTURE+D.transpile(D.OWNER_SOURCE.read_text())+re.sub(r':\s*CScriptedFlashObject(?=[,)])','',D.transpile(source.replace('https://','CITATION_HTTPS_SENTINEL'))).replace('CITATION_HTTPS_SENTINEL','https://')+D.TESTS[:D.TESTS.index('if(failed)process.exit')]+CASES
if __name__=='__main__':
 source=(HERE/'planner_source_citation.ws').read_text()+'\n'+C.native_details(D.SOURCE.read_text())
 r=subprocess.run(['node','-e',program(source)],capture_output=True,text=True,timeout=30);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 old='subject.guid == nativeQuest.guid';assert old in source
 r=subprocess.run(['node','-e',program(source.replace(old,'true'))],capture_output=True,text=True,timeout=30);assert r.returncode and 'FAIL 'in r.stderr and 'SyntaxError'not in r.stderr
 print('PASS related-subject mutant rejected')

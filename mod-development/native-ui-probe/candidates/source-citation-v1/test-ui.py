from pathlib import Path
import importlib.util,subprocess,json,argparse,re
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('citation_lower',HERE.parents[1]/'test-run-preferences-ui.py');B=importlib.util.module_from_spec(s);s.loader.exec_module(B)
PRE=r'''
const assert=require('node:assert/strict');const int=x=>Number(x)|0;let passed=0;function test(n,f){setup();f();passed++;console.log('PASS '+n);}
let epoch,wpDetails,wpOpen,rsActive,coActive,wmMove,wmQueued,wmPendingCommand,wjDetailRequest,wjDetailContext,cfZone,cfAction,cfStamp,wjRenderWanted,hook,drawHook;
const InputValue={KEY_DOWN:'down',KEY_UP:'up'},KeyCode=Object.fromEntries(['ESCAPE','PAD_B_CIRCLE','UP','PAD_DIGIT_UP','DOWN','PAD_DIGIT_DOWN','ENTER','PAD_A_CROSS'].map(x=>[x,x]));
const wpInfo={tfObjective:{scrollV:7}},wpFooter={mcBackground:{height:20}},wpPanel={};const ndFollowButton={},ndNextButton={},dfManualButton={},dfLevelButton={},dfRestoreButton={},dfRefreshButton={},rcRefreshButton={},rcExpandButton={},wmActions={};function ndLayoutActions(){}
const MouseEvent={CLICK:'click'};function wpText(k){return k;}function wmEscape(s){return s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');}
function cfCapture(){return {epoch,questId:'quest:subject',id:'journal:known'};}function cfCurrent(s){if(hook){const f=hook;hook=null;f();}return s.epoch===epoch;}
const wjBrowser={getView(){return {detailsPhase:'ready',details:{questId:'quest:subject',id:'journal:known'}};}};
function wpDraw(){if(drawHook){const f=drawHook;drawHook=null;f();}wpInfo.tfObjective.scrollV=1;}function cfDraw(){}function cfReset(){cfZone='rows';cfAction='';}function dsScroll(d){wpInfo.tfObjective.scrollV+=d;}
function ndMakeAction(){return {visible:true,addEventListener(){}};}function ndSetAction(){}
function setup(){epoch=1;wpDetails=wpOpen=true;rsActive=coActive=false;wmMove=wmQueued=wmPendingCommand=null;wjDetailRequest=11;wjDetailContext='detail:1';cfZone='rows';cfAction='';cfStamp=null;wjRenderWanted=false;hook=drawHook=null;scReset();scHeld={};wpInfo.tfObjective.scrollV=7;}
function source(){return {claimId:'lena-boundary',title:"On Death's Bed",canonicalHttps:'https://witcher.fandom.com/wiki/On_Death%27s_Bed',sourceKind:'community-wiki',verificationState:'source-conflict',checkedAtUtc:'2026-10-06T17:28:27.231306+00:00',coverage:'Search-index excerpt only; current game rule not verified.'};}
function envelope(){return {success:true,requestId:11,context:'detail:1',questId:'quest:subject',id:'journal:known',visibleClaimIds:['lena-boundary'],claimSources:[source()]};}
function key(code,value){const e={details:{code,value},handled:false,stopImmediatePropagation(){this.stopped=true;}};scHandleInput(e);return e;}
'''
CASES=r'''
test('real reviewed metadata stays offline and displays escaped exact title URL status and coverage',()=>{scAccept(envelope());assert.ok(scAvailable());assert.ok(scOpen());const text=scInfo('original');for(const v of ["On Death's Bed",'https://witcher.fandom.com/wiki/On_Death%27s_Bed','citationCommunity','citationStatus_source-conflict','2026-10-06','Search-index excerpt'])assert.ok(text.includes(v),v);assert.equal(epoch,1);});
test('Back restores original detail scroll and controller Source focus',()=>{scAccept(envelope());scOpen(true);assert.equal(wpInfo.tfObjective.scrollV,1);assert.ok(scBack());assert.equal(scView,null);assert.equal(wpInfo.tfObjective.scrollV,7);assert.equal(cfAction,'source');assert.equal(cfZone,'actions');assert.equal(scInfo('original'),'original');});
test('Back key release stays owned and cannot close the restored detail',()=>{scAccept(envelope());scOpen();assert.ok(key('PAD_B_CIRCLE','down').handled);assert.equal(scView,null);assert.ok(key('PAD_B_CIRCLE','up').handled);assert.ok(wpDetails);});
test('missing hidden foreign and malformed citations offer no Source action',()=>{for(const mode of ['none','hidden','foreign','http','kind','duplicate','bound','encoded']){setup();let e=envelope();if(mode==='none')delete e.claimSources;if(mode==='hidden')e.visibleClaimIds=['other'];if(mode==='foreign')e.id='journal:hidden';if(mode==='http')e.claimSources[0].canonicalHttps='http://witcher.fandom.com/x';if(mode==='kind')e.claimSources[0].sourceKind='official-documentation';if(mode==='duplicate')e.claimSources.push(e.claimSources[0]);if(mode==='bound')e.visibleClaimIds=Array(17).fill('x');if(mode==='encoded')e.claimSources[0].canonicalHttps='https://witcher.fandom.com/wiki/%zz';scAccept(e);assert.equal(scAvailable(),false,mode);}});
test('no projection outside selected visible details',()=>{wpDetails=false;scAccept(envelope());assert.equal(scSources.length,0);});
test('owner changes retire open source without restoring stale detail position',()=>{scAccept(envelope());scOpen(true);epoch++;assert.equal(scInfo('new context'),'new context');assert.equal(scView,null);assert.equal(scAvailable(),false);});
test('getter cancellation cannot publish retired source metadata',()=>{let e=envelope();Object.defineProperty(e.claimSources[0],'coverage',{get(){scReset();return 'coverage';}});scAccept(e);assert.equal(scSources.length,0);});
test('final current callback cancellation cannot resurrect sources',()=>{const e=envelope();let calls=0;const original=cfCurrent;cfCurrent=s=>{if(++calls===2)scReset();return original(s);};scAccept(e);cfCurrent=original;assert.equal(scSources.length,0);});
test('growing visible claim array cannot turn bounded copy into unbounded loop',()=>{let e=envelope();Object.defineProperty(e.visibleClaimIds,0,{get(){e.visibleClaimIds.push('hidden');return 'lena-boundary';}});scAccept(e);assert.equal(scSources.length,0);assert.equal(e.visibleClaimIds.length,2);});
test('projection is copied and external metadata mutation cannot change the open view',()=>{const e=envelope();scAccept(e);e.claimSources[0].title='changed';scOpen();assert.ok(scInfo('').includes("On Death's Bed"));assert.ok(!scInfo('').includes('changed'));});
test('HTML in article metadata remains literal text',()=>{const e=envelope();e.claimSources[0].title='<a href="event:open">x</a>';scAccept(e);scOpen();assert.ok(scInfo('').includes('&lt;a'));assert.ok(!scInfo('').includes('<a'));});
test('open reentrancy cannot publish a source view or change replacement scroll',()=>{scAccept(envelope());drawHook=()=>{scReset();epoch++;};assert.equal(scOpen(),false);assert.equal(scView,null);});
test('Back and redraw cannot retire a source opened by a current-context callback',()=>{for(const fn of [()=>scBack(),()=>scInfo('old'),()=>scDraw(),()=>key('UP','down')]){setup();scAccept(envelope());scOpen(true);let newer;hook=()=>{scAccept(envelope());scOpen(true);newer=scView;};fn();assert.ok(newer);assert.equal(scView,newer);}});
console.log(passed+' citation UI behavior cases; Flash rendering pending');
'''
def run(source):return subprocess.run(['node','-e',PRE+B.lower(source)+CASES],capture_output=True,text=True,timeout=30)
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--emitted',type=Path);args=parser.parse_args();source=(HERE/'PlannerSourceCitation.as.inc').read_text()
 if args.emitted:
  spec=importlib.util.spec_from_file_location('sc_test_compose',HERE/'compose.py');composer=importlib.util.module_from_spec(spec);spec.loader.exec_module(composer)
  source=source[:source.index('        private function scReset')]+ '\n'.join(v for k,v in composer.J.methods(args.emitted.read_text(),r'\w+',None).items() if k.startswith('sc'))
  source=re.sub(r':\s+(Object|Array|String|Boolean|int|void|MovieClip|InputEvent|InputDetails|Event)',r':\1',source)
 r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 for name,old,new in ([] if args.emitted else [('claim disclosure','visible["$"+id]!==true','false'),('restoration','scroll:view.scroll','scroll:1'),('late retire',' || scSerial!==serial)return;',' )return;')]):
  if name=='restoration':old='scrollV=view.scroll';new='scrollV=1'
  assert old in source;r=run(source.replace(old,new));assert r.returncode and 'SyntaxError'not in r.stderr,name;print('PASS mutant',name)

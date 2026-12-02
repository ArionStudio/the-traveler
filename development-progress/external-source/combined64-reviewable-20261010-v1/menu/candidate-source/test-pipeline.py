"""Actual native setup/preset/checkpoint -> composed AS -> Start -> native commit.
Engine/menu/Flash transport boundaries remain explicit mocks, not native proof.
"""
from pathlib import Path
import importlib.util,subprocess
HERE=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
N=load('setup_native_pipeline',HERE/'test-native.py');U=load('setup_ui_pipeline',HERE/'test-ui.py')
native=N.T.PRE+N.T.sources(N.BASE.read_text(encoding='utf-8-sig'))+N.lower(N.SOURCE.read_text())+N.BOUNDARY
native+='''return {reset(){reset();travelerSetupAfterLoad=true;},newGame(){values.set('the_traveler_shared/onboarding_completed','true');travelerSetupNewGame=true;},call(name,args){const n=publications.length;if(name==='OnPlannerSetupRead')OnPlannerSetupRead(...args);else if(name==='OnPlannerSetupStart')OnPlannerSetupStart(...args);else if(name==='OnPlannerSetupCancel')OnPlannerSetupCancel(...args);return publications.length>n?publications.at(-1):null;},state(){return {writes:structuredClone(writes),completed:travelerSetupRunCompleted,checkpoint:cp()}}};'''
full,_=U.C.compose(U.C.BASE.read_text());methods=U.C.J.methods(full);selected=['mgNode','mgOptions','mgValue','mgText','psShared','psRun']
source=U.re.sub(r':\s*(?:TextField|TextFormat)(?=[\s,)=;{])','',U.M.M.syntax(U.SOURCE.read_text()))
code=U.M.PRE+U.M.M.syntax('\n'.join(methods[n]for n in selected))+source+U.BOUNDARY+'function NativeSide(){'+native+'}\n'
code+='''const nativeSide=NativeSide();const nativeDispatch=dispatchEvent;dispatchEvent=e=>{nativeDispatch(e);if(e.type==='call' && e.name.startsWith('OnPlannerSetup')){const response=nativeSide.call(e.name,e.args);if(response)boReceive(response);}};
function readyNative(newGame=false){reset();nativeSide.reset();if(newGame)nativeSide.newGame();boQueryWanted=true;frame();assert.equal(boTop(),null);frame();assert.equal(boTop(),boEntry);}
test('actual native first-load read -> editable AS -> explicit Start -> checkpoint and completion',()=>{readyNative();select('freely');select('start');assert.equal(nativeSide.state().completed,false);frame();assert.equal(nativeSide.state().completed,true);assert.equal(nativeSide.state().checkpoint.preferences.manualOrdering,true);assert.equal(boTop(),boEntry);frame();assert.equal(boTop(),null);});
test('actual native new-run -> AS run-only draft -> commit with zero shared writes',()=>{readyNative(true);assert.equal(boDraft.mode,'new_run');select('more');select('start');frame();const state=nativeSide.state();assert.equal(state.completed,true);assert.deepEqual(state.writes,[]);assert.equal(state.checkpoint.preferences.includeRevealedLocations,true);});
test('actual native Back cancellation -> later AS Start cannot change checkpoint',()=>{readyNative();const before=nativeSide.state().checkpoint;handleNavigateBack();frame();assert.deepEqual(nativeSide.state().checkpoint,before);assert.equal(nativeSide.state().completed,false);assert.deepEqual(nativeSide.state().writes,[]);});
console.log(passed+' actual WS→AS→native setup pipelines');'''
r=subprocess.run(['node','-e',code],capture_output=True,text=True,timeout=30);print(r.stdout,end='');print(r.stderr,end='');assert not r.returncode

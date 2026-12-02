"""Actual planned-choice controls and existing controller action pipeline."""
from pathlib import Path
import argparse,importlib.util,re,subprocess
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('choice_control_ui',HERE/'test-ui.py');U=importlib.util.module_from_spec(s);s.loader.exec_module(U)
PRE=r'''
let wmDiscardConfirm=false,wpConfirmHint={},wpBackHint={},wpSelectHint={},cfHeld={},coHeld={},rsHeld={},cfReceipts=0,cfFrame=null;
function cfCurrent(stamp){return stamp!=null;}function cfReceipt(){}function ndHandleInput(){}function wpText(key){return key;}function wpDrawPreservingScroll(){}function cfInvalidate(){cfZone='rows';}
function cfReset(){cfZone='rows';cfStamp=null;cfAction='';}
function buttons(){cpButtons=Array.from({length:6},()=>({visible:true,enabled:true}));cfZone='actions';cfStamp={};cfAction='choicePrevious';cfHeld={};}
'''
CASES=r'''
test('actual controller focus traverses every choice action and supplies exact localized confirmation',()=>{ready();buttons();const expected=['previous','next','apply','clear','story','back'];for(let i=0;i<6;i++){cfAdjustHints();assert.equal(wpConfirmHint.label,'the_traveler_choice_ui_'+expected[i]);const e=input(KeyCode.DOWN);assert.equal(cpHandleInput(e),false);assert.equal(cfHandleInput(e),true);cfHandleInput(input(KeyCode.DOWN,'up'));}assert.equal(cfAction,'choicePrevious');});
test('actual controller confirm dispatches planned intent with matching revision and owns its release',()=>{ready();buttons();cfAction='choiceApply';const revision=ccState.revision;const e=input(KeyCode.ENTER);assert.equal(cpHandleInput(e),false);assert.equal(cfHandleInput(e),true);assert.equal(cpPending.expected,revision);assert.equal(cpPending.kind,'apply');assert.equal(cfHandleInput(input(KeyCode.ENTER,'up')),true);assert.deepEqual(ccView().plans,[]);});
test('actual controller next action changes option without persisting or expanding story',()=>{ready();buttons();cfAction='choiceNext';cfHandleInput(input(KeyCode.ENTER));cfHandleInput(input(KeyCode.ENTER,'up'));assert.equal(cpView.index,1);assert.equal(cpView.expanded,false);assert.equal(cpPending,null);assert.deepEqual(ccView().plans,[]);});
test('actual controller Story action is explicit and does not persist',()=>{ready();buttons();cfAction='choiceStory';cfHandleInput(input(KeyCode.ENTER));assert.equal(cpView.expanded,true);assert.equal(cpPending,null);assert.ok(cpInfo('').includes('storyUnavailable'));});
console.log(count+' actual controller choice pipeline cases');
'''
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--emitted',type=Path);a=p.parse_args()
 text=a.emitted.read_text()if a.emitted else U.X.compose(Path('/tmp/witcher-audit/combined-focus-choice-qr64-linux-20261010-v2/MapMenu.as').read_text())[0]
 methods=U.X.J.methods(text,r'\w+',None);fragment=(HERE/'PlannerChoicePlans.as.inc').read_text();cc=(HERE.parent/'conditional-choice-v1/PlannerConditionalChoices.as.inc').read_text()
 fragment=fragment[:fragment.index('        private function cpInit')]+ '\n'.join(v for k,v in methods.items()if k.startswith('cp'));cc=cc[:cc.index('        private function ccReset')]+ '\n'.join(v for k,v in methods.items()if k.startswith('cc'))
 pipeline='\n'.join(methods[n]for n in ['cfActions','cfSelectedAction','cfActivate','cfNavigateActions','cfHandleInput','cfAdjustHints'])
 source=U.C.PRE+U.PRE+PRE+U.C.B.lower(re.sub(r':\s+(\w+)',r':\1',cc+fragment+pipeline))+CASES
 r=subprocess.run(['node','-e',source],capture_output=True,text=True,timeout=30);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0

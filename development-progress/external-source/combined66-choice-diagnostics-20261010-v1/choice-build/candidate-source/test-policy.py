"""Execute the actual accepted-policy receiver and save-intent restoration."""
from pathlib import Path
import argparse,importlib.util,re,subprocess
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('choice_policy_ui',HERE/'test-ui.py');U=importlib.util.module_from_spec(s);s.loader.exec_module(U)
PRE=r'''
let rpPending=null,consumed=null;const rpAdapter={project(){return base();}};function rpReceipt(){}function removeEventListener(){}function rpFrame(){}
function jpConsumeProjection(p,data){consumed={projection:p,plans:ccView().plans};}
function incoming(){rpPending={token:11,context:'policy',owner:'owner:1',generation:1,bindingEpoch:undefined,catalogueRequestId:3,catalogueContext:'catalogue:3',runtimeEpoch:4,revision:2,selectionOnly:true,started:100,requestDispatched:true,checkpointLoadSerial:7,checkpointRevision:9};return {schemaVersion:1,requestId:11,context:'policy',owner:'owner:1',bindingGeneration:1,checkpointLoadSerial:7,checkpointRevision:9,success:true,reason:'',respectLevels:true,levelMargin:5,includeRevealedLocations:false,informationScope:0,geraltLevel:10,choiceIntentPayload:cpPack([{decisionId:'synthetic-choice',optionId:'right'}])};}
'''
CASES=r'''
test('accepted loaded policy restores persisted reviewed intent before Journey consumption without opening UI',()=>{const production=ccAccept;try{ccAccept=(p,e)=>{assert.equal(e,null);return production(p,evidence(p));};rpReceive(incoming());assert.equal(cpView,null);assert.equal(consumed.plans[0].optionId,'right');assert.equal(ccView().projection.rows[2].choiceState,'selected');assert.equal(rpProjection.rows[2].conditional,true);}finally{ccAccept=production;}});
test('production unavailable mapping keeps saved intent out of live prerequisites and visible options',()=>{rpReceive(incoming());assert.deepEqual(ccView().plans,[]);assert.equal(ccView().coverage,'unavailable');assert.equal(ccView().decisions.length,0);assert.equal(rpProjection.rows[2].conditional,true);});
test('choice transport getter runs before publication and cannot overwrite newer policy request',()=>{const data=incoming();Object.defineProperty(data,'choiceIntentPayload',{get(){assert.equal(rpProjection,null);assert.equal(ccState,null);rpPending={token:99};return cpPack([]);}});rpReceive(data);assert.equal(rpPending.token,99);assert.equal(rpProjection,null);assert.equal(ccState,null);});
console.log(count+' actual policy choice persistence cases; synthetic mappings isolated');
'''
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--emitted',type=Path);a=p.parse_args();text=a.emitted.read_text()if a.emitted else U.X.compose(Path('/tmp/witcher-audit/combined-focus-choice-qr64-linux-20261010-v2/MapMenu.as').read_text())[0]
 methods=U.X.J.methods(text,r'\w+',None);fragment=(HERE/'PlannerChoicePlans.as.inc').read_text();cc=(HERE.parent/'conditional-choice-v1/PlannerConditionalChoices.as.inc').read_text()
 fragment=fragment[:fragment.index('        private function cpInit')]+ '\n'.join(v for k,v in methods.items()if k.startswith('cp'));cc=cc[:cc.index('        private function ccReset')]+ '\n'.join(v for k,v in methods.items()if k.startswith('cc'))
 pipeline=methods['rpReceive']+methods['rpCurrent'];source=U.C.PRE+U.PRE+PRE+U.C.B.lower(re.sub(r':\s+(\w+)',r':\1',cc+fragment+pipeline))+CASES
 r=subprocess.run(['node','-e',source],capture_output=True,text=True,timeout=30);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0

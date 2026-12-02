#!/usr/bin/env python3
"""Execute actual composed controller/metadata input methods together."""
from pathlib import Path
import importlib.util,sys
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('overview_combined_ui',ROOT/'test-checkpoint-overview-ui.py');T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
spec=importlib.util.spec_from_file_location('overview_combined_compose',ROOT/'compose-checkpoint-overview.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
BASE=Path('/tmp/witcher-audit/planner-controller-focus-geometry-v1/source/ui/MapMenu.as')
EXTRA=r'''
 var cfZone='rows',cfAction='',cfStamp=null,cfHeld={},cfFrame=null,cfSettingsConfirm=null,cfReceipts=0;
 var wpData=[],wpIndex=0,wmTab='known',rsSerial=0,rsReadRequest=0,rsLoad=0,rsRevision=0,rsModule=-1,rsIndex=0,rsHeld={},rsDraft=null,rsPending=null,rsModules=[];
 var dfSerial=0,dfSnapshot=null;
 const wpConfirmHint={label:'',visible:true},wpBackHint={label:''},wpSelectHint={label:''};let draws=0;
 const wmAdapter={getView(){return {bindingEpoch:1,known:{requestId:5,context:'owned',fresh:true},selectedFresh:true,runtimeEpoch:1,revision:3};}};
 const wpMouseReady=true;
 function wpDrawPreservingScroll(){draws++;coDraw();}
 function cfReceipt(){}
 function ndHandleInput(){}
 Object.assign(KeyCode,{F:70,N:78,P:80,PAD_RIGHT_TRIGGER:151,PAD_LEFT_SHOULDER:145,PAD_RIGHT_SHOULDER:146});
'''
TESTS=r'''
test('actual CF priority exposes all four metadata actions with standard directions/confirm',()=>{const d=opened();d.coDraw();d.index(3);d.focus(39);d.focus(39,'up');assert.equal(d.focusState().action,'metadataEdit');d.focus(40);d.focus(40,'up');assert.equal(d.focusState().action,'metadataClear');d.focus(13);d.focus(13,'up');assert.equal(d.state().dirty,true);d.coDraw();d.focus(39);d.focus(39,'up');d.focus(40);d.focus(40,'up');d.focus(40);d.focus(40,'up');assert.equal(d.focusState().action,'metadataApply');d.focus(13);d.focus(13);d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyCheckpointOverview').length,1);});
test('actual CF stale metadata stamp consumes confirm instead of acting on a changed field',()=>{const d=opened();d.coDraw();d.focus(39);d.focus(39,'up');d.index(2);d.focus(13);d.focus(13,'up');d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerEditCheckpointLabel').length,0);assert.equal(d.focusState().zone,'rows');});
test('actual metadata Back release remains owned after closing pane',()=>{for(const code of [27,139]){const d=opened();d.coDraw();assert.equal(d.focus(code).handled,true);assert.equal(d.state().active,false);assert.equal(d.focus(code,'up').handled,true);}});
test('actual native global/shoulder/trigger keys propagate through CF and metadata untouched',()=>{const d=opened();d.coDraw();for(const code of [67,70,78,80,145,146,150,151])for(const value of ['down','up'])assert.equal(d.focus(code,value).handled,false);assert.equal(d.state().active,true);assert.equal(uiCalls(d,'OnPlannerEditCheckpointLabel').length,0);});
test('composed CF inactive/pending metadata never enables an old Apply',()=>{const d=opened();d.coDraw();d.coClear();d.coDraw();d.focus(39);d.focus(39,'up');d.coQueue('text');d.focus(13);d.focus(13,'up');d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyCheckpointOverview').length,0);assert.equal(uiCalls(d,'OnPlannerEditCheckpointLabel').length,1);});
if(failed)process.exit(1);console.log(passed+' actual composed CF/metadata cases passed');
'''
def run(composed):
    methods=C.R.methods(composed)
    names=['cfReset','cfCapture','cfCurrent','cfActions','cfSelectedAction','cfEnterActions','cfNavigateActions','cfActivate','cfHandleInput','wmNativeReservedInput']
    code=T.program(T.SOURCE.read_text()).split(' coInit();',1)[0]
    # Replace fixture reservation classifier by the actual composed method.
    code=code.replace('function wmNativeReservedInput(code){return [67,70,78,80,150,151,145,146].includes(code);}','')
    code+=EXTRA+'\n'+T.B.lower('\n'.join(methods[name] for name in names))
    tail=T.TAIL.replace('OpenTravelerCheckpointOverview,coQueue,', '''focusState(){return {zone:cfZone,action:cfAction,stamp:cfStamp};},
 focus(code,value='down'){const e={handled:false,details:{code,value},stopImmediatePropagation(){}};if(!cfHandleInput(e))coHandleInput(e);return e;},
 OpenTravelerCheckpointOverview,coQueue,''')
    code+=tail+TESTS
    return T.B.C.execute(code)
def main():
    composed,changes=C.compose(BASE.read_text(),T.SOURCE.read_text());r=run(composed);print(r.stdout,end='');print(r.stderr,end='');assert not r.returncode
    methods=C.R.methods(composed)
    before='if(up && coHeld[held]===true)';after='if(false)'
    r=run(composed.replace(before,after));assert r.returncode and 'FAIL ' in r.stdout and 'SyntaxError' not in r.stderr
    print('PASS missing metadata keyup retention mutant rejected')
    before='"metadata","metadataSerial","metadataRead","metadataLoad","metadataRevision","metadataIndex",';assert before in composed
    r=run(composed.replace(before,''));assert r.returncode and 'FAIL ' in r.stdout and 'SyntaxError' not in r.stderr
    print('PASS missing metadata controller stamp mutant rejected')
if __name__=='__main__':main()

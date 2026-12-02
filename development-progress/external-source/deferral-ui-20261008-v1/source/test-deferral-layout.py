#!/usr/bin/env python3
"""Actual composed list/details/action layout; fonts and geometry are mocked."""
import argparse,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('deferral_layout',ROOT/'test-deferral-ui.py');U=importlib.util.module_from_spec(s);s.loader.exec_module(U)

s=importlib.util.spec_from_file_location('layout_manual',ROOT/'test-manual-selection-ui.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)

def program(base):
 methods=U.C.R.methods(base)
 source=U.program(U.SOURCE.read_text())
 source=source.replace('const Event={ENTER_FRAME:', 'const InputManager={getInstance:()=>({isGamepad:()=>false})};\n const Event={ENTER_FRAME:')
 source=source.replace(' publishRows();ndInit();',r'''
 let rsEntry=null,wpPanel={},wmTabs,wmSummary,wmKnownButton,wmSelectedButton,wmDetailButtons=[],wpRows=[],wpInfo;
 function hint(){return {visible:true,scaleX:1,label:'native',updateDataFromStage(){},getViewWidth(){return 175;}};}
 function wmEnsureControls(){if(wmTabs)return;wmTabs={mcBackground:{height:80},visible:true};wmSummary=wpMakeRow();wpInfo=wpMakeRow();wpFooter.y=0;wpInfo.y=0;wmKnownButton=hint();wmSelectedButton=hint();wmMemberButton=hint();wmBeginButton=hint();wmUpButton=hint();wmDownButton=hint();wpRows=[wpMakeRow(),wpMakeRow(),wpMakeRow(),wpMakeRow()];wmDetailButtons=[hint(),hint(),hint(),hint()];}
 function wmSummaryText(){return '8 objectives / 6 quests';}function rsLayoutTabs(){}function rsDraw(){}function wmHideShortcut(){}function wmFitDetails(){}function wmDetailsAvailable(){return true;}function wmCanAdd(){return true;}
'''+M.lowered(methods['wmDraw'])+r'''
 publishRows();ndInit();''')
 source=source.replace('dfState:()=>(', 'wmDraw,drawState:()=>({actions:wmActions,footer:wpFooter,details:wmDetailButtons}),dfState:()=>(')
 return source+U.D.C.FIXTURES+U.D.C.M.FIXTURE+r'''
function opened(){const a=ready();addOne(a);addOne(a,'b',5,[stop('a'),stop('b')]);return {a,d:destinationDriver(a,true)};}
function tick(d,n=8){for(let i=0;i<n;i++)d.pump();}
for(const details of [false,true])for(const condition of ['none','manual']){
 const {d}=opened();if(condition==='manual')d.rules([{questId:'quest:q',objectiveId:'journal:a',condition:'manual',level:10,regionId:'',visitSerial:0}]);
 d.dfRequestRead();tick(d);if(details)d.details();d.wmDraw();const state=d.drawState(),controls=d.dfState().controls;
 assert.equal(controls.refresh.visible,true);assert.equal(controls.restore.visible,condition==='manual');assert.equal(controls.manual.visible,condition==='none');
 assert.equal(state.actions.visible,true);assert.equal(state.actions.y,state.footer.y+state.footer.mcBackground.height+6);
 const buttons=[...Object.values(controls),d.controls().next,d.controls().follow].filter(x=>x.visible);
 for(const b of buttons){assert.ok(b.x>=16&&b.x+b.ndActionWidth<=404,'action horizontally inside its native row');assert.ok(b.y>=0&&b.y+b.mcBackground.height<=state.actions.mcBackground.height,'action inside final wrapping height');}
 if(details)assert.ok(state.details.every(x=>!x.visible),'all row-only glyphs hidden in Details');
 console.log('PASS composed action wrapping/footer/details glyphs details='+details+' deferred='+condition);
}
'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--mutations',action='store_true');a=p.parse_args();base=a.candidate.read_text();r=U.D.C.execute(program(base));print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  bad=base.replace('ndFollowButton,dfManualButton,dfLevelButton,dfRestoreButton,dfRefreshButton]','ndFollowButton]')
  r=U.D.C.execute(program(bad));assert r.returncode and ('final wrapping height' in r.stderr or 'action horizontally inside' in r.stderr);print('PASS mutation detects visible deferred controls omitted from layout')
if __name__=='__main__':main()

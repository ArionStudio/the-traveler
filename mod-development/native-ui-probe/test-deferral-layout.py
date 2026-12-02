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
 # Exercise the candidate's Details layout too. Other panes remain inactive.
 source=source.replace(U.D.lower(U.C.R.methods(U.C.compose(U.BASE.read_text(),U.SOURCE.read_text())[0])['ndDrawDetails']),U.D.lower(methods['ndDrawDetails']))
 source=source.replace('const Event={ENTER_FRAME:', 'const InputManager={getInstance:()=>({isGamepad:()=>false})};\n const Event={ENTER_FRAME:')
 source=source.replace(' publishRows();ndInit();',r'''
 let rsEntry=null,coEntry=null,rcRefreshButton={visible:false,ndPlainAction:true},rcExpandButton={visible:false,ndPlainAction:true},wpPanel={},wmTabs,wmSummary,wmKnownButton,wmSelectedButton,wmDetailButtons=[],wpRows=[],wpInfo;
 function coEnsure(){}function coDraw(){}
 let piButton=null,piPreview=null,qaButton=null,scButton=null,scView=null,scSerial=0,scEnabled=false,cpView=null,cpEntry=null,cpButtons=[],cpPending=null,cpRead=1,coActive=false;
 function piOffer(){return {target:0};}function piCurrent(){return true;}function piCancel(){}function piClick(){}function qaIndex(){return -1;}function qaClick(){}function scAvailable(){return scEnabled;}function scClick(){}function scReset(){scView=null;}function cpCurrent(){return true;}function cpOptions(){return [];}function cpLabel(b,k){ndSetAction(b,k);}function cpClose(){cpView=null;}function cpClick(){}
 function hint(){return {visible:true,scaleX:1,label:'native',updateDataFromStage(){},getViewWidth(){return 175;}};}
 function wmEnsureControls(){if(wmTabs)return;wmTabs={mcBackground:{height:80},visible:true};wmSummary=wpMakeRow();wpInfo=wpMakeRow();wpFooter.y=0;wpInfo.y=0;wmKnownButton=hint();wmSelectedButton=hint();wmMemberButton=hint();wmBeginButton=hint();wmUpButton=hint();wmDownButton=hint();wpRows=[wpMakeRow(),wpMakeRow(),wpMakeRow(),wpMakeRow()];wmDetailButtons=[hint(),hint(),hint(),hint()];}
 function wmSummaryText(){return '8 objectives / 6 quests';}function rsLayoutTabs(){}function rsDraw(){}function wmHideShortcut(){}function wmFitDetails(){}function wmDetailsAvailable(){return true;}function wmCanAdd(){return true;}
'''+ '\n'.join(M.lowered(methods[n]) for n in ['wmDraw','piDraw','qaDraw','scDraw','cpDraw','cpLayout'])+r'''
 publishRows();ndInit();''')
 source=source.replace('dfState:()=>(', 'wmDraw,pane(mode){piPreview=mode==="insertion"?{target:0,maxTarget:2}:null;scEnabled=mode==="citation";scView=scEnabled?{}:null;cpView=mode==="choice"?{}:null;wpDetails=mode==="citation";wmDraw();piDraw();if(mode!=="pi")qaDraw();if(mode!=="qa"&&mode!=="pi"){scDraw();cpDraw();}},drawState:()=>({actions:wmActions,footer:wpFooter,details:wmDetailButtons,other:[wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,piButton,qaButton,scButton,cpEntry,...cpButtons]}),dfState:()=>(')
 return source+U.D.C.FIXTURES+U.D.C.M.FIXTURE+r'''
function opened(){const a=ready();addOne(a);addOne(a,'b',5,[stop('a'),stop('b')]);return {a,d:destinationDriver(a,true)};}
function tick(d,n=8){for(let i=0;i<n;i++)d.pump();}
for(const details of [false,true])for(const condition of ['none','manual','region']){
 const {d}=opened();if(condition==='manual')d.rules([{questId:'quest:q',objectiveId:'journal:a',condition:'manual',level:10,regionId:'',visitSerial:0}]);
 d.dfRequestRead();tick(d);if(condition==='region'){d.holdDeferrals();d.syncNativeRevision(1);d.dfRequestRead();tick(d);d.readDeferrals({regionProducerVerified:true,deferralRevision:1,visitHistory:[{regionId:'AN_Velen',visitSerial:1}]});}if(details)d.details();d.wmDraw();const state=d.drawState(),controls=d.dfState().controls;
 assert.equal(controls.refresh.visible,true);assert.equal(controls.restore.visible,condition==='manual');assert.equal(controls.manual.visible,condition!=='manual');assert.equal(controls.region.visible,condition==='region');
 assert.equal(state.actions.visible,true);assert.equal(state.actions.y,state.footer.y+state.footer.mcBackground.height+6);
 const buttons=[...Object.values(controls),d.controls().next,d.controls().follow,...state.other].filter(x=>x&&x.visible&&x.ndPlainAction===true);
 for(const b of buttons){assert.ok(b.x>=16&&b.x+b.ndActionWidth<=404,'action horizontally inside its native row');assert.ok(b.y>=0&&b.y+b.mcBackground.height<=state.actions.mcBackground.height,'action inside final wrapping height');}
 if(details)assert.ok(state.details.every(x=>!x.visible),'all row-only glyphs hidden in Details');
 console.log('PASS composed action wrapping/footer/details glyphs details='+details+' deferred='+condition);
}
for(const pane of ['ordinary','qa','pi','citation','choice','insertion']){
 const {d}=opened();d.holdDeferrals();d.syncNativeRevision(1);d.dfRequestRead();tick(d);d.readDeferrals({regionProducerVerified:true,deferralRevision:1,visitHistory:[{regionId:'AN_Velen',visitSerial:1}]});d.wmDraw();assert.equal(d.dfState().controls.region.visible,true);d.pane(pane);
 const state=d.drawState(),controls=d.dfState().controls;
 assert.equal(controls.region.visible,['ordinary','qa','pi'].includes(pane),'exclusive pane must hide every deferral action');
 const buttons=[...Object.values(controls),d.controls().next,d.controls().follow,...state.other].filter(x=>x&&x.visible);
 for(let i=0;i<buttons.length;i++)for(let j=i+1;j<buttons.length;j++){const box=x=>({x:x.x,y:x.ndPlainAction===true?x.y:x.y-18,width:x.ndPlainAction===true?x.ndActionWidth:x.getViewWidth()*x.scaleX,height:x.ndPlainAction===true?x.mcBackground.height:36});const a=box(buttons[i]),b=box(buttons[j]);assert.ok(a.y+a.height<=b.y||b.y+b.height<=a.y||a.x+a.width<=b.x||b.x+b.width<=a.x,'visible action rectangles overlap');}
 console.log('PASS region action stays in shared layout and hides in exclusive pane='+pane);
}
'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--mutations',action='store_true');a=p.parse_args();base=a.candidate.read_text();r=U.D.C.execute(program(base));print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  bad=base.replace('ndFollowButton,dfManualButton,dfLevelButton,dfRegionButton,dfRestoreButton,dfRefreshButton,rcRefreshButton,rcExpandButton]','ndFollowButton]')
  assert bad!=base
  r=U.D.C.execute(program(bad));assert r.returncode and ('final wrapping height' in r.stderr or 'action horizontally inside' in r.stderr);print('PASS mutation detects visible deferred controls omitted from layout')
  for name in ['qaDraw','scDraw','piDraw','cpDraw']:
   method=U.C.R.methods(base)[name];changed=method.replace('dfLevelButton,dfRegionButton,','dfLevelButton,').replace('dfLevelButton.visible=dfRegionButton.visible=','dfLevelButton.visible=');assert changed!=method
   r=U.D.C.execute(program(base.replace(method,changed)));assert r.returncode and 'SyntaxError' not in r.stderr,name;print('PASS mutation detects omitted region action in '+name)
if __name__=='__main__':main()

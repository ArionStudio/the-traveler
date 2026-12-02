#!/usr/bin/env python3
"""Actual composed cfDraw with native offset-art bounds; no Flash render claim."""
import argparse, importlib.util, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
F=load('geometry_focus',Path('/tmp/witcher-audit/planner-controller-focus-v1/test_focus.py'))
R=load('geometry_repair',ROOT/'repair-controller-focus.py')
EXTRA=r'''
check('measured native artwork bounds align every action in panel space after resize',()=>{
 for(const key of ['known','selected','next','settingsApply','settingsBack'])for(const fraction of [0,.5,1]){
  const d=setup();if(key.startsWith('settings'))d.rsActive=true;
  const action=d.cfActions().find(x=>x.key===key);assert.ok(action);
  const target={x:1430,y:245,width:156,height:43};action.button.getBounds=parent=>{assert.equal(parent,d.wpPanel);return {...target}};
  d.cfFrame=widget('native frame');const frame=d.cfFrame,art=frame.mcSelection;
  art.getBounds=parent=>{assert.equal(parent,d.wpPanel);return {x:frame.x+art.x-art.width*fraction,y:frame.y+art.y-art.height*fraction,width:art.width,height:art.height}};
  d.cfZone='actions';d.cfAction=key;d.cfStamp=d.cfCapture();d.cfDraw();
  let actual=art.getBounds(d.wpPanel);assert.deepEqual(actual,{x:target.x-4,y:target.y-4,width:target.width+8,height:target.height+8});
  target.x=-200;target.y=760;target.width=245;target.height=70;d.cfDraw();
  actual=art.getBounds(d.wpPanel);assert.deepEqual(actual,{x:target.x-4,y:target.y-4,width:target.width+8,height:target.height+8});
 }
});
'''
def run(source):
 code=F.program(source)
 code=code.replace('rsActive:false,rsSerial:0,','dfSerial:0,dfSnapshot:null,dfManualButton:null,dfLevelButton:null,dfRegionButton:null,dfRestoreButton:null,dfRefreshButton:null,rsActive:false,rsSerial:0,')
 code=code.replace('mcSelection:{visible:true}', 'mcSelection:{visible:true,getBounds(){return {x:0,y:0,width:120,height:30}}}')
 marker='console.log(JSON.stringify({checks:passed,nativeRuntime:false}));'
 assert marker in code
 return subprocess.run(['node','-e',code.replace(marker,EXTRA+'\n'+marker)],capture_output=True,text=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);a=p.parse_args();old=a.baseline.read_text();new=R.repair(old)
 prior=run(old);assert prior.returncode and 'AssertionError' in prior.stderr,prior.stdout+prior.stderr
 fixed=run(new);assert not fixed.returncode,fixed.stdout+fixed.stderr
 mutant=new.replace('cfFrame.x+=box.x-4-frameBox.x;cfFrame.y+=box.y-4-frameBox.y;','cfFrame.x=box.x;cfFrame.y=box.y;')
 killed=run(mutant);assert killed.returncode and 'AssertionError' in killed.stderr
 print(fixed.stdout,end='');print('Original offset-art defect and omitted-compensation mutant rejected')
if __name__=='__main__':main()

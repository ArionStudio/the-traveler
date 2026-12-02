#!/usr/bin/env python3
from pathlib import Path
import argparse,importlib.util,json,hashlib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=load('copy_branch_composer',HERE.parent/'branch-working-plans-v1/compose-branch-plans.py');R=B.R
def once(text,old,new):
 if text.count(old)!=1:raise ValueError('Exact single seam required '+old[:80])
 return text.replace(old,new)
def preset_methods():
 p=R.methods((ROOT/'source/PlannerSettingsPresets.as.inc').read_text())
 return {'psHome':once(p['psHome'],'psNode("copy_unavailable",psText("copy_unavailable"))','psNode("copy_runs",rcText("title"),"copy_runs")'), 'psSelect':once(p['psSelect'],'if(data.read!=psRead || data.head!=psHead || psRead<=0)return true;','if(data.read!=psRead || data.head!=psHead || psRead<=0)return true;\n            if(data.action=="copy_runs"){rcPresetOpen(data);return true;}')}
def fragment():
 s=B.fragment()
 s=once(s,'private var lbSerial:int=0;', 'private var lbSerial:int=0;\n'+ '\n'.join((HERE/'PlannerRunCopy.as.inc').read_text().splitlines()[:2]))
 s=once(s,'lbLoaded=null;lbPlans=[];', 'rcRead=0;rcSnapshot=null;lbLoaded=null;lbPlans=[];')
 s=once(s,'dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.library",[lbReceive]));', 'dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.run.copy",[rcReceive]));\n            dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.library",[lbReceive]));')
 s=once(s,'if(request.kind=="read")dispatchEvent', 'if(request.kind.indexOf("run_copy_")==0)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRunCopy",[request.token,request.read,request.head,request.load,request.revision,request.kind.substr(9),request.source==null?"":request.source.runId,request.copyHead,request.kind!="run_copy_read"]));\n            else if(request.kind=="read")dispatchEvent')
 s=once(s,'else if(data.libraryAction=="branch_prompt"', 'else if(data.libraryAction=="run_copy"){rcSelect(data);}\n            else if(data.libraryAction=="branch_prompt"')
 s=s.replace('lbPlanControls(rows);setListData', 'lbPlanControls(rows);rcControls(rows);setListData').replace('lbPlanControls(result);setListData', 'lbPlanControls(result);rcControls(result);setListData')
 return s+'\n'+'\n'.join((HERE/'PlannerRunCopy.as.inc').read_text().splitlines()[2:])
def compose(base):
 old=R.methods(B.fragment());new=R.methods(fragment());old.update({k:R.methods((ROOT/'source/PlannerSettingsPresets.as.inc').read_text())[k]for k in preset_methods()});new.update(preset_methods());methods=R.methods(base);out=base;changed=[]
 for name,body in old.items():
  if new[name]!=body:
   if methods.get(name)!=body:raise ValueError('Frozen branch-plan seam required '+name)
   out=once(out,body,new[name]);changed.append(name)
 for name,body in methods.items():
  if name not in changed and R.methods(out)[name]!=body:raise ValueError('Unrelated body changed '+name)
 out=once(out,'private var lbSerial:int=0;', 'private var lbSerial:int=0;\n'+ '\n'.join((HERE/'PlannerRunCopy.as.inc').read_text().splitlines()[:2]))
 out=once(out,'private function lbInit()', '\n'.join(v for k,v in new.items()if k not in methods)+'\n        private function lbInit()')
 return out,changed
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if a.out.exists()or not a.out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private output required')
 text,changed=compose(a.base.read_text());a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(text);print(json.dumps({'sha256':hashlib.sha256(a.out.read_bytes()).hexdigest(),'changedMethods':changed}))

#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,importlib.util,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('branch_once',HERE/'generate-integration.py');V=load('branch_v2_ui',HERE.parent/'run-branch-library-v2/compose-library-v2.py');R=load('branch_route_methods',ROOT/'compose-route-candidates.py')
def fragment():
 s=V.fragment((ROOT/'source/PlannerCheckpointLibrary.as.inc').read_text())
 s=G.G.once(s,'private var lbSerial:int=0;', 'private var lbLoaded:Object=null;\n        private var lbPlans:Array=[];\n        private var lbPlansAvailable:Boolean=false;\n        private var lbPlanHead:String="";\n        private var lbScopeLoad:int=0;\n        private var lbScopeUser:Boolean=false;\n        private var lbSerial:int=0;')
 s=G.G.once(s,'lbRunFilter="";lbBranchFilter="";lbActive=false;', 'lbLoaded=null;lbPlans=[];lbPlansAvailable=false;lbPlanHead="";lbScopeLoad=0;lbScopeUser=false;lbRunFilter="";lbBranchFilter="";lbActive=false;')
 s=G.G.once(s,'else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryApplyIdentity",', 'else if(request.kind=="attach_loaded")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerAttachLoadedBranch",[request.token,request.read,request.head,request.load,request.revision,request.runId,request.branchId,true]));\n            else if(request.kind=="copy_plan" || request.kind=="apply_plan")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerBranchPlan",[request.token,request.read,request.head,request.planHead,request.load,request.revision,request.runId,request.branchId,request.kind,true]));\n            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryApplyIdentity",')
 s=G.G.once(s,'if(schema!==2 ||','if(schema!==3 ||')
 s=G.G.once(s,'var rows:Array=[];var lost:Array=[];','var metadata:Object=lbPlanMetadata(data,revision);if(metadata==null)return;\n            var rows:Array=[];var lost:Array=[];')
 s=G.G.once(s,'lbRows=rows;lbDetached=lost;','lbRows=rows;lbDetached=lost;lbLoaded=metadata.loaded;lbPlans=metadata.rows;lbPlansAvailable=metadata.available;lbPlanHead=metadata.head;\n            if(lbLoaded!=null){if(lbScopeLoad!=lbLoaded.load){lbScopeLoad=lbLoaded.load;lbScopeUser=false;}if(!lbScopeUser){lbRunFilter=lbLoaded.matched?lbLoaded.runId:"";lbBranchFilter=lbLoaded.matched?lbLoaded.branchId:"";}}')
 s=G.G.once(s,'lbDiagnostic("accepted",request.token,request.kind,0);','if(request.kind=="attach_loaded")lbScopeUser=false;\n                lbDiagnostic("accepted",request.token,request.kind,0);')
 s=G.G.once(s,'lbRunFilter=runId;lbBranchFilter=branchId;lbHome();','lbScopeUser=true;lbRunFilter=runId;lbBranchFilter=branchId;lbHome();')
 # Two bounded home views both expose the same explicit loaded-plan actions.
 s=G.G.once(s,'setListData(new DataProvider(rows));\n        }\n        private function lbShowFilter', 'lbPlanControls(rows);setListData(new DataProvider(rows));\n        }\n        private function lbShowFilter')
 s=G.G.once(s,'setListData(new DataProvider(result));\n        }\n        private function lbNativeLoadEntry', 'lbPlanControls(result);setListData(new DataProvider(result));\n        }\n        private function lbNativeLoadEntry')
 s=G.G.once(s,'else if(data.libraryAction=="group_mode")', 'else if(data.libraryAction=="branch_prompt" || data.libraryAction=="branch_confirm")\n            {lbPlanSelect(data);}\n            else if(data.libraryAction=="group_mode")')
 # All final view getters run before the pure pending/serial fence.
 read=R.methods(s)['lbReceive'];newread=read.replace('var request:Object=lbPending;', 'var request:Object=lbPending;var finalTop:Object;')
 newread=newread.replace('if(lbPending!==request || !lbActive || request.view!==lbTop())return;', 'finalTop=lbTop();if(lbPending!==request || !lbActive || request.view!==finalTop)return;')
 newread=newread.replace('if(!lbGroupRowsConsistent(rows.concat(lost),revision)', 'finalTop=lbTop();\n            if(!lbGroupRowsConsistent(rows.concat(lost),revision)').replace('request.view!==lbTop())return;', 'request.view!==finalTop)return;')
 s=G.G.once(s,read,newread)
 show=R.methods(s)['lbShowFilter'];newshow=show.replace('if(!lbActive || lbPending!=null || lbSerial!=serial || lbRead!=read || lbHead!==head || lbTop()!==lbEntry)return;', 'var finalTop:Object=lbTop();if(!lbActive || lbPending!=null || lbSerial!=serial || lbRead!=read || lbHead!==head || finalTop!==lbEntry)return;')
 s=G.G.once(s,show,newshow)
 return s+'\n'+(HERE/'PlannerBranchPlans.as.inc').read_text()
def compose(base):
 old=R.methods(V.fragment((ROOT/'source/PlannerCheckpointLibrary.as.inc').read_text()));new=R.methods(fragment());methods=R.methods(base);out=base;changed=[]
 for name,body in old.items():
  if new.get(name)!=body:
   if methods.get(name)!=body:raise ValueError('Exact Library v2 seam required: '+name)
   out=G.G.once(out,body,new[name]);changed.append(name)
 fields=fragment().split('private var lbSerial:')[0].split('private var lbLoaded:')[1]
 out=G.G.once(out,'private var lbSerial:', 'private var lbLoaded:'+fields+'private var lbSerial:')
 added='\n'.join(body for name,body in new.items()if name not in methods)
 out=G.G.once(out,'private function lbInit()',added+'\n        private function lbInit()')
 final=R.methods(out)
 for name,body in methods.items():
  if name not in changed and final[name]!=body:raise ValueError('Unrelated menu method changed '+name)
 return out,changed
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if a.out.exists()or not a.out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private output required')
 text,changed=compose(a.base.read_text());a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(text);print(json.dumps(dict(sha256=hashlib.sha256(a.out.read_bytes()).hexdigest(),changedMethods=changed),indent=2))

#!/usr/bin/env python3
"""Private Library v2 fragment/composition, preserving native text input seams."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('identity_native_generator',HERE/'generate-library-v2.py');G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)

def fragment(source):
 out=G.once(source,'private var lbSerial:int=0;', 'private var lbRunFilter:String="";\n        private var lbBranchFilter:String="";\n        private var lbSerial:int=0;')
 out=G.once(out,'if(aliases.hasOwnProperty(key))', 'if(["rename_group","create_run","create_branch","move_group","all_saves","legacy_group","group_action"].indexOf(key)>=0)return CommonUtils.getLocalization("the_traveler_groups_"+key);\n            if(aliases.hasOwnProperty(key))')
 out=G.once(out,'lbActive=false;lbPending=null;', 'lbRunFilter="";lbBranchFilter="";lbActive=false;lbPending=null;')
 out=G.once(out,'"OnPlannerLibraryApply",[request.token,', '"OnPlannerLibraryApplyIdentity",[request.token,')
 out=G.once(out,'request.draft.unassignConfirmed,request.draft.replaceConfirmed]', 'request.draft.unassignConfirmed,request.draft.replaceConfirmed,request.draft.groupAction]')
 out=G.once(out,'note:row.note,unassignConfirmed:', 'note:row.note,runId:row.runId,branchId:row.branchId,groupIdentityAssigned:row.groupIdentityAssigned,groupAction:row.groupAction==null?"preserve":row.groupAction,originalRunId:row.originalRunId==null?row.runId:row.originalRunId,originalBranchId:row.originalBranchId==null?row.branchId:row.originalBranchId,unassignConfirmed:')
 out=G.once(out,'row.title,row.note];', 'row.title,row.note,row.runName==""?"":row.runId,row.runName==""?"":row.branchId];')
 out=G.once(out,'var filename:Object=source.filename;', 'var runId:Object=source.runId;var branchId:Object=source.branchId;\n            if(!lbGroupId(runId,"planner-run:") || !lbGroupId(branchId,"planner-branch:") || (runId=="")!=(branchId==""))return null;\n            var filename:Object=source.filename;')
 out=G.once(out,'if(detached)return {filename:filename,runName:run,branchName:branch,title:title,note:note};', 'if(runId!="" && run=="")return null;\n            if(detached)return {filename:filename,runName:run,branchName:branch,title:title,note:note,runId:runId,branchId:branchId};')
 out=G.once(out,'var ordinal:Object=source.index;', 'var identityAssigned:Object=source.groupIdentityAssigned;if(typeof identityAssigned!="boolean" || identityAssigned!==(runId!=""))return null;\n            var ordinal:Object=source.index;')
 out=G.once(out,'note:note,unassignConfirmed:false', 'note:note,runId:runId,branchId:branchId,groupIdentityAssigned:identityAssigned,unassignConfirmed:false')
 out=G.once(out,'if(schema!==1 ||', 'if(schema!==2 || data.ancestryVerified!==false ||')
 out=G.once(out,'if(supplied.length!=length || detached.length!=lostLength ||', 'if(!lbGroupRowsConsistent(rows.concat(lost),revision) || supplied.length!=length || detached.length!=lostLength ||')
 out=G.once(out,'lbRows=rows;lbDetached=lost;', 'lbRows=rows;lbDetached=lost;\n            if(!lbFilterExists(lbRunFilter,lbBranchFilter)){lbRunFilter="";lbBranchFilter="";}')
 # Exact run and branch identities own filtered views. Filter changes never write.
 out=G.once(out,'var result:Array=[];var groups:Array=[];var unassigned:Array=[];', 'if(lbRunFilter!=""){lbFiltered();return;}\n            var result:Array=[];var groups:Array=[];var unassigned:Array=[];')
 out=G.once(out,'if(groups[j].runName===row.runName)', 'if((row.runId!="" && groups[j].runId===row.runId) || (row.runId=="" && groups[j].runId=="" && groups[j].runName===row.runName))')
 out=G.once(out,'run.runName=row.runName;', 'run.runName=row.runName;run.runId=row.runId;run.libraryFilterRun=row.runId;')
 out=G.once(out,'if(run.subElements[j].branchName===row.branchName)', 'if((row.branchId!="" && run.subElements[j].branchId===row.branchId) || (row.branchId=="" && run.subElements[j].branchId=="" && run.subElements[j].branchName===row.branchName))')
 out=G.once(out,'branch.branchName=row.branchName;', 'branch.branchName=row.branchName;branch.branchId=row.branchId;branch.libraryFilterRun=row.runId;branch.libraryFilterBranch=row.branchId;')
 # A run filter lists branch selector nodes then saves; a branch filters exact pair.
 out=G.once(out,'var apply:Object=lbNode("apply",lbText("apply"));', 'var action:Object=lbNode("group.mode",lbText("group_action")+": "+lbText(lbDraft.groupAction=="preserve"?"rename_group":lbDraft.groupAction=="move"?"move_group":lbDraft.groupAction));action.inert=true;result.push(action);\n            var rename:Object=lbNode("group.rename",lbText("rename_group"));rename.libraryAction="group_mode";rename.groupMode="preserve";result.push(rename);\n            var create:Object=lbNode("group.create",lbText("create_run"));create.libraryAction="group_mode";create.groupMode="create_run";result.push(create);\n            if(lbDraft.originalRunId!=""){var alternate:Object=lbNode("group.branch",lbText("create_branch"));alternate.libraryAction="group_mode";alternate.groupMode="create_branch";result.push(alternate);}\n            var move:Object=lbNode("group.move",lbText("move_group"),lbGroupTargets());result.push(move);\n            var apply:Object=lbNode("apply",lbText("apply"));')
 out=G.once(out,'else if(data.libraryRow!=null)', 'else if(data.libraryAction=="group_mode")\n            {lbGroupDraftAction(data);}\n            else if(data.libraryAction=="move_group")\n            {lbGroupDraftAction(data);}\n            else if(data.libraryAction=="all_saves")\n            {lbShowFilter("","");}\n            else if(data.libraryFilterRun!=null && data.libraryFilterRun!="")\n            {var filterRun:Object=data.libraryFilterRun;var filterBranch:Object=data.libraryFilterBranch;if(filterBranch==null)filterBranch="";if(lbGroupId(filterRun,"planner-run:") && lbGroupId(filterBranch,"planner-branch:"))lbShowFilter(filterRun,filterBranch);}\n            else if(data.libraryRow!=null)')
 return out+'\n'+(HERE/'PlannerLibraryGroups.as.inc').read_text()

def compose(base,source):
 spec=importlib.util.spec_from_file_location('library_identity_base_composer',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
 methods=R.methods(base);out=base;changed=[];new=R.methods(fragment(source));original=R.methods(source)
 for name,body in methods.items():
  if name in new and name.startswith('lb') and new[name]!=original.get(name):
   if body!=original.get(name):raise ValueError('Current Library method differs from source seam '+name)
   out=G.once(out,body,new[name]);changed.append(name)
 for field in ['private var lbRunFilter:String="";','private var lbBranchFilter:String="";']:
  out=G.once(out,'private var lbSerial:',field+'\n        private var lbSerial:')
 additions='\n'.join(body for name,body in new.items()if name not in methods)
 out=G.once(out,'private function lbInit()',additions+'\n        private function lbInit()')
 after=R.methods(out)
 for name,body in methods.items():
  if name not in changed and after[name]!=body:raise ValueError('Unrelated method changed '+name)
 return out,changed

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if a.out.exists()or not a.out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private /tmp output required')
 out,changed=compose(a.base.read_text(),(ROOT/'source/PlannerCheckpointLibrary.as.inc').read_text());a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(out)
 print(json.dumps(dict(output=str(a.out),sha256=hashlib.sha256(a.out.read_bytes()).hexdigest(),changedMethods=changed,nativeRuntimeVerified=False),indent=2))
if __name__=='__main__':main()

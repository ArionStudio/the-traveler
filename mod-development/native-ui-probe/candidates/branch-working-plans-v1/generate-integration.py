#!/usr/bin/env python3
"""Generate new private replacements. Source trees and prior packages stay intact."""
from pathlib import Path
import argparse,hashlib,json,importlib.util
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
s=importlib.util.spec_from_file_location('branch_v2_generator',HERE.parent/'run-branch-library-v2/generate-library-v2.py');G=importlib.util.module_from_spec(s);s.loader.exec_module(G)

def checkpoint(source):
 out=G.once(source,'    travelerPlannerCheckpointRunKey = "";', '    TravelerPlannerGroupReset();\n    travelerPlannerCheckpointRunKey = "";')
 return G.once(out,'function TravelerPlannerCheckpointValidate() : string\n{','function TravelerPlannerCheckpointValidate() : string\n{\n    var groupReason : string;\n    groupReason = TravelerPlannerGroupValidate(); if (groupReason != "") return groupReason;')
def overview(source):
 return G.once(source,'    travelerPlannerCheckpointRunKey = runName; travelerPlannerCheckpointBranchKey = branchName;', '    if (runName == "") TravelerPlannerGroupReset();\n    travelerPlannerCheckpointRunKey = runName; travelerPlannerCheckpointBranchKey = branchName;')
def library(source):
 out=G.once(source,'    var rows, detached : CScriptedFlashArray;', '    var rows, detached, planRows : CScriptedFlashArray;\n    var loaded : TravelerPlannerLoadedBranch;\n    var plans : TravelerPlannerBranchPlans;\n    var plan : TravelerPlannerBranchPlan;\n    var planHead : string;')
 out=G.once(out,'    storage = GetMenuFlashValueStorage(); if (!storage) return;', '    loaded = game.TravelerPlannerLoadedBranchRead(snapshot);\n    plans = TravelerBranchPlansRead(requestId, game, config);\n    storage = GetMenuFlashValueStorage(); if (!storage) return;')
 out=G.once(out,'    envelope.SetMemberFlashInt("schemaVersion", 2);','    envelope.SetMemberFlashInt("schemaVersion", 3);')
 seam='    envelope.SetMemberFlashArray("rows", rows); envelope.SetMemberFlashArray("detached", detached);'
 added='''
    envelope.SetMemberFlashBool("loadedGroupAvailable", loaded.success);
    if (loaded.success)
    {
        envelope.SetMemberFlashInt("loadedLoadSerial", loaded.loadSerial); envelope.SetMemberFlashInt("loadedCheckpointRevision", loaded.checkpointRevision);
        envelope.SetMemberFlashBool("loadedGroupAssigned", loaded.assigned); envelope.SetMemberFlashBool("loadedGroupRegistryMatched", loaded.registryMatched);
        envelope.SetMemberFlashString("loadedRunId", loaded.runId); envelope.SetMemberFlashString("loadedBranchId", loaded.branchId);
    }
    envelope.SetMemberFlashBool("planRegistryAvailable", plans.success);
    envelope.SetMemberFlashString("planHead", plans.head);
    envelope.SetMemberFlashBool("completeGoalPlanCoverage", false);
    planRows = storage.CreateTempFlashArray();
    if (plans.success)
    {
        for (i = 0; i < plans.plans.Size(); i += 1)
        {
            plan = plans.plans[i]; row = storage.CreateTempFlashObject();
            row.SetMemberFlashString("runId", plan.runId); row.SetMemberFlashString("branchId", plan.branchId);
            row.SetMemberFlashString("sourceBranchId", plan.sourceBranchId);
            row.SetMemberFlashInt("sourceLoadSerial", plan.sourceLoadSerial); row.SetMemberFlashInt("sourceCheckpointRevision", plan.sourceCheckpointRevision);
            row.SetMemberFlashInt("stopCount", plan.stops.Size()); row.SetMemberFlashInt("deferralCount", plan.deferrals.Size());
            row.SetMemberFlashBool("targetWitnessMatched", TravelerBranchWitnessMatches(snapshot, plan.runId, plan.branchId, plan.targetWitness));
            planRows.PushBackFlashObject(row);
        }
    }
    envelope.SetMemberFlashArray("branchPlans", planRows);
'''
 out=G.once(out,seam,seam+added)
 final='    if (!TravelerLibraryCurrent(requestId, game, config)) return;\n    if (kind == "read" && snapshot.success && reason == "")'
 new='''    if (!TravelerLibraryCurrent(requestId, game, config)) return;
    if (loaded.success && !game.TravelerPlannerLoadedBranchNativeCurrent(loaded)) return;
    if (plans.success)
    {
        planHead = config.GetRawConfigValueByStr("the_traveler_branch_plans", "head");
        if (planHead != plans.head) return;
    }
    if ((loaded.success && !game.TravelerPlannerLoadedBranchNativeCurrent(loaded)) || !TravelerLibraryCurrent(requestId, game, config)) return;
    if (!TravelerLibraryIntent(requestId, game) || (loaded.success && !game.TravelerPlannerLoadedBranchCurrent(loaded))) return;
    if (kind == "read" && snapshot.success && reason == "")'''
 out=G.once(out,final,new)
 out=G.once(out,'{ travelerLibraryReadSnapshot = snapshot; travelerLibraryReadRequest = requestId;', '{ travelerLibraryLoadedRead = loaded; travelerLibraryPlansReadHead = plans.head; travelerLibraryReadSnapshot = snapshot; travelerLibraryReadRequest = requestId;')
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if a.out.exists()or not a.out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private /tmp output required')
 a.out.mkdir(parents=True);manifest={}
 for name,fn in [('planner_checkpoint_state.ws',checkpoint),('planner_checkpoint_overview.ws',overview),('planner_checkpoint_library.ws',library)]:
  source=a.baseline/name;text=fn(source.read_text());out=a.out/name;out.write_text(text);manifest[name]={'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'SHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'replacementOnce':True}
 for name in ['planner_loaded_branch.ws','planner_branch_plans.ws']:
  out=a.out/name;out.write_bytes((HERE/name).read_bytes());manifest[name]={'SHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'new':True}
 (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()

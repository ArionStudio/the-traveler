#!/usr/bin/env python3
"""Generate a private replacement for Library v1. Never mutate its baseline."""
from pathlib import Path
import argparse,hashlib,json
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent

def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Native seam must occur exactly once: '+old[:90])
    return text.replace(old,new)
def generate(source):
    out=once(source,'var filename, saveType, slot, displayName, runName, branchName, title, note : string;', 'var filename, saveType, slot, displayName, runName, branchName, title, note : string;\n    var runId, branchId : string;')
    out=once(out,'return (record.saveType ==', 'return TravelerLibraryGroupIdentityValid(record) && (record.saveType ==')
    out=once(out,'+ TravelerLibraryPack(record.note);','+ TravelerLibraryPack(record.note) + TravelerLibraryPack(record.runId) + TravelerLibraryPack(record.branchId);')
    # V1 eight-field records remain readable without migration or invented IDs.
    out=once(out,'|| !TravelerLibraryTake(text, 2048, record.note) || text != "") return false;', '|| !TravelerLibraryTake(text, 2048, record.note)) return false;\n    record.runId = ""; record.branchId = "";\n    if (text != "" && (!TravelerLibraryTake(text, 64, record.runId) || !TravelerLibraryTake(text, 64, record.branchId) || text != "")) return false;')
    out=once(out,'    if (!game.ListSavedGames(result.saves))', '    if (!TravelerLibraryGroupsConsistent(result.records, result.revision)) { result.reason = "invalid_group_registry"; return result; }\n    if (!game.ListSavedGames(result.saves))')
    out=once(out,'envelope.SetMemberFlashInt("schemaVersion", 1);','envelope.SetMemberFlashInt("schemaVersion", 2);')
    out=once(out,'envelope.SetMemberFlashBool("historyAvailable", false);','envelope.SetMemberFlashBool("historyAvailable", false);\n    envelope.SetMemberFlashBool("ancestryVerified", false);')
    old='row.SetMemberFlashString("runName", record.runName); row.SetMemberFlashString("branchName", record.branchName); row.SetMemberFlashString("title", record.title); row.SetMemberFlashString("note", record.note);'
    new=old+'\n                row.SetMemberFlashString("runId", record.runId); row.SetMemberFlashString("branchId", record.branchId);'
    out=once(out,"                "+old,"                "+new)
    out=once(out,'row.SetMemberFlashString("runName", ""); row.SetMemberFlashString("branchName", ""); row.SetMemberFlashString("title", ""); row.SetMemberFlashString("note", "");','row.SetMemberFlashString("runName", ""); row.SetMemberFlashString("branchName", ""); row.SetMemberFlashString("title", ""); row.SetMemberFlashString("note", ""); row.SetMemberFlashString("runId", ""); row.SetMemberFlashString("branchId", "");')
    out=once(out,'            rows.PushBackFlashObject(row);','            row.SetMemberFlashBool("groupIdentityAssigned", index >= 0 && snapshot.records[index].runId != "");\n            rows.PushBackFlashObject(row);')
    old='row.SetMemberFlashString("filename", record.filename); row.SetMemberFlashString("runName", record.runName); row.SetMemberFlashString("branchName", record.branchName); row.SetMemberFlashString("title", record.title); row.SetMemberFlashString("note", record.note);'
    out=once(out,old,old+'\n            row.SetMemberFlashString("runId", record.runId); row.SetMemberFlashString("branchId", record.branchId);')
    out=once(out,'    if (records.Size() > 64) return "registry_full";', '    if (records.Size() > 64) return "registry_full";\n    if (!TravelerLibraryGroupsConsistent(records, snapshot.revision + 1)) return "invalid_group_registry";')
    # Preserve old handler ABI. The private UI invokes the explicit action event.
    begin=out.index('@addMethod(CR4IngameMenu)\nevent OnPlannerLibraryApply(')
    end=out.index('// Separate owned latent text input',begin)
    event=out[begin:end]
    event=once(event,'event OnPlannerLibraryApply(', 'event OnPlannerLibraryApplyIdentity(')
    event=once(event,'replaceConfirmed : bool)', 'replaceConfirmed : bool, groupAction : string)')
    event=once(event,'    var record : TravelerLibraryRecord;', '    var record : TravelerLibraryRecord;\n    var planned : TravelerLibraryGroupPlan;')
    event=once(event,'    if (!travelerLibraryActive', '    if (groupAction != "preserve" && groupAction != "create_run" && groupAction != "create_branch" && groupAction != "move") return false;\n    if (!travelerLibraryActive')
    event=once(event,'        if (found >= 0) records[found] = record; else records.PushBack(record);\n        reason = TravelerLibraryWrite(requestId, game, config, snapshot, records);', '        planned = TravelerLibraryGroupsPlan(snapshot, record, groupAction, found);\n        reason = planned.reason;\n        if (planned.success) reason = TravelerLibraryWrite(requestId, game, config, snapshot, planned.records);')
    adapter="""@addMethod(CR4IngameMenu)
event OnPlannerLibraryApply(requestId : int, readRequestId : int, expectedHead : string, saveIndex : int, payload : string, unassignConfirmed : bool, replaceConfirmed : bool)
{
    return OnPlannerLibraryApplyIdentity(requestId, readRequestId, expectedHead, saveIndex, payload, unassignConfirmed, replaceConfirmed, "preserve");
}
"""
    out=out[:begin]+adapter+event+out[end:]
    return out+'\n'+(HERE/'planner_library_groups.ws').read_text()

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists()or not a.output.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private /tmp output required')
    original=(ROOT/'source/planner_checkpoint_library.ws').read_bytes();candidate=generate(original.decode());a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(candidate)
    print(json.dumps(dict(sourceSHA256=hashlib.sha256(original).hexdigest(),output=str(a.output),sha256=hashlib.sha256(a.output.read_bytes()).hexdigest(),substituteLibraryOnce=True,nativeCompiled=False),indent=2))
if __name__=='__main__':main()

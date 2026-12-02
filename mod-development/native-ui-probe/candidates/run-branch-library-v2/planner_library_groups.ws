// Immutable planner grouping IDs. They identify metadata groups, not native
// save bytes, game ancestry, actual choices or a checkpoint rollback history.
// All writes use the existing Library two-bank transaction and native save CAS.
struct TravelerLibraryGroupPlan
{
    var success : bool;
    var reason : string;
    var records : array<TravelerLibraryRecord>;
}
function TravelerLibraryGroupNumber(identity : string, prefix : string) : int
{
    if (StrLen(identity) <= StrLen(prefix) || StrLen(identity) > 64 || StrMid(identity, 0, StrLen(prefix)) != prefix) return -1;
    return TravelerLibraryUnsigned(StrMid(identity, StrLen(prefix)), 2147483647);
}
function TravelerLibraryGroupIdentityValid(record : TravelerLibraryRecord) : bool
{
    if (record.runId == "" && record.branchId == "") return true;
    return record.runName != "" && record.branchName != "" && TravelerLibraryGroupNumber(record.runId, "planner-run:") > 0 && TravelerLibraryGroupNumber(record.branchId, "planner-branch:") > 0;
}
function TravelerLibraryGroupsConsistent(records : array<TravelerLibraryRecord>, revision : int) : bool
{
    var i, j : int;
    if (records.Size() > 64 || revision < 0) return false;
    for (i = 0; i < records.Size(); i += 1)
    {
        if (!TravelerLibraryRecordValid(records[i])) return false;
        for (j = 0; j < i; j += 1) if (records[i].filename == records[j].filename) return false;
        if (records[i].runId == "") continue;
        if (TravelerLibraryGroupNumber(records[i].runId, "planner-run:") > revision || TravelerLibraryGroupNumber(records[i].branchId, "planner-branch:") > revision) return false;
        for (j = 0; j < i; j += 1)
        {
            if (records[i].runId == records[j].runId && records[i].runName != records[j].runName) return false;
            if (records[i].branchId == records[j].branchId && (records[i].runId != records[j].runId || records[i].branchName != records[j].branchName)) return false;
        }
    }
    return true;
}
function TravelerLibraryGroupsPlan(snapshot : TravelerLibrarySnapshot, record : TravelerLibraryRecord, action : string, found : int) : TravelerLibraryGroupPlan
{
    var result : TravelerLibraryGroupPlan;
    var i, target : int;
    var runId, branchId, oldRunId, oldBranchId : string;
    var row : TravelerLibraryRecord;
    if (!snapshot.success || snapshot.revision >= 2147483647 || !TravelerLibraryGroupsConsistent(snapshot.records, snapshot.revision) || found < -1 || found >= snapshot.records.Size() || !TravelerLibraryRecordValid(record)) { result.reason = "invalid_group_plan"; return result; }
    if (action != "preserve" && action != "create_run" && action != "create_branch" && action != "move") { result.reason = "invalid_group_action"; return result; }
    if (found >= 0 && snapshot.records[found].filename != record.filename) { result.reason = "invalid_group_plan"; return result; }
    // IDs may be accepted only from the observed registry, never supplied new IDs.
    if (record.runId != "")
    {
        target = -1;
        for (i = 0; i < snapshot.records.Size(); i += 1)
            if (snapshot.records[i].runId == record.runId && snapshot.records[i].branchId == record.branchId) target = i;
        if (target < 0) { result.reason = "unknown_group_identity"; return result; }
    }
    if (record.runName == "")
    {
        if (action != "preserve") { result.reason = "group_name_required"; return result; }
        record.runId = ""; record.branchId = "";
    }
    else if (action == "move")
    {
        if (record.runId == "") { result.reason = "target_group_required"; return result; }
        record.runName = snapshot.records[target].runName;
        record.branchName = snapshot.records[target].branchName;
    }
    else if (action == "create_run")
    {
        record.runId = "planner-run:" + IntToString(snapshot.revision + 1);
        record.branchId = "planner-branch:" + IntToString(snapshot.revision + 1);
    }
    else if (action == "create_branch")
    {
        if (record.runId == "") { result.reason = "target_run_required"; return result; }
        record.runName = snapshot.records[target].runName;
        record.branchId = "planner-branch:" + IntToString(snapshot.revision + 1);
    }
    else if (found >= 0 && snapshot.records[found].runId != "" && snapshot.records[found].saveType == record.saveType && snapshot.records[found].slot == record.slot && snapshot.records[found].displayName == record.displayName)
    {
        oldRunId = snapshot.records[found].runId; oldBranchId = snapshot.records[found].branchId;
        if (record.runId != "" && (record.runId != oldRunId || record.branchId != oldBranchId)) { result.reason = "explicit_move_required"; return result; }
        // The existing text editors rename groups. A rename never allocates IDs.
        record.runId = oldRunId; record.branchId = oldBranchId;
    }
    else
    {
        if (record.runId != "") { result.reason = "explicit_move_required"; return result; }
        runId = ""; branchId = "";
        for (i = 0; i < snapshot.records.Size(); i += 1)
        {
            row = snapshot.records[i];
            if (row.runId == "" || row.runName != record.runName) continue;
            if (runId != "" && runId != row.runId) { result.reason = "ambiguous_run_name"; return result; }
            runId = row.runId;
            if (row.branchName == record.branchName)
            {
                if (branchId != "" && branchId != row.branchId) { result.reason = "ambiguous_branch_name"; return result; }
                branchId = row.branchId;
            }
        }
        if (runId == "") runId = "planner-run:" + IntToString(snapshot.revision + 1);
        if (branchId == "") branchId = "planner-branch:" + IntToString(snapshot.revision + 1);
        record.runId = runId; record.branchId = branchId;
    }
    result.records = snapshot.records;
    if (action == "preserve" && oldRunId != "" && record.runName != "")
    {
        // Whole-group rename is atomic with the selected save's title/note.
        for (i = 0; i < result.records.Size(); i += 1)
        {
            if (result.records[i].runId == oldRunId) result.records[i].runName = record.runName;
            if (result.records[i].branchId == oldBranchId) result.records[i].branchName = record.branchName;
        }
    }
    if (found < 0) result.records.PushBack(record); else result.records[found] = record;
    if (!TravelerLibraryGroupsConsistent(result.records, snapshot.revision + 1)) { result.records.Clear(); result.reason = "invalid_group_registry"; return result; }
    result.success = true;
    return result;
}

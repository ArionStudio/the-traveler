// Explicit Library-registry identity of the loaded checkpoint. Not save-byte
// identity, inferred ancestry or automatically detected consequential choices.
struct TravelerPlannerLoadedBranch
{
    var success, assigned, registryMatched : bool;
    var reason, runId, branchId, witness : string;
    var loadSerial, checkpointRevision, registryRevision, selectionEpoch, selectionRevision : int;
    var gui : CR4GuiManager;
    var world : CWorld;
    var journal : CWitcherJournalManager;
}
@addField(CR4Game)
private saved var travelerPlannerGroupSchema : int;
@addField(CR4Game)
private saved var travelerPlannerGroupRunId : string;
@addField(CR4Game)
private saved var travelerPlannerGroupBranchId : string;
@addField(CR4Game)
private saved var travelerPlannerGroupWitness : string;
@addField(CR4Game)
private saved var travelerPlannerGroupRegistryRevision : int;
@addField(CR4IngameMenu)
private var travelerLibraryLoadedRead : TravelerPlannerLoadedBranch;

function TravelerBranchWitness(record : TravelerLibraryRecord) : string
{
    return TravelerLibraryPack(record.runId) + TravelerLibraryPack(record.branchId) + TravelerLibraryPack(record.filename) + TravelerLibraryPack(record.saveType) + TravelerLibraryPack(record.slot) + TravelerLibraryPack(record.displayName);
}
function TravelerBranchRecordCurrent(snapshot : TravelerLibrarySnapshot, index : int) : bool
{
    var i : int;
    if (!snapshot.success || index < 0 || index >= snapshot.records.Size() || snapshot.saves.Size() > 512 || snapshot.displays.Size() != snapshot.saves.Size()) return false;
    for (i = 0; i < snapshot.saves.Size(); i += 1)
        if (TravelerLibraryMatches(snapshot.records[index], snapshot.saves[i], snapshot.displays[i])) return true;
    return false;
}
function TravelerBranchTarget(snapshot : TravelerLibrarySnapshot, runId : string, branchId : string) : int
{
    var i : int;
    if (!snapshot.success || runId == "" || branchId == "") return -1;
    for (i = 0; i < snapshot.records.Size() && i < 64; i += 1)
        if (snapshot.records[i].runId == runId && snapshot.records[i].branchId == branchId && TravelerBranchRecordCurrent(snapshot, i)) return i;
    return -1;
}
@addMethod(CR4Game)
function TravelerPlannerGroupReset() : void
{
    travelerPlannerGroupSchema = 0; travelerPlannerGroupRunId = ""; travelerPlannerGroupBranchId = "";
    travelerPlannerGroupWitness = ""; travelerPlannerGroupRegistryRevision = 0;
}
@addMethod(CR4Game)
function TravelerPlannerGroupValidate() : string
{
    if (travelerPlannerGroupSchema == 0)
    {
        if (travelerPlannerGroupRunId != "" || travelerPlannerGroupBranchId != "" || travelerPlannerGroupWitness != "" || travelerPlannerGroupRegistryRevision != 0) return "uninitialized_group_identity";
        return "";
    }
    if (travelerPlannerGroupSchema != 1 || TravelerLibraryGroupNumber(travelerPlannerGroupRunId, "planner-run:") <= 0 || TravelerLibraryGroupNumber(travelerPlannerGroupBranchId, "planner-branch:") <= 0 || StrLen(travelerPlannerGroupWitness) < 1 || StrLen(travelerPlannerGroupWitness) > 2048 || travelerPlannerGroupRegistryRevision <= 0 || TravelerLibraryGroupNumber(travelerPlannerGroupRunId, "planner-run:") > travelerPlannerGroupRegistryRevision || TravelerLibraryGroupNumber(travelerPlannerGroupBranchId, "planner-branch:") > travelerPlannerGroupRegistryRevision || travelerPlannerCheckpointRunKey == "" || travelerPlannerCheckpointBranchKey == "") return "invalid_group_identity";
    return "";
}
@addMethod(CR4Game)
function TravelerPlannerLoadedBranchRead(snapshot : TravelerLibrarySnapshot) : TravelerPlannerLoadedBranch
{
    var result : TravelerPlannerLoadedBranch;
    var checkpoint : TravelerPlannerCheckpointState;
    var i : int;
    checkpoint = TravelerPlannerCheckpointRead();
    result.loadSerial = checkpoint.loadSerial; result.checkpointRevision = checkpoint.revision;
    if (!checkpoint.success) { result.reason = checkpoint.reason; return result; }
    result.reason = TravelerPlannerGroupValidate(); if (result.reason != "") return result;
    result.gui = GetGuiManager(); result.world = GetWorld(); result.journal = GetJournalManager();
    if (!result.gui || !result.world || !result.journal) { result.reason = "native_context_unavailable"; return result; }
    result.selectionEpoch = result.gui.TravelerBranchPlanRuntimeEpoch(); result.selectionRevision = result.gui.TravelerBranchPlanRuntimeRevision();
    result.assigned = travelerPlannerGroupSchema == 1;
    result.runId = travelerPlannerGroupRunId; result.branchId = travelerPlannerGroupBranchId;
    result.witness = travelerPlannerGroupWitness; result.registryRevision = travelerPlannerGroupRegistryRevision;
    if (result.assigned && snapshot.success && snapshot.revision >= result.registryRevision)
    {
        for (i = 0; i < snapshot.records.Size() && i < 64; i += 1)
            if (snapshot.records[i].runId == result.runId && snapshot.records[i].branchId == result.branchId && TravelerBranchWitness(snapshot.records[i]) == result.witness && TravelerBranchRecordCurrent(snapshot, i)) result.registryMatched = true;
    }
    // Matching means this exact metadata witness remains in the scoped registry.
    // It is not an immutable native save-byte identity or global UUID proof.
    if (!TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) { result.reason = "context_changed"; return result; }
    result.success = true;
    if (!TravelerPlannerLoadedBranchNativeCurrent(result)) { result.success = false; result.reason = "native_context_changed"; }
    return result;
}
@addMethod(CR4Game)
function TravelerPlannerLoadedBranchCurrent(value : TravelerPlannerLoadedBranch) : bool
{
    return theGame == this && value.success && TravelerPlannerCheckpointCurrent(value.loadSerial, value.checkpointRevision) && value.runId == travelerPlannerGroupRunId && value.branchId == travelerPlannerGroupBranchId && value.witness == travelerPlannerGroupWitness && value.registryRevision == travelerPlannerGroupRegistryRevision && value.assigned == (travelerPlannerGroupSchema == 1) && value.gui && value.gui.TravelerBranchPlanRuntimeCurrent(value.selectionEpoch, value.selectionRevision);
}
@addMethod(CR4Game)
function TravelerPlannerLoadedBranchNativeCurrent(value : TravelerPlannerLoadedBranch) : bool
{
    if (!TravelerPlannerLoadedBranchCurrent(value)) return false;
    if (GetGuiManager() != value.gui || GetWorld() != value.world || GetJournalManager() != value.journal) return false;
    return TravelerPlannerLoadedBranchCurrent(value);
}
@addMethod(CR4IngameMenu)
function TravelerLibraryLoadedCommitCurrent(token : int, game : CR4Game, config : CInGameConfigWrapper, snapshot : TravelerLibrarySnapshot, loaded : TravelerPlannerLoadedBranch) : bool
{
    var currentHead : string;
    if (!game.TravelerPlannerLoadedBranchNativeCurrent(loaded) || !TravelerLibraryCurrent(token, game, config)) return false;
    // All native context reads precede the final raw registry CAS observation.
    currentHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    return currentHead == snapshot.head && TravelerLibraryIntent(token, game) && game.TravelerPlannerLoadedBranchCurrent(loaded);
}
@addMethod(CR4Game)
function TravelerPlannerAttachLoadedBranch(menu : CR4IngameMenu, token : int, config : CInGameConfigWrapper, snapshot : TravelerLibrarySnapshot, loaded : TravelerPlannerLoadedBranch, runId : string, branchId : string, confirmed : bool) : string
{
    var target : int;
    var record : TravelerLibraryRecord;
    var currentNewGamePlus : bool;
    if (!confirmed) return "confirmation_required";
    if (!loaded.success || !TravelerPlannerLoadedBranchCurrent(loaded)) return "stale_checkpoint";
    target = TravelerBranchTarget(snapshot, runId, branchId);
    if (target < 0) return "unknown_target_group";
    record = snapshot.records[target];
    if (!TravelerLibraryGroupIdentityValid(record) || StrLen(TravelerBranchWitness(record)) > 2048) return "invalid_target_group";
    if (travelerPlannerCheckpointRevision >= 2147483647) return "revision_exhausted";
    currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
    if (travelerPlannerCheckpointSchema == 1 && currentNewGamePlus != travelerPlannerCheckpointNewGamePlus) return "mode_boundary_requires_new_list";
    if (!menu || !menu.TravelerLibraryLoadedCommitCurrent(token, this, config, snapshot, loaded)) return "context_changed";
    // Pure commit; no ListSavedGames/SaveGame/load/tracking/progress effects.
    if (travelerPlannerCheckpointSchema == 0) travelerPlannerCheckpointPreferences = traveler_planner_run_preferences_default();
    travelerPlannerCheckpointSchema = 1; travelerPlannerCheckpointNewGamePlus = currentNewGamePlus;
    travelerPlannerCheckpointRunKey = record.runName; travelerPlannerCheckpointBranchKey = record.branchName;
    travelerPlannerGroupSchema = 1; travelerPlannerGroupRunId = runId; travelerPlannerGroupBranchId = branchId;
    travelerPlannerGroupWitness = TravelerBranchWitness(record); travelerPlannerGroupRegistryRevision = snapshot.revision;
    travelerPlannerCheckpointRevision += 1;
    return "";
}
@addMethod(CR4IngameMenu)
event OnPlannerAttachLoadedBranch(requestId : int, readRequestId : int, expectedHead : string, loadSerial : int, checkpointRevision : int, runId : string, branchId : string, confirmed : bool)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var snapshot : TravelerLibrarySnapshot;
    var loaded : TravelerPlannerLoadedBranch;
    var reason : string;
    if (!travelerLibraryReadReady || travelerLibraryExecuting || readRequestId != travelerLibraryReadRequest || expectedHead != travelerLibraryReadHead) return false;
    if (!TravelerLibraryReserve(requestId)) return false;
    game = theGame; if (!game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerLibraryCurrent(requestId, game, config)) return false;
    if (!travelerLibraryReadReady || readRequestId != travelerLibraryReadRequest || expectedHead != travelerLibraryReadHead || !travelerLibraryLoadedRead.success || loadSerial != travelerLibraryLoadedRead.loadSerial || checkpointRevision != travelerLibraryLoadedRead.checkpointRevision) reason = "stale_read";
    travelerLibraryReadReady = false;
    loaded = travelerLibraryLoadedRead;
    if (reason == "")
    {
        snapshot = TravelerLibraryReadNative(requestId, game, config);
        if (!snapshot.success || snapshot.head != expectedHead) reason = "registry_changed";
        else reason = game.TravelerPlannerAttachLoadedBranch(this, requestId, config, snapshot, loaded, runId, branchId, confirmed);
    }
    TravelerLibraryPublish(requestId, "attach_loaded", reason, reason == "", snapshot, game, config);
    return reason == "";
}

function TravelerBranchWitnessMatches(snapshot : TravelerLibrarySnapshot, runId : string, branchId : string, witness : string) : bool
{
    var i : int;
    if (!snapshot.success || StrLen(witness) < 1 || StrLen(witness) > 2048) return false;
    for (i = 0; i < snapshot.records.Size() && i < 64; i += 1)
        if (snapshot.records[i].runId == runId && snapshot.records[i].branchId == branchId && TravelerBranchWitness(snapshot.records[i]) == witness && TravelerBranchRecordCurrent(snapshot, i)) return true;
    return false;
}

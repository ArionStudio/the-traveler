// Explicit historical preference captures. No unloaded-save extraction and no
// itinerary/history/shared-setting payload. Each run keeps its latest explicit
// capture; applying one copies value fields into the current loaded checkpoint.
struct TravelerPlannerRunCopyRecord
{
    var runId, branchId, witness, runName : string;
    var sourceLoad, sourceRevision, sourceRegistryRevision : int;
    var preferences : TravelerPlannerRunPreferences;
}
struct TravelerPlannerRunCopySnapshot
{
    var success : bool;
    var reason, head : string;
    var bank, revision : int;
    var records : array<TravelerPlannerRunCopyRecord>;
}
@addField(CR4IngameMenu)
private var travelerRunCopyRead : int;
@addField(CR4IngameMenu)
private var travelerRunCopyRegistry : TravelerLibrarySnapshot;
@addField(CR4IngameMenu)
private var travelerRunCopyLoaded : TravelerPlannerLoadedBranch;
@addField(CR4IngameMenu)
private var travelerRunCopySnapshot : TravelerPlannerRunCopySnapshot;
@addField(CR4IngameMenu)
private var travelerRunCopyWriteSerial : int;

function TravelerRunCopyValid(row : TravelerPlannerRunCopyRecord) : bool
{
    return TravelerLibraryGroupNumber(row.runId, "planner-run:") > 0 && TravelerLibraryGroupNumber(row.branchId, "planner-branch:") > 0 && TravelerLibraryGroupNumber(row.runId, "planner-run:") <= row.sourceRegistryRevision && TravelerLibraryGroupNumber(row.branchId, "planner-branch:") <= row.sourceRegistryRevision && StrLen(row.witness) > 0 && StrLen(row.witness) <= 2048 && StrLen(row.runName) > 0 && StrLen(row.runName) <= 96 && row.sourceLoad > 0 && row.sourceRevision > 0 && traveler_planner_run_preferences_valid(row.preferences);
}
function TravelerRunCopyPack(row : TravelerPlannerRunCopyRecord) : string
{
    return TravelerLibraryPack("1") + TravelerLibraryPack(row.runId) + TravelerLibraryPack(row.branchId) + TravelerLibraryPack(row.witness) + TravelerLibraryPack(row.runName) + TravelerLibraryPack(IntToString(row.sourceLoad)) + TravelerLibraryPack(IntToString(row.sourceRevision)) + TravelerLibraryPack(IntToString(row.sourceRegistryRevision)) + TravelerLibraryPack(TravelerBranchPreferencesPack(row.preferences));
}
function TravelerRunCopyParse(text : string, out row : TravelerPlannerRunCopyRecord) : bool
{
    var field : string;
    var parsed : TravelerPlannerPreferencesParse;
    if (StrLen(text) > 4096 || !TravelerLibraryTake(text, 1, field) || field != "1") return false;
    if (!TravelerLibraryTake(text, 64, row.runId) || !TravelerLibraryTake(text, 64, row.branchId) || !TravelerLibraryTake(text, 2048, row.witness) || !TravelerLibraryTake(text, 96, row.runName) || !TravelerBranchPlanTakeInt(text, 2147483647, row.sourceLoad) || !TravelerBranchPlanTakeInt(text, 2147483647, row.sourceRevision) || !TravelerBranchPlanTakeInt(text, 2147483647, row.sourceRegistryRevision) || !TravelerLibraryTake(text, 96, field) || text != "") return false;
    parsed = traveler_planner_preferences_parse(field); if (!parsed.valid) return false;
    row.preferences = parsed.preferences; return TravelerRunCopyValid(row);
}
@addMethod(CR4IngameMenu)
function TravelerRunCopyCurrent(token : int, game : CR4Game, config : CInGameConfigWrapper, loaded : TravelerPlannerLoadedBranch) : bool
{
    if (!game || !config || !loaded.success) return false;
    // The root-menu check is last among native getters. Subsequent checks are
    // pure so a final journal/GUI getter cannot leave an old menu authorized.
    return game.TravelerPlannerLoadedBranchNativeCurrent(loaded) && TravelerLibraryCurrent(token, game, config) && game.TravelerPlannerLoadedBranchCurrent(loaded) && TravelerLibraryIntent(token, game);
}
@addMethod(CR4IngameMenu)
function TravelerRunCopyReadNative(token : int, game : CR4Game, config : CInGameConfigWrapper, loaded : TravelerPlannerLoadedBranch) : TravelerPlannerRunCopySnapshot
{
    var result : TravelerPlannerRunCopySnapshot;
    var row : TravelerPlannerRunCopyRecord;
    var group, groups, count, i, j : int;
    var raw, decoded, head : string;
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) { result.reason = "context_changed"; return result; }
    group = config.GetGroupIdx("the_traveler_run_copies"); groups = config.GetGroupsNum();
    if (!TravelerRunCopyCurrent(token, game, config, loaded) || group < 0 || group >= groups || groups > 4096) { result.reason = "run_copies_unavailable"; return result; }
    result.head = config.GetRawConfigValueByStr("the_traveler_run_copies", "head");
    if (!TravelerLibraryParseHead(result.head, result.bank, result.revision, count) || count > 32) { result.reason = "invalid_run_copies"; return result; }
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "ready" + IntToString(result.bank));
    if (!TravelerRunCopyCurrent(token, game, config, loaded) || raw != result.head) { result.reason = "incomplete_run_copies"; return result; }
    for (i = 0; i < count; i += 1)
    {
        raw = config.GetRawConfigValueByStr("the_traveler_run_copies", TravelerLibraryKey(result.bank, i));
        if (!TravelerRunCopyCurrent(token, game, config, loaded) || !TravelerLibraryStorageDecode(raw, decoded) || !TravelerRunCopyParse(decoded, row)) { result.reason = "invalid_run_copy"; return result; }
        for (j = 0; j < i; j += 1) if (result.records[j].runId == row.runId) { result.reason = "duplicate_run_copy"; return result; }
        result.records.PushBack(row);
    }
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) { result.reason = "context_changed"; return result; }
    head = config.GetRawConfigValueByStr("the_traveler_run_copies", "head");
    if (!TravelerLibraryIntent(token, game) || !game.TravelerPlannerLoadedBranchCurrent(loaded) || head != result.head) { result.reason = "run_copies_changed"; return result; }
    result.success = true; return result;
}
@addMethod(CR4Game)
function TravelerRunCopyCapture(loaded : TravelerPlannerLoadedBranch) : TravelerPlannerRunCopyRecord
{
    var row : TravelerPlannerRunCopyRecord;
    row.runId = loaded.runId; row.branchId = loaded.branchId; row.witness = loaded.witness;
    row.runName = travelerPlannerCheckpointRunKey; row.sourceLoad = loaded.loadSerial;
    row.sourceRevision = loaded.checkpointRevision; row.sourceRegistryRevision = loaded.registryRevision;
    row.preferences = travelerPlannerCheckpointPreferences; return row;
}
@addMethod(CR4IngameMenu)
function TravelerRunCopyWrite(token : int, game : CR4Game, config : CInGameConfigWrapper, loaded : TravelerPlannerLoadedBranch, registry : TravelerLibrarySnapshot, before : TravelerPlannerRunCopySnapshot, records : array<TravelerPlannerRunCopyRecord>) : string
{
    var i, j, bank, serial : int;
    var head, raw, libraryHead, value : string;
    if (!before.success || before.revision >= 2147483647 || records.Size() > 32 || travelerRunCopyWriteSerial >= 2147483647) return "run_copy_capacity";
    travelerRunCopyWriteSerial += 1; serial = travelerRunCopyWriteSerial;
    for (i = 0; i < records.Size(); i += 1)
    {
        if (!TravelerRunCopyValid(records[i]) || StrLen(TravelerRunCopyPack(records[i])) > 4096) return "invalid_run_copy";
        if (TravelerLibraryStorageEncode(TravelerRunCopyPack(records[i])) == "") return "unsupported_storage_control";
        for (j = 0; j < i; j += 1) if (records[j].runId == records[i].runId) return "duplicate_run_copy";
    }
    bank = 1 - before.bank; head = TravelerLibraryHead(bank, before.revision + 1, records.Size());
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) return "context_changed";
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "head");
    libraryHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (raw != before.head || libraryHead != registry.head || !TravelerLibraryIntent(token, game) || !game.TravelerPlannerLoadedBranchCurrent(loaded)) return "stale_run_copies";
    config.SetRawConfigValueByStr("the_traveler_run_copies", "ready" + IntToString(bank), "pending");
    for (i = 0; i < records.Size(); i += 1)
    {
        if (!TravelerRunCopyCurrent(token, game, config, loaded)) return "stage_context_uncertain";
        value = TravelerLibraryStorageEncode(TravelerRunCopyPack(records[i]));
        config.SetRawConfigValueByStr("the_traveler_run_copies", TravelerLibraryKey(bank, i), value);
        raw = config.GetRawConfigValueByStr("the_traveler_run_copies", TravelerLibraryKey(bank, i));
        if (!TravelerRunCopyCurrent(token, game, config, loaded) || raw != value) return "stage_readback_uncertain";
    }
    config.SetRawConfigValueByStr("the_traveler_run_copies", "ready" + IntToString(bank), head);
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) return "stage_context_uncertain";
    game.SaveUserSettings();
    for (i = 0; i < records.Size(); i += 1)
    {
        raw = config.GetRawConfigValueByStr("the_traveler_run_copies", TravelerLibraryKey(bank, i));
        if (!TravelerRunCopyCurrent(token, game, config, loaded) || raw != TravelerLibraryStorageEncode(TravelerRunCopyPack(records[i]))) return "flush_readback_uncertain";
    }
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "ready" + IntToString(bank));
    if (raw != head || !TravelerRunCopyCurrent(token, game, config, loaded)) return "flush_readback_uncertain";
    // Config has no atomic multi-key transaction. Scoped writers are fenced by
    // token/serial; external raw writers remain non-atomic, reported after effect.
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) return "head_context_uncertain";
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "head");
    libraryHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (raw != before.head || libraryHead != registry.head || serial != travelerRunCopyWriteSerial || !TravelerLibraryIntent(token, game) || !game.TravelerPlannerLoadedBranchCurrent(loaded)) return "head_context_uncertain";
    config.SetRawConfigValueByStr("the_traveler_run_copies", "head", head);
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) return "commit_context_uncertain";
    game.SaveUserSettings();
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) return "commit_context_uncertain";
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "head"); libraryHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (!TravelerLibraryIntent(token, game) || !game.TravelerPlannerLoadedBranchCurrent(loaded) || raw != head || libraryHead != registry.head || serial != travelerRunCopyWriteSerial) return "commit_readback_uncertain";
    return "";
}
@addMethod(CR4Game)
function TravelerRunCopyApply(menu : CR4IngameMenu, token : int, config : CInGameConfigWrapper, registry : TravelerLibrarySnapshot, loaded : TravelerPlannerLoadedBranch, head : string, row : TravelerPlannerRunCopyRecord) : string
{
    var raw, libraryHead : string;
    var currentNewGamePlus : bool;
    if (!loaded.assigned || !loaded.registryMatched || !TravelerRunCopyValid(row) || row.runId == loaded.runId || !TravelerBranchWitnessMatches(registry, row.runId, row.branchId, row.witness)) return "source_unavailable";
    if (travelerPlannerCheckpointRevision >= 2147483647) return "revision_exhausted";
    currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
    if (currentNewGamePlus != travelerPlannerCheckpointNewGamePlus) return "mode_boundary_requires_new_list";
    if (!menu || !menu.TravelerRunCopyCurrent(token, this, config, loaded)) return "context_changed";
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "head"); libraryHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (raw != head || libraryHead != registry.head || !menu.TravelerLibraryIntent(token, this) || !TravelerPlannerLoadedBranchCurrent(loaded)) return "context_changed";
    // Preference-only value copy. Existing saved and runtime lists, deferrals,
    // identities, notes, progress and shared keys are untouched.
    travelerPlannerCheckpointPreferences = row.preferences; travelerPlannerCheckpointRevision += 1;
    return "";
}
@addMethod(CR4IngameMenu)
function TravelerRunCopyPublish(token : int, kind : string, reason : string, applied : bool, snapshot : TravelerPlannerRunCopySnapshot, registry : TravelerLibrarySnapshot, loaded : TravelerPlannerLoadedBranch, game : CR4Game, config : CInGameConfigWrapper) : void
{
    var storage : CScriptedFlashValueStorage;
    var envelope, row : CScriptedFlashObject;
    var rows : CScriptedFlashArray;
    var i : int;
    var raw, libraryHead : string;
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) return;
    storage = GetMenuFlashValueStorage(); if (!storage) return;
    envelope = storage.CreateTempFlashObject(); rows = storage.CreateTempFlashArray();
    envelope.SetMemberFlashInt("schemaVersion", 1); envelope.SetMemberFlashInt("requestId", token);
    envelope.SetMemberFlashString("kind", kind); envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashBool("success", reason == "" && snapshot.success); envelope.SetMemberFlashBool("applied", applied);
    envelope.SetMemberFlashBool("durabilityVerified", false); envelope.SetMemberFlashBool("saveExtractionVerified", false);
    envelope.SetMemberFlashString("libraryHead", registry.head); envelope.SetMemberFlashString("head", snapshot.head);
    envelope.SetMemberFlashInt("loadSerial", loaded.loadSerial); envelope.SetMemberFlashInt("checkpointRevision", loaded.checkpointRevision);
    envelope.SetMemberFlashString("loadedRunId", loaded.runId);
    if (reason == "" && snapshot.success)
        for (i = 0; i < snapshot.records.Size(); i += 1)
        {
            row = storage.CreateTempFlashObject();
            row.SetMemberFlashString("runId", snapshot.records[i].runId); row.SetMemberFlashString("branchId", snapshot.records[i].branchId);
            row.SetMemberFlashString("runName", snapshot.records[i].runName); row.SetMemberFlashString("preferences", TravelerBranchPreferencesPack(snapshot.records[i].preferences));
            row.SetMemberFlashInt("sourceLoad", snapshot.records[i].sourceLoad); row.SetMemberFlashInt("sourceRevision", snapshot.records[i].sourceRevision);
            row.SetMemberFlashBool("sourceMatched", TravelerBranchWitnessMatches(registry, snapshot.records[i].runId, snapshot.records[i].branchId, snapshot.records[i].witness)); rows.PushBackFlashObject(row);
        }
    envelope.SetMemberFlashArray("rows", rows);
    if (!TravelerRunCopyCurrent(token, game, config, loaded)) return;
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "head"); libraryHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if ((reason == "" && (raw != snapshot.head || libraryHead != registry.head)) || !TravelerLibraryIntent(token, game) || !game.TravelerPlannerLoadedBranchCurrent(loaded)) return;
    travelerRunCopyRead = 0;
    if (kind == "read" && reason == "" && snapshot.success) { travelerRunCopyRead = token; travelerRunCopySnapshot = snapshot; travelerRunCopyRegistry = registry; travelerRunCopyLoaded = loaded; }
    travelerLibraryExecuting = false; storage.SetFlashObject("planner.run.copy", envelope);
}
@addMethod(CR4IngameMenu)
event OnPlannerRunCopy(requestId : int, readRequestId : int, expectedLibraryHead : string, loadSerial : int, checkpointRevision : int, action : string, sourceRunId : string, expectedHead : string, confirmed : bool)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var registry : TravelerLibrarySnapshot;
    var loaded : TravelerPlannerLoadedBranch;
    var snapshot, after : TravelerPlannerRunCopySnapshot;
    var row : TravelerPlannerRunCopyRecord;
    var records : array<TravelerPlannerRunCopyRecord>;
    var reason : string;
    var i, found : int;
    var applied : bool;
    if ((action != "read" && action != "capture" && action != "apply") || StrLen(sourceRunId) > 64 || StrLen(expectedHead) > 40 || StrLen(expectedLibraryHead) > 40) return false;
    if (travelerLibraryExecuting) return false;
    if (action == "read")
    {
        if (!travelerLibraryReadReady || readRequestId != travelerLibraryReadRequest || expectedLibraryHead != travelerLibraryReadHead || !travelerLibraryLoadedRead.success || loadSerial != travelerLibraryLoadedRead.loadSerial || checkpointRevision != travelerLibraryLoadedRead.checkpointRevision) return false;
        loaded = travelerLibraryLoadedRead;
    }
    else
    {
        if (!confirmed || readRequestId != travelerRunCopyRead || travelerRunCopyRead <= 0 || expectedHead != travelerRunCopySnapshot.head || expectedLibraryHead != travelerRunCopyRegistry.head || loadSerial != travelerRunCopyLoaded.loadSerial || checkpointRevision != travelerRunCopyLoaded.checkpointRevision) return false;
        loaded = travelerRunCopyLoaded;
    }
    if (!TravelerLibraryReserve(requestId)) return false;
    travelerRunCopyRead = 0; travelerLibraryReadReady = false;
    game = theGame; if (!game) return false; config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerRunCopyCurrent(requestId, game, config, loaded)) return false;
    registry = TravelerLibraryReadNative(requestId, game, config);
    if (!registry.success || registry.head != expectedLibraryHead || !loaded.assigned || !loaded.registryMatched || !TravelerBranchWitnessMatches(registry, loaded.runId, loaded.branchId, loaded.witness)) reason = "loaded_run_unavailable";
    snapshot = TravelerRunCopyReadNative(requestId, game, config, loaded);
    if (reason == "" && !snapshot.success) reason = snapshot.reason;
    if (reason == "" && action != "read" && snapshot.head != expectedHead) reason = "run_copies_changed";
    if (reason == "" && action == "capture")
    {
        row = game.TravelerRunCopyCapture(loaded); records = snapshot.records; found = -1;
        for (i = 0; i < records.Size(); i += 1) if (records[i].runId == loaded.runId) found = i;
        if (found < 0) records.PushBack(row); else records[found] = row;
        reason = TravelerRunCopyWrite(requestId, game, config, loaded, registry, snapshot, records);
    }
    if (reason == "" && action == "apply")
    {
        found = -1; for (i = 0; i < snapshot.records.Size(); i += 1) if (snapshot.records[i].runId == sourceRunId) found = i;
        if (found < 0) reason = "source_unavailable";
        else reason = game.TravelerRunCopyApply(this, requestId, config, registry, loaded, snapshot.head, snapshot.records[found]);
    }
    applied = reason == "" && action != "read";
    if (action == "apply" && applied) loaded = game.TravelerPlannerLoadedBranchRead(registry);
    if (!TravelerRunCopyCurrent(requestId, game, config, loaded)) return false;
    after = TravelerRunCopyReadNative(requestId, game, config, loaded);
    TravelerRunCopyPublish(requestId, action, reason, applied, after, registry, loaded, game, config);
    return reason == "";
}

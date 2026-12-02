// Independent copies of supported planner metadata, explicitly from loaded
// source to known same-run target. Unloaded native saves are never inspected.
// Missing goals remain UNKNOWN. Planned intent is distinct from actual history.
struct TravelerPlannerBranchPlan
{
    var runId, branchId, targetWitness, sourceBranchId, sourceWitness : string;
    var sourceLoadSerial, sourceCheckpointRevision, sourceDeferralRevision, sourceRegistryRevision : int;
    var newGamePlus, manualInitialized : bool;
    var preferences : TravelerPlannerRunPreferences;
    var stops : array<TravelerPlannerSavedStop>;
    var deferrals : array<TravelerPlannerDeferredRecord>;
    var choiceIntents : array<TravelerPlannerChoiceIntent>;
}
struct TravelerPlannerBranchPlans
{
    var success : bool;
    var reason, head : string;
    var bank, revision : int;
    var plans : array<TravelerPlannerBranchPlan>;
}
@addField(CR4IngameMenu)
private var travelerLibraryPlansReadHead : string;
@addField(CR4IngameMenu)
private var travelerBranchPlanWriteSerial : int;

function TravelerBranchBool(value : bool) : string
{ if (value) return "1"; return "0"; }
function TravelerBranchPreferencesPack(value : TravelerPlannerRunPreferences) : string
{
    return TravelerBranchBool(value.respectLevels) + "|" + IntToString(value.levelMargin) + "|" + IntToString(value.fastTravelMode) + "|" + IntToString(value.fastTravelThresholdMetres) + "|" + IntToString(value.ordinaryTravelMode) + "|" + TravelerBranchBool(value.allowBoatShortcuts) + "|" + TravelerBranchBool(value.preserveDestination) + "|" + TravelerBranchBool(value.allowMeditation) + "|" + TravelerBranchBool(value.includeRevealedLocations) + "|" + IntToString(value.informationScope) + "|" + TravelerBranchBool(value.manualOrdering) + "|" + IntToString(value.questFocusMode);
}
function TravelerBranchPlanValid(plan : TravelerPlannerBranchPlan) : string
{
    var empty : array<TravelerPlannerDeferredVisit>;
    var i : int;
    if (TravelerLibraryGroupNumber(plan.runId, "planner-run:") <= 0 || TravelerLibraryGroupNumber(plan.branchId, "planner-branch:") <= 0 || TravelerLibraryGroupNumber(plan.sourceBranchId, "planner-branch:") <= 0 || plan.branchId == plan.sourceBranchId || plan.sourceLoadSerial <= 0 || plan.sourceCheckpointRevision <= 0 || plan.sourceDeferralRevision < 0 || plan.sourceDeferralRevision > plan.sourceCheckpointRevision || plan.sourceRegistryRevision <= 0 || StrLen(plan.targetWitness) < 1 || StrLen(plan.targetWitness) > 2048 || StrLen(plan.sourceWitness) < 1 || StrLen(plan.sourceWitness) > 2048) return "invalid_plan_provenance";
    if (TravelerLibraryGroupNumber(plan.runId, "planner-run:") > plan.sourceRegistryRevision || TravelerLibraryGroupNumber(plan.branchId, "planner-branch:") > plan.sourceRegistryRevision || TravelerLibraryGroupNumber(plan.sourceBranchId, "planner-branch:") > plan.sourceRegistryRevision) return "invalid_plan_provenance";
    if (!TravelerPlannerChoiceIntentsValid(plan.choiceIntents)) return "invalid_choice_intents";
    if (!traveler_planner_run_preferences_valid(plan.preferences)) return "invalid_preferences";
    if (!plan.manualInitialized && plan.stops.Size() != 0) return "uninitialized_membership";
    if (traveler_planner_saved_stops_valid(plan.stops) != "") return "invalid_plan_stops";
    for (i = 0; i < plan.deferrals.Size() && i <= 64; i += 1)
        if (plan.deferrals[i].condition != "manual" && plan.deferrals[i].condition != "next_level") return "unsupported_plan_deferral";
    if (traveler_planner_deferred_valid(plan.deferrals, empty) != "") return "invalid_plan_deferrals";
    return "";
}
function TravelerBranchPlanPack(plan : TravelerPlannerBranchPlan) : string
{
    var result : string;
    var i : int;
    result = TravelerLibraryPack("1") + TravelerLibraryPack(plan.runId) + TravelerLibraryPack(plan.branchId) + TravelerLibraryPack(plan.targetWitness) + TravelerLibraryPack(plan.sourceBranchId) + TravelerLibraryPack(plan.sourceWitness) + TravelerLibraryPack(IntToString(plan.sourceLoadSerial)) + TravelerLibraryPack(IntToString(plan.sourceCheckpointRevision)) + TravelerLibraryPack(IntToString(plan.sourceDeferralRevision)) + TravelerLibraryPack(IntToString(plan.sourceRegistryRevision)) + TravelerLibraryPack(TravelerBranchBool(plan.newGamePlus)) + TravelerLibraryPack(TravelerBranchBool(plan.manualInitialized)) + TravelerLibraryPack(TravelerBranchPreferencesPack(plan.preferences)) + TravelerLibraryPack(IntToString(plan.stops.Size()));
    for (i = 0; i < plan.stops.Size(); i += 1) result += TravelerLibraryPack(plan.stops[i].questId) + TravelerLibraryPack(plan.stops[i].objectiveId);
    result += TravelerLibraryPack(IntToString(plan.deferrals.Size()));
    for (i = 0; i < plan.deferrals.Size(); i += 1) result += TravelerLibraryPack(plan.deferrals[i].questId) + TravelerLibraryPack(plan.deferrals[i].objectiveId) + TravelerLibraryPack(plan.deferrals[i].condition) + TravelerLibraryPack(IntToString(plan.deferrals[i].level));
    result += TravelerLibraryPack(TravelerPlannerChoiceIntentsPack(plan.choiceIntents));
    return result;
}
function TravelerBranchPlanTakeInt(out text : string, maximum : int, out value : int) : bool
{
    var field : string;
    if (!TravelerLibraryTake(text, 10, field)) return false;
    value = TravelerLibraryUnsigned(field, maximum); return value >= 0;
}
function TravelerBranchPlanParse(text : string, out plan : TravelerPlannerBranchPlan) : bool
{
    var field : string;
    var i, count, number : int;
    var stop : TravelerPlannerSavedStop;
    var rule : TravelerPlannerDeferredRecord;
    var parsed : TravelerPlannerPreferencesParse;
    var choices : TravelerPlannerChoiceIntentParse;
    if (StrLen(text) > 262144 || !TravelerLibraryTake(text, 1, field) || field != "1") return false;
    if (!TravelerLibraryTake(text, 64, plan.runId) || !TravelerLibraryTake(text, 64, plan.branchId) || !TravelerLibraryTake(text, 2048, plan.targetWitness) || !TravelerLibraryTake(text, 64, plan.sourceBranchId) || !TravelerLibraryTake(text, 2048, plan.sourceWitness) || !TravelerBranchPlanTakeInt(text, 2147483647, plan.sourceLoadSerial) || !TravelerBranchPlanTakeInt(text, 2147483647, plan.sourceCheckpointRevision) || !TravelerBranchPlanTakeInt(text, 2147483647, plan.sourceDeferralRevision) || !TravelerBranchPlanTakeInt(text, 2147483647, plan.sourceRegistryRevision)) return false;
    if (!TravelerBranchPlanTakeInt(text, 1, number)) return false; plan.newGamePlus = number == 1;
    if (!TravelerBranchPlanTakeInt(text, 1, number)) return false; plan.manualInitialized = number == 1;
    if (!TravelerLibraryTake(text, 96, field)) return false; parsed = traveler_planner_preferences_parse(field); if (!parsed.valid) return false; plan.preferences = parsed.preferences;
    if (!TravelerBranchPlanTakeInt(text, 64, count)) return false;
    plan.stops.Clear(); plan.deferrals.Clear(); plan.choiceIntents.Clear();
    for (i = 0; i < count; i += 1)
    { if (!TravelerLibraryTake(text, 1030, stop.questId) || !TravelerLibraryTake(text, 1032, stop.objectiveId)) return false; plan.stops.PushBack(stop); }
    if (!TravelerBranchPlanTakeInt(text, 64, count)) return false;
    for (i = 0; i < count; i += 1)
    { if (!TravelerLibraryTake(text, 1030, rule.questId) || !TravelerLibraryTake(text, 1032, rule.objectiveId) || !TravelerLibraryTake(text, 16, rule.condition) || !TravelerBranchPlanTakeInt(text, 1000, rule.level)) return false; rule.regionId = ""; rule.visitSerial = 0; plan.deferrals.PushBack(rule); }
    // Legacy version-1 records ended after deferrals. An optional appended
    // field carries only planner intent; unknown extra tails still fail.
    if (text != "")
    {
        if (!TravelerLibraryTake(text, 9000, field)) return false;
        choices = TravelerPlannerChoiceIntentsParse(field);
        if (!choices.valid) return false;
        plan.choiceIntents = choices.intents;
    }
    return text == "" && TravelerBranchPlanValid(plan) == "";
}
function TravelerBranchPlansPack(plans : array<TravelerPlannerBranchPlan>) : string
{
    var result : string;
    var i : int;
    result = TravelerLibraryPack(IntToString(plans.Size()));
    for (i = 0; i < plans.Size(); i += 1) result += TravelerLibraryPack(TravelerBranchPlanPack(plans[i]));
    return result;
}
function TravelerBranchPlansParse(text : string, out plans : array<TravelerPlannerBranchPlan>) : bool
{
    var i, j, count : int;
    var field : string;
    var row : TravelerPlannerBranchPlan;
    var candidate : array<TravelerPlannerBranchPlan>;
    if (StrLen(text) > 262144 || !TravelerBranchPlanTakeInt(text, 16, count)) return false;
    for (i = 0; i < count; i += 1)
    {
        if (!TravelerLibraryTake(text, 262144, field) || !TravelerBranchPlanParse(field, row)) return false;
        for (j = 0; j < i; j += 1) if (candidate[j].branchId == row.branchId) return false;
        candidate.PushBack(row);
    }
    if (text != "") return false;
    plans = candidate; return true;
}
@addMethod(CR4IngameMenu)
function TravelerBranchPlansRead(token : int, game : CR4Game, config : CInGameConfigWrapper) : TravelerPlannerBranchPlans
{
    var result : TravelerPlannerBranchPlans;
    var group, count, i, bytes : int;
    var raw, decoded, payload, head : string;
    if (!TravelerLibraryCurrent(token, game, config)) { result.reason = "context_changed"; return result; }
    group = config.GetGroupIdx("the_traveler_branch_plans"); count = config.GetGroupsNum();
    if (!TravelerLibraryCurrent(token, game, config) || group < 0 || group >= count || count > 4096) { result.reason = "plan_registry_unavailable"; return result; }
    result.head = config.GetRawConfigValueByStr("the_traveler_branch_plans", "head");
    if (!TravelerLibraryCurrent(token, game, config) || !TravelerLibraryParseHead(result.head, result.bank, result.revision, count)) { result.reason = "invalid_plan_registry"; return result; }
    raw = config.GetRawConfigValueByStr("the_traveler_branch_plans", "ready" + IntToString(result.bank));
    if (!TravelerLibraryCurrent(token, game, config) || raw != result.head) { result.reason = "plan_registry_incomplete"; return result; }
    for (i = 0; i < count; i += 1)
    {
        raw = config.GetRawConfigValueByStr("the_traveler_branch_plans", TravelerLibraryKey(result.bank, i));
        bytes += StrLen(raw);
        if (!TravelerLibraryCurrent(token, game, config) || bytes > 1572864 || !TravelerLibraryStorageDecode(raw, decoded)) { result.reason = "invalid_plan_chunk"; return result; }
        payload += decoded;
        if (StrLen(payload) > 262144) { result.reason = "plan_payload_bound"; return result; }
    }
    if (count == 0 && result.revision == 0) payload = TravelerLibraryPack("0");
    if (!TravelerBranchPlansParse(payload, result.plans)) { result.reason = "invalid_plan_payload"; return result; }
    head = config.GetRawConfigValueByStr("the_traveler_branch_plans", "head");
    if (!TravelerLibraryCurrent(token, game, config) || head != result.head) { result.reason = "plan_registry_changed"; return result; }
    result.success = true; return result;
}
@addMethod(CR4Game)
function TravelerBranchPlanCapture(loaded : TravelerPlannerLoadedBranch, targetRun : string, targetBranch : string) : TravelerPlannerBranchPlan
{
    var result : TravelerPlannerBranchPlan;
    result.runId = targetRun; result.branchId = targetBranch; result.sourceBranchId = loaded.branchId;
    result.sourceWitness = loaded.witness; result.sourceRegistryRevision = loaded.registryRevision;
    result.sourceLoadSerial = loaded.loadSerial; result.sourceCheckpointRevision = loaded.checkpointRevision; result.sourceDeferralRevision = travelerPlannerDeferredRevision;
    result.newGamePlus = travelerPlannerCheckpointNewGamePlus; result.manualInitialized = travelerPlannerCheckpointManualInitialized;
    result.preferences = travelerPlannerCheckpointPreferences; result.stops = travelerPlannerCheckpointStops;
    result.deferrals = travelerPlannerDeferredRecords;
    result.choiceIntents = travelerPlannerChoiceIntents;
    return result;
}
@addMethod(CR4IngameMenu)
function TravelerBranchPlansWrite(token : int, game : CR4Game, config : CInGameConfigWrapper, registry : TravelerLibrarySnapshot, loaded : TravelerPlannerLoadedBranch, before : TravelerPlannerBranchPlans, plans : array<TravelerPlannerBranchPlan>) : string
{
    var payload, value, actual, newHead, registryHead : string;
    var bank, count, i, serial : int;
    var part : string;
    var check : array<TravelerPlannerBranchPlan>;
    if (travelerBranchPlanWriteSerial >= 2147483647) return "plan_write_serial_exhausted";
    travelerBranchPlanWriteSerial += 1; serial = travelerBranchPlanWriteSerial;
    if (!before.success || before.revision >= 2147483647 || plans.Size() > 16) return "plan_revision_or_bound";
    payload = TravelerLibraryPack(IntToString(plans.Size()));
    for (i = 0; i < plans.Size(); i += 1)
    {
        if (TravelerBranchPlanValid(plans[i]) != "") return "invalid_plan_payload";
        part = TravelerLibraryPack(TravelerBranchPlanPack(plans[i]));
        if (StrLen(payload) + StrLen(part) > 262144) return "plan_payload_bound";
        payload += part;
    }
    if (!TravelerBranchPlansParse(payload, check)) return "invalid_plan_payload";
    if (!TravelerLibraryStorageSupported(payload)) return "unsupported_storage_control";
    count = (StrLen(payload) + 4095) / 4096; bank = 1 - before.bank;
    newHead = TravelerLibraryHead(bank, before.revision + 1, count);
    if (!TravelerLibraryLoadedCommitCurrent(token, game, config, registry, loaded)) return "context_changed";
    actual = config.GetRawConfigValueByStr("the_traveler_branch_plans", "head");
    if (!TravelerLibraryIntent(token, game) || !game.TravelerPlannerLoadedBranchCurrent(loaded) || actual != before.head) return "stale_plan_registry";
    config.SetRawConfigValueByStr("the_traveler_branch_plans", "ready" + IntToString(bank), "pending");
    for (i = 0; i < count; i += 1)
    {
        if (!TravelerLibraryCurrent(token, game, config) || !game.TravelerPlannerLoadedBranchCurrent(loaded)) return "plan_stage_context_uncertain";
        value = TravelerLibraryStorageEncode(StrMid(payload, i * 4096, 4096));
        config.SetRawConfigValueByStr("the_traveler_branch_plans", TravelerLibraryKey(bank, i), value);
        actual = config.GetRawConfigValueByStr("the_traveler_branch_plans", TravelerLibraryKey(bank, i));
        if (!TravelerLibraryCurrent(token, game, config) || !game.TravelerPlannerLoadedBranchCurrent(loaded) || actual != value) return "plan_stage_readback_uncertain";
    }
    config.SetRawConfigValueByStr("the_traveler_branch_plans", "ready" + IntToString(bank), newHead);
    if (!TravelerLibraryCurrent(token, game, config) || !game.TravelerPlannerLoadedBranchCurrent(loaded)) return "plan_stage_context_uncertain";
    game.SaveUserSettings();
    for (i = 0; i < count; i += 1)
    {
        actual = config.GetRawConfigValueByStr("the_traveler_branch_plans", TravelerLibraryKey(bank, i));
        if (!TravelerLibraryCurrent(token, game, config) || !game.TravelerPlannerLoadedBranchCurrent(loaded) || actual != TravelerLibraryStorageEncode(StrMid(payload, i * 4096, 4096))) return "plan_flush_readback_uncertain";
    }
    actual = config.GetRawConfigValueByStr("the_traveler_branch_plans", "ready" + IntToString(bank));
    if (!TravelerLibraryCurrent(token, game, config) || actual != newHead) return "plan_flush_readback_uncertain";
    if (!TravelerLibraryLoadedCommitCurrent(token, game, config, registry, loaded)) return "context_changed_uncertain";
    // Last native key observation is Library authority; reserved serial fences all scoped archive writers.
    // Native raw config exposes no atomic multi-key CAS. Arbitrary external
    // raw-key mutation remains non-atomic; post-effect readback reports uncertainty.
    actual = config.GetRawConfigValueByStr("the_traveler_branch_plans", "head");
    registryHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (serial != travelerBranchPlanWriteSerial || !TravelerLibraryIntent(token, game) || !game.TravelerPlannerLoadedBranchCurrent(loaded) || registryHead != registry.head || actual != before.head) return "plan_head_changed_uncertain";
    config.SetRawConfigValueByStr("the_traveler_branch_plans", "head", newHead);
    if (!TravelerLibraryCurrent(token, game, config)) return "plan_commit_context_uncertain";
    game.SaveUserSettings();
    actual = config.GetRawConfigValueByStr("the_traveler_branch_plans", "head");
    registryHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (!game.TravelerPlannerLoadedBranchNativeCurrent(loaded) || !TravelerLibraryCurrent(token, game, config) || serial != travelerBranchPlanWriteSerial || actual != newHead || registryHead != registry.head) return "plan_commit_readback_uncertain";
    return "";
}
@addMethod(CR4Game)
function TravelerBranchPlanApply(menu : CR4IngameMenu, token : int, config : CInGameConfigWrapper, registry : TravelerLibrarySnapshot, loaded : TravelerPlannerLoadedBranch, plansHead : string, plan : TravelerPlannerBranchPlan, confirmed : bool) : string
{
    var actual, reason : string;
    var newGamePlus : bool;
    var gui : CR4GuiManager;
    if (!confirmed) return "confirmation_required";
    if (!loaded.assigned || !loaded.registryMatched || plan.runId != loaded.runId || plan.branchId != loaded.branchId || !TravelerBranchWitnessMatches(registry, plan.runId, plan.branchId, plan.targetWitness)) return "loaded_target_mismatch";
    reason = TravelerBranchPlanValid(plan); if (reason != "") return reason;
    if (travelerPlannerCheckpointRevision >= 2147483647 || travelerPlannerDeferredRevision >= 2147483647) return "revision_exhausted";
    gui = GetGuiManager();
    if (!gui || gui != loaded.gui || !gui.TravelerBranchPlanRuntimeAvailable()) return "selection_revision_exhausted";
    newGamePlus = FactsQuerySum("NewGamePlus") > 0;
    if (newGamePlus != plan.newGamePlus || newGamePlus != travelerPlannerCheckpointNewGamePlus) return "plan_mode_mismatch";
    if (!menu || !menu.TravelerLibraryLoadedCommitCurrent(token, this, config, registry, loaded)) return "context_changed";
    actual = config.GetRawConfigValueByStr("the_traveler_branch_plans", "head");
    if (actual != plansHead || !menu.TravelerLibraryIntent(token, this) || !TravelerPlannerLoadedBranchCurrent(loaded) || !gui.TravelerBranchPlanRuntimeAvailable()) return "plan_context_changed";
    // Pure owned-field commit. Copy no source completion, visit history,
    // game facts, actual decisions, notes, save identity, runtime epoch or GUID refs.
    travelerPlannerCheckpointStops = plan.stops;     travelerPlannerCheckpointPreferences = plan.preferences;
    travelerPlannerChoiceIntents = plan.choiceIntents;
    travelerPlannerCheckpointManualInitialized = plan.manualInitialized;
    travelerPlannerDeferredRecords = plan.deferrals; // Preserve TARGET visit history; never copy source visit progress.
    travelerPlannerCheckpointRevision += 1; travelerPlannerDeferredRevision += 1;
    travelerPlannerDeferredSchema = 1;
    gui.TravelerBranchPlanRuntimeCommit(plan.stops, plan.manualInitialized, travelerPlannerCheckpointLoadSerial, travelerPlannerCheckpointRevision, loaded.world, loaded.journal);
    return "";
}
@addMethod(CR4GuiManager)
function TravelerBranchPlanRuntimeAvailable() : bool
{ return travelerManualSelectionEpoch < 2147483647 && travelerManualSelectionRevision < 2147483647; }
@addMethod(CR4GuiManager)
function TravelerBranchPlanRuntimeCommit(stops : array<TravelerPlannerSavedStop>, initialized : bool, loadSerial : int, revision : int, world : CWorld, journal : CWitcherJournalManager) : void
{
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var i : int;
    for (i = 0; i < stops.Size(); i += 1) { pair.questId = stops[i].questId; pair.objectiveId = stops[i].objectiveId; pairs.PushBack(pair); }
    travelerManualSelectionPairs = pairs; travelerManualSelectionActive = initialized;
    travelerManualSelectionWorld = world; travelerManualSelectionJournal = journal;
    travelerManualSelectionEpoch += 1; travelerManualSelectionRevision += 1;
    travelerPlannerAppliedLoadSerial = loadSerial; travelerPlannerAppliedRevision = revision;
}

@addMethod(CR4GuiManager)
function TravelerBranchPlanRuntimeEpoch() : int { return travelerManualSelectionEpoch; }
@addMethod(CR4GuiManager)
function TravelerBranchPlanRuntimeRevision() : int { return travelerManualSelectionRevision; }
@addMethod(CR4GuiManager)
function TravelerBranchPlanRuntimeCurrent(epoch : int, revision : int) : bool
{ return epoch == travelerManualSelectionEpoch && revision == travelerManualSelectionRevision && TravelerBranchPlanRuntimeAvailable(); }

@addMethod(CR4IngameMenu)
event OnPlannerBranchPlan(requestId : int, readRequestId : int, expectedHead : string, expectedPlanHead : string, loadSerial : int, checkpointRevision : int, runId : string, branchId : string, action : string, confirmed : bool)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var registry : TravelerLibrarySnapshot;
    var loaded : TravelerPlannerLoadedBranch;
    var before : TravelerPlannerBranchPlans;
    var captured : TravelerPlannerBranchPlan;
    var candidate : array<TravelerPlannerBranchPlan>;
    var i, target, existing : int;
    var reason : string;
    if (action != "copy_plan" && action != "apply_plan") return false;
    if (!travelerLibraryReadReady || travelerLibraryExecuting || readRequestId != travelerLibraryReadRequest || expectedHead != travelerLibraryReadHead || expectedPlanHead != travelerLibraryPlansReadHead || !travelerLibraryLoadedRead.success || loadSerial != travelerLibraryLoadedRead.loadSerial || checkpointRevision != travelerLibraryLoadedRead.checkpointRevision) return false;
    if (!TravelerLibraryReserve(requestId)) return false;
    travelerLibraryReadReady = false; loaded = travelerLibraryLoadedRead;
    game = theGame; if (!game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerLibraryCurrent(requestId, game, config)) return false;
    if (!confirmed) reason = "confirmation_required";
    registry = TravelerLibraryReadNative(requestId, game, config);
    if (reason == "" && (!registry.success || registry.head != expectedHead)) reason = "registry_changed";
    if (reason == "" && (!loaded.assigned || !loaded.registryMatched || !TravelerBranchWitnessMatches(registry, loaded.runId, loaded.branchId, loaded.witness) || !game.TravelerPlannerLoadedBranchCurrent(loaded))) reason = "loaded_group_unverified";
    target = TravelerBranchTarget(registry, runId, branchId);
    if (reason == "" && target < 0) reason = "unknown_target_group";
    if (reason == "")
    {
        before = TravelerBranchPlansRead(requestId, game, config);
        if (!before.success || before.head != expectedPlanHead) reason = "plan_registry_changed";
    }
    if (reason == "" && action == "copy_plan")
    {
        if (runId != loaded.runId || branchId == loaded.branchId) reason = "copy_target_requires_other_same_run_branch";
        else
        {
            captured = game.TravelerBranchPlanCapture(loaded, runId, branchId);
            captured.targetWitness = TravelerBranchWitness(registry.records[target]);
            captured.sourceRegistryRevision = registry.revision;
            reason = TravelerBranchPlanValid(captured);
            if (reason == "")
            {
                candidate = before.plans; existing = -1;
                for (i = 0; i < candidate.Size(); i += 1) if (candidate[i].branchId == branchId) existing = i;
                if (existing >= 0) candidate[existing] = captured; else candidate.PushBack(captured);
                reason = TravelerBranchPlansWrite(requestId, game, config, registry, loaded, before, candidate);
            }
        }
    }
    else if (reason == "" && action == "apply_plan")
    {
        existing = -1;
        for (i = 0; i < before.plans.Size(); i += 1) if (before.plans[i].runId == runId && before.plans[i].branchId == branchId) existing = i;
        if (existing < 0) reason = "no_captured_plan";
        else reason = game.TravelerBranchPlanApply(this, requestId, config, registry, loaded, before.head, before.plans[existing], confirmed);
    }
    TravelerLibraryPublish(requestId, action, reason, reason == "", registry, game, config);
    return reason == "";
}

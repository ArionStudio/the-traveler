// Save-bound activity metadata only. NO SaveGame/LoadGame, facts, progress,
// membership/order, tracking, movement, time or profile writes. Disk durability
// requires a separate copied-runtime trial. Region rules require the native
// journal-area observer and never infer a return from a reload or map opening.
struct TravelerPlannerDeferredRecord
{
    saved var questId, objectiveId, condition, regionId : string;
    saved var level, visitSerial : int;
}
struct TravelerPlannerDeferredVisit
{
    saved var regionId : string;
    saved var visitSerial : int;
}
struct TravelerPlannerDeferredSnapshot
{
    var success : bool;
    var reason, runKey, branchKey : string;
    var schemaVersion, loadSerial, checkpointRevision, deferralRevision : int;
    var records : array<TravelerPlannerDeferredRecord>;
    var visitHistory : array<TravelerPlannerDeferredVisit>;
}
@addField(CR4Game)
private saved var travelerPlannerDeferredSchema : int;
@addField(CR4Game)
private saved var travelerPlannerDeferredRevision : int;
@addField(CR4Game)
private saved var travelerPlannerDeferredRecords : array<TravelerPlannerDeferredRecord>;
@addField(CR4Game)
private saved var travelerPlannerDeferredVisits : array<TravelerPlannerDeferredVisit>;
@addField(CR4MapMenu)
private var travelerPlannerDeferredLastRequest : int;
@addField(CR4MapMenu)
private var travelerPlannerDeferredRequestActive : bool;

function traveler_planner_deferred_valid(records : array<TravelerPlannerDeferredRecord>, visits : array<TravelerPlannerDeferredVisit>) : string
{
    var i, j, payload : int;
    var recordedVisit : bool;
    if (records.Size() > 64 || visits.Size() > 256) return "deferral_bound";
    for (i = 0; i < records.Size(); i += 1)
    {
        if (!traveler_manual_selection_identity(records[i].questId, records[i].objectiveId)) return "invalid_identity";
        if (records[i].condition != "manual" && records[i].condition != "next_level" && records[i].condition != "next_region_visit") return "invalid_condition";
        if (records[i].level < 0 || records[i].level > 1000 || (records[i].condition == "next_level" && records[i].level == 0)) return "invalid_level";
        if (records[i].condition == "next_region_visit")
        {
            if (StrLen(records[i].regionId) < 1 || StrLen(records[i].regionId) > 1024 || records[i].visitSerial <= 0) return "invalid_region_condition";
        }
        else if (records[i].regionId != "" || records[i].visitSerial != 0) return "unexpected_region_condition";
        payload += StrLen(records[i].questId) + StrLen(records[i].objectiveId) + StrLen(records[i].regionId);
        for (j = 0; j < i; j += 1)
            if (records[i].objectiveId == records[j].objectiveId) return "duplicate_deferral";
    }
    for (i = 0; i < visits.Size(); i += 1)
    {
        if (StrLen(visits[i].regionId) < 1 || StrLen(visits[i].regionId) > 1024 || visits[i].visitSerial <= 0) return "invalid_visit_history";
        payload += StrLen(visits[i].regionId);
        for (j = 0; j < i; j += 1)
            if (visits[i].regionId == visits[j].regionId) return "duplicate_visit_history";
    }
    for (i = 0; i < records.Size(); i += 1)
    {
        if (records[i].condition != "next_region_visit") continue;
        recordedVisit = false;
        for (j = 0; j < visits.Size(); j += 1)
            if (visits[j].regionId == records[i].regionId && visits[j].visitSerial >= records[i].visitSerial) recordedVisit = true;
        if (!recordedVisit) return "saved_region_history_missing";
    }
    if (payload > 262144) return "deferral_payload_bound";
    return "";
}
function traveler_planner_region_deferred(record : TravelerPlannerDeferredRecord, visits : array<TravelerPlannerDeferredVisit>) : bool
{
    var i : int;
    if (record.condition != "next_region_visit") return false;
    for (i = 0; i < visits.Size(); i += 1)
        if (visits[i].regionId == record.regionId && visits[i].visitSerial > record.visitSerial) return false;
    return true;
}

@wrapMethod(CR4Game)
function TravelerPlannerCheckpointResetOwned() : void
{
    wrappedMethod();
    travelerPlannerDeferredSchema = 0; travelerPlannerDeferredRevision = 0;
    travelerPlannerDeferredRecords.Clear(); travelerPlannerDeferredVisits.Clear();
}
@addMethod(CR4Game)
function TravelerPlannerDeferredValidate() : string
{
    if (travelerPlannerDeferredSchema == 0)
    {
        if (travelerPlannerDeferredRevision != 0 || travelerPlannerDeferredRecords.Size() != 0 || travelerPlannerDeferredVisits.Size() != 0) return "uninitialized_deferral_state";
        return "";
    }
    if (travelerPlannerDeferredSchema != 1 || travelerPlannerDeferredRevision <= 0) return "unsupported_deferral_state";
    if (travelerPlannerDeferredRevision > travelerPlannerCheckpointRevision) return "invalid_deferral_revision";
    return traveler_planner_deferred_valid(travelerPlannerDeferredRecords, travelerPlannerDeferredVisits);
}
@addMethod(CR4Game)
function TravelerPlannerReadDeferrals(loadSerial : int, checkpointRevision : int) : TravelerPlannerDeferredSnapshot
{
    var result : TravelerPlannerDeferredSnapshot;
    var checkpoint : TravelerPlannerCheckpointState;
    var i : int;
    result.schemaVersion = 1; result.loadSerial = loadSerial; result.checkpointRevision = checkpointRevision;
    result.deferralRevision = travelerPlannerDeferredRevision;
    checkpoint = TravelerPlannerCheckpointRead();
    if (!checkpoint.success) result.reason = checkpoint.reason;
    else if (!TravelerPlannerCheckpointCurrent(loadSerial, checkpointRevision)) result.reason = "stale_checkpoint";
    else result.reason = TravelerPlannerDeferredValidate();
    if (result.reason != "") return result;
    result.runKey = checkpoint.runKey; result.branchKey = checkpoint.branchKey;
    for (i = 0; i < travelerPlannerDeferredRecords.Size(); i += 1) result.records.PushBack(travelerPlannerDeferredRecords[i]);
    for (i = 0; i < travelerPlannerDeferredVisits.Size(); i += 1) result.visitHistory.PushBack(travelerPlannerDeferredVisits[i]);
    if (!TravelerPlannerCheckpointCurrent(loadSerial, checkpointRevision) || travelerPlannerDeferredRevision != result.deferralRevision)
    { result.reason = "context_changed"; result.records.Clear(); result.visitHistory.Clear(); return result; }
    result.success = true;
    return result;
}
@addMethod(CR4MapMenu)
function TravelerPlannerDeferredBegin(token : int, owner : string, generation : int) : bool
{
    var before : int;
    if (token <= 0 || token <= travelerPlannerDeferredLastRequest) return false;
    before = travelerPlannerDeferredLastRequest;
    if (!TravelerManualSelectionBrowserCurrent(owner, generation)) return false;
    if (travelerPlannerDeferredLastRequest != before || token <= travelerPlannerDeferredLastRequest) return false;
    travelerPlannerDeferredLastRequest = token; travelerPlannerDeferredRequestActive = true;
    return true;
}
@addMethod(CR4MapMenu)
function TravelerPlannerDeferredCurrent(token : int, owner : string, generation : int) : bool
{
    return token > 0 && token == travelerPlannerDeferredLastRequest && travelerPlannerDeferredRequestActive && travelerJournalBrowserActive && travelerJournalBrowserOwner == owner && travelerJournalBrowserGeneration == generation;
}
@addMethod(CR4MapMenu)
function TravelerPlannerDeferredNativeCurrent(token : int, owner : string, generation : int, gui : CR4GuiManager, world : CWorld, journal : CWitcherJournalManager) : bool
{
    return TravelerPlannerDeferredCurrent(token, owner, generation) && travelerJournalBrowserGUI == gui && travelerJournalBrowserWorld == world && travelerJournalBrowserJournal == journal;
}
@addMethod(CR4MapMenu)
function TravelerPlannerCancelDeferral(token : int) : void
{
    if (token == travelerPlannerDeferredLastRequest) travelerPlannerDeferredRequestActive = false;
}
@addMethod(CR4Game)
function TravelerPlannerDeferredReceipt(operation : string, token : int, reason : string) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_DEFERRAL|schema=1|operation=" + operation + "|request=" + token + "|load=" + travelerPlannerCheckpointLoadSerial + "|checkpoint_revision=" + travelerPlannerCheckpointRevision + "|deferral_revision=" + travelerPlannerDeferredRevision + "|count=" + travelerPlannerDeferredRecords.Size() + "|reason=" + reason + "|dependency_coverage=unknown|navigation=false|disk_durability=unverified");
}
@addMethod(CR4Game)
function TravelerPlannerChangeDeferral(mapMenu : CR4MapMenu, owner : string, generation : int, loadSerial : int, checkpointRevision : int, deferralRevision : int, token : int, questId : string, objectiveId : string, condition : string, restore : bool, optional bridgeContext : string) : string
{
    var reason : string;
    var gui : CR4GuiManager;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var player : CR4Player;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var selection : TravelerManualSelectionResult;
    var candidate, retained : array<TravelerPlannerDeferredRecord>;
    var record : TravelerPlannerDeferredRecord;
    var regionVisit, regionCheck : TravelerPlannerDeferredVisit;
    var objective : CJournalQuestObjective;
    var nativeQuest, parentQuest : CJournalQuest;
    var resolved : CJournalBase;
    var i, at, playerLevel : int;
    var ngplus, resumeLevels : bool;
    resumeLevels = !restore && condition == "resume_levels";
    if (!mapMenu || !mapMenu.TravelerPlannerDeferredBegin(token, owner, generation))
    { TravelerPlannerDeferredReceipt("rejected", token, "stale_or_foreign_request"); return "stale_or_foreign_request"; }
    if (theGame != this || !thePlayer || !TravelerPlannerCheckpointCurrent(loadSerial, checkpointRevision)) reason = "stale_checkpoint";
    if (reason == "") reason = TravelerPlannerCheckpointValidate();
    if (reason == "uninitialized") reason = "";
    if (reason == "" && travelerPlannerCheckpointModeBoundary) reason = "mode_boundary_requires_new_list";
    if (reason == "") reason = TravelerPlannerDeferredValidate();
    if (reason == "" && deferralRevision != travelerPlannerDeferredRevision) reason = "stale_deferral_revision";
    if (reason == "" && (checkpointRevision >= 2147483647 || deferralRevision >= 2147483647)) reason = "revision_exhausted";
    if (reason == "" && !resumeLevels && !traveler_manual_selection_identity(questId, objectiveId)) reason = "invalid_identity";
    if (reason == "" && !restore && !resumeLevels && condition != "manual" && condition != "next_level" && condition != "next_region_visit") reason = "invalid_condition";
    at = -1;
    for (i = 0; i < travelerPlannerDeferredRecords.Size() && reason == ""; i += 1)
    {
        record = travelerPlannerDeferredRecords[i];
        if (record.questId == questId && record.objectiveId == objectiveId) at = i;
        else candidate.PushBack(record);
    }
    if (reason == "" && restore && at < 0) reason = "not_deferred";
    if (reason == "" && !restore && !resumeLevels && at < 0 && travelerPlannerDeferredRecords.Size() >= 64) reason = "deferral_capacity";
    if (reason == "")
    {
        gui = GetGuiManager(); world = GetWorld(); journal = GetJournalManager(); player = thePlayer;
        if (!gui || !world || !journal || !player || traveler_manual_selection_find_map(gui) != mapMenu) reason = "native_context_changed";
    }
    if (reason == "" && resumeLevels)
    {
        if (questId != "" || objectiveId != "") reason = "invalid_resume_request";
        playerLevel = player.GetLevel();
        if (playerLevel < 1 || playerLevel > 1000) reason = "invalid_player_level";
        for (i = 0; i < candidate.Size(); i += 1)
            if (candidate[i].condition != "next_level" || candidate[i].level >= playerLevel) retained.PushBack(candidate[i]);
        if (reason == "" && retained.Size() == candidate.Size()) reason = "no_return_condition_met";
        candidate = retained;
    }
    if (reason == "" && !restore && !resumeLevels)
    {
        pair.questId = questId; pair.objectiveId = objectiveId; pairs.PushBack(pair);
        selection = traveler_manual_selection_resolve(journal, pairs);
        if (!selection.success) reason = selection.reason;
        else if (selection.rows.Size() != 1 || !selection.rows[0].resolved || !selection.rows[0].available) reason = "activity_not_available";
        else
        {
            objective = selection.rows[0].objective; nativeQuest = selection.rows[0].nativeQuest;
            if (objective.IsMutuallyExclusive()) reason = "choice_required";
            playerLevel = player.GetLevel();
            if (playerLevel < 1 || playerLevel > 1000) reason = "invalid_player_level";
            record.questId = questId; record.objectiveId = objectiveId; record.condition = condition;
            record.level = playerLevel; record.regionId = ""; record.visitSerial = 0;
            if (condition == "next_region_visit")
            {
                regionVisit = TravelerPlannerDeferredRegion(objective);
                if (regionVisit.visitSerial <= 0) reason = "verified_region_visit_required";
                else { record.regionId = regionVisit.regionId; record.visitSerial = regionVisit.visitSerial; }
            }
            if (at < 0) candidate.PushBack(record);
            else candidate.Insert(at, record);
        }
    }
    if (reason == "") reason = traveler_planner_deferred_valid(candidate, travelerPlannerDeferredVisits);
    if (reason == "")
    {
        ngplus = FactsQuerySum("NewGamePlus") > 0;
        if (travelerPlannerCheckpointSchema == 1 && ngplus != travelerPlannerCheckpointNewGamePlus) reason = "mode_boundary_requires_new_list";
        if (!restore && !resumeLevels)
        {
            resolved = journal.GetEntryByTag(objective.GetUniqueScriptTag()); parentQuest = objective.GetParentQuest();
            if (!resolved || resolved.guid != objective.guid || !parentQuest || parentQuest.guid != nativeQuest.guid || journal.GetEntryStatus(objective) != selection.rows[0].objectiveStatus || journal.GetEntryStatus(nativeQuest) != selection.rows[0].questStatus || objective.IsMutuallyExclusive()) reason = "journal_changed";
        }
        if (!restore && (thePlayer != player || player.GetLevel() != playerLevel)) reason = "player_changed";
        if (reason == "" && !restore && !resumeLevels && condition == "next_region_visit")
        {
            regionCheck = TravelerPlannerDeferredRegion(objective);
            if (regionCheck.regionId != regionVisit.regionId || regionCheck.visitSerial != regionVisit.visitSerial) reason = "native_region_changed";
        }
        if (GetGuiManager() != gui || GetWorld() != world || GetJournalManager() != journal || !mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) reason = "native_context_changed";
    }
    // All native getters precede pure checkpoint, component and map-intent CAS.
    if (reason == "" && (!TravelerPlannerCheckpointCurrent(loadSerial, checkpointRevision) || travelerPlannerDeferredRevision != deferralRevision || !mapMenu.TravelerPlannerDeferredNativeCurrent(token, owner, generation, gui, world, journal) || thePlayer != player)) reason = "context_changed";
    if (reason == "" && bridgeContext != "" && !mapMenu.TravelerDeferralBridgeIntent(token, bridgeContext)) reason = "context_changed";
    if (reason == "")
    {
        if (travelerPlannerCheckpointSchema == 0) travelerPlannerCheckpointPreferences = traveler_planner_run_preferences_default();
        travelerPlannerCheckpointSchema = 1; travelerPlannerCheckpointNewGamePlus = ngplus;
        travelerPlannerDeferredSchema = 1; travelerPlannerDeferredRecords = candidate;
        travelerPlannerDeferredRevision += 1; travelerPlannerCheckpointRevision += 1;
    }
    mapMenu.TravelerPlannerCancelDeferral(token);
    if (resumeLevels) TravelerPlannerDeferredReceipt("resume_levels", token, reason);
    else if (restore) TravelerPlannerDeferredReceipt("restore", token, reason);
    else TravelerPlannerDeferredReceipt("defer", token, reason);
    return reason;
}

// Explicit fresh-level reconciliation; read itself never writes. Higher level
// retires only owned next_level rules. Manual and unknown region rules stay.
@addMethod(CR4Game)
function TravelerPlannerResumeLevelDeferrals(mapMenu : CR4MapMenu, owner : string, generation : int, loadSerial : int, checkpointRevision : int, deferralRevision : int, token : int) : string
{
    return TravelerPlannerChangeDeferral(mapMenu, owner, generation, loadSerial, checkpointRevision, deferralRevision, token, "", "", "resume_levels", false);
}

// Isolated same-GUI-lifetime manual membership prototype. No saved fields,
// save/journal/tracking writes, route geometry or prerequisite inference.
// Runtime epoch is not a detected playthrough/save ID. Lifecycle invalidation
// retains internal old pairs but hides them until an explicit new empty epoch.
struct TravelerManualSelectionPair
{
    var questId : string;
    var objectiveId : string;
}
struct TravelerManualSelectionRow
{
    var questId : string;
    var objectiveId : string;
    var objectiveState : string;
    var questState : string;
    var completed : bool;
    var available : bool;
    var resolved : bool;
    var nativeQuest : CJournalQuest;
    var objective : CJournalQuestObjective;
    var questStatus, objectiveStatus : EJournalStatus;
    var questMatches, objectiveMatches : int;
}
struct TravelerManualSelectionResult
{
    var success : bool;
    var reason : string;
    var runtimeEpoch, revision, visited, localMs : int;
    var rows : array<TravelerManualSelectionRow>;
}
@addField(CR4GuiManager)
private var travelerManualSelectionPairs : array<TravelerManualSelectionPair>;
@addField(CR4GuiManager)
private var travelerManualSelectionEpoch : int;
@addField(CR4GuiManager)
private var travelerManualSelectionRevision : int;
@addField(CR4GuiManager)
private var travelerManualSelectionActive : bool;
@addField(CR4GuiManager)
private var travelerManualSelectionWorld : CWorld;
@addField(CR4GuiManager)
private var travelerManualSelectionJournal : CWitcherJournalManager;

@addMethod(CR4MapMenu)
function TravelerManualSelectionBrowserCurrent(owner : string, generation : int) : bool
{
    var game : CR4Game;
    var gui : CR4GuiManager;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    game = theGame;
    if (!game) return false;
    gui = game.GetGuiManager();
    world = game.GetWorld();
    journal = game.GetJournalManager();
    return theGame == game && travelerJournalBrowserActive && owner == travelerJournalBrowserOwner && generation > 0 && generation == travelerJournalBrowserGeneration && gui == travelerJournalBrowserGUI && world == travelerJournalBrowserWorld && journal == travelerJournalBrowserJournal;
}

function traveler_manual_selection_identity(questId : string, objectiveId : string) : bool
{
    return StrLen(questId) >= 7 && StrLen(questId) <= 1030 && StrMid(questId, 0, 6) == "quest:" && StrLen(objectiveId) >= 9 && StrLen(objectiveId) <= 1032 && StrMid(objectiveId, 0, 8) == "journal:" && StrMid(questId, 6, StrLen(questId)) != StrMid(objectiveId, 8, StrLen(objectiveId));
}
function traveler_manual_selection_state(status : EJournalStatus) : string
{
    if (status == JS_Active) return "active";
    if (status == JS_Success) return "completed";
    if (status == JS_Failed) return "failed";
    if (status == JS_Inactive) return "unrevealed";
    return "unknown";
}
function traveler_manual_selection_clock(started : int) : string
{
    var now : int;
    if (!theGame) return "no_session";
    now = theGame.GetLocalTimeAsMilliseconds();
    if (started < 0 || now < started) return "invalid_clock";
    if (now - started > 25) return "time_budget";
    return "";
}

// One bounded native enumeration resolves all requested pairs. No repeated full
// journal query per stop, no cached completion, and no localization-cache reads.
function traveler_manual_selection_resolve(journal : CWitcherJournalManager, pairs : array<TravelerManualSelectionPair>) : TravelerManualSelectionResult
{
    var result : TravelerManualSelectionResult;
    var activated : array<CJournalBase>;
    var nativeQuest : CJournalQuest;
    var phase : CJournalQuestPhase;
    var objective : CJournalQuestObjective;
    var parentQuest : CJournalQuest;
    var childEntry, resolved : CJournalBase;
    var row : TravelerManualSelectionRow;
    var tag : string;
    var started, countBefore, i, j, k, n, children, phaseChildren, objectiveCount : int;
    if (!theGame || !journal) { result.reason = "no_session"; return result; }
    if (pairs.Size() > 64) { result.reason = "selection_bound"; return result; }
    started = theGame.GetLocalTimeAsMilliseconds();
    result.reason = traveler_manual_selection_clock(started);
    if (result.reason != "") return result;
    for (i = 0; i < pairs.Size(); i += 1)
    {
        if (!traveler_manual_selection_identity(pairs[i].questId, pairs[i].objectiveId)) { result.reason = "invalid_identity"; return result; }
        row.questId = pairs[i].questId;
        row.objectiveId = pairs[i].objectiveId;
        row.objectiveState = "unrevealed";
        row.questState = "unrevealed";
        row.completed = row.available = row.resolved = false;
        row.nativeQuest = NULL;
        row.objective = NULL;
        row.questMatches = row.objectiveMatches = 0;
        result.rows.PushBack(row);
    }
    countBefore = journal.GetNumberOfActivatedOfType('CJournalQuest');
    if (countBefore < 0 || countBefore > 256) { result.reason = "quest_bound"; result.rows.Clear(); return result; }
    journal.GetActivatedOfType('CJournalQuest', activated);
    if (activated.Size() != countBefore) { result.reason = "partial_quest_query"; result.rows.Clear(); return result; }
    for (i = 0; i < activated.Size() && result.reason == ""; i += 1)
    {
        result.reason = traveler_manual_selection_clock(started);
        if (result.reason != "") break;
        nativeQuest = (CJournalQuest)activated[i];
        if (!nativeQuest) { result.reason = "invalid_quest"; break; }
        tag = NameToString(nativeQuest.GetUniqueScriptTag());
        for (n = 0; n < pairs.Size(); n += 1)
        {
            if (tag == StrMid(pairs[n].objectiveId, 8, StrLen(pairs[n].objectiveId))) { result.reason = "duplicate_identity"; break; }
            if ("quest:" + tag == pairs[n].questId) { result.rows[n].questMatches += 1; result.rows[n].nativeQuest = nativeQuest; }
        }
        children = nativeQuest.GetNumChildren();
        if (children < 0 || children > 256) { result.reason = "hierarchy_bound"; break; }
        for (j = 0; j < children && result.reason == ""; j += 1)
        {
            result.visited += 1;
            if (result.visited > 8192) { result.reason = "visit_bound"; break; }
            result.reason = traveler_manual_selection_clock(started);
            if (result.reason != "") break;
            childEntry = nativeQuest.GetChild(j);
            if (!childEntry) { result.reason = "invalid_hierarchy"; break; }
            phase = (CJournalQuestPhase)childEntry;
            if (!phase) continue;
            phaseChildren = phase.GetNumChildren();
            if (phaseChildren < 0 || phaseChildren > 512) { result.reason = "hierarchy_bound"; break; }
            for (k = 0; k < phaseChildren && result.reason == ""; k += 1)
            {
                result.visited += 1;
                if (result.visited > 8192) { result.reason = "visit_bound"; break; }
                result.reason = traveler_manual_selection_clock(started);
                if (result.reason != "") break;
                objective = (CJournalQuestObjective)phase.GetChild(k);
                if (!objective) { result.reason = "invalid_hierarchy"; break; }
                objectiveCount += 1;
                if (objectiveCount > 4096) { result.reason = "objective_bound"; break; }
                tag = NameToString(objective.GetUniqueScriptTag());
                for (n = 0; n < pairs.Size(); n += 1)
                {
                    if (tag == StrMid(pairs[n].questId, 6, StrLen(pairs[n].questId))) { result.reason = "duplicate_identity"; break; }
                    if ("journal:" + tag == pairs[n].objectiveId) { result.rows[n].objectiveMatches += 1; result.rows[n].objective = objective; }
                }
            }
        }
    }
    for (i = 0; i < result.rows.Size() && result.reason == ""; i += 1)
    {
        result.reason = traveler_manual_selection_clock(started);
        if (result.reason != "") break;
        if (result.rows[i].questMatches > 1 || result.rows[i].objectiveMatches > 1) { result.reason = "duplicate_identity"; break; }
        nativeQuest = result.rows[i].nativeQuest;
        objective = result.rows[i].objective;
        if (objective && !nativeQuest) { result.reason = "parent_mismatch"; break; }
        if (!nativeQuest || !objective) continue;
        resolved = journal.GetEntryByTag(nativeQuest.GetUniqueScriptTag());
        if (!resolved || resolved.guid != nativeQuest.guid) { result.reason = "identity_mismatch"; break; }
        resolved = journal.GetEntryByTag(objective.GetUniqueScriptTag());
        if (!resolved || resolved.guid != objective.guid) { result.reason = "identity_mismatch"; break; }
        parentQuest = objective.GetParentQuest();
        if (!parentQuest || parentQuest.guid != nativeQuest.guid) { result.reason = "parent_mismatch"; break; }
        result.rows[i].questStatus = journal.GetEntryStatus(nativeQuest);
        result.rows[i].objectiveStatus = journal.GetEntryStatus(objective);
        result.rows[i].questState = traveler_manual_selection_state(result.rows[i].questStatus);
        result.rows[i].objectiveState = traveler_manual_selection_state(result.rows[i].objectiveStatus);
        if (result.rows[i].questState == "unknown" || result.rows[i].objectiveState == "unknown") { result.reason = "unsupported_status"; break; }
        result.rows[i].resolved = result.rows[i].questState != "unrevealed" && result.rows[i].objectiveState != "unrevealed";
        result.rows[i].completed = result.rows[i].resolved && result.rows[i].objectiveStatus == JS_Success;
        result.rows[i].available = result.rows[i].questStatus == JS_Active && result.rows[i].objectiveStatus == JS_Active;
    }
    if (result.reason == "" && (!theGame || theGame.GetJournalManager() != journal)) result.reason = "session_changed";
    if (result.reason == "" && journal.GetNumberOfActivatedOfType('CJournalQuest') != countBefore) result.reason = "journal_changed";
    for (i = 0; i < result.rows.Size() && result.reason == ""; i += 1)
    {
        nativeQuest = result.rows[i].nativeQuest;
        objective = result.rows[i].objective;
        if (!nativeQuest || !objective) continue;
        resolved = journal.GetEntryByTag(nativeQuest.GetUniqueScriptTag());
        if (!resolved || resolved.guid != nativeQuest.guid) { result.reason = "journal_changed"; break; }
        resolved = journal.GetEntryByTag(objective.GetUniqueScriptTag());
        parentQuest = objective.GetParentQuest();
        if (!resolved || resolved.guid != objective.guid || NameToString(nativeQuest.GetUniqueScriptTag()) != StrMid(pairs[i].questId, 6, StrLen(pairs[i].questId)) || NameToString(objective.GetUniqueScriptTag()) != StrMid(pairs[i].objectiveId, 8, StrLen(pairs[i].objectiveId)) || !parentQuest || parentQuest.guid != nativeQuest.guid || journal.GetEntryStatus(nativeQuest) != result.rows[i].questStatus || journal.GetEntryStatus(objective) != result.rows[i].objectiveStatus) result.reason = "journal_changed";
    }
    if (result.reason == "") result.reason = traveler_manual_selection_clock(started);
    if (theGame)
    {
        result.localMs = theGame.GetLocalTimeAsMilliseconds() - started;
        if (result.reason == "" && result.localMs < 0) result.reason = "invalid_clock";
        if (result.reason == "" && result.localMs > 25) result.reason = "time_budget";
    }
    result.success = result.reason == "";
    if (!result.success) result.rows.Clear();
    return result;
}

@addMethod(CR4GuiManager)
function TravelerManualSelectionReceipt(operation : string, token : int, reason : string) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_SELECTION|schema=1|operation=" + operation + "|request=" + token + "|epoch=" + travelerManualSelectionEpoch + "|revision=" + travelerManualSelectionRevision + "|active=" + travelerManualSelectionActive + "|count=" + travelerManualSelectionPairs.Size() + "|reason=" + reason + "|dependencies=unknown|navigation=false");
}
@addMethod(CR4GuiManager)
function TravelerManualSelectionInvalidate(reason : string) : void
{
    travelerManualSelectionActive = false;
    travelerManualSelectionWorld = NULL;
    travelerManualSelectionJournal = NULL;
    if (travelerManualSelectionRevision < 2147483647) travelerManualSelectionRevision += 1;
    TravelerManualSelectionReceipt("invalidate", 0, reason);
}
@addMethod(CR4GuiManager)
function TravelerManualSelectionCheck(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, activeRequired : bool) : string
{
    if (token <= 0) return "invalid_request";
    if (!theGame || !thePlayer || theGame.GetGuiManager() != this || !mapMenu || !mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) return "browser_not_bound";
    if (epoch != travelerManualSelectionEpoch || revision != travelerManualSelectionRevision) return "stale_revision";
    if (travelerManualSelectionActive && (theGame.GetWorld() != travelerManualSelectionWorld || theGame.GetJournalManager() != travelerManualSelectionJournal))
    {
        TravelerManualSelectionInvalidate("native_context_changed");
        return "context_changed";
    }
    if (activeRequired && !travelerManualSelectionActive) return "selection_invalidated";
    // Native getters can trigger a lifecycle/reentrant edit; compare CAS again.
    if (epoch != travelerManualSelectionEpoch || revision != travelerManualSelectionRevision) return "stale_revision";
    return "";
}
@addMethod(CR4GuiManager)
function TravelerManualSelectionBeginEmpty(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, optional bridgeContext : string) : string
{
    var reason : string;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, false);
    if (reason == "" && travelerManualSelectionActive && travelerManualSelectionPairs.Size() > 0) reason = "selection_not_empty";
    if (reason == "" && (travelerManualSelectionEpoch >= 2147483647 || travelerManualSelectionRevision >= 2147483647)) reason = "revision_exhausted";
    if (reason == "")
    {
        world = theGame.GetWorld();
        journal = theGame.GetJournalManager();
        reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, false);
        if (reason == "" && (!world || !journal)) reason = "no_native_context";
    }
    // Pure optional bridge fence. Empty default preserves every original caller.
    if (reason == "" && bridgeContext != "" && !mapMenu.TravelerManualBridgeIntentMatches(token, bridgeContext)) reason = "intent_changed";
    if (reason == "")
    {
        travelerManualSelectionPairs.Clear();
        travelerManualSelectionEpoch += 1;
        travelerManualSelectionRevision += 1;
        travelerManualSelectionWorld = world;
        travelerManualSelectionJournal = journal;
        travelerManualSelectionActive = true;
    }
    TravelerManualSelectionReceipt("begin_empty", token, reason);
    return reason;
}
@addMethod(CR4GuiManager)
function TravelerManualSelectionRead(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int) : TravelerManualSelectionResult
{
    var result : TravelerManualSelectionResult;
    var i, resolvedCount, completedCount, availableCount : int;
    result.reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);
    if (result.reason == "") result = traveler_manual_selection_resolve(travelerManualSelectionJournal, travelerManualSelectionPairs);
    if (result.reason == "") result.reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);
    result.runtimeEpoch = travelerManualSelectionEpoch;
    result.revision = travelerManualSelectionRevision;
    result.success = result.reason == "";
    if (!result.success) result.rows.Clear();
    resolvedCount = completedCount = availableCount = -1;
    if (result.success)
    {
        resolvedCount = completedCount = availableCount = 0;
        for (i = 0; i < result.rows.Size(); i += 1)
        {
            if (result.rows[i].resolved) resolvedCount += 1;
            if (result.rows[i].completed) completedCount += 1;
            if (result.rows[i].available) availableCount += 1;
        }
    }
    LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_SELECTION|schema=1|operation=read|request=" + token + "|epoch=" + travelerManualSelectionEpoch + "|revision=" + travelerManualSelectionRevision + "|active=" + travelerManualSelectionActive + "|count=" + travelerManualSelectionPairs.Size() + "|reason=" + result.reason + "|resolved=" + resolvedCount + "|completed=" + completedCount + "|available=" + availableCount + "|visited=" + result.visited + "|local_ms=" + result.localMs + "|dependencies=unknown|navigation=false");
    return result;
}
@addMethod(CR4GuiManager)
function TravelerManualSelectionAdd(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, questId : string, objectiveId : string, optional bridgeContext : string) : string
{
    var reason : string;
    var i : int;
    var pair : TravelerManualSelectionPair;
    var candidates : array<TravelerManualSelectionPair>;
    var resolved : TravelerManualSelectionResult;
    reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);
    if (reason == "" && !traveler_manual_selection_identity(questId, objectiveId)) reason = "invalid_identity";
    if (reason == "" && (travelerManualSelectionPairs.Size() >= 64 || travelerManualSelectionRevision >= 2147483647)) reason = "selection_bound";
    for (i = 0; i < travelerManualSelectionPairs.Size() && reason == ""; i += 1)
        if (travelerManualSelectionPairs[i].objectiveId == objectiveId) reason = "duplicate_stop";
    if (reason == "")
    {
        pair.questId = questId;
        pair.objectiveId = objectiveId;
        candidates.PushBack(pair);
        resolved = traveler_manual_selection_resolve(travelerManualSelectionJournal, candidates);
        reason = resolved.reason;
        if (reason == "" && (resolved.rows.Size() != 1 || !resolved.rows[0].resolved || (!resolved.rows[0].available && !resolved.rows[0].completed))) reason = "unavailable_stop";
    }
    if (reason == "") reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);
    // Pure optional bridge fence. Empty default preserves every original caller.
    if (reason == "" && bridgeContext != "" && !mapMenu.TravelerManualBridgeIntentMatches(token, bridgeContext)) reason = "intent_changed";
    if (reason == "") { travelerManualSelectionPairs.PushBack(pair); travelerManualSelectionRevision += 1; }
    TravelerManualSelectionReceipt("add", token, reason);
    return reason;
}
@addMethod(CR4GuiManager)
function TravelerManualSelectionRemove(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, questId : string, objectiveId : string, optional bridgeContext : string) : string
{
    var reason : string;
    var i, found : int;
    reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);
    found = -1;
    for (i = 0; i < travelerManualSelectionPairs.Size() && reason == ""; i += 1)
        if (travelerManualSelectionPairs[i].questId == questId && travelerManualSelectionPairs[i].objectiveId == objectiveId) found = i;
    if (reason == "" && found < 0) reason = "not_selected";
    if (reason == "" && travelerManualSelectionRevision >= 2147483647) reason = "revision_exhausted";
    // Pure optional bridge fence. Empty default preserves every original caller.
    if (reason == "" && bridgeContext != "" && !mapMenu.TravelerManualBridgeIntentMatches(token, bridgeContext)) reason = "intent_changed";
    if (reason == "") { travelerManualSelectionPairs.Erase(found); travelerManualSelectionRevision += 1; }
    TravelerManualSelectionReceipt("remove", token, reason);
    return reason;
}
@addMethod(CR4GuiManager)
function TravelerManualSelectionMove(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, questId : string, objectiveId : string, target : int, optional bridgeContext : string) : string
{
    var reason : string;
    var i, found : int;
    var pair : TravelerManualSelectionPair;
    reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);
    found = -1;
    for (i = 0; i < travelerManualSelectionPairs.Size() && reason == ""; i += 1)
        if (travelerManualSelectionPairs[i].questId == questId && travelerManualSelectionPairs[i].objectiveId == objectiveId) found = i;
    if (reason == "" && found < 0) reason = "not_selected";
    if (reason == "" && (target < 0 || target >= travelerManualSelectionPairs.Size())) reason = "invalid_target";
    if (reason == "" && travelerManualSelectionRevision >= 2147483647) reason = "revision_exhausted";
    // Pure optional bridge fence. Empty default preserves every original caller.
    if (reason == "" && bridgeContext != "" && !mapMenu.TravelerManualBridgeIntentMatches(token, bridgeContext)) reason = "intent_changed";
    if (reason == "")
    {
        pair = travelerManualSelectionPairs[found];
        travelerManualSelectionPairs.Erase(found);
        travelerManualSelectionPairs.Insert(target, pair);
        travelerManualSelectionRevision += 1;
    }
    TravelerManualSelectionReceipt("move_unverified", token, reason);
    return reason;
}

// Actual stock lifecycle signatures. Annotated function wrappers preserve the
// original events; isolated compiler/runtime must validate these hooks.
@wrapMethod(CR4GuiManager)
function OnGameStart(newOrRestored : bool) : void
{
    TravelerManualSelectionInvalidate("game_start");
    wrappedMethod(newOrRestored);
}
@wrapMethod(CR4GuiManager)
function OnWorldEnd() : void
{
    TravelerManualSelectionInvalidate("world_end");
    wrappedMethod();
}
@wrapMethod(CR4GuiManager)
function OnGameEnd() : void
{
    TravelerManualSelectionInvalidate("game_end");
    wrappedMethod();
}

@addMethod(CR4GuiManager)
function TravelerManualSelectionGetEpoch() : int { return travelerManualSelectionEpoch; }
@addMethod(CR4GuiManager)
function TravelerManualSelectionGetRevision() : int { return travelerManualSelectionRevision; }
@addMethod(CR4GuiManager)
function TravelerManualSelectionGetCount() : int { return travelerManualSelectionPairs.Size(); }
@addMethod(CR4MapMenu)
function TravelerManualSelectionGetOwner() : string { return travelerJournalBrowserOwner; }
@addMethod(CR4MapMenu)
function TravelerManualSelectionGetGeneration() : int { return travelerJournalBrowserGeneration; }

// Verification-only opt-in membership exercise. Requires an already open bound
// native browser and empty owned store. No menu/input/game/journal/save controls.
function traveler_manual_selection_find_map(gui : CR4GuiManager) : CR4MapMenu
{
    var cursor : CR4Menu;
    var mapMenu : CR4MapMenu;
    var i : int;
    if (gui)
    {
        cursor = gui.GetRootMenu();
        for (i = 0; i < 8; i += 1)
        {
            if (!cursor) break;
            mapMenu = (CR4MapMenu)cursor;
            if (mapMenu) return mapMenu;
            cursor = (CR4Menu)cursor.GetSubMenu();
        }
    }
    return mapMenu;
}
function traveler_manual_selection_probe_candidates(journal : CWitcherJournalManager) : array<TravelerManualSelectionPair>
{
    var candidates : array<TravelerManualSelectionPair>;
    var activated : array<CJournalBase>;
    var nativeQuest : CJournalQuest;
    var phase : CJournalQuestPhase;
    var objective : CJournalQuestObjective;
    var child : CJournalBase;
    var pair : TravelerManualSelectionPair;
    var status : EJournalStatus;
    var started, count, i, j, k, children, phaseChildren, visited : int;
    if (!theGame || !journal) return candidates;
    started = theGame.GetLocalTimeAsMilliseconds();
    count = journal.GetNumberOfActivatedOfType('CJournalQuest');
    if (count < 0 || count > 256) return candidates;
    journal.GetActivatedOfType('CJournalQuest', activated);
    if (activated.Size() != count) return candidates;
    for (i = 0; i < activated.Size(); i += 1)
    {
        if (traveler_manual_selection_clock(started) != "") return candidates;
        nativeQuest = (CJournalQuest)activated[i];
        if (!nativeQuest) return candidates;
        status = journal.GetEntryStatus(nativeQuest);
        if (status != JS_Active && status != JS_Success) continue;
        children = nativeQuest.GetNumChildren();
        if (children < 0 || children > 256) return candidates;
        for (j = 0; j < children; j += 1)
        {
            visited += 1;
            if (visited > 8192 || traveler_manual_selection_clock(started) != "") return candidates;
            child = nativeQuest.GetChild(j);
            if (!child) return candidates;
            phase = (CJournalQuestPhase)child;
            if (!phase) continue;
            phaseChildren = phase.GetNumChildren();
            if (phaseChildren < 0 || phaseChildren > 512) return candidates;
            for (k = 0; k < phaseChildren; k += 1)
            {
                visited += 1;
                if (visited > 8192 || traveler_manual_selection_clock(started) != "") return candidates;
                objective = (CJournalQuestObjective)phase.GetChild(k);
                if (!objective) return candidates;
                status = journal.GetEntryStatus(objective);
                if (status != JS_Success && !(status == JS_Active && journal.GetEntryStatus(nativeQuest) == JS_Active)) continue;
                pair.questId = "quest:" + NameToString(nativeQuest.GetUniqueScriptTag());
                pair.objectiveId = "journal:" + NameToString(objective.GetUniqueScriptTag());
                if (!traveler_manual_selection_identity(pair.questId, pair.objectiveId)) continue;
                candidates.PushBack(pair);
                if (candidates.Size() == 2) return candidates;
            }
        }
    }
    return candidates;
}

exec function traveler_probe_manual_selection(token : int)
{
    var gui : CR4GuiManager;
    var mapMenu : CR4MapMenu;
    var candidates : array<TravelerManualSelectionPair>;
    var readResult : TravelerManualSelectionResult;
    var owner, reason, cleanupReason : string;
    var generation, epoch, revision, i : int;
    var cleanupVerified, tested : bool;
    if (token <= 0) { LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE|schema=1|request=" + token + "|result=invalid_token|cleanup=false"); return; }
    if (!theGame || !thePlayer) { LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE|schema=1|request=" + token + "|result=no_session|cleanup=false"); return; }
    gui = theGame.GetGuiManager();
    mapMenu = traveler_manual_selection_find_map(gui);
    if (!gui || !mapMenu) { LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE|schema=1|request=" + token + "|result=map_unavailable|cleanup=false"); return; }
    owner = mapMenu.TravelerManualSelectionGetOwner();
    generation = mapMenu.TravelerManualSelectionGetGeneration();
    if (!mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) { LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE|schema=1|request=" + token + "|result=browser_not_bound|cleanup=false"); return; }
    if (gui.TravelerManualSelectionGetCount() != 0) { LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE|schema=1|request=" + token + "|result=selection_not_empty|cleanup=false"); return; }
    candidates = traveler_manual_selection_probe_candidates(theGame.GetJournalManager());
    if (candidates.Size() != 2) { LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE|schema=1|request=" + token + "|result=two_candidates_unavailable|cleanup=false"); return; }
    epoch = gui.TravelerManualSelectionGetEpoch();
    revision = gui.TravelerManualSelectionGetRevision();
    reason = gui.TravelerManualSelectionBeginEmpty(mapMenu, owner, generation, epoch, revision, token);
    epoch = gui.TravelerManualSelectionGetEpoch();
    for (i = 0; i < 2 && reason == ""; i += 1)
        reason = gui.TravelerManualSelectionAdd(mapMenu, owner, generation, epoch, gui.TravelerManualSelectionGetRevision(), token, candidates[i].questId, candidates[i].objectiveId);
    if (reason == "") reason = gui.TravelerManualSelectionMove(mapMenu, owner, generation, epoch, gui.TravelerManualSelectionGetRevision(), token, candidates[0].questId, candidates[0].objectiveId, 1);
    if (reason == "")
    {
        readResult = gui.TravelerManualSelectionRead(mapMenu, owner, generation, epoch, gui.TravelerManualSelectionGetRevision(), token);
        reason = readResult.reason;
        if (reason == "" && (readResult.rows.Size() != 2 || readResult.rows[0].questId != candidates[1].questId || readResult.rows[0].objectiveId != candidates[1].objectiveId || readResult.rows[1].questId != candidates[0].questId || readResult.rows[1].objectiveId != candidates[0].objectiveId)) reason = "order_mismatch";
        tested = reason == "";
    }
    // Only remove these exact owned pairs. A context change makes removal fail;
    // do not erase another session or claim successful cleanupVerified after invalidation.
    for (i = 0; i < 2; i += 1)
    {
        cleanupReason = gui.TravelerManualSelectionRemove(mapMenu, owner, generation, epoch, gui.TravelerManualSelectionGetRevision(), token, candidates[i].questId, candidates[i].objectiveId);
        if (cleanupReason != "" && cleanupReason != "not_selected" && reason == "") reason = cleanupReason;
    }
    cleanupVerified = gui.TravelerManualSelectionGetCount() == 0 && gui.TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, gui.TravelerManualSelectionGetRevision(), token, true) == "";
    if (reason == "" && !cleanupVerified) reason = "cleanup_incomplete";
    if (reason == "") reason = "ok";
    LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE|schema=1|request=" + token + "|result=" + reason + "|tested=" + tested + "|cleanup=" + cleanupVerified + "|count=" + gui.TravelerManualSelectionGetCount() + "|epoch=" + gui.TravelerManualSelectionGetEpoch() + "|revision=" + gui.TravelerManualSelectionGetRevision() + "|dependencies=unknown|navigation=false");
}

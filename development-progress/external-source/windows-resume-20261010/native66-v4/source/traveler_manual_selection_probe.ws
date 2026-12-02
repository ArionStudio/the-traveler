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

// Multi-phase proof state is unsaved and contains only bounded owned string pairs.
// A hold intentionally retains two membership rows until explicit resume/cleanup.
// Different browser owner proves a newly allocated MapMenu binding, not a save ID.
@addField(CR4GuiManager)
private var travelerManualProbePairs : array<TravelerManualSelectionPair>;
@addField(CR4GuiManager)
private var travelerManualProbeToken : int;
@addField(CR4GuiManager)
private var travelerManualProbeLastToken : int;
@addField(CR4GuiManager)
private var travelerManualProbeEpoch : int;
@addField(CR4GuiManager)
private var travelerManualProbeRevision : int;
@addField(CR4GuiManager)
private var travelerManualProbeOwner : string;
@addField(CR4GuiManager)
private var travelerManualProbeActive : bool;
@addField(CR4GuiManager)
private var travelerManualProbeReady : bool;

@addMethod(CR4GuiManager)
function TravelerManualProbePhaseReceipt(operation : string, token : int, reason : string, rebound : bool, cleanupVerified : bool) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE_PHASE|schema=2|phase=" + operation + "|request=" + token + "|result=" + reason + "|held=" + travelerManualProbeActive + "|ready=" + travelerManualProbeReady + "|rebound=" + rebound + "|cleanup=" + cleanupVerified + "|count=" + TravelerManualSelectionGetCount() + "|epoch=" + TravelerManualSelectionGetEpoch() + "|revision=" + TravelerManualSelectionGetRevision() + "|expected_epoch=" + travelerManualProbeEpoch + "|expected_revision=" + travelerManualProbeRevision + "|dependencies=unknown|navigation=false");
}
@addMethod(CR4GuiManager)
function TravelerManualProbePhaseCheck(mapMenu : CR4MapMenu, token : int) : string
{
    if (token <= 0) return "invalid_token";
    if (!travelerManualProbeActive || token != travelerManualProbeToken) return "no_matching_hold";
    if (travelerManualProbePairs.Size() != 2) return "invalid_phase_state";
    if (!mapMenu) return "map_unavailable";
    return TravelerManualSelectionCheck(mapMenu, mapMenu.TravelerManualSelectionGetOwner(), mapMenu.TravelerManualSelectionGetGeneration(), travelerManualProbeEpoch, travelerManualProbeRevision, token, true);
}
@addMethod(CR4GuiManager)
function TravelerManualProbePhaseCleanup(mapMenu : CR4MapMenu, token : int) : string
{
    var reason : string;
    var i : int;
    reason = TravelerManualProbePhaseCheck(mapMenu, token);
    if (reason != "") return reason;
    // Never adopt a new revision or erase a foreign pair. Partial failed adds may
    // leave zero/one of these exact two pairs; not_selected is harmless here.
    for (i = 0; i < 2; i += 1)
    {
        reason = TravelerManualSelectionRemove(mapMenu, mapMenu.TravelerManualSelectionGetOwner(), mapMenu.TravelerManualSelectionGetGeneration(), travelerManualProbeEpoch, travelerManualProbeRevision, token, travelerManualProbePairs[i].questId, travelerManualProbePairs[i].objectiveId);
        if (reason != "" && reason != "not_selected") return reason;
        if (reason == "") travelerManualProbeRevision += 1;
    }
    reason = TravelerManualProbePhaseCheck(mapMenu, token);
    if (reason != "") return reason;
    if (TravelerManualSelectionGetCount() != 0) return "cleanup_incomplete";
    travelerManualProbeActive = false;
    travelerManualProbeReady = false;
    travelerManualProbePairs.Clear();
    return "";
}
@addMethod(CR4GuiManager)
function TravelerManualProbeHold(mapMenu : CR4MapMenu, token : int) : void
{
    var candidates : array<TravelerManualSelectionPair>;
    var readResult : TravelerManualSelectionResult;
    var owner, reason, cleanupReason : string;
    var generation, epoch, revision, i : int;
    var cleanupVerified : bool;
    if (token <= 0) reason = "invalid_token";
    else if (travelerManualProbeActive) reason = "phase_pending";
    else if (token <= travelerManualProbeLastToken) reason = "stale_hold_request";
    else if (!mapMenu) reason = "map_unavailable";
    if (reason == "")
    {
        owner = mapMenu.TravelerManualSelectionGetOwner();
        generation = mapMenu.TravelerManualSelectionGetGeneration();
        if (!mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) reason = "browser_not_bound";
        else if (TravelerManualSelectionGetCount() != 0) reason = "selection_not_empty";
    }
    if (reason == "")
    {
        candidates = traveler_manual_selection_probe_candidates(theGame.GetJournalManager());
        if (candidates.Size() != 2) reason = "two_candidates_unavailable";
    }
    if (reason == "")
    {
        epoch = TravelerManualSelectionGetEpoch();
        revision = TravelerManualSelectionGetRevision();
        reason = TravelerManualSelectionBeginEmpty(mapMenu, owner, generation, epoch, revision, token);
    }
    if (reason == "")
    {
        travelerManualProbePairs.Clear();
        for (i = 0; i < 2; i += 1) travelerManualProbePairs.PushBack(candidates[i]);
        travelerManualProbeEpoch = epoch + 1;
        travelerManualProbeRevision = revision + 1;
        travelerManualProbeToken = token;
        travelerManualProbeLastToken = token;
        travelerManualProbeOwner = owner;
        travelerManualProbeActive = true;
        travelerManualProbeReady = false;
        for (i = 0; i < 2 && reason == ""; i += 1)
        {
            reason = TravelerManualSelectionAdd(mapMenu, owner, generation, travelerManualProbeEpoch, travelerManualProbeRevision, token, candidates[i].questId, candidates[i].objectiveId);
            if (reason == "") travelerManualProbeRevision += 1;
        }
        if (reason == "")
        {
            reason = TravelerManualSelectionMove(mapMenu, owner, generation, travelerManualProbeEpoch, travelerManualProbeRevision, token, candidates[0].questId, candidates[0].objectiveId, 1);
            if (reason == "")
            {
                travelerManualProbeRevision += 1;
                travelerManualProbePairs.Clear();
                travelerManualProbePairs.PushBack(candidates[1]);
                travelerManualProbePairs.PushBack(candidates[0]);
            }
        }
        if (reason == "")
        {
            readResult = TravelerManualSelectionRead(mapMenu, owner, generation, travelerManualProbeEpoch, travelerManualProbeRevision, token);
            reason = readResult.reason;
            if (reason == "" && (readResult.rows.Size() != 2 || readResult.rows[0].questId != travelerManualProbePairs[0].questId || readResult.rows[0].objectiveId != travelerManualProbePairs[0].objectiveId || readResult.rows[1].questId != travelerManualProbePairs[1].questId || readResult.rows[1].objectiveId != travelerManualProbePairs[1].objectiveId)) reason = "order_mismatch";
            travelerManualProbeReady = reason == "";
        }
        if (reason != "")
        {
            cleanupReason = TravelerManualProbePhaseCleanup(mapMenu, token);
            cleanupVerified = cleanupReason == "";
        }
    }
    if (reason == "") reason = "ok";
    TravelerManualProbePhaseReceipt("hold", token, reason, false, cleanupVerified);
}
@addMethod(CR4GuiManager)
function TravelerManualProbeResume(mapMenu : CR4MapMenu, token : int) : void
{
    var reason : string;
    var readResult : TravelerManualSelectionResult;
    var rebound, cleanupVerified : bool;
    reason = TravelerManualProbePhaseCheck(mapMenu, token);
    if (reason == "" && !travelerManualProbeReady) reason = "hold_not_ready";
    if (reason == "")
    {
        rebound = mapMenu.TravelerManualSelectionGetOwner() != travelerManualProbeOwner;
        if (!rebound) reason = "map_reopen_unconfirmed";
    }
    if (reason == "")
    {
        readResult = TravelerManualSelectionRead(mapMenu, mapMenu.TravelerManualSelectionGetOwner(), mapMenu.TravelerManualSelectionGetGeneration(), travelerManualProbeEpoch, travelerManualProbeRevision, token);
        reason = readResult.reason;
        if (reason == "" && (readResult.rows.Size() != 2 || readResult.rows[0].questId != travelerManualProbePairs[0].questId || readResult.rows[0].objectiveId != travelerManualProbePairs[0].objectiveId || readResult.rows[1].questId != travelerManualProbePairs[1].questId || readResult.rows[1].objectiveId != travelerManualProbePairs[1].objectiveId)) reason = "order_mismatch";
        if (reason == "")
        {
            reason = TravelerManualProbePhaseCleanup(mapMenu, token);
            cleanupVerified = reason == "";
        }
    }
    if (reason == "") reason = "ok";
    TravelerManualProbePhaseReceipt("resume", token, reason, rebound, cleanupVerified);
}
function traveler_manual_probe_phase_dispatch(token : int, operation : int) : void
{
    var gui : CR4GuiManager;
    var mapMenu : CR4MapMenu;
    var reason : string;
    if (!theGame || !thePlayer) { LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE_PHASE|schema=2|phase=dispatch|request=" + token + "|result=no_session|cleanup=false"); return; }
    gui = theGame.GetGuiManager();
    if (!gui) { LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_PROBE_PHASE|schema=2|phase=dispatch|request=" + token + "|result=no_gui|cleanup=false"); return; }
    mapMenu = traveler_manual_selection_find_map(gui);
    if (operation == 0) gui.TravelerManualProbeHold(mapMenu, token);
    else if (operation == 1) gui.TravelerManualProbeResume(mapMenu, token);
    else if (operation == 2)
    {
        reason = gui.TravelerManualProbePhaseCleanup(mapMenu, token);
        gui.TravelerManualProbePhaseReceipt("cleanup", token, reason, false, reason == "");
    }
}
exec function traveler_probe_manual_selection_hold(token : int) { traveler_manual_probe_phase_dispatch(token, 0); }
exec function traveler_probe_manual_selection_resume(token : int) { traveler_manual_probe_phase_dispatch(token, 1); }
exec function traveler_probe_manual_selection_cleanup(token : int) { traveler_manual_probe_phase_dispatch(token, 2); }

// Explicit verification only, native activated-quest/phase-objective ordinals.
// No launch/selection/tracking/save/quest/navigation writes. No authored IDs guessed.
@addMethod(CR4MapMenu)
function TravelerEndpointProbeCommitCurrent(game : CR4Game, world : CWorld, journal : CWitcherJournalManager, owner : string, generation : int, loadSerial : int, revision : int) : bool
{
    if (!game) return false;
    return theGame == game && game.TravelerPlannerCheckpointCurrent(loadSerial, revision) && travelerJournalBrowserActive && travelerJournalBrowserOwner == owner && travelerJournalBrowserGeneration == generation && travelerJournalBrowserWorld == world && travelerJournalBrowserJournal == journal;
}
exec function traveler_probe_objective_endpoints(token : int, questOrdinal : int, objectiveOrdinal : int)
{
    var game : CR4Game;
    var gui : CR4GuiManager;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var mapMenu : CR4MapMenu;
    var checkpoint : TravelerPlannerCheckpointState;
    var activated : array<CJournalBase>;
    var nativeQuest : CJournalQuest;
    var phase : CJournalQuestPhase;
    var objective, phaseObjective : CJournalQuestObjective;
    var childEntry : CJournalBase;
    var endpointResult : TravelerObjectiveEndpointResult;
    var owner, context, reason : string;
    var generation, i, j, ordinal, questCount, childCount, phaseCount, visited, started : int;
    if (token <= 0 || questOrdinal < 0 || questOrdinal >= 256 || objectiveOrdinal < 0 || objectiveOrdinal >= 4096) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT|request=" + token + "|reason=invalid_request|success=false|count=0|ground_verified=false|navigation=false"); return; }
    if (!theGame || !thePlayer) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT|request=" + token + "|reason=no_session|success=false|count=0|ground_verified=false|navigation=false"); return; }
    game = theGame;
    reason = game.TravelerTestMapSafety();
    if (reason != "") { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT|request=" + token + "|reason=unsafe_session|success=false|count=0|ground_verified=false|navigation=false"); return; }
    started = game.GetLocalTimeAsMilliseconds();
    gui = game.GetGuiManager(); journal = game.GetJournalManager(); world = game.GetWorld();
    mapMenu = traveler_manual_selection_find_map(gui);
    if (!mapMenu || !journal) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT|request=" + token + "|reason=map_or_journal_unavailable|success=false|count=0|ground_verified=false|navigation=false"); return; }
    owner = mapMenu.TravelerManualSelectionGetOwner(); generation = mapMenu.TravelerManualSelectionGetGeneration();
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (!checkpoint.success || !mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) reason = "context_changed";
    questCount = journal.GetNumberOfActivatedOfType('CJournalQuest');
    if (questCount < 0 || questCount > 256 || questOrdinal >= questCount) reason = "quest_ordinal_unavailable";
    if (reason == "") journal.GetActivatedOfType('CJournalQuest', activated);
    if (reason == "" && activated.Size() != questCount) reason = "partial_quest_query";
    if (reason == "")
    {
        nativeQuest = (CJournalQuest)activated[questOrdinal];
        if (!nativeQuest) reason = "invalid_quest";
    }
    if (reason == "")
    {
        childCount = nativeQuest.GetNumChildren();
        if (childCount < 0 || childCount > 256) reason = "hierarchy_bound";
        for (i = 0; i < childCount && reason == "" && !objective; i += 1)
        {
            reason = traveler_manual_selection_clock(started);
            if (reason != "") break;
            childEntry = nativeQuest.GetChild(i);
            if (!childEntry) { reason = "invalid_hierarchy"; break; }
            phase = (CJournalQuestPhase)childEntry;
            if (!phase) continue;
            phaseCount = phase.GetNumChildren();
            if (phaseCount < 0 || phaseCount > 512) { reason = "hierarchy_bound"; break; }
            for (j = 0; j < phaseCount && reason == "" && !objective; j += 1)
            {
                visited += 1;
                if (visited > 4096) { reason = "visit_bound"; break; }
                childEntry = phase.GetChild(j);
                phaseObjective = (CJournalQuestObjective)childEntry;
                if (!phaseObjective) { reason = "invalid_hierarchy"; break; }
                if (ordinal == objectiveOrdinal) objective = phaseObjective;
                ordinal += 1;
            }
        }
        if (!objective && reason == "") reason = "objective_ordinal_unavailable";
    }
    if (reason == "")
    {
        context = owner + ":e:1:g:" + generation + ":catalogue";
        endpointResult = mapMenu.TravelerReadObjectiveEndpoints("quest:" + NameToString(nativeQuest.GetUniqueScriptTag()), "journal:" + NameToString(objective.GetUniqueScriptTag()), owner, generation, token, context, checkpoint.loadSerial, checkpoint.revision);
        reason = endpointResult.reason;
    }
    if (reason == "" && (theGame != game || game.GetJournalManager() != journal || game.TravelerTestMapSafety() != "" || !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision) || !mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation))) reason = "context_changed";
    if (reason == "") reason = traveler_manual_selection_clock(started);
    if (reason == "" && !mapMenu.TravelerEndpointProbeCommitCurrent(game, world, journal, owner, generation, checkpoint.loadSerial, checkpoint.revision)) reason = "context_changed";
    if (reason != "") { endpointResult.endpoints.Clear(); endpointResult.success = false; }
    LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT|schema=1|request=" + token + "|quest_ordinal=" + questOrdinal + "|objective_ordinal=" + objectiveOrdinal + "|reason=" + reason + "|kind=" + endpointResult.kind + "|success=" + endpointResult.success + "|count=" + endpointResult.endpoints.Size() + "|visited_pins=" + endpointResult.visitedPins + "|local_ms=" + endpointResult.localMs + "|catalogue_correlation_verified=false|ground_verified=false|navigation=false");
    for (i = 0; i < endpointResult.endpoints.Size(); i += 1)
        LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_POINT|request=" + token + "|index=" + i + "|kind=" + endpointResult.endpoints[i].kind + "|x=" + endpointResult.endpoints[i].position.X + "|y=" + endpointResult.endpoints[i].position.Y + "|z=" + endpointResult.endpoints[i].position.Z + "|authored_radius=" + endpointResult.endpoints[i].authoredRadius + "|native_radius=" + endpointResult.endpoints[i].radius + "|visible_radius=" + endpointResult.endpoints[i].visibleRadius + "|ground_verified=false");
}

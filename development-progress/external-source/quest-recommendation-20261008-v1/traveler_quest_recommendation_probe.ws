// Opt-in read-only verification. Exact opaque IDs; no tracking, game facts or saves.
@addMethod(CR4MapMenu)
function TravelerQuestRecommendationProbeCurrent(game : CR4Game, world : CWorld, journal : CWitcherJournalManager, owner : string, generation : int, loadSerial : int, revision : int) : bool
{
    if (!game) return false;
    return theGame == game && game.TravelerPlannerCheckpointCurrent(loadSerial, revision) && travelerJournalBrowserActive && travelerJournalBrowserOwner == owner && travelerJournalBrowserGeneration == generation && travelerJournalBrowserWorld == world && travelerJournalBrowserJournal == journal;
}
exec function traveler_probe_quest_recommendation(token : int, questId : string, objectiveId : string)
{
    var game : CR4Game;
    var gui : CR4GuiManager;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var mapMenu : CR4MapMenu;
    var checkpoint : TravelerPlannerCheckpointState;
    var recommendation : TravelerQuestRecommendation;
    var reason, owner : string;
    var generation : int;
    if (token <= 0 || !traveler_manual_selection_identity(questId, objectiveId)) reason = "invalid_request";
    else if (!theGame || !thePlayer) reason = "no_session";
    if (reason == "")
    {
        game = theGame;
        if (game.TravelerTestMapSafety() != "") reason = "unsafe_session";
    }
    if (reason == "")
    {
        gui = game.GetGuiManager(); world = game.GetWorld(); journal = game.GetJournalManager();
        mapMenu = traveler_manual_selection_find_map(gui);
        if (!mapMenu || !world || !journal) reason = "map_or_journal_unavailable";
    }
    if (reason == "")
    {
        owner = mapMenu.TravelerManualSelectionGetOwner(); generation = mapMenu.TravelerManualSelectionGetGeneration();
        checkpoint = game.TravelerPlannerCheckpointRead();
        if (!checkpoint.success) reason = "checkpoint_unavailable";
        else recommendation = mapMenu.TravelerReadQuestRecommendation(questId, objectiveId, owner, generation, checkpoint.loadSerial, checkpoint.revision);
        if (reason == "") reason = recommendation.reason;
    }
    if (reason == "")
    {
        if (game.TravelerTestMapSafety() != "" || game.GetGuiManager() != gui || game.GetJournalManager() != journal || game.GetWorld() != world) reason = "context_changed";
        if (reason == "" && !mapMenu.TravelerQuestRecommendationProbeCurrent(game, world, journal, owner, generation, checkpoint.loadSerial, checkpoint.revision)) reason = "context_changed";
    }
    if (reason != "") { recommendation.success = false; recommendation.known = false; recommendation.suggestedLevel = 0; recommendation.baseLevel = 0; }
    // Structural receipt only; opaque tags and native prose are deliberately not logged.
    LogChannel('TheTravelerProbe', "TRAVELER_QUEST_LEVEL|schema=1|request=" + token + "|reason=" + reason + "|success=" + recommendation.success + "|known=" + recommendation.known + "|scope=parent_quest|base_level=" + recommendation.baseLevel + "|suggested_level=" + recommendation.suggestedLevel + "|ngplus=" + recommendation.newGamePlus + "|matches=" + recommendation.matches + "|visited_rows=" + recommendation.visitedRows + "|local_ms=" + recommendation.localMs + "|activity_level_verified=false");
}

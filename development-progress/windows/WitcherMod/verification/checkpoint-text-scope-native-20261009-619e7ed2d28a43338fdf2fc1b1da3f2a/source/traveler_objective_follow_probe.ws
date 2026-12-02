// Opt-in read-only verification. Never follows, saves, loads or unlocks.
// Existing protected session token is required; status is not a UI/route proof.
@addMethod(CR4Game)
function TravelerObjectiveFollowProbeCurrent(sessionToken : int, world : CWorld) : bool
{
    return theGame == this && sessionToken > 0 && sessionToken == travelerCheckpointProbeSessionToken &&
        !travelerTestClosePrepared && travelerTestLockOwned && travelerTestPauseOwned &&
        travelerTestLockWorld == world && travelerTestPauseWorld == world;
}
exec function traveler_objective_follow_status(sessionToken : int, requestToken : int)
{
    var game : CR4Game;
    var world : CWorld;
    var gui : CR4GuiManager;
    var journal : CWitcherJournalManager;
    var trackedQuest, parentQuest : CJournalQuest;
    var objective : CJournalQuestObjective;
    var reason : string;
    var trackedPresent, highlightedPresent, parentMatches : bool;
    var questStatus, objectiveStatus : int;
    questStatus = -1;
    objectiveStatus = -1;
    game = theGame;
    if (requestToken <= 0 || !game) reason = "invalid_request_or_session";
    else reason = game.TravelerCheckpointProbeSafety(sessionToken);
    if (reason == "")
    {
        world = game.GetWorld();
        gui = game.GetGuiManager();
        journal = game.GetJournalManager();
        if (!world || !gui || !journal) reason = "native_context_unavailable";
        else
        {
            trackedQuest = journal.GetTrackedQuest();
            objective = journal.GetHighlightedObjective();
            if (trackedQuest) trackedPresent = true;
            if (objective) highlightedPresent = true;
            if (trackedQuest) questStatus = journal.GetEntryStatus(trackedQuest);
            if (objective)
            {
                objectiveStatus = journal.GetEntryStatus(objective);
                parentQuest = objective.GetParentQuest();
                if (trackedQuest && parentQuest) parentMatches = parentQuest.guid == trackedQuest.guid;
            }
            if (theGame != game || game.GetGuiManager() != gui || game.GetJournalManager() != journal || game.GetWorld() != world) reason = "native_context_changed";
            else reason = game.TravelerCheckpointProbeSafety(sessionToken);
            // Safety does not own GUI/journal identity. Re-read native references
            // after that boundary, then only pure protected ownership fields.
            if (reason == "" && (game.GetGuiManager() != gui || game.GetJournalManager() != journal || game.GetWorld() != world)) reason = "native_context_changed";
            if (!game.TravelerObjectiveFollowProbeCurrent(sessionToken, world) || theGame != game) reason = "session_changed";
        }
    }
    LogChannel('TheTravelerProbe', "TRAVELER_OBJECTIVE_FOLLOW_STATUS|schema=1|request=" + requestToken + "|session=" + sessionToken + "|reason=" + reason + "|tracked_present=" + trackedPresent + "|highlighted_present=" + highlightedPresent + "|parent_matches=" + parentMatches + "|quest_status=" + questStatus + "|objective_status=" + objectiveStatus + "|read_only=true|visual_verified=false");
}

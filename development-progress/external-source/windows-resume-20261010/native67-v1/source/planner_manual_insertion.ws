@addMethod(CR4GuiManager)
function TravelerManualSelectionInsert(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, questId : string, objectiveId : string, target : int, optional bridgeContext : string) : string
{
    var reason, captureReason : string;
    var i : int;
    var pair : TravelerManualSelectionPair;
    var candidates : array<TravelerManualSelectionPair>;
    var resolved : TravelerManualSelectionResult;
    reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);
    if (reason == "" && (target < 0 || target > travelerManualSelectionPairs.Size())) reason = "invalid_target";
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
        if (reason == "" && (resolved.rows.Size() != 1 || !resolved.rows[0].resolved || (!resolved.rows[0].available || resolved.rows[0].completed))) reason = "unavailable_stop";
    }
    if (reason == "") reason = TravelerManualSelectionCheck(mapMenu, owner, generation, epoch, revision, token, true);
    // Pure optional bridge fence. Empty default preserves every original caller.
    if (reason == "" && (bridgeContext == "" || !mapMenu.TravelerManualInsertionIntentMatches(token, bridgeContext))) reason = "intent_changed";
    if (reason == "") { travelerManualSelectionPairs.Insert(target, pair); travelerManualSelectionRevision += 1; }
    TravelerManualSelectionReceipt("insert_unverified", token, reason);
    if(reason=="")
    {
        captureReason=TravelerPlannerCheckpointCapture(token,false);
        if(theGame)theGame.TravelerPlannerCheckpointReceipt("capture_insert",token,captureReason);
    }
    return reason;
}

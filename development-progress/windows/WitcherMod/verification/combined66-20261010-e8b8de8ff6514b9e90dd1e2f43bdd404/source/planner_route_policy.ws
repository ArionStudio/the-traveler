// Explicit read-only current checkpoint policy -> native browser candidate carrier.
// No preference/progress/save/tracking writes; no route query or movement.
@addField(CR4MapMenu)
private var travelerRoutePolicyLastRequest : int;
@addField(CR4MapMenu)
private var travelerRoutePolicyRequestContext : string;
@addField(CR4MapMenu)
private var travelerRoutePolicyRequestActive : bool;

@addMethod(CR4MapMenu)
function TravelerRoutePolicyReceipt(stage : string, requestId : int, reason : string) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY|stage=" + stage + "|request=" + requestId + "|reason=" + reason + "|navigation=false");
}
@addMethod(CR4MapMenu)
function TravelerRoutePolicyBindingCurrent(owner : string, generation : int) : bool
{
    if (!theGame || !thePlayer || !travelerJournalBrowserActive) return false;
    return owner == travelerJournalBrowserOwner && generation == travelerJournalBrowserGeneration &&
        theGame.GetGuiManager() == travelerJournalBrowserGUI && theGame.GetWorld() == travelerJournalBrowserWorld &&
        theGame.GetJournalManager() == travelerJournalBrowserJournal;
}
@addMethod(CR4MapMenu)
event OnPlannerCancelRoutePolicyRequest(requestId : int, context : string) : void
{
    if (requestId > 0 && requestId == travelerRoutePolicyLastRequest && context == travelerRoutePolicyRequestContext)
        travelerRoutePolicyRequestActive = false;
}
@addMethod(CR4MapMenu)
event OnPlannerBeginRoutePolicy(requestId : int, selectionOnly : bool, owner : string, generation : int) : void
{
    var checkpoint : TravelerPlannerCheckpointState;
    var configure : CScriptedFlashFunction;
    var flash : CScriptedFlashSprite;
    var game : CR4Game;
    var context : string;
    TravelerRoutePolicyReceipt("begin_attempt", requestId, "");
    if (requestId <= 0 || requestId <= travelerRoutePolicyLastRequest || !TravelerRoutePolicyBindingCurrent(owner, generation)) { TravelerRoutePolicyReceipt("begin_rejected", requestId, "stale_or_foreign"); return false; }
    context = owner + ":g:" + generation + ":route-policy";
    travelerRoutePolicyLastRequest = requestId;
    travelerRoutePolicyRequestContext = context;
    travelerRoutePolicyRequestActive = true;
    game = theGame;
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (!checkpoint.success || !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision) || theGame != game ||
        !TravelerRoutePolicyBindingCurrent(owner, generation) || !travelerRoutePolicyRequestActive || travelerRoutePolicyLastRequest != requestId) { TravelerRoutePolicyReceipt("begin_rejected", requestId, "checkpoint_or_context_changed"); return false; }
    flash = GetMenuFlash();
    if (!flash) { TravelerRoutePolicyReceipt("begin_rejected", requestId, "flash_unavailable"); return false; }
    configure = flash.GetMemberFlashFunction("ConfigureTravelerRoutePolicyRequest");
    if (!configure) { TravelerRoutePolicyReceipt("begin_rejected", requestId, "configure_unavailable"); return false; }
    TravelerRoutePolicyReceipt("configure_submitted", requestId, "");
    if (configure) configure.InvokeSelfFourArgs(FlashArgInt(requestId), FlashArgBool(selectionOnly), FlashArgInt(checkpoint.loadSerial), FlashArgInt(checkpoint.revision));
}
@addMethod(CR4MapMenu)
event OnPlannerRequestRoutePolicy(requestId : int, context : string, owner : string, generation : int, expectedLoad : int, expectedRevision : int) : void
{
    var game : CR4Game;
    var player : CGameplayEntity;
    var checkpoint : TravelerPlannerCheckpointState;
    var envelope : CScriptedFlashObject;
    var reason : string;
    var expectedContext : string;
    var playerLevel : int;
    LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY|stage=request|request=" + requestId + "|generation=" + generation + "|navigation=false");
    if (requestId <= 0 || requestId != travelerRoutePolicyLastRequest || !travelerRoutePolicyRequestActive || context != travelerRoutePolicyRequestContext) { TravelerRoutePolicyReceipt("request_rejected", requestId, "stale_or_cancelled"); return false; }
    expectedContext = owner + ":g:" + generation + ":route-policy";
    if (context != expectedContext || StrLen(context) > 128 || !TravelerRoutePolicyBindingCurrent(owner, generation)) { TravelerRoutePolicyReceipt("request_rejected", requestId, "foreign_binding"); return false; }
    game = theGame;
    player = thePlayer;
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (!checkpoint.success) reason = checkpoint.reason;
    else if (checkpoint.loadSerial != expectedLoad || checkpoint.revision != expectedRevision) reason = "checkpoint_changed";
    else
    {
        playerLevel = thePlayer.GetLevel();
        if (playerLevel < 1 || playerLevel > 1000) reason = "invalid_player_level";
    }
    if (!TravelerRoutePolicyBindingCurrent(owner, generation) || theGame != game || thePlayer != player ||
        !travelerRoutePolicyRequestActive || travelerRoutePolicyLastRequest != requestId || travelerRoutePolicyRequestContext != context) { TravelerRoutePolicyReceipt("request_rejected", requestId, "context_changed"); return false; }
    if (checkpoint.success && !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) reason = "checkpoint_changed";
    envelope = GetMenuFlashValueStorage().CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("context", context);
    envelope.SetMemberFlashString("owner", owner);
    envelope.SetMemberFlashInt("bindingGeneration", generation);
    envelope.SetMemberFlashBool("success", reason == "");
    envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashInt("checkpointLoadSerial", checkpoint.loadSerial);
    envelope.SetMemberFlashInt("checkpointRevision", checkpoint.revision);
    envelope.SetMemberFlashString("choiceIntentPayload", game.TravelerPlannerChoiceIntentsRead());
    if (reason == "")
    {
        envelope.SetMemberFlashBool("respectLevels", checkpoint.preferences.respectLevels);
        envelope.SetMemberFlashInt("levelMargin", checkpoint.preferences.levelMargin);
        envelope.SetMemberFlashBool("includeRevealedLocations", checkpoint.preferences.includeRevealedLocations);
        envelope.SetMemberFlashInt("informationScope", checkpoint.preferences.informationScope);
        envelope.SetMemberFlashInt("geraltLevel", playerLevel);
        // Copy already-read per-run travel preferences; no additional native query.
        envelope.SetMemberFlashInt("fastTravelMode", checkpoint.preferences.fastTravelMode);
        envelope.SetMemberFlashInt("fastTravelThresholdMetres", checkpoint.preferences.fastTravelThresholdMetres);
        envelope.SetMemberFlashInt("ordinaryTravelMode", checkpoint.preferences.ordinaryTravelMode);
        envelope.SetMemberFlashBool("allowBoatShortcuts", checkpoint.preferences.allowBoatShortcuts);
        envelope.SetMemberFlashInt("questFocusMode", checkpoint.preferences.questFocusMode);
        envelope.SetMemberFlashBool("preserveDestination", checkpoint.preferences.preserveDestination);
    }
    if (!TravelerRoutePolicyBindingCurrent(owner, generation) || theGame != game || thePlayer != player ||
        !travelerRoutePolicyRequestActive || travelerRoutePolicyLastRequest != requestId || travelerRoutePolicyRequestContext != context) { TravelerRoutePolicyReceipt("request_rejected", requestId, "context_changed"); return false; }
    if (checkpoint.success && !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) { TravelerRoutePolicyReceipt("request_rejected", requestId, "checkpoint_changed"); return false; }
    GetMenuFlashValueStorage().SetFlashObject("map.planner.route.policy", envelope);
    LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY|stage=published|request=" + requestId + "|load=" + checkpoint.loadSerial + "|revision=" + checkpoint.revision + "|success=" + (reason == "") + "|reason=" + reason + "|navigation=false");
    if (travelerRoutePolicyLastRequest == requestId && travelerRoutePolicyRequestContext == context) travelerRoutePolicyRequestActive = false;
}

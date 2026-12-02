// Explicit Follow only. Unsaved intent; no saves, routes, movement, retry or rollback.
@addField(CR4MapMenu)
private var travelerFollowCatalogueRequest : int;
@addField(CR4MapMenu)
private var travelerFollowCatalogueContext : string;
@addField(CR4MapMenu)
private var travelerFollowCatalogueReady : bool;
@addField(CR4MapMenu)
private var travelerFollowCatalogueOwner : string;
@addField(CR4MapMenu)
private var travelerFollowCatalogueGeneration : int;
@addField(CR4MapMenu)
private var travelerFollowLastRequest : int;
@addField(CR4MapMenu)
private var travelerFollowActive : bool;
@addField(CR4MapMenu)
private var travelerFollowExecuting : bool;
@addField(CR4MapMenu)
private var travelerFollowContext : string;
@addField(CR4MapMenu)
private var travelerFollowQuestId : string;
@addField(CR4MapMenu)
private var travelerFollowObjectiveId : string;
@addField(CR4MapMenu)
private var travelerFollowOwner : string;
@addField(CR4MapMenu)
private var travelerFollowGeneration : int;
@addField(CR4MapMenu)
private var travelerFollowLoad : int;
@addField(CR4MapMenu)
private var travelerFollowRevision : int;
@addField(CR4MapMenu)
private var travelerFollowIntentCatalogueRequest : int;
@addField(CR4MapMenu)
private var travelerFollowIntentCatalogueContext : string;

@addMethod(CR4MapMenu)
function TravelerObjectiveFollowReceipt(stage : string, requestId : int, reason : string, trackSubmitted : bool, highlightSubmitted : bool, trackObserved : bool, highlightObserved : bool) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_OBJECTIVE_FOLLOW|schema=1|stage=" + stage + "|request=" + requestId + "|reason=" + reason + "|track_submitted=" + trackSubmitted + "|highlight_submitted=" + highlightSubmitted + "|track_observed=" + trackObserved + "|highlight_observed=" + highlightObserved);
}
@addMethod(CR4MapMenu)
function TravelerObjectiveFollowCatalogueContext(context : string) : bool
{
    var prefix, suffix, epoch : string;
    var i : int;
    prefix = travelerJournalBrowserOwner + ":e:";
    suffix = ":g:" + travelerJournalBrowserGeneration + ":catalogue";
    if (StrLen(context) > 128 || StrLen(context) <= StrLen(prefix) + StrLen(suffix)) return false;
    if (StrMid(context, 0, StrLen(prefix)) != prefix || StrMid(context, StrLen(context) - StrLen(suffix), StrLen(suffix)) != suffix) return false;
    epoch = StrMid(context, StrLen(prefix), StrLen(context) - StrLen(prefix) - StrLen(suffix));
    if (StrLen(epoch) > 10 || StrMid(epoch, 0, 1) == "0") return false;
    for (i = 0; i < StrLen(epoch); i += 1) if (StrFindFirst("0123456789", StrMid(epoch, i, 1)) < 0) return false;
    return true;
}
@addMethod(CR4MapMenu)
function TravelerObjectiveFollowMapCurrent(owner : string, generation : int) : bool
{
    var game : CR4Game;
    var gui : CR4GuiManager;
    var journal : CWitcherJournalManager;
    var world : CWorld;
    var menu : CR4Menu;
    var i : int;
    game = theGame;
    if (!game || !thePlayer) return false;
    gui = game.GetGuiManager();
    world = game.GetWorld();
    journal = game.GetJournalManager();
    if (!gui || !world || !journal || gui != travelerJournalBrowserGUI || world != travelerJournalBrowserWorld || journal != travelerJournalBrowserJournal) return false;
    menu = gui.GetRootMenu();
    for (i = 0; i < 8 && menu; i += 1)
    {
        if (menu == this) break;
        menu = (CR4Menu)menu.GetSubMenu();
    }
    // Re-read native references after menu traversal before the final pure fence.
    if (game.GetGuiManager() != gui || game.GetJournalManager() != journal || game.GetWorld() != world) return false;
    return i < 8 && menu == this && theGame == game && travelerJournalBrowserActive &&
        owner == travelerJournalBrowserOwner && generation > 0 && generation == travelerJournalBrowserGeneration &&
        gui == travelerJournalBrowserGUI && world == travelerJournalBrowserWorld && journal == travelerJournalBrowserJournal &&
        m_menuState == 'GlobalMap' && m_configUICalled;
}
// This authenticates the latest request correlation, not full query success.
@wrapMethod(CR4MapMenu)
function OnPlannerRequestJournalCatalogue(requestId : int, context : string) : void
{
    var linked : bool;
    var owner : string;
    var generation : int;
    owner = travelerJournalBrowserOwner;
    generation = travelerJournalBrowserGeneration;
    linked = requestId > 0 && requestId > travelerFollowCatalogueRequest && TravelerObjectiveFollowCatalogueContext(context) && TravelerObjectiveFollowMapCurrent(owner, generation);
    if (linked)
    {
        travelerFollowCatalogueRequest = requestId;
        travelerFollowCatalogueContext = context;
        travelerFollowCatalogueOwner = owner;
        travelerFollowCatalogueGeneration = generation;
        travelerFollowCatalogueReady = false;
    }
    wrappedMethod(requestId, context);
    if (linked && TravelerObjectiveFollowMapCurrent(owner, generation) && travelerFollowCatalogueRequest == requestId && travelerFollowCatalogueContext == context && travelerFollowCatalogueOwner == owner && travelerFollowCatalogueGeneration == generation)
        travelerFollowCatalogueReady = true;
}
@addMethod(CR4MapMenu)
function TravelerObjectiveFollowIntent(requestId : int, context : string) : bool
{
    return travelerFollowActive && requestId > 0 && requestId == travelerFollowLastRequest && context == travelerFollowContext &&
        travelerJournalBrowserActive && travelerFollowOwner == travelerJournalBrowserOwner && travelerFollowGeneration == travelerJournalBrowserGeneration &&
        travelerFollowCatalogueReady && travelerFollowIntentCatalogueRequest == travelerFollowCatalogueRequest && travelerFollowIntentCatalogueContext == travelerFollowCatalogueContext &&
        travelerFollowOwner == travelerFollowCatalogueOwner && travelerFollowGeneration == travelerFollowCatalogueGeneration;
}
@addMethod(CR4MapMenu)
function TravelerObjectiveFollowCurrent(requestId : int, context : string, game : CR4Game) : bool
{
    var nativeCurrent : bool;
    if (!TravelerObjectiveFollowIntent(requestId, context) || theGame != game) return false;
    nativeCurrent = TravelerObjectiveFollowMapCurrent(travelerFollowOwner, travelerFollowGeneration);
    return nativeCurrent && theGame == game && TravelerObjectiveFollowIntent(requestId, context) && game.TravelerPlannerCheckpointCurrent(travelerFollowLoad, travelerFollowRevision);
}
@addMethod(CR4MapMenu)
event OnPlannerCancelObjectiveFollow(requestId : int, context : string) : void
{
    if (requestId == travelerFollowLastRequest && context == travelerFollowContext)
    {
        travelerFollowActive = false;
        TravelerObjectiveFollowReceipt("cancelled", requestId, "", false, false, false, false);
    }
}
@addMethod(CR4MapMenu)
event OnPlannerBeginObjectiveFollow(requestId : int, questId : string, objectiveId : string, owner : string, generation : int, catalogueRequestId : int, catalogueContext : string) : void
{
    TravelerObjectiveFollowBegin(requestId, questId, objectiveId, owner, generation, catalogueRequestId, catalogueContext);
}
@addMethod(CR4MapMenu)
function TravelerObjectiveFollowBegin(requestId : int, questId : string, objectiveId : string, owner : string, generation : int, catalogueRequestId : int, catalogueContext : string) : bool
{
    var game : CR4Game;
    var checkpoint : TravelerPlannerCheckpointState;
    var flash : CScriptedFlashSprite;
    var configure : CScriptedFlashFunction;
    var context : string;
    TravelerObjectiveFollowReceipt("begin_attempt", requestId, "", false, false, false, false);
    if (requestId <= 0 || requestId <= travelerFollowLastRequest || !traveler_manual_selection_identity(questId, objectiveId) || !TravelerObjectiveFollowMapCurrent(owner, generation) ||
        !travelerFollowCatalogueReady || catalogueRequestId != travelerFollowCatalogueRequest || catalogueContext != travelerFollowCatalogueContext || owner != travelerFollowCatalogueOwner || generation != travelerFollowCatalogueGeneration)
    { TravelerObjectiveFollowReceipt("begin_rejected", requestId, "stale_or_foreign", false, false, false, false); return false; }
    if (requestId <= travelerFollowLastRequest || !travelerFollowCatalogueReady || catalogueRequestId != travelerFollowCatalogueRequest || catalogueContext != travelerFollowCatalogueContext) return false;
    context = owner + ":g:" + generation + ":follow";
    travelerFollowLastRequest = requestId;
    travelerFollowContext = context;
    travelerFollowActive = true;
    travelerFollowExecuting = false;
    travelerFollowQuestId = questId;
    travelerFollowObjectiveId = objectiveId;
    travelerFollowOwner = owner;
    travelerFollowGeneration = generation;
    travelerFollowIntentCatalogueRequest = catalogueRequestId;
    travelerFollowIntentCatalogueContext = catalogueContext;
    game = theGame;
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (!TravelerObjectiveFollowIntent(requestId, context) || theGame != game) return false;
    travelerFollowLoad = checkpoint.loadSerial;
    travelerFollowRevision = checkpoint.revision;
    if (!checkpoint.success || !TravelerObjectiveFollowCurrent(requestId, context, game))
    { if (travelerFollowLastRequest == requestId) travelerFollowActive = false; TravelerObjectiveFollowReceipt("begin_rejected", requestId, "checkpoint_or_context_changed", false, false, false, false); return false; }
    flash = GetMenuFlash();
    if (flash) configure = flash.GetMemberFlashFunction("ConfigureTravelerObjectiveFollow");
    if (!configure || !TravelerObjectiveFollowCurrent(requestId, context, game))
    { if (travelerFollowLastRequest == requestId) travelerFollowActive = false; TravelerObjectiveFollowReceipt("begin_rejected", requestId, "configure_unavailable_or_context_changed", false, false, false, false); return false; }
    TravelerObjectiveFollowReceipt("configure_submitted", requestId, "", false, false, false, false);
    configure.InvokeSelfThreeArgs(FlashArgInt(requestId), FlashArgInt(checkpoint.loadSerial), FlashArgInt(checkpoint.revision));
    return true;
}
@addMethod(CR4MapMenu)
event OnPlannerRequestObjectiveFollow(requestId : int, context : string, owner : string, generation : int, loadSerial : int, revision : int) : void
{
    TravelerObjectiveFollowRun(requestId, context, owner, generation, loadSerial, revision);
}
@addMethod(CR4MapMenu)
function TravelerObjectiveFollowRun(requestId : int, context : string, owner : string, generation : int, loadSerial : int, revision : int) : void
{
    var game : CR4Game;
    var journal : CWitcherJournalManager;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var result : TravelerManualSelectionResult;
    var row : TravelerManualSelectionRow;
    var tracked : CJournalQuest;
    var highlighted : CJournalQuestObjective;
    var parentQuest : CJournalQuest;
    var envelope : CScriptedFlashObject;
    var storage : CScriptedFlashValueStorage;
    var reason : string;
    var trackSubmitted, highlightSubmitted, trackObserved, highlightObserved, highlightAccepted : bool;
    var catalogueRequestId : int;
    var catalogueContext : string;
    game = theGame;
    if (!TravelerObjectiveFollowIntent(requestId, context) || travelerFollowExecuting || owner != travelerFollowOwner || generation != travelerFollowGeneration || loadSerial != travelerFollowLoad || revision != travelerFollowRevision)
    { TravelerObjectiveFollowReceipt("request_rejected", requestId, "stale_or_foreign", false, false, false, false); return; }
    // Claim before any native getters. Same-token reentry cannot run effects again.
    travelerFollowExecuting = true;
    if (!TravelerObjectiveFollowCurrent(requestId, context, game))
    { if (requestId == travelerFollowLastRequest && context == travelerFollowContext) travelerFollowActive = false; TravelerObjectiveFollowReceipt("request_rejected", requestId, "context_changed", false, false, false, false); return; }
    pair.questId = travelerFollowQuestId;
    pair.objectiveId = travelerFollowObjectiveId;
    catalogueRequestId = travelerFollowIntentCatalogueRequest;
    catalogueContext = travelerFollowIntentCatalogueContext;
    journal = travelerJournalBrowserJournal;
    pairs.PushBack(pair);
    result = traveler_manual_selection_resolve(journal, pairs);
    if (!result.success) reason = result.reason;
    else if (result.rows.Size() != 1 || !result.rows[0].resolved || !result.rows[0].available) reason = "objective_unavailable";
    else row = result.rows[0];
    if (reason == "")
    {
        parentQuest = row.objective.GetParentQuest();
        if (!parentQuest || parentQuest.guid != row.nativeQuest.guid || journal.GetEntryStatus(row.nativeQuest) != JS_Active || journal.GetEntryStatus(row.objective) != JS_Active) reason = "objective_changed";
        else if (!TravelerObjectiveFollowCurrent(requestId, context, game)) reason = "context_changed";
        else
        {
            // Native setters only occur here, after explicit fresh Follow request.
            journal.SetTrackedQuest(row.nativeQuest);
            trackSubmitted = true;
            tracked = journal.GetTrackedQuest();
            if (tracked) trackObserved = tracked.guid == row.nativeQuest.guid;
            if (!TravelerObjectiveFollowCurrent(requestId, context, game)) reason = "context_changed_after_track";
            else if (!trackObserved) reason = "tracking_not_observed";
            else
            {
                parentQuest = row.objective.GetParentQuest();
                if (!parentQuest || parentQuest.guid != row.nativeQuest.guid || journal.GetEntryStatus(row.nativeQuest) != JS_Active || journal.GetEntryStatus(row.objective) != JS_Active) reason = "objective_changed_after_track";
                else if (!TravelerObjectiveFollowCurrent(requestId, context, game)) reason = "context_changed_after_track";
                else
                {
                    highlightAccepted = journal.SetHighlightedObjective(row.objective);
                    highlightSubmitted = true;
                    highlighted = journal.GetHighlightedObjective();
                    if (highlighted) highlightObserved = highlighted.guid == row.objective.guid;
                    if (!highlightAccepted) reason = "highlight_not_accepted";
                    else if (!highlightObserved) reason = "highlight_not_observed";
                    else if (!TravelerObjectiveFollowCurrent(requestId, context, game)) reason = "context_changed_after_highlight";
                }
            }
        }
    }
    TravelerObjectiveFollowReceipt("effects_observed", requestId, reason, trackSubmitted, highlightSubmitted, trackObserved, highlightObserved);
    // Cancellation/foreign context prevents an old callback; effects remain logged.
    if (!TravelerObjectiveFollowIntent(requestId, context) || !TravelerObjectiveFollowMapCurrent(owner, generation) || theGame != game || !TravelerObjectiveFollowIntent(requestId, context)) return;
    storage = GetMenuFlashValueStorage();
    if (!storage) return;
    envelope = storage.CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("context", context);
    envelope.SetMemberFlashString("owner", owner);
    envelope.SetMemberFlashInt("bindingGeneration", generation);
    envelope.SetMemberFlashString("questId", pair.questId);
    envelope.SetMemberFlashString("objectiveId", pair.objectiveId);
    envelope.SetMemberFlashInt("catalogueRequestId", catalogueRequestId);
    envelope.SetMemberFlashString("catalogueContext", catalogueContext);
    envelope.SetMemberFlashInt("checkpointLoadSerial", loadSerial);
    envelope.SetMemberFlashInt("checkpointRevision", revision);
    envelope.SetMemberFlashBool("trackSubmitted", trackSubmitted);
    envelope.SetMemberFlashBool("highlightSubmitted", highlightSubmitted);
    envelope.SetMemberFlashBool("highlightAccepted", highlightAccepted);
    envelope.SetMemberFlashBool("trackObserved", trackObserved);
    envelope.SetMemberFlashBool("highlightObserved", highlightObserved);
    envelope.SetMemberFlashBool("success", reason == "" && trackObserved && highlightAccepted && highlightObserved);
    envelope.SetMemberFlashString("reason", reason);
    if (!TravelerObjectiveFollowMapCurrent(owner, generation) || theGame != game || !TravelerObjectiveFollowIntent(requestId, context)) return;
    if (reason == "" && !game.TravelerPlannerCheckpointCurrent(loadSerial, revision))
    { reason = "checkpoint_changed_after_highlight"; envelope.SetMemberFlashBool("success", false); envelope.SetMemberFlashString("reason", reason); }
    if (theGame != game || !TravelerObjectiveFollowIntent(requestId, context)) return;
    storage.SetFlashObject("map.planner.objective.follow", envelope);
    TravelerObjectiveFollowReceipt("publish_submitted", requestId, reason, trackSubmitted, highlightSubmitted, trackObserved, highlightObserved);
    if (requestId == travelerFollowLastRequest && context == travelerFollowContext) travelerFollowActive = false;
}

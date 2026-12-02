// Candidate native manual-membership bridge. All rows are stripped typed Flash
// data; no native references, title-cache reads, save/tracking writes or routing.
// Context is MapMenu binding correlation, never a detected save/playthrough ID.
@addField(CR4MapMenu)
private var travelerManualBridgeLastRequest : int;
@addField(CR4MapMenu)
private var travelerManualBridgeActive : bool;
@addField(CR4MapMenu)
private var travelerManualBridgeContext : string;
@addField(CR4MapMenu)
private var travelerManualBridgeOwner : string;
@addField(CR4MapMenu)
private var travelerManualBridgeGeneration : int;
@addField(CR4MapMenu)
private var travelerManualBridgeGUI : CR4GuiManager;

@addMethod(CR4GuiManager)
function TravelerManualBridgeInitialized() : bool { return travelerManualSelectionActive; }

@addMethod(CR4MapMenu)
function TravelerManualBridgeReceipt(stage : string, operation : string, requestId : int, reason : string, complete : bool, applied : bool, rowCount : int) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_MANUAL_BRIDGE|schema=1|stage=" + stage + "|action=" + operation + "|request=" + requestId + "|last_request=" + travelerManualBridgeLastRequest + "|generation=" + travelerManualBridgeGeneration + "|intent_active=" + travelerManualBridgeActive + "|reason=" + reason + "|complete=" + complete + "|applied=" + applied + "|rows=" + rowCount + "|dependencies=unknown|navigation=false");
}
@addMethod(CR4MapMenu)
function TravelerManualBridgeContextMatches(context : string, owner : string, generation : int) : bool
{
    var prefix, suffix, middle : string;
    var i : int;
    if (owner == "" || generation <= 0 || StrLen(context) < 1 || StrLen(context) > 128) return false;
    prefix = owner + ":e:";
    suffix = ":g:" + generation + ":manual";
    if (StrLen(context) <= StrLen(prefix) + StrLen(suffix)) return false;
    if (StrMid(context, 0, StrLen(prefix)) != prefix || StrMid(context, StrLen(context) - StrLen(suffix), StrLen(suffix)) != suffix) return false;
    middle = StrMid(context, StrLen(prefix), StrLen(context) - StrLen(prefix) - StrLen(suffix));
    if (StrLen(middle) < 1 || StrLen(middle) > 10 || StrMid(middle, 0, 1) == "0") return false;
    for (i = 0; i < StrLen(middle); i += 1)
        if (StrFindFirst("0123456789", StrMid(middle, i, 1)) < 0) return false;
    return true;
}
@addMethod(CR4MapMenu)
function TravelerManualBridgeAccept(requestId : int, context : string) : string
{
    var gui : CR4GuiManager;
    var owner : string;
    var generation : int;
    if (requestId <= 0) return "invalid_request";
    if (!theGame || !thePlayer) return "no_session";
    owner = TravelerManualSelectionGetOwner();
    generation = TravelerManualSelectionGetGeneration();
    if (!TravelerManualBridgeContextMatches(context, owner, generation)) return "foreign_context";
    if (requestId <= travelerManualBridgeLastRequest) return "stale_request";
    gui = theGame.GetGuiManager();
    if (!gui || !TravelerManualSelectionBrowserCurrent(owner, generation) || gui != travelerJournalBrowserGUI) return "browser_not_bound";
    // Reentrant native reads may have changed the binding or consumed a nonce.
    if (!TravelerManualBridgeContextMatches(context, TravelerManualSelectionGetOwner(), TravelerManualSelectionGetGeneration())) return "foreign_context";
    if (requestId <= travelerManualBridgeLastRequest) return "stale_request";
    travelerManualBridgeLastRequest = requestId;
    travelerManualBridgeContext = context;
    travelerManualBridgeOwner = owner;
    travelerManualBridgeGeneration = generation;
    travelerManualBridgeGUI = gui;
    travelerManualBridgeActive = true;
    return "";
}
// Pure field fence: no native getter may run between the final store CAS and
// mutation commit. Cancellation/supersession cannot affect unrelated callers.
@addMethod(CR4MapMenu)
function TravelerManualBridgeIntentMatches(requestId : int, context : string) : bool
{
    if (!travelerManualBridgeGUI) return false;
    return travelerManualBridgeActive && requestId > 0 && requestId == travelerManualBridgeLastRequest && context == travelerManualBridgeContext && travelerJournalBrowserActive && travelerManualBridgeOwner == travelerJournalBrowserOwner && travelerManualBridgeGeneration == travelerJournalBrowserGeneration && travelerManualBridgeGUI == travelerJournalBrowserGUI;
}
@addMethod(CR4MapMenu)
function TravelerManualBridgeCurrent(requestId : int, context : string) : bool
{
    var nativeCurrent : bool;
    if (!travelerManualBridgeActive || requestId <= 0 || requestId != travelerManualBridgeLastRequest || context != travelerManualBridgeContext || !travelerManualBridgeGUI) return false;
    nativeCurrent = TravelerManualSelectionBrowserCurrent(travelerManualBridgeOwner, travelerManualBridgeGeneration);
    // Check intent again AFTER native getters, so cancellation/replacement wins.
    return nativeCurrent && TravelerManualBridgeIntentMatches(requestId, context);
}
@addMethod(CR4MapMenu)
function TravelerManualBridgeRetire(requestId : int, context : string) : void
{
    if (requestId == travelerManualBridgeLastRequest && context == travelerManualBridgeContext)
    {
        travelerManualBridgeActive = false;
        travelerManualBridgeGUI = NULL;
        travelerManualBridgeContext = "";
    }
}
@addMethod(CR4MapMenu)
event OnPlannerCancelManualSelectionRequest(requestId : int, context : string) : void
{
    if (requestId > 0 && travelerManualBridgeActive && requestId == travelerManualBridgeLastRequest && context == travelerManualBridgeContext)
    {
        TravelerManualBridgeRetire(requestId, context);
        TravelerManualBridgeReceipt("cancelled", "cancel", requestId, "", false, false, -1);
    }
    else TravelerManualBridgeReceipt("cancel_rejected", "cancel", requestId, "no_matching_intent", false, false, -1);
}
@addMethod(CR4MapMenu)
function TravelerManualBridgePublish(operation : string, requestId : int, context : string, epoch : int, revision : int, snapshotKind : string, reason : string, applied : bool, result : TravelerManualSelectionResult) : void
{
    var envelope, flashRow : CScriptedFlashObject;
    var flashRows : CScriptedFlashArray;
    var gui : CR4GuiManager;
    var storage : CScriptedFlashValueStorage;
    var i, publishedEpoch, publishedRevision, publishedCount : int;
    var complete, publishedInitialized : bool;
    if (!TravelerManualBridgeCurrent(requestId, context))
    {
        TravelerManualBridgeReceipt("publish_rejected", operation, requestId, "intent_or_binding_changed", false, applied, -1);
        TravelerManualBridgeRetire(requestId, context);
        return;
    }
    gui = travelerManualBridgeGUI;
    complete = reason == "";
    publishedEpoch = gui.TravelerManualSelectionGetEpoch();
    publishedRevision = gui.TravelerManualSelectionGetRevision();
    publishedCount = gui.TravelerManualSelectionGetCount();
    publishedInitialized = gui.TravelerManualBridgeInitialized();
    storage=GetMenuFlashValueStorage();
    if(!storage){TravelerManualBridgeRetire(requestId,context);return;}
    flashRows = storage.CreateTempFlashArray();
    if (complete && snapshotKind == "rows")
    {
        for (i = 0; i < result.rows.Size(); i += 1)
        {
            flashRow = storage.CreateTempFlashObject();
            flashRow.SetMemberFlashString("questId", result.rows[i].questId);
            flashRow.SetMemberFlashString("id", result.rows[i].objectiveId);
            flashRow.SetMemberFlashString("state", result.rows[i].objectiveState);
            flashRow.SetMemberFlashString("questState", result.rows[i].questState);
            flashRow.SetMemberFlashBool("resolved", result.rows[i].resolved);
            flashRow.SetMemberFlashBool("completed", result.rows[i].completed);
            flashRow.SetMemberFlashBool("available", result.rows[i].available);
            flashRow.SetMemberFlashBool("nativeStatusKnown", result.rows[i].questMatches == 1 && result.rows[i].objectiveMatches == 1);
            if (result.rows[i].questMatches == 1 && result.rows[i].objectiveMatches == 1)
            {
                flashRow.SetMemberFlashInt("nativeStatus", result.rows[i].objectiveStatus);
                flashRow.SetMemberFlashInt("questNativeStatus", result.rows[i].questStatus);
            }
            flashRows.PushBackFlashObject(flashRow);
        }
    }
    envelope = storage.CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashString("scope", "selected_stops_same_gui_session");
    envelope.SetMemberFlashString("action", operation);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("context", context);
    envelope.SetMemberFlashString("owner", travelerManualBridgeOwner);
    envelope.SetMemberFlashInt("bindingGeneration", travelerManualBridgeGeneration);
    envelope.SetMemberFlashInt("requestEpoch", epoch);
    envelope.SetMemberFlashInt("requestRevision", revision);
    envelope.SetMemberFlashInt("runtimeEpoch", publishedEpoch);
    envelope.SetMemberFlashInt("revision", publishedRevision);
    envelope.SetMemberFlashBool("initialized", publishedInitialized);
    envelope.SetMemberFlashInt("selectedCount", publishedCount);
    envelope.SetMemberFlashString("snapshotKind", snapshotKind);
    envelope.SetMemberFlashBool("complete", complete);
    envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashBool("mutationApplied", applied);
    envelope.SetMemberFlashInt("maxStops", 64);
    envelope.SetMemberFlashString("dependencyCoverage", "unknown");
    envelope.SetMemberFlashBool("navigationAvailable", false);
    envelope.SetMemberFlashArray("rows", flashRows);
    // Flash object construction/getters may reenter. No stale publication.
    if (!TravelerManualBridgeCurrent(requestId, context) || gui.TravelerManualSelectionGetEpoch() != publishedEpoch || gui.TravelerManualSelectionGetRevision() != publishedRevision || gui.TravelerManualSelectionGetCount() != publishedCount || gui.TravelerManualBridgeInitialized() != publishedInitialized || (snapshotKind == "rows" && complete && (gui.TravelerManualSelectionGetEpoch() != result.runtimeEpoch || gui.TravelerManualSelectionGetRevision() != result.revision)))
    {
        TravelerManualBridgeReceipt("publish_rejected", operation, requestId, "intent_or_revision_changed", false, applied, -1);
        TravelerManualBridgeRetire(requestId, context);
        return;
    }
    storage.SetFlashObject("map.planner.manual.selection", envelope);
    // Publication submission does not prove AS acceptance or visible drawing.
    TravelerManualBridgeReceipt("publish_submitted", operation, requestId, reason, complete, applied, result.rows.Size());
    TravelerManualBridgeRetire(requestId, context);
}
@addMethod(CR4MapMenu)
function TravelerManualBridgeRun(operation : string, requestId : int, context : string, epoch : int, revision : int, questId : string, objectiveId : string, target : int, discardInvalidated : bool) : void
{
    var gui : CR4GuiManager;
    var reason, snapshotKind : string;
    var applied : bool;
    var result : TravelerManualSelectionResult;
    var currentEpoch, currentRevision : int;
    TravelerManualBridgeReceipt("attempt", operation, requestId, "", false, false, -1);
    reason = TravelerManualBridgeAccept(requestId, context);
    if (reason != "")
    {
        // Foreign/stale callers only get structural diagnostics; they cannot
        // overwrite a newer response binding or disturb its pending intent.
        TravelerManualBridgeReceipt("request_rejected", operation, requestId, reason, false, false, -1);
        return;
    }
    TravelerManualBridgeReceipt("accepted", operation, requestId, "", false, false, -1);
    gui = travelerManualBridgeGUI;
    currentEpoch = epoch;
    currentRevision = revision;
    snapshotKind = "rows";
    if (operation == "describe")
    {
        currentEpoch = gui.TravelerManualSelectionGetEpoch();
        currentRevision = gui.TravelerManualSelectionGetRevision();
        snapshotKind = "metadata";
    }
    reason = gui.TravelerManualSelectionCheck(this, travelerManualBridgeOwner, travelerManualBridgeGeneration, currentEpoch, currentRevision, requestId, false);
    if (reason == "" && !TravelerManualBridgeCurrent(requestId, context)) reason = "intent_changed";
    if (reason == "")
    {
        if (operation == "begin")
        {
            if (!gui.TravelerManualBridgeInitialized() && gui.TravelerManualSelectionGetCount() > 0 && !discardInvalidated) reason = "discard_confirmation_required";
            else reason = gui.TravelerManualSelectionBeginEmpty(this, travelerManualBridgeOwner, travelerManualBridgeGeneration, epoch, revision, requestId, context);
            applied = reason == "";
        }
        else if (operation == "add")
        {
            reason = gui.TravelerManualSelectionAdd(this, travelerManualBridgeOwner, travelerManualBridgeGeneration, epoch, revision, requestId, questId, objectiveId, context);
            applied = reason == "";
        }
        else if(operation=="insert")
        {
            reason=gui.TravelerManualSelectionInsert(this,travelerManualBridgeOwner,travelerManualBridgeGeneration,epoch,revision,requestId,questId,objectiveId,target,context);
            applied=reason=="";
        }
        else if (operation == "remove")
        {
            reason = gui.TravelerManualSelectionRemove(this, travelerManualBridgeOwner, travelerManualBridgeGeneration, epoch, revision, requestId, questId, objectiveId, context);
            applied = reason == "";
        }
        else if (operation == "move")
        {
            reason = gui.TravelerManualSelectionMove(this, travelerManualBridgeOwner, travelerManualBridgeGeneration, epoch, revision, requestId, questId, objectiveId, target, context);
            applied = reason == "";
        }
        else if (operation != "describe" && operation != "read") reason = "unsupported_action";
    }
    if (reason == "" && operation != "describe")
    {
        // Exact expected increments only. Never adopt a foreign edit's revision.
        if (applied) currentRevision += 1;
        if (applied && operation == "begin") currentEpoch += 1;
        if (!TravelerManualBridgeCurrent(requestId, context)) reason = "intent_changed";
        else
        {
            result = gui.TravelerManualSelectionRead(this, travelerManualBridgeOwner, travelerManualBridgeGeneration, currentEpoch, currentRevision, requestId);
            reason = result.reason;
        }
    }
    TravelerManualBridgePublish(operation, requestId, context, epoch, revision, snapshotKind, reason, applied, result);
}
@addMethod(CR4MapMenu)
event OnPlannerDescribeManualSelection(requestId : int, context : string) : void
{ TravelerManualBridgeRun("describe", requestId, context, -1, -1, "", "", -1, false); }
@addMethod(CR4MapMenu)
event OnPlannerBeginManualSelection(requestId : int, context : string, epoch : int, revision : int, discardInvalidated : bool) : void
{ TravelerManualBridgeRun("begin", requestId, context, epoch, revision, "", "", -1, discardInvalidated); }
@addMethod(CR4MapMenu)
event OnPlannerReadManualSelection(requestId : int, context : string, epoch : int, revision : int) : void
{ TravelerManualBridgeRun("read", requestId, context, epoch, revision, "", "", -1, false); }
@addMethod(CR4MapMenu)
event OnPlannerAddManualSelection(requestId : int, context : string, epoch : int, revision : int, questId : string, objectiveId : string) : void
{ TravelerManualBridgeRun("add", requestId, context, epoch, revision, questId, objectiveId, -1, false); }
@addMethod(CR4MapMenu)
event OnPlannerRemoveManualSelection(requestId : int, context : string, epoch : int, revision : int, questId : string, objectiveId : string) : void
{ TravelerManualBridgeRun("remove", requestId, context, epoch, revision, questId, objectiveId, -1, false); }
@addMethod(CR4MapMenu)
event OnPlannerMoveManualSelection(requestId : int, context : string, epoch : int, revision : int, questId : string, objectiveId : string, target : int) : void
{ TravelerManualBridgeRun("move", requestId, context, epoch, revision, questId, objectiveId, target, false); }

@addField(CR4MapMenu)
private var travelerManualInsertionCatalogueRequest : int;
@addField(CR4MapMenu)
private var travelerManualInsertionCatalogueContext : string;
@addMethod(CR4MapMenu)
function TravelerManualInsertionIntentMatches(requestId : int,context : string) : bool
{
    return TravelerManualBridgeIntentMatches(requestId,context) && travelerFollowCatalogueReady &&
        travelerManualInsertionCatalogueRequest>0 && travelerManualInsertionCatalogueRequest==travelerFollowCatalogueRequest &&
        travelerManualInsertionCatalogueContext==travelerFollowCatalogueContext &&
        travelerManualBridgeOwner==travelerFollowCatalogueOwner && travelerManualBridgeGeneration==travelerFollowCatalogueGeneration;
}
@addMethod(CR4MapMenu)
event OnPlannerInsertManualSelection(requestId : int,context : string,epoch : int,revision : int,questId : string,objectiveId : string,target : int,catalogueRequestId : int,catalogueContext : string)
{
    if(requestId<=travelerManualBridgeLastRequest || !travelerFollowCatalogueReady || catalogueRequestId<=0 || catalogueRequestId!=travelerFollowCatalogueRequest || catalogueContext!=travelerFollowCatalogueContext)return false;
    travelerManualInsertionCatalogueRequest=catalogueRequestId;travelerManualInsertionCatalogueContext=catalogueContext;
    TravelerManualBridgeRun("insert",requestId,context,epoch,revision,questId,objectiveId,target,false);
    return true;
}

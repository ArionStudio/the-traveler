// Private candidate: explicit activity metadata only; no progress, order, tracking,
// region visit inference, SaveGame/LoadGame or automatic reconciliation writes.
// Requires compiled owner, Follow correlation, checkpoint and deferred component.
@addField(CR4MapMenu)
private var travelerDeferralBridgeLast : int;
@addField(CR4MapMenu)
private var travelerDeferralBridgeActive : bool;
@addField(CR4MapMenu)
private var travelerDeferralBridgeContext : string;
@addField(CR4MapMenu)
private var travelerDeferralBridgeOwner : string;
@addField(CR4MapMenu)
private var travelerDeferralBridgeGeneration : int;
@addField(CR4MapMenu)
private var travelerDeferralBridgeCatalogue : int;
@addField(CR4MapMenu)
private var travelerDeferralBridgeCatalogueContext : string;
@addField(CR4MapMenu)
private var travelerDeferralBridgeReadReady : bool;
@addField(CR4MapMenu)
private var travelerDeferralBridgeRead : int;
@addField(CR4MapMenu)
private var travelerDeferralBridgeLoad : int;
@addField(CR4MapMenu)
private var travelerDeferralBridgeRevision : int;
@addField(CR4MapMenu)
private var travelerDeferralBridgeComponent : int;

@addField(CR4MapMenu)
private var travelerDeferralBridgeReadOwner : string;
@addField(CR4MapMenu)
private var travelerDeferralBridgeReadCatalogueContext : string;
@addField(CR4MapMenu)
private var travelerDeferralBridgeReadGeneration : int;
@addField(CR4MapMenu)
private var travelerDeferralBridgeReadCatalogue : int;

@addMethod(CR4MapMenu)
function TravelerDeferralBridgeReceipt(stage : string, requestId : int, kind : string, reason : string, applied : bool, count : int) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_DEFERRAL_UI|schema=1|stage=" + stage + "|request=" + requestId + "|kind=" + kind + "|reason=" + reason + "|applied=" + applied + "|count=" + count + "|progress_mutated=false|order_mutated=false|disk_durability=unverified");
}
@addMethod(CR4MapMenu)
function TravelerDeferralBridgeIntent(requestId : int, context : string) : bool
{
    return requestId > 0 && travelerDeferralBridgeActive && travelerDeferralBridgeLast == requestId && context == travelerDeferralBridgeContext &&
        travelerJournalBrowserActive && travelerDeferralBridgeOwner == travelerJournalBrowserOwner && travelerDeferralBridgeGeneration == travelerJournalBrowserGeneration &&
        travelerFollowCatalogueReady && travelerDeferralBridgeCatalogue == travelerFollowCatalogueRequest && travelerDeferralBridgeCatalogueContext == travelerFollowCatalogueContext &&
        travelerDeferralBridgeOwner == travelerFollowCatalogueOwner && travelerDeferralBridgeGeneration == travelerFollowCatalogueGeneration;
}
@addMethod(CR4MapMenu)
function TravelerDeferralBridgeNativeCurrent(requestId : int, context : string, game : CR4Game) : bool
{
    var nativeCurrent : bool;
    if (!game || theGame != game || !thePlayer || !TravelerDeferralBridgeIntent(requestId, context)) return false;
    nativeCurrent = TravelerObjectiveFollowMapCurrent(travelerDeferralBridgeOwner, travelerDeferralBridgeGeneration);
    return nativeCurrent && theGame == game && thePlayer && TravelerDeferralBridgeIntent(requestId, context);
}
@addMethod(CR4MapMenu)
function TravelerDeferralBridgeReserve(requestId : int, context : string, owner : string, generation : int) : bool
{
    if (requestId <= 0 || requestId <= travelerDeferralBridgeLast || generation <= 0 || StrLen(context) > 128 || context != owner + ":g:" + generation + ":deferrals") return false;
    // Reserve before any native getter: nested newer requests must win.
    travelerDeferralBridgeLast = requestId; travelerDeferralBridgeActive = true;
    travelerDeferralBridgeContext = context; travelerDeferralBridgeOwner = owner; travelerDeferralBridgeGeneration = generation;
    if (!TravelerDeferralBridgeNativeCurrent(requestId, context, theGame))
    {
        if (requestId == travelerDeferralBridgeLast && context == travelerDeferralBridgeContext) travelerDeferralBridgeActive = false;
        TravelerDeferralBridgeReceipt("rejected", requestId, "request", "stale_or_foreign_request", false, 0);
        return false;
    }
    return true;
}
@addMethod(CR4MapMenu)
event OnPlannerCancelDeferralRequest(requestId : int, context : string) : void
{
    if (requestId == travelerDeferralBridgeLast && context == travelerDeferralBridgeContext)
    {
        travelerDeferralBridgeActive = false; travelerDeferralBridgeReadReady = false;
        TravelerPlannerCancelDeferral(requestId);
        TravelerDeferralBridgeReceipt("cancelled", requestId, "request", "", false, 0);
    }
}
@addMethod(CR4MapMenu)
function TravelerDeferralBridgePublish(requestId : int, context : string, kind : string, action : string, questId : string, objectiveId : string, reason : string, applied : bool, game : CR4Game, data : TravelerPlannerDeferredSnapshot) : void
{
    var storage : CScriptedFlashValueStorage;
    var envelope, row : CScriptedFlashObject;
    var records, history : CScriptedFlashArray;
    var player : CR4Player;
    var region, regionCheck : TravelerPlannerRegionSnapshot;
    var level, i, rowCount : int;
    if (!TravelerDeferralBridgeNativeCurrent(requestId, context, game)) return;
    storage = GetMenuFlashValueStorage(); player = thePlayer;
    if (!storage || !player) return;
    level = player.GetLevel();
    region = game.TravelerPlannerRegionRead();
    if (reason == "" && (!data.success || level < 1 || level > 1000)) reason = "readback_unavailable";
    envelope = storage.CreateTempFlashObject(); records = storage.CreateTempFlashArray(); history = storage.CreateTempFlashArray();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("context", context);
    envelope.SetMemberFlashString("kind", kind);
    envelope.SetMemberFlashString("action", action);
    envelope.SetMemberFlashString("questId", questId);
    envelope.SetMemberFlashString("objectiveId", objectiveId);
    envelope.SetMemberFlashString("owner", travelerDeferralBridgeOwner);
    envelope.SetMemberFlashInt("bindingGeneration", travelerDeferralBridgeGeneration);
    envelope.SetMemberFlashInt("catalogueRequestId", travelerDeferralBridgeCatalogue);
    envelope.SetMemberFlashString("catalogueContext", travelerDeferralBridgeCatalogueContext);
    envelope.SetMemberFlashBool("success", reason == "" && data.success);
    envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashBool("applied", applied);
    envelope.SetMemberFlashInt("loadSerial", data.loadSerial);
    envelope.SetMemberFlashInt("checkpointRevision", data.checkpointRevision);
    envelope.SetMemberFlashInt("deferralRevision", data.deferralRevision);
    envelope.SetMemberFlashInt("playerLevel", level);
    envelope.SetMemberFlashString("levelSource", "native_player_level");
    envelope.SetMemberFlashBool("regionProducerVerified", region.success && region.loadSerial == data.loadSerial && region.checkpointRevision == data.checkpointRevision && region.deferralRevision == data.deferralRevision);
    envelope.SetMemberFlashBool("canNavigate", false);
    if (reason == "" && data.success)
    {
        rowCount = data.records.Size();
        for (i = 0; i < data.records.Size(); i += 1)
        {
            row = storage.CreateTempFlashObject();
            row.SetMemberFlashString("questId", data.records[i].questId);
            row.SetMemberFlashString("objectiveId", data.records[i].objectiveId);
            row.SetMemberFlashString("condition", data.records[i].condition);
            row.SetMemberFlashInt("level", data.records[i].level);
            row.SetMemberFlashString("regionId", data.records[i].regionId);
            row.SetMemberFlashInt("visitSerial", data.records[i].visitSerial);
            records.PushBackFlashObject(row);
        }
        for (i = 0; i < data.visitHistory.Size(); i += 1)
        {
            row = storage.CreateTempFlashObject();
            row.SetMemberFlashString("regionId", data.visitHistory[i].regionId);
            row.SetMemberFlashInt("visitSerial", data.visitHistory[i].visitSerial);
            history.PushBackFlashObject(row);
        }
    }
    envelope.SetMemberFlashArray("records", records); envelope.SetMemberFlashArray("visitHistory", history);
    if (!TravelerDeferralBridgeNativeCurrent(requestId, context, game)) return;
    if (player.GetLevel() != level) return;
    if (region.success)
    {
        regionCheck = game.TravelerPlannerRegionRead();
        if (!regionCheck.success || regionCheck.regionId != region.regionId || regionCheck.visitSerial != region.visitSerial || regionCheck.loadSerial != data.loadSerial || regionCheck.checkpointRevision != data.checkpointRevision || regionCheck.deferralRevision != data.deferralRevision) return;
    }
    if (!TravelerDeferralBridgeNativeCurrent(requestId, context, game)) return;
    // No native getter follows the final intent/player/checkpoint fence.
    if (theGame != game || thePlayer != player || !TravelerDeferralBridgeIntent(requestId, context) || !game.TravelerPlannerCheckpointCurrent(data.loadSerial, data.checkpointRevision)) return;
    if (kind == "read" && reason == "" && data.success)
    {
        travelerDeferralBridgeReadOwner = travelerDeferralBridgeOwner; travelerDeferralBridgeReadGeneration = travelerDeferralBridgeGeneration;
        travelerDeferralBridgeReadCatalogue = travelerDeferralBridgeCatalogue; travelerDeferralBridgeReadCatalogueContext = travelerDeferralBridgeCatalogueContext;
        travelerDeferralBridgeRead = requestId; travelerDeferralBridgeLoad = data.loadSerial;
        travelerDeferralBridgeRevision = data.checkpointRevision; travelerDeferralBridgeComponent = data.deferralRevision;
        travelerDeferralBridgeReadReady = true;
    }
    travelerDeferralBridgeActive = false;
    TravelerDeferralBridgeReceipt("published", requestId, kind, reason, applied, rowCount);
    storage.SetFlashObject("map.planner.deferrals", envelope);
}
@addMethod(CR4MapMenu)
event OnPlannerReadDeferrals(requestId : int, context : string, owner : string, generation : int, catalogueRequestId : int, catalogueContext : string) : void
{
    var game : CR4Game;
    var checkpoint : TravelerPlannerCheckpointState;
    var data : TravelerPlannerDeferredSnapshot;
    if (requestId <= travelerDeferralBridgeLast) return false;
    if (!travelerFollowCatalogueReady || catalogueRequestId != travelerFollowCatalogueRequest || catalogueContext != travelerFollowCatalogueContext || owner != travelerFollowCatalogueOwner || generation != travelerFollowCatalogueGeneration) return false;
    travelerDeferralBridgeCatalogue = catalogueRequestId; travelerDeferralBridgeCatalogueContext = catalogueContext;
    if (!TravelerDeferralBridgeReserve(requestId, context, owner, generation)) return false;
    travelerDeferralBridgeReadReady = false;
    game = theGame; checkpoint = game.TravelerPlannerCheckpointRead();
    if (!TravelerDeferralBridgeNativeCurrent(requestId, context, game)) return false;
    data = game.TravelerPlannerReadDeferrals(checkpoint.loadSerial, checkpoint.revision);
    TravelerDeferralBridgePublish(requestId, context, "read", "", "", "", data.reason, false, game, data);
}
@addMethod(CR4MapMenu)
event OnPlannerApplyDeferral(requestId : int, context : string, owner : string, generation : int, readRequestId : int, loadSerial : int, checkpointRevision : int, deferralRevision : int, questId : string, objectiveId : string, action : string) : void
{
    var game : CR4Game;
    var checkpoint : TravelerPlannerCheckpointState;
    var data : TravelerPlannerDeferredSnapshot;
    var reason : string;
    var applied : bool;
    if (!TravelerDeferralBridgeReserve(requestId, context, owner, generation)) return false;
    game = theGame;
    if (!travelerDeferralBridgeReadReady || owner != travelerDeferralBridgeReadOwner || generation != travelerDeferralBridgeReadGeneration || travelerDeferralBridgeCatalogue != travelerDeferralBridgeReadCatalogue || travelerDeferralBridgeCatalogueContext != travelerDeferralBridgeReadCatalogueContext || readRequestId != travelerDeferralBridgeRead || loadSerial != travelerDeferralBridgeLoad || checkpointRevision != travelerDeferralBridgeRevision || deferralRevision != travelerDeferralBridgeComponent) reason = "read_snapshot_mismatch";
    travelerDeferralBridgeReadReady = false;
    // Malformed identities/actions never become an unbounded failure echo.
    if (StrLen(action) > 32 || (action == "resume_levels" && (questId != "" || objectiveId != "")) || (action != "resume_levels" && !traveler_manual_selection_identity(questId, objectiveId)))
    {
        if (requestId == travelerDeferralBridgeLast && context == travelerDeferralBridgeContext) travelerDeferralBridgeActive = false;
        TravelerDeferralBridgeReceipt("rejected", requestId, "apply", "invalid_identity_or_action_bound", false, 0);
        return false;
    }
    if (reason == "" && action != "manual" && action != "next_level" && action != "next_region_visit" && action != "restore" && action != "resume_levels") reason = "invalid_action";
    if (reason == "" && !TravelerDeferralBridgeNativeCurrent(requestId, context, game)) return false;
    if (reason == "") reason = game.TravelerPlannerChangeDeferral(this, owner, generation, loadSerial, checkpointRevision, deferralRevision, requestId, questId, objectiveId, action, action == "restore", context);
    applied = reason == "";
    if (!TravelerDeferralBridgeNativeCurrent(requestId, context, game)) return false;
    checkpoint = game.TravelerPlannerCheckpointRead();
    data = game.TravelerPlannerReadDeferrals(checkpoint.loadSerial, checkpoint.revision);
    if (reason == "" && !data.success) reason = "readback_unavailable";
    TravelerDeferralBridgePublish(requestId, context, "apply", action, questId, objectiveId, reason, applied, game, data);
}

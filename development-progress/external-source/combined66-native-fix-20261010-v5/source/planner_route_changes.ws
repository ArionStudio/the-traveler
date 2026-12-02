// Transient factual outcome metadata only. Never route authority, story coverage,
// routine HUD messages, progress/order/tracking writes or a substitute for alerts.
struct TravelerRouteChange
{
    var sequence, loadSerial, revision, deferralRevision, fromOrdinal, ordinal : int;
    var kind, reason, fromQuestId, fromObjectiveId, questId, objectiveId : string;
}
struct TravelerRouteChangeSnapshot
{
    var success : bool;
    var loadSerial, revision, deferralRevision, historySerial : int;
    var records : array<TravelerRouteChange>;
}
@addField(CR4Game)
private var travelerRouteChangeSerial : int;
@addField(CR4Game)
private var travelerRouteChangeRecords : array<TravelerRouteChange>;
@addField(CR4Game)
private var travelerRouteChangeLastStopEpoch : int;
@addMethod(CR4Game)
function TravelerRouteChangeReason(reason : string) : string
{
    if (reason == "choice_required" || reason == "region_producer_unavailable" || reason == "no_remaining_destination" ||
        reason == "no_pin" || reason == "ambiguous_native_markers" || reason == "no_visible_native_pin" || reason == "objective_unavailable" ||
        reason == "outside_current_world_or_unresolved" || reason == "outside_streamed_range" || reason == "no_path_within_streamed_corridor" ||
        reason == "endpoint_not_walkable" || reason == "endpoint_floor_mismatch" || reason == "endpoint_unavailable" || reason == "endpoint_changed" ||
        reason == "search_area_or_invalid_radius" || reason == "search_area_or_invalid_position" || reason == "native_pin_identity_mismatch" ||
        reason == "checkpoint_or_player_changed" || reason == "native_context_changed" || reason == "job_expired" || reason == "search_expired" ||
        reason == "selection_change_cap" || reason == "start_drift_restart_cap" || reason == "frame_budget" || reason == "frame_budget_or_context" ||
        reason == "adoption_failed") return reason;
    return "coverage_unavailable";
}
@addMethod(CR4Game)
function TravelerRouteChangeAppend(record : TravelerRouteChange) : void
{
    var previous : TravelerRouteChange;
    if (travelerRouteChangeSerial >= 2147483647 || record.loadSerial <= 0 || record.revision < 0 || record.deferralRevision < 0 ||
        record.fromOrdinal < 0 || record.fromOrdinal >= 64 || !traveler_manual_selection_identity(record.fromQuestId, record.fromObjectiveId)) return;
    if (record.kind == "guidance_unavailable")
    {
        if (record.questId != "" || record.objectiveId != "" || record.ordinal != -1) return;
        record.reason = TravelerRouteChangeReason(record.reason);
    }
    else if (record.kind == "destination_changed" || record.kind == "geometry_refreshed")
    {
        if (!traveler_manual_selection_identity(record.questId, record.objectiveId) || record.ordinal < 0 || record.ordinal >= 64) return;
        if (record.kind == "geometry_refreshed" && (record.fromQuestId != record.questId || record.fromObjectiveId != record.objectiveId || record.reason != "fresh_native_geometry")) return;
        if (record.kind == "destination_changed" && (record.fromQuestId == record.questId && record.fromObjectiveId == record.objectiveId)) return;
        if (record.kind == "destination_changed" && record.reason != "native_selected_order_reconciled" && record.reason != "previous_stop_completed" && record.reason != "previous_stop_unavailable") return;
    }
    else return;
    if (travelerRouteChangeRecords.Size() > 0)
    {
        previous = travelerRouteChangeRecords[travelerRouteChangeRecords.Size()-1];
        if (previous.loadSerial == record.loadSerial && previous.revision == record.revision && previous.deferralRevision == record.deferralRevision &&
            previous.kind == record.kind && previous.reason == record.reason && previous.fromQuestId == record.fromQuestId && previous.fromObjectiveId == record.fromObjectiveId &&
            previous.questId == record.questId && previous.objectiveId == record.objectiveId) return;
    }
    travelerRouteChangeSerial += 1;record.sequence = travelerRouteChangeSerial;
    if (travelerRouteChangeRecords.Size() >= 16) travelerRouteChangeRecords.Erase(0);
    travelerRouteChangeRecords.PushBack(record);
    LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_CHANGE|sequence=" + record.sequence + "|kind=" + record.kind + "|reason=" + record.reason + "|authority=false");
}
@wrapMethod(CR4Game)
function TravelerGroundSuccessorAccept(epoch : int, world : CWorld, journal : CWitcherJournalManager, manager : CCommonMapManager, player : CGameplayEntity,
    questId : string, objectiveId : string, pinTag : string, loadSerial : int, revision : int, work : TravelerGroundSearch) : int
{
    var previous, current : TravelerGroundSelectedOrigin;
    var record : TravelerRouteChange;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var resolved : TravelerManualSelectionResult;
    var serial : int;
    previous = travelerGroundSuccessorSeed;
    serial = wrappedMethod(epoch, world, journal, manager, player, questId, objectiveId, pinTag, loadSerial, revision, work);
    current = travelerGroundSelectedOrigin;
    if (serial <= 0 || !TravelerGroundGuidanceNextContentIntent(serial) || current.serial != serial || current.questId != questId || current.objectiveId != objectiveId ||
        previous.loadSerial != current.loadSerial || previous.revision != current.revision || previous.deferralRevision != current.deferralRevision) return serial;
    record.loadSerial = current.loadSerial;record.revision = current.revision;record.deferralRevision = current.deferralRevision;
    record.fromQuestId = previous.questId;record.fromObjectiveId = previous.objectiveId;record.fromOrdinal = previous.orderIndex;
    record.questId = current.questId;record.objectiveId = current.objectiveId;record.ordinal = current.orderIndex;
    record.kind = "destination_changed";record.reason = "native_selected_order_reconciled";
    if (previous.questId == current.questId && previous.objectiveId == current.objectiveId) { record.kind = "geometry_refreshed";record.reason = "fresh_native_geometry"; }
    else
    {
        pair.questId = previous.questId;pair.objectiveId = previous.objectiveId;pairs.PushBack(pair);
        resolved = traveler_manual_selection_resolve(journal, pairs);
        if (resolved.success && resolved.rows.Size() == 1)
        {
            if (resolved.rows[0].completed) record.reason = "previous_stop_completed";
            else if (!resolved.rows[0].available) record.reason = "previous_stop_unavailable";
        }
    }
    // Only fresh native status can label completion/availability. All getters
    // precede final exact accepted-role/game/player/checkpoint/deferral fences.
    if (GetJournalManager() != journal || GetCommonMapManager() != manager || GetWorld() != world) return serial;
    if (theGame != this || thePlayer != player || travelerGroundSelectedOrigin.serial != serial || !TravelerGroundGuidanceNextContentIntent(serial)) return serial;
    TravelerRouteChangeAppend(record);return serial;
}
@wrapMethod(CR4Game)
function TravelerGroundSuccessorStop(epoch : int, reason : string) : void
{
    var previous : TravelerGroundSelectedOrigin;
    var record : TravelerRouteChange;
    var owned : bool;
    previous = travelerGroundSuccessorSeed;owned = epoch == travelerGroundSuccessorEpoch && travelerGroundSuccessorActive;
    wrappedMethod(epoch, reason);
    if (!owned || travelerGroundSuccessorActive || theGame != this || thePlayer != previous.player || travelerGroundGuidance.serial != previous.serial ||
        !TravelerPlannerCheckpointCurrent(previous.loadSerial, previous.revision) || travelerPlannerDeferredRevision != previous.deferralRevision || travelerRouteChangeLastStopEpoch == epoch) return;
    travelerRouteChangeLastStopEpoch = epoch;
    record.loadSerial = previous.loadSerial;record.revision = previous.revision;record.deferralRevision = previous.deferralRevision;
    record.fromQuestId = previous.questId;record.fromObjectiveId = previous.objectiveId;record.fromOrdinal = previous.orderIndex;record.ordinal = -1;
    record.kind = "guidance_unavailable";record.reason = TravelerRouteChangeReason(reason);TravelerRouteChangeAppend(record);
}
@addMethod(CR4Game)
function TravelerRouteChangesRead(loadSerial : int, revision : int, deferralRevision : int) : TravelerRouteChangeSnapshot
{
    var result : TravelerRouteChangeSnapshot;
    var i : int;
    if (theGame != this || !TravelerPlannerCheckpointCurrent(loadSerial, revision) || travelerPlannerDeferredRevision != deferralRevision) return result;
    result.loadSerial = loadSerial;result.revision = revision;result.deferralRevision = deferralRevision;result.historySerial = travelerRouteChangeSerial;
    for (i = 0; i < travelerRouteChangeRecords.Size(); i += 1)
        if (travelerRouteChangeRecords[i].loadSerial == loadSerial) result.records.PushBack(travelerRouteChangeRecords[i]);
    result.success = true;return result;
}
@addMethod(CR4Game)
function TravelerRouteChangesIntent(historySerial : int, loadSerial : int, revision : int, deferralRevision : int) : bool
{
    return theGame == this && historySerial == travelerRouteChangeSerial && TravelerPlannerCheckpointCurrent(loadSerial, revision) && travelerPlannerDeferredRevision == deferralRevision;
}
@addField(CR4MapMenu)
private var travelerRouteChangesRequest : int;
@addField(CR4MapMenu)
private var travelerRouteChangesContext : string;
@addField(CR4MapMenu)
private var travelerRouteChangesOwner : string;
@addField(CR4MapMenu)
private var travelerRouteChangesGeneration : int;
@addField(CR4MapMenu)
private var travelerRouteChangesActive : bool;
@addMethod(CR4MapMenu)
function TravelerRouteChangesMapIntent(requestId : int, context : string) : bool
{
    return travelerRouteChangesActive && travelerRouteChangesRequest == requestId && travelerRouteChangesContext == context &&
        travelerJournalBrowserActive && travelerJournalBrowserOwner == travelerRouteChangesOwner && travelerJournalBrowserGeneration == travelerRouteChangesGeneration;
}
@addMethod(CR4MapMenu)
function TravelerRouteChangesReceipt(stage : string, requestId : int, reason : string) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_CHANGE|stage=" + stage + "|request=" + requestId + "|reason=" + reason + "|authority=false");
}
@addMethod(CR4MapMenu)
event OnPlannerCancelRouteChanges(requestId : int, context : string) : void
{
    if (travelerRouteChangesRequest == requestId && travelerRouteChangesContext == context) travelerRouteChangesActive = false;
    return true;
}
@addMethod(CR4MapMenu)
event OnPlannerReadRouteChanges(requestId : int, context : string, owner : string, generation : int, loadSerial : int, revision : int, deferralRevision : int) : void
{
    var game : CR4Game;
    var data : TravelerRouteChangeSnapshot;
    var storage : CScriptedFlashValueStorage;
    var envelope, row : CScriptedFlashObject;
    var records : CScriptedFlashArray;
    var i : int;
    TravelerRouteChangesReceipt("read_attempt", requestId, "");
    if (requestId <= 0 || requestId <= travelerRouteChangesRequest || generation <= 0 || StrLen(context) > 128 || context != owner + ":g:" + generation + ":route-changes" || loadSerial <= 0 || revision < 0 || deferralRevision < 0)
    { TravelerRouteChangesReceipt("rejected", requestId, "invalid_scope_or_replay");return false; }
    travelerRouteChangesRequest = requestId;travelerRouteChangesContext = context;travelerRouteChangesOwner = owner;travelerRouteChangesGeneration = generation;travelerRouteChangesActive = true;
    game = theGame;
    if (!game || !TravelerObjectiveFollowMapCurrent(owner, generation) || !TravelerRouteChangesMapIntent(requestId, context))
    { TravelerRouteChangesReceipt("rejected", requestId, "native_context_changed");return false; }
    data = game.TravelerRouteChangesRead(loadSerial, revision, deferralRevision);storage = GetMenuFlashValueStorage();
    if (!storage || !data.success || !TravelerRouteChangesMapIntent(requestId, context))
    { TravelerRouteChangesReceipt("rejected", requestId, "read_or_storage_unavailable");return false; }
    envelope = storage.CreateTempFlashObject();records = storage.CreateTempFlashArray();
    envelope.SetMemberFlashInt("schemaVersion", 1);envelope.SetMemberFlashInt("requestId", requestId);envelope.SetMemberFlashString("context", context);
    envelope.SetMemberFlashString("owner", owner);envelope.SetMemberFlashInt("bindingGeneration", generation);
    envelope.SetMemberFlashInt("loadSerial", data.loadSerial);envelope.SetMemberFlashInt("checkpointRevision", data.revision);envelope.SetMemberFlashInt("deferralRevision", data.deferralRevision);
    envelope.SetMemberFlashInt("historySerial", data.historySerial);envelope.SetMemberFlashBool("success", true);envelope.SetMemberFlashBool("authority", false);
    for (i = 0; i < data.records.Size(); i += 1)
    {
        row = storage.CreateTempFlashObject();row.SetMemberFlashInt("sequence", data.records[i].sequence);row.SetMemberFlashInt("loadSerial", data.records[i].loadSerial);
        row.SetMemberFlashInt("checkpointRevision", data.records[i].revision);row.SetMemberFlashInt("deferralRevision", data.records[i].deferralRevision);
        row.SetMemberFlashInt("fromOrdinal", data.records[i].fromOrdinal);row.SetMemberFlashInt("ordinal", data.records[i].ordinal);
        row.SetMemberFlashString("kind", data.records[i].kind);row.SetMemberFlashString("reason", data.records[i].reason);
        row.SetMemberFlashString("fromQuestId", data.records[i].fromQuestId);row.SetMemberFlashString("fromObjectiveId", data.records[i].fromObjectiveId);
        row.SetMemberFlashString("questId", data.records[i].questId);row.SetMemberFlashString("objectiveId", data.records[i].objectiveId);records.PushBackFlashObject(row);
    }
    envelope.SetMemberFlashArray("records", records);
    if (!TravelerObjectiveFollowMapCurrent(owner, generation))
    { TravelerRouteChangesReceipt("rejected", requestId, "native_context_changed");return false; }
    if (theGame != game || !TravelerRouteChangesMapIntent(requestId, context) || !game.TravelerRouteChangesIntent(data.historySerial, loadSerial, revision, deferralRevision))
    { TravelerRouteChangesReceipt("rejected", requestId, "intent_or_history_changed");return false; }
    travelerRouteChangesActive = false;
    LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_CHANGE|stage=published|request=" + requestId + "|rows=" + data.records.Size() + "|authority=false");
    storage.SetFlashObject("map.planner.route.changes", envelope);return true;
}

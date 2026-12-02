// Read-only distance observations from the existing Selected corridor producer.
// Never a travel-time graph, route optimizer, membership write or prerequisite proof.
@addMethod(CR4Game)
function TravelerJourneyWindowIntent(epoch : int, index : int, serial : int, observedAt : int, loadSerial : int, revision : int, deferralRevision : int) : bool
{
    return TravelerGroundLookaheadIntent(epoch) && travelerGroundLookaheadIndex == index &&
        travelerGroundLookaheadSnapshot.success && travelerGroundLookaheadSnapshot.serial == serial && travelerGroundLookaheadSnapshot.observedAt == observedAt &&
        TravelerPlannerCheckpointCurrent(loadSerial, revision) && travelerPlannerDeferredRevision == deferralRevision &&
        travelerGroundLookaheadSnapshot.loadSerial == loadSerial && travelerGroundLookaheadSnapshot.revision == revision && travelerGroundLookaheadSnapshot.deferralRevision == deferralRevision;
}
@addMethod(CR4Game)
function TravelerJourneyWindowEpoch() : int { return travelerGroundLookaheadEpoch; }
@addMethod(CR4Game)
function TravelerJourneyWindowIndex() : int { return travelerGroundLookaheadIndex; }
@addMethod(CR4Game)
function TravelerJourneyWindowWorld() : string { return travelerGroundLookaheadAnchor.worldPath; }
@addField(CR4MapMenu)
private var travelerJourneyWindowRequest : int;
@addField(CR4MapMenu)
private var travelerJourneyWindowGeneration : int;
@addField(CR4MapMenu)
private var travelerJourneyWindowCatalogue : int;
@addField(CR4MapMenu)
private var travelerJourneyWindowContext : string;
@addField(CR4MapMenu)
private var travelerJourneyWindowOwner : string;
@addField(CR4MapMenu)
private var travelerJourneyWindowCatalogueContext : string;
@addField(CR4MapMenu)
private var travelerJourneyWindowActive : bool;
@addMethod(CR4MapMenu)
function TravelerJourneyWindowMapIntent(requestId : int, context : string) : bool
{
    return travelerJourneyWindowActive && travelerJourneyWindowRequest == requestId && travelerJourneyWindowContext == context &&
        travelerJournalBrowserActive && travelerJournalBrowserOwner == travelerJourneyWindowOwner && travelerJournalBrowserGeneration == travelerJourneyWindowGeneration &&
        travelerFollowCatalogueReady && travelerFollowCatalogueOwner == travelerJourneyWindowOwner && travelerFollowCatalogueGeneration == travelerJourneyWindowGeneration &&
        travelerFollowCatalogueRequest == travelerJourneyWindowCatalogue && travelerFollowCatalogueContext == travelerJourneyWindowCatalogueContext &&
        m_menuState == 'GlobalMap' && m_configUICalled;
}
@addMethod(CR4MapMenu)
event OnPlannerCancelJourneyGroundWindow(requestId : int, context : string) : void
{
    if (travelerJourneyWindowRequest == requestId && travelerJourneyWindowContext == context) travelerJourneyWindowActive = false;
    return true;
}
@addMethod(CR4MapMenu)
event OnPlannerReadJourneyGroundWindow(requestId : int, context : string, owner : string, generation : int, catalogueRequestId : int, catalogueContext : string, loadSerial : int, revision : int, deferralRevision : int) : void
{
    var game : CR4Game;
    var data, fresh : TravelerGroundLookaheadSnapshot;
    var storage : CScriptedFlashValueStorage;
    var envelope, row : CScriptedFlashObject;
    var legs : CScriptedFlashArray;
    var epoch, index, started, lease, i : int;
    var worldPath : string;
    if (requestId <= 0 || requestId <= travelerJourneyWindowRequest || generation <= 0 || StrLen(owner) == 0 || StrLen(owner) > 96 || StrLen(context) > 128 ||
        context != owner + ":g:" + generation + ":journey-window" || catalogueRequestId <= 0 || loadSerial <= 0 || revision < 0 || deferralRevision < 0 ||
        !travelerFollowCatalogueReady || catalogueRequestId != travelerFollowCatalogueRequest || catalogueContext != travelerFollowCatalogueContext ||
        owner != travelerFollowCatalogueOwner || generation != travelerFollowCatalogueGeneration) return false;
    travelerJourneyWindowRequest = requestId;travelerJourneyWindowContext = context;travelerJourneyWindowOwner = owner;travelerJourneyWindowGeneration = generation;
    travelerJourneyWindowCatalogue = catalogueRequestId;travelerJourneyWindowCatalogueContext = catalogueContext;travelerJourneyWindowActive = true;
    game = theGame;if (!game) return false;started = game.GetLocalTimeAsMilliseconds();
    if (!game || !TravelerObjectiveFollowMapCurrent(owner, generation) || !TravelerJourneyWindowMapIntent(requestId, context)) return false;
    epoch = game.TravelerJourneyWindowEpoch();index = game.TravelerJourneyWindowIndex();worldPath = game.TravelerJourneyWindowWorld();
    data = game.TravelerGroundLookaheadRead();
    if (!data.success || !data.windowOnly || data.travelTimeVerified || data.globalRouteVerified || data.legs.Size() == 0 || data.legs.Size() > 20 ||
        StrLen(worldPath) == 0 || !game.TravelerJourneyWindowIntent(epoch, index, data.serial, data.observedAt, loadSerial, revision, deferralRevision)) return false;
    // Stamp before serialization. AS subtracts the entire request RTT again.
    lease = 15000 - (started - data.observedAt);
    if (lease <= 0 || lease > 15000) return false;
    storage = GetMenuFlashValueStorage();if (!storage) return false;
    envelope = storage.CreateTempFlashObject();legs = storage.CreateTempFlashArray();
    envelope.SetMemberFlashInt("schemaVersion", 1);envelope.SetMemberFlashInt("requestId", requestId);envelope.SetMemberFlashString("context", context);
    envelope.SetMemberFlashString("owner", owner);envelope.SetMemberFlashInt("bindingGeneration", generation);
    envelope.SetMemberFlashInt("catalogueRequestId", catalogueRequestId);envelope.SetMemberFlashString("catalogueContext", catalogueContext);
    envelope.SetMemberFlashInt("loadSerial", loadSerial);envelope.SetMemberFlashInt("checkpointRevision", revision);envelope.SetMemberFlashInt("deferralRevision", deferralRevision);
    envelope.SetMemberFlashInt("corridorSerial", data.serial);envelope.SetMemberFlashInt("lookaheadEpoch", epoch);envelope.SetMemberFlashInt("observedAt", data.observedAt);
    envelope.SetMemberFlashInt("leaseRemainingMs", lease);envelope.SetMemberFlashString("worldPath", worldPath);
    envelope.SetMemberFlashString("corridorScope", "adjacent_selected_corridors");envelope.SetMemberFlashString("reason", data.reason);
    envelope.SetMemberFlashBool("windowOnly", true);envelope.SetMemberFlashBool("completeWindowCoverage", data.completeCoverage);
    envelope.SetMemberFlashBool("travelTimeVerified", false);envelope.SetMemberFlashBool("globalRouteVerified", false);envelope.SetMemberFlashBool("optimized", false);
    envelope.SetMemberFlashString("prerequisiteCoverage", "unknown");envelope.SetMemberFlashNumber("knownDistanceMetres", data.knownDistanceMetres);
    for (i = 0; i < data.legs.Size(); i += 1)
    {
        row = storage.CreateTempFlashObject();row.SetMemberFlashInt("fromOrdinal", data.legs[i].fromOrdinal);row.SetMemberFlashInt("ordinal", data.legs[i].ordinal);
        row.SetMemberFlashString("fromQuestId", data.legs[i].fromQuestId);row.SetMemberFlashString("fromObjectiveId", data.legs[i].fromObjectiveId);
        row.SetMemberFlashString("questId", data.legs[i].questId);row.SetMemberFlashString("objectiveId", data.legs[i].objectiveId);
        row.SetMemberFlashString("coverage", data.legs[i].coverage);row.SetMemberFlashString("reason", data.legs[i].reason);
        row.SetMemberFlashNumber("distanceMetres", data.legs[i].distanceMetres);legs.PushBackFlashObject(row);
    }
    envelope.SetMemberFlashArray("legs", legs);
    if (!TravelerObjectiveFollowMapCurrent(owner, generation)) return false;
    // Recheck actual endpoints AFTER every Flash construction getter. Pure fences
    // follow this read, so cancel/newer scope cannot be retired by this response.
    fresh = game.TravelerGroundLookaheadRead();
    if (!TravelerObjectiveFollowMapCurrent(owner, generation)) return false;
    if (!fresh.success || fresh.serial != data.serial || fresh.observedAt != data.observedAt || traveler_manual_selection_clock(started) != "" || theGame != game ||
        !TravelerJourneyWindowMapIntent(requestId, context) || !game.TravelerJourneyWindowIntent(epoch, index, data.serial, data.observedAt, loadSerial, revision, deferralRevision)) return false;
    travelerJourneyWindowActive = false;
    storage.SetFlashObject("map.planner.journey.ground.window", envelope);return true;
}

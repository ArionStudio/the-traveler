// Private production consumer, enabled only by actually accepted Selected-origin
// geometry. Current saved order, native completion/availability and deferrals;
// no nearest activity, progress/order/tracking writes or inferred prerequisites.
struct TravelerGroundSuccessorChoice
{
    var success : bool;
    var reason : string;
    var origin : TravelerGroundSelectedOrigin;
}
struct TravelerGroundSuccessorEndpoint
{
    var success : bool;
    var reason : string;
    var target : TravelerGroundGuidance;
}
@addField(CR4Game)
private var travelerGroundSuccessorSeed : TravelerGroundSelectedOrigin;
@addField(CR4Game)
private var travelerGroundSuccessorActive : bool;
@addField(CR4Game)
private var travelerGroundSuccessorPending : bool;
@addField(CR4Game)
private var travelerGroundSuccessorExecuting : bool;
@addField(CR4Game)
private var travelerGroundSuccessorEpoch : int;
@addField(CR4Game)
private var travelerGroundSuccessorChoice : TravelerGroundSelectedOrigin;
@addField(CR4Game)
private var travelerGroundSuccessorTarget : TravelerGroundGuidance;
@addField(CR4Game)
private var travelerGroundSuccessorWork : TravelerStreamedGroundSearch;
@addField(CR4Game)
private var travelerGroundSuccessorPhase : int;
@addField(CR4Game)
private var travelerGroundSuccessorStarted : int;
@addField(CR4Game)
private var travelerGroundSuccessorLastStep : int;
@addField(CR4Game)
private var travelerGroundSuccessorRestarts : int;
@addField(CR4Game)
private var travelerGroundSuccessorReselections : int;
@addField(CR4Game)
private var travelerGroundSuccessorJobStarted : int;
@addField(CR4Game)
private var travelerGroundSuccessorPollStarted : int;
@addMethod(CR4Game)
function TravelerGroundSuccessorIntent(epoch : int) : bool
{
    return theGame == this && travelerGroundSuccessorActive && epoch > 0 && epoch == travelerGroundSuccessorEpoch &&
        thePlayer == travelerGroundSuccessorSeed.player && TravelerPlannerCheckpointCurrent(travelerGroundSuccessorSeed.loadSerial, travelerGroundSuccessorSeed.revision) &&
        travelerPlannerDeferredRevision == travelerGroundSuccessorSeed.deferralRevision;
}
@addMethod(CR4Game)
function TravelerGroundSuccessorNativeCurrent(epoch : int) : bool
{
    var seed : TravelerGroundSelectedOrigin;
    seed = travelerGroundSuccessorSeed;
    if (!TravelerGroundSuccessorIntent(epoch) || !seed.player || !seed.player.IsAlive()) return false;
    if (GetJournalManager() != seed.journal || GetCommonMapManager() != seed.manager || GetWorld() != seed.world) return false;
    return TravelerGroundSuccessorIntent(epoch);
}
@addMethod(CR4Game)
function TravelerGroundSuccessorStop(epoch : int, reason : string) : void
{
    var serial : int;
    if (epoch != travelerGroundSuccessorEpoch) return;
    serial = travelerGroundSuccessorSeed.serial;
    travelerGroundSuccessorActive = false;travelerGroundSuccessorPending = false;
    // Only our old, accepted Selected serial. Never clear an intervening route.
    if (serial > 0 && travelerGroundGuidance.serial == serial && travelerGroundGuidanceSerial == serial) TravelerGroundGuidanceClear(serial);
    LogChannel('TheTravelerProbe', "TRAVELER_GROUND_SUCCESSOR|stage=unavailable|epoch=" + epoch + "|reason=" + reason + "|scope=verified_local_corridor|dependencies=unknown");
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceClear(serial : int) : void
{
    wrappedMethod(serial);
    if (serial == 0 || serial == travelerGroundSuccessorSeed.serial)
    {
        travelerGroundSuccessorActive = false;travelerGroundSuccessorPending = false;
        if (travelerGroundSuccessorEpoch < 2147483647) travelerGroundSuccessorEpoch += 1;
    }
}
@wrapMethod(CR4Game)
function TravelerGroundRecomputeAdvance(epoch : int) : void
{
    // Wrapper order is not authority. An outer old-target reader must not spend
    // four more queries after this successor consumer has already spent four.
    if (travelerGroundSuccessorPending && travelerGroundSuccessorActive) return;
    wrappedMethod(epoch);
}
@addMethod(CR4Game)
function TravelerGroundSuccessorPick(epoch : int) : TravelerGroundSuccessorChoice
{
    var result : TravelerGroundSuccessorChoice;
    var checkpoint : TravelerPlannerCheckpointState;
    var deferred : TravelerPlannerDeferredSnapshot;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var resolved : TravelerManualSelectionResult;
    var candidate : TravelerGroundSelectedOrigin;
    var i, j, level : int;
    var skip : bool;
    if (!TravelerGroundSuccessorNativeCurrent(epoch)) { result.reason = "native_context_changed";return result; }
    candidate = travelerGroundSuccessorSeed;
    checkpoint = TravelerPlannerCheckpointRead();deferred = TravelerPlannerReadDeferrals(candidate.loadSerial, candidate.revision);
    if (!checkpoint.success || !checkpoint.initialized || checkpoint.stops.Size() > 64 || !deferred.success || deferred.deferralRevision != candidate.deferralRevision)
    { result.reason = "checkpoint_or_deferral_unavailable";return result; }
    level = candidate.player.GetLevel();if (level < 1 || level > 1000) { result.reason = "invalid_player_level";return result; }
    for (i = 0; i < checkpoint.stops.Size(); i += 1)
    { pair.questId = checkpoint.stops[i].questId;pair.objectiveId = checkpoint.stops[i].objectiveId;pairs.PushBack(pair); }
    resolved = traveler_manual_selection_resolve(candidate.journal, pairs);
    if (!resolved.success || resolved.rows.Size() != pairs.Size()) { result.reason = "journal_unavailable";return result; }
    for (i = 0; i < resolved.rows.Size(); i += 1)
    {
        if (resolved.rows[i].completed || !resolved.rows[i].available) continue;
        if (!resolved.rows[i].resolved || !resolved.rows[i].objective) { result.reason = "unresolved_selected_stop";return result; }
        if (resolved.rows[i].objective.IsMutuallyExclusive()) { result.reason = "choice_required";return result; }
        skip = false;
        for (j = 0; j < deferred.records.Size(); j += 1)
            if (deferred.records[j].questId == pairs[i].questId && deferred.records[j].objectiveId == pairs[i].objectiveId)
            {
                if (deferred.records[j].condition == "next_region_visit") { result.reason = "region_producer_unavailable";return result; }
                if (deferred.records[j].condition == "manual" || (deferred.records[j].condition == "next_level" && level <= deferred.records[j].level)) skip = true;
            }
        if (skip) continue;
        candidate.questId = pairs[i].questId;candidate.objectiveId = pairs[i].objectiveId;candidate.orderIndex = i;
        if (!TravelerGroundSelectedFirst(candidate) || !TravelerGroundSuccessorNativeCurrent(epoch) || !TravelerGroundSuccessorIntent(epoch))
        { result.reason = "selected_state_changed";return result; }
        result.origin = candidate;result.success = true;return result;
    }
    result.reason = "no_remaining_destination";return result;
}
// Original current-world native point marker only. Multiple markers or an authored
// search area are unavailable, never resolved by nearest-point/centroid guesses.
@addMethod(CR4Game)
function TravelerGroundSuccessorEndpointRead(epoch : int, candidate : TravelerGroundSelectedOrigin) : TravelerGroundSuccessorEndpoint
{
    var result : TravelerGroundSuccessorEndpoint;
    var target : TravelerGroundGuidance;
    var resolved : TravelerManualSelectionResult;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var objective : CJournalQuestObjective;
    var child : CJournalBase;
    var pin : CJournalQuestMapPin;
    var tags : array<name>;
    var pins : array<SCommonMapPinInstance>;
    var i, children, count, started : int;
    var radius : float;
    if (!TravelerGroundSuccessorNativeCurrent(epoch)) { result.reason = "native_context_changed";return result; }
    started = GetLocalTimeAsMilliseconds();
    pair.questId = candidate.questId;pair.objectiveId = candidate.objectiveId;pairs.PushBack(pair);
    resolved = traveler_manual_selection_resolve(candidate.journal, pairs);
    if (!resolved.success || resolved.rows.Size() != 1 || !resolved.rows[0].resolved || !resolved.rows[0].available)
    { result.reason = "objective_unavailable";return result; }
    objective = resolved.rows[0].objective;
    target.world = candidate.world;target.journal = candidate.journal;target.manager = candidate.manager;target.player = candidate.player;
    target.questId = candidate.questId;target.objectiveId = candidate.objectiveId;target.loadSerial = candidate.loadSerial;target.revision = candidate.revision;
    target.worldPath = candidate.world.GetDepotPath();
    if (StrLen(target.worldPath) < 1 || StrLen(target.worldPath) > 1024 || candidate.manager.GetWorldPathFromAreaType(objective.GetWorld()) != target.worldPath)
    { result.reason = "outside_current_world_or_unresolved";return result; }
    children = objective.GetNumChildren();if (children < 0 || children > 128) { result.reason = "pin_child_bound";return result; }
    for (i = 0; i < children; i += 1)
    {
        if (traveler_manual_selection_clock(started) != "") { result.reason = "frame_budget";return result; }
        child = objective.GetChild(i);if (!child) { result.reason = "invalid_pin_child";return result; }
        pin = (CJournalQuestMapPin)child;if (!pin || pin.GetMapPinID() == '') continue;
        if (tags.Contains(pin.GetMapPinID())) { result.reason = "duplicate_journal_pin";return result; }
        radius = pin.GetRadius();if (radius != 0.f) { result.reason = "search_area_or_invalid_radius";return result; }
        tags.PushBack(pin.GetMapPinID());if (tags.Size() > 32) { result.reason = "endpoint_bound";return result; }
    }
    if (tags.Size() == 0) { result.reason = "no_pin";return result; }
    pins = candidate.manager.GetMapPinInstances(target.worldPath);
    if (pins.Size() > 8192) { result.reason = "native_pin_bound";return result; }
    for (i = 0; i < pins.Size(); i += 1)
    {
        if (traveler_manual_selection_clock(started) != "") { result.reason = "frame_budget";return result; }
        if (!tags.Contains(pins[i].tag)) continue;
        if (!candidate.manager.IsQuestPinType(pins[i].type) || pins[i].guid != objective.guid)
        { result.reason = "native_pin_identity_mismatch";return result; }
        if ((!pins[i].isKnown && !pins[i].isDiscovered) || pins[i].isDisabled) continue;
        if (pins[i].radius != 0.f || pins[i].visibleRadius != 0.f || !traveler_ground_position(pins[i].position))
        { result.reason = "search_area_or_invalid_position";return result; }
        count += 1;target.pinTag = NameToString(pins[i].tag);target.target = pins[i].position;
    }
    if (count != 1 || StrLen(target.pinTag) < 1 || StrLen(target.pinTag) > 1024)
    { result.reason = count > 1 ? "ambiguous_native_markers" : "no_visible_native_pin";return result; }
    if (!traveler_ground_guidance_endpoint(target, started) || !TravelerGroundSelectedFirst(candidate) || !TravelerGroundSuccessorNativeCurrent(epoch))
    { result.reason = "endpoint_or_selected_state_changed";return result; }
    if (!TravelerGroundSuccessorIntent(epoch)) { result.reason = "superseded";return result; }
    target.active = true;result.target = target;result.success = true;return result;
}
@addMethod(CR4Game)
function TravelerGroundSuccessorAccept(epoch : int, world : CWorld, journal : CWitcherJournalManager, manager : CCommonMapManager, player : CGameplayEntity,
    questId : string, objectiveId : string, pinTag : string, loadSerial : int, revision : int, work : TravelerGroundSearch) : int
{
    var candidate : TravelerGroundSelectedOrigin;
    var serial, now : int;
    var position : Vector;
    candidate = travelerGroundSuccessorChoice;
    if (!TravelerGroundSelectedFirst(candidate) || !TravelerGroundSuccessorNativeCurrent(epoch)) return 0;
    position = player.GetWorldPosition();now = GetLocalTimeAsMilliseconds();
    if (!traveler_ground_position(position) || VecDistance(position, work.origin) > 0.1f || now < travelerGroundSuccessorJobStarted || now-travelerGroundSuccessorJobStarted > 120000 ||
        now < travelerGroundSuccessorPollStarted || now-travelerGroundSuccessorPollStarted > 25 || !TravelerGroundSuccessorNativeCurrent(epoch)) return 0;
    if (!TravelerGroundSuccessorIntent(epoch) || travelerGroundSelectedEpoch >= 2147483647 ||
        candidate.questId != questId || candidate.objectiveId != objectiveId || candidate.world != world || candidate.journal != journal || candidate.manager != manager ||
        candidate.player != player || candidate.loadSerial != loadSerial || candidate.revision != revision) return 0;
    candidate.active = true;candidate.verified = false;candidate.serial = 0;candidate.epoch = travelerGroundSelectedEpoch+1;
    travelerGroundSelectedEpoch = candidate.epoch;travelerGroundSelectedOrigin = candidate;
    serial = TravelerGroundGuidanceAccept(world, journal, manager, player, questId, objectiveId, pinTag, loadSerial, revision, work);
    if (!TravelerGroundSuccessorIntent(epoch)) return serial;
    if (serial <= 0 || !TravelerGroundGuidanceNextContentIntent(serial)) return 0;
    travelerGroundSuccessorSeed = travelerGroundSelectedOrigin;travelerGroundSuccessorPending = false;
    LogChannel('TheTravelerProbe', "TRAVELER_GROUND_SUCCESSOR|stage=successor_accepted|epoch=" + epoch + "|serial=" + serial + "|ordinal=" + candidate.orderIndex + "|scope=verified_local_corridor|dependencies=unknown");
    return serial;
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceRead() : TravelerGroundGuidance
{
    var snapshot, empty : TravelerGroundGuidance;
    var choice : TravelerGroundSuccessorChoice;
    var endpoint : TravelerGroundSuccessorEndpoint;
    var epoch, now : int;
    var valid : bool;
    if (travelerGroundSuccessorExecuting) return empty;
    travelerGroundSuccessorExecuting = true;epoch = travelerGroundSuccessorEpoch;
    if (travelerGroundSuccessorPending && travelerGroundSuccessorActive)
    {
        now = GetLocalTimeAsMilliseconds();travelerGroundSuccessorPollStarted = now;
        if (!TravelerGroundSuccessorIntent(epoch)) TravelerGroundSuccessorStop(epoch, "checkpoint_or_player_changed");
        else if (now < travelerGroundSuccessorJobStarted || now-travelerGroundSuccessorJobStarted > 120000) TravelerGroundSuccessorStop(epoch, "job_expired");
        else if (travelerGroundSuccessorPhase == -1)
        {
            choice = TravelerGroundSuccessorPick(epoch);
            if (!choice.success) TravelerGroundSuccessorStop(epoch, choice.reason);
            else
            {
                endpoint = TravelerGroundSuccessorEndpointRead(epoch, choice.origin);
                if (!endpoint.success) TravelerGroundSuccessorStop(epoch, endpoint.reason);
                else if (TravelerGroundSuccessorIntent(epoch))
                { travelerGroundSuccessorChoice = choice.origin;travelerGroundSuccessorTarget = endpoint.target;travelerGroundSuccessorPhase = 0; }
            }
        }
        else
        {
            // Progress/return conditions can change while a search is pending.
            // Reselect on a later poll before spending any stale-target nav work.
            valid = TravelerGroundSelectedFirst(travelerGroundSuccessorChoice);
            if (!TravelerGroundSuccessorIntent(epoch)) TravelerGroundSuccessorStop(epoch, "checkpoint_or_player_changed");
            else if (!valid)
            {
                if (travelerGroundSuccessorReselections >= 3) TravelerGroundSuccessorStop(epoch, "selection_change_cap");
                else { travelerGroundSuccessorReselections += 1;travelerGroundSuccessorPhase = -1; }
            }
            else TravelerGroundSuccessorAdvance(epoch);
        }
        now = GetLocalTimeAsMilliseconds();
        if (now < travelerGroundSuccessorPollStarted || now-travelerGroundSuccessorPollStarted > 25) TravelerGroundSuccessorStop(epoch, "frame_budget");
        travelerGroundSuccessorExecuting = false;return empty;
    }
    // A wrapped read may spend two/four nav queries. Reserve only; successor work
    // starts on a later poll, where the old read/search is deliberately not run.
    snapshot = wrappedMethod();
    // The typed flag can be populated by an outer Selected reader. Authenticate
    // the actual native accepted role rather than depend on wrapper order.
    if (snapshot.active && TravelerGroundGuidanceNextContentIntent(snapshot.serial))
    {
        if (!travelerGroundSuccessorActive && travelerGroundSuccessorEpoch < 2147483647)
        { travelerGroundSuccessorEpoch += 1;travelerGroundSuccessorSeed = travelerGroundSelectedOrigin;travelerGroundSuccessorActive = true; }
        else if (travelerGroundSuccessorActive && TravelerGroundSuccessorIntent(travelerGroundSuccessorEpoch)) travelerGroundSuccessorSeed = travelerGroundSelectedOrigin;
    }
    else if (travelerGroundSuccessorActive && epoch == travelerGroundSuccessorEpoch)
    {
        if (!TravelerGroundSuccessorIntent(epoch)) TravelerGroundSuccessorStop(epoch, "checkpoint_or_player_changed");
        else
        {
            now = GetLocalTimeAsMilliseconds();
            if (now >= 0 && TravelerGroundSuccessorIntent(epoch))
            {
                travelerGroundSuccessorPending = true;travelerGroundSuccessorPhase = -1;travelerGroundSuccessorRestarts = 0;travelerGroundSuccessorReselections = 0;travelerGroundSuccessorJobStarted = now;
                LogChannel('TheTravelerProbe', "TRAVELER_GROUND_SUCCESSOR|stage=selection_pending|epoch=" + epoch + "|scope=verified_local_corridor|dependencies=unknown");
            }
            else TravelerGroundSuccessorStop(epoch, "invalid_clock_or_context");
            snapshot = empty;
        }
    }
    travelerGroundSuccessorExecuting = false;return snapshot;
}

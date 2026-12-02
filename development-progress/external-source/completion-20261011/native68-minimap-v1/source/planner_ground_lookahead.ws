// Read-only adjacent saved-stop coverage. No itinerary, tracking or progress writes.
// Geometry is directed bounded FOOT corridor length, never travel time/global cost.
struct TravelerGroundLookaheadEndpoint
{
    var success : bool;
    var reason : string;
    var target : TravelerGroundGuidance;
}
struct TravelerGroundLookaheadQueue
{
    var success : bool;
    var reason : string;
    var rows : array<TravelerGroundSelectedOrigin>;
}
struct TravelerGroundLookaheadLeg
{
    var fromQuestId, fromObjectiveId, questId, objectiveId : string;
    var fromOrdinal, ordinal : int;
    var coverage, reason : string;
    var distanceMetres : float;
    var points : array<Vector>;
}
struct TravelerGroundLookaheadSnapshot
{
    var success, completeCoverage, travelTimeVerified, globalRouteVerified : bool;
    var windowOnly : bool;
    var serial, loadSerial, revision, deferralRevision, observedAt : int;
    var reason : string;
    var knownDistanceMetres : float;
    var legs : array<TravelerGroundLookaheadLeg>;
}
@addField(CR4Game)
private var travelerGroundLookaheadAnchor : TravelerGroundGuidance;
@addField(CR4Game)
private var travelerGroundLookaheadSeed : TravelerGroundSelectedOrigin;
@addField(CR4Game)
private var travelerGroundLookaheadEpoch : int;
@addField(CR4Game)
private var travelerGroundLookaheadActive : bool;
@addField(CR4Game)
private var travelerGroundLookaheadReading : bool;
@addField(CR4Game)
private var travelerGroundLookaheadSnapshotReading : bool;
@addField(CR4Game)
private var travelerGroundLookaheadRows : array<TravelerGroundSelectedOrigin>;
@addField(CR4Game)
private var travelerGroundLookaheadEndpoints : array<TravelerGroundGuidance>;
@addField(CR4Game)
private var travelerGroundLookaheadSnapshot : TravelerGroundLookaheadSnapshot;
@addField(CR4Game)
private var travelerGroundLookaheadWork : TravelerStreamedGroundSearch;
@addField(CR4Game)
private var travelerGroundLookaheadFrom : TravelerGroundGuidance;
@addField(CR4Game)
private var travelerGroundLookaheadTo : TravelerGroundGuidance;
@addField(CR4Game)
private var travelerGroundLookaheadIndex : int;
@addField(CR4Game)
private var travelerGroundLookaheadPhase : int;
@addField(CR4Game)
private var travelerGroundLookaheadStarted : int;
@addField(CR4Game)
private var travelerGroundLookaheadLastStep : int;
@addMethod(CR4Game)
function TravelerGroundLookaheadIntent(epoch : int) : bool
{
    return theGame == this && epoch > 0 && epoch == travelerGroundLookaheadEpoch && travelerGroundLookaheadActive &&
        TravelerGroundGuidanceNextContentIntent(travelerGroundLookaheadAnchor.serial) && thePlayer == travelerGroundLookaheadSeed.player &&
        TravelerPlannerCheckpointCurrent(travelerGroundLookaheadSeed.loadSerial, travelerGroundLookaheadSeed.revision) &&
        travelerPlannerDeferredRevision == travelerGroundLookaheadSeed.deferralRevision;
}
@addMethod(CR4Game)
function TravelerGroundLookaheadNativeCurrent(epoch : int) : bool
{
    if (!TravelerGroundLookaheadIntent(epoch) || !travelerGroundLookaheadSeed.player || !travelerGroundLookaheadSeed.player.IsAlive()) return false;
    if (GetJournalManager() != travelerGroundLookaheadSeed.journal || GetCommonMapManager() != travelerGroundLookaheadSeed.manager || GetWorld() != travelerGroundLookaheadSeed.world) return false;
    return TravelerGroundLookaheadIntent(epoch);
}
@addMethod(CR4Game)
function TravelerGroundLookaheadQueueRead(seed : TravelerGroundSelectedOrigin) : TravelerGroundLookaheadQueue
{
    var result : TravelerGroundLookaheadQueue;
    var checkpoint : TravelerPlannerCheckpointState;
    var deferred : TravelerPlannerDeferredSnapshot;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var candidate : TravelerGroundSelectedOrigin;
    var resolved : TravelerManualSelectionResult;
    var i, j, level, started, limit : int;
    var skip : bool;
    started = GetLocalTimeAsMilliseconds();
    limit = traveler_ground_lookahead_limit();
    if (limit < 1 || limit > 20) { result.reason = "lookahead_setting_unavailable";return result; }
    checkpoint = TravelerPlannerCheckpointRead();deferred = TravelerPlannerReadDeferrals(seed.loadSerial, seed.revision);
    if (!checkpoint.success || !checkpoint.initialized || checkpoint.stops.Size() > 64 || !deferred.success || deferred.deferralRevision != seed.deferralRevision)
    { result.reason = "checkpoint_or_deferral_unavailable";return result; }
    level = seed.player.GetLevel();if (level < 1 || level > 1000) { result.reason = "invalid_player_level";return result; }
    for (i = 0; i < checkpoint.stops.Size(); i += 1)
    { pair.questId = checkpoint.stops[i].questId;pair.objectiveId = checkpoint.stops[i].objectiveId;pairs.PushBack(pair); }
    resolved = traveler_manual_selection_resolve(seed.journal, pairs);
    if (!resolved.success || resolved.rows.Size() != pairs.Size()) { result.reason = "journal_unavailable";return result; }
    for (i = 0; i < resolved.rows.Size(); i += 1)
    {
        if (resolved.rows[i].completed || !resolved.rows[i].available) continue;
        if (!resolved.rows[i].resolved || !resolved.rows[i].objective) { result.reason = "unresolved_selected_stop";break; }
        if (resolved.rows[i].objective.IsMutuallyExclusive()) { result.reason = "choice_required";break; }
        skip = false;
        for (j = 0; j < deferred.records.Size(); j += 1)
            if (deferred.records[j].questId == pairs[i].questId && deferred.records[j].objectiveId == pairs[i].objectiveId)
            {
                if (deferred.records[j].condition == "next_region_visit") { result.reason = "region_producer_unavailable";break; }
                if (deferred.records[j].condition == "manual" || (deferred.records[j].condition == "next_level" && level <= deferred.records[j].level)) skip = true;
            }
        if (result.reason != "") break;
        if (skip) continue;
        candidate = seed;candidate.questId = pairs[i].questId;candidate.objectiveId = pairs[i].objectiveId;candidate.orderIndex = i;result.rows.PushBack(candidate);
        if (result.rows.Size() == limit) break;
    }
    if (seed.player.GetLevel() != level || traveler_manual_selection_clock(started) != "" || GetJournalManager() != seed.journal || GetCommonMapManager() != seed.manager || GetWorld() != seed.world) return result;
    if (theGame != this || thePlayer != seed.player || !TravelerPlannerCheckpointCurrent(seed.loadSerial, seed.revision) || travelerPlannerDeferredRevision != seed.deferralRevision) return result;
    result.success = true;return result;
}
function traveler_ground_lookahead_limit() : int
{
    var preference : TravelerSharedPreferenceRead;
    preference = TravelerReadSharedPreference("minimap_lookahead_visits");
    if (!preference.available || preference.reason == "invalid_stored_value" || !TravelerSharedPreferenceValueValid("minimap_lookahead_visits", preference.value)) return 0;
    return StringToInt(preference.value);
}
@addMethod(CR4Game)
function TravelerGroundLookaheadPairCurrent(candidate : TravelerGroundSelectedOrigin) : bool
{
    var queue : TravelerGroundLookaheadQueue;
    var i : int;
    queue = TravelerGroundLookaheadQueueRead(candidate);
    if (!queue.success || queue.rows.Size() != travelerGroundLookaheadRows.Size()) return false;
    for (i = 0; i < queue.rows.Size(); i += 1)
        if (queue.rows[i].orderIndex != travelerGroundLookaheadRows[i].orderIndex || queue.rows[i].questId != travelerGroundLookaheadRows[i].questId || queue.rows[i].objectiveId != travelerGroundLookaheadRows[i].objectiveId) return false;
    for (i = 0; i < queue.rows.Size(); i += 1)
        if (queue.rows[i].orderIndex == candidate.orderIndex && queue.rows[i].questId == candidate.questId && queue.rows[i].objectiveId == candidate.objectiveId) return true;
    return false;
}
@addMethod(CR4Game)
function TravelerGroundLookaheadRetire(epoch : int, reason : string) : void
{
    if (epoch != travelerGroundLookaheadEpoch) return;
    travelerGroundLookaheadActive = false;travelerGroundLookaheadSnapshot.success = false;
    LogChannel('TheTravelerProbe', "TRAVELER_GROUND_LOOKAHEAD|stage=unavailable|epoch=" + epoch + "|reason=" + reason + "|travel_time=unknown|scope=adjacent_selected_corridors");
}
@addMethod(CR4Game)
function TravelerGroundLookaheadAdvance(snapshot : TravelerGroundGuidance) : void
{
    var queue : TravelerGroundLookaheadQueue;
    var fromEndpoint, toEndpoint : TravelerGroundLookaheadEndpoint;
    var view : TravelerGroundLookaheadSnapshot;
    var leg : TravelerGroundLookaheadLeg;
    var pending : TravelerStreamedGroundSearch;
    var emptyEndpoint : TravelerGroundGuidance;
    var seed : TravelerGroundSelectedOrigin;
    var i, epoch, now, finished, points : int;
    var distance : float;
    epoch = travelerGroundLookaheadEpoch;now = GetLocalTimeAsMilliseconds();seed = travelerGroundSelectedOrigin;
    if (snapshot.serial != travelerGroundLookaheadAnchor.serial || !travelerGroundLookaheadActive)
    {
        if (epoch >= 2147483647 || !TravelerGroundGuidanceNextContentIntent(snapshot.serial)) return;
        queue = TravelerGroundLookaheadQueueRead(seed);
        if (!queue.success || queue.rows.Size() == 0 || queue.rows[0].questId != snapshot.questId || queue.rows[0].objectiveId != snapshot.objectiveId || !TravelerGroundGuidanceNextContentIntent(snapshot.serial) || epoch != travelerGroundLookaheadEpoch) return;
        view.serial = snapshot.serial;view.loadSerial = seed.loadSerial;view.revision = seed.revision;view.deferralRevision = seed.deferralRevision;view.reason = queue.reason;view.windowOnly = true;
        for (i = 0; i < queue.rows.Size(); i += 1)
        {
            leg.questId = queue.rows[i].questId;leg.objectiveId = queue.rows[i].objectiveId;leg.ordinal = queue.rows[i].orderIndex;leg.coverage = "unknown";leg.reason = "pending";leg.distanceMetres = 0.f;leg.points.Clear();
            leg.fromOrdinal = -1;leg.fromQuestId = "";leg.fromObjectiveId = "";
            if (i > 0) { leg.fromOrdinal = queue.rows[i-1].orderIndex;leg.fromQuestId = queue.rows[i-1].questId;leg.fromObjectiveId = queue.rows[i-1].objectiveId; }
            view.legs.PushBack(leg);
        }
        if (snapshot.points.Size() < 2 || snapshot.points.Size() > 64) return;
        leg = view.legs[0];leg.points = snapshot.points;leg.coverage = "verified_directed_corridor";leg.reason = "";
        for (i = 1; i < leg.points.Size(); i += 1) leg.distanceMetres += VecDistance(leg.points[i-1], leg.points[i]);
        view.legs[0] = leg;view.knownDistanceMetres = leg.distanceMetres;view.observedAt = now;view.success = true;view.completeCoverage = view.legs.Size() == 1 && view.reason == "";
        if (epoch != travelerGroundLookaheadEpoch || !TravelerGroundGuidanceNextContentIntent(snapshot.serial)) return;
        travelerGroundLookaheadEpoch += 1;travelerGroundLookaheadAnchor = snapshot;travelerGroundLookaheadSeed = seed;travelerGroundLookaheadRows = queue.rows;travelerGroundLookaheadSnapshot = view;
        travelerGroundLookaheadEndpoints.Clear();travelerGroundLookaheadEndpoints.PushBack(snapshot);
        travelerGroundLookaheadActive = true;travelerGroundLookaheadIndex = 1;travelerGroundLookaheadPhase = 0;travelerGroundLookaheadStarted = now;travelerGroundLookaheadLastStep = now;
        LogChannel('TheTravelerProbe', "TRAVELER_GROUND_LOOKAHEAD|stage=started|epoch=" + travelerGroundLookaheadEpoch + "|legs=" + view.legs.Size() + "|travel_time=unknown|scope=adjacent_selected_corridors");return;
    }
    if (!TravelerGroundLookaheadNativeCurrent(epoch) || !TravelerGroundLookaheadPairCurrent(seed)) { TravelerGroundLookaheadRetire(epoch, "selected_context_changed");return; }
    if (!TravelerGroundLookaheadIntent(epoch)) return;
    if (now < travelerGroundLookaheadStarted || now-travelerGroundLookaheadStarted > 120000) { TravelerGroundLookaheadRetire(epoch, "job_expired");return; }
    i = travelerGroundLookaheadIndex;if (i >= travelerGroundLookaheadRows.Size()) return;
    if (travelerGroundLookaheadPhase == 0)
    {
        fromEndpoint = TravelerGroundLookaheadEndpointRead(epoch, travelerGroundLookaheadRows[i-1]);toEndpoint = TravelerGroundLookaheadEndpointRead(epoch, travelerGroundLookaheadRows[i]);
        if (!TravelerGroundLookaheadIntent(epoch)) return;
        leg = travelerGroundLookaheadSnapshot.legs[i];
        if (!fromEndpoint.success || !toEndpoint.success)
        {
            leg.reason = fromEndpoint.success ? toEndpoint.reason : fromEndpoint.reason;travelerGroundLookaheadSnapshot.legs[i] = leg;
            travelerGroundLookaheadIndex += 1;return;
        }
        // A shared point also belongs to the already completed previous leg.
        // Never replace its provenance and bless that leg's older geometry/cost.
        if (travelerGroundLookaheadSnapshot.legs[i-1].coverage == "verified_directed_corridor" &&
            (i-1 >= travelerGroundLookaheadEndpoints.Size() || travelerGroundLookaheadEndpoints[i-1].pinTag != fromEndpoint.target.pinTag ||
             VecDistance(travelerGroundLookaheadEndpoints[i-1].target, fromEndpoint.target.target) > 0.001f))
        { TravelerGroundLookaheadRetire(epoch, "shared_endpoint_changed");return; }
        pending = traveler_streamed_ground_begin(fromEndpoint.target.target, toEndpoint.target.target);
        if (pending.status != "pending") { leg.reason = pending.status;travelerGroundLookaheadSnapshot.legs[i] = leg;travelerGroundLookaheadIndex += 1;return; }
        while (travelerGroundLookaheadEndpoints.Size() <= i) travelerGroundLookaheadEndpoints.PushBack(emptyEndpoint);
        travelerGroundLookaheadEndpoints[i-1] = fromEndpoint.target;travelerGroundLookaheadEndpoints[i] = toEndpoint.target;
        travelerGroundLookaheadFrom = fromEndpoint.target;travelerGroundLookaheadTo = toEndpoint.target;travelerGroundLookaheadWork = pending;travelerGroundLookaheadPhase = 1;return;
    }
    if (now < travelerGroundLookaheadLastStep || now-travelerGroundLookaheadLastStep < 16) return;
    if (!traveler_ground_guidance_endpoint(travelerGroundLookaheadFrom, now) || !traveler_ground_guidance_endpoint(travelerGroundLookaheadTo, now)) { TravelerGroundLookaheadRetire(epoch, "endpoint_changed");return; }
    pending = traveler_ground_lookahead_step(travelerGroundLookaheadWork, snapshot.world, this, epoch);
    if (!TravelerGroundLookaheadNativeCurrent(epoch) || !TravelerGroundLookaheadIntent(epoch)) return;
    finished = GetLocalTimeAsMilliseconds();
    if (!TravelerGroundLookaheadNativeCurrent(epoch) || !TravelerGroundLookaheadIntent(epoch)) return;
    if (finished < now || finished-now > 25) { TravelerGroundLookaheadRetire(epoch, "frame_budget");return; }
    travelerGroundLookaheadLastStep = now;travelerGroundLookaheadWork = pending;
    if (pending.status == "pending") return;
    leg = travelerGroundLookaheadSnapshot.legs[i];
    if (pending.status == "complete")
    {
        if (!traveler_ground_guidance_endpoint(travelerGroundLookaheadFrom, now) || !traveler_ground_guidance_endpoint(travelerGroundLookaheadTo, now) || !TravelerGroundLookaheadNativeCurrent(epoch) || !TravelerGroundLookaheadPairCurrent(seed)) { TravelerGroundLookaheadRetire(epoch, "terminal_context_changed");return; }
        points = 0;for (i = 0; i < travelerGroundLookaheadSnapshot.legs.Size(); i += 1) points += travelerGroundLookaheadSnapshot.legs[i].points.Size();
        if (points+pending.route.Size() > 256) { leg.reason = "geometry_point_bound"; }
        else { leg.coverage = "verified_directed_corridor";leg.reason = "";leg.points = pending.route;leg.distanceMetres = pending.length; }
    }
    else leg.reason = pending.status;
    finished = GetLocalTimeAsMilliseconds();
    if (!TravelerGroundLookaheadNativeCurrent(epoch) || !TravelerGroundLookaheadIntent(epoch)) return;
    if (finished < now || finished-now > 25) { TravelerGroundLookaheadRetire(epoch, "frame_budget");return; }
    travelerGroundLookaheadSnapshot.legs[travelerGroundLookaheadIndex] = leg;travelerGroundLookaheadSnapshot.knownDistanceMetres += leg.distanceMetres;
    travelerGroundLookaheadIndex += 1;travelerGroundLookaheadPhase = 0;travelerGroundLookaheadSnapshot.observedAt = now;
    travelerGroundLookaheadSnapshot.completeCoverage = travelerGroundLookaheadIndex == travelerGroundLookaheadRows.Size() && travelerGroundLookaheadSnapshot.reason == "";
    for (i = 0; i < travelerGroundLookaheadSnapshot.legs.Size(); i += 1)
        if (travelerGroundLookaheadSnapshot.legs[i].coverage != "verified_directed_corridor") travelerGroundLookaheadSnapshot.completeCoverage = false;
    LogChannel('TheTravelerProbe', "TRAVELER_GROUND_LOOKAHEAD|stage=leg_finished|epoch=" + epoch + "|leg=" + travelerGroundLookaheadIndex + "|travel_time=unknown|scope=adjacent_selected_corridors");
}
@addMethod(CR4Game)
function TravelerGroundLookaheadReadFinish(view : TravelerGroundLookaheadSnapshot) : TravelerGroundLookaheadSnapshot
{
    travelerGroundLookaheadSnapshotReading = false;return view;
}
@addMethod(CR4Game)
function TravelerGroundLookaheadRead() : TravelerGroundLookaheadSnapshot
{
    var empty : TravelerGroundLookaheadSnapshot;
    var epoch, now, i : int;
    if (travelerGroundLookaheadSnapshotReading) return empty;
    travelerGroundLookaheadSnapshotReading = true;
    epoch = travelerGroundLookaheadEpoch;now = GetLocalTimeAsMilliseconds();
    if (!TravelerGroundLookaheadNativeCurrent(epoch) || !TravelerGroundLookaheadPairCurrent(travelerGroundLookaheadSeed) || now < travelerGroundLookaheadSnapshot.observedAt || now-travelerGroundLookaheadSnapshot.observedAt > 15000) return TravelerGroundLookaheadReadFinish(empty);
    for (i = 0; i < travelerGroundLookaheadSnapshot.legs.Size(); i += 1)
        if (travelerGroundLookaheadSnapshot.legs[i].coverage == "verified_directed_corridor")
        {
            if (i >= travelerGroundLookaheadEndpoints.Size() || !traveler_ground_guidance_endpoint(travelerGroundLookaheadEndpoints[i], now)) return TravelerGroundLookaheadReadFinish(empty);
            if (i > 0 && !traveler_ground_guidance_endpoint(travelerGroundLookaheadEndpoints[i-1], now)) return TravelerGroundLookaheadReadFinish(empty);
        }
    if (traveler_manual_selection_clock(now) != "" || !TravelerGroundLookaheadNativeCurrent(epoch)) return TravelerGroundLookaheadReadFinish(empty);
    if (!TravelerGroundLookaheadIntent(epoch)) return TravelerGroundLookaheadReadFinish(empty);
    return TravelerGroundLookaheadReadFinish(travelerGroundLookaheadSnapshot);
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceRead() : TravelerGroundGuidance
{
    var snapshot, empty : TravelerGroundGuidance;
    if (travelerGroundLookaheadReading) return empty;
    travelerGroundLookaheadReading = true;snapshot = wrappedMethod();
    if (snapshot.active && TravelerGroundGuidanceNextContentIntent(snapshot.serial)) TravelerGroundLookaheadAdvance(snapshot);
    else travelerGroundLookaheadActive = false;
    travelerGroundLookaheadReading = false;return snapshot;
}

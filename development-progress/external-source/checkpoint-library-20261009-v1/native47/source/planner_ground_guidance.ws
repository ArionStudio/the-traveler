// Gameplay-owned, unsaved endpoint-linked local FOOT geometry. No itinerary/global claim.
struct TravelerGroundGuidance
{
    var active : bool;
    var nextContentVerified : bool;
    var serial, loadSerial, revision, issuedMs, validatedMs : int;
    var status, scope, questId, objectiveId, pinTag, worldPath : string;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var manager : CCommonMapManager;
    var player : CGameplayEntity;
    var origin, target : Vector;
    var points : array<Vector>;
}
@addField(CR4Game)
private var travelerGroundGuidanceSerial : int;
@addField(CR4Game)
private var travelerGroundGuidance : TravelerGroundGuidance;
@addMethod(CR4Game)
function TravelerGroundGuidanceIntent(serial : int) : bool
{
    return theGame == this && travelerGroundGuidance.active && serial == travelerGroundGuidanceSerial &&
        serial == travelerGroundGuidance.serial && thePlayer == travelerGroundGuidance.player &&
        TravelerPlannerCheckpointCurrent(travelerGroundGuidance.loadSerial, travelerGroundGuidance.revision);
}
@addMethod(CR4Game)
function TravelerGroundGuidanceClear(serial : int) : void
{
    if (serial == 0 || serial == travelerGroundGuidance.serial) travelerGroundGuidance.active = false;
}
@addMethod(CR4Game)
function TravelerGroundGuidanceAccept(world : CWorld, journal : CWitcherJournalManager, manager : CCommonMapManager, player : CGameplayEntity,
    questId : string, objectiveId : string, pinTag : string, loadSerial : int, revision : int, work : TravelerGroundSearch) : int
{
    var candidate : TravelerGroundGuidance;
    var now, i : int;
    if (theGame != this || thePlayer != player || !world || !journal || !manager || travelerGroundGuidanceSerial >= 2147483647 ||
        work.status != "complete" || work.route.Size() < 2 || work.route.Size() > 64 || !traveler_manual_selection_identity(questId, objectiveId) || StrLen(pinTag) < 1 || StrLen(pinTag) > 1024) return 0;
    now = GetLocalTimeAsMilliseconds();
    if (now < 0) return 0;
    candidate.serial = travelerGroundGuidanceSerial + 1;candidate.active = true;candidate.loadSerial = loadSerial;candidate.revision = revision;
    candidate.world = world;candidate.journal = journal;candidate.manager = manager;candidate.player = player;
    candidate.questId = questId;candidate.objectiveId = objectiveId;candidate.pinTag = pinTag;candidate.worldPath = world.GetDepotPath();
    candidate.origin = work.origin;candidate.target = work.target;candidate.points = work.route;candidate.issuedMs = now;candidate.validatedMs = now;
    candidate.status = "complete";candidate.scope = "verified_local_corridor";
    for (i = 0; i < candidate.points.Size(); i += 1) if (!traveler_ground_position(candidate.points[i])) return 0;
    if (VecDistance(candidate.points[0], candidate.origin) > 0.001f || VecDistance(candidate.points[candidate.points.Size()-1], candidate.target) > 0.6f) return 0;
    if (GetJournalManager() != journal || GetCommonMapManager() != manager || GetWorld() != world || theGame != this || thePlayer != player ||
        !TravelerPlannerCheckpointCurrent(loadSerial, revision) || candidate.serial != travelerGroundGuidanceSerial + 1) return 0;
    travelerGroundGuidanceSerial = candidate.serial;travelerGroundGuidance = candidate;
    return candidate.serial;
}
// Distance to a bounded original 3D segment. This measures route adherence, not a new route.
function traveler_ground_segment_distance(position : Vector, a : Vector, b : Vector) : float
{
    var dx, dy, dz, denominator, t : float;
    var nearest : Vector;
    dx = b.X - a.X;dy = b.Y - a.Y;dz = b.Z - a.Z;denominator = dx*dx + dy*dy + dz*dz;
    if (denominator <= 0.000001f) return VecDistance(position, a);
    t = ((position.X-a.X)*dx + (position.Y-a.Y)*dy + (position.Z-a.Z)*dz) / denominator;
    if (t < 0.f) t = 0.f;if (t > 1.f) t = 1.f;
    nearest.X = a.X+t*dx;nearest.Y = a.Y+t*dy;nearest.Z = a.Z+t*dz;
    return VecDistance(position, nearest);
}
// Independent of MapMenu lifetime; exact objective resolution is reused from the real store.
function traveler_ground_guidance_endpoint(snapshot : TravelerGroundGuidance, started : int) : bool
{
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var resolved : TravelerManualSelectionResult;
    var objective : CJournalQuestObjective;
    var child : CJournalBase;
    var journalPin : CJournalQuestMapPin;
    var pins : array<SCommonMapPinInstance>;
    var i, children, journalMatches, nativeMatches : int;
    pair.questId = snapshot.questId;pair.objectiveId = snapshot.objectiveId;pairs.PushBack(pair);
    resolved = traveler_manual_selection_resolve(snapshot.journal, pairs);
    if (!resolved.success || resolved.rows.Size() != 1 || !resolved.rows[0].resolved || !resolved.rows[0].available) return false;
    objective = resolved.rows[0].objective;
    children = objective.GetNumChildren();
    if (children < 0 || children > 128 || snapshot.manager.GetWorldPathFromAreaType(objective.GetWorld()) != snapshot.worldPath) return false;
    for (i = 0; i < children; i += 1)
    {
        if (traveler_manual_selection_clock(started) != "") return false;
        child = objective.GetChild(i);if (!child) return false;journalPin = (CJournalQuestMapPin)child;
        if (journalPin && NameToString(journalPin.GetMapPinID()) == snapshot.pinTag)
        {
            if (journalPin.GetRadius() != 0.f) return false;journalMatches += 1;
        }
    }
    if (journalMatches != 1) return false;
    pins = snapshot.manager.GetMapPinInstances(snapshot.worldPath);
    if (pins.Size() > 8192 || traveler_manual_selection_clock(started) != "") return false;
    for (i = 0; i < pins.Size(); i += 1)
    {
        if (traveler_manual_selection_clock(started) != "") return false;
        if (NameToString(pins[i].tag) != snapshot.pinTag) continue;
        if (!snapshot.manager.IsQuestPinType(pins[i].type) || pins[i].guid != objective.guid ||
            (!pins[i].isKnown && !pins[i].isDiscovered) || pins[i].isDisabled || pins[i].radius != 0.f || pins[i].visibleRadius != 0.f ||
            !traveler_ground_position(pins[i].position) || VecDistance(pins[i].position, snapshot.target) > 0.001f) return false;
        nativeMatches += 1;
    }
    // Resolve exact pair again after pin getters, including current parent/status/tag roundtrip.
    resolved = traveler_manual_selection_resolve(snapshot.journal, pairs);
    return nativeMatches == 1 && objective.GetNumChildren() == children && resolved.success && resolved.rows.Size() == 1 &&
        resolved.rows[0].resolved && resolved.rows[0].available && resolved.rows[0].objective.guid == objective.guid && traveler_manual_selection_clock(started) == "";
}
@addMethod(CR4Game)
function TravelerGroundGuidanceRead() : TravelerGroundGuidance
{
    var snapshot : TravelerGroundGuidance;
    var empty : TravelerGroundGuidance;
    var position : Vector;
    var actor : CActor;
    var started, now, i, segment : int;
    var distance, nearest : float;
    var valid : bool;
    snapshot = travelerGroundGuidance;
    if (!TravelerGroundGuidanceIntent(snapshot.serial)) return empty;
    started = GetLocalTimeAsMilliseconds();position = snapshot.player.GetWorldPosition();
    valid = started >= snapshot.issuedMs && started-snapshot.issuedMs <= 15000 && traveler_ground_position(position) && snapshot.points.Size() >= 2 && snapshot.points.Size() <= 64;
    actor = (CActor)snapshot.player;
    if (!actor || !actor.IsAlive()) valid = false;
    nearest = 1000000.f;
    if (valid)
        for (i = 1; i < snapshot.points.Size(); i += 1)
        {
            distance = traveler_ground_segment_distance(position, snapshot.points[i-1], snapshot.points[i]);
            if (distance < nearest) { nearest = distance;segment = i; }
        }
    if (nearest > 0.75f) valid = false;
    if (valid) valid = traveler_ground_guidance_endpoint(snapshot, started);
    if (valid) valid = GetJournalManager() == snapshot.journal && GetCommonMapManager() == snapshot.manager && GetWorld() == snapshot.world && TravelerGroundGuidanceIntent(snapshot.serial);
    if (valid) valid = snapshot.world.NavigationCircleTest(position, 0.4f, false);
    if (valid) valid = GetJournalManager() == snapshot.journal && GetCommonMapManager() == snapshot.manager && GetWorld() == snapshot.world && TravelerGroundGuidanceIntent(snapshot.serial);
    if (valid && traveler_manual_selection_clock(started) == "") valid = snapshot.world.NavigationLineTest(position, snapshot.points[segment], 0.4f, false, false, false);
    else valid = false;
    now = GetLocalTimeAsMilliseconds();
    if (now < started || now-started > 25 || now < snapshot.issuedMs || now-snapshot.issuedMs > 15000) valid = false;
    if (GetJournalManager() != snapshot.journal || GetCommonMapManager() != snapshot.manager || GetWorld() != snapshot.world) valid = false;
    // All native reads precede the pure intent fence; stale reads never retire a newer route.
    if (!TravelerGroundGuidanceIntent(snapshot.serial)) return empty;
    if (!valid) { travelerGroundGuidance.active = false;return empty; }
    snapshot.validatedMs = now;travelerGroundGuidance.validatedMs = now;
    return snapshot;
}

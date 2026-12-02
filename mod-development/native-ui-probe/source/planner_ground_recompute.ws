// Gameplay consumer of ONE actually accepted objective/pin. No queue inference.
// HUD's existing GroundGuidanceRead polling invokes this bounded refresh path.
@addField(CR4Game)
private var travelerGroundRecomputeTarget : TravelerGroundGuidance;
@addField(CR4Game)
private var travelerGroundRecomputeEpoch : int;
@addField(CR4Game)
private var travelerGroundRecomputePhase : int;
@addField(CR4Game)
private var travelerGroundRecomputeStarted : int;
@addField(CR4Game)
private var travelerGroundRecomputeLastStep : int;
@addField(CR4Game)
private var travelerGroundRecomputeRestarts : int;
@addField(CR4Game)
private var travelerGroundRecomputeExecuting : bool;
@addField(CR4Game)
private var travelerGroundRecomputeWork : TravelerStreamedGroundSearch;
@addMethod(CR4Game)
function TravelerGroundRecomputeIntent(epoch : int) : bool
{
    return theGame == this && epoch > 0 && epoch == travelerGroundRecomputeEpoch && travelerGroundRecomputeTarget.active &&
        thePlayer == travelerGroundRecomputeTarget.player && TravelerPlannerCheckpointCurrent(travelerGroundRecomputeTarget.loadSerial, travelerGroundRecomputeTarget.revision);
}
@addMethod(CR4Game)
function TravelerGroundRecomputeNativeCurrent(epoch : int) : bool
{
    var target : TravelerGroundGuidance;
    var actor : CActor;
    target = travelerGroundRecomputeTarget;
    if (!TravelerGroundRecomputeIntent(epoch)) return false;
    actor = (CActor)target.player;
    if (!actor || !actor.IsAlive()) return false;
    if (GetJournalManager() != target.journal || GetCommonMapManager() != target.manager || GetWorld() != target.world) return false;
    return TravelerGroundRecomputeIntent(epoch);
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceAccept(world : CWorld, journal : CWitcherJournalManager, manager : CCommonMapManager, player : CGameplayEntity,
    questId : string, objectiveId : string, pinTag : string, loadSerial : int, revision : int, work : TravelerGroundSearch) : int
{
    var serial : int;
    serial = wrappedMethod(world, journal, manager, player, questId, objectiveId, pinTag, loadSerial, revision, work);
    // Reentrant adoption by the stock method owns the new serial, not this older return.
    if (serial > 0 && travelerGroundGuidance.serial == serial && travelerGroundGuidanceSerial == serial && travelerGroundGuidance.active)
    {
        if (travelerGroundRecomputeEpoch >= 2147483647)
        {
            travelerGroundRecomputeTarget.active = false;travelerGroundRecomputePhase = 0;
            LogChannel('TheTravelerProbe', "TRAVELER_GROUND_RECOMPUTE|stage=unavailable|reason=epoch_exhausted|scope=verified_local_corridor");return serial;
        }
        travelerGroundRecomputeEpoch += 1;travelerGroundRecomputeTarget = travelerGroundGuidance;
        travelerGroundRecomputePhase = 0;travelerGroundRecomputeRestarts = 0;
        LogChannel('TheTravelerProbe', "TRAVELER_GROUND_RECOMPUTE|stage=target_accepted|epoch=" + travelerGroundRecomputeEpoch + "|serial=" + serial + "|scope=verified_local_corridor");
    }
    return serial;
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceClear(serial : int) : void
{
    wrappedMethod(serial);
    if (serial == 0 || serial == travelerGroundRecomputeTarget.serial)
    {
        travelerGroundRecomputeTarget.active = false;travelerGroundRecomputePhase = 0;
        if (travelerGroundRecomputeEpoch < 2147483647) travelerGroundRecomputeEpoch += 1;
    }
}
@addMethod(CR4Game)
function TravelerGroundRecomputeStop(epoch : int, reason : string) : void
{
    if (epoch != travelerGroundRecomputeEpoch) return;
    travelerGroundRecomputeTarget.active = false;travelerGroundRecomputePhase = 0;
    LogChannel('TheTravelerProbe', "TRAVELER_GROUND_RECOMPUTE|stage=unavailable|epoch=" + epoch + "|reason=" + reason + "|scope=verified_local_corridor");
}
@addMethod(CR4Game)
function TravelerGroundRecomputeAdvance(epoch : int) : void
{
    var target : TravelerGroundGuidance;
    var pending : TravelerStreamedGroundSearch;
    var complete : TravelerGroundSearch;
    var position : Vector;
    var started, now, i, segment, serial : int;
    var distance, nearest : float;
    var valid : bool;
    if (!TravelerGroundRecomputeNativeCurrent(epoch)) { TravelerGroundRecomputeStop(epoch, "native_context_changed");return; }
    target = travelerGroundRecomputeTarget;started = GetLocalTimeAsMilliseconds();
    if (started < 0) { TravelerGroundRecomputeStop(epoch, "invalid_clock");return; }
    if (travelerGroundRecomputePhase == 0)
    {
        // A new search keeps the same exact native pair/pin; no nearest-goal substitution.
        position = target.player.GetWorldPosition();
        valid = traveler_ground_position(position) && traveler_ground_guidance_endpoint(target, started);
        pending = traveler_streamed_ground_begin(position, target.target);
        if (!TravelerGroundRecomputeNativeCurrent(epoch) || !TravelerGroundRecomputeIntent(epoch)) return;
        if (!valid || pending.status != "pending") { TravelerGroundRecomputeStop(epoch, valid ? pending.status : "endpoint_unavailable");return; }
        travelerGroundRecomputeWork = pending;travelerGroundRecomputeStarted = started;travelerGroundRecomputeLastStep = started;travelerGroundRecomputePhase = 1;
        LogChannel('TheTravelerProbe', "TRAVELER_GROUND_RECOMPUTE|stage=search_started|epoch=" + epoch + "|scope=verified_local_corridor");return;
    }
    if (started < travelerGroundRecomputeStarted || started-travelerGroundRecomputeStarted > 120000)
    { TravelerGroundRecomputeStop(epoch, "search_expired");return; }
    if (travelerGroundRecomputePhase == 1)
    {
        if (started < travelerGroundRecomputeLastStep || started-travelerGroundRecomputeLastStep < 16) return;
        pending = traveler_ground_background_step(travelerGroundRecomputeWork, target.world, this, epoch);
        if (!TravelerGroundRecomputeNativeCurrent(epoch) || !TravelerGroundRecomputeIntent(epoch)) return;
        travelerGroundRecomputeWork = pending;travelerGroundRecomputeLastStep = started;
        if (pending.status == "complete") travelerGroundRecomputePhase = 2;
        else if (pending.status != "pending") TravelerGroundRecomputeStop(epoch, pending.status);
        return;
    }
    // Reanchor only on a separate poll from search Step: <=4 total nav reads/poll.
    pending = travelerGroundRecomputeWork;position = target.player.GetWorldPosition();nearest = 1000000.f;
    if (pending.status != "complete" || pending.route.Size() < 2 || pending.route.Size() > 64 || !traveler_ground_position(position))
    { TravelerGroundRecomputeStop(epoch, "invalid_terminal_geometry");return; }
    for (i = 1; i < pending.route.Size(); i += 1)
    {
        distance = traveler_ground_segment_distance(position, pending.route[i-1], pending.route[i]);
        if (distance < nearest) { nearest = distance;segment = i; }
    }
    valid = nearest <= 0.75f && traveler_ground_guidance_endpoint(target, started);
    if (!TravelerGroundRecomputeNativeCurrent(epoch) || !TravelerGroundRecomputeIntent(epoch)) return;
    if (valid) valid = target.world.NavigationCircleTest(position, 0.4f, false);
    if (!TravelerGroundRecomputeNativeCurrent(epoch) || !TravelerGroundRecomputeIntent(epoch)) return;
    if (valid && traveler_manual_selection_clock(started) == "") valid = target.world.NavigationLineTest(position, pending.route[segment], 0.4f, false, false, false);
    else valid = false;
    if (valid) valid = traveler_ground_guidance_endpoint(target, started);
    if (valid) valid = VecDistance(target.player.GetWorldPosition(), position) <= 0.1f;
    now = GetLocalTimeAsMilliseconds();
    if (!TravelerGroundRecomputeNativeCurrent(epoch) || !TravelerGroundRecomputeIntent(epoch)) return;
    if (now < started || now-started > 25) { TravelerGroundRecomputeStop(epoch, "frame_budget");return; }
    if (!valid)
    {
        if (travelerGroundRecomputeRestarts >= 3) { TravelerGroundRecomputeStop(epoch, "start_drift_restart_cap");return; }
        travelerGroundRecomputeRestarts += 1;travelerGroundRecomputePhase = 0;return;
    }
    complete.origin = position;complete.target = pending.target;complete.status = "complete";complete.route.PushBack(position);
    for (i = segment; i < pending.route.Size(); i += 1)
        if (VecDistance(complete.route[complete.route.Size()-1], pending.route[i]) > 0.001f) complete.route.PushBack(pending.route[i]);
    if (complete.route.Size() < 2 || complete.route.Size() > 64) { TravelerGroundRecomputeStop(epoch, "arrived_at_marker_or_point_cap");return; }
    for (i = 1; i < complete.route.Size(); i += 1) complete.length += VecDistance(complete.route[i-1], complete.route[i]);
    if (!TravelerGroundRecomputeIntent(epoch)) return;
    serial = TravelerGroundGuidanceAccept(target.world, target.journal, target.manager, target.player, target.questId, target.objectiveId, target.pinTag, target.loadSerial, target.revision, complete);
    if (serial <= 0) TravelerGroundRecomputeStop(epoch, "adoption_failed");
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceRead() : TravelerGroundGuidance
{
    var snapshot : TravelerGroundGuidance;
    var empty : TravelerGroundGuidance;
    var epoch : int;
    var nested, wasActive : bool;
    epoch = travelerGroundRecomputeEpoch;nested = travelerGroundRecomputeExecuting;wasActive = travelerGroundGuidance.active;
    if (nested) return empty;
    travelerGroundRecomputeExecuting = true;
    snapshot = wrappedMethod();
    if (!snapshot.active && epoch == travelerGroundRecomputeEpoch && travelerGroundRecomputeTarget.active && !TravelerGroundRecomputeIntent(epoch))
        TravelerGroundRecomputeStop(epoch, "checkpoint_or_player_changed");
    // First failed validation may already spend two reads. Advance on the next poll.
    if (!snapshot.active && !wasActive && epoch == travelerGroundRecomputeEpoch && travelerGroundRecomputeTarget.active) TravelerGroundRecomputeAdvance(epoch);
    travelerGroundRecomputeExecuting = false;
    return snapshot;
}

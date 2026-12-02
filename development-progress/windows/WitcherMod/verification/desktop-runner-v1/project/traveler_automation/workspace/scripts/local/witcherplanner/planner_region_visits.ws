// Save-bound visits to native journal areas. Reloading the same area does not
// count as returning. Unknown/loading areas never replace the last known area.
@addField(CR4Game)
private saved var travelerPlannerLastRegion : string;

struct TravelerPlannerRegionSnapshot
{
    var success : bool;
    var reason, regionId : string;
    var loadSerial, checkpointRevision, deferralRevision, visitSerial : int;
}

function traveler_planner_region_known(region : string) : bool
{
    return region == "AN_NMLandNovigrad" || region == "AN_Velen" ||
        region == "AN_Skellige_ArdSkellig" || region == "AN_Kaer_Morhen" ||
        region == "AN_Prologue_Village" || region == "AN_Wyzima" ||
        region == "AN_Island_of_Myst" || region == "AN_Spiral" || region == "AN_Bob";
}

@wrapMethod(CR4Game)
function TravelerPlannerCheckpointResetOwned() : void
{
    wrappedMethod();
    travelerPlannerLastRegion = "";
}

@addMethod(CR4Game)
function TravelerPlannerRegionRead() : TravelerPlannerRegionSnapshot
{
    var result : TravelerPlannerRegionSnapshot;
    var checkpoint : TravelerPlannerCheckpointState;
    var manager : CCommonMapManager;
    var world : CWorld;
    var player : CR4Player;
    var region : string;
    var i : int;
    checkpoint = TravelerPlannerCheckpointRead();
    result.loadSerial = checkpoint.loadSerial; result.checkpointRevision = checkpoint.revision;
    result.deferralRevision = travelerPlannerDeferredRevision;
    if (!checkpoint.success || !checkpoint.initialized) { result.reason = "checkpoint_unavailable"; return result; }
    result.reason = TravelerPlannerDeferredValidate();
    if (result.reason != "") return result;
    player = thePlayer; manager = GetCommonMapManager(); world = GetWorld();
    if (!player || !manager || !world || theGame != this) { result.reason = "native_region_unavailable"; return result; }
    region = NameToString(manager.GetCurrentJournalAreaByPosition(player.GetWorldPosition()));
    if (!traveler_planner_region_known(region) || region != travelerPlannerLastRegion)
    { result.reason = "region_observation_required"; return result; }
    for (i = 0; i < travelerPlannerDeferredVisits.Size(); i += 1)
        if (travelerPlannerDeferredVisits[i].regionId == region) result.visitSerial = travelerPlannerDeferredVisits[i].visitSerial;
    if (result.visitSerial <= 0) { result.reason = "region_history_missing"; return result; }
    if (NameToString(manager.GetCurrentJournalAreaByPosition(player.GetWorldPosition())) != region || GetCommonMapManager() != manager || GetWorld() != world)
    { result.reason = "native_region_changed"; return result; }
    if (theGame != this || thePlayer != player || !TravelerPlannerCheckpointCurrent(result.loadSerial, result.checkpointRevision) || travelerPlannerDeferredRevision != result.deferralRevision)
    { result.reason = "context_changed"; return result; }
    result.regionId = region; result.success = true;
    return result;
}

@addMethod(CR4Game)
function TravelerPlannerObserveRegion() : string
{
    var checkpoint : TravelerPlannerCheckpointState;
    var manager : CCommonMapManager;
    var world : CWorld;
    var player : CR4Player;
    var visits : array<TravelerPlannerDeferredVisit>;
    var visit : TravelerPlannerDeferredVisit;
    var region, previous, reason : string;
    var i, at, component : int;
    checkpoint = TravelerPlannerCheckpointRead();
    if (!checkpoint.success || !checkpoint.initialized || theGame != this) return "checkpoint_unavailable";
    reason = TravelerPlannerDeferredValidate();
    if (reason != "") return reason;
    previous = travelerPlannerLastRegion; component = travelerPlannerDeferredRevision;
    if (previous != "" && !traveler_planner_region_known(previous)) return "invalid_saved_region";
    player = thePlayer; manager = GetCommonMapManager(); world = GetWorld();
    if (!player || !manager || !world || !player.IsAlive()) return "native_region_unavailable";
    region = NameToString(manager.GetCurrentJournalAreaByPosition(player.GetWorldPosition()));
    if (!traveler_planner_region_known(region)) return "native_region_unavailable";
    at = -1;
    for (i = 0; i < travelerPlannerDeferredVisits.Size(); i += 1)
    {
        visits.PushBack(travelerPlannerDeferredVisits[i]);
        if (visits[i].regionId == region) at = i;
    }
    if (previous == region && at >= 0) return "";
    if (checkpoint.revision >= 2147483647 || component >= 2147483647) return "revision_exhausted";
    if (at < 0)
    {
        if (visits.Size() >= 256) return "region_history_bound";
        visit.regionId = region; visit.visitSerial = 1; visits.PushBack(visit);
    }
    else if (previous != "")
    {
        if (visits[at].visitSerial >= 2147483647) return "visit_serial_exhausted";
        visits[at].visitSerial += 1;
    }
    // An older save with visit history but no last-area field adopts a baseline.
    // Its first observation cannot manufacture a new return visit.
    reason = traveler_planner_deferred_valid(travelerPlannerDeferredRecords, visits);
    if (reason != "") return reason;
    if (NameToString(manager.GetCurrentJournalAreaByPosition(player.GetWorldPosition())) != region || GetCommonMapManager() != manager || GetWorld() != world || !player.IsAlive()) return "native_region_changed";
    if (theGame != this || thePlayer != player || !TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision) || travelerPlannerDeferredRevision != component || travelerPlannerLastRegion != previous) return "context_changed";
    travelerPlannerLastRegion = region; travelerPlannerDeferredVisits = visits;
    travelerPlannerDeferredSchema = 1; travelerPlannerDeferredRevision += 1; travelerPlannerCheckpointRevision += 1;
    return "";
}

@addMethod(CR4Game)
function TravelerPlannerDeferredRegion(objective : CJournalQuestObjective) : TravelerPlannerDeferredVisit
{
    var result : TravelerPlannerDeferredVisit;
    var current : TravelerPlannerRegionSnapshot;
    var area : name;
    var region : string;
    if (!objective) return result;
    current = TravelerPlannerRegionRead();
    if (!current.success) return result;
    area = objective.GetWorld();
    if (area == 'AN_Prologue_Village_Winter') area = 'AN_Prologue_Village';
    region = NameToString(area);
    if (region != current.regionId || !traveler_planner_region_known(region)) return result;
    if (objective.GetWorld() != area && !(area == 'AN_Prologue_Village' && objective.GetWorld() == 'AN_Prologue_Village_Winter')) return result;
    if (!TravelerPlannerCheckpointCurrent(current.loadSerial, current.checkpointRevision) || travelerPlannerDeferredRevision != current.deferralRevision || travelerPlannerLastRegion != region) return result;
    result.regionId = region; result.visitSerial = current.visitSerial;
    return result;
}

@addField(CR4HudModuleMinimap2)
private var travelerPlannerRegionElapsed : float;

@wrapMethod(CR4HudModuleMinimap2)
function OnTick(timeDelta : float)
{
    var stockResult : bool;
    stockResult = wrappedMethod(timeDelta);
    if (timeDelta == timeDelta && timeDelta > 0.f && timeDelta <= 10.f)
    {
        travelerPlannerRegionElapsed += timeDelta;
        if (travelerPlannerRegionElapsed >= 0.5f)
        {
            travelerPlannerRegionElapsed = 0.f;
            if (theGame && thePlayer) theGame.TravelerPlannerObserveRegion();
        }
    }
    return stockResult;
}

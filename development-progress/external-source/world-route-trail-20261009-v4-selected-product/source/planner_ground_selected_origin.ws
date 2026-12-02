// Private integration candidate. Requires generated Guidance struct field variant.
// Selected-origin evidence is not a prerequisite/global-route/content-visit proof.
struct TravelerGroundSelectedOrigin
{
    var active, verified : bool;
    var epoch, serial, requestId, policyRequest, loadSerial, revision, deferralRevision, orderIndex : int;
    var questId, objectiveId : string;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var manager : CCommonMapManager;
    var player : CR4Player;
}
@addField(CR4Game)
private var travelerGroundSelectedOrigin : TravelerGroundSelectedOrigin;
@addField(CR4Game)
private var travelerGroundSelectedEpoch : int;
@addField(CR4Game)
private var travelerGroundSelectedReading : bool;
@addField(CR4MapMenu)
private var travelerGroundSelectedMarkRequest : int;
@addField(CR4MapMenu)
private var travelerGroundSelectedMarkActive : bool;
@addField(CR4MapMenu)
private var travelerGroundSelectedMarkPreparing : bool;
@addField(CR4MapMenu)
private var travelerGroundSelectedPolicyRequest : int;
@addField(CR4MapMenu)
private var travelerGroundSelectedPolicyOnly : bool;
@addField(CR4MapMenu)
private var travelerGroundSelectedMark : TravelerGroundSelectedOrigin;
@addMethod(CR4Game)
function TravelerGroundSelectedFirst(candidate : TravelerGroundSelectedOrigin) : bool
{
    var checkpoint : TravelerPlannerCheckpointState;
    var deferred : TravelerPlannerDeferredSnapshot;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var resolved, verifiedRows : TravelerManualSelectionResult;
    var choices : array<bool>;
    var i, j, level, started, chosen : int;
    var skip : bool;
    if (theGame != this || !candidate.player || thePlayer != candidate.player || !TravelerPlannerCheckpointCurrent(candidate.loadSerial, candidate.revision)) return false;
    started = GetLocalTimeAsMilliseconds();
    checkpoint = TravelerPlannerCheckpointRead();deferred = TravelerPlannerReadDeferrals(candidate.loadSerial, candidate.revision);
    if (started < 0 || !checkpoint.success || !checkpoint.initialized || checkpoint.stops.Size() > 64 || !deferred.success || deferred.deferralRevision != candidate.deferralRevision) return false;
    level = candidate.player.GetLevel();if (level < 1 || level > 1000) return false;
    for (i = 0; i < checkpoint.stops.Size(); i += 1)
    { pair.questId = checkpoint.stops[i].questId;pair.objectiveId = checkpoint.stops[i].objectiveId;pairs.PushBack(pair); }
    resolved = traveler_manual_selection_resolve(candidate.journal, pairs);
    if (!resolved.success || resolved.rows.Size() != pairs.Size()) return false;
    chosen = -1;
    for (i = 0; i < resolved.rows.Size(); i += 1)
    {
        if (traveler_manual_selection_clock(started) != "") return false;
        choices.PushBack(false);
        if (resolved.rows[i].completed || !resolved.rows[i].available) continue;
        // Choice is a barrier, including a deferred choice. Never silently skip it.
        if (!resolved.rows[i].resolved || !resolved.rows[i].objective) return false;
        choices[i] = resolved.rows[i].objective.IsMutuallyExclusive();
        if (choices[i]) return false;
        skip = false;
        for (j = 0; j < deferred.records.Size(); j += 1)
            if (deferred.records[j].questId == pairs[i].questId && deferred.records[j].objectiveId == pairs[i].objectiveId)
            {
                if (deferred.records[j].condition == "next_region_visit") return false; // No grounded region producer.
                if (deferred.records[j].condition == "manual" || (deferred.records[j].condition == "next_level" && level <= deferred.records[j].level)) skip = true;
            }
        if (skip) continue;
        chosen = i;break;
    }
    if (chosen < 0 || chosen != candidate.orderIndex || pairs[chosen].questId != candidate.questId || pairs[chosen].objectiveId != candidate.objectiveId) return false;
    if (!candidate.player.IsAlive() || candidate.player.GetLevel() != level) return false;
    for (i = 0; i <= chosen; i += 1)
        if (!resolved.rows[i].completed && resolved.rows[i].available && resolved.rows[i].objective.IsMutuallyExclusive() != choices[i]) return false;
    verifiedRows = traveler_manual_selection_resolve(candidate.journal, pairs);
    if (!verifiedRows.success || verifiedRows.rows.Size() != resolved.rows.Size()) return false;
    for (i = 0; i < verifiedRows.rows.Size(); i += 1)
        if (verifiedRows.rows[i].nativeQuest != resolved.rows[i].nativeQuest || verifiedRows.rows[i].objective != resolved.rows[i].objective ||
            verifiedRows.rows[i].questStatus != resolved.rows[i].questStatus || verifiedRows.rows[i].objectiveStatus != resolved.rows[i].objectiveStatus ||
            verifiedRows.rows[i].completed != resolved.rows[i].completed || verifiedRows.rows[i].available != resolved.rows[i].available) return false;
    if (traveler_manual_selection_clock(started) != "") return false;
    if (GetJournalManager() != candidate.journal || GetCommonMapManager() != candidate.manager || GetWorld() != candidate.world) return false;
    return theGame == this && thePlayer == candidate.player && TravelerPlannerCheckpointCurrent(candidate.loadSerial, candidate.revision) &&
        travelerPlannerDeferredRevision == candidate.deferralRevision;
}
@addMethod(CR4Game)
function TravelerGroundSelectedVersions(loadSerial : int, revision : int, deferralRevision : int) : bool
{
    return TravelerPlannerCheckpointCurrent(loadSerial, revision) && travelerPlannerDeferredRevision == deferralRevision;
}
@addMethod(CR4Game)
function TravelerGroundGuidanceNextContentIntent(serial : int) : bool
{
    return TravelerGroundGuidanceIntent(serial) && travelerGroundSelectedOrigin.active && travelerGroundSelectedOrigin.verified &&
        travelerGroundSelectedOrigin.serial == serial && travelerGroundSelectedOrigin.epoch == travelerGroundSelectedEpoch &&
        travelerGroundSelectedOrigin.questId == travelerGroundGuidance.questId && travelerGroundSelectedOrigin.objectiveId == travelerGroundGuidance.objectiveId &&
        TravelerPlannerCheckpointCurrent(travelerGroundSelectedOrigin.loadSerial, travelerGroundSelectedOrigin.revision) &&
        travelerPlannerDeferredRevision == travelerGroundSelectedOrigin.deferralRevision;
}
@addMethod(CR4Game)
function TravelerGroundSelectedArm(candidate : TravelerGroundSelectedOrigin, menu : CR4MapMenu, requestId : int, context : string) : bool
{
    var epoch : int;
    epoch = travelerGroundSelectedEpoch;
    if (epoch >= 2147483647 || !TravelerGroundSelectedFirst(candidate)) return false;
    if (epoch != travelerGroundSelectedEpoch || theGame != this || thePlayer != candidate.player || !TravelerPlannerCheckpointCurrent(candidate.loadSerial, candidate.revision) ||
        travelerPlannerDeferredRevision != candidate.deferralRevision || !menu || !menu.TravelerGroundSelectedMarkIntent(requestId, context)) return false;
    candidate.active = true;candidate.verified = false;candidate.epoch = epoch+1;candidate.serial = 0;
    travelerGroundSelectedEpoch = candidate.epoch;travelerGroundSelectedOrigin = candidate;
    return true;
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceClear(serial : int) : void
{
    wrappedMethod(serial);
    if (serial == 0 || serial == travelerGroundSelectedOrigin.serial)
    {
        travelerGroundSelectedOrigin.active = false;travelerGroundSelectedOrigin.verified = false;
        if (travelerGroundSelectedEpoch < 2147483647) travelerGroundSelectedEpoch += 1;
    }
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceAccept(world : CWorld, journal : CWitcherJournalManager, manager : CCommonMapManager, player : CGameplayEntity,
    questId : string, objectiveId : string, pinTag : string, loadSerial : int, revision : int, work : TravelerGroundSearch) : int
{
    var serial, epoch : int;
    var candidate : TravelerGroundSelectedOrigin;
    var valid : bool;
    candidate = travelerGroundSelectedOrigin;epoch = travelerGroundSelectedEpoch;
    serial = wrappedMethod(world, journal, manager, player, questId, objectiveId, pinTag, loadSerial, revision, work);
    if (serial <= 0 || travelerGroundGuidance.serial != serial || travelerGroundGuidanceSerial != serial || epoch != travelerGroundSelectedEpoch) return serial;
    valid = candidate.active && candidate.questId == questId && candidate.objectiveId == objectiveId && candidate.world == world && candidate.journal == journal &&
        candidate.manager == manager && candidate.player == player && candidate.loadSerial == loadSerial && candidate.revision == revision;
    if (valid) valid = TravelerGroundSelectedFirst(candidate);
    if (epoch != travelerGroundSelectedEpoch || travelerGroundGuidance.serial != serial || travelerGroundGuidanceSerial != serial || !TravelerGroundGuidanceIntent(serial)) return serial;
    candidate.serial = serial;candidate.verified = valid;candidate.active = valid;travelerGroundSelectedOrigin = candidate;
    return serial;
}
@addMethod(CR4Game)
function TravelerGroundSelectedReadFinish(snapshot : TravelerGroundGuidance) : TravelerGroundGuidance
{
    travelerGroundSelectedReading = false;
    return snapshot;
}
@wrapMethod(CR4Game)
function TravelerGroundGuidanceRead() : TravelerGroundGuidance
{
    var snapshot, empty : TravelerGroundGuidance;
    var candidate : TravelerGroundSelectedOrigin;
    var epoch : int;
    var valid : bool;
    if (travelerGroundSelectedReading) return empty;
    travelerGroundSelectedReading = true;
    snapshot = wrappedMethod();snapshot.nextContentVerified = false;
    candidate = travelerGroundSelectedOrigin;epoch = travelerGroundSelectedEpoch;
    if (!snapshot.active || !candidate.active || candidate.serial != snapshot.serial || !TravelerGroundGuidanceNextContentIntent(snapshot.serial)) return TravelerGroundSelectedReadFinish(snapshot);
    valid = TravelerGroundSelectedFirst(candidate);
    if (epoch != travelerGroundSelectedEpoch || !TravelerGroundGuidanceNextContentIntent(snapshot.serial)) return TravelerGroundSelectedReadFinish(snapshot);
    if (!valid) { travelerGroundSelectedOrigin.verified = false;return TravelerGroundSelectedReadFinish(snapshot); }
    snapshot.nextContentVerified = true;return TravelerGroundSelectedReadFinish(snapshot);
}
@addMethod(CR4MapMenu)
function TravelerGroundSelectedMarkIntent(requestId : int, context : string) : bool
{
    return travelerGroundSelectedMarkActive && travelerGroundSelectedMarkRequest == requestId && travelerGroundSelectedMark.requestId == requestId && travelerGroundSelectedPolicyOnly &&
        travelerGroundSelectedMark.policyRequest == travelerGroundSelectedPolicyRequest && travelerGroundSelectedPolicyRequest == travelerRoutePolicyLastRequest && TravelerGroundIntent(requestId, context);
}
@wrapMethod(CR4MapMenu)
function OnPlannerBeginRoutePolicy(requestId : int, selectionOnly : bool, owner : string, generation : int)
{
    var stockResult : bool;
    var before : int;
    before = travelerRoutePolicyLastRequest;
    stockResult = wrappedMethod(requestId, selectionOnly, owner, generation);
    if (requestId > before && travelerRoutePolicyLastRequest == requestId && travelerJournalBrowserActive && travelerJournalBrowserOwner == owner && travelerJournalBrowserGeneration == generation)
    { travelerGroundSelectedPolicyRequest = requestId;travelerGroundSelectedPolicyOnly = selectionOnly; }
    return stockResult;
}
@addMethod(CR4MapMenu)
function TravelerGroundSelectedReceipt(stage : string, requestId : int, reason : string) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_GROUND_SELECTED_ORIGIN|stage=" + stage + "|request=" + requestId + "|reason=" + reason + "|dependencies=unknown");
}
@addMethod(CR4MapMenu)
event OnPlannerMarkSelectedGroundOrigin(requestId : int, questId : string, objectiveId : string, orderIndex : int, policyRequest : int,
    owner : string, generation : int, catalogueRequest : int, catalogueContext : string, loadSerial : int, revision : int, deferralRevision : int) : void
{
    var candidate : TravelerGroundSelectedOrigin;
    var game : CR4Game;
    var player : CR4Player;
    TravelerGroundSelectedReceipt("mark_attempt", requestId, "");
    if (requestId <= 0 || requestId <= travelerGroundSelectedMarkRequest || !traveler_manual_selection_identity(questId, objectiveId) || orderIndex < 0 || orderIndex >= 64 ||
        policyRequest != travelerGroundSelectedPolicyRequest || policyRequest != travelerRoutePolicyLastRequest || !travelerGroundSelectedPolicyOnly ||
        !TravelerObjectiveFollowMapCurrent(owner, generation)) { TravelerGroundSelectedReceipt("mark_rejected", requestId, "invalid_scope");return false; }
    if (requestId <= travelerGroundSelectedMarkRequest) { TravelerGroundSelectedReceipt("mark_rejected", requestId, "superseded");return false; }
    travelerGroundSelectedMarkRequest = requestId;travelerGroundSelectedMarkActive = false;travelerGroundSelectedMarkPreparing = true;
    game = theGame;player = (CR4Player)thePlayer;
    if (!game || !player) { TravelerGroundSelectedReceipt("mark_rejected", requestId, "no_session");return false; }
    candidate.requestId = requestId;candidate.policyRequest = policyRequest;candidate.questId = questId;candidate.objectiveId = objectiveId;candidate.orderIndex = orderIndex;
    candidate.loadSerial = loadSerial;candidate.revision = revision;candidate.deferralRevision = deferralRevision;candidate.player = player;
    candidate.world = game.GetWorld();candidate.journal = game.GetJournalManager();candidate.manager = game.GetCommonMapManager();
    if (!game.TravelerGroundSelectedFirst(candidate) || !TravelerObjectiveFollowMapCurrent(owner, generation)) { TravelerGroundSelectedReceipt("mark_rejected", requestId, "native_not_current");return false; }
    if (!travelerGroundSelectedMarkPreparing || requestId != travelerGroundSelectedMarkRequest || theGame != game || thePlayer != player || owner != travelerJournalBrowserOwner || generation != travelerJournalBrowserGeneration ||
        !travelerFollowCatalogueReady || catalogueRequest != travelerFollowCatalogueRequest || catalogueContext != travelerFollowCatalogueContext ||
        owner != travelerFollowCatalogueOwner || generation != travelerFollowCatalogueGeneration ||
        policyRequest != travelerRoutePolicyLastRequest || policyRequest != travelerGroundSelectedPolicyRequest || !travelerGroundSelectedPolicyOnly ||
        !game.TravelerPlannerCheckpointCurrent(loadSerial, revision) || !game.TravelerGroundSelectedVersions(loadSerial, revision, deferralRevision)) { TravelerGroundSelectedReceipt("mark_rejected", requestId, "context_changed");return false; }
    travelerGroundSelectedMark = candidate;travelerGroundSelectedMarkActive = true;travelerGroundSelectedMarkPreparing = false;
    TravelerGroundSelectedReceipt("marked", requestId, "");
}
@wrapMethod(CR4MapMenu)
function OnPlannerBeginGroundRoute(requestId : int, context : string, questId : string, objectiveId : string, pinTag : string, owner : string, generation : int,
    catalogueRequest : int, catalogueContext : string, loadSerial : int, revision : int)
{
    var stockResult : bool;
    var candidate : TravelerGroundSelectedOrigin;
    var marked : bool;
    candidate = travelerGroundSelectedMark;
    marked = travelerGroundSelectedMarkActive && travelerGroundSelectedMarkRequest == requestId && candidate.requestId == requestId && candidate.questId == questId && candidate.objectiveId == objectiveId;
    stockResult = wrappedMethod(requestId, context, questId, objectiveId, pinTag, owner, generation, catalogueRequest, catalogueContext, loadSerial, revision);
    if (!marked || !travelerGroundSelectedMarkActive || requestId != travelerGroundSelectedMarkRequest || !TravelerGroundIntent(requestId, context) || travelerGroundWork.status != "pending") return stockResult;
    if (candidate.world != travelerGroundWorld || candidate.journal != travelerGroundJournal || candidate.manager != travelerGroundManager || candidate.player != travelerGroundPlayer ||
        candidate.loadSerial != loadSerial || candidate.revision != revision) return stockResult;
    if (travelerGroundGame.TravelerGroundSelectedArm(candidate, this, requestId, context) && requestId == travelerGroundSelectedMarkRequest) travelerGroundSelectedMarkActive = false;
    return stockResult;
}
@wrapMethod(CR4MapMenu)
function OnPlannerCancelGroundRoute(requestId : int, context : string)
{
    var stockResult : bool;
    stockResult = wrappedMethod(requestId, context);
    if (requestId == travelerGroundSelectedMarkRequest) { travelerGroundSelectedMarkActive = false;travelerGroundSelectedMarkPreparing = false; }
    return stockResult;
}

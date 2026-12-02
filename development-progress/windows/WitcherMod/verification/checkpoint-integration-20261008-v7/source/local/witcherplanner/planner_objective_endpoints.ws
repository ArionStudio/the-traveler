// Original native map-pin positions only. No projection, routing or game writes.
// Caller catalogue correlation is echoed, NOT authenticated native catalogue proof.
struct TravelerObjectiveEndpoint
{
    var pinTag, worldPath, kind : string;
    var position : Vector;
    var authoredRadius, radius, visibleRadius : float;
    var known, discovered : bool;
}
struct TravelerObjectiveEndpointResult
{
    var success : bool;
    var reason, kind, owner, catalogueContext, questId, objectiveId, worldPath : string;
    var bindingGeneration, catalogueRequestId, checkpointLoadSerial, checkpointRevision, visitedPins, localMs : int;
    var catalogueCorrelationVerified, groundVerified, canNavigate : bool;
    var endpoints : array<TravelerObjectiveEndpoint>;
}
function traveler_endpoint_scalar(value : float, limit : float) : bool
{
    return value == value && value >= -limit && value <= limit;
}
function traveler_endpoint_nonnegative(value : float) : bool
{
    return value == value && value >= 0.f && value <= 100000.f;
}
@addMethod(CR4MapMenu)
function TravelerObjectiveEndpointCurrent(game : CR4Game, world : CWorld, journal : CWitcherJournalManager, manager : CCommonMapManager, owner : string, generation : int, loadSerial : int, revision : int) : bool
{
    if (!game || theGame != game || !TravelerManualSelectionBrowserCurrent(owner, generation)) return false;
    if (game.GetWorld() != world || game.GetJournalManager() != journal || game.GetCommonMapManager() != manager) return false;
    return theGame == game && game.TravelerPlannerCheckpointCurrent(loadSerial, revision) && travelerJournalBrowserActive && travelerJournalBrowserOwner == owner && travelerJournalBrowserGeneration == generation;
}
@addMethod(CR4MapMenu)
function TravelerReadObjectiveEndpoints(questId : string, objectiveId : string, owner : string, generation : int, catalogueRequest : int, catalogueContext : string, loadSerial : int, revision : int) : TravelerObjectiveEndpointResult
{
    var result : TravelerObjectiveEndpointResult;
    var game : CR4Game;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var manager : CCommonMapManager;
    var selection : TravelerManualSelectionResult;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var objective : CJournalQuestObjective;
    var nativeQuest, parentQuest : CJournalQuest;
    var pinEntry : CJournalQuestMapPin;
    var childEntry, resolved : CJournalBase;
    var pinTags : array<name>;
    var readPins : array<CJournalQuestMapPin>;
    var objectiveArea : name;
    var authoredRadius : float;
    var authoredRadii : array<float>;
    var nativePins : array<SCommonMapPinInstance>;
    var pinInstance : SCommonMapPinInstance;
    var endpoint : TravelerObjectiveEndpoint;
    var candidate : array<TravelerObjectiveEndpoint>;
    var suffix, prefix, objectiveWorldPath : string;
    var started, i, j, childCount, matches : int;
    result.owner = owner;
    result.bindingGeneration = generation;
    result.catalogueRequestId = catalogueRequest;
    result.catalogueContext = catalogueContext;
    result.questId = questId;
    result.objectiveId = objectiveId;
    result.checkpointLoadSerial = loadSerial;
    result.checkpointRevision = revision;
    result.localMs = -1;
    result.kind = "unavailable";
    if (!traveler_manual_selection_identity(questId, objectiveId) || catalogueRequest <= 0 || StrLen(catalogueContext) < 1 || StrLen(catalogueContext) > 128) result.reason = "invalid_request";
    prefix = owner + ":e:";
    suffix = ":g:" + generation + ":catalogue";
    if (result.reason == "" && (StrLen(catalogueContext) <= StrLen(prefix) + StrLen(suffix) || StrMid(catalogueContext, 0, StrLen(prefix)) != prefix || StrMid(catalogueContext, StrLen(catalogueContext)-StrLen(suffix), StrLen(suffix)) != suffix)) result.reason = "foreign_catalogue_context";
    if (result.reason == "" && (!theGame || !thePlayer)) result.reason = "no_session";
    if (result.reason != "") return result;
    game = theGame;
    world = game.GetWorld();
    journal = game.GetJournalManager();
    manager = game.GetCommonMapManager();
    if (!world || !journal || !manager || !TravelerObjectiveEndpointCurrent(game, world, journal, manager, owner, generation, loadSerial, revision)) { result.reason = "context_changed"; return result; }
    started = game.GetLocalTimeAsMilliseconds();
    if (started < 0) { result.reason = "invalid_clock"; return result; }
    pair.questId = questId; pair.objectiveId = objectiveId; pairs.PushBack(pair);
    selection = traveler_manual_selection_resolve(journal, pairs);
    if (!selection.success) result.reason = selection.reason;
    else if (selection.rows.Size() != 1 || !selection.rows[0].resolved) result.reason = "objective_not_revealed";
    else if (!selection.rows[0].available) { result.kind = "inactive_objective"; }
    else
    {
        objective = selection.rows[0].objective;
        nativeQuest = selection.rows[0].nativeQuest;
        childCount = objective.GetNumChildren();
        if (childCount < 0 || childCount > 128) result.reason = "pin_child_bound";
        for (i = 0; i < childCount && result.reason == ""; i += 1)
        {
            result.reason = traveler_manual_selection_clock(started);
            if (result.reason != "") break;
            childEntry = objective.GetChild(i);
            if (!childEntry) { result.reason = "invalid_pin_child"; break; }
            pinEntry = (CJournalQuestMapPin)childEntry;
            if (!pinEntry) continue;
            if (pinEntry.GetMapPinID() == '') continue;
            if (pinTags.Contains(pinEntry.GetMapPinID())) { result.reason = "duplicate_journal_pin"; break; }
            authoredRadius = pinEntry.GetRadius();
            if (!traveler_endpoint_nonnegative(authoredRadius)) { result.reason = "invalid_authored_radius"; break; }
            pinTags.PushBack(pinEntry.GetMapPinID()); authoredRadii.PushBack(authoredRadius); readPins.PushBack(pinEntry);
            if (pinTags.Size() > 32) result.reason = "endpoint_bound";
        }
        if (result.reason == "" && pinTags.Size() == 0) result.kind = "no_pin";
        if (result.reason == "" && pinTags.Size() > 0)
        {
            result.worldPath = world.GetDepotPath();
            objectiveArea = objective.GetWorld();
            objectiveWorldPath = manager.GetWorldPathFromAreaType(objectiveArea);
            if (StrLen(result.worldPath) < 1 || StrLen(result.worldPath) > 1024) result.reason = "invalid_world_path";
            else if (objectiveWorldPath == "") result.reason = "objective_world_unresolved";
            else if (objectiveWorldPath != result.worldPath) result.kind = "outside_current_world";
            else
            {
                nativePins = manager.GetMapPinInstances(result.worldPath);
                if (nativePins.Size() > 8192) result.reason = "native_pin_bound";
                if (result.reason == "") result.reason = traveler_manual_selection_clock(started);
                for (i = 0; i < nativePins.Size() && result.reason == ""; i += 1)
                {
                    result.reason = traveler_manual_selection_clock(started);
                    if (result.reason != "") break;
                    result.visitedPins += 1;
                    pinInstance = nativePins[i];
                    if (!pinTags.Contains(pinInstance.tag)) continue;
                    if (!manager.IsQuestPinType(pinInstance.type)) { result.reason = "pin_not_quest_type"; break; }
                    resolved = journal.GetEntryByGuid(pinInstance.guid);
                    if (!resolved || resolved.guid != objective.guid) { result.reason = "pin_guid_mismatch"; break; }
                    if (!pinInstance.isKnown && !pinInstance.isDiscovered) continue;
                    if (pinInstance.isDisabled) continue;
                    if (!traveler_endpoint_scalar(pinInstance.position.X, 1000000.f) || !traveler_endpoint_scalar(pinInstance.position.Y, 1000000.f) || !traveler_endpoint_scalar(pinInstance.position.Z, 1000000.f)) { result.reason = "invalid_native_position"; break; }
                    if (!traveler_endpoint_nonnegative(pinInstance.radius) || !traveler_endpoint_nonnegative(pinInstance.visibleRadius)) { result.reason = "invalid_native_radius"; break; }
                    matches = 0;
                    for (j = 0; j < candidate.Size(); j += 1) if (candidate[j].pinTag == NameToString(pinInstance.tag)) matches += 1;
                    if (matches > 0) { result.reason = "duplicate_native_pin"; break; }
                    j = pinTags.FindFirst(pinInstance.tag);
                    endpoint.pinTag = NameToString(pinInstance.tag);
                    if (StrLen(endpoint.pinTag) < 1 || StrLen(endpoint.pinTag) > 1024) { result.reason = "invalid_pin_tag"; break; }
                    endpoint.position = pinInstance.position;
                    endpoint.worldPath = result.worldPath;
                    endpoint.authoredRadius = authoredRadii[j]; endpoint.radius = pinInstance.radius; endpoint.visibleRadius = pinInstance.visibleRadius;
                    endpoint.known = pinInstance.isKnown; endpoint.discovered = pinInstance.isDiscovered;
                    endpoint.kind = "point_marker";
                    if (endpoint.authoredRadius > 0.f || endpoint.radius > 0.f || endpoint.visibleRadius > 0.f) endpoint.kind = "search_area";
                    candidate.PushBack(endpoint);
                    if (candidate.Size() > 32) result.reason = "endpoint_bound";
                }
                result.kind = "no_visible_native_pin";
                if (candidate.Size() > 0) result.kind = "native_markers";
            }
        }
        if (result.reason == "")
        {
            resolved = journal.GetEntryByTag(nativeQuest.GetUniqueScriptTag());
            if (!resolved || resolved.guid != nativeQuest.guid) result.reason = "journal_changed";
            resolved = journal.GetEntryByTag(objective.GetUniqueScriptTag());
            parentQuest = objective.GetParentQuest();
            if (!resolved || resolved.guid != objective.guid || !parentQuest || parentQuest.guid != nativeQuest.guid || NameToString(objective.GetUniqueScriptTag()) != StrMid(objectiveId, 8, StrLen(objectiveId)) || NameToString(nativeQuest.GetUniqueScriptTag()) != StrMid(questId, 6, StrLen(questId)) || journal.GetEntryStatus(objective) != selection.rows[0].objectiveStatus || journal.GetEntryStatus(nativeQuest) != selection.rows[0].questStatus) result.reason = "journal_changed";
            if (objective.GetNumChildren() != childCount || (pinTags.Size() > 0 && objective.GetWorld() != objectiveArea)) result.reason = "journal_changed";
            for (i = 0; i < readPins.Size() && result.reason == ""; i += 1)
                if (readPins[i].GetMapPinID() != pinTags[i] || readPins[i].GetRadius() != authoredRadii[i]) result.reason = "journal_changed";
        }
    }
    if (result.reason == "" && !TravelerObjectiveEndpointCurrent(game, world, journal, manager, owner, generation, loadSerial, revision)) result.reason = "context_changed";
    if (result.reason == "") result.reason = traveler_manual_selection_clock(started);
    if (theGame == game) result.localMs = game.GetLocalTimeAsMilliseconds() - started;
    if (result.reason == "" && (result.localMs < 0 || result.localMs > 25)) result.reason = "time_budget";
    // No native getters after this final primitive version/binding fence.
    if (result.reason == "" && (theGame != game || !game.TravelerPlannerCheckpointCurrent(loadSerial, revision) || !travelerJournalBrowserActive || travelerJournalBrowserOwner != owner || travelerJournalBrowserGeneration != generation || travelerJournalBrowserWorld != world || travelerJournalBrowserJournal != journal)) result.reason = "context_changed";
    // Commit original geometry only after whole validation. Failure has no partial XYZ.
    if (result.reason == "") { result.endpoints = candidate; result.success = true; }
    return result;
}

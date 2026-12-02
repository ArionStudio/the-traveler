// Explicit original-world marker publication. No route query/render/game writes.
@addField(CR4MapMenu)
private var travelerEndpointRequest : int;
@addField(CR4MapMenu)
private var travelerEndpointOwner : string;
@addField(CR4MapMenu)
private var travelerEndpointGeneration : int;
@addField(CR4MapMenu)
private var travelerEndpointActive : bool;
@addMethod(CR4MapMenu)
function TravelerEndpointBridgeCurrent(requestId : int, owner : string, generation : int, game : CR4Game, world : CWorld, journal : CWitcherJournalManager, manager : CCommonMapManager, loadSerial : int, revision : int) : bool
{
    if (!TravelerObjectiveEndpointCurrent(game, world, journal, manager, owner, generation, loadSerial, revision)) return false;
    return travelerEndpointActive && travelerEndpointRequest == requestId && travelerEndpointOwner == owner && travelerEndpointGeneration == generation;
}
@addMethod(CR4MapMenu)
event OnPlannerCancelObjectiveEndpoints(requestId : int, owner : string, generation : int) : void
{
    if (requestId == travelerEndpointRequest && owner == travelerEndpointOwner && generation == travelerEndpointGeneration) travelerEndpointActive = false;
}
@addMethod(CR4MapMenu)
event OnPlannerRequestObjectiveEndpoints(requestId : int, questId : string, objectiveId : string, owner : string, generation : int, catalogueRequest : int, catalogueContext : string, loadSerial : int, revision : int) : void
{
    var game : CR4Game;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var manager : CCommonMapManager;
    var result : TravelerObjectiveEndpointResult;
    var storage : CScriptedFlashValueStorage;
    var envelope, point : CScriptedFlashObject;
    var points : CScriptedFlashArray;
    var endpoint : TravelerObjectiveEndpoint;
    var i : int;
    LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_BRIDGE|stage=request|request=" + requestId + "|generation=" + generation + "|navigation=false");
    if (requestId <= 0 || requestId <= travelerEndpointRequest || !theGame || !thePlayer || !TravelerManualSelectionBrowserCurrent(owner, generation)) return false;
    game = theGame; world = game.GetWorld(); journal = game.GetJournalManager(); manager = game.GetCommonMapManager();
    if (!world || !journal || !manager || !TravelerObjectiveEndpointCurrent(game, world, journal, manager, owner, generation, loadSerial, revision)) return false;
    travelerEndpointRequest = requestId;travelerEndpointOwner = owner;travelerEndpointGeneration = generation;travelerEndpointActive = true;
    result = TravelerReadObjectiveEndpoints(questId, objectiveId, owner, generation, catalogueRequest, catalogueContext, loadSerial, revision);
    if (!TravelerEndpointBridgeCurrent(requestId, owner, generation, game, world, journal, manager, loadSerial, revision)) return false;
    storage = GetMenuFlashValueStorage();
    if (!storage) return false;
    envelope = storage.CreateTempFlashObject();points = storage.CreateTempFlashArray();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("owner", owner);
    envelope.SetMemberFlashInt("bindingGeneration", generation);
    envelope.SetMemberFlashInt("catalogueRequestId", catalogueRequest);
    envelope.SetMemberFlashString("catalogueContext", catalogueContext);
    envelope.SetMemberFlashInt("checkpointLoadSerial", loadSerial);
    envelope.SetMemberFlashInt("checkpointRevision", revision);
    envelope.SetMemberFlashString("questId", questId);
    envelope.SetMemberFlashString("objectiveId", objectiveId);
    envelope.SetMemberFlashBool("success", result.success);
    envelope.SetMemberFlashString("reason", result.reason);
    envelope.SetMemberFlashString("kind", result.kind);
    envelope.SetMemberFlashString("worldPath", result.worldPath);
    envelope.SetMemberFlashBool("catalogueCorrelationVerified", false);
    envelope.SetMemberFlashBool("groundVerified", false);
    envelope.SetMemberFlashBool("canNavigate", false);
    if (result.success)
    {
        for (i = 0; i < result.endpoints.Size(); i += 1)
        {
            endpoint = result.endpoints[i];point = storage.CreateTempFlashObject();
            point.SetMemberFlashString("pinTag", endpoint.pinTag);
            point.SetMemberFlashString("worldPath", endpoint.worldPath);
            point.SetMemberFlashString("kind", endpoint.kind);
            point.SetMemberFlashNumber("x", endpoint.position.X);
            point.SetMemberFlashNumber("y", endpoint.position.Y);
            point.SetMemberFlashNumber("z", endpoint.position.Z);
            point.SetMemberFlashNumber("authoredRadius", endpoint.authoredRadius);
            point.SetMemberFlashNumber("radius", endpoint.radius);
            point.SetMemberFlashNumber("visibleRadius", endpoint.visibleRadius);
            point.SetMemberFlashBool("known", endpoint.known);
            point.SetMemberFlashBool("discovered", endpoint.discovered);
            points.PushBackFlashObject(point);
        }
    }
    envelope.SetMemberFlashArray("endpoints", points);
    if (!TravelerEndpointBridgeCurrent(requestId, owner, generation, game, world, journal, manager, loadSerial, revision)) return false;
    storage.SetFlashObject("map.planner.objective.endpoints", envelope);
    LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_BRIDGE|stage=published|request=" + requestId + "|success=" + result.success + "|kind=" + result.kind + "|count=" + result.endpoints.Size() + "|navigation=false");
    if (travelerEndpointRequest == requestId && travelerEndpointOwner == owner && travelerEndpointGeneration == generation) travelerEndpointActive = false;
}

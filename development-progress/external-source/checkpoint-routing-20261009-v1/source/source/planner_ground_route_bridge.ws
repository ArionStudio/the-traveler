// Explicit incremental native FOOT endpoint connection. Unsaved/read-only.
@addField(CR4MapMenu)
private var travelerGroundRequest : int;
@addField(CR4MapMenu)
private var travelerGroundSequence : int;
@addField(CR4MapMenu)
private var travelerGroundGeneration : int;
@addField(CR4MapMenu)
private var travelerGroundCatalogueRequest : int;
@addField(CR4MapMenu)
private var travelerGroundLoad : int;
@addField(CR4MapMenu)
private var travelerGroundRevision : int;
@addField(CR4MapMenu)
private var travelerGroundStarted : int;
@addField(CR4MapMenu)
private var travelerGroundOwner : string;
@addField(CR4MapMenu)
private var travelerGroundContext : string;
@addField(CR4MapMenu)
private var travelerGroundCatalogueContext : string;
@addField(CR4MapMenu)
private var travelerGroundQuestId : string;
@addField(CR4MapMenu)
private var travelerGroundObjectiveId : string;
@addField(CR4MapMenu)
private var travelerGroundPinTag : string;
@addField(CR4MapMenu)
private var travelerGroundWorldPath : string;
@addField(CR4MapMenu)
private var travelerGroundActive : bool;
@addField(CR4MapMenu)
private var travelerGroundExecuting : bool;
@addField(CR4MapMenu)
private var travelerGroundPreparing : bool;
@addField(CR4MapMenu)
private var travelerGroundGame : CR4Game;
@addField(CR4MapMenu)
private var travelerGroundPlayer : CGameplayEntity;
@addField(CR4MapMenu)
private var travelerGroundWorld : CWorld;
@addField(CR4MapMenu)
private var travelerGroundJournal : CWitcherJournalManager;
@addField(CR4MapMenu)
private var travelerGroundManager : CCommonMapManager;
@addField(CR4MapMenu)
private var travelerGroundWork : TravelerGroundSearch;
@addMethod(CR4MapMenu)
function TravelerGroundIntent(requestId : int, context : string) : bool
{
    return travelerGroundActive && theGame == travelerGroundGame && thePlayer == travelerGroundPlayer &&
        travelerGroundGame.TravelerPlannerCheckpointCurrent(travelerGroundLoad, travelerGroundRevision) && requestId == travelerGroundRequest && context == travelerGroundContext &&
        travelerJournalBrowserActive && travelerGroundOwner == travelerJournalBrowserOwner && travelerGroundGeneration == travelerJournalBrowserGeneration &&
        travelerFollowCatalogueReady && travelerGroundCatalogueRequest == travelerFollowCatalogueRequest && travelerGroundCatalogueContext == travelerFollowCatalogueContext &&
        travelerGroundOwner == travelerFollowCatalogueOwner && travelerGroundGeneration == travelerFollowCatalogueGeneration;
}
@addMethod(CR4MapMenu)
function TravelerGroundCurrent(requestId : int, context : string) : bool
{
    var position : Vector;
    var now : int;
    if (!TravelerGroundIntent(requestId, context) || theGame != travelerGroundGame || thePlayer != travelerGroundPlayer) return false;
    if (!TravelerObjectiveEndpointCurrent(travelerGroundGame, travelerGroundWorld, travelerGroundJournal, travelerGroundManager, travelerGroundOwner, travelerGroundGeneration, travelerGroundLoad, travelerGroundRevision) ||
        !TravelerObjectiveFollowMapCurrent(travelerGroundOwner, travelerGroundGeneration)) return false;
    position = travelerGroundPlayer.GetWorldPosition();
    now = travelerGroundGame.GetLocalTimeAsMilliseconds();
    if (!traveler_ground_position(position) || VecDistance(position, travelerGroundWork.origin) > 0.5f || now < travelerGroundStarted || now - travelerGroundStarted > (travelerGroundWork.isStreamed ? 120000 : 15000)) return false;
    if (travelerGroundGame.GetGuiManager() != travelerJournalBrowserGUI || travelerGroundGame.GetJournalManager() != travelerGroundJournal || travelerGroundGame.GetCommonMapManager() != travelerGroundManager || travelerGroundGame.GetWorld() != travelerGroundWorld) return false;
    return TravelerGroundIntent(requestId, context) && theGame == travelerGroundGame && thePlayer == travelerGroundPlayer &&
        travelerGroundGame.TravelerPlannerCheckpointCurrent(travelerGroundLoad, travelerGroundRevision) &&
        travelerGroundWorld == travelerJournalBrowserWorld && travelerGroundJournal == travelerJournalBrowserJournal;
}
@addMethod(CR4MapMenu)
event OnPlannerCancelGroundRoute(requestId : int, context : string) : void
{
    if (requestId == travelerGroundRequest && context == travelerGroundContext) { travelerGroundActive = false;travelerGroundPreparing = false; }
}
@addMethod(CR4MapMenu)
event OnPlannerBeginGroundRoute(requestId : int, context : string, questId : string, objectiveId : string, pinTag : string, owner : string, generation : int, catalogueRequest : int, catalogueContext : string, loadSerial : int, revision : int) : void
{
    var endpoints : TravelerObjectiveEndpointResult;
    var endpoint : TravelerObjectiveEndpoint;
    var work : TravelerGroundSearch;
    var origin : Vector;
    var game : CR4Game;
    var player : CGameplayEntity;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var manager : CCommonMapManager;
    var i, matches, started : int;
    var worldPath : string;
    LogChannel('TheTravelerProbe', "TRAVELER_GROUND_ROUTE|stage=begin_attempt|request=" + requestId + "|global_route=false|duration_known=false");
    if (requestId <= 0 || requestId <= travelerGroundRequest || !traveler_manual_selection_identity(questId, objectiveId) || StrLen(pinTag) < 1 || StrLen(pinTag) > 1024 ||
        context != owner + ":g:" + generation + ":ground-route" || StrLen(context) > 128 || !TravelerObjectiveFollowMapCurrent(owner, generation)) return false;
    // Reserve before native getters. An older reentrant Begin never overwrites it.
    if (requestId <= travelerGroundRequest) return false;
    travelerGroundRequest = requestId;travelerGroundActive = false;travelerGroundExecuting = false;travelerGroundPreparing = true;travelerGroundContext = context;
    if (!travelerFollowCatalogueReady || catalogueRequest != travelerFollowCatalogueRequest || catalogueContext != travelerFollowCatalogueContext ||
        owner != travelerFollowCatalogueOwner || generation != travelerFollowCatalogueGeneration) return false;
    game = theGame;player = thePlayer;world = game.GetWorld();journal = game.GetJournalManager();manager = game.GetCommonMapManager();
    if (!travelerGroundPreparing || requestId != travelerGroundRequest || travelerGroundContext != context || theGame != game || thePlayer != player) return false;
    game.TravelerGroundGuidanceClear(0);
    origin = player.GetWorldPosition();started = game.GetLocalTimeAsMilliseconds();
    worldPath = world.GetDepotPath();
    if (started < 0 || !TravelerObjectiveEndpointCurrent(game, world, journal, manager, owner, generation, loadSerial, revision) ||
        !TravelerObjectiveFollowMapCurrent(owner, generation)) return false;
    // Native getters may synchronously begin/cancel another request. No getter follows this fence.
    if (!travelerGroundPreparing || requestId != travelerGroundRequest || travelerGroundContext != context || theGame != game || thePlayer != player ||
        !game.TravelerPlannerCheckpointCurrent(loadSerial, revision) || !travelerJournalBrowserActive || owner != travelerJournalBrowserOwner || generation != travelerJournalBrowserGeneration ||
        !travelerFollowCatalogueReady || catalogueRequest != travelerFollowCatalogueRequest || catalogueContext != travelerFollowCatalogueContext ||
        owner != travelerFollowCatalogueOwner || generation != travelerFollowCatalogueGeneration) return false;
    travelerGroundPreparing = false;
    // Correlation is authenticated before any accepted failure is published.
    travelerGroundOwner = owner;travelerGroundGeneration = generation;travelerGroundCatalogueRequest = catalogueRequest;travelerGroundCatalogueContext = catalogueContext;
    travelerGroundQuestId = questId;travelerGroundObjectiveId = objectiveId;travelerGroundPinTag = pinTag;travelerGroundLoad = loadSerial;travelerGroundRevision = revision;
    travelerGroundGame = game;travelerGroundPlayer = player;travelerGroundWorld = world;travelerGroundJournal = journal;travelerGroundManager = manager;
    travelerGroundWorldPath = worldPath;travelerGroundStarted = started;travelerGroundSequence = 0;
    work.origin = origin;work.target = origin;work.status = "endpoint_unavailable";travelerGroundWork = work;travelerGroundActive = true;
    endpoints = TravelerReadObjectiveEndpoints(questId, objectiveId, owner, generation, catalogueRequest, catalogueContext, loadSerial, revision);
    if (!endpoints.success) { TravelerGroundPublish(requestId, context);return false; }
    for (i = 0; i < endpoints.endpoints.Size(); i += 1)
        if (endpoints.endpoints[i].pinTag == pinTag) { endpoint = endpoints.endpoints[i];matches += 1; }
    if (matches != 1 || endpoint.kind != "point_marker" || endpoint.worldPath != world.GetDepotPath()) { TravelerGroundPublish(requestId, context);return false; }
    work = traveler_ground_begin(origin, endpoint.position);
    if (!TravelerObjectiveEndpointCurrent(game, world, journal, manager, owner, generation, loadSerial, revision) || !TravelerObjectiveFollowMapCurrent(owner, generation) ||
        theGame != game || thePlayer != player || requestId != travelerGroundRequest || travelerGroundContext != context ||
        !travelerFollowCatalogueReady || catalogueRequest != travelerFollowCatalogueRequest || catalogueContext != travelerFollowCatalogueContext) return false;
    travelerGroundOwner = owner;travelerGroundGeneration = generation;travelerGroundCatalogueRequest = catalogueRequest;travelerGroundCatalogueContext = catalogueContext;
    travelerGroundQuestId = questId;travelerGroundObjectiveId = objectiveId;travelerGroundPinTag = pinTag;travelerGroundLoad = loadSerial;travelerGroundRevision = revision;
    travelerGroundGame = game;travelerGroundPlayer = player;travelerGroundWorld = world;travelerGroundJournal = journal;travelerGroundManager = manager;
    travelerGroundWorldPath = endpoint.worldPath;travelerGroundWork = work;travelerGroundStarted = started;travelerGroundSequence = 0;travelerGroundActive = true;
    TravelerGroundPublish(requestId, context);
}
@addMethod(CR4MapMenu)
event OnPlannerStepGroundRoute(requestId : int, context : string, sequence : int) : void
{
    var work : TravelerGroundSearch;
    var endpoints : TravelerObjectiveEndpointResult;
    var i, matches : int;
    if (travelerGroundExecuting || sequence <= 0 || sequence > (travelerGroundWork.isStreamed ? 8192 : 256) || sequence != travelerGroundSequence + 1 || !TravelerGroundCurrent(requestId, context)) return false;
    travelerGroundSequence = sequence;travelerGroundExecuting = true;
    work = traveler_ground_step(travelerGroundWork, travelerGroundWorld, travelerGroundGame, this, requestId, context);
    if (!TravelerGroundCurrent(requestId, context)) { if (TravelerGroundIntent(requestId, context)) travelerGroundActive = false;return false; }
    if (work.status == "complete")
    {
        endpoints = TravelerReadObjectiveEndpoints(travelerGroundQuestId, travelerGroundObjectiveId, travelerGroundOwner, travelerGroundGeneration, travelerGroundCatalogueRequest, travelerGroundCatalogueContext, travelerGroundLoad, travelerGroundRevision);
        if (endpoints.success)
            for (i = 0; i < endpoints.endpoints.Size(); i += 1)
                if (endpoints.endpoints[i].pinTag == travelerGroundPinTag && endpoints.endpoints[i].kind == "point_marker" && endpoints.endpoints[i].worldPath == travelerGroundWorldPath &&
                    VecDistance(endpoints.endpoints[i].position, work.target) < 0.001f) matches += 1;
        if (matches != 1) { work.route.Clear();work.status = "endpoint_changed"; }
    }
    if (!TravelerGroundCurrent(requestId, context)) return false;
    travelerGroundWork = work;travelerGroundExecuting = false;
    TravelerGroundPublish(requestId, context);
}
@addMethod(CR4MapMenu)
function TravelerGroundPublish(requestId : int, context : string) : void
{
    var storage : CScriptedFlashValueStorage;
    var envelope, point : CScriptedFlashObject;
    var points : CScriptedFlashArray;
    var i, guidanceSerial : int;
    var complete : bool;
    if (!TravelerGroundCurrent(requestId, context)) return;
    complete = travelerGroundWork.status == "complete";
    storage = GetMenuFlashValueStorage();if (!storage) return;
    envelope = storage.CreateTempFlashObject();points = storage.CreateTempFlashArray();
    envelope.SetMemberFlashInt("schemaVersion", 1);envelope.SetMemberFlashInt("requestId", requestId);envelope.SetMemberFlashInt("sequence", travelerGroundSequence);
    envelope.SetMemberFlashString("context", context);envelope.SetMemberFlashString("owner", travelerGroundOwner);envelope.SetMemberFlashInt("bindingGeneration", travelerGroundGeneration);
    envelope.SetMemberFlashInt("catalogueRequestId", travelerGroundCatalogueRequest);envelope.SetMemberFlashString("catalogueContext", travelerGroundCatalogueContext);
    envelope.SetMemberFlashInt("checkpointLoadSerial", travelerGroundLoad);envelope.SetMemberFlashInt("checkpointRevision", travelerGroundRevision);
    envelope.SetMemberFlashString("questId", travelerGroundQuestId);envelope.SetMemberFlashString("objectiveId", travelerGroundObjectiveId);envelope.SetMemberFlashString("pinTag", travelerGroundPinTag);
    envelope.SetMemberFlashString("worldPath", travelerGroundWorldPath);envelope.SetMemberFlashString("scope", "verified_local_corridor");envelope.SetMemberFlashString("status", travelerGroundWork.status);
    envelope.SetMemberFlashInt("nativeCalls", travelerGroundWork.calls);envelope.SetMemberFlashBool("complete", complete);envelope.SetMemberFlashBool("durationKnown", false);
    envelope.SetMemberFlashBool("globalRouteVerified", false);envelope.SetMemberFlashBool("canNavigate", false);envelope.SetMemberFlashNumber("metres", travelerGroundWork.length);
    if (complete)
        for (i = 0; i < travelerGroundWork.route.Size(); i += 1)
        {
            point = storage.CreateTempFlashObject();point.SetMemberFlashNumber("x", travelerGroundWork.route[i].X);point.SetMemberFlashNumber("y", travelerGroundWork.route[i].Y);point.SetMemberFlashNumber("z", travelerGroundWork.route[i].Z);points.PushBackFlashObject(point);
        }
    envelope.SetMemberFlashArray("points", points);
    if (!TravelerGroundCurrent(requestId, context)) return;
    if (complete)
    {
        guidanceSerial = travelerGroundGame.TravelerGroundGuidanceAccept(travelerGroundWorld, travelerGroundJournal, travelerGroundManager, travelerGroundPlayer,
            travelerGroundQuestId, travelerGroundObjectiveId, travelerGroundPinTag, travelerGroundLoad, travelerGroundRevision, travelerGroundWork);
        if (guidanceSerial <= 0 || !TravelerGroundCurrent(requestId, context)) { if (guidanceSerial > 0) travelerGroundGame.TravelerGroundGuidanceClear(guidanceSerial);return; }
    }
    storage.SetFlashObject("map.planner.ground.route", envelope);
    // Callback may reserve a newer Begin. Retire only the exact published token.
    if (TravelerGroundIntent(requestId, context) && travelerGroundWork.status != "pending") travelerGroundActive = false;
    if (travelerGroundRequest == requestId && (travelerGroundSequence % 64 == 0 || travelerGroundWork.status != "pending")) LogChannel('TheTravelerProbe', "TRAVELER_GROUND_ROUTE|request=" + requestId + "|sequence=" + travelerGroundSequence + "|status=" + travelerGroundWork.status + "|calls=" + travelerGroundWork.calls + "|points=" + travelerGroundWork.route.Size() + "|global_route=false|duration_known=false");
}

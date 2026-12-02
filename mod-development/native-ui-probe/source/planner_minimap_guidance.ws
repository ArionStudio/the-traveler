// Own Flash channel only. Does not change native tracking, breadcrumbs or pins.
@addField(CR4HudModuleMinimap2)
private var travelerMinimapGeneration : int;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapRevision : int;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapWorld : CWorld;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapWorldName : string;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapDisplayed : bool;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapFlash : CScriptedFlashSprite;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapPreferenceRevision : int;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapPreferenceElapsed : float;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapPreferenceSignature : string;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapGroundSerial : int;
@addField(CR4HudModuleMinimap2)
private var travelerMinimapGuidanceEnabled : bool;

@wrapMethod(CR4HudModuleMinimap2)
function OnTick(timeDelta : float)
{
    var stockResult : bool;
    stockResult = wrappedMethod(timeDelta);
    // Preference publication is bounded and independent of geometry/stock pins.
    // World-route visibility deliberately does not govern map/minimap display.
    if (timeDelta == timeDelta && timeDelta > 0.f && timeDelta <= 10.f)
    {
        travelerMinimapPreferenceElapsed += timeDelta;
        if (travelerMinimapPreferenceElapsed >= 0.25f)
        {
            travelerMinimapPreferenceElapsed = 0.f;
            TravelerPublishMinimapPreferences(false);
            TravelerPublishMinimapGroundRoute();
        }
    }
    return stockResult;
}

@addMethod(CR4HudModuleMinimap2)
event OnTravelerMinimapConfigured(generation : int, worldName : string) : void
{
    var world : CWorld;
    var game : CR4Game;
    var expectedName : string;
    var flash : CScriptedFlashSprite;
    if (!theGame || generation <= 0 || StrLen(worldName) < 1 || StrLen(worldName) > 512) return false;
    flash = GetModuleFlash();
    if (!flash || (flash == travelerMinimapFlash && generation <= travelerMinimapGeneration)) return false;
    game = theGame;
    world = game.GetWorld();
    if (!world) return false;
    expectedName = StrReplace(StrAfterLast(world.GetPath(), StrChar(92)), ".w2w", "");
    if (expectedName != worldName || game.GetWorld() != world || theGame != game) return false;
    travelerMinimapGeneration = generation;
    travelerMinimapWorld = world;
    travelerMinimapWorldName = worldName;
    travelerMinimapFlash = flash;
    travelerMinimapPreferenceSignature = "";
    travelerMinimapGroundSerial = 0;
    TravelerPublishMinimapPreferences(true);
    return true;
}

@addMethod(CR4HudModuleMinimap2)
function TravelerPublishMinimapPreferences(force : bool) : bool
{
    var game : CR4Game;
    var hud : CR4ScriptedHud;
    var world : CWorld;
    var enabled, direction, lookahead : TravelerSharedPreferenceRead;
    var signature : string;
    var count, revision, generation : int;
    var guidance, nativeDirection : bool;
    var payload : CScriptedFlashObject;
    var storage : CScriptedFlashValueStorage;
    game = theGame;world = travelerMinimapWorld;generation = travelerMinimapGeneration;
    if (!game || !world || generation <= 0 || travelerMinimapPreferenceRevision == 2147483647) return false;
    hud = (CR4ScriptedHud)game.GetHud();
    if (!hud || (CR4HudModuleMinimap2)hud.GetHudModule("Minimap2Module") != this || game.GetWorld() != world) return false;
    enabled = TravelerReadSharedPreference("minimap_guidance_enabled");
    direction = TravelerReadSharedPreference("show_native_quest_direction");
    lookahead = TravelerReadSharedPreference("minimap_lookahead_visits");
    guidance = enabled.available && enabled.reason != "invalid_stored_value" && enabled.value == "true";
    nativeDirection = direction.available && direction.reason != "invalid_stored_value" && direction.value == "true";
    count = 5;
    if (lookahead.available && lookahead.reason != "invalid_stored_value" && TravelerSharedPreferenceValueValid("minimap_lookahead_visits", lookahead.value)) count = StringToInt(lookahead.value);
    else guidance = false;
    signature = "" + guidance + ":" + nativeDirection + ":" + count;
    if (!force && signature == travelerMinimapPreferenceSignature) return false;
    revision = travelerMinimapPreferenceRevision + 1;
    storage = GetModuleFlashValueStorage();
    if (!storage) return false;
    payload = storage.CreateTempFlashObject();
    payload.SetMemberFlashInt("schemaVersion", 1);payload.SetMemberFlashInt("generation", generation);
    payload.SetMemberFlashInt("token", revision);payload.SetMemberFlashString("worldName", travelerMinimapWorldName);
    payload.SetMemberFlashBool("guidanceEnabled", guidance);payload.SetMemberFlashBool("nativeQuestDirection", nativeDirection);payload.SetMemberFlashInt("lookahead", count);
    if (game.GetHud() != hud || (CR4HudModuleMinimap2)hud.GetHudModule("Minimap2Module") != this || GetModuleFlash() != travelerMinimapFlash || game.GetWorld() != world) return false;
    if (theGame != game || generation != travelerMinimapGeneration || world != travelerMinimapWorld || revision != travelerMinimapPreferenceRevision + 1) return false;
    travelerMinimapPreferenceRevision = revision;travelerMinimapPreferenceSignature = signature;
    travelerMinimapGuidanceEnabled = guidance;
    if (!guidance) travelerMinimapDisplayed = false;
    storage.SetFlashObject("hud.minimap.traveler.preferences", payload);
    return true;
}

@addMethod(CR4HudModuleMinimap2)
function TravelerPublishMinimapLocalRoute(world : CWorld, result : TravelerMapRouteResult, clearOnly : bool) : bool
{
    return TravelerPublishMinimapGeometry(theGame, world, result.points, result.status == "complete" && result.points.Size() >= 2 && result.points.Size() <= 25, clearOnly, 0, 0);
}

@addMethod(CR4HudModuleMinimap2)
function TravelerPublishMinimapGroundRoute() : bool
{
    var game : CR4Game;
    var snapshot : TravelerGroundGuidance;
    var empty : array<Vector>;
    var previous, windowResult : int;
    game = theGame;
    if (!game || !travelerMinimapGuidanceEnabled || travelerMinimapGeneration <= 0) return false;
    previous = travelerMinimapGroundSerial;
    // This is the actual game-owned reader, with native endpoint, adherence,
    // expiry and next-segment navigation revalidation. Never accept an AS cache.
    snapshot = game.TravelerGroundGuidanceRead();
    if (!snapshot.active)
    {
        if (previous <= 0) return false;
        return TravelerPublishMinimapGeometry(game, travelerMinimapWorld, empty, false, true, 0, previous);
    }
    if (snapshot.scope != "verified_local_corridor" || snapshot.status != "complete" || snapshot.serial <= 0 || snapshot.world != travelerMinimapWorld || snapshot.points.Size() < 2 || snapshot.points.Size() > 64) return false;
    windowResult = TravelerPublishMinimapLookahead(game, snapshot);
    if (windowResult != 0) return windowResult == 1;
    if (snapshot.serial == previous && travelerMinimapDisplayed) return false;
    return TravelerPublishMinimapGeometry(game, snapshot.world, snapshot.points, true, false, snapshot.serial, 0);
}

@addMethod(CR4HudModuleMinimap2)
function TravelerPublishMinimapGeometry(game : CR4Game, world : CWorld, geometry : array<Vector>, verified : bool, clearOnly : bool, groundSerial : int, clearSerial : int) : bool
{
    var hud : CR4ScriptedHud;
    var payload, leg, row : CScriptedFlashObject;
    var legs, points : CScriptedFlashArray;
    var storage : CScriptedFlashValueStorage;
    var revision, generation, i : int;
    var point : Vector;
    var valid : bool;
    var enabled : TravelerSharedPreferenceRead;
    if (!game || theGame != game || !world || world != travelerMinimapWorld || travelerMinimapGeneration <= 0 || travelerMinimapRevision == 2147483647) return false;
    hud = (CR4ScriptedHud)game.GetHud();
    if (!hud || (CR4HudModuleMinimap2)hud.GetHudModule("Minimap2Module") != this || game.GetWorld() != world) return false;
    revision = travelerMinimapRevision + 1;
    generation = travelerMinimapGeneration;
    enabled = TravelerReadSharedPreference("minimap_guidance_enabled");
    valid = !clearOnly && enabled.available && enabled.value == "true" && enabled.reason != "invalid_stored_value" && verified && geometry.Size() >= 2 && geometry.Size() <= 64;
    for (i = 0; valid && i < geometry.Size(); i += 1)
    {
        point = geometry[i];
        if (point.X != point.X || point.Y != point.Y || point.Z != point.Z || AbsF(point.X) > 1000000.f || AbsF(point.Y) > 1000000.f || AbsF(point.Z) > 1000000.f) valid = false;
    }
    storage = GetModuleFlashValueStorage();
    if (!storage) return false;
    payload = storage.CreateTempFlashObject();
    legs = storage.CreateTempFlashArray();
    points = storage.CreateTempFlashArray();
    if (valid)
    {
        for (i = 0; i < geometry.Size(); i += 1)
        {
            point = geometry[i];
            row = storage.CreateTempFlashObject();
            row.SetMemberFlashNumber("x", point.X);
            row.SetMemberFlashNumber("y", point.Y);
            row.SetMemberFlashNumber("z", point.Z);
            points.PushBackFlashObject(row);
        }
        leg = storage.CreateTempFlashObject();
        leg.SetMemberFlashString("visitId", "local-corridor");
        leg.SetMemberFlashBool("content", false);
        leg.SetMemberFlashBool("completed", false);
        leg.SetMemberFlashArray("points", points);
        legs.PushBackFlashObject(leg);
    }
    payload.SetMemberFlashInt("schemaVersion", 1);
    payload.SetMemberFlashInt("token", revision);
    payload.SetMemberFlashInt("generation", generation);
    payload.SetMemberFlashString("worldName", travelerMinimapWorldName);
    payload.SetMemberFlashString("scope", "verified_local_corridor");
    payload.SetMemberFlashInt("lookahead", 5);
    payload.SetMemberFlashBool("complete", valid);
    payload.SetMemberFlashArray("legs", legs);
    // All reentrant Flash-building/native getters precede the final pure fence.
    if (game.GetHud() != hud || (CR4HudModuleMinimap2)hud.GetHudModule("Minimap2Module") != this || GetModuleFlash() != travelerMinimapFlash || game.GetWorld() != world) return false;
    if (theGame != game || generation != travelerMinimapGeneration || world != travelerMinimapWorld || revision != travelerMinimapRevision + 1) return false;
    if (clearSerial > 0 && travelerMinimapGroundSerial != clearSerial) return false;
    if (groundSerial > 0 && !game.TravelerGroundGuidanceIntent(groundSerial)) return false;
    travelerMinimapRevision = revision;
    travelerMinimapDisplayed = valid;
    travelerMinimapGroundSerial = valid?groundSerial:0;
    storage.SetFlashObject("hud.minimap.traveler.route", payload);
    LogChannel('TheTravelerProbe', "TRAVELER_MINIMAP|generation=" + generation + "|token=" + revision + "|complete=" + valid + "|points=" + points.GetLength() + "|scope=local_corridor|render_verified=false|global_route=false");
    return true;
}

function traveler_minimap_publish_local(mapMenu : CR4MapMenu, requestToken : int, generation : int, imagePath : string, worldPath : string, dx : int, dy : int, result : TravelerMapRouteResult, clearOnly : bool) : void
{
    var game : CR4Game;
    var hud : CR4ScriptedHud;
    var minimapModule : CR4HudModuleMinimap2;
    var world : CWorld;
    game = theGame;
    if (!game || !mapMenu || mapMenu.TravelerMapRouteValidateRequest(requestToken, generation, imagePath, worldPath, dx, dy) != "ok") return;
    world = game.GetWorld();
    hud = (CR4ScriptedHud)game.GetHud();
    if (!world || !hud) return;
    minimapModule = (CR4HudModuleMinimap2)hud.GetHudModule("Minimap2Module");
    if (!minimapModule || theGame != game || mapMenu.TravelerMapRouteValidateRequest(requestToken, generation, imagePath, worldPath, dx, dy) != "ok") return;
    minimapModule.TravelerPublishMinimapLocalRoute(world, result, clearOnly);
}

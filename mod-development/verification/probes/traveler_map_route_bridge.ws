// Explicit owned local-route -> already-open full-map bridge.
// No menu launch, automatic query, tracking/camera/pin/actor/save mutation.
// These GUI fields are transient request metadata, never saved properties.
@addField(CR4GuiManager)
private var travelerMapRouteNonce : int;
@addField(CR4GuiManager)
private var travelerMapRoutePendingToken : int;
@addField(CR4GuiManager)
private var travelerMapRoutePendingMap : CR4MapMenu;
@addField(CR4GuiManager)
private var travelerMapRoutePendingWorld : CWorld;
@addField(CR4GuiManager)
private var travelerMapRoutePendingWorldPath : string;
@addField(CR4GuiManager)
private var travelerMapRoutePendingDX : int;
@addField(CR4GuiManager)
private var travelerMapRoutePendingDY : int;
@addField(CR4GuiManager)
private var travelerMapRoutePendingCorridor : bool;
@addField(CR4GuiManager)
private var travelerMapRoutePendingScan : bool;

@addMethod(CR4GuiManager)
function TravelerMapRouteBeginRequest(mapMenu : CR4MapMenu, world : CWorld, dx : int, dy : int) : int
{
    if (!mapMenu || !world || travelerMapRouteNonce < 0 || travelerMapRouteNonce >= 2147483647)
    {
        return 0;
    }
    travelerMapRouteNonce += 1;
    travelerMapRoutePendingToken = travelerMapRouteNonce;
    travelerMapRoutePendingMap = mapMenu;
    travelerMapRoutePendingWorld = world;
    travelerMapRoutePendingWorldPath = world.GetDepotPath();
    travelerMapRoutePendingDX = dx;
    travelerMapRoutePendingDY = dy;
    travelerMapRoutePendingCorridor = false;
    travelerMapRoutePendingScan = false;
    return travelerMapRouteNonce;
}

@addMethod(CR4GuiManager)
function TravelerMapRouteBeginCorridorRequest(mapMenu : CR4MapMenu, world : CWorld, hx : int, hy : int) : int
{
    var token, previousNonce : int;
    if (!((hx == 1 && hy == 0) || (hx == -1 && hy == 0) || (hx == 0 && hy == 1) || (hx == 0 && hy == -1)))
    {
        return 0;
    }
    previousNonce = travelerMapRouteNonce;
    token = TravelerMapRouteBeginRequest(mapMenu, world, hx, hy);
    if (token > 0 && token == previousNonce + 1 && token == travelerMapRouteNonce && token == travelerMapRoutePendingToken && travelerMapRoutePendingMap == mapMenu && travelerMapRoutePendingWorld == world && travelerMapRoutePendingDX == hx && travelerMapRoutePendingDY == hy)
    {
        travelerMapRoutePendingCorridor = true;
        return token;
    }
    return 0;
}

@addMethod(CR4GuiManager)
function TravelerMapRouteIsCorridorRequest(mapMenu : CR4MapMenu, token : int) : bool
{
    return token > 0 && token == travelerMapRouteNonce && token == travelerMapRoutePendingToken && travelerMapRoutePendingMap == mapMenu && travelerMapRoutePendingCorridor;
}

@addMethod(CR4GuiManager)
function TravelerMapRouteBeginScanRequest(mapMenu : CR4MapMenu, world : CWorld) : int
{
    var token, previousNonce : int;
    previousNonce = travelerMapRouteNonce;
    token = TravelerMapRouteBeginCorridorRequest(mapMenu, world, 1, 0);
    if (token > 0 && token == previousNonce + 1 && token == travelerMapRouteNonce && token == travelerMapRoutePendingToken && travelerMapRoutePendingMap == mapMenu && travelerMapRoutePendingWorld == world && travelerMapRoutePendingDX == 1 && travelerMapRoutePendingDY == 0 && travelerMapRoutePendingCorridor)
    {
        travelerMapRoutePendingScan = true;
        return token;
    }
    return 0;
}

@addMethod(CR4GuiManager)
function TravelerMapRouteIsScanRequest(mapMenu : CR4MapMenu, token : int) : bool
{
    return token > 0 && token == travelerMapRouteNonce && token == travelerMapRoutePendingToken && travelerMapRoutePendingMap == mapMenu && travelerMapRoutePendingScan;
}

@addMethod(CR4GuiManager)
function TravelerMapRouteMatchesRequest(mapMenu : CR4MapMenu, world : CWorld, token : int, worldPath : string, dx : int, dy : int) : bool
{
    return token > 0 && token <= 2147483647 && token == travelerMapRouteNonce && token == travelerMapRoutePendingToken && travelerMapRoutePendingMap == mapMenu && travelerMapRoutePendingWorld == world && travelerMapRoutePendingWorldPath == worldPath && travelerMapRoutePendingDX == dx && travelerMapRoutePendingDY == dy;
}

@addMethod(CR4GuiManager)
function TravelerMapRouteFinishRequest(mapMenu : CR4MapMenu, token : int) : void
{
    if (token > 0 && travelerMapRoutePendingToken == token && travelerMapRoutePendingMap == mapMenu)
    {
        travelerMapRoutePendingToken = 0;
        travelerMapRoutePendingMap = NULL;
        travelerMapRoutePendingWorld = NULL;
        travelerMapRoutePendingWorldPath = "";
        travelerMapRoutePendingDX = 0;
        travelerMapRoutePendingDY = 0;
        travelerMapRoutePendingCorridor = false;
        travelerMapRoutePendingScan = false;
    }
}

function traveler_map_route_find_map(gui : CR4GuiManager) : CR4MapMenu
{
    var cursor : CR4Menu;
    var mapMenu : CR4MapMenu;
    var i : int;
    if (gui)
    {
        cursor = gui.GetRootMenu();
        for (i = 0; i < 8; i += 1)
        {
            if (!cursor)
            {
                break;
            }
            mapMenu = (CR4MapMenu)cursor;
            if (mapMenu)
            {
                return mapMenu;
            }
            cursor = (CR4Menu)cursor.GetSubMenu();
        }
    }
    return mapMenu;
}

exec function traveler_probe_map_route(dx : int, dy : int)
{
    var gui : CR4GuiManager;
    var mapMenu : CR4MapMenu;
    var world : CWorld;
    var flash : CScriptedFlashSprite;
    var request : CScriptedFlashFunction;
    var token : int;
    var worldPath : string;
    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=no_session|ground_verified=false");
        return;
    }
    if (dx < -2 || dx > 2 || dy < -2 || dy > 2 || (dx == 0 && dy == 0))
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=invalid_target|ground_verified=false");
        return;
    }
    gui = theGame.GetGuiManager();
    mapMenu = traveler_map_route_find_map(gui);
    world = theGame.GetWorld();
    if (!gui || !mapMenu || !world)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=map_unavailable|ground_verified=false");
        return;
    }
    if (!mapMenu.IsCurrentAreaShown())
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=map_mismatch|ground_verified=false");
        return;
    }
    worldPath = world.GetDepotPath();
    if (StrLen(worldPath) < 1 || StrLen(worldPath) > 1024)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=world_mismatch|ground_verified=false");
        return;
    }
    flash = mapMenu.GetMenuFlash();
    if (!flash)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=display_unavailable|ground_verified=false");
        return;
    }
    request = flash.GetMemberFlashFunction("RequestTravelerRouteProbe");
    if (!request)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=driver_unavailable|ground_verified=false");
        return;
    }
    token = gui.TravelerMapRouteBeginRequest(mapMenu, world, dx, dy);
    if (token > 0)
    {
        mapMenu.TravelerMapRouteSendRequest(request, token, worldPath, dx, dy);
    }
    else
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=token_exhausted|ground_verified=false");
    }
}

exec function traveler_probe_map_corridor(hx : int, hy : int)
{
    var gui : CR4GuiManager;
    var mapMenu : CR4MapMenu;
    var world : CWorld;
    var flash : CScriptedFlashSprite;
    var request : CScriptedFlashFunction;
    var token : int;
    var worldPath : string;
    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=no_session|ground_verified=false");
        return;
    }
    if (!((hx == 1 && hy == 0) || (hx == -1 && hy == 0) || (hx == 0 && hy == 1) || (hx == 0 && hy == -1)))
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=invalid_target|ground_verified=false");
        return;
    }
    gui = theGame.GetGuiManager();
    mapMenu = traveler_map_route_find_map(gui);
    world = theGame.GetWorld();
    if (!gui || !mapMenu || !world)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=map_unavailable|ground_verified=false");
        return;
    }
    if (!mapMenu.IsCurrentAreaShown())
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=map_mismatch|ground_verified=false");
        return;
    }
    worldPath = world.GetDepotPath();
    if (StrLen(worldPath) < 1 || StrLen(worldPath) > 1024)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=world_mismatch|ground_verified=false");
        return;
    }
    flash = mapMenu.GetMenuFlash();
    if (!flash)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=display_unavailable|ground_verified=false");
        return;
    }
    request = flash.GetMemberFlashFunction("RequestTravelerRouteProbe");
    if (!request)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=driver_unavailable|ground_verified=false");
        return;
    }
    token = gui.TravelerMapRouteBeginCorridorRequest(mapMenu, world, hx, hy);
    if (token > 0)
    {
        mapMenu.TravelerMapRouteSendRequest(request, token, worldPath, hx, hy);
    }
    else
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=token_exhausted|ground_verified=false");
    }
}

exec function traveler_probe_map_scan()
{
    var gui : CR4GuiManager;
    var mapMenu : CR4MapMenu;
    var world : CWorld;
    var flash : CScriptedFlashSprite;
    var request : CScriptedFlashFunction;
    var token : int;
    var worldPath : string;
    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=no_session|ground_verified=false");
        return;
    }
    gui = theGame.GetGuiManager();
    mapMenu = traveler_map_route_find_map(gui);
    world = theGame.GetWorld();
    if (!gui || !mapMenu || !world)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=map_unavailable|ground_verified=false");
        return;
    }
    if (!mapMenu.IsCurrentAreaShown())
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=map_mismatch|ground_verified=false");
        return;
    }
    worldPath = world.GetDepotPath();
    if (StrLen(worldPath) < 1 || StrLen(worldPath) > 1024)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=world_mismatch|ground_verified=false");
        return;
    }
    flash = mapMenu.GetMenuFlash();
    if (!flash)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=display_unavailable|ground_verified=false");
        return;
    }
    request = flash.GetMemberFlashFunction("RequestTravelerRouteProbe");
    if (!request)
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=driver_unavailable|ground_verified=false");
        return;
    }
    token = gui.TravelerMapRouteBeginScanRequest(mapMenu, world);
    if (token > 0)
    {
        // 1,0 binds this request; the scanner may select a different actual route.
        mapMenu.TravelerMapRouteSendRequest(request, token, worldPath, 1, 0);
    }
    else
    {
        LogChannel('TheTravelerProbe', "MAP_ROUTE|status=token_exhausted|ground_verified=false");
    }
}

@addMethod(CR4MapMenu)
function TravelerMapRouteSendRequest(request : CScriptedFlashFunction, token : int, worldPath : string, dx : int, dy : int) : void
{
    var gui : CR4GuiManager;
    var world : CWorld;
    var mapSize : float;
    var textureSize : int;
    var imagePath : string;
    gui = m_guiManager;
    if (!gui && theGame)
    {
        gui = theGame.GetGuiManager();
    }
    if (theGame && thePlayer && request && gui && token > 0 && token <= 2147483647)
    {
        world = theGame.GetWorld();
        if (world && gui.TravelerMapRouteMatchesRequest(this, world, token, worldPath, dx, dy) && traveler_map_route_find_map(gui) == this && IsCurrentAreaShown() && world.GetDepotPath() == worldPath)
        {
            // Stock UpdateMapSettings uses these same shown-area getters.
            // Each explicit request carries fresh native settings; no inferred
            // scale, cached AS configuration, or world-path/image-key conversion.
            mapSize = theGame.GetMiniMapSize(GetShownMapType());
            textureSize = theGame.GetMiniMapTextureSize(GetShownMapType());
            imagePath = GetShownMapName();
            if (mapSize == mapSize && mapSize >= 1.f && mapSize < 2147483648.f && textureSize > 0 && StrLen(imagePath) > 0 && StrLen(imagePath) <= 1024)
            {
                request.InvokeSelfSevenArgs(FlashArgInt(token), FlashArgString(worldPath), FlashArgInt(dx), FlashArgInt(dy), FlashArgNumber(mapSize), FlashArgInt(textureSize), FlashArgString(imagePath));
                LogChannel('TheTravelerProbe', "MAP_ROUTE|status=requested|token=" + token + "|ground_verified=false");
            }
            else
            {
                OnTravelerRouteProbeRejected(token, "invalid_settings");
            }
        }
        else
        {
            OnTravelerRouteProbeRejected(token, "native_context");
        }
    }
    else
    {
        OnTravelerRouteProbeRejected(token, "native_context");
    }
}

@addMethod(CR4MapMenu)
event OnTravelerRouteProbeRejected(token : int, reason : string) : void
{
    var gui : CR4GuiManager;
    var safeReason : string;
    if (token > 0 && token <= 2147483647)
    {
        safeReason = "invalid_reason";
        if (StrLen(reason) > 0 && StrLen(reason) <= 64 && (reason == "inactive" || reason == "stage_unavailable" || reason == "wrong_layer" || reason == "loading" || reason == "invalid_world" || reason == "invalid_target" || reason == "invalid_map_size" || reason == "invalid_texture_size" || reason == "invalid_image_path" || reason == "invalid_clock" || reason == "map_configuration_unavailable" || reason == "native_context" || reason == "invalid_settings"))
        {
            safeReason = reason;
        }
        LogChannel('TheTravelerProbe', "MAP_ROUTE_REJECT|token=" + token + "|reason=" + safeReason + "|ground_verified=false");
        gui = m_guiManager;
        if (!gui && theGame)
        {
            gui = theGame.GetGuiManager();
        }
        if (gui)
        {
            gui.TravelerMapRouteFinishRequest(this, token);
        }
    }
}

@addMethod(CR4MapMenu)
function TravelerMapRouteValidateRequest(token : int, generation : int, imagePath : string, worldPath : string, dx : int, dy : int) : string
{
    var gui : CR4GuiManager;
    var world : CWorld;
    if (token <= 0 || token > 2147483647 || generation <= 0 || generation > 2147483647 || StrLen(imagePath) < 1 || StrLen(imagePath) > 1024 || StrLen(worldPath) < 1 || StrLen(worldPath) > 1024)
    {
        return "invalid_request";
    }
    if (dx < -2 || dx > 2 || dy < -2 || dy > 2 || (dx == 0 && dy == 0))
    {
        return "invalid_target";
    }
    if (!theGame || !thePlayer)
    {
        return "no_session";
    }
    gui = theGame.GetGuiManager();
    world = theGame.GetWorld();
    if (!gui || !world)
    {
        return "map_unavailable";
    }
    if (!gui.TravelerMapRouteMatchesRequest(this, world, token, worldPath, dx, dy))
    {
        return "stale_request";
    }
    if (traveler_map_route_find_map(gui) != this || !IsCurrentAreaShown() || GetShownMapName() != imagePath)
    {
        return "map_mismatch";
    }
    if (world.GetDepotPath() != worldPath)
    {
        return "world_mismatch";
    }
    return "ok";
}

@addMethod(CR4MapMenu)
event OnTravelerRouteProbeRequest(token : int, generation : int, imagePath : string, worldPath : string, dx : int, dy : int) : void
{
    var gui : CR4GuiManager;
    var response, row : CScriptedFlashObject;
    var points : CScriptedFlashArray;
    var result : TravelerMapRouteResult;
    var point : Vector;
    var status, probeMode, sourceXY, targetXY, headingLabel : string;
    var geometryValid, corridorRequest, scanRequest : bool;
    var i : int;

    // Native CR4MenuBase owns this originating GUI handle. Retain it locally
    // so session/GUI changes during the solve cannot strand pending references.
    gui = m_guiManager;
    if (!gui && theGame)
    {
        gui = theGame.GetGuiManager();
    }
    response = GetMenuFlashValueStorage().CreateTempFlashObject();
    points = GetMenuFlashValueStorage().CreateTempFlashArray();
    response.SetMemberFlashInt("token", token);
    response.SetMemberFlashInt("generation", generation);
    response.SetMemberFlashString("imagePath", imagePath);
    response.SetMemberFlashString("worldPath", worldPath);
    probeMode = "unbound";
    headingLabel = "heading";
    sourceXY = "unavailable";
    targetXY = "unavailable";
    status = TravelerMapRouteValidateRequest(token, generation, imagePath, worldPath, dx, dy);
    if (status == "ok")
    {
        corridorRequest = gui.TravelerMapRouteIsCorridorRequest(this, token);
        scanRequest = gui.TravelerMapRouteIsScanRequest(this, token);
        probeMode = "short";
        if (scanRequest)
        {
            probeMode = "scan";
            headingLabel = "request_heading";
            result = traveler_map_route_solve_corridor_scan();
        }
        else if (corridorRequest)
        {
            probeMode = "corridor";
            result = traveler_map_route_solve_corridor(dx, dy);
        }
        else
        {
            result = traveler_map_route_solve_local(dx, dy);
        }
        // Revalidate exact pending intent and current map/world after native calls.
        status = TravelerMapRouteValidateRequest(token, generation, imagePath, worldPath, dx, dy);
        if (status == "ok" && (gui.TravelerMapRouteIsCorridorRequest(this, token) != corridorRequest || gui.TravelerMapRouteIsScanRequest(this, token) != scanRequest))
        {
            status = "probe_mode_changed";
        }
        if (status == "ok")
        {
            status = result.status;
            if (result.status == "complete")
            {
                geometryValid = result.points.Size() >= 2 && result.points.Size() <= 25;
                if (corridorRequest && result.points.Size() > 24)
                {
                    geometryValid = false;
                }
                for (i = 0; i < result.points.Size() && i < 25; i += 1)
                {
                    point = result.points[i];
                    if (point.X != point.X || point.Y != point.Y || point.Z != point.Z || AbsF(point.X) > 1000000.f || AbsF(point.Y) > 1000000.f || AbsF(point.Z) > 1000000.f)
                    {
                        geometryValid = false;
                    }
                }
                if (geometryValid)
                {
                    for (i = 0; i < result.points.Size(); i += 1)
                    {
                        point = result.points[i];
                        row = GetMenuFlashValueStorage().CreateTempFlashObject();
                        row.SetMemberFlashNumber("x", point.X);
                        row.SetMemberFlashNumber("y", point.Y);
                        row.SetMemberFlashNumber("z", point.Z);
                        // Schema marker only. Native checks establish provenance.
                        row.SetMemberFlashString("source", "the-traveler-owned-fixture");
                        points.PushBackFlashObject(row);
                    }
                    status = "ok";
                    point = result.points[0];
                    sourceXY = "" + point.X + "," + point.Y;
                    point = result.points[result.points.Size() - 1];
                    targetXY = "" + point.X + "," + point.Y;
                }
                else
                {
                    status = "invalid_geometry";
                }
            }
        }
    }
    response.SetMemberFlashString("status", status);
    response.SetMemberFlashArray("points", points);
    GetMenuFlashValueStorage().SetFlashObject("map.traveler.route.probe", response);
    // Transport receipt only; publication does not prove native map rendering.
    LogChannel('TheTravelerProbe', "MAP_ROUTE_RESULT|token=" + token + "|status=" + status + "|point_count=" + points.GetLength() + "|native_calls=" + result.nativeCalls + "|engine_seconds=" + result.engineSeconds + "|local_ms=" + result.localMilliseconds + "|probe=" + probeMode + "|path_length=" + result.length + "|source_xy=" + sourceXY + "|target_xy=" + targetXY + "|" + headingLabel + "=" + dx + "," + dy + "|solver_status=" + result.status + "|solver_stage=" + result.stage + "|ground_verified=false");
    if (status == "ok" && corridorRequest)
    {
        for (i = 0; i < result.points.Size() && i < 24; i += 1)
        {
            point = result.points[i];
            LogChannel('TheTravelerProbe', "MAP_ROUTE_POINT|token=" + token + "|index=" + i + "|x=" + point.X + "|y=" + point.Y + "|z=" + point.Z + "|ground_verified=false");
        }
    }
    if (gui)
    {
        // A reentrant fresh request is preserved: Finish matches map and token.
        gui.TravelerMapRouteFinishRequest(this, token);
    }
}

@addMethod(CR4MapMenu)
event OnTravelerRouteProbeCancel(token : int) : void
{
    var gui : CR4GuiManager;
    if (token > 0 && token <= 2147483647)
    {
        gui = m_guiManager;
        if (!gui && theGame)
        {
            gui = theGame.GetGuiManager();
        }
        if (gui)
        {
            gui.TravelerMapRouteFinishRequest(this, token);
        }
    }
}

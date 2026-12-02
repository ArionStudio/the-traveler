// Verification-only observation. No hooks, pause/lock/input/menu/cursor setters.
// Requires the exact map token already claimed by traveler_test_map_status.
// Native state is an observation, not an atomic input or rendered-cursor proof.
@addMethod(CR4Game)
function TravelerInputStateLabel(value : string) : string
{
    // Only fixed stock names may enter the structural log envelope.
    if (value == "EMPTY_CONTEXT" || value == "Exploration" || value == "keyboardmouse" || value == "xboxone" || value == "xbox" || value == "ps4" || value == "ps5" || value == "switch" || value == "steam" || value == "switch2mouser") return value;
    return "other";
}

@addMethod(CR4Game)
function TravelerInputState(request_token : int, map_token : int) : void
{
    var observedGame : CR4Game;
    var gui, currentGui : CR4GuiManager;
    var root, currentRoot : CR4CommonMenu;
    var mapMenu, currentMap : CR4MapMenu;
    var world, currentWorld : CWorld;
    var input : CInputManager;
    var reason, contextName, deviceName : string;
    var gameActive, activePause, pcInput, gamepadInput, mousePresent, contextBlocked : bool;
    var cursorRequests, contextLength, deviceLength, lockHandle : int;

    reason = "";
    observedGame = theGame;
    cursorRequests = -1;
    if (request_token <= 0 || map_token <= 0) reason = "invalid_request";
    if (reason == "") reason = TravelerTestMapSafety();
    if (reason == "" && (!travelerTestMapActive || !travelerTestMapAccepted || !travelerTestMapClaimed || travelerTestMapClosing || travelerTestMapToken != map_token)) reason = "map_not_owned";
    if (reason == "")
    {
        world = GetWorld();
        gui = GetGuiManager();
        input = theInput;
        lockHandle = travelerTestLockHandle;
        if (!input) reason = "input_unavailable";
        else if (!gui || gui != travelerTestMapGui || world != travelerTestMapWorld || lockHandle != travelerTestMapLockHandle) reason = "context_changed";
    }
    if (reason == "")
    {
        root = (CR4CommonMenu)gui.GetRootMenu();
        if (!root || root != travelerTestMapRoot || root.GetMenuName() != 'CommonMenu') reason = "root_not_owned";
        else
        {
            mapMenu = (CR4MapMenu)root.GetSubMenu();
            if (!mapMenu || mapMenu != travelerTestMapObject || mapMenu.GetMenuName() != 'MapMenu' || mapMenu.GetSubMenu()) reason = "map_not_owned";
            else if (!mapMenu.TravelerTestMapConfigured()) reason = "map_not_configured";
        }
    }
    if (reason == "")
    {
        gameActive = IsActive();
        activePause = IsActivelyPaused();
        contextName = NameToString(input.GetContext());
        deviceName = NameToString(input.GetLastUsedDeviceName());
        pcInput = input.LastUsedPCInput();
        gamepadInput = input.LastUsedGamepad();
        mousePresent = input.IsMousePresent();
        contextBlocked = root.m_contextInputBlocked;
        cursorRequests = gui.mouseCursorRequestStack;
        contextLength = StrLen(contextName);
        deviceLength = StrLen(deviceName);
        contextName = TravelerInputStateLabel(contextName);
        deviceName = TravelerInputStateLabel(deviceName);

        reason = TravelerTestMapSafety();
        if (reason == "")
        {
            currentRoot = (CR4CommonMenu)gui.GetRootMenu();
            if (currentRoot) currentMap = (CR4MapMenu)currentRoot.GetSubMenu();
            currentWorld = GetWorld();
            currentGui = GetGuiManager();
            // No native getter after this pure ownership fence and before logging.
            if (theGame != observedGame || currentWorld != world || currentGui != gui || theInput != input || currentRoot != root || currentMap != mapMenu || !travelerTestMapActive || !travelerTestMapAccepted || !travelerTestMapClaimed || travelerTestMapClosing || travelerTestMapToken != map_token || travelerTestMapWorld != world || travelerTestMapGui != gui || travelerTestMapRoot != root || travelerTestMapObject != mapMenu || travelerTestLockHandle != lockHandle || travelerTestMapLockHandle != lockHandle || !travelerTestLockOwned || !travelerTestPauseOwned || travelerTestPauseWorld != world || travelerTestLockWorld != world || travelerTestClosePrepared) reason = "context_changed";
        }
    }
    if (reason != "")
    {
        LogChannel('TheTravelerProbe', "TRAVELER_INPUT_STATE|schema=1|source_token=input-state-v1|request_token=" + request_token + "|map_token=" + map_token + "|success=false|reason=" + reason + "|input_verified=false|cursor_verified=false|mutation=false");
        return;
    }
    LogChannel('TheTravelerProbe', "TRAVELER_INPUT_STATE|schema=1|source_token=input-state-v1|request_token=" + request_token + "|map_token=" + map_token + "|success=true|reason=|map_owned=true|configured=true|game_active=" + gameActive + "|active_pause=" + activePause + "|pc_input=" + pcInput + "|gamepad_input=" + gamepadInput + "|mouse_present=" + mousePresent + "|input_context=" + contextName + "|input_context_length=" + contextLength + "|device=" + deviceName + "|device_length=" + deviceLength + "|context_blocked=" + contextBlocked + "|cursor_requests=" + cursorRequests + "|pause_owned=true|lock_owned=true|input_verified=false|cursor_verified=false|mutation=false");
}

exec function traveler_probe_input_state(request_token : int, map_token : int)
{
    if (theGame) theGame.TravelerInputState(request_token, map_token);
    else LogChannel('TheTravelerProbe', "TRAVELER_INPUT_STATE|schema=1|source_token=input-state-v1|request_token=" + request_token + "|map_token=" + map_token + "|success=false|reason=no_game|input_verified=false|cursor_verified=false|mutation=false");
}

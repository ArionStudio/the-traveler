// Opt-in verification clone only. No hooks, stock replacements or UI edits.
// Explicit native transitions, distinct from keyboard shortcut acceptance.
// configured means base OnConfigUI ran; Initialize/render may still be pending.
// Every receipt keeps ready/render_verified false. Controller must inspect fresh
// MapTimer completion and a capture. No automatic retry, foreign-menu close,
// teleport, tracking/progress changes, save writes or safety pause/lock release.
@addField(CR4Game)
private var travelerTestMapActive : bool;
@addField(CR4Game)
private var travelerTestMapAccepted : bool;
@addField(CR4Game)
private var travelerTestMapClosing : bool;
@addField(CR4Game)
private var travelerTestMapClaimed : bool;
@addField(CR4Game)
private var travelerTestMapToken : int;
@addField(CR4Game)
private var travelerTestMapLastRequest : int;
@addField(CR4Game)
private var travelerTestMapWorld : CWorld;
@addField(CR4Game)
private var travelerTestMapLockHandle : int;
@addField(CR4Game)
private var travelerTestMapGui : CR4GuiManager;
@addField(CR4Game)
private var travelerTestMapRoot : CR4CommonMenu;
@addField(CR4Game)
private var travelerTestMapObject : CR4MapMenu;

@addMethod(CR4MapMenu)
function TravelerTestMapConfigured() : bool
{
    return m_configUICalled && m_menuState == 'GlobalMap';
}

@addMethod(CR4Game)
function TravelerTestMapSafety() : string
{
    var error : int;
    var world : CWorld;
    error = TravelerTestSafetyError();
    if (error != 0) return "unsafe_session";
    world = GetWorld();
    if (!world || !travelerTestLockOwned || travelerTestLockHandle < 0 || !AreSavesLocked()) return "owned_lock_unavailable";
    if (!travelerTestPauseOwned || !IsPausedForReason("TheTravelerVerificationSession")) return "owned_pause_unavailable";
    if (travelerTestLockWorld != world || travelerTestPauseWorld != world) return "session_world_changed";
    if (IsDialogOrCutscenePlaying()) return "dialog_or_cutscene";
    return "";
}

@addMethod(CR4Game)
function TravelerTestMapReserve(request_token : int) : string
{
    if (request_token <= 0) return "invalid_request";
    if (request_token <= travelerTestMapLastRequest) return "stale_request";
    travelerTestMapLastRequest = request_token;
    return "";
}

@addMethod(CR4Game)
function TravelerTestMapReport(operation : string, request_token : int, map_token : int, phase : string, reason : string, accepted : bool, configured : bool) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_TEST_MAP|schema=1|source_token=native-map-lifecycle-v1|operation=" + operation + "|request_token=" + request_token + "|map_token=" + map_token + "|phase=" + phase + "|reason=" + reason + "|request_accepted=" + accepted + "|configured=" + configured + "|ready=false|render_verified=false|keyboard_verified=false");
}

// GetPopupList is a names API, not a modal/visibility predicate. Stock
// IsModalPopupShown checks MessagePopup/TutorialPopup; OverlayPopup hosts
// persistent notifications/cursor/save-load indicators. Never close popups.
@addMethod(CR4Game)
function TravelerTestMapPopupReason(gui : CR4GuiManager, request_token : int, scan : string) : string
{
    var names : array<name>;
    var finalNames : array<name>;
    var popupRef : CR4Popup;
    var overlayRef : CR4OverlayPopup;
    var popupFlash : CScriptedFlashSprite;
    var index : int;
    var category : string;
    var reason : string;
    var hasPopup : bool;
    var hasFlash : bool;
    var visible : bool;
    var alpha : float;
    var blocking : bool;
    if (!gui) return "popup_state_unavailable";
    if (gui.IsModalPopupShown())
    {
        LogChannel('TheTravelerProbe', "TRAVELER_TEST_MAP_POPUP|request_token=" + request_token + "|scan=" + scan + "|category=stock_modal|blocking=true|reason=popup_present|ready=false|render_verified=false|keyboard_verified=false");
        return "popup_present";
    }
    gui.GetPopupList(names);
    if (names.Size() > 32) return "popup_list_bound";
    for (index = 0; index < names.Size(); index += 1)
    {
        category = "other";
        if (names[index] == 'OverlayPopup') category = "overlay";
        if (names[index] == 'MessagePopup') category = "message";
        if (names[index] == 'TutorialPopup') category = "tutorial";
        hasPopup = false;
        hasFlash = false;
        visible = false;
        alpha = -1.0f;
        blocking = true;
        reason = "popup_state_unavailable";
        popupRef = gui.GetPopup(names[index]);
        if (popupRef)
        {
            hasPopup = true;
            if (popupRef.GetPopupName() != names[index]) reason = "popup_state_changed";
            else
            {
                popupFlash = popupRef.GetPopupFlash();
                if (popupFlash)
                {
                    hasFlash = true;
                    visible = popupFlash.GetVisible();
                    alpha = popupFlash.GetAlpha();
                    // Diagnostic only: hidden/transparent popups may retain
                    // input. Do not guess ratio versus percent alpha units.
                    if (alpha != alpha || alpha < 0.0f || alpha > 100.0f) reason = "popup_state_invalid";
                    else
                    {
                        overlayRef = (CR4OverlayPopup)popupRef;
                        if (category == "overlay" && !overlayRef) reason = "popup_state_unavailable";
                        else if (category == "overlay")
                        {
                            blocking = false;
                            reason = "";
                        }
                        else reason = "popup_present";
                    }
                }
            }
        }
        LogChannel('TheTravelerProbe', "TRAVELER_TEST_MAP_POPUP|request_token=" + request_token + "|scan=" + scan + "|index=" + index + "|category=" + category + "|instance=" + hasPopup + "|flash=" + hasFlash + "|visible=" + visible + "|alpha=" + alpha + "|blocking=" + blocking + "|reason=" + reason + "|ready=false|render_verified=false|keyboard_verified=false");
        if (blocking) return reason;
    }
    // Capture changed membership after visibility/diagnostic reads, before
    // the caller's final pure context fence. Work is capped at32 entries.
    if (gui.IsModalPopupShown()) return "popup_present";
    gui.GetPopupList(finalNames);
    if (finalNames.Size() > 32) return "popup_list_bound";
    if (finalNames.Size() != names.Size()) return "popup_state_changed";
    for (index = 0; index < names.Size(); index += 1)
        if (finalNames[index] != names[index]) return "popup_state_changed";
    return "";
}

@addMethod(CR4Game)
function TravelerTestMapOpen(request_token : int) : void
{
    var gui : CR4GuiManager;
    var world : CWorld;
    var reason : string;
    var lock : int;
    reason = TravelerTestMapReserve(request_token);
    if (reason == "" && travelerTestMapActive) reason = "transition_pending";
    if (reason == "") reason = TravelerTestMapSafety();
    if (reason == "" && !thePlayer.IsActionAllowed(EIAB_OpenMap)) reason = "map_action_disallowed";
    world = GetWorld();
    lock = travelerTestLockHandle;
    gui = GetGuiManager();
    if (reason == "" && !gui) reason = "gui_unavailable";
    if (reason == "")
    {
        reason = TravelerTestMapPopupReason(gui, request_token, "open_initial");
        if (reason == "" && (gui.IsAnyMenu() || gui.GetRootMenu())) reason = "existing_menu";
    }
    if (reason == "") reason = TravelerTestMapSafety();
    if (reason == "" && (travelerTestMapLastRequest != request_token || travelerTestMapActive || GetWorld() != world || GetGuiManager() != gui || travelerTestLockHandle != lock)) reason = "context_changed";
    if (reason == "" && (gui.IsAnyMenu() || gui.GetRootMenu())) reason = "existing_menu";
    if (reason == "")
    {
        reason = TravelerTestMapPopupReason(gui, request_token, "open_final");
    }
    if (reason == "" && (travelerTestMapLastRequest != request_token || travelerTestMapActive || !travelerTestLockOwned || !travelerTestPauseOwned || travelerTestLockHandle != lock || travelerTestLockWorld != world || travelerTestPauseWorld != world)) reason = "context_changed";
    if (reason != "")
    {
        TravelerTestMapReport("open", request_token, request_token, "rejected", reason, false, false);
        return;
    }
    // Latch ownership before a potentially reentrant/asynchronous native call.
    travelerTestMapActive = true;
    travelerTestMapAccepted = false;
    travelerTestMapClosing = false;
    travelerTestMapClaimed = false;
    travelerTestMapToken = request_token;
    travelerTestMapWorld = world;
    travelerTestMapLockHandle = lock;
    travelerTestMapGui = gui;
    travelerTestMapRoot = NULL;
    travelerTestMapObject = NULL;
    TravelerTestMapReport("open", request_token, request_token, "requesting", "", false, false);
    RequestMenuWithBackground('MapMenu', 'CommonMenu');
    if (!travelerTestMapActive || travelerTestMapToken != request_token || travelerTestMapLastRequest != request_token || travelerTestMapWorld != world || travelerTestMapGui != gui || GetWorld() != world || GetGuiManager() != gui || travelerTestLockHandle != lock || TravelerTestMapSafety() != "")
    {
        TravelerTestMapReport("open", request_token, request_token, "unknown", "context_changed_during_request", false, false);
        return;
    }
    travelerTestMapAccepted = true;
    TravelerTestMapReport("open", request_token, request_token, "requested", "", true, false);
}

@addMethod(CR4Game)
function TravelerTestMapStatus(map_token : int, request_token : int) : void
{
    var root : CR4CommonMenu;
    var mapMenu : CR4MapMenu;
    var gui : CR4GuiManager;
    var reason, phase : string;
    var configured : bool;
    reason = TravelerTestMapReserve(request_token);
    if (reason == "" && (!travelerTestMapActive || map_token <= 0 || map_token != travelerTestMapToken)) reason = "foreign_transition";
    if (reason == "") reason = TravelerTestMapSafety();
    gui = GetGuiManager();
    if (reason == "" && (GetWorld() != travelerTestMapWorld || gui != travelerTestMapGui || travelerTestLockHandle != travelerTestMapLockHandle)) reason = "context_changed";
    if (reason == "")
    {
        root = (CR4CommonMenu)gui.GetRootMenu();
        if (!root)
        {
            if (gui.IsAnyMenu() || gui.GetRootMenu()) reason = "root_mismatch";
            else if (travelerTestMapClosing) phase = "closed";
            else if (travelerTestMapClaimed) reason = "owned_root_disappeared";
            else phase = "pending";
        }
        else
        {
            if (root.GetMenuName() != 'CommonMenu') reason = "root_mismatch";
            else if (travelerTestMapClaimed && root != travelerTestMapRoot) reason = "root_replaced";
            else
            {
                mapMenu = (CR4MapMenu)root.GetSubMenu();
                if (!mapMenu)
                {
                    if (root.GetSubMenu()) reason = "child_mismatch";
                    else if (travelerTestMapClosing) phase = "closing";
                    else if (travelerTestMapClaimed) reason = "owned_map_disappeared";
                    else phase = "pending";
                }
                else if (mapMenu.GetMenuName() != 'MapMenu' || mapMenu.GetSubMenu()) reason = "child_mismatch";
                else if (travelerTestMapClaimed && mapMenu != travelerTestMapObject) reason = "map_replaced";
                else
                {
                    configured = mapMenu.TravelerTestMapConfigured();
                    phase = "allocated";
                    if (configured) phase = "configured";
                }
            }
        }
    }
    if (reason == "") reason = TravelerTestMapSafety();
    if (reason == "" && (travelerTestMapLastRequest != request_token || !travelerTestMapActive || travelerTestMapToken != map_token || GetWorld() != travelerTestMapWorld || GetGuiManager() != gui || travelerTestLockHandle != travelerTestMapLockHandle)) reason = "context_changed";
    if (reason == "" && !root && (gui.IsAnyMenu() || gui.GetRootMenu())) reason = "root_replaced";
    if (reason == "" && root && (CR4CommonMenu)gui.GetRootMenu() != root) reason = "root_replaced";
    if (reason == "" && mapMenu && (CR4MapMenu)root.GetSubMenu() != mapMenu) reason = "map_replaced";
    if (reason != "")
    {
        TravelerTestMapReport("status", request_token, map_token, "rejected", reason, false, false);
        return;
    }
    if (phase == "closed")
    {
        travelerTestMapActive = false;
        travelerTestMapAccepted = false;
        travelerTestMapClosing = false;
        travelerTestMapClaimed = false;
        travelerTestMapWorld = NULL;
        travelerTestMapGui = NULL;
        travelerTestMapRoot = NULL;
        travelerTestMapObject = NULL;
    }
    else if (mapMenu)
    {
        travelerTestMapRoot = root;
        travelerTestMapObject = mapMenu;
        travelerTestMapClaimed = true;
    }
    TravelerTestMapReport("status", request_token, map_token, phase, "", travelerTestMapAccepted, configured);
}

@addMethod(CR4Game)
function TravelerTestMapClose(map_token : int, request_token : int) : void
{
    var root : CR4CommonMenu;
    var mapMenu : CR4MapMenu;
    var gui : CR4GuiManager;
    var reason : string;
    reason = TravelerTestMapReserve(request_token);
    if (reason == "" && (!travelerTestMapActive || map_token <= 0 || map_token != travelerTestMapToken)) reason = "foreign_transition";
    if (reason == "" && travelerTestMapClosing) reason = "close_pending";
    if (reason == "") reason = TravelerTestMapSafety();
    gui = GetGuiManager();
    if (reason == "" && (gui != travelerTestMapGui || GetWorld() != travelerTestMapWorld || travelerTestLockHandle != travelerTestMapLockHandle)) reason = "context_changed";
    if (reason == "")
    {
        root = (CR4CommonMenu)gui.GetRootMenu();
        if (!root || !travelerTestMapRoot || root != travelerTestMapRoot || root.GetMenuName() != 'CommonMenu') reason = "owned_root_unavailable";
        else
        {
            mapMenu = (CR4MapMenu)root.GetSubMenu();
            if (!mapMenu || !travelerTestMapObject || mapMenu != travelerTestMapObject || mapMenu.GetMenuName() != 'MapMenu' || mapMenu.GetSubMenu()) reason = "owned_map_unavailable";
            else if (!mapMenu.TravelerTestMapConfigured()) reason = "map_not_configured";
        }
        if (reason == "") reason = TravelerTestMapPopupReason(gui, request_token, "close_initial");
    }
    if (reason == "") reason = TravelerTestMapSafety();
    if (reason == "" && (travelerTestMapLastRequest != request_token || !travelerTestMapActive || travelerTestMapClosing || travelerTestMapToken != map_token || GetGuiManager() != gui || GetWorld() != travelerTestMapWorld || travelerTestLockHandle != travelerTestMapLockHandle)) reason = "context_changed";
    if (reason == "" && ((CR4CommonMenu)gui.GetRootMenu() != root || (CR4MapMenu)root.GetSubMenu() != mapMenu)) reason = "menu_replaced";
    if (reason == "")
    {
        reason = TravelerTestMapPopupReason(gui, request_token, "close_final");
    }
    if (reason == "" && (travelerTestMapLastRequest != request_token || !travelerTestMapActive || travelerTestMapClosing || travelerTestMapToken != map_token || !travelerTestLockOwned || !travelerTestPauseOwned || travelerTestLockHandle != travelerTestMapLockHandle || travelerTestLockWorld != travelerTestMapWorld || travelerTestPauseWorld != travelerTestMapWorld)) reason = "context_changed";
    if (reason != "")
    {
        TravelerTestMapReport("close", request_token, map_token, "rejected", reason, false, false);
        return;
    }
    travelerTestMapClosing = true;
    TravelerTestMapReport("close", request_token, map_token, "requesting", "", false, true);
    // Exact stock common-menu hotkey path; no generic or foreign close call.
    mapMenu.HideMenu();
    TravelerTestMapReport("close", request_token, map_token, "closing", "", true, false);
}

exec function traveler_test_map_open(request_token : int)
{
    if (theGame) theGame.TravelerTestMapOpen(request_token);
    else LogChannel('TheTravelerProbe', "TRAVELER_TEST_MAP|schema=1|source_token=native-map-lifecycle-v1|operation=open|request_token=" + request_token + "|map_token=" + request_token + "|phase=rejected|reason=no_game|request_accepted=false|configured=false|ready=false|render_verified=false|keyboard_verified=false");
}
exec function traveler_test_map_status(map_token : int, request_token : int)
{
    if (theGame) theGame.TravelerTestMapStatus(map_token, request_token);
    else LogChannel('TheTravelerProbe', "TRAVELER_TEST_MAP|schema=1|source_token=native-map-lifecycle-v1|operation=status|request_token=" + request_token + "|map_token=" + map_token + "|phase=rejected|reason=no_game|request_accepted=false|configured=false|ready=false|render_verified=false|keyboard_verified=false");
}
exec function traveler_test_map_close(map_token : int, request_token : int)
{
    if (theGame) theGame.TravelerTestMapClose(map_token, request_token);
    else LogChannel('TheTravelerProbe', "TRAVELER_TEST_MAP|schema=1|source_token=native-map-lifecycle-v1|operation=close|request_token=" + request_token + "|map_token=" + map_token + "|phase=rejected|reason=no_game|request_accepted=false|configured=false|ready=false|render_verified=false|keyboard_verified=false");
}

// PRIVATE prototype. No new registered engine menu/resource; reuse real MapMenu.
// The custom state is a top-bar discriminator ONLY, never a native saved/menu state.
@addField(CR4CommonMenu)
private var travelerPlannerTabSerial : int;
@addField(CR4CommonMenu)
private var travelerPlannerTabActive : bool;

@addMethod(CR4CommonMenu)
function TravelerHasPlannerDestination() : bool
{
    var i : int;
    for (i = 0; i < m_menuData.Size(); i += 1)
        if (m_menuData[i].MenuName == 'MapMenu' && m_menuData[i].MenuState == 'TravelerPlanner' && m_menuData[i].Visible && m_menuData[i].Enabled) return true;
    return false;
}

@wrapMethod(CR4CommonMenu)
function DefineMenuStructure() : void
{
    var i : int;
    var available : bool;
    wrappedMethod();
    available = false;
    for (i = 0; i < m_menuData.Size(); i += 1)
        if (m_menuData[i].MenuName == 'MapMenu' && m_menuData[i].MenuState == 'GlobalMap' && m_menuData[i].Visible && m_menuData[i].Enabled) available = true;
    if (available && !TravelerHasPlannerDestination())
        DefineMenuItem('MapMenu', "the_traveler_planner_planner", '', 'TravelerPlanner', 'MapMenu');
}

@addMethod(CR4CommonMenu)
function TravelerPlannerDestinationSerial() : int
{
    return travelerPlannerTabSerial;
}
@addMethod(CR4CommonMenu)
function TravelerPlannerDestinationActive() : bool
{
    return travelerPlannerTabActive;
}
@addMethod(CR4CommonMenu)
function TravelerPlannerDestinationCurrent(mapMenu : CR4MapMenu, game : CR4Game, serial : int) : bool
{
    var gui : CR4GuiManager;
    var root : CR4CommonMenu;
    var child : CR4MapMenu;
    if (!game || theGame != game || serial <= 0 || serial != travelerPlannerTabSerial) return false;
    gui = game.GetGuiManager();
    if (!gui) return false;
    root = (CR4CommonMenu)gui.GetRootMenu();
    child = (CR4MapMenu)GetSubMenu();
    return root == this && child == mapMenu && game.GetGuiManager() == gui && theGame == game && serial == travelerPlannerTabSerial;
}

@wrapMethod(CR4CommonMenu)
function OnRequestMenu(MenuName : name, MenuState : string)
{
    var serial : int;
    var game : CR4Game;
    var own : bool;
    var accepted : bool;
    var refused : bool;
    var continueIntent : bool;
    var forwardState : string;
    var mapMenu : CR4MapMenu;
    // Refuse before changing intent or publishing a destination. The text
    // scope wrapper may be inside this wrapper in the native annotation chain.
    if (TravelerHasChildTextScope()) return false;
    game = theGame;
    own = MenuName == 'MapMenu' && MenuState == "TravelerPlanner";
    accepted = own && TravelerHasPlannerDestination();
    forwardState = MenuState;
    if (own) forwardState = "GlobalMap";
    refused = (initFromRadialMenu && MenuName != 'MeditationClockMenu') || (m_lastMenuName == 'MeditationClockMenu' && m_had_meditation);
    continueIntent = false;
    // Preserve stock early refusals without changing the existing owned intent.
    if (!refused)
    {
        if (travelerPlannerTabSerial < 2147483647)
        {
            travelerPlannerTabSerial += 1;
            serial = travelerPlannerTabSerial;
            travelerPlannerTabActive = accepted;
            continueIntent = true;
        }
        else travelerPlannerTabActive = false;
    }
    // The native annotation resolver supports one wrappedMethod reference.
    // Choose arguments first, then invoke the original event exactly once.
    wrappedMethod(MenuName, forwardState);
    if (continueIntent && theGame == game && serial == travelerPlannerTabSerial)
    {
        mapMenu = (CR4MapMenu)GetSubMenu();
        if (mapMenu && TravelerPlannerDestinationCurrent(mapMenu, game, serial))
            mapMenu.TravelerPublishPlannerDestination(0);
    }
}

@addField(CR4MapMenu)
private var travelerPlannerTabReadRequest : int;
@addMethod(CR4MapMenu)
event OnPlannerReadDestination(requestId : int) : void
{
    if (requestId > travelerPlannerTabReadRequest && requestId > 0)
    {
        travelerPlannerTabReadRequest = requestId;
        TravelerPublishPlannerDestination(requestId);
    }
}
@addMethod(CR4MapMenu)
function TravelerPublishPlannerDestination(requestId : int) : void
{
    var game : CR4Game;
    var root : CR4CommonMenu;
    var storage : CScriptedFlashValueStorage;
    var envelope : CScriptedFlashObject;
    var serial : int;
    var active : bool;
    game = theGame;
    if (!game || !m_configUICalled) return;
    root = (CR4CommonMenu)GetParentMenu();
    if (!root) return;
    serial = root.TravelerPlannerDestinationSerial();
    active = root.TravelerPlannerDestinationActive();
    if (!root.TravelerPlannerDestinationCurrent(this, game, serial)) return;
    // A newly allocated MapMenu may not exist when stock OnRequestMenu returns.
    // Correct the display tab only after this exact configured child is current.
    if (active)
    {
        root.CallSetSelectedTab('MapMenu', "TravelerPlanner");
        if (!root.TravelerPlannerDestinationCurrent(this, game, serial)) return;
    }
    storage = GetMenuFlashValueStorage();
    if (!storage) return;
    envelope = storage.CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashInt("intentSerial", serial);
    envelope.SetMemberFlashBool("active", active);
    if ((requestId == 0 || requestId == travelerPlannerTabReadRequest) && root.TravelerPlannerDestinationCurrent(this, game, serial)) storage.SetFlashObject("map.planner.destination", envelope);
}

// Back leaves only the virtual destination, retaining stock GlobalMap/camera state.
@addMethod(CR4CommonMenu)
function TravelerReleasePlannerDestination(mapMenu : CR4MapMenu, game : CR4Game, serial : int, requestId : int) : void
{
    if (!travelerPlannerTabActive || !TravelerPlannerDestinationCurrent(mapMenu, game, serial)) return;
    if (travelerPlannerTabSerial < 2147483647) travelerPlannerTabSerial += 1;
    travelerPlannerTabActive = false;
    serial = travelerPlannerTabSerial;
    if (!TravelerPlannerDestinationCurrent(mapMenu, game, serial)) return;
    CallSetSelectedTab('MapMenu', "GlobalMap");
    if (TravelerPlannerDestinationCurrent(mapMenu, game, serial)) mapMenu.TravelerPublishPlannerDestination(requestId);
}
@addMethod(CR4MapMenu)
event OnPlannerReleaseDestination(requestId : int, intentSerial : int) : void
{
    var game : CR4Game;
    var root : CR4CommonMenu;
    if (requestId > 0 && requestId > travelerPlannerTabReadRequest)
    {
        travelerPlannerTabReadRequest = requestId;
        game = theGame;
        root = (CR4CommonMenu)GetParentMenu();
        if (root && game) root.TravelerReleasePlannerDestination(this, game, intentSerial, requestId);
    }
}

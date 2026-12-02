// A temporary native menu lock belongs to one visible text editor. No keybinds
// or input contexts are rewritten. Close and unload release only our lock.
@addField(CR4MenuBase)
private var travelerTextRoot : CR4CommonMenu;
@addField(CR4MenuBase)
private var travelerTextScopeToken : int;
@addField(CR4MenuBase)
private var travelerTextScopeLatest : int;

@addMethod(CR4MenuBase)
public function TravelerOwnsTextScope(root : CR4CommonMenu) : bool
{
    return travelerTextScopeToken > 0 && travelerTextRoot == root;
}

@addMethod(CR4MenuBase)
function TravelerReleaseTextScope() : void
{
    var root : CR4CommonMenu;
    root = travelerTextRoot;
    travelerTextRoot = NULL;
    travelerTextScopeToken = 0;
    if (root) root.SetLockedInMenu(false);
}

@addMethod(CR4MenuBase)
event OnPlannerTextScope(token : int, active : bool) : void
{
    var gui : CR4GuiManager;
    var menu : CR4Menu;
    var root : CR4CommonMenu;
    var storage : CScriptedFlashValueStorage;
    var reply : CScriptedFlashObject;
    var current : bool;
    var i : int;
    if (token <= 0) return false;
    if (!active)
    {
        if (token == travelerTextScopeToken) TravelerReleaseTextScope();
        return true;
    }
    if (token <= travelerTextScopeLatest || travelerTextScopeToken > 0) return false;
    travelerTextScopeLatest = token;
    if (!theGame) return false;
    gui = theGame.GetGuiManager();
    if (!gui) return false;
    menu = gui.GetRootMenu(); root = (CR4CommonMenu)menu;
    for (i = 0; i < 8 && menu; i += 1)
    {
        if (menu == this) break;
        menu = (CR4Menu)menu.GetSubMenu();
    }
    current = i < 8 && menu == this && m_configUICalled;
    if (root && (root.IsLockedInMenu() || root.IsLockedInHub())) current = false;
    if (current)
    {
        travelerTextScopeToken = token;
        if (root) { travelerTextRoot = root; root.SetLockedInMenu(true); }
    }
    storage = GetMenuFlashValueStorage();
    if (!storage) { TravelerReleaseTextScope(); return false; }
    reply = storage.CreateTempFlashObject();
    reply.SetMemberFlashInt("token", token);
    reply.SetMemberFlashBool("active", current);
    storage.SetFlashObject("planner.text.scope", reply);
    LogChannel('TheTravelerProbe', "TRAVELER_TEXT_SCOPE|token=" + token + "|active=" + current);
    return true;
}

@wrapMethod(CR4MenuBase)
function OnClosingMenu() : void
{
    TravelerReleaseTextScope();
    wrappedMethod();
}

// The hub Flash movie can request tabs directly, without OnHotkeyTriggered.
// Block that path only while its current child owns the text-edit scope.
@addMethod(CR4CommonMenu)
function TravelerHasChildTextScope() : bool
{
    var child : CR4MenuBase;
    child = GetLastChild();
    return child && child.TravelerOwnsTextScope(this);
}

@wrapMethod(CR4CommonMenu)
event OnRequestMenu(MenuName : name, MenuState : string)
{
    if (TravelerHasChildTextScope()) return false;
    return wrappedMethod(MenuName, MenuState);
}

@wrapMethod(CR4CommonMenu)
event OnHideChildMenu()
{
    if (TravelerHasChildTextScope()) return false;
    return wrappedMethod();
}

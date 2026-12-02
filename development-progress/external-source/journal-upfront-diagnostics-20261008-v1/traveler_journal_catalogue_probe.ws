// Verification-only explicit read probe. Does not launch/control menus or mutate saves.
// Requires planner_journal_catalogue.ws in the same candidate patch.
// Own bounded menu walk matches the proven stock map_debug/route-probe lookup.
function traveler_journal_catalogue_find_map(gui : CR4GuiManager) : CR4MapMenu
{
    var cursor : CR4Menu;
    var mapMenu : CR4MapMenu;
    var i : int;
    if (gui)
    {
        cursor = gui.GetRootMenu();
        for (i = 0; i < 8; i += 1)
        {
            if (!cursor) break;
            mapMenu = (CR4MapMenu)cursor;
            if (mapMenu) return mapMenu;
            cursor = (CR4Menu)cursor.GetSubMenu();
        }
    }
    return mapMenu;
}

exec function traveler_probe_journal_catalogue(token : int)
{
    var gui : CR4GuiManager;
    var mapMenu : CR4MapMenu;
    if (token <= 0)
    {
        LogChannel('TheTravelerProbe', "TRAVELER_JOURNAL_PROBE|request=" + token + "|result=invalid_token");
        return;
    }
    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "TRAVELER_JOURNAL_PROBE|request=" + token + "|result=no_session");
        return;
    }
    gui = theGame.GetGuiManager();
    mapMenu = traveler_journal_catalogue_find_map(gui);
    if (!gui || !mapMenu)
    {
        LogChannel('TheTravelerProbe', "TRAVELER_JOURNAL_PROBE|request=" + token + "|result=map_unavailable");
        return;
    }
    // Native compiler validates this event invocation; no Flash/UI transport assumed.
    mapMenu.OnPlannerRequestJournalCatalogue(token, "native-probe:" + IntToString(token));
}

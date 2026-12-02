// Product native-map context lookup. No test commands or game-state writes.
function traveler_manual_selection_find_map(gui : CR4GuiManager) : CR4MapMenu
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

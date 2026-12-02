// Isolated native-profile probe. Never included automatically in the live adapter.
// Only explicit write/flush commands mutate settings. Read/context are read-only.
// No lifecycle hooks: cold-restart evidence must come from a separate process.

exec function traveler_probe_profile_write(confirmation : string, epoch : string)
{
    var config : CInGameConfigWrapper;

    if (confirmation != "write-the_traveler-probe" || StrLen(epoch) < 1 || StrLen(epoch) > 128)
    {
        LogChannel('TheTravelerProbe', "PROFILE_WRITE|status=rejected");
        return;
    }
    if (!theGame)
    {
        LogChannel('TheTravelerProbe', "PROFILE_WRITE|status=no_game");
        return;
    }
    config = (CInGameConfigWrapper)theGame.GetInGameConfigWrapper();
    if (!config)
    {
        LogChannel('TheTravelerProbe', "PROFILE_WRITE|status=no_wrapper");
        return;
    }
    config.SetRawConfigValueByStr("the_traveler", "probe_g3_epoch", epoch);
    config.SetRawConfigValueByStr("the_traveler", "probe_g3_unicode", "Zażółć gęślą jaźń · Łódź · 日本語 · العربية");
    config.SetRawConfigValueByStr("the_traveler", "probe_g3_enabled", "true");
    LogChannel('TheTravelerProbe', "PROFILE_WRITE|status=setter_calls_returned|durability=unverified");
}

exec function traveler_probe_profile_read()
{
    var config : CInGameConfigWrapper;

    if (!theGame)
    {
        LogChannel('TheTravelerProbe', "PROFILE_READ|status=no_game");
        return;
    }
    config = (CInGameConfigWrapper)theGame.GetInGameConfigWrapper();
    if (!config)
    {
        LogChannel('TheTravelerProbe', "PROFILE_READ|status=no_wrapper");
        return;
    }
    LogChannel('TheTravelerProbe', "PROFILE_READ|epoch=" + config.GetRawConfigValueByStr("the_traveler", "probe_g3_epoch"));
    LogChannel('TheTravelerProbe', "PROFILE_READ|unicode=" + config.GetRawConfigValueByStr("the_traveler", "probe_g3_unicode"));
    LogChannel('TheTravelerProbe', "PROFILE_READ|enabled=" + config.GetRawConfigValueByStr("the_traveler", "probe_g3_enabled"));
}

exec function traveler_probe_profile_flush(confirmation : string)
{
    if (confirmation != "flush-the_traveler-probe")
    {
        LogChannel('TheTravelerProbe', "PROFILE_FLUSH|status=rejected");
        return;
    }
    if (!theGame)
    {
        LogChannel('TheTravelerProbe', "PROFILE_FLUSH|status=no_game");
        return;
    }
    // Native flush may persist other already-pending settings too. No setter here.
    theGame.SaveUserSettings();
    LogChannel('TheTravelerProbe', "PROFILE_FLUSH|status=call_returned|durability=unverified");
}

exec function traveler_probe_profile_context()
{
    var config : CInGameConfigWrapper;
    var mainMenu : CR4CommonMainMenuBase;
    var gui : CR4GuiManager;
    var index : int;
    var mainMenuPresent, playerPresent : bool;

    if (!theGame)
    {
        LogChannel('TheTravelerProbe', "PROFILE_CONTEXT|status=no_game");
        return;
    }
    config = (CInGameConfigWrapper)theGame.GetInGameConfigWrapper();
    if (!config)
    {
        LogChannel('TheTravelerProbe', "PROFILE_CONTEXT|status=no_wrapper");
        return;
    }
    gui = theGame.GetGuiManager();
    if (gui)
    {
        mainMenu = (CR4CommonMainMenuBase)gui.GetRootMenu();
    }
    mainMenuPresent = false;
    playerPresent = false;
    if (mainMenu)
    {
        mainMenuPresent = true;
    }
    if (thePlayer)
    {
        playerPresent = true;
    }
    LogChannel('TheTravelerProbe', "PROFILE_CONTEXT|main_menu_root=" + mainMenuPresent + "|player_present=" + playerPresent);
    index = config.GetGroupIdx("the_traveler");
    LogChannel('TheTravelerProbe', "PROFILE_CONTEXT|group_index=" + index + "|group_count=" + config.GetGroupsNum());
    if (index >= 0 && index < config.GetGroupsNum())
    {
        LogChannel('TheTravelerProbe', "PROFILE_CONTEXT|group_visible=" + config.IsGroupVisible('the_traveler') + "|custom_display_name=" + config.DoGroupHasTag('the_traveler', 'customDisplayName') + "|vars=" + config.GetVarsNumByGroupName('the_traveler'));
    }
}

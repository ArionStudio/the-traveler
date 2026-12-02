// Verification clone only. Explicit read-only policy projection into an already
// bound, open Planner. Requires the existing owned healthy pause/save-lock harness.
// Request invocation is a submission receipt, not projection or route proof.
exec function traveler_probe_route_policy(token : int, selectionOnly : bool)
{
    var game : CR4Game;
    var gui : CR4GuiManager;
    var mapMenu : CR4MapMenu;
    var flash : CScriptedFlashSprite;
    var request : CScriptedFlashFunction;
    var owner, reason : string;
    var generation : int;
    if (token <= 0) { LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=invalid_token|navigation=false"); return; }
    if (!theGame || !thePlayer) { LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=no_session|navigation=false"); return; }
    game = theGame;
    reason = game.TravelerTestMapSafety();
    if (reason != "") { LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=unsafe_session|navigation=false"); return; }
    gui = game.GetGuiManager();
    mapMenu = traveler_manual_selection_find_map(gui);
    if (!gui || !mapMenu) { LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=map_unavailable|navigation=false"); return; }
    owner = mapMenu.TravelerManualSelectionGetOwner();
    generation = mapMenu.TravelerManualSelectionGetGeneration();
    if (!mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) { LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=browser_not_bound|navigation=false"); return; }
    flash = mapMenu.GetMenuFlash();
    if (!flash) { LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=flash_unavailable|navigation=false"); return; }
    request = flash.GetMemberFlashFunction("RequestTravelerRouteCandidatePolicy");
    if (!request) { LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=driver_unavailable|navigation=false"); return; }
    reason = game.TravelerTestMapSafety();
    if (theGame != game || game.GetGuiManager() != gui || reason != "" || !mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) { LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=context_changed|navigation=false"); return; }
    request.InvokeSelfTwoArgs(FlashArgInt(token), FlashArgBool(selectionOnly));
    LogChannel('TheTravelerProbe', "TRAVELER_ROUTE_POLICY_PROBE|request=" + token + "|result=request_submitted|selection_only=" + selectionOnly + "|navigation=false");
}

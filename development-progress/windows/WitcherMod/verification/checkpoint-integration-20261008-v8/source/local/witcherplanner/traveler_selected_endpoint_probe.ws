// Verification clone only. Explicit read-only selected-row native endpoint read into an already
// bound, open Planner. Requires the existing owned healthy pause/save-lock harness.
// Request invocation is a submission receipt, not accepted endpoint or route proof.
exec function traveler_probe_selected_endpoint(token : int)
{
    var game : CR4Game;
    var gui : CR4GuiManager;
    var mapMenu : CR4MapMenu;
    var flash : CScriptedFlashSprite;
    var request : CScriptedFlashFunction;
    var owner, reason : string;
    var generation : int;
    if (token <= 0) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=invalid_token|navigation=false"); return; }
    if (!theGame || !thePlayer) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=no_session|navigation=false"); return; }
    game = theGame;
    reason = game.TravelerTestMapSafety();
    if (reason != "") { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=unsafe_session|navigation=false"); return; }
    gui = game.GetGuiManager();
    mapMenu = traveler_manual_selection_find_map(gui);
    if (!gui || !mapMenu) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=map_unavailable|navigation=false"); return; }
    owner = mapMenu.TravelerManualSelectionGetOwner();
    generation = mapMenu.TravelerManualSelectionGetGeneration();
    if (!mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=browser_not_bound|navigation=false"); return; }
    flash = mapMenu.GetMenuFlash();
    if (!flash) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=flash_unavailable|navigation=false"); return; }
    request = flash.GetMemberFlashFunction("RequestTravelerObjectiveEndpoints");
    if (!request) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=driver_unavailable|navigation=false"); return; }
    reason = game.TravelerTestMapSafety();
    if (theGame != game || game.GetGuiManager() != gui || reason != "" || !mapMenu.TravelerManualSelectionBrowserCurrent(owner, generation)) { LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=context_changed|navigation=false"); return; }
    request.InvokeSelfOneArg(FlashArgInt(token));
    LogChannel('TheTravelerProbe', "TRAVELER_ENDPOINT_UI_PROBE|request=" + token + "|result=request_submitted|navigation=false");
}

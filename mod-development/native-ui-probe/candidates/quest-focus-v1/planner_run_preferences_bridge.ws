// Explicit per-run draft read/apply. No save, shared setting, journal or movement
// mutation. Apply changes only owned checkpoint preference fields and revision.
struct TravelerPlannerPreferencesParse
{
    var valid : bool;
    var preferences : TravelerPlannerRunPreferences;
}
function traveler_planner_preferences_parse(payload : string) : TravelerPlannerPreferencesParse
{
    var result : TravelerPlannerPreferencesParse;
    var values : array<int>;
    var i, digit, value, digits : int;
    var character : string;
    if (StrLen(payload) < 21 || StrLen(payload) > 96) return result;
    for (i = 0; i <= StrLen(payload); i += 1)
    {
        character = "|";
        if (i < StrLen(payload)) character = StrMid(payload, i, 1);
        if (character == "|")
        {
            if (digits == 0 || values.Size() >= 12) return result;
            values.PushBack(value);
            value = 0;
            digits = 0;
        }
        else
        {
            digit = StrFindFirst("0123456789", character);
            if (digit < 0 || digits >= 7 || (digits > 0 && value == 0)) return result;
            value = value * 10 + digit;
            digits += 1;
            if (value > 1000000) return result;
        }
    }
    if (values.Size() == 11) values.PushBack(0); // Legacy preference payloads keep the accepted nearby default.
    if (values.Size() != 12 || values[11] > 1) return result;
    if (values[0] > 1 || values[5] > 1 || values[6] > 1 || values[7] > 1 || values[8] > 1 || values[10] > 1) return result;
    result.preferences.respectLevels = values[0] == 1;
    result.preferences.levelMargin = values[1];
    result.preferences.fastTravelMode = values[2];
    result.preferences.fastTravelThresholdMetres = values[3];
    result.preferences.ordinaryTravelMode = values[4];
    result.preferences.allowBoatShortcuts = values[5] == 1;
    result.preferences.preserveDestination = values[6] == 1;
    result.preferences.allowMeditation = values[7] == 1;
    result.preferences.includeRevealedLocations = values[8] == 1;
    result.preferences.informationScope = values[9];
    result.preferences.manualOrdering = values[10] == 1;
    result.preferences.questFocusMode = values[11];
    result.valid = traveler_planner_run_preferences_valid(result.preferences);
    return result;
}
@addField(CR4MapMenu)
private var travelerRunPreferencesLastRequest : int;
@addField(CR4MapMenu)
private var travelerRunPreferencesReadRequest : int;
@addField(CR4MapMenu)
private var travelerRunPreferencesReadLoad : int;
@addField(CR4MapMenu)
private var travelerRunPreferencesReadRevision : int;
@addField(CR4MapMenu)
private var travelerRunPreferencesReadOwner : string;
@addField(CR4MapMenu)
private var travelerRunPreferencesReadGeneration : int;
@addField(CR4MapMenu)
private var travelerRunPreferencesReadReady : bool;
@addField(CR4MapMenu)
private var travelerRunPreferencesActive : bool;
@addField(CR4MapMenu)
private var travelerRunPreferencesOwner : string;
@addField(CR4MapMenu)
private var travelerRunPreferencesGeneration : int;

@addMethod(CR4MapMenu)
function TravelerRunPreferencesIntentCurrent(requestId : int) : bool
{
    return requestId > 0 && travelerRunPreferencesActive && travelerRunPreferencesLastRequest == requestId &&
        travelerJournalBrowserActive && travelerRunPreferencesOwner == travelerJournalBrowserOwner &&
        travelerRunPreferencesGeneration > 0 && travelerRunPreferencesGeneration == travelerJournalBrowserGeneration;
}
@addMethod(CR4MapMenu)
function TravelerRunPreferencesNativeCurrent(requestId : int, game : CR4Game) : bool
{
    var gui : CR4GuiManager;
    var journal : CWitcherJournalManager;
    var world : CWorld;
    var menu : CR4Menu;
    var i : int;
    if (!TravelerRunPreferencesIntentCurrent(requestId) || !game || theGame != game || !thePlayer) return false;
    gui = game.GetGuiManager();
    journal = game.GetJournalManager();
    world = game.GetWorld();
    if (!gui || !journal || !world || gui != travelerJournalBrowserGUI || journal != travelerJournalBrowserJournal || world != travelerJournalBrowserWorld) return false;
    menu = gui.GetRootMenu();
    for (i = 0; i < 8 && menu; i += 1)
    {
        if (menu == this) break;
        menu = (CR4Menu)menu.GetSubMenu();
    }
    if (game.GetGuiManager() != gui || game.GetJournalManager() != journal || game.GetWorld() != world) return false;
    return i < 8 && menu == this && theGame == game && TravelerRunPreferencesIntentCurrent(requestId) && m_menuState == 'GlobalMap' && m_configUICalled;
}
@addMethod(CR4MapMenu)
function TravelerRunPreferencesReserve(requestId : int, owner : string, generation : int) : bool
{
    if (requestId <= 0 || requestId <= travelerRunPreferencesLastRequest || !travelerJournalBrowserActive || owner != travelerJournalBrowserOwner || generation <= 0 || generation != travelerJournalBrowserGeneration) return false;
    travelerRunPreferencesLastRequest = requestId;
    travelerRunPreferencesOwner = owner;
    travelerRunPreferencesGeneration = generation;
    travelerRunPreferencesActive = true;
    return TravelerRunPreferencesNativeCurrent(requestId, theGame);
}
@addMethod(CR4MapMenu)
event OnPlannerCancelRunPreferences(requestId : int, owner : string, generation : int) : void
{
    if (requestId == travelerRunPreferencesLastRequest && owner == travelerRunPreferencesOwner && generation == travelerRunPreferencesGeneration)
    {
        travelerRunPreferencesActive = false;
        travelerRunPreferencesReadReady = false;
    }
}
@addMethod(CR4MapMenu)
function TravelerRunPreferencesPublish(requestId : int, kind : string, reason : string, applied : bool, checkpoint : TravelerPlannerCheckpointState, game : CR4Game) : void
{
    var storage : CScriptedFlashValueStorage;
    var envelope : CScriptedFlashObject;
    if (!TravelerRunPreferencesNativeCurrent(requestId, game)) return;
    storage = GetMenuFlashValueStorage();
    if (!storage) return;
    envelope = storage.CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("kind", kind);
    envelope.SetMemberFlashString("owner", travelerRunPreferencesOwner);
    envelope.SetMemberFlashInt("bindingGeneration", travelerRunPreferencesGeneration);
    envelope.SetMemberFlashBool("success", reason == "" && checkpoint.success);
    envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashBool("applied", applied);
    envelope.SetMemberFlashInt("checkpointLoadSerial", checkpoint.loadSerial);
    envelope.SetMemberFlashInt("checkpointRevision", checkpoint.revision);
    if (reason == "" && checkpoint.success)
    {
        envelope.SetMemberFlashBool("respectLevels", checkpoint.preferences.respectLevels);
        envelope.SetMemberFlashInt("levelMargin", checkpoint.preferences.levelMargin);
        envelope.SetMemberFlashInt("fastTravelMode", checkpoint.preferences.fastTravelMode);
        envelope.SetMemberFlashInt("fastTravelThresholdMetres", checkpoint.preferences.fastTravelThresholdMetres);
        envelope.SetMemberFlashInt("ordinaryTravelMode", checkpoint.preferences.ordinaryTravelMode);
        envelope.SetMemberFlashBool("allowBoatShortcuts", checkpoint.preferences.allowBoatShortcuts);
        envelope.SetMemberFlashBool("preserveDestination", checkpoint.preferences.preserveDestination);
        envelope.SetMemberFlashBool("allowMeditation", checkpoint.preferences.allowMeditation);
        envelope.SetMemberFlashBool("includeRevealedLocations", checkpoint.preferences.includeRevealedLocations);
        envelope.SetMemberFlashInt("informationScope", checkpoint.preferences.informationScope);
        envelope.SetMemberFlashBool("manualOrdering", checkpoint.preferences.manualOrdering);
        envelope.SetMemberFlashInt("questFocusMode", checkpoint.preferences.questFocusMode);
    }
    if (!TravelerRunPreferencesNativeCurrent(requestId, game) || !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) return;
    // Complete the in-flight latch before synchronous publication. A new request
    // started by the receiver must never be overwritten by this continuation.
    travelerRunPreferencesActive = false;
    LogChannel('TheTravelerProbe', "TRAVELER_RUN_PREFERENCES|stage=published|request=" + requestId + "|kind=" + kind + "|reason=" + reason + "|applied=" + applied + "|revision=" + checkpoint.revision + "|disk_durability=unverified");
    storage.SetFlashObject("map.planner.run.preferences", envelope);
}
@addMethod(CR4MapMenu)
event OnPlannerReadRunPreferences(requestId : int, owner : string, generation : int) : void
{
    var game : CR4Game;
    var checkpoint : TravelerPlannerCheckpointState;
    if (!TravelerRunPreferencesReserve(requestId, owner, generation)) return false;
    travelerRunPreferencesReadReady = false;
    game = theGame;
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (!TravelerRunPreferencesNativeCurrent(requestId, game) || !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) return false;
    if (checkpoint.success)
    {
        travelerRunPreferencesReadRequest = requestId;
        travelerRunPreferencesReadOwner = owner;
        travelerRunPreferencesReadGeneration = generation;
        travelerRunPreferencesReadLoad = checkpoint.loadSerial;
        travelerRunPreferencesReadRevision = checkpoint.revision;
        travelerRunPreferencesReadReady = true;
    }
    TravelerRunPreferencesPublish(requestId, "read", checkpoint.reason, false, checkpoint, game);
}
// Map-scoped counterpart of the core preference setter. The map intent fence
// follows every native read before the pure checkpoint commit; all other saved
// fields (membership, order, run and branch association) remain unchanged.
@addMethod(CR4Game)
function TravelerPlannerCheckpointApplyPreferencesFromMap(value : TravelerPlannerRunPreferences, loadSerial : int, revision : int, token : int, menu : CR4MapMenu) : string
{
    var reason : string;
    var currentNewGamePlus : bool;
    if (token <= 0 || !TravelerPlannerCheckpointCurrent(loadSerial, revision)) return "stale_checkpoint";
    reason = TravelerPlannerCheckpointValidate();
    if (reason == "uninitialized") reason = "";
    if (reason != "") return reason;
    if (travelerPlannerCheckpointModeBoundary) return "mode_boundary_requires_new_list";
    if (!traveler_planner_run_preferences_valid(value)) return "invalid_preferences";
    if (travelerPlannerCheckpointRevision >= 2147483647) return "revision_exhausted";
    currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
    if (!menu || !menu.TravelerRunPreferencesNativeCurrent(token, this) || !TravelerPlannerCheckpointCurrent(loadSerial, revision)) return "context_changed";
    // No native call between final context/CAS checks and these assignments.
    travelerPlannerCheckpointPreferences = value;
    travelerPlannerCheckpointSchema = 1;
    travelerPlannerCheckpointNewGamePlus = currentNewGamePlus;
    travelerPlannerCheckpointRevision += 1;
    return "";
}
@addMethod(CR4MapMenu)
event OnPlannerApplyRunPreferences(requestId : int, owner : string, generation : int, readRequestId : int, expectedLoad : int, expectedRevision : int, payload : string) : void
{
    var game : CR4Game;
    var parsed : TravelerPlannerPreferencesParse;
    var checkpoint : TravelerPlannerCheckpointState;
    var reason : string;
    var applied : bool;
    if (!TravelerRunPreferencesReserve(requestId, owner, generation)) return false;
    game = theGame;
    if (!travelerRunPreferencesReadReady || owner != travelerRunPreferencesReadOwner || generation != travelerRunPreferencesReadGeneration || readRequestId != travelerRunPreferencesReadRequest || expectedLoad != travelerRunPreferencesReadLoad || expectedRevision != travelerRunPreferencesReadRevision) reason = "read_snapshot_mismatch";
    // Consume the draft's native authority before parsing or native getters.
    travelerRunPreferencesReadReady = false;
    parsed = traveler_planner_preferences_parse(payload);
    if (reason == "" && !parsed.valid) reason = "invalid_preferences";
    if (reason == "" && !TravelerRunPreferencesNativeCurrent(requestId, game)) return false;
    if (reason == "") reason = game.TravelerPlannerCheckpointApplyPreferencesFromMap(parsed.preferences, expectedLoad, expectedRevision, requestId, this);
    applied = reason == "";
    if (!TravelerRunPreferencesNativeCurrent(requestId, game)) return false;
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (reason == "" && !checkpoint.success) reason = "readback_unavailable";
    TravelerRunPreferencesPublish(requestId, "apply", reason, applied, checkpoint, game);
}

// Planner management on the native main/pause menu. No player/world required.
// Only explicit shared-preference Apply writes; browsing never loads a save.
@addField(CR4IngameMenu)
private var travelerManagementRequest : int;
@addField(CR4IngameMenu)
private var travelerManagementReadRequest : int;
@addField(CR4IngameMenu)
private var travelerManagementActive : bool;
@addField(CR4IngameMenu)
private var travelerManagementStored : array<string>;

function TravelerManagementKey(index : int) : string
{
    // Remembered mode and onboarding completion are lifecycle fields, not rows.
    if (index < 0 || index >= 11) return "";
    if (index >= 8) index += 1;
    return TravelerSharedPreferenceKeyAt(index);
}

@addMethod(CR4IngameMenu)
function TravelerManagementCurrent(game : CR4Game, config : CInGameConfigWrapper, requestId : int) : bool
{
    var gui : CR4GuiManager;
    var menu : CR4Menu;
    var depth : int;
    var ownerCurrent : bool;
    if (!travelerManagementActive || requestId != travelerManagementRequest || !TravelerSharedPreferenceOwnerCurrent(game, config)) return false;
    gui = game.GetGuiManager();
    if (!gui) return false;
    menu = gui.GetRootMenu();
    for (depth = 0; depth < 8 && menu; depth += 1)
    {
        if (menu == this) break;
        menu = (CR4Menu)menu.GetSubMenu();
    }
    ownerCurrent = game.GetGuiManager() == gui && TravelerSharedPreferenceOwnerCurrent(game, config);
    return ownerCurrent && menu == this && depth < 8 && theGame == game && travelerManagementActive && requestId == travelerManagementRequest;
}

@addMethod(CR4IngameMenu)
event OnPlannerManagementCancel(requestId : int)
{
    if (requestId == travelerManagementRequest)
    {
        travelerManagementActive = false;
        travelerManagementReadRequest = 0;
        travelerManagementStored.Clear();
    }
}

@addMethod(CR4IngameMenu)
event OnPlannerManagementRead(requestId : int)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var preference : TravelerSharedPreferenceRead;
    var envelope, row : CScriptedFlashObject;
    var rows : CScriptedFlashArray;
    var stored : array<string>;
    var key : string;
    var i : int;
    if (requestId <= 0 || requestId <= travelerManagementRequest) return false;
    travelerManagementRequest = requestId;
    travelerManagementReadRequest = 0;
    travelerManagementStored.Clear();
    travelerManagementActive = true;
    game = theGame;
    if (!game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerManagementCurrent(game, config, requestId) || !m_flashValueStorage) return false;
    envelope = m_flashValueStorage.CreateTempFlashObject();
    rows = m_flashValueStorage.CreateTempFlashArray();
    for (i = 0; i < 11; i += 1)
    {
        key = TravelerManagementKey(i);
        preference = TravelerReadSharedPreference(key);
        if (!TravelerManagementCurrent(game, config, requestId) || !preference.available) return false;
        stored.PushBack(preference.storedValue);
        row = m_flashValueStorage.CreateTempFlashObject();
        row.SetMemberFlashString("key", key);
        row.SetMemberFlashString("value", preference.value);
        row.SetMemberFlashString("stored", preference.storedValue);
        row.SetMemberFlashString("reason", preference.reason);
        row.SetMemberFlashBool("storedValueValid", preference.storedValueValid);
        rows.PushBackFlashObject(row);
    }
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("kind", "shared_preferences");
    envelope.SetMemberFlashBool("success", true);
    envelope.SetMemberFlashBool("archiveAvailable", false);
    envelope.SetMemberFlashString("archiveReason", "independent_registry_unavailable");
    envelope.SetMemberFlashArray("rows", rows);
    if (!TravelerManagementCurrent(game, config, requestId)) return false;
    travelerManagementStored = stored;
    travelerManagementReadRequest = requestId;
    m_flashValueStorage.SetFlashObject("planner.management", envelope);
}

@addMethod(CR4IngameMenu)
function TravelerManagementWrite(game : CR4Game, config : CInGameConfigWrapper, requestId : int, key : string, value : string, expected : string) : string
{
    var actual : string;
    if (!TravelerManagementCurrent(game, config, requestId)) return "context_changed";
    actual = config.GetRawConfigValueByStr("the_traveler_shared", key);
    if (!TravelerManagementCurrent(game, config, requestId)) return "context_changed";
    if (actual != expected) return "stale_preference";
    if (actual == value) return "unchanged";
    config.SetRawConfigValueByStr("the_traveler_shared", key, value);
    if (!TravelerManagementCurrent(game, config, requestId)) return "write_context_changed_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_shared", key);
    if (!TravelerManagementCurrent(game, config, requestId)) return "write_context_changed_uncertain";
    if (actual != value) return "write_readback_failed";
    game.SaveUserSettings();
    if (!TravelerManagementCurrent(game, config, requestId)) return "flush_context_changed_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_shared", key);
    if (!TravelerManagementCurrent(game, config, requestId)) return "flush_context_changed_uncertain";
    if (actual != value) return "flush_readback_failed";
    return "applied_durability_unverified";
}

@addMethod(CR4IngameMenu)
event OnPlannerManagementApply(requestId : int, readRequestId : int, key : string, value : string)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var envelope : CScriptedFlashObject;
    var expected, result : string;
    var i, found : int;
    if (requestId <= travelerManagementRequest || !travelerManagementActive || readRequestId <= 0 || readRequestId != travelerManagementReadRequest || travelerManagementStored.Size() != 11) return false;
    // A lifecycle mode change also needs its remembered-mode pair; separate API.
    if (key == "world_route_mode") return false;
    if (!TravelerSharedPreferenceValueValid(key, value)) return false;
    found = -1;
    for (i = 0; i < 11; i += 1) if (TravelerManagementKey(i) == key) found = i;
    if (found < 0) return false;
    expected = travelerManagementStored[found];
    travelerManagementRequest = requestId;
    travelerManagementReadRequest = 0;
    travelerManagementStored.Clear();
    game = theGame;
    if (!game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerManagementCurrent(game, config, requestId)) return false;
    result = TravelerManagementWrite(game, config, requestId, key, value, expected);
    if (!TravelerManagementCurrent(game, config, requestId) || !m_flashValueStorage) return false;
    envelope = m_flashValueStorage.CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashInt("readRequestId", readRequestId);
    envelope.SetMemberFlashString("kind", "apply_shared_preference");
    envelope.SetMemberFlashString("key", key);
    envelope.SetMemberFlashString("reason", result);
    envelope.SetMemberFlashBool("success", result == "unchanged" || result == "applied_durability_unverified");
    envelope.SetMemberFlashBool("durabilityVerified", false);
    if (!TravelerManagementCurrent(game, config, requestId)) return false;
    m_flashValueStorage.SetFlashObject("planner.management", envelope);
}

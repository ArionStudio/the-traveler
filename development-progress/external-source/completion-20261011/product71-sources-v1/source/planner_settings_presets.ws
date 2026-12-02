// Explicit preference snapshots. No run inference, save association, history,
// itinerary, goal or native game-setting payload. Requires library codec helpers.
// Two-bank profile publication is readback-checked, not proof of disk durability.
struct TravelerPresetRecord
{
    var id, label, run, shared : string;
}
struct TravelerPresetSnapshot
{
    var success : bool;
    var reason, head, currentRun, currentShared : string;
    var bank, revision, load, checkpointRevision : int;
    var records : array<TravelerPresetRecord>;
    var storedShared : array<string>;
}
@addField(CR4IngameMenu)
private var travelerPresetRequest : int;
@addField(CR4IngameMenu)
private var travelerPresetRead : int;
@addField(CR4IngameMenu)
private var travelerPresetActive : bool;
@addField(CR4IngameMenu)
private var travelerPresetBusy : bool;
@addField(CR4IngameMenu)
private var travelerPresetSnapshot : TravelerPresetSnapshot;
@addField(CR4IngameMenu)
private var travelerPresetKeyboard : TravelerPresetTextInput;

function TravelerPresetRunPack(value : TravelerPlannerRunPreferences) : string
{
    var result : string;
    if (!traveler_planner_run_preferences_valid(value)) return "";
    result = "0"; if (value.respectLevels) result = "1";
    result += "|" + IntToString(value.levelMargin) + "|" + IntToString(value.fastTravelMode) + "|" + IntToString(value.fastTravelThresholdMetres) + "|" + IntToString(value.ordinaryTravelMode);
    if (value.allowBoatShortcuts) result += "|1"; else result += "|0";
    if (value.preserveDestination) result += "|1"; else result += "|0";
    if (value.allowMeditation) result += "|1"; else result += "|0";
    if (value.includeRevealedLocations) result += "|1"; else result += "|0";
    result += "|" + IntToString(value.informationScope);
    if (value.manualOrdering) result += "|1"; else result += "|0";
    result += "|" + IntToString(value.questFocusMode);
    return result;
}
// New-run callers receive only copied run values. Shared state is not an input.
function TravelerPresetNewRun(record : TravelerPresetRecord) : TravelerPlannerPreferencesParse
{ return traveler_planner_preferences_parse(record.run); }
function TravelerPresetSharedValues(payload : string) : array<string>
{
    var result, empty : array<string>;
    var i : int;
    var value : string;
    if (StrLen(payload) > 1024) return empty;
    for (i = 0; i < 12; i += 1)
    {
        if (!TravelerLibraryTake(payload, 128, value) || !TravelerSharedPreferenceValueValid(TravelerSharedPreferenceKeyAt(i), value)) return empty;
        result.PushBack(value);
    }
    if (payload != "") return empty;
    // Active and remembered route display mode form one preference pair.
    if (result[7] != "none" && result[7] != result[8]) return empty;
    return result;
}
function TravelerPresetLabelValid(label : string) : bool
{ return StrLen(label) > 0 && StrLen(label) <= 96 && StrFindFirst(label, "\n") < 0 && StrFindFirst(label, "\r") < 0; }
function TravelerPresetRecordValid(record : TravelerPresetRecord) : bool
{
    var run : TravelerPlannerPreferencesParse;
    var shared : array<string>;
    if (StrMid(record.id, 0, 7) != "preset:" || TravelerLibraryUnsigned(StrMid(record.id, 7), 2147483647) <= 0 || !TravelerPresetLabelValid(record.label)) return false;
    run = TravelerPresetNewRun(record); shared = TravelerPresetSharedValues(record.shared);
    return (record.run == "" || run.valid) && shared.Size() == 12;
}
function TravelerPresetPack(record : TravelerPresetRecord) : string
{ return TravelerLibraryPack(record.id) + TravelerLibraryPack(record.label) + TravelerLibraryPack(record.run) + TravelerLibraryPack(record.shared); }
function TravelerPresetParse(text : string, out record : TravelerPresetRecord) : bool
{
    if (StrLen(text) > 1400) return false;
    if (!TravelerLibraryTake(text, 17, record.id) || !TravelerLibraryTake(text, 96, record.label) || !TravelerLibraryTake(text, 96, record.run) || !TravelerLibraryTake(text, 1024, record.shared) || text != "") return false;
    return TravelerPresetRecordValid(record);
}
@addMethod(CR4IngameMenu)
function TravelerPresetIntent(requestId : int, game : CR4Game) : bool
{ return game && game == theGame && travelerPresetActive && requestId > 0 && travelerPresetRequest == requestId; }
@addMethod(CR4IngameMenu)
function TravelerPresetCurrent(requestId : int, game : CR4Game, config : CInGameConfigWrapper) : bool
{
    var gui : CR4GuiManager;
    var menu : CR4Menu;
    var i : int;
    if (!TravelerPresetIntent(requestId, game) || !config) return false;
    if ((CInGameConfigWrapper)game.GetInGameConfigWrapper() != config) return false;
    gui = game.GetGuiManager(); if (!gui) return false;
    menu = gui.GetRootMenu();
    for (i = 0; i < 8 && menu; i += 1) { if (menu == this) break; menu = (CR4Menu)menu.GetSubMenu(); }
    if (menu != this || i >= 8 || game.GetGuiManager() != gui || (CInGameConfigWrapper)game.GetInGameConfigWrapper() != config) return false;
    menu = gui.GetRootMenu();
    for (i = 0; i < 8 && menu; i += 1) { if (menu == this) break; menu = (CR4Menu)menu.GetSubMenu(); }
    return menu == this && i < 8 && TravelerPresetIntent(requestId, game);
}
@addMethod(CR4IngameMenu)
event OnPlannerPresetCancel(requestId : int)
{ if (requestId == travelerPresetRequest) { travelerPresetActive = false; travelerPresetRead = 0; travelerPresetBusy = false; } }
@addMethod(CR4IngameMenu)
function TravelerPresetReadNative(requestId : int, game : CR4Game, config : CInGameConfigWrapper) : TravelerPresetSnapshot
{
    var result : TravelerPresetSnapshot;
    var record : TravelerPresetRecord;
    var checkpoint : TravelerPlannerCheckpointState;
    var pref : TravelerSharedPreferenceRead;
    var sharedValues : array<string>;
    var i, j, count, groupIndex, groupCount : int;
    var stored, decoded, actual : string;
    if (!TravelerPresetCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    groupIndex = config.GetGroupIdx("the_traveler_presets");
    if (!TravelerPresetCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    groupCount = config.GetGroupsNum();
    if (!TravelerPresetCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    if (groupIndex < 0 || groupCount <= 0 || groupCount > 4096 || groupIndex >= groupCount) { result.reason = "presets_unavailable"; return result; }
    result.head = config.GetRawConfigValueByStr("the_traveler_presets", "head");
    if (!TravelerPresetCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    if (!TravelerLibraryParseHead(result.head, result.bank, result.revision, count) || count > 32) { result.reason = "invalid_presets"; return result; }
    stored = config.GetRawConfigValueByStr("the_traveler_presets", "ready" + IntToString(result.bank));
    if (!TravelerPresetCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    if (stored != result.head) { result.reason = "incomplete_presets"; return result; }
    for (i = 0; i < count; i += 1)
    {
        stored = config.GetRawConfigValueByStr("the_traveler_presets", TravelerLibraryKey(result.bank, i));
        if (!TravelerPresetCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
        if (!TravelerLibraryStorageDecode(stored, decoded) || !TravelerPresetParse(decoded, record)) { result.reason = "invalid_presets"; return result; }
        if (TravelerLibraryUnsigned(StrMid(record.id, 7), 2147483647) > result.revision) { result.reason = "invalid_presets"; return result; }
        for (j = 0; j < i; j += 1) if (result.records[j].id == record.id || result.records[j].label == record.label) { result.reason = "duplicate_preset"; return result; }
        result.records.PushBack(record);
    }
    for (i = 0; i < 12; i += 1)
    {
        pref = TravelerReadSharedPreference(TravelerSharedPreferenceKeyAt(i));
        if (!TravelerPresetCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
        if (!pref.available || (pref.reason != "" && pref.reason != "not_configured")) { result.reason = "invalid_shared_preferences"; return result; }
        result.currentShared += TravelerLibraryPack(pref.value); result.storedShared.PushBack(pref.storedValue);
    }
    stored = result.currentShared;
    sharedValues = TravelerPresetSharedValues(stored);
    if (sharedValues.Size() != 12) { result.reason = "invalid_shared_preferences"; return result; }
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (!TravelerPresetCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    if (checkpoint.success && game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision))
    { result.currentRun = TravelerPresetRunPack(checkpoint.preferences); result.load = checkpoint.loadSerial; result.checkpointRevision = checkpoint.revision; }
    // A read snapshot must not combine different shared-preference revisions.
    for (i = 0; i < 12; i += 1)
    {
        actual = config.GetRawConfigValueByStr("the_traveler_shared", TravelerSharedPreferenceKeyAt(i));
        if (!TravelerPresetCurrent(requestId, game, config) || actual != result.storedShared[i]) { result.reason = "shared_preferences_changed"; return result; }
    }
    actual = config.GetRawConfigValueByStr("the_traveler_presets", "head");
    if (!TravelerPresetCurrent(requestId, game, config) || actual != result.head) { result.reason = "presets_changed"; return result; }
    result.success = true; return result;
}
@addMethod(CR4IngameMenu)
function TravelerPresetPublish(requestId : int, kind : string, reason : string, applied : bool, snapshot : TravelerPresetSnapshot, game : CR4Game, config : CInGameConfigWrapper, optional text : string) : void
{
    var storage : CScriptedFlashValueStorage;
    var envelope, row : CScriptedFlashObject;
    var rows : CScriptedFlashArray;
    var i : int;
    if (!TravelerPresetCurrent(requestId, game, config)) return;
    storage = GetMenuFlashValueStorage(); if (!storage) return;
    envelope = storage.CreateTempFlashObject(); rows = storage.CreateTempFlashArray();
    envelope.SetMemberFlashInt("schemaVersion", 1); envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("kind", kind); envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashBool("success", reason == "" && snapshot.success); envelope.SetMemberFlashBool("applied", applied);
    envelope.SetMemberFlashBool("durabilityVerified", false); envelope.SetMemberFlashBool("runSourcesAvailable", false);
    envelope.SetMemberFlashString("head", snapshot.head); envelope.SetMemberFlashString("currentRun", snapshot.currentRun); envelope.SetMemberFlashString("currentShared", snapshot.currentShared);
    envelope.SetMemberFlashInt("load", snapshot.load); envelope.SetMemberFlashInt("checkpointRevision", snapshot.checkpointRevision);
    if (kind == "text") envelope.SetMemberFlashString("text", text);
    if (reason == "" && snapshot.success)
        for (i = 0; i < snapshot.records.Size(); i += 1)
        {
            row = storage.CreateTempFlashObject();
            row.SetMemberFlashString("id", snapshot.records[i].id); row.SetMemberFlashString("label", snapshot.records[i].label);
            row.SetMemberFlashString("run", snapshot.records[i].run); row.SetMemberFlashString("shared", snapshot.records[i].shared); rows.PushBackFlashObject(row);
        }
    envelope.SetMemberFlashArray("rows", rows);
    if (!TravelerPresetCurrent(requestId, game, config)) return;
    if (kind == "read" && reason == "" && snapshot.success) { travelerPresetRead = requestId; travelerPresetSnapshot = snapshot; }
    travelerPresetBusy = false;
    storage.SetFlashObject("planner.presets", envelope);
}
@addMethod(CR4IngameMenu)
event OnPlannerPresetRead(requestId : int)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var snapshot : TravelerPresetSnapshot;
    if (requestId <= 0 || requestId <= travelerPresetRequest || travelerPresetBusy) return false;
    travelerPresetRequest = requestId; travelerPresetRead = 0; travelerPresetActive = true; travelerPresetBusy = true;
    game = theGame; if (!game) return false; config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    snapshot = TravelerPresetReadNative(requestId, game, config);
    TravelerPresetPublish(requestId, "read", snapshot.reason, false, snapshot, game, config);
}
@addMethod(CR4IngameMenu)
function TravelerPresetWrite(requestId : int, game : CR4Game, config : CInGameConfigWrapper, snapshot : TravelerPresetSnapshot, records : array<TravelerPresetRecord>) : string
{
    var bank, i, j : int;
    var head, actual, value : string;
    if (snapshot.revision >= 2147483647 || records.Size() > 32) return "preset_capacity";
    for (i = 0; i < records.Size(); i += 1)
    {
        if (!TravelerPresetRecordValid(records[i])) return "invalid_preset";
        if (!TravelerLibraryStorageSupported(TravelerPresetPack(records[i]))) return "unsupported_storage_control";
        for (j = 0; j < i; j += 1) if (records[j].id == records[i].id || records[j].label == records[i].label) return "duplicate_name";
    }
    bank = 1 - snapshot.bank; head = TravelerLibraryHead(bank, snapshot.revision + 1, records.Size());
    actual = config.GetRawConfigValueByStr("the_traveler_presets", "head");
    if (!TravelerPresetCurrent(requestId, game, config) || actual != snapshot.head) return "stale_presets";
    config.SetRawConfigValueByStr("the_traveler_presets", "ready" + IntToString(bank), "pending");
    if (!TravelerPresetCurrent(requestId, game, config)) return "write_context_uncertain";
    for (i = 0; i < records.Size(); i += 1)
    {
        value = TravelerLibraryStorageEncode(TravelerPresetPack(records[i]));
        config.SetRawConfigValueByStr("the_traveler_presets", TravelerLibraryKey(bank, i), value);
        if (!TravelerPresetCurrent(requestId, game, config)) return "write_context_uncertain";
        actual = config.GetRawConfigValueByStr("the_traveler_presets", TravelerLibraryKey(bank, i));
        if (!TravelerPresetCurrent(requestId, game, config) || actual != value) return "write_readback_uncertain";
    }
    config.SetRawConfigValueByStr("the_traveler_presets", "ready" + IntToString(bank), head);
    if (!TravelerPresetCurrent(requestId, game, config)) return "write_context_uncertain";
    game.SaveUserSettings();
    if (!TravelerPresetCurrent(requestId, game, config)) return "flush_context_uncertain";
    for (i = 0; i < records.Size(); i += 1)
    {
        actual = config.GetRawConfigValueByStr("the_traveler_presets", TravelerLibraryKey(bank, i));
        if (!TravelerPresetCurrent(requestId, game, config) || actual != TravelerLibraryStorageEncode(TravelerPresetPack(records[i]))) return "flush_readback_uncertain";
    }
    actual = config.GetRawConfigValueByStr("the_traveler_presets", "ready" + IntToString(bank));
    if (!TravelerPresetCurrent(requestId, game, config) || actual != head) return "flush_readback_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_presets", "head");
    // The final config getter can close the menu or replace its wrapper. A
    // request token alone does not authorize publishing the prepared bank.
    if (!TravelerPresetCurrent(requestId, game, config) || actual != snapshot.head) return "stale_presets_uncertain";
    config.SetRawConfigValueByStr("the_traveler_presets", "head", head);
    if (!TravelerPresetCurrent(requestId, game, config)) return "commit_context_uncertain";
    game.SaveUserSettings();
    if (!TravelerPresetCurrent(requestId, game, config)) return "commit_flush_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_presets", "head");
    if (!TravelerPresetCurrent(requestId, game, config) || actual != head) return "commit_readback_uncertain";
    return "";
}
// The loaded checkpoint is selected explicitly by the UI. Its association keys
// and every non-preference saved field stay untouched, including an empty list.
@addMethod(CR4Game)
function TravelerPresetApplyRun(value : TravelerPlannerRunPreferences, load : int, revision : int, requestId : int, menu : CR4IngameMenu, config : CInGameConfigWrapper) : string
{
    var reason : string;
    var ngplus : bool;
    if (!TravelerPlannerCheckpointCurrent(load, revision)) return "stale_checkpoint";
    reason = TravelerPlannerCheckpointValidate(); if (reason == "uninitialized") reason = "";
    if (reason != "") return reason;
    if (travelerPlannerCheckpointModeBoundary || revision >= 2147483647 || !traveler_planner_run_preferences_valid(value)) return "invalid_checkpoint_preferences";
    ngplus = FactsQuerySum("NewGamePlus") > 0;
    if (!menu || !menu.TravelerPresetCurrent(requestId, this, config) || !TravelerPlannerCheckpointCurrent(load, revision)) return "context_changed";
    travelerPlannerCheckpointPreferences = value; travelerPlannerCheckpointSchema = 1;
    travelerPlannerCheckpointNewGamePlus = ngplus; travelerPlannerCheckpointRevision += 1;
    return "";
}
@addMethod(CR4IngameMenu)
function TravelerPresetApplyShared(requestId : int, game : CR4Game, config : CInGameConfigWrapper, snapshot : TravelerPresetSnapshot, payload : string) : string
{
    var values : array<string>;
    var i : int;
    var key, actual : string;
    values = TravelerPresetSharedValues(payload);
    if (values.Size() != 12 || snapshot.storedShared.Size() != 12) return "invalid_shared_preferences";
    // Preflight the whole scope before the first setter. Native config has no
    // transaction API; any later failure consumes the request and reports uncertainty.
    for (i = 0; i < 12; i += 1)
    {
        actual = config.GetRawConfigValueByStr("the_traveler_shared", TravelerSharedPreferenceKeyAt(i));
        if (!TravelerPresetCurrent(requestId, game, config)) return "context_changed";
        if (actual != snapshot.storedShared[i]) return "stale_shared_preferences";
    }
    for (i = 0; i < 12; i += 1)
    {
        key = TravelerSharedPreferenceKeyAt(i);
        actual = config.GetRawConfigValueByStr("the_traveler_shared", key);
        if (!TravelerPresetCurrent(requestId, game, config) || actual != snapshot.storedShared[i]) return "shared_write_uncertain";
        if (actual != values[i]) config.SetRawConfigValueByStr("the_traveler_shared", key, values[i]);
        if (!TravelerPresetCurrent(requestId, game, config)) return "shared_write_uncertain";
    }
    game.SaveUserSettings();
    if (!TravelerPresetCurrent(requestId, game, config)) return "shared_flush_uncertain";
    for (i = 0; i < 12; i += 1)
    {
        actual = config.GetRawConfigValueByStr("the_traveler_shared", TravelerSharedPreferenceKeyAt(i));
        if (!TravelerPresetCurrent(requestId, game, config) || actual != values[i]) return "shared_readback_uncertain";
    }
    return "";
}
@addMethod(CR4IngameMenu)
event OnPlannerPresetCommit(requestId : int, readId : int, head : string, operation : string, id : string, label : string, confirmed : bool)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var snapshot, after : TravelerPresetSnapshot;
    var record : TravelerPresetRecord;
    var records : array<TravelerPresetRecord>;
    var parsed : TravelerPlannerPreferencesParse;
    var reason, actual : string;
    var i, found : int;
    var applied : bool;
    if (!confirmed || travelerPresetBusy || !travelerPresetActive || readId <= 0 || readId != travelerPresetRead || head != travelerPresetSnapshot.head || requestId <= travelerPresetRequest) return false;
    if (operation != "save" && operation != "rename" && operation != "delete" && operation != "apply_run" && operation != "apply_shared") return false;
    snapshot = travelerPresetSnapshot; travelerPresetRead = 0; travelerPresetRequest = requestId; travelerPresetBusy = true;
    game = theGame; if (!game) return false; config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerPresetCurrent(requestId, game, config)) return false;
    actual = config.GetRawConfigValueByStr("the_traveler_presets", "head");
    if (!TravelerPresetCurrent(requestId, game, config)) return false;
    if (actual != head) reason = "stale_presets";
    found = -1;
    for (i = 0; i < snapshot.records.Size(); i += 1) if (snapshot.records[i].id == id) found = i;
    if (operation == "save")
    {
        if (id != "" || !TravelerPresetLabelValid(label) || snapshot.revision >= 2147483647) reason = "invalid_preset";
        record.id = "preset:" + IntToString(snapshot.revision + 1); record.label = label;
        record.run = snapshot.currentRun; record.shared = snapshot.currentShared;
        records = snapshot.records; records.PushBack(record);
    }
    else if (found < 0) reason = "preset_missing";
    else
    {
        record = snapshot.records[found];
        if (operation == "rename") record.label = label;
        for (i = 0; i < snapshot.records.Size(); i += 1)
        { if (i != found) records.PushBack(snapshot.records[i]); else if (operation != "delete") records.PushBack(record); }
    }
    if (reason == "" && (operation == "save" || operation == "rename" || operation == "delete")) reason = TravelerPresetWrite(requestId, game, config, snapshot, records);
    if (reason == "" && operation == "apply_run")
    {
        parsed = TravelerPresetNewRun(record);
        if (!parsed.valid || snapshot.currentRun == "" || snapshot.load <= 0) reason = "run_unavailable";
        else reason = game.TravelerPresetApplyRun(parsed.preferences, snapshot.load, snapshot.checkpointRevision, requestId, this, config);
    }
    if (reason == "" && operation == "apply_shared") reason = TravelerPresetApplyShared(requestId, game, config, snapshot, record.shared);
    applied = reason == "";
    if (!TravelerPresetCurrent(requestId, game, config)) return false;
    after = TravelerPresetReadNative(requestId, game, config);
    if (reason == "" && !after.success) reason = "applied_readback_uncertain";
    if (reason == "" && operation == "apply_run" && (after.load != snapshot.load || after.checkpointRevision != snapshot.checkpointRevision + 1 || after.currentRun != record.run)) reason = "applied_readback_uncertain";
    if (reason == "" && operation == "apply_shared" && after.currentShared != record.shared) reason = "applied_readback_uncertain";
    TravelerPresetPublish(requestId, operation, reason, applied, after, game, config);
}

// Controller naming uses the native virtual keyboard; keyboard/mouse uses the
// shared Scaleform editor. Both change only the name draft until explicit Save.
statemachine class TravelerPresetTextInput extends CR4MenuBase
{
    public var menu : CR4IngameMenu;
    public var game : CR4Game;
    public var input : CInputManager;
    public var config : SVirtualKeyboardConfig;
    public var requestId, readId : int;
    public var head : string;
    default autoState = 'Idle';
    public function Finish() { GotoState('Idle'); }
    public function Start() { GotoState('Editing'); }
}
state Idle in TravelerPresetTextInput {}
state Editing in TravelerPresetTextInput
{
    event OnEnterState(previous : name) { super.OnEnterState(previous); Edit(); }
    entry function Edit() : void
    {
        var text : string;
        if (!parent.menu || !parent.game || !parent.input || theGame != parent.game || theInput != parent.input) return;
        if (!parent.menu.TravelerPresetTextCurrent(parent.requestId, parent.readId, parent.head, parent.game)) return;
        text = parent.input.OpenVirtualKeyboard(parent.config);
        if (theGame != parent.game || theInput != parent.input || !parent.menu) return;
        parent.menu.TravelerPresetTextReceived(parent.requestId, parent.readId, parent.head, text, parent.game);
        parent.Finish();
    }
}
@addMethod(CR4IngameMenu)
function TravelerPresetTextCurrent(requestId : int, readId : int, head : string, game : CR4Game) : bool
{
    var config : CInGameConfigWrapper;
    var actual : string;
    if (!game || theGame != game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerPresetCurrent(requestId, game, config)) return false;
    actual = config.GetRawConfigValueByStr("the_traveler_presets", "head");
    return TravelerPresetCurrent(requestId, game, config) && actual == head && travelerPresetRead == readId && readId > 0 && travelerPresetSnapshot.head == head;
}
@addMethod(CR4IngameMenu)
function TravelerPresetTextReceived(requestId : int, readId : int, head : string, text : string, game : CR4Game) : void
{
    var config : CInGameConfigWrapper;
    var reason : string;
    if (!TravelerPresetTextCurrent(requestId, readId, head, game)) return;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerPresetLabelValid(text)) { reason = "input_cancelled"; text = ""; }
    if (!TravelerPresetTextCurrent(requestId, readId, head, game)) return;
    TravelerPresetPublish(requestId, "text", reason, false, travelerPresetSnapshot, game, config, text);
}
@addMethod(CR4IngameMenu)
event OnPlannerPresetEdit(requestId : int, readId : int, head : string, current : string)
{
    var game : CR4Game;
    var keyboard : TravelerPresetTextInput;
    var keyboardConfig : SVirtualKeyboardConfig;
    if (StrLen(current) > 96 || travelerPresetBusy || !travelerPresetActive || readId <= 0 || travelerPresetRead != readId || travelerPresetSnapshot.head != head || requestId <= travelerPresetRequest) return false;
    travelerPresetRequest = requestId; travelerPresetBusy = true; game = theGame;
    if (!TravelerPresetTextCurrent(requestId, readId, head, game)) return false;
    keyboardConfig.titleStr = GetLocStringByKeyExt("the_traveler_presets_name"); keyboardConfig.defaultStr = current;
    keyboard = new TravelerPresetTextInput in this;
    if (!keyboard || !TravelerPresetTextCurrent(requestId, readId, head, game)) return false;
    keyboard.menu = this; keyboard.game = game; keyboard.input = theInput; keyboard.config = keyboardConfig;
    keyboard.requestId = requestId; keyboard.readId = readId; keyboard.head = head;
    travelerPresetKeyboard = keyboard; keyboard.Start(); return true;
}

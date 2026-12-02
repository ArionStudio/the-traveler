// Deferred setup in the existing native IngameMenu. No save/load/gameplay input.
// Profile completion is readback checked; native disk durability remains unknown.
@addField(CR4Game)
private var travelerSetupAfterLoad : bool;
@addField(CR4Game)
private var travelerSetupNewGame : bool;
@addField(CR4Game)
private var travelerSetupOpenedLoad : int;
@addField(CR4Game)
private saved var travelerSetupRunCompleted : bool;
@addField(CR4IngameMenu)
private var travelerSetupRead : int;
@addField(CR4IngameMenu)
private var travelerSetupMode : string;
@addField(CR4IngameMenu)
private var travelerSetupMarker : string;
@addField(CR4IngameMenu)
private var travelerSetupSnapshot : TravelerPresetSnapshot;

@wrapMethod(CR4Game)
function OnGameStarting(restored : bool) : void
{
    travelerSetupAfterLoad = false;
    travelerSetupNewGame = !restored;
    if (!restored) travelerSetupRunCompleted = false;
    wrappedMethod(restored);
}
@wrapMethod(CR4Game)
function OnAfterLoadingScreenGameStart()
{
    var result : bool;
    result = wrappedMethod();
    if (theGame == this) travelerSetupAfterLoad = true;
    return result;
}
@addMethod(CR4Game)
function TravelerSetupMode() : string
{
    var completed : TravelerSharedPreferenceRead;
    if (!travelerSetupAfterLoad) return "";
    completed = TravelerReadSharedPreference("onboarding_completed");
    if (theGame != this || !travelerSetupAfterLoad || !completed.available || !completed.storedValueValid && completed.reason != "not_configured") return "";
    if (completed.value == "false") return "first";
    if (travelerSetupNewGame && !travelerSetupRunCompleted) return "new_run";
    return "";
}
@addMethod(CR4Game)
function TravelerSetupRecommendedRun(current : string) : string
{
    if (travelerSetupNewGame && !travelerSetupRunCompleted) return TravelerPresetRunPack(traveler_planner_run_preferences_default());
    return current;
}
@addMethod(CR4Game)
function TravelerSetupCompleteRun(load : int, revision : int) : bool
{
    if (!TravelerPlannerCheckpointCurrent(load, revision)) return false;
    travelerSetupRunCompleted = true;
    return true;
}
@wrapMethod(CR4Game)
function OnTick() : void
{
    var load, revision : int;
    var gui : CR4GuiManager;
    var world : CWorld;
    var player : CR4Player;
    var mode : string;
    var popups : array<name>;
    var ready : bool;
    wrappedMethod();
    load = travelerPlannerCheckpointLoadSerial; revision = travelerPlannerCheckpointRevision;
    if (!TravelerPlannerCheckpointCurrent(load, revision) || load == travelerSetupOpenedLoad) return;
    mode = TravelerSetupMode(); if (mode == "") return;
    gui = GetGuiManager(); world = GetWorld(); player = (CR4Player)thePlayer;
    if (!gui || !world || !player) return;
    gui.GetPopupList(popups);
    ready = popups.Size() == 0 && !gui.IsAnyMenu() && !IsPaused() && IsActive() && !IsBlackscreenOrFading() && !IsLoadingScreenVideoPlaying() && !IsDialogOrCutscenePlaying() && !player.IsInCombat() && player.IsAlive();
    if (GetGuiManager() != gui || GetWorld() != world || thePlayer != player) return;
    if (!ready || !TravelerPlannerCheckpointCurrent(load, revision) || travelerSetupOpenedLoad == load || !travelerSetupAfterLoad || theGame != this) return;
    // Reserve before the native call: Back never causes a reopen loop this load.
    travelerSetupOpenedLoad = load;
    RequestMenu('IngameMenu');
}
@addMethod(CR4IngameMenu)
function TravelerSetupCurrent(token : int, game : CR4Game, config : CInGameConfigWrapper, load : int, revision : int) : bool
{
    if (!game || !game.TravelerPlannerCheckpointCurrent(load, revision)) return false;
    return TravelerPresetCurrent(token, game, config) && game.TravelerPlannerCheckpointCurrent(load, revision) && TravelerPresetIntent(token, game);
}
@addMethod(CR4IngameMenu)
event OnPlannerSetupCancel(token : int)
{
    if (token != travelerPresetRequest) return false;
    travelerSetupRead = 0; travelerSetupMode = "";
    travelerPresetActive = false; travelerPresetRead = 0;
}
@addMethod(CR4IngameMenu)
function TravelerSetupCopySources(token : int, game : CR4Game, config : CInGameConfigWrapper, load : int, revision : int, storage : CScriptedFlashValueStorage) : CScriptedFlashArray
{
    var rows : CScriptedFlashArray;
    var row : CScriptedFlashObject;
    var source : TravelerPlannerRunCopyRecord;
    var head, raw, decoded : string;
    var bank, serial, count, i : int;
    rows = storage.CreateTempFlashArray();
    if (!TravelerSetupCurrent(token, game, config, load, revision)) return rows;
    head = config.GetRawConfigValueByStr("the_traveler_run_copies", "head");
    if (!TravelerSetupCurrent(token, game, config, load, revision) || !TravelerLibraryParseHead(head, bank, serial, count) || count > 32) return rows;
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "ready" + IntToString(bank));
    if (!TravelerSetupCurrent(token, game, config, load, revision) || raw != head) return rows;
    for (i = 0; i < count; i += 1)
    {
        raw = config.GetRawConfigValueByStr("the_traveler_run_copies", TravelerLibraryKey(bank, i));
        if (!TravelerSetupCurrent(token, game, config, load, revision) || !TravelerLibraryStorageDecode(raw, decoded) || !TravelerRunCopyParse(decoded, source)) return storage.CreateTempFlashArray();
        row = storage.CreateTempFlashObject(); row.SetMemberFlashString("id", source.runId);
        row.SetMemberFlashString("label", source.runName); row.SetMemberFlashString("run", TravelerPresetRunPack(source.preferences));
        rows.PushBackFlashObject(row);
    }
    raw = config.GetRawConfigValueByStr("the_traveler_run_copies", "head");
    if (raw != head || !TravelerSetupCurrent(token, game, config, load, revision)) return storage.CreateTempFlashArray();
    return rows;
}
@addMethod(CR4IngameMenu)
event OnPlannerSetupRead(token : int)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var marker : TravelerSharedPreferenceRead;
    var checkpoint : TravelerPlannerCheckpointState;
    var snapshot : TravelerPresetSnapshot;
    var mode, recommendation : string;
    var envelope, row : CScriptedFlashObject;
    var rows : CScriptedFlashArray;
    var storage : CScriptedFlashValueStorage;
    var i : int;
    if (token <= travelerPresetRequest || token <= 0 || travelerPresetBusy) return false;
    travelerPresetRequest = token; travelerPresetActive = true; travelerSetupRead = 0;
    game = theGame; if (!game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    mode = game.TravelerSetupMode();
    if (!TravelerPresetCurrent(token, game, config)) return false;
    storage = GetMenuFlashValueStorage(); if (!storage) return false;
    envelope = storage.CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1); envelope.SetMemberFlashInt("requestId", token);
    envelope.SetMemberFlashString("kind", "setup_read"); envelope.SetMemberFlashString("mode", mode);
    if (mode == "")
    {
        envelope.SetMemberFlashBool("success", true);
        if (!TravelerPresetCurrent(token, game, config)) return false;
        storage.SetFlashObject("planner.setup", envelope); return true;
    }
    snapshot = TravelerPresetReadNative(token, game, config);
    checkpoint = game.TravelerPlannerCheckpointRead();
    marker = TravelerReadSharedPreference("onboarding_completed");
    if (!snapshot.success || !checkpoint.success || snapshot.load != checkpoint.loadSerial || snapshot.checkpointRevision != checkpoint.revision || !marker.available || !TravelerSetupCurrent(token, game, config, snapshot.load, snapshot.checkpointRevision)) return false;
    // Preserve actual existing configuration. Only a genuine new game receives
    // the recommended run defaults; no unknown loaded save becomes a new run.
    recommendation = snapshot.currentRun;
    recommendation = game.TravelerSetupRecommendedRun(recommendation);
    envelope.SetMemberFlashString("shared", snapshot.currentShared);
    envelope.SetMemberFlashString("run", recommendation);
    envelope.SetMemberFlashInt("loadSerial", snapshot.load); envelope.SetMemberFlashInt("checkpointRevision", snapshot.checkpointRevision);
    envelope.SetMemberFlashBool("associationAssigned", checkpoint.associationAssigned);
    rows = storage.CreateTempFlashArray();
    for (i = 0; i < snapshot.records.Size() && i < 32; i += 1)
    {
        row = storage.CreateTempFlashObject(); row.SetMemberFlashString("id", snapshot.records[i].id);
        row.SetMemberFlashString("label", snapshot.records[i].label); row.SetMemberFlashString("run", snapshot.records[i].run);
        row.SetMemberFlashString("shared", snapshot.records[i].shared); rows.PushBackFlashObject(row);
    }
    envelope.SetMemberFlashArray("presets", rows);
    rows = TravelerSetupCopySources(token, game, config, snapshot.load, snapshot.checkpointRevision, storage);
    envelope.SetMemberFlashArray("copies", rows); envelope.SetMemberFlashBool("success", true);
    if (!TravelerSetupCurrent(token, game, config, snapshot.load, snapshot.checkpointRevision)) return false;
    travelerSetupSnapshot = snapshot; travelerSetupMode = mode; travelerSetupMarker = marker.storedValue;
    travelerSetupRead = token;
    storage.SetFlashObject("planner.setup", envelope);
}
@addMethod(CR4IngameMenu)
event OnPlannerSetupStart(token : int, read : int, load : int, revision : int, run : string, shared : string)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var parsed : TravelerPlannerPreferencesParse;
    var values : array<string>;
    var snapshot : TravelerPresetSnapshot;
    var marker, mode, reason, actual : string;
    var storage : CScriptedFlashValueStorage;
    var envelope : CScriptedFlashObject;
    var i : int;
    if (token <= travelerPresetRequest || travelerPresetBusy || read <= 0 || read != travelerSetupRead) return false;
    snapshot = travelerSetupSnapshot; mode = travelerSetupMode; marker = travelerSetupMarker;
    travelerSetupRead = 0; travelerPresetRequest = token; travelerPresetBusy = true;
    game = theGame;
    if (!game) { travelerPresetBusy = false; return false; }
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    parsed = traveler_planner_preferences_parse(run); values = TravelerPresetSharedValues(shared);
    if (!parsed.valid || mode != "first" && mode != "new_run" || snapshot.load != load || snapshot.checkpointRevision != revision || !TravelerSetupCurrent(token, game, config, load, revision)) reason = "stale_or_invalid_draft";
    if (reason == "" && mode == "first" && values.Size() != 12) reason = "invalid_shared_draft";
    if (reason == "" && mode == "new_run" && shared != snapshot.currentShared) reason = "shared_scope_preserved";
    if (reason == "")
    {
        actual = config.GetRawConfigValueByStr("the_traveler_shared", "onboarding_completed");
        if (actual != marker || !TravelerSetupCurrent(token, game, config, load, revision)) reason = "setup_changed";
    }
    if (reason == "" && mode == "first") reason = TravelerPresetApplyShared(token, game, config, snapshot, shared);
    if (reason == "" && !TravelerSetupCurrent(token, game, config, load, revision)) reason = "shared_context_uncertain";
    if (reason == "") reason = game.TravelerPresetApplyRun(parsed.preferences, load, revision, token, this, config);
    // Run preferences now have exactly revision+1. Never mark completion before
    // both scopes commit, and never pretend sequential setters are atomic.
    if (reason == "" && !TravelerSetupCurrent(token, game, config, load, revision + 1)) reason = "run_context_uncertain";
    if (reason == "" && mode == "first")
    {
        if (!TravelerSetupCurrent(token, game, config, load, revision + 1)) reason = "completion_uncertain";
        actual = config.GetRawConfigValueByStr("the_traveler_shared", "onboarding_completed");
        if (reason != "" || actual != marker || !TravelerPresetIntent(token, game) || !game.TravelerPlannerCheckpointCurrent(load, revision + 1)) reason = "completion_uncertain";
        else
        {
            config.SetRawConfigValueByStr("the_traveler_shared", "onboarding_completed", "true");
            if (!TravelerSetupCurrent(token, game, config, load, revision + 1)) reason = "completion_uncertain";
            else
            {
                game.SaveUserSettings();
                actual = config.GetRawConfigValueByStr("the_traveler_shared", "onboarding_completed");
                if (actual != "true" || !TravelerSetupCurrent(token, game, config, load, revision + 1)) reason = "completion_uncertain";
            }
        }
    }
    if (reason == "" && !game.TravelerSetupCompleteRun(load, revision + 1)) reason = "completion_context_uncertain";
    travelerPresetBusy = false;
    if (!TravelerPresetCurrent(token, game, config)) return false;
    storage = GetMenuFlashValueStorage(); if (!storage) return false;
    envelope = storage.CreateTempFlashObject(); envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", token); envelope.SetMemberFlashInt("readRequestId", read);
    envelope.SetMemberFlashString("kind", "setup_start"); envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashBool("success", reason == ""); envelope.SetMemberFlashBool("diskDurabilityVerified", false);
    if (!TravelerPresetCurrent(token, game, config)) return false;
    storage.SetFlashObject("planner.setup", envelope);
}

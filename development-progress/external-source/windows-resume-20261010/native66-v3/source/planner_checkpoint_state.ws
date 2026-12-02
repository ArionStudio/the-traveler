// Isolated save-bound planner state. CR4Game/struct saved fields use the same
// native serialization seam as game/r4Game.ws and game/facts.ws. No SaveGame,
// facts, journal/tracking, player motion or profile/config write is performed.
// These are serialization candidates until a native save/reload trial proves
// them. Empty association keys mean unassigned; no runtime ID is a run/save ID.
// Branch association is explicit metadata, not automatic choice detection.
struct TravelerPlannerSavedStop
{
    saved var questId : string;
    saved var objectiveId : string;
}
struct TravelerPlannerRunPreferences
{
    saved var respectLevels : bool;
    saved var levelMargin : int;
    saved var fastTravelMode : int;
    saved var fastTravelThresholdMetres : int;
    saved var ordinaryTravelMode : int;
    saved var allowBoatShortcuts : bool;
    saved var preserveDestination : bool;
    saved var allowMeditation : bool;
    saved var includeRevealedLocations : bool;
    saved var informationScope : int;
    saved var manualOrdering : bool;
    saved var questFocusMode : int; // 0 nearby, 1 keep mission stages together.
}
struct TravelerPlannerCheckpointState
{
    var success, initialized, associationAssigned : bool;
    var reason, runKey, branchKey : string;
    var schema, revision, loadSerial : int;
    var stops : array<TravelerPlannerSavedStop>;
    var preferences : TravelerPlannerRunPreferences;
}
@addField(CR4Game)
private saved var travelerPlannerCheckpointSchema : int;
@addField(CR4Game)
private saved var travelerPlannerCheckpointRevision : int;
@addField(CR4Game)
private saved var travelerPlannerCheckpointRunKey : string;
@addField(CR4Game)
private saved var travelerPlannerCheckpointBranchKey : string;
@addField(CR4Game)
private saved var travelerPlannerCheckpointStops : array<TravelerPlannerSavedStop>;
@addField(CR4Game)
private saved var travelerPlannerCheckpointPreferences : TravelerPlannerRunPreferences;
@addField(CR4Game)
private saved var travelerPlannerCheckpointNewGamePlus : bool;
@addField(CR4Game)
private saved var travelerPlannerCheckpointManualInitialized : bool;
@addField(CR4Game)
private var travelerPlannerCheckpointLoadSerial : int;
@addField(CR4Game)
private var travelerPlannerCheckpointReady : bool;
@addField(CR4Game)
private var travelerPlannerCheckpointModeBoundary : bool;
@addField(CR4GuiManager)
private var travelerPlannerAppliedLoadSerial : int;
@addField(CR4GuiManager)
private var travelerPlannerAppliedRevision : int;

function traveler_planner_run_preferences_default() : TravelerPlannerRunPreferences
{
    var value : TravelerPlannerRunPreferences;
    value.respectLevels = true;
    value.levelMargin = 5;
    value.fastTravelMode = 0;
    value.fastTravelThresholdMetres = 0; // Unset until threshold mode is chosen.
    value.ordinaryTravelMode = 0;
    value.allowBoatShortcuts = true;
    value.preserveDestination = true;
    value.allowMeditation = true; // Policy only, never advance native time.
    value.includeRevealedLocations = false;
    value.informationScope = 0; // Natural/full information, independent of order.
    value.manualOrdering = false;
    value.questFocusMode = 0;
    return value;
}
function traveler_planner_run_preferences_valid(value : TravelerPlannerRunPreferences) : bool
{
    return value.questFocusMode >= 0 && value.questFocusMode <= 1 && value.levelMargin >= 0 && value.levelMargin <= 100 && value.fastTravelMode >= 0 && value.fastTravelMode <= 2 && value.fastTravelThresholdMetres >= 0 && value.fastTravelThresholdMetres <= 1000000 && (value.fastTravelMode != 1 || value.fastTravelThresholdMetres > 0) && value.ordinaryTravelMode >= 0 && value.ordinaryTravelMode <= 3 && value.informationScope >= 0 && value.informationScope <= 1;
}
function traveler_planner_saved_stops_valid(stops : array<TravelerPlannerSavedStop>) : string
{
    var i, j, length : int;
    if (stops.Size() > 64) return "selection_bound";
    for (i = 0; i < stops.Size(); i += 1)
    {
        if (!traveler_manual_selection_identity(stops[i].questId, stops[i].objectiveId)) return "invalid_identity";
        length += StrLen(stops[i].questId) + StrLen(stops[i].objectiveId);
        if (length > 262144) return "identity_payload_bound";
        for (j = 0; j < i; j += 1)
            if (stops[i].objectiveId == stops[j].objectiveId) return "duplicate_stop";
    }
    return "";
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointReceipt(stage : string, token : int, reason : string) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_CHECKPOINT|schema=1|stage=" + stage + "|request=" + token + "|load=" + travelerPlannerCheckpointLoadSerial + "|revision=" + travelerPlannerCheckpointRevision + "|count=" + travelerPlannerCheckpointStops.Size() + "|ready=" + travelerPlannerCheckpointReady + "|associated=" + (travelerPlannerCheckpointRunKey != "") + "|reason=" + reason + "|disk_durability=unverified|dependencies=unknown|navigation=false");
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointResetOwned() : void
{
    travelerPlannerCheckpointSchema = 0;
    travelerPlannerCheckpointRevision = 0;
    TravelerPlannerGroupReset();
    travelerPlannerChoiceIntents.Clear();
    travelerPlannerCheckpointRunKey = "";
    travelerPlannerCheckpointBranchKey = "";
    travelerPlannerCheckpointStops.Clear();
    travelerPlannerCheckpointPreferences = traveler_planner_run_preferences_default();
    travelerPlannerCheckpointNewGamePlus = false;
    travelerPlannerCheckpointManualInitialized = false;
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointValidate() : string
{
    var groupReason : string;
    groupReason = TravelerPlannerGroupValidate(); if (groupReason != "") return groupReason;
    if (!TravelerPlannerChoiceIntentsValid(travelerPlannerChoiceIntents)) return "invalid_choice_intents";
    if (travelerPlannerCheckpointSchema == 0) return "uninitialized";
    if (travelerPlannerCheckpointSchema != 1) return "unsupported_schema";
    if (travelerPlannerCheckpointRevision <= 0) return "invalid_revision";
    if (StrLen(travelerPlannerCheckpointRunKey) > 96 || StrLen(travelerPlannerCheckpointBranchKey) > 96 || ((travelerPlannerCheckpointRunKey == "") != (travelerPlannerCheckpointBranchKey == ""))) return "invalid_association";
    if (!traveler_planner_run_preferences_valid(travelerPlannerCheckpointPreferences)) return "invalid_preferences";
    if (!travelerPlannerCheckpointManualInitialized && travelerPlannerCheckpointStops.Size() != 0) return "uninitialized_membership";
    return traveler_planner_saved_stops_valid(travelerPlannerCheckpointStops);
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointGetLoadSerial() : int { return travelerPlannerCheckpointLoadSerial; }
@addMethod(CR4Game)
function TravelerPlannerCheckpointCurrent(loadSerial : int, revision : int) : bool
{
    return theGame == this && travelerPlannerCheckpointReady && loadSerial > 0 && loadSerial == travelerPlannerCheckpointLoadSerial && revision == travelerPlannerCheckpointRevision;
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointRead() : TravelerPlannerCheckpointState
{
    var result : TravelerPlannerCheckpointState;
    var i : int;
    result.schema = travelerPlannerCheckpointSchema;
    result.revision = travelerPlannerCheckpointRevision;
    result.loadSerial = travelerPlannerCheckpointLoadSerial;
    result.preferences = traveler_planner_run_preferences_default();
    if (!TravelerPlannerCheckpointCurrent(result.loadSerial, result.revision)) { result.reason = "session_not_ready"; return result; }
    result.reason = TravelerPlannerCheckpointValidate();
    if (result.reason == "uninitialized") { result.reason = ""; result.success = true; return result; }
    if (result.reason == "" && travelerPlannerCheckpointModeBoundary) result.reason = "mode_boundary_requires_new_list";
    if (result.reason != "") return result;
    result.initialized = travelerPlannerCheckpointManualInitialized;
    result.runKey = travelerPlannerCheckpointRunKey;
    result.branchKey = travelerPlannerCheckpointBranchKey;
    result.associationAssigned = result.runKey != "";
    result.preferences = travelerPlannerCheckpointPreferences;
    for (i = 0; i < travelerPlannerCheckpointStops.Size(); i += 1) result.stops.PushBack(travelerPlannerCheckpointStops[i]);
    result.success = true;
    return result;
}
@addMethod(CR4GuiManager)
function TravelerPlannerCheckpointApply() : string
{
    var game : CR4Game;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var checkpoint : TravelerPlannerCheckpointState;
    var pair : TravelerManualSelectionPair;
    var pairs : array<TravelerManualSelectionPair>;
    var epoch, revision, i : int;
    game = theGame;
    if (!game) return "no_session";
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (!checkpoint.success) return checkpoint.reason;
    epoch = travelerManualSelectionEpoch;
    revision = travelerManualSelectionRevision;
    if (epoch >= 2147483647 || revision >= 2147483647) return "revision_exhausted";
    if (game.GetGuiManager() != this) return "foreign_gui";
    world = game.GetWorld();
    journal = game.GetJournalManager();
    if (!world || !journal) return "no_native_context";
    for (i = 0; i < checkpoint.stops.Size(); i += 1)
    {
        pair.questId = checkpoint.stops[i].questId;
        pair.objectiveId = checkpoint.stops[i].objectiveId;
        pairs.PushBack(pair);
    }
    if (!game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision) || epoch != travelerManualSelectionEpoch || revision != travelerManualSelectionRevision) return "context_changed";
    // Pure-field commit. No native progress or checkpoint completion is copied.
    if (travelerManualSelectionActive && travelerPlannerAppliedLoadSerial == checkpoint.loadSerial && travelerPlannerAppliedRevision == checkpoint.revision && travelerManualSelectionWorld == world && travelerManualSelectionJournal == journal) return "already_applied";
    travelerManualSelectionPairs = pairs;
    travelerManualSelectionEpoch += 1;
    travelerManualSelectionRevision += 1;
    travelerManualSelectionActive = checkpoint.initialized;
    travelerManualSelectionWorld = world;
    travelerManualSelectionJournal = journal;
    travelerPlannerAppliedLoadSerial = checkpoint.loadSerial;
    travelerPlannerAppliedRevision = checkpoint.revision;
    return "";
}
@addMethod(CR4GuiManager)
function TravelerPlannerCheckpointCaptureCurrent(epoch : int, revision : int) : bool
{
    if (!travelerManualSelectionWorld || !travelerManualSelectionJournal) return false;
    return travelerManualSelectionActive && travelerManualSelectionEpoch == epoch && travelerManualSelectionRevision == revision;
}
@addMethod(CR4GuiManager)
function TravelerPlannerCheckpointCaptureNativeCurrent(game : CR4Game, epoch : int, revision : int) : bool
{
    var world : CWorld;
    var journal : CWitcherJournalManager;
    if (!game || !TravelerPlannerCheckpointCaptureCurrent(epoch, revision)) return false;
    world = travelerManualSelectionWorld;
    journal = travelerManualSelectionJournal;
    if (game.GetGuiManager() != this || game.GetWorld() != world || game.GetJournalManager() != journal) return false;
    return TravelerPlannerCheckpointCaptureCurrent(epoch, revision) && travelerManualSelectionWorld == world && travelerManualSelectionJournal == journal;
}
@addMethod(CR4GuiManager)
function TravelerPlannerCheckpointCapture(token : int, explicitBegin : bool) : string
{
    var game : CR4Game;
    var candidates : array<TravelerPlannerSavedStop>;
    var pair : TravelerPlannerSavedStop;
    var epoch, revision, loadSerial, i : int;
    game = theGame;
    if (!game) return "no_session";
    epoch = travelerManualSelectionEpoch;
    revision = travelerManualSelectionRevision;
    loadSerial = game.TravelerPlannerCheckpointGetLoadSerial();
    if (game.GetGuiManager() != this || !travelerManualSelectionActive || !travelerManualSelectionWorld || !travelerManualSelectionJournal) return "selection_not_current";
    if (game.GetWorld() != travelerManualSelectionWorld || game.GetJournalManager() != travelerManualSelectionJournal) return "native_context_changed";
    for (i = 0; i < travelerManualSelectionPairs.Size() && i <= 64; i += 1)
    {
        pair.questId = travelerManualSelectionPairs[i].questId;
        pair.objectiveId = travelerManualSelectionPairs[i].objectiveId;
        candidates.PushBack(pair);
    }
    if (epoch != travelerManualSelectionEpoch || revision != travelerManualSelectionRevision) return "selection_changed";
    return game.TravelerPlannerCheckpointCommit(candidates, loadSerial, token, explicitBegin, this, epoch, revision);
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointCommit(stops : array<TravelerPlannerSavedStop>, loadSerial : int, token : int, explicitBegin : bool, gui : CR4GuiManager, selectionEpoch : int, selectionRevision : int) : string
{
    var reason : string;
    var savedRevision : int;
    var currentNewGamePlus : bool;
    if (token <= 0 || !TravelerPlannerCheckpointCurrent(loadSerial, travelerPlannerCheckpointRevision)) return "session_not_ready";
    savedRevision = travelerPlannerCheckpointRevision;
    reason = traveler_planner_saved_stops_valid(stops);
    if (reason != "") return reason;
    if (travelerPlannerCheckpointRevision >= 2147483647) return "revision_exhausted";
    if (travelerPlannerCheckpointModeBoundary && !explicitBegin) return "mode_boundary_requires_new_list";
    if (travelerPlannerCheckpointSchema != 0)
    {
        reason = TravelerPlannerCheckpointValidate();
        if (reason != "") return reason;
    }
    currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
    if (!TravelerPlannerCheckpointCurrent(loadSerial, savedRevision)) return "context_changed";
    if (!gui || !gui.TravelerPlannerCheckpointCaptureNativeCurrent(this, selectionEpoch, selectionRevision)) return "selection_changed";
    if (!TravelerPlannerCheckpointCurrent(loadSerial, savedRevision)) return "context_changed";
    if (!gui.TravelerPlannerCheckpointCaptureCurrent(selectionEpoch, selectionRevision)) return "selection_changed";
    if (travelerPlannerCheckpointModeBoundary)
    {
        if (stops.Size() != 0) return "mode_boundary_requires_new_list";
        TravelerPlannerCheckpointResetOwned();
        travelerPlannerCheckpointRevision = savedRevision;
        travelerPlannerCheckpointModeBoundary = false;
    }
    if (travelerPlannerCheckpointSchema == 0) travelerPlannerCheckpointPreferences = traveler_planner_run_preferences_default();
    travelerPlannerCheckpointStops = stops;
    travelerPlannerCheckpointSchema = 1;
    travelerPlannerCheckpointManualInitialized = true;
    travelerPlannerCheckpointRevision += 1;
    travelerPlannerCheckpointNewGamePlus = currentNewGamePlus;
    return "";
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointAssociate(runKey : string, branchKey : string, loadSerial : int, revision : int, token : int) : string
{
    var reason : string;
    var currentNewGamePlus : bool;
    if (token <= 0 || !TravelerPlannerCheckpointCurrent(loadSerial, revision)) reason = "stale_context";
    if (reason == "") reason = TravelerPlannerCheckpointValidate();
    if (reason == "uninitialized") reason = "";
    if (reason == "" && travelerPlannerCheckpointModeBoundary) reason = "mode_boundary_requires_new_list";
    if (reason == "" && (StrLen(runKey) < 1 || StrLen(runKey) > 96 || StrLen(branchKey) < 1 || StrLen(branchKey) > 96)) reason = "invalid_association";
    if (reason == "" && travelerPlannerCheckpointRevision >= 2147483647) reason = "revision_exhausted";
    if (reason == "")
    {
        currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
        if (!TravelerPlannerCheckpointCurrent(loadSerial, revision)) reason = "context_changed";
    }
    if (reason == "")
    {
        if (travelerPlannerCheckpointSchema == 0) travelerPlannerCheckpointPreferences = traveler_planner_run_preferences_default();
        travelerPlannerCheckpointSchema = 1;
        travelerPlannerCheckpointNewGamePlus = currentNewGamePlus;
        travelerPlannerCheckpointRunKey = runKey;
        travelerPlannerCheckpointBranchKey = branchKey;
        travelerPlannerCheckpointRevision += 1;
    }
    TravelerPlannerCheckpointReceipt("associate", token, reason);
    return reason;
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointSetPreferences(value : TravelerPlannerRunPreferences, loadSerial : int, revision : int, token : int) : string
{
    var reason : string;
    var currentNewGamePlus : bool;
    if (token <= 0 || !TravelerPlannerCheckpointCurrent(loadSerial, revision)) reason = "stale_context";
    if (reason == "") reason = TravelerPlannerCheckpointValidate();
    if (reason == "uninitialized") reason = "";
    if (reason == "" && travelerPlannerCheckpointModeBoundary) reason = "mode_boundary_requires_new_list";
    if (reason == "" && !traveler_planner_run_preferences_valid(value)) reason = "invalid_preferences";
    if (reason == "" && travelerPlannerCheckpointRevision >= 2147483647) reason = "revision_exhausted";
    if (reason == "")
    {
        currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
        if (!TravelerPlannerCheckpointCurrent(loadSerial, revision)) reason = "context_changed";
    }
    if (reason == "")
    {
        travelerPlannerCheckpointPreferences = value;
        travelerPlannerCheckpointSchema = 1;
        travelerPlannerCheckpointNewGamePlus = currentNewGamePlus;
        travelerPlannerCheckpointRevision += 1;
    }
    TravelerPlannerCheckpointReceipt("preferences", token, reason);
    return reason;
}
@wrapMethod(CR4Game)
function OnGameStarting(restored : bool) : void
{
    travelerPlannerCheckpointReady = false;
    travelerPlannerCheckpointModeBoundary = false;
    if (travelerPlannerCheckpointLoadSerial < 2147483647) travelerPlannerCheckpointLoadSerial += 1;
    if (!restored) TravelerPlannerCheckpointResetOwned();
    wrappedMethod(restored);
    TravelerPlannerCheckpointReceipt("starting", 0, "");
}
@wrapMethod(CR4Game)
function OnGameStarted(restored : bool) : void
{
    var gui : CR4GuiManager;
    var reason : string;
    var loadSerial, revision : int;
    var currentNewGamePlus : bool;
    loadSerial = travelerPlannerCheckpointLoadSerial;
    revision = travelerPlannerCheckpointRevision;
    wrappedMethod(restored);
    if (theGame == this && loadSerial > 0 && loadSerial < 2147483647 && loadSerial == travelerPlannerCheckpointLoadSerial && revision == travelerPlannerCheckpointRevision)
    {
        currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
        if (theGame == this && loadSerial == travelerPlannerCheckpointLoadSerial && revision == travelerPlannerCheckpointRevision)
        {
            travelerPlannerCheckpointModeBoundary = travelerPlannerCheckpointSchema == 1 && travelerPlannerCheckpointNewGamePlus != currentNewGamePlus;
            travelerPlannerCheckpointReady = true;
            gui = GetGuiManager();
            if (!TravelerPlannerCheckpointCurrent(loadSerial, revision)) reason = "context_changed";
            else if (gui) reason = gui.TravelerPlannerCheckpointApply();
            else reason = "no_gui";
            TravelerPlannerCheckpointReceipt("started_restore", 0, reason);
        }
        else TravelerPlannerCheckpointReceipt("started_rejected", 0, "context_changed");
    }
    else TravelerPlannerCheckpointReceipt("started_rejected", 0, "load_serial_exhausted_or_changed");
}
@wrapMethod(CR4Game)
function OnGameEnded() : void
{
    travelerPlannerCheckpointReady = false;
    wrappedMethod();
    TravelerPlannerCheckpointReceipt("ended", 0, "");
}
@wrapMethod(CR4GuiManager)
function OnGameStart(newOrRestored : bool) : void
{
    var reason : string;
    wrappedMethod(newOrRestored);
    reason = TravelerPlannerCheckpointApply();
    if (theGame) theGame.TravelerPlannerCheckpointReceipt("gui_restore", 0, reason);
}
@wrapMethod(CR4GuiManager)
function OnWorldStart(newOrRestored : bool) : void
{
    var reason : string;
    wrappedMethod(newOrRestored);
    reason = TravelerPlannerCheckpointApply();
    if (theGame) theGame.TravelerPlannerCheckpointReceipt("world_restore", 0, reason);
}
// Integrate with existing public store operations, not GUI controls. Preserve
// their original result for all callers; capture failures are explicit receipts
// and never claim that a successfully changed transient list reached disk.
@wrapMethod(CR4GuiManager)
function TravelerManualSelectionBeginEmpty(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, optional bridgeContext : string) : string
{
    var result, captureReason : string;
    result = wrappedMethod(mapMenu, owner, generation, epoch, revision, token, bridgeContext);
    if (result == "") captureReason = TravelerPlannerCheckpointCapture(token, true);
    else captureReason = "store_rejected";
    if (theGame) theGame.TravelerPlannerCheckpointReceipt("capture_begin", token, captureReason);
    return result;
}
@wrapMethod(CR4GuiManager)
function TravelerManualSelectionAdd(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, questId : string, objectiveId : string, optional bridgeContext : string) : string
{
    var result, captureReason : string;
    result = wrappedMethod(mapMenu, owner, generation, epoch, revision, token, questId, objectiveId, bridgeContext);
    if (result == "") captureReason = TravelerPlannerCheckpointCapture(token, false);
    else captureReason = "store_rejected";
    if (theGame) theGame.TravelerPlannerCheckpointReceipt("capture_add", token, captureReason);
    return result;
}
@wrapMethod(CR4GuiManager)
function TravelerManualSelectionRemove(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, questId : string, objectiveId : string, optional bridgeContext : string) : string
{
    var result, captureReason : string;
    result = wrappedMethod(mapMenu, owner, generation, epoch, revision, token, questId, objectiveId, bridgeContext);
    if (result == "") captureReason = TravelerPlannerCheckpointCapture(token, false);
    else captureReason = "store_rejected";
    if (theGame) theGame.TravelerPlannerCheckpointReceipt("capture_remove", token, captureReason);
    return result;
}
@wrapMethod(CR4GuiManager)
function TravelerManualSelectionMove(mapMenu : CR4MapMenu, owner : string, generation : int, epoch : int, revision : int, token : int, questId : string, objectiveId : string, target : int, optional bridgeContext : string) : string
{
    var result, captureReason : string;
    result = wrappedMethod(mapMenu, owner, generation, epoch, revision, token, questId, objectiveId, target, bridgeContext);
    if (result == "") captureReason = TravelerPlannerCheckpointCapture(token, false);
    else captureReason = "store_rejected";
    if (theGame) theGame.TravelerPlannerCheckpointReceipt("capture_move", token, captureReason);
    return result;
}

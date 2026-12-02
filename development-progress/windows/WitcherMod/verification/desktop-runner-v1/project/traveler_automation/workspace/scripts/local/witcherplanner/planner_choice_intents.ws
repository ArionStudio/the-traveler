// Planned intent is owned save metadata. It never records an actual choice,
// changes a fact, acquires content, creates a run/branch, or saves the game.
struct TravelerPlannerChoiceIntent
{
    saved var decisionId : string;
    saved var optionId : string;
}
struct TravelerPlannerChoiceIntentParse
{
    var valid : bool;
    var intents : array<TravelerPlannerChoiceIntent>;
}
@addField(CR4Game)
private saved var travelerPlannerChoiceIntents : array<TravelerPlannerChoiceIntent>;

// Static graph candidates alone do not establish a runtime mapping. The
// production admission gate stays closed until the paired native proof exists.
function TravelerPlannerChoiceOptionVerified(decisionId : string, optionId : string) : bool
{ return false; }
// Canonical choice IDs use ASCII so Flash UTF-16 and native StrLen count the
// same units. Localized player text is kept outside this identifier payload.
function TravelerPlannerChoiceIdentity(value : string) : bool
{
    var i : int;
    if (StrLen(value) < 1 || StrLen(value) > 128) return false;
    for (i = 0; i < StrLen(value); i += 1)
        if (StrFindFirst("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:-", StrMid(value, i, 1)) < 0) return false;
    return true;
}
function TravelerPlannerChoiceIntentsValid(intents : array<TravelerPlannerChoiceIntent>) : bool
{
    var i, j : int;
    if (intents.Size() > 32) return false;
    for (i = 0; i < intents.Size(); i += 1)
    {
        if (!TravelerPlannerChoiceIdentity(intents[i].decisionId) || !TravelerPlannerChoiceIdentity(intents[i].optionId)) return false;
        for (j = 0; j < i; j += 1) if (intents[i].decisionId == intents[j].decisionId) return false;
    }
    return true;
}
function TravelerPlannerChoiceIntentsPack(intents : array<TravelerPlannerChoiceIntent>) : string
{
    var result : string;
    var i : int;
    result = TravelerLibraryPack("1") + TravelerLibraryPack(IntToString(intents.Size()));
    for (i = 0; i < intents.Size(); i += 1) result += TravelerLibraryPack(intents[i].decisionId) + TravelerLibraryPack(intents[i].optionId);
    return result;
}
function TravelerPlannerChoiceIntentsParse(text : string) : TravelerPlannerChoiceIntentParse
{
    var result : TravelerPlannerChoiceIntentParse;
    var item : TravelerPlannerChoiceIntent;
    var field : string;
    var i, count : int;
    if (StrLen(text) > 9000 || !TravelerLibraryTake(text, 1, field) || field != "1" || !TravelerBranchPlanTakeInt(text, 32, count)) return result;
    for (i = 0; i < count; i += 1)
    {
        if (!TravelerLibraryTake(text, 128, item.decisionId) || !TravelerLibraryTake(text, 128, item.optionId)) return result;
        result.intents.PushBack(item);
    }
    result.valid = text == "" && TravelerPlannerChoiceIntentsValid(result.intents);
    return result;
}
@addMethod(CR4Game)
function TravelerPlannerChoiceIntentsRead() : string
{
    if (!TravelerPlannerChoiceIntentsValid(travelerPlannerChoiceIntents)) return "";
    return TravelerPlannerChoiceIntentsPack(travelerPlannerChoiceIntents);
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointApplyChoiceIntentsFromMap(value : array<TravelerPlannerChoiceIntent>, loadSerial : int, revision : int, token : int, menu : CR4MapMenu) : string
{
    var reason : string;
    var currentNewGamePlus : bool;
    var i : int;
    if (token <= 0 || !TravelerPlannerCheckpointCurrent(loadSerial, revision)) return "stale_checkpoint";
    reason = TravelerPlannerCheckpointValidate();
    if (reason == "uninitialized") reason = "";
    if (reason != "") return reason;
    if (travelerPlannerCheckpointModeBoundary) return "mode_boundary_requires_new_list";
    if (!TravelerPlannerChoiceIntentsValid(value)) return "invalid_choice_intents";
    for (i = 0; i < value.Size(); i += 1)
        if (!TravelerPlannerChoiceOptionVerified(value[i].decisionId, value[i].optionId)) return "choice_mapping_unavailable";
    if (travelerPlannerCheckpointRevision >= 2147483647) return "revision_exhausted";
    currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
    if (!menu || !menu.TravelerChoiceIntentsNativeCurrent(token, this) || !TravelerPlannerCheckpointCurrent(loadSerial, revision)) return "context_changed";
    if (travelerPlannerCheckpointSchema == 0) travelerPlannerCheckpointPreferences = traveler_planner_run_preferences_default();
    travelerPlannerChoiceIntents = value;
    travelerPlannerCheckpointSchema = 1;
    travelerPlannerCheckpointNewGamePlus = currentNewGamePlus;
    travelerPlannerCheckpointRevision += 1;
    return "";
}

@addField(CR4MapMenu)
private var travelerChoiceIntentsLastRequest : int;
@addField(CR4MapMenu)
private var travelerChoiceIntentsReadRequest : int;
@addField(CR4MapMenu)
private var travelerChoiceIntentsReadLoad : int;
@addField(CR4MapMenu)
private var travelerChoiceIntentsReadRevision : int;
@addField(CR4MapMenu)
private var travelerChoiceIntentsReadOwner : string;
@addField(CR4MapMenu)
private var travelerChoiceIntentsReadGeneration : int;
@addField(CR4MapMenu)
private var travelerChoiceIntentsReadReady : bool;
@addField(CR4MapMenu)
private var travelerChoiceIntentsActive : bool;
@addField(CR4MapMenu)
private var travelerChoiceIntentsOwner : string;
@addField(CR4MapMenu)
private var travelerChoiceIntentsGeneration : int;

@addMethod(CR4MapMenu)
function TravelerChoiceIntentsIntentCurrent(requestId : int) : bool
{
    return requestId > 0 && travelerChoiceIntentsActive && travelerChoiceIntentsLastRequest == requestId &&
        travelerJournalBrowserActive && travelerChoiceIntentsOwner == travelerJournalBrowserOwner &&
        travelerChoiceIntentsGeneration > 0 && travelerChoiceIntentsGeneration == travelerJournalBrowserGeneration;
}
@addMethod(CR4MapMenu)
function TravelerChoiceIntentsNativeCurrent(requestId : int, game : CR4Game) : bool
{
    var gui : CR4GuiManager;
    var journal : CWitcherJournalManager;
    var world : CWorld;
    var menu : CR4Menu;
    var i : int;
    if (!TravelerChoiceIntentsIntentCurrent(requestId) || !game || theGame != game || !thePlayer) return false;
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
    return i < 8 && menu == this && theGame == game && TravelerChoiceIntentsIntentCurrent(requestId) && m_menuState == 'GlobalMap' && m_configUICalled;
}
@addMethod(CR4MapMenu)
function TravelerChoiceIntentsReserve(requestId : int, owner : string, generation : int) : bool
{
    if (requestId <= 0 || requestId <= travelerChoiceIntentsLastRequest || !travelerJournalBrowserActive || owner != travelerJournalBrowserOwner || generation <= 0 || generation != travelerJournalBrowserGeneration) return false;
    travelerChoiceIntentsLastRequest = requestId;
    travelerChoiceIntentsOwner = owner;
    travelerChoiceIntentsGeneration = generation;
    travelerChoiceIntentsActive = true;
    return TravelerChoiceIntentsNativeCurrent(requestId, theGame);
}
@addMethod(CR4MapMenu)
event OnPlannerCancelChoiceIntents(requestId : int, owner : string, generation : int) : void
{
    if (requestId == travelerChoiceIntentsLastRequest && owner == travelerChoiceIntentsOwner && generation == travelerChoiceIntentsGeneration)
    {
        travelerChoiceIntentsActive = false;
        travelerChoiceIntentsReadReady = false;
    }
}
@addMethod(CR4MapMenu)
function TravelerChoiceIntentsPublish(requestId : int, kind : string, reason : string, applied : bool, checkpoint : TravelerPlannerCheckpointState, game : CR4Game) : void
{
    var storage : CScriptedFlashValueStorage;
    var envelope : CScriptedFlashObject;
    if (!TravelerChoiceIntentsNativeCurrent(requestId, game)) return;
    storage = GetMenuFlashValueStorage();
    if (!storage) return;
    envelope = storage.CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1);
    envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("kind", kind);
    envelope.SetMemberFlashString("owner", travelerChoiceIntentsOwner);
    envelope.SetMemberFlashInt("bindingGeneration", travelerChoiceIntentsGeneration);
    envelope.SetMemberFlashBool("success", reason == "" && checkpoint.success);
    envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashBool("applied", applied);
    envelope.SetMemberFlashInt("checkpointLoadSerial", checkpoint.loadSerial);
    envelope.SetMemberFlashInt("checkpointRevision", checkpoint.revision);
    if (reason == "" && checkpoint.success)
        envelope.SetMemberFlashString("payload", game.TravelerPlannerChoiceIntentsRead());
    if (!TravelerChoiceIntentsNativeCurrent(requestId, game) || !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) return;
    // Complete the in-flight latch before synchronous publication. A new request
    // started by the receiver must never be overwritten by this continuation.
    travelerChoiceIntentsActive = false;
    LogChannel('TheTravelerProbe', "TRAVELER_CHOICE_INTENTS|stage=published|request=" + requestId + "|kind=" + kind + "|reason=" + reason + "|applied=" + applied + "|revision=" + checkpoint.revision + "|disk_durability=unverified");
    storage.SetFlashObject("map.planner.choice.intents", envelope);
}
@addMethod(CR4MapMenu)
event OnPlannerReadChoiceIntents(requestId : int, owner : string, generation : int) : void
{
    var game : CR4Game;
    var checkpoint : TravelerPlannerCheckpointState;
    if (!TravelerChoiceIntentsReserve(requestId, owner, generation)) return false;
    travelerChoiceIntentsReadReady = false;
    game = theGame;
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (!TravelerChoiceIntentsNativeCurrent(requestId, game) || !game.TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) return false;
    if (checkpoint.success)
    {
        travelerChoiceIntentsReadRequest = requestId;
        travelerChoiceIntentsReadOwner = owner;
        travelerChoiceIntentsReadGeneration = generation;
        travelerChoiceIntentsReadLoad = checkpoint.loadSerial;
        travelerChoiceIntentsReadRevision = checkpoint.revision;
        travelerChoiceIntentsReadReady = true;
    }
    TravelerChoiceIntentsPublish(requestId, "read", checkpoint.reason, false, checkpoint, game);
}
@addMethod(CR4MapMenu)
event OnPlannerApplyChoiceIntents(requestId : int, owner : string, generation : int, readRequestId : int, expectedLoad : int, expectedRevision : int, payload : string) : void
{
    var game : CR4Game;
    var parsed : TravelerPlannerChoiceIntentParse;
    var checkpoint : TravelerPlannerCheckpointState;
    var reason : string;
    var applied : bool;
    if (!TravelerChoiceIntentsReserve(requestId, owner, generation)) return false;
    game = theGame;
    if (!travelerChoiceIntentsReadReady || owner != travelerChoiceIntentsReadOwner || generation != travelerChoiceIntentsReadGeneration || readRequestId != travelerChoiceIntentsReadRequest || expectedLoad != travelerChoiceIntentsReadLoad || expectedRevision != travelerChoiceIntentsReadRevision) reason = "read_snapshot_mismatch";
    // Consume the draft's native authority before parsing or native getters.
    travelerChoiceIntentsReadReady = false;
    parsed = TravelerPlannerChoiceIntentsParse(payload);
    if (reason == "" && !parsed.valid) reason = "invalid_choice_intents";
    if (reason == "" && !TravelerChoiceIntentsNativeCurrent(requestId, game)) return false;
    if (reason == "") reason = game.TravelerPlannerCheckpointApplyChoiceIntentsFromMap(parsed.intents, expectedLoad, expectedRevision, requestId, this);
    applied = reason == "";
    if (!TravelerChoiceIntentsNativeCurrent(requestId, game)) return false;
    checkpoint = game.TravelerPlannerCheckpointRead();
    if (reason == "" && !checkpoint.success) reason = "readback_unavailable";
    TravelerChoiceIntentsPublish(requestId, "apply", reason, applied, checkpoint, game);
}

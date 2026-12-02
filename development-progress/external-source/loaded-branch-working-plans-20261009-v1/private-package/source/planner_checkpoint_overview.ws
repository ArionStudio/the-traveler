// Product loaded-checkpoint metadata. Grouping is explicit user metadata, not
// verified ancestry or a consequential-history branch detector. Saved fields
// use CR4Game's normal save serialization; this module never SaveGame/LoadGame,
// unlocks saves, copies bytes, edits progress or writes shared preferences.
struct TravelerPlannerCheckpointOverview
{
    var success, associationAssigned, initialized : bool;
    var reason, runName, branchName, checkpointTitle, checkpointNote : string;
    var loadSerial, checkpointRevision, stopCount, nativeSavePhase, nativeSaveRevision : int;
}
@addField(CR4Game)
private saved var travelerPlannerCheckpointLabelSchema : int;
@addField(CR4Game)
private saved var travelerPlannerCheckpointTitle : string;
@addField(CR4Game)
private saved var travelerPlannerCheckpointNote : string;
@addField(CR4Game)
private var travelerPlannerCheckpointSavePhase : int;
@addField(CR4Game)
private var travelerPlannerCheckpointSaveLoad : int;
@addField(CR4Game)
private var travelerPlannerCheckpointSaveRevision : int;
@addField(CR4Game)
private var travelerPlannerCheckpointSaveType : ESaveGameType;

function traveler_planner_checkpoint_labels_valid(runName : string, branchName : string, title : string, note : string) : bool
{
    return StrLen(runName) <= 96 && StrLen(branchName) <= 96 && ((runName == "") == (branchName == "")) && StrLen(title) <= 160 && StrLen(note) <= 2048;
}
@wrapMethod(CR4Game)
function TravelerPlannerCheckpointResetOwned() : void
{
    wrappedMethod();
    travelerPlannerCheckpointLabelSchema = 0;
    travelerPlannerCheckpointTitle = ""; travelerPlannerCheckpointNote = "";
    travelerPlannerCheckpointSavePhase = 0;
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointOverviewRead() : TravelerPlannerCheckpointOverview
{
    var result : TravelerPlannerCheckpointOverview;
    var checkpoint : TravelerPlannerCheckpointState;
    if (theGame != this) { result.reason = "context_changed"; return result; }
    checkpoint = TravelerPlannerCheckpointRead();
    result.loadSerial = checkpoint.loadSerial; result.checkpointRevision = checkpoint.revision;
    if (!checkpoint.success) { result.reason = checkpoint.reason; return result; }
    if (travelerPlannerCheckpointLabelSchema != 0 && travelerPlannerCheckpointLabelSchema != 1) result.reason = "unsupported_label_schema";
    else if (travelerPlannerCheckpointLabelSchema == 0 && (travelerPlannerCheckpointTitle != "" || travelerPlannerCheckpointNote != "")) result.reason = "uninitialized_labels";
    else if (!traveler_planner_checkpoint_labels_valid(checkpoint.runKey, checkpoint.branchKey, travelerPlannerCheckpointTitle, travelerPlannerCheckpointNote)) result.reason = "invalid_labels";
    if (result.reason != "") return result;
    result.runName = checkpoint.runKey; result.branchName = checkpoint.branchKey;
    result.associationAssigned = checkpoint.associationAssigned; result.initialized = checkpoint.initialized;
    result.stopCount = checkpoint.stops.Size();
    result.checkpointTitle = travelerPlannerCheckpointTitle; result.checkpointNote = travelerPlannerCheckpointNote;
    if (travelerPlannerCheckpointSaveLoad == checkpoint.loadSerial)
    {
        result.nativeSavePhase = travelerPlannerCheckpointSavePhase;
        result.nativeSaveRevision = travelerPlannerCheckpointSaveRevision;
    }
    if (!TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision) || theGame != this) { result.reason = "context_changed"; return result; }
    result.success = true;
    return result;
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointOverviewApply(mapMenu : CR4MapMenu, requestId : int, loadSerial : int, revision : int, runName : string, branchName : string, title : string, note : string, unassignConfirmed : bool) : string
{
    var checkpoint : TravelerPlannerCheckpointState;
    var currentNewGamePlus : bool;
    checkpoint = TravelerPlannerCheckpointRead();
    if (!checkpoint.success) return checkpoint.reason;
    if (!TravelerPlannerCheckpointCurrent(loadSerial, revision)) return "stale_checkpoint";
    if (!traveler_planner_checkpoint_labels_valid(runName, branchName, title, note)) return "invalid_labels";
    if (checkpoint.associationAssigned && runName == "" && !unassignConfirmed) return "unassign_confirmation_required";
    if (revision >= 2147483647) return "revision_exhausted";
    if (!mapMenu || !mapMenu.TravelerCheckpointOverviewNativeCurrent(requestId, this)) return "stale_intent";
    currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
    if (!mapMenu.TravelerCheckpointOverviewNativeCurrent(requestId, this)) return "stale_intent";
    if (theGame != this || !TravelerPlannerCheckpointCurrent(loadSerial, revision) || !mapMenu.TravelerCheckpointOverviewIntentCurrent(requestId)) return "context_changed";
    if (travelerPlannerCheckpointSchema == 1 && currentNewGamePlus != travelerPlannerCheckpointNewGamePlus) return "mode_boundary_requires_new_list";
    // User-entered names are exact explicit grouping keys; no GUID/run-ID or
    // ancestry is inferred. Labels describe this checkpoint only, not a later
    // native filename, decision or byte-verified Before-decision checkpoint.
    if (travelerPlannerCheckpointSchema == 0) travelerPlannerCheckpointPreferences = traveler_planner_run_preferences_default();
    travelerPlannerCheckpointSchema = 1; travelerPlannerCheckpointNewGamePlus = currentNewGamePlus;
    if (runName == "") TravelerPlannerGroupReset();
    travelerPlannerCheckpointRunKey = runName; travelerPlannerCheckpointBranchKey = branchName;
    travelerPlannerCheckpointTitle = title; travelerPlannerCheckpointNote = note; travelerPlannerCheckpointLabelSchema = 1;
    travelerPlannerCheckpointRevision += 1;
    return "";
}
// Observational callbacks never identify a save by filename/type/time. Phase2
// means only native success was observed for the unchanged captured revision;
// it is not byte identity, label attachment or a disk durability certificate.
@wrapMethod(CR4Game)
function OnSaveStarted(type : ESaveGameType)
{
    if (theGame == this && travelerPlannerCheckpointReady)
    {
        if (travelerPlannerCheckpointSavePhase == 1) travelerPlannerCheckpointSavePhase = 4;
        else
        {
            travelerPlannerCheckpointSavePhase = 1; travelerPlannerCheckpointSaveType = type;
            travelerPlannerCheckpointSaveLoad = travelerPlannerCheckpointLoadSerial;
            travelerPlannerCheckpointSaveRevision = travelerPlannerCheckpointRevision;
        }
    }
    wrappedMethod(type);
}
@wrapMethod(CR4Game)
function OnSaveCompleted(type : ESaveGameType, succeeded : bool)
{
    if (theGame == this && travelerPlannerCheckpointSavePhase == 1)
    {
        if (!TravelerPlannerCheckpointCurrent(travelerPlannerCheckpointSaveLoad, travelerPlannerCheckpointSaveRevision) || type != travelerPlannerCheckpointSaveType) travelerPlannerCheckpointSavePhase = 4;
        else if (succeeded) travelerPlannerCheckpointSavePhase = 2;
        else travelerPlannerCheckpointSavePhase = 3;
    }
    wrappedMethod(type, succeeded);
}
@addField(CR4MapMenu)
private var travelerCheckpointOverviewRequest : int;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewOwner : string;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewGeneration : int;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewActive : bool;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewReadRequest : int;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewReadLoad : int;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewReadRevision : int;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewReadReady : bool;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewReadOwner : string;
@addField(CR4MapMenu)
private var travelerCheckpointOverviewReadGeneration : int;
@addMethod(CR4MapMenu)
function TravelerCheckpointOverviewIntentCurrent(requestId : int) : bool
{
    return requestId > 0 && travelerCheckpointOverviewActive && travelerCheckpointOverviewRequest == requestId && travelerJournalBrowserActive && travelerCheckpointOverviewOwner == travelerJournalBrowserOwner && travelerCheckpointOverviewGeneration == travelerJournalBrowserGeneration;
}
@addMethod(CR4MapMenu)
function TravelerCheckpointOverviewNativeCurrent(requestId : int, game : CR4Game) : bool
{
    var gui : CR4GuiManager;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var menu : CR4Menu;
    var i : int;
    if (!game || theGame != game || !TravelerCheckpointOverviewIntentCurrent(requestId)) return false;
    gui = game.GetGuiManager(); world = game.GetWorld(); journal = game.GetJournalManager();
    if (!gui || !world || !journal || gui != travelerJournalBrowserGUI || world != travelerJournalBrowserWorld || journal != travelerJournalBrowserJournal) return false;
    menu = gui.GetRootMenu();
    for (i = 0; i < 8 && menu; i += 1) { if (menu == this) break; menu = (CR4Menu)menu.GetSubMenu(); }
    if (game.GetGuiManager() != gui || game.GetWorld() != world || game.GetJournalManager() != journal) return false;
    return i < 8 && menu == this && theGame == game && TravelerCheckpointOverviewIntentCurrent(requestId) && m_menuState == 'GlobalMap' && m_configUICalled;
}
@addMethod(CR4MapMenu)
function TravelerCheckpointOverviewReserve(requestId : int, owner : string, generation : int) : bool
{
    if (requestId <= 0 || requestId <= travelerCheckpointOverviewRequest || !travelerJournalBrowserActive || owner != travelerJournalBrowserOwner || generation <= 0 || generation != travelerJournalBrowserGeneration) return false;
    travelerCheckpointOverviewRequest = requestId; travelerCheckpointOverviewOwner = owner; travelerCheckpointOverviewGeneration = generation; travelerCheckpointOverviewActive = true;
    return TravelerCheckpointOverviewNativeCurrent(requestId, theGame) && TravelerCheckpointOverviewIntentCurrent(requestId);
}
@addMethod(CR4MapMenu)
function TravelerCheckpointOverviewPublish(requestId : int, kind : string, reason : string, applied : bool, overview : TravelerPlannerCheckpointOverview, game : CR4Game, optional field : string, optional text : string) : void
{
    var storage : CScriptedFlashValueStorage;
    var envelope : CScriptedFlashObject;
    if (!TravelerCheckpointOverviewNativeCurrent(requestId, game)) return;
    storage = GetMenuFlashValueStorage(); if (!storage) return;
    envelope = storage.CreateTempFlashObject();
    envelope.SetMemberFlashInt("schemaVersion", 1); envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("owner", travelerCheckpointOverviewOwner); envelope.SetMemberFlashInt("bindingGeneration", travelerCheckpointOverviewGeneration);
    envelope.SetMemberFlashString("kind", kind); envelope.SetMemberFlashBool("success", reason == "" && overview.success);
    envelope.SetMemberFlashString("reason", reason); envelope.SetMemberFlashBool("applied", applied);
    envelope.SetMemberFlashInt("loadSerial", overview.loadSerial); envelope.SetMemberFlashInt("checkpointRevision", overview.checkpointRevision);
    if (reason == "" && overview.success)
    {
        envelope.SetMemberFlashBool("associationAssigned", overview.associationAssigned); envelope.SetMemberFlashBool("initialized", overview.initialized); envelope.SetMemberFlashInt("stopCount", overview.stopCount);
        envelope.SetMemberFlashString("runName", overview.runName); envelope.SetMemberFlashString("branchName", overview.branchName);
        envelope.SetMemberFlashString("checkpointTitle", overview.checkpointTitle); envelope.SetMemberFlashString("checkpointNote", overview.checkpointNote);
        envelope.SetMemberFlashInt("nativeSavePhase", overview.nativeSavePhase); envelope.SetMemberFlashInt("nativeSaveRevision", overview.nativeSaveRevision);
    }
    if (kind == "text") { envelope.SetMemberFlashString("field", field); envelope.SetMemberFlashString("text", text); }
    // Constructing the Flash object may reenter. Retire before publication so
    // matching AS callbacks cannot recursively cancel a completed operation.
    if (!TravelerCheckpointOverviewNativeCurrent(requestId, game) || !game.TravelerPlannerCheckpointCurrent(overview.loadSerial, overview.checkpointRevision) || theGame != game || !TravelerCheckpointOverviewIntentCurrent(requestId)) return;
    travelerCheckpointOverviewActive = false;
    storage.SetFlashObject("map.planner.checkpoint.overview", envelope);
}
@addMethod(CR4MapMenu)
event OnPlannerReadCheckpointOverview(requestId : int, owner : string, generation : int) : void
{
    var game : CR4Game;
    var overview : TravelerPlannerCheckpointOverview;
    if (!TravelerCheckpointOverviewReserve(requestId, owner, generation)) return false;
    travelerCheckpointOverviewReadReady = false;
    game = theGame; overview = game.TravelerPlannerCheckpointOverviewRead();
    if (!TravelerCheckpointOverviewNativeCurrent(requestId, game)) return false;
    if (overview.success && game.TravelerPlannerCheckpointCurrent(overview.loadSerial, overview.checkpointRevision))
    {
        travelerCheckpointOverviewReadOwner = owner; travelerCheckpointOverviewReadGeneration = generation; travelerCheckpointOverviewReadRequest = requestId; travelerCheckpointOverviewReadLoad = overview.loadSerial; travelerCheckpointOverviewReadRevision = overview.checkpointRevision; travelerCheckpointOverviewReadReady = true;
    }
    TravelerCheckpointOverviewPublish(requestId, "read", overview.reason, false, overview, game);
    return true;
}
@addMethod(CR4MapMenu)
event OnPlannerApplyCheckpointOverview(requestId : int, owner : string, generation : int, readRequestId : int, loadSerial : int, revision : int, runName : string, branchName : string, title : string, note : string, unassignConfirmed : bool) : void
{
    var game : CR4Game;
    var overview : TravelerPlannerCheckpointOverview;
    var reason : string;
    var applied : bool;
    if (!TravelerCheckpointOverviewReserve(requestId, owner, generation)) return false;
    game = theGame;
    if (!travelerCheckpointOverviewReadReady || owner != travelerCheckpointOverviewReadOwner || generation != travelerCheckpointOverviewReadGeneration || readRequestId != travelerCheckpointOverviewReadRequest || loadSerial != travelerCheckpointOverviewReadLoad || revision != travelerCheckpointOverviewReadRevision) reason = "stale_read";
    travelerCheckpointOverviewReadReady = false;
    if (reason == "") reason = game.TravelerPlannerCheckpointOverviewApply(this, requestId, loadSerial, revision, runName, branchName, title, note, unassignConfirmed);
    applied = reason == "";
    if (!TravelerCheckpointOverviewNativeCurrent(requestId, game)) return false;
    overview = game.TravelerPlannerCheckpointOverviewRead();
    if (reason == "" && !overview.success) reason = "readback_unavailable";
    TravelerCheckpointOverviewPublish(requestId, "apply", reason, applied, overview, game);
    return true;
}
@addMethod(CR4MapMenu)
event OnPlannerCancelCheckpointOverview(requestId : int, owner : string, generation : int) : void
{
    if (requestId == travelerCheckpointOverviewRequest && owner == travelerCheckpointOverviewOwner && generation == travelerCheckpointOverviewGeneration)
    { travelerCheckpointOverviewActive = false; travelerCheckpointOverviewReadReady = false; }
    return true;
}

@addField(CR4MapMenu)
private var travelerCheckpointOverviewKeyboard : TravelerCheckpointTextInput;

// Native text entry uses the shipped latent keyboard API in its own state
// object, so each suspended edit retains exact correlation instead of an
// unqualified global textinput callback. Empty result means cancel; clearing
// a field is a separate explicit draft action. No cursor/context/input setters.
statemachine class TravelerCheckpointTextInput extends CR4MenuBase
{
    public var mapMenu : CR4MapMenu;
    public var game : CR4Game;
    public var input : CInputManager;
    public var config : SVirtualKeyboardConfig;
    public var requestId, readRequestId, loadSerial, revision, generation : int;
    public var owner, field : string;
    default autoState = 'Idle';
    public function Finish() { GotoState('Idle'); }
    public function Start()
    {
        GotoState('Editing');
    }
}
state Idle in TravelerCheckpointTextInput
{
}
state Editing in TravelerCheckpointTextInput
{
    event OnEnterState(previous : name)
    {
        super.OnEnterState(previous);
        Edit();
    }
    entry function Edit() : void
    {
        var text : string;
        if (!parent.mapMenu || !parent.game || !parent.input || theGame != parent.game || theInput != parent.input) return;
        if (!parent.mapMenu.TravelerCheckpointOverviewTextCurrent(parent.requestId, parent.readRequestId, parent.loadSerial, parent.revision, parent.owner, parent.generation, parent.game)) return;
        text = parent.input.OpenVirtualKeyboard(parent.config);
        if (theInput != parent.input || theGame != parent.game || !parent.mapMenu) return;
        parent.mapMenu.TravelerCheckpointOverviewTextReceived(parent.requestId, parent.readRequestId, parent.loadSerial, parent.revision, parent.owner, parent.generation, parent.field, text, parent.game);
        parent.Finish();
    }
}
@addMethod(CR4MapMenu)
function TravelerCheckpointOverviewTextCurrent(requestId : int, readRequestId : int, loadSerial : int, revision : int, owner : string, generation : int, game : CR4Game) : bool
{
    if (!TravelerCheckpointOverviewNativeCurrent(requestId, game) || !game.TravelerPlannerCheckpointCurrent(loadSerial, revision)) return false;
    return theGame == game && TravelerCheckpointOverviewIntentCurrent(requestId) && travelerCheckpointOverviewReadReady && readRequestId == travelerCheckpointOverviewReadRequest && loadSerial == travelerCheckpointOverviewReadLoad && revision == travelerCheckpointOverviewReadRevision && owner == travelerCheckpointOverviewReadOwner && generation == travelerCheckpointOverviewReadGeneration;
}
@addMethod(CR4MapMenu)
function TravelerCheckpointOverviewTextReceived(requestId : int, readRequestId : int, loadSerial : int, revision : int, owner : string, generation : int, field : string, text : string, game : CR4Game) : void
{
    var overview : TravelerPlannerCheckpointOverview;
    var reason : string;
    var maximum : int;
    if (!TravelerCheckpointOverviewTextCurrent(requestId, readRequestId, loadSerial, revision, owner, generation, game)) return;
    maximum = 96;
    if (field == "checkpointTitle") maximum = 160;
    else if (field == "checkpointNote") maximum = 2048;
    else if (field != "runName" && field != "branchName") return;
    if (StrLen(text) == 0) reason = "input_cancelled";
    else if (StrLen(text) > maximum) reason = "invalid_labels";
    overview = game.TravelerPlannerCheckpointOverviewRead();
    if (!TravelerCheckpointOverviewTextCurrent(requestId, readRequestId, loadSerial, revision, owner, generation, game)) return;
    if (reason == "") reason = overview.reason;
    if (reason != "") text = "";
    TravelerCheckpointOverviewPublish(requestId, "text", reason, false, overview, game, field, text);
}
@addMethod(CR4MapMenu)
event OnPlannerEditCheckpointLabel(requestId : int, owner : string, generation : int, readRequestId : int, loadSerial : int, revision : int, field : string, current : string) : void
{
    var game : CR4Game;
    var keyboard : TravelerCheckpointTextInput;
    var config : SVirtualKeyboardConfig;
    var maximum : int;
    var titleKey : string;
    if (!TravelerCheckpointOverviewReserve(requestId, owner, generation)) return false;
    game = theGame;
    if (!TravelerCheckpointOverviewTextCurrent(requestId, readRequestId, loadSerial, revision, owner, generation, game)) return false;
    maximum = 96;
    if (field == "runName") titleKey = "plannerRunName";
    else if (field == "branchName") titleKey = "plannerBranchName";
    else if (field == "checkpointTitle") { titleKey = "plannerCheckpointTitle"; maximum = 160; }
    else if (field == "checkpointNote") { titleKey = "plannerCheckpointNote"; maximum = 2048; }
    else return false;
    if (StrLen(current) > maximum) return false;
    config.titleStr = GetLocStringByKeyExt("the_traveler_planner_" + titleKey);
    config.defaultStr = current;
    keyboard = new TravelerCheckpointTextInput in this;
    if (!keyboard || !TravelerCheckpointOverviewTextCurrent(requestId, readRequestId, loadSerial, revision, owner, generation, game)) return false;
    keyboard.mapMenu = this; keyboard.game = game; keyboard.input = theInput; keyboard.config = config;
    keyboard.requestId = requestId; keyboard.readRequestId = readRequestId; keyboard.loadSerial = loadSerial; keyboard.revision = revision;
    keyboard.owner = owner; keyboard.generation = generation; keyboard.field = field;
    if (!TravelerCheckpointOverviewTextCurrent(requestId, readRequestId, loadSerial, revision, owner, generation, game)) return false;
    travelerCheckpointOverviewKeyboard = keyboard;
    keyboard.Start();
    return true;
}

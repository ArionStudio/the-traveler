// COPIED RUNTIME VERIFICATION ONLY. Never install in an ordinary project.
// Filesystem authority comes from the external isolated_persistence.py broker:
// native script has no verified executable/Root/SaveDirectory accessor.
// Stock new-manual allocator (-1), one SaveGame, one exact LoadGameInit. Callback
// type is not a request ID: single flight/exclusive desktop are required too.
// No unpause, personal save access, DeleteSavedGame, auto-save, retry or rollback.
// Unsaved memo loss across load fails closed; it is not save-bound product data.
@addField(CR4Game)
private var travelerPersistenceToken : int;
@addField(CR4Game)
private var travelerPersistenceSession : int;
@addField(CR4Game)
private var travelerPersistencePhase : int;
@addField(CR4Game)
private var travelerPersistenceSlot : int;
@addField(CR4Game)
private var travelerPersistenceOperation : string;
@addField(CR4Game)
private var travelerPersistenceProof : string;
@addField(CR4Game)
private var travelerPersistenceReason : string;
@addField(CR4Game)
private var travelerPersistenceWorld : CWorld;
@addField(CR4Game)
private var travelerPersistenceGui : CR4GuiManager;
@addField(CR4Game)
private var travelerPersistenceJournal : CWitcherJournalManager;
@addField(CR4Game)
private var travelerPersistenceBefore : TravelerPlannerCheckpointState;
@addField(CR4Game)
private var travelerPersistenceBeforeChoices : string;
@addField(CR4Game)
private var travelerPersistenceBeforeDeferrals : TravelerPlannerDeferredSnapshot;
@addField(CR4Game)
private var travelerPersistenceBeforeMetadata : TravelerPlannerCheckpointOverview;
@addField(CR4Game)
private var travelerPersistenceCreated : SSavegameInfo;
@addField(CR4Game)
private var travelerPersistenceRelocking : bool;
@addField(CR4Game)
private var travelerPersistenceBaseline : array<SSavegameInfo>;

@addField(CR4Game)
private var travelerPersistenceListStarted : int;
@addField(CR4Game)
private var travelerPersistenceListReads : int;
// Phase7 awaits the native catalogue update after successful save completion.
// Phase8 owns one completion/list read across potentially reentrant getters.
// Phase:0 untouched,1 armed,2 save submitted/awaiting start,3 started,
// 4 completed+owned lock restored,5 load submitted,6 matched restored state,
// 9 uncertain/rejected. No reset: new process required for another experiment.
@addMethod(CR4Game)
function TravelerPersistenceCurrent(token : int) : bool
{
    return theGame == this && token > 0 && token == travelerPersistenceToken && !travelerTestClosePrepared && travelerCheckpointProbeSessionToken == travelerPersistenceSession && travelerTestPauseOwned && travelerTestPauseWorld == travelerPersistenceWorld;
}
@addMethod(CR4Game)
function TravelerPersistenceSafety(token : int, allowUnlocked : bool) : string
{
    var world : CWorld;
    var gui : CR4GuiManager;
    var journal : CWitcherJournalManager;
    if (!TravelerPersistenceCurrent(token)) return "session_changed";
    if (TravelerTestLiveSafetyError() != 0) return "test_session_unsafe";
    if (!IsPausedForReason("TheTravelerVerificationSession")) return "pause_missing";
    if (!allowUnlocked && (!travelerTestLockOwned || travelerTestLockHandle < 0 || travelerTestLockWorld != travelerPersistenceWorld || !AreSavesLocked())) return "owned_lock_missing";
    if (!TravelerPlannerCheckpointCurrent(travelerPersistenceBefore.loadSerial, travelerPersistenceBefore.revision)) return "checkpoint_changed";
    gui = GetGuiManager();
    journal = GetJournalManager();
    world = GetWorld();
    if (world != travelerPersistenceWorld || gui != travelerPersistenceGui || journal != travelerPersistenceJournal) return "native_context_changed";
    if (!TravelerPersistenceCurrent(token)) return "session_changed";
    return "";
}
@addMethod(CR4Game)
function TravelerPersistenceReceipt(stage : string, token : int, reason : string) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE|schema=1|source_token=isolated-persistence-v1|request=" + token + "|operation=" + travelerPersistenceOperation + "|stage=" + stage + "|phase=" + travelerPersistencePhase + "|reason=" + reason + "|session=" + travelerPersistenceSession + "|slot=" + travelerPersistenceSlot + "|revision=" + travelerPersistenceBefore.revision + "|count=" + travelerPersistenceBefore.stops.Size() + "|lock_owned=" + travelerTestLockOwned + "|pause_owned=" + travelerTestPauseOwned + "|external_proof=" + travelerPersistenceProof + "|created_filename=" + travelerPersistenceCreated.filename + "|deferrals_verified=" + (stage == "restoration_matched") + "|deferral_revision=" + travelerPersistenceBeforeDeferrals.deferralRevision + "|deferred_count=" + travelerPersistenceBeforeDeferrals.records.Size() + "|visit_count=" + travelerPersistenceBeforeDeferrals.visitHistory.Size() + "|metadata_verified=" + (stage == "restoration_matched") + "|native_filesystem_verified=false");
}
@addMethod(CR4Game)
function TravelerPersistenceRelock(token : int) : bool
{
    var lock : int;
    var world : CWorld;
    if (!TravelerPersistenceCurrent(token) || travelerPersistenceRelocking) return false;
    if (travelerTestLockOwned) return AreSavesLocked();
    world = GetWorld();
    if (world != travelerPersistenceWorld || !TravelerPersistenceCurrent(token)) return false;
    // Claim before native creation; never overwrite another owned lock.
    travelerPersistenceRelocking = true;
    lock = -1;
    CreateNoSaveLock("TheTravelerVerificationSession", lock, true, false);
    if (lock >= 0 && TravelerPersistenceCurrent(token) && !travelerTestLockOwned)
    {
        travelerTestLockHandle = lock;
        travelerTestLockWorld = world;
        travelerTestLockOwned = true;
    }
    travelerPersistenceRelocking = false;
    return travelerTestLockOwned && lock >= 0 && AreSavesLocked();
}
@addMethod(CR4Game)
function TravelerPersistenceFail(token : int, reason : string) : void
{
    if (token == travelerPersistenceToken && travelerPersistencePhase != 0)
    {
        travelerPersistencePhase = 9;
        travelerPersistenceReason = reason;
        TravelerPersistenceRelock(token);
        TravelerPersistenceReceipt("uncertain", token, reason);
    }
}
// commonGame.ws ListSavedGames(out array<SSavegameInfo>, optional int):bool.
// Stock ingameMenu.ws uses SaveGame(type,-1) for EMPTY; slotIndex is opaque
// native metadata (not required nonnegative or unique on unlimited platforms).
@addMethod(CR4Game)
function TravelerPersistenceReadManual(out saves : array<SSavegameInfo>) : string
{
    var i, j : int;
    var listed : array<SSavegameInfo>;
    saves.Clear();
    if (!ListSavedGames(listed, SGT_Manual)) return "native_list_failed";
    TravelerPersistenceObserveRows("native_manual_request", travelerPersistenceToken, listed);
    if (listed.Size() > 256) return "native_list_bound";
    for (i = 0; i < listed.Size(); i += 1)
    {
        // Stock igmUtilities filters slotType even after passing saveType to
        // ListSavedGames. Some native lists still include the fixture autosave.
        if (listed[i].slotType != SGT_Manual) continue;
        if (!traveler_persistence_ascii(listed[i].filename, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-", 1, 128)) return "native_list_identity";
        for (j = 0; j < saves.Size(); j += 1)
            if (saves[j].filename == listed[i].filename) return "native_list_duplicate";
        saves.PushBack(listed[i]);
    }
    return "";
}
@addMethod(CR4Game)
function TravelerPersistenceArmRejected(sessionToken : int, token : int, operationId : string, externalProof : string, reason : string) : void
{
    // Rejected preflight has no retained operation memo. Echo only validated
    // attempted authority; do not arm, replace an existing memo or release locks.
    if (travelerPersistencePhase != 0 || token <= 0 || !traveler_persistence_ascii(operationId, "0123456789abcdef", 32, 32) || !traveler_persistence_ascii(externalProof, "0123456789abcdef", 64, 64))
    {
        TravelerPersistenceReceipt("arm_rejected", token, reason);
        return;
    }
    LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE|schema=1|source_token=isolated-persistence-v1|request=" + token + "|operation=" + operationId + "|stage=arm_rejected|phase=0|reason=" + reason + "|session=" + sessionToken + "|slot=-1|revision=0|count=0|lock_owned=" + travelerTestLockOwned + "|pause_owned=" + travelerTestPauseOwned + "|external_proof=" + externalProof + "|created_filename=|deferrals_verified=false|metadata_verified=false|native_filesystem_verified=false|save_submitted=false");
}
@addMethod(CR4Game)
function TravelerPersistenceBaselineCurrent(saves : array<SSavegameInfo>) : bool
{
    var i, j : int;
    var found : bool;
    for (i = 0; i < travelerPersistenceBaseline.Size(); i += 1)
    {
        found = false;
        for (j = 0; j < saves.Size(); j += 1)
            if (saves[j].filename == travelerPersistenceBaseline[i].filename && saves[j].slotType == travelerPersistenceBaseline[i].slotType && saves[j].slotIndex == travelerPersistenceBaseline[i].slotIndex) found = true;
        if (!found) return false;
    }
    return true;
}
// ListSavedGames may renumber older slots when the newly created save is
// inserted at the front. After this Save, require every prior filename/type;
// pre-Save and pre-Load comparisons still require their captured slot metadata.
@addMethod(CR4Game)
function TravelerPersistenceBaselineIdentitiesCurrent(saves : array<SSavegameInfo>) : bool
{
    var i, j : int;
    var found : bool;
    for (i = 0; i < travelerPersistenceBaseline.Size(); i += 1)
    {
        found = false;
        for (j = 0; j < saves.Size(); j += 1)
            if (saves[j].filename == travelerPersistenceBaseline[i].filename && saves[j].slotType == travelerPersistenceBaseline[i].slotType) found = true;
        if (!found) return false;
    }
    return true;
}
@addMethod(CR4Game)
function TravelerPersistenceArm(sessionToken : int, token : int, operationId : string, externalProof : string, slot : int) : void
{
    var reason : string;
    var saves : array<SSavegameInfo>;
    var checkpoint : TravelerPlannerCheckpointState;
    var deferrals : TravelerPlannerDeferredSnapshot;
    var metadata : TravelerPlannerCheckpointOverview;
    var slots : int;
    if (token <= 0 || travelerPersistencePhase != 0 || !traveler_persistence_ascii(operationId, "0123456789abcdef", 32, 32) || !traveler_persistence_ascii(externalProof, "0123456789abcdef", 64, 64)) reason = "invalid_authorization";
    else reason = TravelerCheckpointProbeSafety(sessionToken);
    if (reason == "")
    {
        checkpoint = TravelerPlannerCheckpointRead();
        if (!checkpoint.success || checkpoint.schema != 1 || !checkpoint.initialized || checkpoint.stops.Size() < 1 || checkpoint.stops.Size() > 64) reason = "checkpoint_not_prepared";
    }
    if (reason == "")
    {
        deferrals = TravelerPlannerReadDeferrals(checkpoint.loadSerial, checkpoint.revision);
        if (!deferrals.success) reason = deferrals.reason;
    }
    if (reason == "")
    {
        metadata = TravelerPlannerCheckpointOverviewRead();
        if (!metadata.success) reason = metadata.reason;
        else if (metadata.loadSerial != checkpoint.loadSerial || metadata.checkpointRevision != checkpoint.revision) reason = "checkpoint_metadata_changed";
    }
    if (reason == "")
    {
        // Only the documented allocator sentinel may create a new save.
        if (slot != -1) reason = "allocator_required";
        if (reason == "") reason = TravelerPersistenceReadManual(saves);
        TravelerPersistenceObserveRows("arm_manual", token, saves);
        if (reason == "" && saves.Size() >= 256) reason = "native_list_bound";
        if (reason == "")
        {
            slots = GetNumSaveSlots(SGT_Manual);
            if (slots != -1 && (slots <= 0 || saves.Size() >= slots)) reason = "manual_capacity";
        }
    }
    if (reason == "") reason = TravelerCheckpointProbeSafety(sessionToken);
    if (reason == "" && !TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) reason = "checkpoint_changed";
    if (reason == "" && travelerPersistencePhase == 0)
    {
        travelerPersistenceToken = token;
        travelerPersistenceSession = sessionToken;
        travelerPersistenceOperation = operationId;
        travelerPersistenceProof = externalProof;
        travelerPersistenceSlot = -1;
        travelerPersistenceBaseline = saves;
        travelerPersistenceBefore = checkpoint;
        travelerPersistenceBeforeChoices = TravelerPlannerChoiceIntentsRead();
        travelerPersistenceBeforeDeferrals = deferrals;
        travelerPersistenceBeforeMetadata = metadata;
        travelerPersistenceGui = GetGuiManager();
        travelerPersistenceJournal = GetJournalManager();
        travelerPersistenceWorld = GetWorld();
        travelerPersistencePhase = 1;
        reason = TravelerPersistenceSafety(token, false);
        if (reason != "") TravelerPersistenceFail(token, reason);
        else TravelerPersistenceReceipt("armed", token, "");
    }
    else TravelerPersistenceArmRejected(sessionToken, token, operationId, externalProof, reason);
}
@addMethod(CR4Game)
function TravelerPersistenceSave(token : int) : void
{
    var reason : string;
    var lock : int;
    var saves : array<SSavegameInfo>;
    if (travelerPersistencePhase != 1 || token != travelerPersistenceToken) { TravelerPersistenceReceipt("save_rejected", token, "not_armed"); return; }
    // Consume before getters: repeated/reentrant Save cannot issue a second call.
    travelerPersistencePhase = 2;
    reason = TravelerPersistenceSafety(token, false);
    if (reason == "") reason = TravelerPersistenceReadManual(saves);
    if (reason == "" && (saves.Size() != travelerPersistenceBaseline.Size() || !TravelerPersistenceBaselineCurrent(saves))) reason = "native_list_changed";
    if (reason == "") reason = TravelerPersistenceSafety(token, false);
    if (reason != "") { TravelerPersistenceFail(token, reason); return; }
    lock = travelerTestLockHandle;
    travelerTestLockOwned = false;
    travelerTestLockHandle = -1;
    travelerTestLockWorld = NULL;
    ReleaseNoSaveLock(lock);
    reason = TravelerPersistenceSafety(token, true);
    if (reason == "" && AreSavesLocked()) reason = "foreign_save_lock";
    if (reason != "" || travelerPersistencePhase != 2) { TravelerPersistenceFail(token, reason); return; }
    TravelerPersistenceReceipt("save_submitted", token, "");
    SaveGame(SGT_Manual, -1);
}
@addMethod(CR4Game)
function TravelerPersistenceSaveStarted(type : ESaveGameType) : void
{
    var token : int;
    token = travelerPersistenceToken;
    if (travelerPersistencePhase == 2)
    {
        if (type != SGT_Manual) TravelerPersistenceFail(token, "foreign_save_started");
        else
        {
            travelerPersistencePhase = 3;
            TravelerPersistenceReceipt("save_started", token, "");
        }
    }
    else if (travelerPersistencePhase == 3 || travelerPersistencePhase == 4 || travelerPersistencePhase == 7 || travelerPersistencePhase == 8) TravelerPersistenceFail(token, "duplicate_save_started");
}
@addMethod(CR4Game)
function TravelerPersistenceSaveCompleted(type : ESaveGameType, succeeded : bool) : void
{
    var token : int;
    var started : int;
    var game : CR4Game;
    var reason : string;
    token = travelerPersistenceToken;
    if (travelerPersistencePhase == 4 || travelerPersistencePhase == 7 || travelerPersistencePhase == 8)
    {
        TravelerPersistenceFail(token, "duplicate_save_completed"); return;
    }
    if (travelerPersistencePhase != 2 && travelerPersistencePhase != 3) return;
    if (travelerPersistencePhase != 3) reason = "completion_before_start";
    else if (type != SGT_Manual) reason = "foreign_save_completed";
    else if (!succeeded) reason = "native_save_failed";
    travelerPersistencePhase = 8;
    if (!TravelerPersistenceRelock(token) && reason == "") reason = "relock_failed";
    if (reason == "") reason = TravelerPersistenceSafety(token, false);
    game = theGame;
    if (reason == "" && game != this) reason = "native_context_changed";
    if (reason == "") started = game.GetLocalTimeAsMilliseconds();
    if (reason == "" && started < 0) reason = "save_list_deadline";
    if (token != travelerPersistenceToken || travelerPersistencePhase != 8) return;
    if (reason != "") { TravelerPersistenceFail(token, reason); return; }
    travelerPersistenceListStarted = started;
    travelerPersistenceListReads = 0;
    travelerPersistencePhase = 7;
    // OnSaveCompleted precedes native FindLocalSaveInfos/metadata refresh.
    // Keep our pause/lock. Only a later native list-update event may read it.
    TravelerPersistenceReceipt("save_native_completed_waiting_list", token, "");
}
@addMethod(CR4Game)
function TravelerPersistenceListContextCurrent(token : int, started : int) : bool
{
    // Pure fields only; no engine/getter boundary after the final clock read.
    return travelerPersistencePhase == 8 && travelerPersistenceToken == token && travelerPersistenceListStarted == started && TravelerPersistenceCurrent(token) && travelerPlannerCheckpointReady && travelerPlannerCheckpointLoadSerial == travelerPersistenceBefore.loadSerial && travelerPlannerCheckpointRevision == travelerPersistenceBefore.revision && travelerTestLockOwned && travelerTestLockHandle >= 0 && travelerTestLockWorld == travelerPersistenceWorld;
}
@addMethod(CR4Game)
function TravelerPersistenceReadCompletedList() : void
{
    var token : int;
    var started : int;
    var now : int;
    var game : CR4Game;
    var info : SSavegameInfo;
    var saves : array<SSavegameInfo>;
    var i, j, createdCount : int;
    var known : bool;
    var reason : string;
    if (travelerPersistencePhase != 7) return;
    token = travelerPersistenceToken; started = travelerPersistenceListStarted;
    travelerPersistencePhase = 8;
    game = theGame;
    if (game != this) reason = "native_context_changed";
    else now = game.GetLocalTimeAsMilliseconds();
    if (token != travelerPersistenceToken || travelerPersistencePhase != 8 || started != travelerPersistenceListStarted) return;
    if (reason == "" && (now < started || now - started > 15000 || travelerPersistenceListReads >= 16)) reason = "save_list_deadline";
    travelerPersistenceListReads += 1;
    if (reason == "") reason = TravelerPersistenceSafety(token, false);
    if (reason == "") reason = TravelerPersistenceReadManual(saves);
    if (reason == "") reason = TravelerPersistenceSafety(token, false);
    if (reason == "") now = game.GetLocalTimeAsMilliseconds();
    if (reason == "" && (now < started || now - started > 15000)) reason = "save_list_deadline";
    if (token != travelerPersistenceToken || travelerPersistencePhase != 8 || started != travelerPersistenceListStarted) return;
    if (reason == "" && !TravelerPersistenceListContextCurrent(token, started)) reason = "native_context_changed";
    TravelerPersistenceObserveDelta(token, saves);
    if (token != travelerPersistenceToken || travelerPersistencePhase != 8 || started != travelerPersistenceListStarted) return;
    if (reason == "" && !TravelerPersistenceListContextCurrent(token, started)) reason = "native_context_changed";
    if (reason == "" && !TravelerPersistenceBaselineIdentitiesCurrent(saves)) reason = "created_save_delta";
    if (reason == "" && saves.Size() == travelerPersistenceBaseline.Size())
    {
        // An unchanged catalogue is pending, never evidence of an empty save.
        travelerPersistencePhase = 7; return;
    }
    if (reason == "" && saves.Size() != travelerPersistenceBaseline.Size() + 1) reason = "created_save_delta";
    for (i = 0; i < saves.Size() && reason == ""; i += 1)
    {
        known = false;
        for (j = 0; j < travelerPersistenceBaseline.Size(); j += 1)
            if (saves[i].filename == travelerPersistenceBaseline[j].filename) known = true;
        if (!known) { info = saves[i]; createdCount += 1; }
    }
    if (reason == "" && createdCount != 1) reason = "created_save_delta";
    if (reason == "") reason = TravelerPersistenceSafety(token, false);
    if (reason == "") now = game.GetLocalTimeAsMilliseconds();
    if (token != travelerPersistenceToken || travelerPersistencePhase != 8 || started != travelerPersistenceListStarted) return;
    if (reason == "" && (now < started || now - started > 15000)) reason = "save_list_deadline";
    if (reason == "" && !TravelerPersistenceListContextCurrent(token, started)) reason = "native_context_changed";
    // No getter follows the ownership fence before publishing the exact row.
    if (reason != "") { TravelerPersistenceFail(token, reason); return; }
    travelerPersistenceCreated = info;
    travelerPersistenceSlot = info.slotIndex;
    travelerPersistencePhase = 4;
    TravelerPersistenceReceipt("save_completed", token, "");
}
@wrapMethod(CR4Game)
function OnGameSaveListUpdated()
{
    wrappedMethod();
    TravelerPersistenceReadCompletedList();
}
@wrapMethod(CR4Game)
function OnSaveStarted(type : ESaveGameType)
{
    TravelerPersistenceSaveStarted(type);
    wrappedMethod(type);
}
@wrapMethod(CR4Game)
function OnSaveCompleted(type : ESaveGameType, succeeded : bool)
{
    TravelerPersistenceSaveCompleted(type, succeeded);
    wrappedMethod(type, succeeded);
}
@addMethod(CR4Game)
function TravelerPersistenceLoad(token : int, filename : string) : void
{
    var info : SSavegameInfo;
    var saves : array<SSavegameInfo>;
    var i : int;
    var found : bool;
    var reason : string;
    if (travelerPersistencePhase != 4 || token != travelerPersistenceToken || filename != travelerPersistenceCreated.filename) { TravelerPersistenceReceipt("load_rejected", token, "created_save_required"); return; }
    travelerPersistencePhase = 5;
    reason = TravelerPersistenceSafety(token, false);
    if (reason == "") reason = TravelerPersistenceReadManual(saves);
    for (i = 0; i < saves.Size() && reason == ""; i += 1)
        if (saves[i].filename == travelerPersistenceCreated.filename && saves[i].slotType == travelerPersistenceCreated.slotType && saves[i].slotIndex == travelerPersistenceCreated.slotIndex) { info = saves[i]; found = true; }
    if (reason == "" && !found) reason = "created_save_changed";
    if (reason == "") reason = TravelerPersistenceSafety(token, false);
    if (reason != "") { TravelerPersistenceFail(token, reason); return; }
    TravelerPersistenceReceipt("load_submitted", token, "");
    LoadGameInit(info, false);
}
@addMethod(CR4Game)
function TravelerPersistenceVerify(token : int) : void
{
    var checkpoint : TravelerPlannerCheckpointState;
    var deferrals : TravelerPlannerDeferredSnapshot;
    var metadata : TravelerPlannerCheckpointOverview;
    var gui : CR4GuiManager;
    var i : int;
    var reason : string;
    if (travelerPersistencePhase != 5 || token != travelerPersistenceToken || theGame != this) { TravelerPersistenceReceipt("verify_rejected", token, "load_memo_missing"); return; }
    if (TravelerTestLiveSafetyError() != 0) reason = "load_not_ready";
    if (reason == "")
    {
        checkpoint = TravelerPlannerCheckpointRead();
        if (!checkpoint.success || checkpoint.schema != travelerPersistenceBefore.schema || checkpoint.revision != travelerPersistenceBefore.revision || checkpoint.loadSerial <= travelerPersistenceBefore.loadSerial || checkpoint.initialized != travelerPersistenceBefore.initialized || checkpoint.runKey != travelerPersistenceBefore.runKey || checkpoint.branchKey != travelerPersistenceBefore.branchKey || checkpoint.stops.Size() != travelerPersistenceBefore.stops.Size()) reason = "restored_checkpoint_mismatch";
    }
    for (i = 0; i < checkpoint.stops.Size() && reason == ""; i += 1)
        if (checkpoint.stops[i].questId != travelerPersistenceBefore.stops[i].questId || checkpoint.stops[i].objectiveId != travelerPersistenceBefore.stops[i].objectiveId) reason = "restored_order_mismatch";
    if (reason == "" && !traveler_persistence_preferences_equal(checkpoint.preferences, travelerPersistenceBefore.preferences)) reason = "restored_preferences_mismatch";
    if (reason == "" && !traveler_persistence_choices_equal(TravelerPlannerChoiceIntentsRead(), travelerPersistenceBeforeChoices)) reason = "restored_choices_mismatch";
    if (reason == "")
    {
        deferrals = TravelerPlannerReadDeferrals(checkpoint.loadSerial, checkpoint.revision);
        if (!deferrals.success) reason = deferrals.reason;
        else if (!traveler_persistence_deferrals_equal(deferrals, travelerPersistenceBeforeDeferrals)) reason = "restored_deferrals_mismatch";
    }
    if (reason == "")
    {
        metadata = TravelerPlannerCheckpointOverviewRead();
        if (!metadata.success) reason = metadata.reason;
        else if (metadata.loadSerial != checkpoint.loadSerial || metadata.checkpointRevision != checkpoint.revision) reason = "restored_metadata_context_changed";
        else if (!traveler_persistence_metadata_equal(metadata, travelerPersistenceBeforeMetadata)) reason = "restored_metadata_mismatch";
    }
    if (reason == "")
    {
        gui = GetGuiManager();
        if (!gui || !gui.TravelerCheckpointProbeSelectionMatches(checkpoint.stops, checkpoint.initialized)) reason = "restored_manual_selection_mismatch";
    }
    if (reason == "" && (!TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision) || theGame != this || travelerPersistencePhase != 5 || token != travelerPersistenceToken)) reason = "restored_context_changed";
    if (reason == "")
    {
        travelerPersistencePhase = 6;
        TravelerPersistenceReceipt("restoration_matched", token, "");
    }
    else TravelerPersistenceReceipt("verify_pending_or_rejected", token, reason);
    // Do not rebind or release old world lock/pause handles after loading.
    // Native protection continuity and disk/file provenance are external gates.
}
function traveler_persistence_deferrals_equal(a : TravelerPlannerDeferredSnapshot, b : TravelerPlannerDeferredSnapshot) : bool
{
    var i : int;
    if (!a.success || !b.success || a.schemaVersion != b.schemaVersion || a.deferralRevision != b.deferralRevision || a.runKey != b.runKey || a.branchKey != b.branchKey || a.records.Size() != b.records.Size() || a.visitHistory.Size() != b.visitHistory.Size() || a.records.Size() > 64 || a.visitHistory.Size() > 256) return false;
    for (i = 0; i < a.records.Size(); i += 1)
        if (a.records[i].questId != b.records[i].questId || a.records[i].objectiveId != b.records[i].objectiveId || a.records[i].condition != b.records[i].condition || a.records[i].level != b.records[i].level || a.records[i].regionId != b.records[i].regionId || a.records[i].visitSerial != b.records[i].visitSerial) return false;
    for (i = 0; i < a.visitHistory.Size(); i += 1)
        if (a.visitHistory[i].regionId != b.visitHistory[i].regionId || a.visitHistory[i].visitSerial != b.visitHistory[i].visitSerial) return false;
    return true;
}

// Save observation fields may change during Save/Load; they are not disk proof.
// Compare the named checkpoint itself under each captured current-load CAS.
function traveler_persistence_metadata_equal(a : TravelerPlannerCheckpointOverview, b : TravelerPlannerCheckpointOverview) : bool
{
    return a.success && b.success && a.associationAssigned == b.associationAssigned && a.initialized == b.initialized && a.stopCount == b.stopCount &&
        a.runName == b.runName && a.branchName == b.branchName && a.checkpointTitle == b.checkpointTitle && a.checkpointNote == b.checkpointNote;
}

function traveler_persistence_preferences_equal(a : TravelerPlannerRunPreferences, b : TravelerPlannerRunPreferences) : bool
{
    return a.respectLevels == b.respectLevels && a.levelMargin == b.levelMargin && a.fastTravelMode == b.fastTravelMode && a.fastTravelThresholdMetres == b.fastTravelThresholdMetres && a.ordinaryTravelMode == b.ordinaryTravelMode && a.allowBoatShortcuts == b.allowBoatShortcuts && a.preserveDestination == b.preserveDestination && a.allowMeditation == b.allowMeditation && a.includeRevealedLocations == b.includeRevealedLocations && a.informationScope == b.informationScope && a.manualOrdering == b.manualOrdering && a.questFocusMode == b.questFocusMode;
}
function traveler_persistence_ascii(value : string, alphabet : string, minimum : int, maximum : int) : bool
{
    var i : int;
    if (StrLen(value) < minimum || StrLen(value) > maximum) return false;
    for (i = 0; i < StrLen(value); i += 1)
        if (StrFindFirst(alphabet, StrMid(value, i, 1)) < 0) return false;
    return true;
}
@addMethod(CR4Game)
function TravelerPersistenceAbort(token : int) : void
{
    if (token == travelerPersistenceToken && (travelerPersistencePhase == 2 || travelerPersistencePhase == 3)) TravelerPersistenceFail(token, "save_completion_unknown");
}
@addMethod(CR4Game)
function TravelerPersistenceStatus(token : int) : void
{
    TravelerPersistenceReceipt("status", token, travelerPersistenceReason);
}
exec function traveler_isolated_persistence_arm(sessionToken : int, token : int, operationId : string, externalProof : string, slot : int)
{ if (theGame) theGame.TravelerPersistenceArm(sessionToken, token, operationId, externalProof, slot); }
exec function traveler_isolated_persistence_save(token : int)
{ if (theGame) theGame.TravelerPersistenceSave(token); }
exec function traveler_isolated_persistence_load(token : int, filename : string)
{ if (theGame) theGame.TravelerPersistenceLoad(token, filename); }
exec function traveler_isolated_persistence_verify(token : int)
{ if (theGame) theGame.TravelerPersistenceVerify(token); }
exec function traveler_isolated_persistence_abort(token : int)
{ if (theGame) theGame.TravelerPersistenceAbort(token); }
exec function traveler_isolated_persistence_status(token : int)
{ if (theGame) theGame.TravelerPersistenceStatus(token); }

// Verification diagnostics only. Native row indices remain opaque observations.
// At most32 rows per observation; counts inspect the already bounded256 rows.
@addMethod(CR4Game)
function TravelerPersistenceObserveRows(stage : string, token : int, saves : array<SSavegameInfo>) : void
{
    var count, i, limit : int;
    var filename : string;
    count = saves.Size(); limit = count;
    if (limit > 32) limit = 32;
    if (count > 256) limit = 0;
    LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE_LIST_ROWS|schema=1|request=" + token + "|stage=" + stage + "|phase=" + travelerPersistencePhase + "|count=" + count + "|logged=" + limit + "|omitted=" + (count - limit));
    for (i = 0; i < limit; i += 1)
    {
        filename = "invalid_redacted";
        if (traveler_persistence_ascii(saves[i].filename, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-", 1, 128)) filename = saves[i].filename;
        LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE_LIST_ROW|schema=1|request=" + token + "|stage=" + stage + "|ordinal=" + i + "|filename=" + filename + "|slot_type=" + saves[i].slotType + "|slot_index=" + saves[i].slotIndex);
    }
}
@addMethod(CR4Game)
function TravelerPersistenceObserveDelta(token : int, saves : array<SSavegameInfo>) : void
{
    var i, j, baselineCount, currentCount, exactMatches, missingNames, typeChanges, indexChanges, newNames : int;
    var nameFound, typeFound, exactFound, known : bool;
    baselineCount = travelerPersistenceBaseline.Size(); currentCount = saves.Size();
    if (baselineCount > 256 || currentCount > 256)
    {
        LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE_LIST_DELTA|schema=1|request=" + token + "|reason=diagnostic_bound"); return;
    }
    for (i = 0; i < baselineCount; i += 1)
    {
        nameFound = false; typeFound = false; exactFound = false;
        for (j = 0; j < currentCount; j += 1)
        {
            if (saves[j].filename == travelerPersistenceBaseline[i].filename)
            {
                nameFound = true;
                if (saves[j].slotType == travelerPersistenceBaseline[i].slotType)
                {
                    typeFound = true;
                    if (saves[j].slotIndex == travelerPersistenceBaseline[i].slotIndex) exactFound = true;
                }
            }
        }
        if (!nameFound) missingNames += 1;
        else if (!typeFound) typeChanges += 1;
        else if (!exactFound) indexChanges += 1;
        if (exactFound) exactMatches += 1;
    }
    for (i = 0; i < currentCount; i += 1)
    {
        known = false;
        for (j = 0; j < baselineCount; j += 1)
            if (saves[i].filename == travelerPersistenceBaseline[j].filename) known = true;
        if (!known) newNames += 1;
    }
    LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE_LIST_DELTA|schema=1|request=" + token + "|baseline_count=" + baselineCount + "|manual_count=" + currentCount + "|baseline_exact=" + exactMatches + "|missing_names=" + missingNames + "|type_changes=" + typeChanges + "|index_changes=" + indexChanges + "|new_names=" + newNames + "|count_equal=" + (currentCount == baselineCount) + "|count_plus_one=" + (currentCount == baselineCount + 1) + "|exact_baseline=" + (exactMatches == baselineCount) + "|one_new_name=" + (newNames == 1));
    TravelerPersistenceObserveRows("completed_baseline", token, travelerPersistenceBaseline);
    TravelerPersistenceObserveRows("completed_manual", token, saves);
}

function traveler_persistence_choices_equal(current : string, before : string) : bool
{
    var parsed : TravelerPlannerChoiceIntentParse;
    parsed = TravelerPlannerChoiceIntentsParse(current);
    return parsed.valid && current == before;
}

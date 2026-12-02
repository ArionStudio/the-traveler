// COPIED RUNTIME VERIFICATION ONLY. Never install in an ordinary project.
// Filesystem authority comes from the external isolated_persistence.py broker:
// native script has no verified executable/Root/SaveDirectory accessor.
// One explicit empty manual slot, one SaveGame, one exact LoadGameInit. Callback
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
private var travelerPersistenceCreated : SSavegameInfo;
@addField(CR4Game)
private var travelerPersistenceRelocking : bool;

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
    LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE|schema=1|source_token=isolated-persistence-v1|request=" + token + "|operation=" + travelerPersistenceOperation + "|stage=" + stage + "|phase=" + travelerPersistencePhase + "|reason=" + reason + "|session=" + travelerPersistenceSession + "|slot=" + travelerPersistenceSlot + "|revision=" + travelerPersistenceBefore.revision + "|count=" + travelerPersistenceBefore.stops.Size() + "|lock_owned=" + travelerTestLockOwned + "|pause_owned=" + travelerTestPauseOwned + "|external_proof=" + travelerPersistenceProof + "|created_filename=" + travelerPersistenceCreated.filename + "|native_filesystem_verified=false");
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
@addMethod(CR4Game)
function TravelerPersistenceArm(sessionToken : int, token : int, operationId : string, externalProof : string, slot : int) : void
{
    var reason : string;
    var info : SSavegameInfo;
    var checkpoint : TravelerPlannerCheckpointState;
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
        slots = GetNumSaveSlots(SGT_Manual);
        // Stock igmUtilities permits -1 for unlimited slots. Still inspect only
        // the one explicit bounded index; never guess/reuse a nonempty slot.
        if (slot < 0 || slot >= 256 || (slots != -1 && (slots <= 0 || slot >= slots))) reason = "invalid_slot";
        else if (GetSaveInSlot(SGT_Manual, slot, info)) reason = "slot_not_empty";
    }
    if (reason == "") reason = TravelerCheckpointProbeSafety(sessionToken);
    if (reason == "" && !TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision)) reason = "checkpoint_changed";
    if (reason == "" && travelerPersistencePhase == 0)
    {
        travelerPersistenceToken = token;
        travelerPersistenceSession = sessionToken;
        travelerPersistenceOperation = operationId;
        travelerPersistenceProof = externalProof;
        travelerPersistenceSlot = slot;
        travelerPersistenceBefore = checkpoint;
        travelerPersistenceGui = GetGuiManager();
        travelerPersistenceJournal = GetJournalManager();
        travelerPersistenceWorld = GetWorld();
        travelerPersistencePhase = 1;
        reason = TravelerPersistenceSafety(token, false);
        if (reason != "") TravelerPersistenceFail(token, reason);
        else TravelerPersistenceReceipt("armed", token, "");
    }
    else TravelerPersistenceReceipt("arm_rejected", token, reason);
}
@addMethod(CR4Game)
function TravelerPersistenceSave(token : int) : void
{
    var reason : string;
    var lock : int;
    var info : SSavegameInfo;
    if (travelerPersistencePhase != 1 || token != travelerPersistenceToken) { TravelerPersistenceReceipt("save_rejected", token, "not_armed"); return; }
    // Consume before getters: repeated/reentrant Save cannot issue a second call.
    travelerPersistencePhase = 2;
    reason = TravelerPersistenceSafety(token, false);
    if (reason == "" && GetSaveInSlot(SGT_Manual, travelerPersistenceSlot, info)) reason = "slot_not_empty";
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
    SaveGame(SGT_Manual, travelerPersistenceSlot);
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
    else if (travelerPersistencePhase == 3) TravelerPersistenceFail(token, "duplicate_save_started");
}
@addMethod(CR4Game)
function TravelerPersistenceSaveCompleted(type : ESaveGameType, succeeded : bool) : void
{
    var token : int;
    var info : SSavegameInfo;
    var reason : string;
    token = travelerPersistenceToken;
    if (travelerPersistencePhase == 2 || travelerPersistencePhase == 3)
    {
        if (travelerPersistencePhase != 3) reason = "completion_before_start";
        else if (type != SGT_Manual) reason = "foreign_save_completed";
        else if (!succeeded) reason = "native_save_failed";
        // Consume completion before getters/relocking to resist callback reentry.
        travelerPersistencePhase = 9;
        if (!TravelerPersistenceRelock(token) && reason == "") reason = "relock_failed";
        if (reason == "") reason = TravelerPersistenceSafety(token, false);
        if (reason == "" && !GetSaveInSlot(SGT_Manual, travelerPersistenceSlot, info)) reason = "created_save_missing";
        if (reason == "" && (info.slotType != SGT_Manual || info.slotIndex != travelerPersistenceSlot || !traveler_persistence_ascii(info.filename, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-", 1, 128))) reason = "created_save_mismatch";
        if (reason == "") reason = TravelerPersistenceSafety(token, false);
        if (reason == "")
        {
            travelerPersistenceCreated = info;
            travelerPersistencePhase = 4;
            TravelerPersistenceReceipt("save_completed", token, "");
        }
        else TravelerPersistenceFail(token, reason);
    }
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
    var reason : string;
    if (travelerPersistencePhase != 4 || token != travelerPersistenceToken || filename != travelerPersistenceCreated.filename) { TravelerPersistenceReceipt("load_rejected", token, "created_save_required"); return; }
    travelerPersistencePhase = 5;
    reason = TravelerPersistenceSafety(token, false);
    if (reason == "" && (!GetSaveInSlot(SGT_Manual, travelerPersistenceSlot, info) || info.slotType != SGT_Manual || info.slotIndex != travelerPersistenceSlot || info.filename != travelerPersistenceCreated.filename)) reason = "created_save_changed";
    if (reason == "") reason = TravelerPersistenceSafety(token, false);
    if (reason != "") { TravelerPersistenceFail(token, reason); return; }
    TravelerPersistenceReceipt("load_submitted", token, "");
    LoadGameInit(info, false);
}
@addMethod(CR4Game)
function TravelerPersistenceVerify(token : int) : void
{
    var checkpoint : TravelerPlannerCheckpointState;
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
function traveler_persistence_preferences_equal(a : TravelerPlannerRunPreferences, b : TravelerPlannerRunPreferences) : bool
{
    return a.respectLevels == b.respectLevels && a.levelMargin == b.levelMargin && a.fastTravelMode == b.fastTravelMode && a.fastTravelThresholdMetres == b.fastTravelThresholdMetres && a.ordinaryTravelMode == b.ordinaryTravelMode && a.allowBoatShortcuts == b.allowBoatShortcuts && a.preserveDestination == b.preserveDestination && a.allowMeditation == b.allowMeditation && a.includeRevealedLocations == b.includeRevealedLocations && a.informationScope == b.informationScope && a.manualOrdering == b.manualOrdering;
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

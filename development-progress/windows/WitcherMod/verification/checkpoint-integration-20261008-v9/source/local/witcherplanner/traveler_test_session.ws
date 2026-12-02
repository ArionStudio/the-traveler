// Verification project only. Explicit console commands; no automatic hooks.
// Unsaved owned metadata. Save locks do not prevent attacks or isolate save paths;
// forced checkpoints can bypass locks. Back up saves. Automated finish retains
// owned pause/save lock until normal game/editor closure; no teardown unlock hook.
// Named gameplay pause is paired with its own reason, never menus/user reasons.
// No revive, teleport, immortality, quest/status/tracking or saved-property writes.
// Receipt source_token identifies this contract version, not a deployed source hash.
// Optional console request_token defaults to native int zero for manual calls.
// Errors:0=ok,1=no_game,2=no_player,3=no_world,4=world_changed,5=no_owned_lock,
// 6=saves_not_locked,7=invalid_lock_handle,8=invalid_world_path,9=unsafe_player,
// 10=session_transition,11=pause_conflict,12=pause_acquire_failed,13=pause_missing,
// 14=close_prepared (no subsequent test/end mutation; process discards ownership).
@addField(CR4Game)
private var travelerTestClosePrepared : bool;
@addField(CR4Game)
private var travelerTestLockOwned : bool;
@addField(CR4Game)
private var travelerTestLockHandle : int;
@addField(CR4Game)
private var travelerTestLockWorld : CWorld;
@addField(CR4Game)
private var travelerTestPauseOwned : bool;
@addField(CR4Game)
private var travelerTestPauseWorld : CWorld;

@addMethod(CR4Game)
function TravelerTestLiveSafetyError() : int
{
    var loadStatus : ELoadGameResult;
    if (!thePlayer) return 2;
    if (!GetWorld()) return 3;
    if (!thePlayer.IsAlive() || thePlayer.GetCurrentStateName() == 'Unconscious') return 9;
    loadStatus = GetLoadGameProgress();
    if (loadStatus == LOAD_Initializing || loadStatus == LOAD_Loading || loadStatus == LOAD_Error || loadStatus == LOAD_MissingContent || IsFading() || IsBlackscreen() || HasBlackscreenRequested()) return 10;
    return 0;
}

@addMethod(CR4Game)
function TravelerTestSafetyError() : int
{
    if (travelerTestClosePrepared) return 14;
    return TravelerTestLiveSafetyError();
}

@addMethod(CR4Game)
function TravelerTestReport(operation : string, suppliedError : int, requireOwnedLock : bool, optional request_token : int) : void
{
    var world : CWorld;
    var worldPath, playerState, sourceToken : string;
    var playerPresent, worldPresent, savesLocked, ready, alive : bool;
    var loading, fading, blackscreen, blackscreenRequested, pauseActive, gamePaused, gameTimePaused : bool;
    var error, reportedHandle : int;
    var loadStatus : ELoadGameResult;

    world = GetWorld();
    if (thePlayer)
    {
        playerPresent = true;
        alive = thePlayer.IsAlive();
        playerState = NameToString(thePlayer.GetCurrentStateName());
    }
    if (world)
    {
        worldPresent = true;
        worldPath = world.GetDepotPath();
    }
    savesLocked = AreSavesLocked();
    loadStatus = GetLoadGameProgress();
    loading = loadStatus == LOAD_Initializing || loadStatus == LOAD_Loading;
    fading = IsFading();
    blackscreen = IsBlackscreen();
    blackscreenRequested = HasBlackscreenRequested();
    pauseActive = IsPausedForReason("TheTravelerVerificationSession");
    gamePaused = IsPaused();
    gameTimePaused = IsGameTimePaused();
    error = suppliedError;
    reportedHandle = -1;
    if (travelerTestLockOwned) reportedHandle = travelerTestLockHandle;
    if (error == 0 && requireOwnedLock)
    {
        if (operation == "prepare_close") error = TravelerTestLiveSafetyError();
        else error = TravelerTestSafetyError();
        if (error == 0)
        {
            if (StrLen(worldPath) < 1 || StrLen(worldPath) > 1024) error = 8;
            else if (!travelerTestLockOwned) error = 5;
            else if (travelerTestLockWorld != world || (travelerTestPauseOwned && travelerTestPauseWorld != world)) error = 4;
            else if (!savesLocked) error = 6;
            else if (!travelerTestPauseOwned || !pauseActive) error = 13;
        }
    }
    if (StrLen(worldPath) > 1024) worldPath = "invalid";
    if (StrLen(playerState) > 64) playerState = "invalid";
    ready = error == 0 && playerPresent && alive && worldPresent && !loading && !fading && !blackscreen && !blackscreenRequested && travelerTestLockOwned && travelerTestLockWorld == world && savesLocked && travelerTestPauseOwned && travelerTestPauseWorld == world && pauseActive;
    sourceToken = "test-session-paused-v2";
    if (operation == "prepare_close") sourceToken = "test-session-close-guard-v3";
    LogChannel('TheTravelerProbe', "TRAVELER_TEST|ready_schema=2|source_token=" + sourceToken + "|request_token=" + request_token + "|operation=" + operation + "|error=" + error + "|game=true|player=" + playerPresent + "|world=" + worldPresent + "|ready=" + ready + "|lock_owned=" + travelerTestLockOwned + "|lock_handle=" + reportedHandle + "|saves_locked=" + savesLocked + "|world_path=" + worldPath + "|alive=" + alive + "|player_state=" + playerState + "|load_status=" + loadStatus + "|loading=" + loading + "|fading=" + fading + "|blackscreen=" + blackscreen + "|blackscreen_requested=" + blackscreenRequested + "|game_paused=" + gamePaused + "|game_time_paused=" + gameTimePaused + "|pause_owned=" + travelerTestPauseOwned + "|pause_active=" + pauseActive + "|closing_schema=1|close_prepared=" + travelerTestClosePrepared);
}

@addMethod(CR4Game)
function TravelerTestPrepareClose(optional request_token : int) : void
{
    var error : int;
    var world : CWorld;
    world = GetWorld();
    error = TravelerTestSafetyError();
    if (error == 0)
    {
        if (!travelerTestLockOwned) error = 5;
        else if (travelerTestLockWorld != world || travelerTestPauseWorld != world) error = 4;
        else if (!AreSavesLocked()) error = 6;
        else if (!travelerTestPauseOwned || !IsPausedForReason("TheTravelerVerificationSession")) error = 13;
    }
    if (error == 0) travelerTestClosePrepared = true;
    // No ReleaseNoSaveLock or Unpause: keep protection while game is still alive.
    TravelerTestReport("prepare_close", error, true, request_token);
}

@addMethod(CR4Game)
function TravelerTestBegin(optional request_token : int) : void
{
    var world : CWorld;
    var lock, error : int;
    var worldPath : string;

    world = GetWorld();
    error = TravelerTestSafetyError();
    if (error == 0)
    {
        worldPath = world.GetDepotPath();
        if (StrLen(worldPath) < 1 || StrLen(worldPath) > 1024) error = 8;
        else if ((travelerTestLockOwned && travelerTestLockWorld != world) || (travelerTestPauseOwned && travelerTestPauseWorld != world)) error = 4;
        else if (!travelerTestPauseOwned && IsPausedForReason("TheTravelerVerificationSession")) error = 11;
        else if (travelerTestPauseOwned && !IsPausedForReason("TheTravelerVerificationSession")) error = 13;
        else
        {
            if (!travelerTestPauseOwned)
            {
                Pause("TheTravelerVerificationSession");
                if (IsPausedForReason("TheTravelerVerificationSession"))
                {
                    travelerTestPauseOwned = true;
                    travelerTestPauseWorld = world;
                }
                else error = 12;
            }
            if (error == 0 && !travelerTestLockOwned)
            {
                lock = -1;
                CreateNoSaveLock("TheTravelerVerificationSession", lock, true, false);
                if (lock >= 0)
                {
                    travelerTestLockHandle = lock;
                    travelerTestLockWorld = world;
                    travelerTestLockOwned = true;
                }
                else error = 7;
            }
        }
    }
    TravelerTestReport("begin", error, true, request_token);
}

@addMethod(CR4Game)
function TravelerTestEnd(optional request_token : int) : void
{
    var world : CWorld;
    var error, lock : int;
    var releasePause : bool;

    if (travelerTestClosePrepared)
    {
        TravelerTestReport("end", 14, false, request_token);
        return;
    }
    world = GetWorld();
    if ((travelerTestLockOwned && (!world || travelerTestLockWorld != world)) || (travelerTestPauseOwned && (!world || travelerTestPauseWorld != world)))
    {
        // Do not release potentially recycled native state in a different world.
        // Keep evidence; closing the verification process discards transient state.
        error = 4;
    }
    else
    {
        lock = -1;
        if (travelerTestLockOwned) lock = travelerTestLockHandle;
        releasePause = travelerTestPauseOwned;
        // Clear all owned metadata before either native call for reentrant safety.
        travelerTestLockOwned = false;
        travelerTestLockHandle = -1;
        travelerTestLockWorld = NULL;
        travelerTestPauseOwned = false;
        travelerTestPauseWorld = NULL;
        if (lock >= 0) ReleaseNoSaveLock(lock);
        if (releasePause) Unpause("TheTravelerVerificationSession");
    }
    TravelerTestReport("end", error, false, request_token);
}

exec function traveler_test_begin(optional request_token : int)
{
    if (theGame) theGame.TravelerTestBegin(request_token);
    else LogChannel('TheTravelerProbe', "TRAVELER_TEST|ready_schema=2|source_token=test-session-paused-v2|request_token=" + request_token + "|operation=begin|error=1|game=false|player=false|world=false|ready=false|lock_owned=false|lock_handle=-1|saves_locked=false|world_path=|alive=false|player_state=|load_status=-1|loading=false|fading=false|blackscreen=false|blackscreen_requested=false|game_paused=false|game_time_paused=false|pause_owned=false|pause_active=false");
}

exec function traveler_test_status(optional request_token : int)
{
    if (theGame) theGame.TravelerTestReport("status", 0, true, request_token);
    else LogChannel('TheTravelerProbe', "TRAVELER_TEST|ready_schema=2|source_token=test-session-paused-v2|request_token=" + request_token + "|operation=status|error=1|game=false|player=false|world=false|ready=false|lock_owned=false|lock_handle=-1|saves_locked=false|world_path=|alive=false|player_state=|load_status=-1|loading=false|fading=false|blackscreen=false|blackscreen_requested=false|game_paused=false|game_time_paused=false|pause_owned=false|pause_active=false");
}

exec function traveler_test_end(optional request_token : int)
{
    if (theGame) theGame.TravelerTestEnd(request_token);
    else LogChannel('TheTravelerProbe', "TRAVELER_TEST|ready_schema=2|source_token=test-session-paused-v2|request_token=" + request_token + "|operation=end|error=1|game=false|player=false|world=false|ready=false|lock_owned=false|lock_handle=-1|saves_locked=false|world_path=|alive=false|player_state=|load_status=-1|loading=false|fading=false|blackscreen=false|blackscreen_requested=false|game_paused=false|game_time_paused=false|pause_owned=false|pause_active=false");
}

exec function traveler_test_prepare_close(optional request_token : int)
{
    if (theGame) theGame.TravelerTestPrepareClose(request_token);
    else LogChannel('TheTravelerProbe', "TRAVELER_TEST|ready_schema=2|source_token=test-session-close-guard-v3|request_token=" + request_token + "|operation=prepare_close|error=1|game=false|player=false|world=false|ready=false|lock_owned=false|lock_handle=-1|saves_locked=false|world_path=|alive=false|player_state=|load_status=-1|loading=false|fading=false|blackscreen=false|blackscreen_requested=false|game_paused=false|game_time_paused=false|pause_owned=false|pause_active=false|closing_schema=1|close_prepared=false");
}

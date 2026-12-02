// Verification project only. Explicit console commands; no automatic hooks.
// These fields are unsaved session metadata, never gameplay/save properties.
// A no-save lock is not save-directory isolation: forced checkpoints can bypass
// locks. Back up/manifest saves and call traveler_test_end before stopping Play.
// Errors: 0=ok, 1=no_game, 2=no_player, 3=no_world, 4=world_changed,
// 5=no_owned_lock, 6=saves_not_locked, 7=invalid_lock_handle, 8=invalid_world_path.
@addField(CR4Game)
private var travelerTestLockOwned : bool;
@addField(CR4Game)
private var travelerTestLockHandle : int;
@addField(CR4Game)
private var travelerTestLockWorld : CWorld;

@addMethod(CR4Game)
function TravelerTestReport(operation : string, suppliedError : int, requireOwnedLock : bool) : void
{
    var world : CWorld;
    var worldPath : string;
    var playerPresent, worldPresent, savesLocked, ready : bool;
    var error, reportedHandle : int;

    world = GetWorld();
    if (thePlayer)
    {
        playerPresent = true;
    }
    if (world)
    {
        worldPresent = true;
        worldPath = world.GetDepotPath();
    }
    savesLocked = AreSavesLocked();
    error = suppliedError;
    reportedHandle = -1;
    if (travelerTestLockOwned)
    {
        reportedHandle = travelerTestLockHandle;
    }
    if (error == 0 && requireOwnedLock)
    {
        if (!playerPresent)
        {
            error = 2;
        }
        else if (!worldPresent)
        {
            error = 3;
        }
        else if (StrLen(worldPath) < 1 || StrLen(worldPath) > 1024)
        {
            error = 8;
        }
        else if (!travelerTestLockOwned)
        {
            error = 5;
        }
        else if (travelerTestLockWorld != world)
        {
            error = 4;
        }
        else if (!savesLocked)
        {
            error = 6;
        }
    }
    if (StrLen(worldPath) > 1024)
    {
        worldPath = "invalid";
    }
    ready = error == 0 && playerPresent && worldPresent && travelerTestLockOwned && travelerTestLockWorld == world && savesLocked;
    LogChannel('TheTravelerProbe', "TRAVELER_TEST|operation=" + operation + "|error=" + error + "|game=true|player=" + playerPresent + "|world=" + worldPresent + "|ready=" + ready + "|lock_owned=" + travelerTestLockOwned + "|lock_handle=" + reportedHandle + "|saves_locked=" + savesLocked + "|world_path=" + worldPath);
}

@addMethod(CR4Game)
function TravelerTestBegin() : void
{
    var world : CWorld;
    var lock, error : int;
    var worldPath : string;

    world = GetWorld();
    if (!thePlayer)
    {
        error = 2;
    }
    else if (!world)
    {
        error = 3;
    }
    else
    {
        worldPath = world.GetDepotPath();
        if (StrLen(worldPath) < 1 || StrLen(worldPath) > 1024)
        {
            error = 8;
        }
        else if (travelerTestLockOwned && travelerTestLockWorld != world)
        {
            // Never release/reuse a possibly recycled handle in another world.
            error = 4;
        }
        else if (!travelerTestLockOwned)
        {
            lock = -1;
            CreateNoSaveLock("TheTravelerVerificationSession", lock, true, false);
            if (lock >= 0)
            {
                travelerTestLockHandle = lock;
                travelerTestLockWorld = world;
                travelerTestLockOwned = true;
            }
            else
            {
                error = 7;
            }
        }
    }
    TravelerTestReport("begin", error, true);
}

@addMethod(CR4Game)
function TravelerTestEnd() : void
{
    var error, lock : int;

    if (travelerTestLockOwned)
    {
        if (travelerTestLockWorld == GetWorld() && travelerTestLockWorld)
        {
            lock = travelerTestLockHandle;
            // Clear owned metadata before native release; repeated/reentrant
            // end commands cannot release the same or somebody else's handle.
            travelerTestLockOwned = false;
            travelerTestLockHandle = -1;
            travelerTestLockWorld = NULL;
            ReleaseNoSaveLock(lock);
        }
        else
        {
            // Keep evidence for diagnosis; process exit discards transient data.
            error = 4;
        }
    }
    TravelerTestReport("end", error, false);
}

exec function traveler_test_begin()
{
    if (theGame)
    {
        theGame.TravelerTestBegin();
    }
    else
    {
        LogChannel('TheTravelerProbe', "TRAVELER_TEST|operation=begin|error=1|game=false|player=false|world=false|ready=false|lock_owned=false|lock_handle=-1|saves_locked=false|world_path=");
    }
}

exec function traveler_test_status()
{
    if (theGame)
    {
        theGame.TravelerTestReport("status", 0, true);
    }
    else
    {
        LogChannel('TheTravelerProbe', "TRAVELER_TEST|operation=status|error=1|game=false|player=false|world=false|ready=false|lock_owned=false|lock_handle=-1|saves_locked=false|world_path=");
    }
}

exec function traveler_test_end()
{
    if (theGame)
    {
        theGame.TravelerTestEnd();
    }
    else
    {
        LogChannel('TheTravelerProbe', "TRAVELER_TEST|operation=end|error=1|game=false|player=false|world=false|ready=false|lock_owned=false|lock_handle=-1|saves_locked=false|world_path=");
    }
}

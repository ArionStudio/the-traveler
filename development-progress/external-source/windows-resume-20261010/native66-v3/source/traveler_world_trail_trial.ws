// Verification clone ONLY. Explicit30s real-entity local-corridor asset trial.
// Requires existing exact positive protected Begin and current gameplay route.
// This does NOT certify itinerary/next-content semantics. No bindings or Save calls.
@addField(CR4Game)
private var travelerWorldTrailTrialRequest : int;
@addField(CR4Game)
private var travelerWorldTrailTrialSession : int;
@addField(CR4Game)
private var travelerWorldTrailTrialSerial : int;
@addField(CR4Game)
private var travelerWorldTrailTrialUntil : int;
@addField(CR4Game)
private var travelerWorldTrailTrialIssued : int;
@addField(CR4Game)
private var travelerWorldTrailTrialWorld : CWorld;

@addMethod(CR4Game)
function TravelerWorldTrailTrialCurrent() : bool
{
    var request, session, serial, now : int;
    var world : CWorld;
    request = travelerWorldTrailTrialRequest;session = travelerWorldTrailTrialSession;
    serial = travelerWorldTrailTrialSerial;world = travelerWorldTrailTrialWorld;
    if (request <= 0 || session <= 0 || !world || serial <= 0 || TravelerCheckpointProbeSafety(session) != "") return false;
    now = GetLocalTimeAsMilliseconds();
    if (now < travelerWorldTrailTrialIssued || now >= travelerWorldTrailTrialUntil || GetWorld() != world) return false;
    return theGame == this && request == travelerWorldTrailTrialRequest && session == travelerWorldTrailTrialSession &&
        serial == travelerWorldTrailTrialSerial && travelerCheckpointProbeSessionToken == session &&
        !travelerTestClosePrepared && travelerTestLockOwned && travelerTestPauseOwned &&
        travelerTestLockWorld == world && travelerTestPauseWorld == world && TravelerGroundGuidanceIntent(serial);
}

@addMethod(CR4Game)
function TravelerWorldTrailTrial(requestToken : int, sessionToken : int) : bool
{
    var snapshot : TravelerGroundGuidance;
    var now, previous : int;
    previous = travelerWorldTrailTrialRequest;
    if (requestToken <= previous || requestToken <= 0 || sessionToken <= 0) return false;
    travelerWorldTrailTrialRequest = requestToken;
    travelerWorldTrailTrialUntil = 0;travelerWorldTrailTrialSession = 0;
    TravelerWorldTrailClear();
    if (TravelerCheckpointProbeSafety(sessionToken) != "") return false;
    snapshot = TravelerGroundGuidanceRead();now = GetLocalTimeAsMilliseconds();
    if (!snapshot.active || snapshot.scope != "verified_local_corridor" || now < 0 || now > 2147453647 ||
        TravelerCheckpointProbeSafety(sessionToken) != "" || GetWorld() != snapshot.world) return false;
    if (theGame != this || travelerWorldTrailTrialRequest != requestToken || travelerCheckpointProbeSessionToken != sessionToken ||
        travelerTestClosePrepared || !travelerTestLockOwned || !travelerTestPauseOwned ||
        travelerTestLockWorld != snapshot.world || travelerTestPauseWorld != snapshot.world || !TravelerGroundGuidanceIntent(snapshot.serial)) return false;
    travelerWorldTrailTrialSession = sessionToken;travelerWorldTrailTrialSerial = snapshot.serial;
    travelerWorldTrailTrialWorld = snapshot.world;travelerWorldTrailTrialIssued = now;travelerWorldTrailTrialUntil = now+30000;
    LogChannel('TheTravelerProbe', "TRAVELER_WORLD_TRAIL|request=" + requestToken + "|serial=" + snapshot.serial + "|scope=verified_local_corridor|trial=true|next_content_verified=false|appearance_verified=false");
    return true;
}

@wrapMethod(CR4Game)
function OnTick()
{
    var request, session : int;
    wrappedMethod();
    request = travelerWorldTrailTrialRequest;session = travelerWorldTrailTrialSession;
    if (TravelerWorldTrailTrialCurrent() && request == travelerWorldTrailTrialRequest && session == travelerWorldTrailTrialSession)
    {
        TravelerWorldTrailTick();
        if (TravelerWorldTrailTrialCurrent()) return;
    }
    if (travelerWorldTrailTrialUntil > 0 && request == travelerWorldTrailTrialRequest && session == travelerWorldTrailTrialSession)
    {
        travelerWorldTrailTrialUntil = 0;travelerWorldTrailTrialSession = 0;
        TravelerWorldTrailClear();
    }
}
exec function traveler_world_trail_trial(request_token : int, session_token : int)
{
    if (theGame) theGame.TravelerWorldTrailTrial(request_token, session_token);
}

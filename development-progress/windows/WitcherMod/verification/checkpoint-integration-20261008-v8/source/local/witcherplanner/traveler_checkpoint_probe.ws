// Verification clone only. Explicit read-only checkpoint/profile inspection.
// Requires the exact positive protected Begin token recorded by this candidate.
// No SaveGame/LoadGame, profile setter/flush, journal/player/lock/pause writes.
// Saved fields are observed in memory; these receipts never prove disk durability.
@addField(CR4Game)
private var travelerCheckpointProbeSessionToken : int;
@addField(CR4Game)
private var travelerCheckpointProbeLastRequest : int;
@addField(CR4Game)
private var travelerCheckpointProbeBeginSerial : int;

@addMethod(CR4Game)
function TravelerCheckpointProbeSafety(sessionToken : int) : string
{
    var world : CWorld;
    if (theGame != this || sessionToken <= 0 || sessionToken != travelerCheckpointProbeSessionToken) return "session_token_mismatch";
    if (TravelerTestSafetyError() != 0) return "test_session_unsafe";
    world = GetWorld();
    if (!world || !travelerTestLockOwned || travelerTestLockHandle < 0 || !travelerTestPauseOwned) return "owned_protection_missing";
    if (travelerTestLockWorld != world || travelerTestPauseWorld != world) return "protected_world_changed";
    if (!AreSavesLocked() || !IsPausedForReason("TheTravelerVerificationSession")) return "protection_inactive";
    // Pure ownership fence after the native health/protection reads.
    if (theGame != this || sessionToken != travelerCheckpointProbeSessionToken || travelerTestClosePrepared || !travelerTestLockOwned || !travelerTestPauseOwned || travelerTestLockWorld != world || travelerTestPauseWorld != world) return "session_changed";
    return "";
}

@wrapMethod(CR4Game)
function TravelerTestBegin(optional request_token : int) : void
{
    var world : CWorld;
    var serial : int;
    travelerCheckpointProbeSessionToken = 0;
    if (travelerCheckpointProbeBeginSerial < 2147483647) travelerCheckpointProbeBeginSerial += 1;
    serial = travelerCheckpointProbeBeginSerial;
    wrappedMethod(request_token);
    // Optional zero remains a valid manual Begin, but cannot authorize this probe.
    if (serial > 0 && serial < 2147483647 && serial == travelerCheckpointProbeBeginSerial && request_token > 0 && theGame == this && !travelerTestClosePrepared && travelerTestLockOwned && travelerTestPauseOwned && travelerTestLockHandle >= 0)
    {
        world = GetWorld();
        if (world && travelerTestLockWorld == world && travelerTestPauseWorld == world && TravelerTestSafetyError() == 0 && AreSavesLocked() && IsPausedForReason("TheTravelerVerificationSession"))
        {
            if (serial == travelerCheckpointProbeBeginSerial && theGame == this && !travelerTestClosePrepared && travelerTestLockOwned && travelerTestPauseOwned && travelerTestLockWorld == world && travelerTestPauseWorld == world) travelerCheckpointProbeSessionToken = request_token;
        }
    }
}

@addMethod(CR4GuiManager)
function TravelerCheckpointProbeSelectionMatches(stops : array<TravelerPlannerSavedStop>, initialized : bool) : bool
{
    var i : int;
    if (travelerManualSelectionActive != initialized || stops.Size() > 64 || travelerManualSelectionPairs.Size() != stops.Size()) return false;
    for (i = 0; i < stops.Size(); i += 1)
        if (travelerManualSelectionPairs[i].questId != stops[i].questId || travelerManualSelectionPairs[i].objectiveId != stops[i].objectiveId) return false;
    return true;
}

function traveler_checkpoint_probe_shared_key(index : int) : string
{
    if (index == 0) return "map_planner_enabled";
    if (index == 1) return "minimap_guidance_enabled";
    if (index == 2) return "cutoff_alerts_enabled";
    if (index == 3) return "history_tools_enabled";
    if (index == 4) return "goal_tools_enabled";
    if (index == 5) return "show_native_quest_direction";
    if (index == 6) return "route_detail_view";
    if (index == 7) return "world_route_mode";
    if (index == 8) return "world_route_remembered_mode";
    if (index == 9) return "spoiler_protection_enabled";
    if (index == 10) return "spoiler_knowledge_basis";
    if (index == 11) return "minimap_lookahead_visits";
    if (index == 12) return "onboarding_completed";
    return "";
}

@addMethod(CR4Game)
function TravelerCheckpointProbeRead(sessionToken : int, requestToken : int) : void
{
    var checkpoint : TravelerPlannerCheckpointState;
    var shared : TravelerSharedPreferenceRead;
    var gui : CR4GuiManager;
    var protectedWorld : CWorld;
    var reason : string;
    var epoch, revision, selectedCount, i, available, storedValid, defaulted, sharedReadCount : int;
    var selectionMatches, preferencesValid : bool;
    // A probe nonce is consumed once, including a rejected/uncertain attempt.
    if (requestToken <= 0 || requestToken <= travelerCheckpointProbeLastRequest) reason = "invalid_request";
    else
    {
        travelerCheckpointProbeLastRequest = requestToken;
        reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "")
        {
            protectedWorld = travelerTestLockWorld;
            checkpoint = TravelerPlannerCheckpointRead();
            if (!checkpoint.success) reason = checkpoint.reason;
        }
        if (reason == "")
        {
            gui = GetGuiManager();
            if (!gui) reason = "no_gui";
            else
            {
                epoch = gui.TravelerManualSelectionGetEpoch();
                revision = gui.TravelerManualSelectionGetRevision();
                selectedCount = gui.TravelerManualSelectionGetCount();
                selectionMatches = gui.TravelerCheckpointProbeSelectionMatches(checkpoint.stops, checkpoint.initialized);
                preferencesValid = traveler_planner_run_preferences_valid(checkpoint.preferences);
                if (!selectionMatches) reason = "checkpoint_selection_mismatch";
            }
        }
        for (i = 0; i < 13 && reason == ""; i += 1)
        {
            reason = TravelerCheckpointProbeSafety(sessionToken);
            if (reason == "")
            {
                shared = TravelerReadSharedPreference(traveler_checkpoint_probe_shared_key(i));
                sharedReadCount += 1;
                if (shared.available) available += 1;
                if (shared.storedValueValid) storedValid += 1;
                if (shared.usedDefault) defaulted += 1;
                if (!shared.available) reason = "shared_preferences_unavailable";
            }
        }
        if (reason == "") reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "")
        {
            // Native GUI identity read followed by pure checkpoint/store CAS.
            if (GetGuiManager() != gui) reason = "gui_changed";
            else if (GetWorld() != protectedWorld) reason = "protected_world_changed";
            else if (!TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision) || gui.TravelerManualSelectionGetEpoch() != epoch || gui.TravelerManualSelectionGetRevision() != revision) reason = "context_changed";
        }
        if (reason == "" && (travelerTestClosePrepared || sessionToken != travelerCheckpointProbeSessionToken || theGame != this || !travelerTestLockOwned || !travelerTestPauseOwned || travelerTestLockWorld != protectedWorld || travelerTestPauseWorld != protectedWorld)) reason = "session_changed";
    }
    if (reason == "") reason = "ok";
    LogChannel('TheTravelerProbe', "TRAVELER_CHECKPOINT_PROBE|schema=1|source_token=checkpoint-probe-read-v1|session=" + sessionToken + "|request=" + requestToken + "|result=" + reason + "|checkpoint_schema=" + checkpoint.schema + "|load=" + checkpoint.loadSerial + "|revision=" + checkpoint.revision + "|initialized=" + checkpoint.initialized + "|count=" + checkpoint.stops.Size() + "|selected_count=" + selectedCount + "|selection_matches=" + selectionMatches + "|preferences_valid=" + preferencesValid + "|respect_levels=" + checkpoint.preferences.respectLevels + "|level_margin=" + checkpoint.preferences.levelMargin + "|information_scope=" + checkpoint.preferences.informationScope + "|shared_keys_read=" + sharedReadCount + "|shared_available=" + available + "|shared_stored_valid=" + storedValid + "|shared_defaulted=" + defaulted + "|disk_durability=unverified|restoration_proof=false");
}

exec function traveler_checkpoint_probe(sessionToken : int, requestToken : int)
{
    if (theGame) theGame.TravelerCheckpointProbeRead(sessionToken, requestToken);
    else LogChannel('TheTravelerProbe', "TRAVELER_CHECKPOINT_PROBE|schema=1|source_token=checkpoint-probe-read-v1|session=" + sessionToken + "|request=" + requestToken + "|result=no_game|disk_durability=unverified|restoration_proof=false");
}

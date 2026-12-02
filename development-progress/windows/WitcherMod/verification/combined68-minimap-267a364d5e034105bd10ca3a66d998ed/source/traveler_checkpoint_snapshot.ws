// Verification-only, opt-in read. No save/load, planner/config/progress/lock writes.
// Whole fields are chunks: never split UTF16 surrogates or storage escape tokens.
// This observes owned memory; file comparison and disk durability are separate.
@addField(CR4Game)
private var travelerSnapshotLastRequest : int;
@addField(CR4Game)
private var travelerSnapshotBusyRequest : int;

@addMethod(CR4Game)
function TravelerCheckpointSnapshotCurrent(sessionToken : int, requestToken : int, checkpoint : TravelerPlannerCheckpointState, deferred : TravelerPlannerDeferredSnapshot, loaded : TravelerPlannerLoadedBranch) : bool
{
    return theGame == this && travelerSnapshotLastRequest == requestToken && travelerSnapshotBusyRequest == requestToken && sessionToken == travelerCheckpointProbeSessionToken && !travelerTestClosePrepared && travelerTestLockOwned && travelerTestPauseOwned && travelerTestLockHandle >= 0 && travelerTestLockWorld == loaded.world && travelerTestPauseWorld == loaded.world && TravelerPlannerCheckpointCurrent(checkpoint.loadSerial, checkpoint.revision) && travelerPlannerDeferredRevision == deferred.deferralRevision && TravelerPlannerLoadedBranchCurrent(loaded);
}
@addMethod(CR4Game)
function TravelerCheckpointSnapshotExport(sessionToken : int, requestToken : int) : void
{
    var checkpoint : TravelerPlannerCheckpointState;
    var intents : TravelerPlannerChoiceIntentParse;
    var overview : TravelerPlannerCheckpointOverview;
    var deferred : TravelerPlannerDeferredSnapshot;
    var registry : TravelerLibrarySnapshot;
    var loaded : TravelerPlannerLoadedBranch;
    var fields : array<string>;
    var reason, encoded : string;
    var i, units : int;
    if (requestToken <= 0 || requestToken <= travelerSnapshotLastRequest) reason = "invalid_request";
    else
    {
        travelerSnapshotLastRequest = requestToken;
        if (travelerSnapshotBusyRequest != 0) reason = "read_busy";
        else
        {
            travelerSnapshotBusyRequest = requestToken;
            reason = TravelerCheckpointProbeSafety(sessionToken);
            if (reason == "") { checkpoint = TravelerPlannerCheckpointRead(); if (!checkpoint.success) reason = checkpoint.reason; }
            if (reason == "") { overview = TravelerPlannerCheckpointOverviewRead(); if (!overview.success) reason = overview.reason; }
            if (reason == "") { deferred = TravelerPlannerReadDeferrals(checkpoint.loadSerial, checkpoint.revision); if (!deferred.success) reason = deferred.reason; }
            // The loaded-ID getter accepts an unavailable registry snapshot.
            // No menu authority is invented and no fresh registry match claimed.
            if (reason == "") { loaded = TravelerPlannerLoadedBranchRead(registry); if (!loaded.success) reason = loaded.reason; }
            if (reason == "" && (overview.loadSerial != checkpoint.loadSerial || overview.checkpointRevision != checkpoint.revision || overview.runName != checkpoint.runKey || overview.branchName != checkpoint.branchKey || deferred.loadSerial != checkpoint.loadSerial || deferred.checkpointRevision != checkpoint.revision || loaded.loadSerial != checkpoint.loadSerial || loaded.checkpointRevision != checkpoint.revision)) reason = "mixed_snapshot";
            if (reason == "" && (!loaded.gui || !loaded.gui.TravelerCheckpointProbeSelectionMatches(checkpoint.stops, checkpoint.initialized))) reason = "checkpoint_selection_mismatch";
            if (reason == "")
            {
                fields.PushBack("2"); fields.PushBack(IntToString(checkpoint.schema)); fields.PushBack(IntToString(checkpoint.loadSerial)); fields.PushBack(IntToString(checkpoint.revision)); fields.PushBack(TravelerBranchBool(checkpoint.initialized));
                fields.PushBack(checkpoint.runKey); fields.PushBack(checkpoint.branchKey); fields.PushBack(overview.checkpointTitle); fields.PushBack(overview.checkpointNote); fields.PushBack(TravelerBranchPreferencesPack(checkpoint.preferences));
                fields.PushBack(IntToString(travelerPlannerCheckpointLabelSchema)); fields.PushBack(TravelerBranchBool(travelerPlannerCheckpointNewGamePlus));
                fields.PushBack(TravelerBranchBool(loaded.assigned)); fields.PushBack(loaded.runId); fields.PushBack(loaded.branchId); fields.PushBack(loaded.witness); fields.PushBack(IntToString(loaded.registryRevision));
                fields.PushBack(IntToString(checkpoint.stops.Size()));
                for (i = 0; i < checkpoint.stops.Size(); i += 1) { fields.PushBack(checkpoint.stops[i].questId); fields.PushBack(checkpoint.stops[i].objectiveId); }
                fields.PushBack(IntToString(deferred.deferralRevision)); fields.PushBack(IntToString(deferred.records.Size()));
                for (i = 0; i < deferred.records.Size(); i += 1)
                { fields.PushBack(deferred.records[i].questId); fields.PushBack(deferred.records[i].objectiveId); fields.PushBack(deferred.records[i].condition); fields.PushBack(IntToString(deferred.records[i].level)); fields.PushBack(deferred.records[i].regionId); fields.PushBack(IntToString(deferred.records[i].visitSerial)); }
                fields.PushBack(IntToString(deferred.visitHistory.Size()));
                for (i = 0; i < deferred.visitHistory.Size(); i += 1) { fields.PushBack(deferred.visitHistory[i].regionId); fields.PushBack(IntToString(deferred.visitHistory[i].visitSerial)); }
                intents = TravelerPlannerChoiceIntentsParse(TravelerPlannerChoiceIntentsRead());
                if (!intents.valid) reason = "invalid_choice_intents";
                fields.PushBack(IntToString(intents.intents.Size()));
                for (i = 0; i < intents.intents.Size(); i += 1) { fields.PushBack(intents.intents[i].decisionId); fields.PushBack(intents.intents[i].optionId); }
                if (fields.Size() > 1200) reason = "chunk_bound";
                for (i = 0; i < fields.Size() && reason == ""; i += 1)
                { if (StrLen(fields[i]) > 4096) reason = "field_bound"; if (!TravelerLibraryStorageSupported(fields[i])) reason = "unsupported_storage_control"; if (StrLen(TravelerLibraryPack(fields[i])) > 4096) reason = "encoded_field_bound"; units += StrLen(fields[i]); if (units > 1048576) reason = "payload_bound"; }
            }
            if (reason == "") reason = TravelerCheckpointProbeSafety(sessionToken);
            if (reason == "" && !TravelerPlannerLoadedBranchNativeCurrent(loaded)) reason = "native_context_changed";
            if (reason == "" && (GetJournalManager() != loaded.journal || GetGuiManager() != loaded.gui || GetWorld() != loaded.world)) reason = "native_context_changed";
            if (reason == "" && !TravelerCheckpointSnapshotCurrent(sessionToken, requestToken, checkpoint, deferred, loaded)) reason = "context_changed";
            for (i = 0; i < fields.Size() && reason == ""; i += 1)
            {
                if (!TravelerCheckpointSnapshotCurrent(sessionToken, requestToken, checkpoint, deferred, loaded)) reason = "context_changed";
                else
                {
                    encoded = TravelerLibraryStorageEncode(TravelerLibraryPack(fields[i]));
                    LogChannel('TheTravelerProbe', "TRAVELER_CHECKPOINT_SNAPSHOT_CHUNK|schema=1|source_token=checkpoint-snapshot-v2|session=" + sessionToken + "|request=" + requestToken + "|index=" + i + "|data=" + encoded);
                }
            }
            if (reason == "" && !TravelerCheckpointSnapshotCurrent(sessionToken, requestToken, checkpoint, deferred, loaded)) reason = "context_changed";
            if (travelerSnapshotBusyRequest == requestToken) travelerSnapshotBusyRequest = 0;
        }
    }
    if (reason == "") reason = "ok";
    LogChannel('TheTravelerProbe', "TRAVELER_CHECKPOINT_SNAPSHOT_END|schema=1|source_token=checkpoint-snapshot-v2|session=" + sessionToken + "|request=" + requestToken + "|result=" + reason + "|chunks=" + fields.Size() + "|units=" + units + "|load=" + checkpoint.loadSerial + "|revision=" + checkpoint.revision + "|fresh_registry_match=false|disk_durability=unverified");
}
exec function traveler_checkpoint_snapshot(sessionToken : int, requestToken : int)
{
    if (theGame) theGame.TravelerCheckpointSnapshotExport(sessionToken, requestToken);
    else LogChannel('TheTravelerProbe', "TRAVELER_CHECKPOINT_SNAPSHOT_END|schema=1|source_token=checkpoint-snapshot-v2|session=" + sessionToken + "|request=" + requestToken + "|result=no_game|chunks=0|units=0|load=0|revision=0|fresh_registry_match=false|disk_durability=unverified");
}

// Transient observation only. Saved checkpoints, selection and journal are untouched.
// New means revealed after this exact loaded-session baseline AND observed through
// the stock journal callback. It does not mean objective prerequisites are known.
struct TravelerJournalAcquisitionPair
{
    var questId, objectiveId : string;
    var questTag, objectiveTag : name;
    var questGuid, objectiveGuid : CGUID;
}
struct TravelerJournalAcquisitionRead
{
    var success : bool;
    var reason : string;
    var loadSerial, checkpointRevision, serial : int;
    var pairs : array<TravelerJournalAcquisitionPair>;
}
@addField(CR4Game)
private var travelerAcquisitionSeen : array<TravelerJournalAcquisitionPair>;
@addField(CR4Game)
private var travelerAcquisitionPending : array<TravelerJournalAcquisitionPair>;
@addField(CR4Game)
private var travelerAcquisitionWorld : CWorld;
@addField(CR4Game)
private var travelerAcquisitionJournal : CWitcherJournalManager;
@addField(CR4Game)
private var travelerAcquisitionLoad : int;
@addField(CR4Game)
private var travelerAcquisitionSerial : int;
@addField(CR4Game)
private var travelerAcquisitionReady : bool;
@addField(CR4Game)
private var travelerAcquisitionBusy : bool;
@addField(CR4Game)
private var travelerAcquisitionAttemptedLoad : int;
@addField(CR4Game)
private var travelerAcquisitionFailure : string;
@addMethod(CR4Game)
function TravelerAcquisitionModulesEnabled() : bool
{
    var pane, goals : TravelerSharedPreferenceRead;
    pane = TravelerReadSharedPreference("map_planner_enabled");
    goals = TravelerReadSharedPreference("goal_tools_enabled");
    return theGame == this && pane.available && goals.available && pane.value == "true" && goals.value == "true" &&
        (pane.storedValueValid || pane.reason == "not_configured") && (goals.storedValueValid || goals.reason == "not_configured");
}
@addMethod(CR4Game)
function TravelerAcquisitionIntent(serial : int, load : int) : bool
{
    return theGame == this && serial > 0 && serial == travelerAcquisitionSerial && load > 0 &&
        travelerPlannerCheckpointLoadSerial == load && travelerPlannerCheckpointReady;
}
@addMethod(CR4Game)
function TravelerAcquisitionNativeCurrent(serial : int, load : int, world : CWorld, journal : CWitcherJournalManager) : bool
{
    if (!TravelerAcquisitionIntent(serial, load) || !world || !journal) return false;
    if (GetJournalManager() != journal || GetWorld() != world) return false;
    return TravelerAcquisitionIntent(serial, load);
}
@addMethod(CR4Game)
function TravelerAcquisitionReset(reason : string) : void
{
    travelerAcquisitionReady = false; travelerAcquisitionBusy = false;
    travelerAcquisitionWorld = NULL; travelerAcquisitionJournal = NULL; travelerAcquisitionLoad = 0;
    travelerAcquisitionSeen.Clear(); travelerAcquisitionPending.Clear(); travelerAcquisitionAttemptedLoad = 0;
    travelerAcquisitionFailure = reason;
    if (travelerAcquisitionSerial < 2147483647) travelerAcquisitionSerial += 1;
}
@wrapMethod(CR4Game)
function OnGameStarting(restored : bool) : void
{
    TravelerAcquisitionReset("loading");
    wrappedMethod(restored);
}
@wrapMethod(CR4Game)
function OnGameEnded() : void
{
    TravelerAcquisitionReset("session_ended");
    wrappedMethod();
}
@addMethod(CR4Game)
function TravelerAcquisitionPairIndex(pairs : array<TravelerJournalAcquisitionPair>, value : TravelerJournalAcquisitionPair) : int
{
    var i : int;
    for (i = 0; i < pairs.Size(); i += 1)
        if (pairs[i].questId == value.questId && pairs[i].objectiveId == value.objectiveId) return i;
    return -1;
}
@addMethod(CR4Game)
function TravelerAcquisitionPair(journal : CWitcherJournalManager, nativeQuest : CJournalQuest, objective : CJournalQuestObjective, out pair : TravelerJournalAcquisitionPair) : bool
{
    var parentQuest : CJournalQuest;
    var resolved : CJournalBase;
    var questTag, objectiveTag : name;
    var questText, objectiveText : string;
    if (!journal || !nativeQuest || !objective) return false;
    parentQuest = objective.GetParentQuest();
    if (!parentQuest || parentQuest.guid != nativeQuest.guid) return false;
    questTag = nativeQuest.GetUniqueScriptTag(); objectiveTag = objective.GetUniqueScriptTag();
    questText = NameToString(questTag); objectiveText = NameToString(objectiveTag);
    if (StrLen(questText) < 1 || StrLen(questText) > 1024 || StrLen(objectiveText) < 1 || StrLen(objectiveText) > 1024) return false;
    resolved = journal.GetEntryByTag(questTag); if (!resolved || resolved.guid != nativeQuest.guid) return false;
    resolved = journal.GetEntryByTag(objectiveTag); if (!resolved || resolved.guid != objective.guid) return false;
    pair.questId = "quest:" + questText; pair.objectiveId = "journal:" + objectiveText;
    pair.questTag = questTag; pair.objectiveTag = objectiveTag;
    pair.questGuid = nativeQuest.guid; pair.objectiveGuid = objective.guid;
    return true;
}
@addMethod(CR4Game)
function TravelerAcquisitionPrime() : string
{
    var load, serial, before, after, i, j, k, children, phases, visited, payload, started, ended : int;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var activated, entries : array<CJournalBase>;
    var statuses : array<EJournalStatus>;
    var known : array<TravelerJournalAcquisitionPair>;
    var pair : TravelerJournalAcquisitionPair;
    var nativeQuest : CJournalQuest;
    var phase : CJournalQuestPhase;
    var objective : CJournalQuestObjective;
    var entryStatus : EJournalStatus;
    var reason : string;
    if (travelerAcquisitionBusy || !travelerPlannerCheckpointReady || theGame != this) return "not_ready";
    load = travelerPlannerCheckpointLoadSerial;
    if (load <= 0 || travelerAcquisitionSerial >= 2147483647) return "serial_unavailable";
    if (travelerAcquisitionAttemptedLoad == load) return "already_attempted";
    travelerAcquisitionSerial += 1; serial = travelerAcquisitionSerial; travelerAcquisitionBusy = true;
    travelerAcquisitionReady = false;
    travelerAcquisitionAttemptedLoad = load;
    if (!TravelerAcquisitionModulesEnabled()) reason = "modules_disabled";
    world = GetWorld(); journal = GetJournalManager(); started = GetLocalTimeAsMilliseconds();
    if (reason == "" && (!world || !journal || started < 0)) reason = "native_context_unavailable";
    if (reason == "")
    {
        before = journal.GetNumberOfActivatedOfType('CJournalQuest');
        if (before < 0 || before > 256) reason = "quest_bound";
        else journal.GetActivatedOfType('CJournalQuest', activated);
        if (activated.Size() != before) reason = "partial_query";
    }
    for (i = 0; i < activated.Size() && reason == ""; i += 1)
    {
        nativeQuest = (CJournalQuest)activated[i];
        if (!nativeQuest) { reason = "invalid_quest"; break; }
        entryStatus = journal.GetEntryStatus(nativeQuest); entries.PushBack(nativeQuest); statuses.PushBack(entryStatus);
        if (entryStatus == JS_Inactive) continue;
        if (entryStatus != JS_Active && entryStatus != JS_Success && entryStatus != JS_Failed) { reason = "invalid_status"; break; }
        children = nativeQuest.GetNumChildren();
        if (children < 0 || children > 256) { reason = "hierarchy_bound"; break; }
        for (j = 0; j < children && reason == ""; j += 1)
        {
            visited += 1; if (visited > 8192) { reason = "visit_bound"; break; }
            phase = (CJournalQuestPhase)nativeQuest.GetChild(j); if (!phase) continue;
            phases = phase.GetNumChildren();
            if (phases < 0 || phases > 512) { reason = "hierarchy_bound"; break; }
            for (k = 0; k < phases && reason == ""; k += 1)
            {
                visited += 1; if (visited > 8192) { reason = "visit_bound"; break; }
                objective = (CJournalQuestObjective)phase.GetChild(k); if (!objective) { reason = "invalid_objective"; break; }
                entryStatus = journal.GetEntryStatus(objective); entries.PushBack(objective); statuses.PushBack(entryStatus);
                if (entryStatus == JS_Inactive) continue;
                if (entryStatus != JS_Active && entryStatus != JS_Success && entryStatus != JS_Failed) { reason = "invalid_status"; break; }
                if (!TravelerAcquisitionPair(journal, nativeQuest, objective, pair)) { reason = "invalid_identity"; break; }
                if (known.Size() >= 4096 || TravelerAcquisitionPairIndex(known, pair) >= 0) { reason = "objective_bound_or_duplicate"; break; }
                payload += StrLen(pair.questId) + StrLen(pair.objectiveId); if (payload > 262144) { reason = "identity_payload_bound"; break; }
                known.PushBack(pair);
            }
        }
        ended = GetLocalTimeAsMilliseconds();
        if (ended < started || ended - started > 25) reason = "latency_bound";
    }
    for (i = 0; i < entries.Size() && reason == ""; i += 1)
        if (journal.GetEntryStatus(entries[i]) != statuses[i]) reason = "journal_changed";
    if (reason == "")
    {
        after = journal.GetNumberOfActivatedOfType('CJournalQuest');
        if (after != before) reason = "journal_changed";
    }
    ended = GetLocalTimeAsMilliseconds();
    if (reason == "" && (ended < started || ended - started > 25)) reason = "latency_bound";
    if (!TravelerAcquisitionNativeCurrent(serial, load, world, journal))
    { TravelerAcquisitionInvalidate(serial, "context_changed"); return "context_changed"; }
    travelerAcquisitionBusy = false;
    travelerAcquisitionFailure = reason;
    if (reason != "") return reason;
    travelerAcquisitionSeen = known; travelerAcquisitionPending.Clear();
    travelerAcquisitionWorld = world; travelerAcquisitionJournal = journal; travelerAcquisitionLoad = load;
    travelerAcquisitionReady = true;
    LogChannel('TheTravelerProbe', "TRAVELER_ACQUISITIONS|stage=baseline|success=true|load=" + load + "|serial=" + serial + "|known=" + known.Size() + "|pending=0|scope=loaded_native_revealed");
    return "";
}
@wrapMethod(CR4Game)
function OnTick() : void
{
    wrappedMethod();
    if (theGame == this && travelerPlannerCheckpointReady && !travelerAcquisitionBusy && travelerAcquisitionAttemptedLoad != travelerPlannerCheckpointLoadSerial)
        TravelerAcquisitionPrime();
}
@addMethod(CR4Game)
function TravelerAcquisitionObserve(nativeQuest : CJournalQuest, objective : CJournalQuestObjective) : bool
{
    var serial, load : int;
    var pair : TravelerJournalAcquisitionPair;
    var parentState, objectiveState : EJournalStatus;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    if (travelerAcquisitionBusy) { TravelerAcquisitionInvalidate(travelerAcquisitionSerial, "journal_changed_during_read"); return false; }
    if (!travelerAcquisitionReady || travelerAcquisitionSerial >= 2147483647) return false;
    travelerAcquisitionSerial += 1; serial = travelerAcquisitionSerial; load = travelerAcquisitionLoad;
    travelerAcquisitionBusy = true; world = travelerAcquisitionWorld; journal = travelerAcquisitionJournal;
    if (!TravelerAcquisitionModulesEnabled() || !TravelerAcquisitionNativeCurrent(serial, load, world, journal))
    { TravelerAcquisitionInvalidate(serial, "modules_or_context_changed"); return false; }
    if (!TravelerAcquisitionPair(journal, nativeQuest, objective, pair))
    { if (TravelerAcquisitionIntent(serial, load)) { travelerAcquisitionBusy = false; travelerAcquisitionFailure = "event_identity_unavailable"; } return false; }
    parentState = journal.GetEntryStatus(nativeQuest); objectiveState = journal.GetEntryStatus(objective);
    if (!TravelerAcquisitionNativeCurrent(serial, load, world, journal))
    { TravelerAcquisitionInvalidate(serial, "context_changed"); return false; }
    travelerAcquisitionBusy = false;
    if (parentState != JS_Active || objectiveState != JS_Active || TravelerAcquisitionPairIndex(travelerAcquisitionSeen, pair) >= 0) return false;
    if (travelerAcquisitionSeen.Size() >= 4096 || travelerAcquisitionPending.Size() >= 64)
    { travelerAcquisitionFailure = "event_bound"; travelerAcquisitionReady = false; return false; }
    travelerAcquisitionSeen.PushBack(pair); travelerAcquisitionPending.PushBack(pair);
    LogChannel('TheTravelerProbe', "TRAVELER_ACQUISITIONS|stage=observed|load=" + load + "|serial=" + serial + "|pending=" + travelerAcquisitionPending.Size() + "|source=stock_journal_event|prerequisites_known=false");
    return true;
}
@wrapMethod(CR4ScriptedHud)
function OnQuestObjectiveEvent(nativeQuest : CJournalQuest, objective : CJournalQuestObjective) : void
{
    var game : CR4Game;
    var serial : int;
    game = theGame;
    if (game) serial = game.TravelerAcquisitionEventToken();
    wrappedMethod(nativeQuest, objective);
    if (game && theGame == game && game.GetHud() == this && game.TravelerAcquisitionEventCurrent(serial))
        game.TravelerAcquisitionObserve(nativeQuest, objective);
}

// Invalidation preserves the attempt marker. A world/journal replacement cannot
// establish a later baseline and silently label a partial session as complete.
@addMethod(CR4Game)
function TravelerAcquisitionInvalidate(serial : int, reason : string) : void
{
    if (serial != travelerAcquisitionSerial) return;
    travelerAcquisitionReady = false; travelerAcquisitionBusy = false;
    travelerAcquisitionFailure = reason;
    travelerAcquisitionPending.Clear();
    if (travelerAcquisitionSerial < 2147483647) travelerAcquisitionSerial += 1;
}
@addMethod(CR4Game)
function TravelerAcquisitionReadPending() : TravelerJournalAcquisitionRead
{
    var result : TravelerJournalAcquisitionRead;
    var i, serial, load, revision : int;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var nativeQuest : CJournalQuest;
    var objective : CJournalQuestObjective;
    var pair : TravelerJournalAcquisitionPair;
    var expectedQuestId, expectedObjectiveId : string;
    result.reason = travelerAcquisitionFailure;
    if (!travelerAcquisitionReady || travelerAcquisitionBusy) return result;
    serial = travelerAcquisitionSerial; load = travelerAcquisitionLoad;
    world = travelerAcquisitionWorld; journal = travelerAcquisitionJournal;
    revision = travelerPlannerCheckpointRevision;
    if (!TravelerAcquisitionModulesEnabled() || !TravelerAcquisitionNativeCurrent(serial, load, world, journal))
    { TravelerAcquisitionInvalidate(serial, "modules_or_context_changed"); result.reason = "context_changed"; return result; }
    for (i = 0; i < travelerAcquisitionPending.Size(); i += 1)
    {
        pair = travelerAcquisitionPending[i];
        expectedQuestId = pair.questId; expectedObjectiveId = pair.objectiveId;
        nativeQuest = (CJournalQuest)journal.GetEntryByTag(pair.questTag);
        objective = (CJournalQuestObjective)journal.GetEntryByTag(pair.objectiveTag);
        if (!nativeQuest || !objective || nativeQuest.guid != pair.questGuid || objective.guid != pair.objectiveGuid) continue;
        if (!TravelerAcquisitionPair(journal, nativeQuest, objective, pair)) continue;
        if (pair.questId != expectedQuestId || pair.objectiveId != expectedObjectiveId) continue;
        if (journal.GetEntryStatus(nativeQuest) == JS_Active && journal.GetEntryStatus(objective) == JS_Active)
            result.pairs.PushBack(pair);
    }
    if (!TravelerAcquisitionNativeCurrent(serial, load, world, journal) || travelerPlannerCheckpointRevision != revision)
    { result.pairs.Clear(); result.reason = "context_changed"; return result; }
    result.success = true; result.reason = ""; result.serial = serial;
    result.loadSerial = load; result.checkpointRevision = revision;
    return result;
}
@addMethod(CR4MapMenu)
function TravelerAcquisitionPublish(snapshot : CScriptedFlashObject) : void
{
    var read : TravelerJournalAcquisitionRead;
    var values : CScriptedFlashArray;
    var row : CScriptedFlashObject;
    var game : CR4Game;
    var i : int;
    game = theGame;
    if (game) read = game.TravelerAcquisitionReadPending();
    values = GetMenuFlashValueStorage().CreateTempFlashArray();
    for (i = 0; i < read.pairs.Size() && read.success; i += 1)
    {
        row = GetMenuFlashValueStorage().CreateTempFlashObject();
        row.SetMemberFlashString("questId", read.pairs[i].questId);
        row.SetMemberFlashString("id", read.pairs[i].objectiveId);
        values.PushBackFlashObject(row);
    }
    if (!game || game != theGame || !game.TravelerAcquisitionReadCurrent(read))
    { read.success = false; read.reason = "context_changed"; values = GetMenuFlashValueStorage().CreateTempFlashArray(); }
    snapshot.SetMemberFlashBool("acquisitionReady", read.success);
    snapshot.SetMemberFlashString("acquisitionReason", read.reason);
    snapshot.SetMemberFlashInt("acquisitionLoad", read.loadSerial);
    snapshot.SetMemberFlashInt("acquisitionRevision", read.checkpointRevision);
    snapshot.SetMemberFlashInt("acquisitionSerial", read.serial);
    snapshot.SetMemberFlashArray("acquisitions", values);
}

@addMethod(CR4Game)
function TravelerAcquisitionEventToken() : int
{
    if (travelerAcquisitionBusy) TravelerAcquisitionInvalidate(travelerAcquisitionSerial, "journal_changed_during_read");
    if (!travelerAcquisitionReady) return 0;
    return travelerAcquisitionSerial;
}
@addMethod(CR4Game)
function TravelerAcquisitionEventCurrent(serial : int) : bool
{
    return serial > 0 && travelerAcquisitionReady && serial == travelerAcquisitionSerial;
}
@addMethod(CR4Game)
function TravelerAcquisitionObserveQuest(nativeQuest : CJournalQuest) : void
{
    var i, j, children, count, visited, started, ended, serial, load : int;
    var phase : CJournalQuestPhase;
    var objective : CJournalQuestObjective;
    var objectives : array<CJournalQuestObjective>;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    if (!nativeQuest || !travelerAcquisitionReady || travelerAcquisitionBusy) return;
    serial = travelerAcquisitionSerial; load = travelerAcquisitionLoad;
    world = travelerAcquisitionWorld; journal = travelerAcquisitionJournal;
    if (!TravelerAcquisitionNativeCurrent(serial, load, world, journal))
    { TravelerAcquisitionInvalidate(serial, "context_changed"); return; }
    started = GetLocalTimeAsMilliseconds(); children = nativeQuest.GetNumChildren();
    if (children < 0 || children > 256 || started < 0)
    { TravelerAcquisitionInvalidate(serial, "event_hierarchy_bound"); return; }
    for (i = 0; i < children; i += 1)
    {
        phase = (CJournalQuestPhase)nativeQuest.GetChild(i); if (!phase) continue;
        count = phase.GetNumChildren();
        if (count < 0 || count > 512) { TravelerAcquisitionInvalidate(serial, "event_hierarchy_bound"); return; }
        for (j = 0; j < count; j += 1)
        {
            visited += 1;
            if (visited > 8192) { TravelerAcquisitionInvalidate(serial, "event_visit_bound"); return; }
            objective = (CJournalQuestObjective)phase.GetChild(j);
            if (!objective) { TravelerAcquisitionInvalidate(serial, "invalid_objective"); return; }
            objectives.PushBack(objective);
        }
        ended = GetLocalTimeAsMilliseconds();
        if (ended < started || ended - started > 25) { TravelerAcquisitionInvalidate(serial, "event_latency_bound"); return; }
    }
    if (!TravelerAcquisitionNativeCurrent(serial, load, world, journal))
    { TravelerAcquisitionInvalidate(serial, "context_changed"); return; }
    for (i = 0; i < objectives.Size(); i += 1)
    {
        TravelerAcquisitionObserve(nativeQuest, objectives[i]);
        ended = GetLocalTimeAsMilliseconds();
        if (ended < started || ended - started > 25)
        { TravelerAcquisitionInvalidate(travelerAcquisitionSerial, "event_latency_bound"); return; }
    }
}
@wrapMethod(CR4ScriptedHud)
function OnQuestEvent(nativeQuest : CJournalQuest) : void
{
    var game : CR4Game;
    var serial : int;
    game = theGame;
    if (game) serial = game.TravelerAcquisitionEventToken();
    wrappedMethod(nativeQuest);
    if (game && theGame == game && game.GetHud() == this && game.TravelerAcquisitionEventCurrent(serial))
        game.TravelerAcquisitionObserveQuest(nativeQuest);
}

@addMethod(CR4Game)
function TravelerAcquisitionReadCurrent(read : TravelerJournalAcquisitionRead) : bool
{
    return read.success && travelerAcquisitionReady &&
        TravelerAcquisitionNativeCurrent(read.serial, read.loadSerial, travelerAcquisitionWorld, travelerAcquisitionJournal) &&
        travelerPlannerCheckpointRevision == read.checkpointRevision;
}

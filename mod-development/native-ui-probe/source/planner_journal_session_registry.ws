// PRIVATE schema2 candidate: session-only typed GUID registry, not deployed.
// IDs have meaning only inside the exact map/GUI/world/journal binding generation.
// Never persist IDs or feed them to manual itinerary. No GUID string conversion.
// Registry stores typed CGUID values; indices are opaque handles, not authored identity.
// A failed query publishes no rows. Registry capacity includes previously revealed rows.
// Native synchronous-read stability and runtime latency remain unverified.
@addField(CR4GuiManager)
private var travelerSessionJournalOwnerSerial : int;
@addMethod(CR4GuiManager)
function TravelerSessionJournalAllocateOwner() : int
{
    if (travelerSessionJournalOwnerSerial < 0 || travelerSessionJournalOwnerSerial >= 2147483647) return 0;
    travelerSessionJournalOwnerSerial += 1;
    return travelerSessionJournalOwnerSerial;
}
@addField(CR4MapMenu)
private var travelerSessionJournalOwner : string;
@addField(CR4MapMenu)
private var travelerSessionJournalGeneration : int;
@addField(CR4MapMenu)
private var travelerSessionJournalLastRequest : int;
@addField(CR4MapMenu)
private var travelerSessionJournalRequestActive : bool;
@addField(CR4MapMenu)
private var travelerSessionJournalActive : bool;
@addField(CR4MapMenu)
private var travelerSessionJournalCatalogueComplete : bool;
@addField(CR4MapMenu)
private var travelerSessionJournalWorld : CWorld;
@addField(CR4MapMenu)
private var travelerSessionJournalManager : CWitcherJournalManager;
@addField(CR4MapMenu)
private var travelerSessionJournalGUI : CR4GuiManager;
@addField(CR4MapMenu)
private var travelerSessionJournalGuids : array<CGUID>;
@addField(CR4MapMenu)
private var travelerSessionJournalParents : array<CGUID>;
@addField(CR4MapMenu)
private var travelerSessionJournalKinds : array<string>;
@addField(CR4MapMenu)
private var travelerSessionJournalIds : array<string>;
@addField(CR4MapMenu)
private var travelerSessionJournalPublished : array<string>;

@addMethod(CR4MapMenu)
function TravelerSessionJournalClearRegistry() : void
{
    travelerSessionJournalGuids.Clear();
    travelerSessionJournalParents.Clear();
    travelerSessionJournalKinds.Clear();
    travelerSessionJournalIds.Clear();
    travelerSessionJournalPublished.Clear();
    travelerSessionJournalCatalogueComplete = false;
}
@addMethod(CR4MapMenu)
function TravelerSessionJournalContextMatches(context : string) : bool
{
    var prefix : string;
    prefix = travelerSessionJournalOwner + ":g:" + travelerSessionJournalGeneration + ":";
    return travelerSessionJournalActive && StrLen(context) > StrLen(prefix) && StrLen(context) <= 128 && StrMid(context, 0, StrLen(prefix)) == prefix;
}
@addMethod(CR4MapMenu)
function TravelerSessionJournalBindingCurrent(context : string) : bool
{
    if (!TravelerSessionJournalContextMatches(context) || !theGame) return false;
    return theGame.GetGuiManager() == travelerSessionJournalGUI && theGame.GetWorld() == travelerSessionJournalWorld && theGame.GetJournalManager() == travelerSessionJournalManager;
}
@addMethod(CR4MapMenu)
function TravelerSessionJournalAcceptRequest(requestId : int, context : string) : string
{
    if (!travelerSessionJournalActive) return "browser_not_bound";
    if (!TravelerSessionJournalContextMatches(context)) return "foreign_owner";
    if (!TravelerSessionJournalBindingCurrent(context)) return "owner_changed";
    if (requestId <= 0 || requestId <= travelerSessionJournalLastRequest) return "stale_request";
    travelerSessionJournalLastRequest = requestId;
    travelerSessionJournalRequestActive = true;
    return "";
}
@addMethod(CR4MapMenu)
function TravelerSessionJournalRequestCurrent(requestId : int, context : string) : bool
{
    return travelerSessionJournalRequestActive && requestId > 0 && requestId == travelerSessionJournalLastRequest && TravelerSessionJournalBindingCurrent(context);
}
@addMethod(CR4MapMenu)
function TravelerSessionJournalCompleteRequest(requestId : int, context : string) : void
{
    if (requestId > 0 && requestId == travelerSessionJournalLastRequest && TravelerSessionJournalContextMatches(context)) travelerSessionJournalRequestActive = false;
}
@addMethod(CR4MapMenu)
event OnPlannerOpenSessionJournalBrowser(seed : string) : void
{
    var gui : CR4GuiManager;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var flash : CScriptedFlashSprite;
    var configure : CScriptedFlashFunction;
    var serial : int;
    if (theGame && TravelerSessionCatalogueTagValid(seed) && travelerSessionJournalGeneration >= 0 && travelerSessionJournalGeneration < 2147483647)
    {
        gui = theGame.GetGuiManager(); world = theGame.GetWorld(); journal = theGame.GetJournalManager(); flash = GetMenuFlash();
        if (gui && world && journal && flash && (travelerSessionJournalOwner == "" || travelerSessionJournalGUI == gui))
        {
            configure = flash.GetMemberFlashFunction("ConfigureTravelerSessionJournalBrowser");
            if (configure)
            {
                if (travelerSessionJournalOwner == "")
                {
                    serial = gui.TravelerSessionJournalAllocateOwner();
                    if (serial > 0) travelerSessionJournalOwner = "session-journal:" + serial;
                }
                if (travelerSessionJournalOwner != "")
                {
                    travelerSessionJournalGeneration += 1;
                    travelerSessionJournalLastRequest = 0;
                    travelerSessionJournalRequestActive = false;
                    TravelerSessionJournalClearRegistry();
                    travelerSessionJournalWorld = world; travelerSessionJournalManager = journal; travelerSessionJournalGUI = gui;
                    travelerSessionJournalActive = true;
                    configure.InvokeSelfThreeArgs(FlashArgString(seed), FlashArgString(travelerSessionJournalOwner), FlashArgInt(travelerSessionJournalGeneration));
                }
            }
        }
    }
}
@addMethod(CR4MapMenu)
event OnPlannerCloseSessionJournalBrowser(owner : string, generation : int) : void
{
    if (travelerSessionJournalActive && owner == travelerSessionJournalOwner && generation == travelerSessionJournalGeneration)
    {
        travelerSessionJournalActive = false; travelerSessionJournalRequestActive = false;
        travelerSessionJournalWorld = NULL; travelerSessionJournalManager = NULL;
        TravelerSessionJournalClearRegistry();
    }
}
@addMethod(CR4MapMenu)
event OnPlannerCancelSessionJournalRequest(requestId : int, context : string) : void
{
    if (requestId > 0 && requestId >= travelerSessionJournalLastRequest && TravelerSessionJournalBindingCurrent(context))
    { travelerSessionJournalLastRequest = requestId; travelerSessionJournalRequestActive = false; }
}
@addMethod(CR4MapMenu)
function TravelerSessionJournalRegister(journalEntry : CJournalBase, parentQuest : CJournalQuest, kind : string) : string
{
    var i : int;
    var resolved : CJournalBase;
    var resolvedQuest : CJournalQuest;
    var resolvedObjective : CJournalQuestObjective;
    var resolvedParent : CJournalQuest;
    if (!journalEntry || !parentQuest || !travelerSessionJournalManager || (kind != "quest" && kind != "objective")) return "";
    resolved = travelerSessionJournalManager.GetEntryByGuid(journalEntry.guid);
    if (!resolved || resolved.guid != journalEntry.guid || !travelerSessionJournalActive || !theGame || theGame.GetJournalManager() != travelerSessionJournalManager || theGame.GetWorld() != travelerSessionJournalWorld || theGame.GetGuiManager() != travelerSessionJournalGUI) return "";
    if (kind == "quest")
    {
        resolvedQuest = (CJournalQuest)resolved;
        if (!resolvedQuest || resolvedQuest.guid != parentQuest.guid) return "";
    }
    else
    {
        resolvedObjective = (CJournalQuestObjective)resolved;
        if (!resolvedObjective) return "";
        resolvedParent = resolvedObjective.GetParentQuest();
        if (!resolvedParent || resolvedParent.guid != parentQuest.guid) return "";
    }
    for (i = 0; i < travelerSessionJournalGuids.Size(); i += 1)
        if (travelerSessionJournalGuids[i] == journalEntry.guid)
        {
            if (travelerSessionJournalKinds[i] != kind || travelerSessionJournalParents[i] != parentQuest.guid) return "";
            return travelerSessionJournalIds[i];
        }
    if (travelerSessionJournalGuids.Size() >= 4352) return "";
    travelerSessionJournalGuids.PushBack(journalEntry.guid);
    travelerSessionJournalParents.PushBack(parentQuest.guid);
    travelerSessionJournalKinds.PushBack(kind);
    travelerSessionJournalIds.PushBack("session-" + kind + ":" + travelerSessionJournalOwner + ":g:" + travelerSessionJournalGeneration + ":h:" + travelerSessionJournalGuids.Size());
    return travelerSessionJournalIds[travelerSessionJournalIds.Size() - 1];
}
@addMethod(CR4MapMenu)
function TravelerSessionJournalResolve(id : string, kind : string) : CJournalBase
{
    var i : int;
    var resolved : CJournalBase;
    if (!travelerSessionJournalCatalogueComplete || !travelerSessionJournalPublished.Contains(id) || !travelerSessionJournalManager) return NULL;
    for (i = 0; i < travelerSessionJournalIds.Size(); i += 1)
        if (travelerSessionJournalIds[i] == id && travelerSessionJournalKinds[i] == kind)
        {
            resolved = travelerSessionJournalManager.GetEntryByGuid(travelerSessionJournalGuids[i]);
            if (!resolved || resolved.guid != travelerSessionJournalGuids[i]) return NULL;
            return resolved;
        }
    return NULL;
}

@addMethod(CR4MapMenu)
function TravelerSessionCatalogueTagValid(value : string) : bool
{
    var i : int;
    if (StrLen(value) < 1 || StrLen(value) > 88)
        return false;
    for (i = 0; i < StrLen(value); i += 1)
        if (StrFindFirst("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:/-", StrMid(value, i, 1)) < 0)
            return false;
    return true;
}

@addMethod(CR4MapMenu)
function TravelerSessionCatalogueReceiptContext(value : string) : string
{
    var i : int;
    if (StrLen(value) < 1 || StrLen(value) > 128) return "invalid";
    for (i = 0; i < StrLen(value); i += 1)
        if (StrFindFirst("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:/-", StrMid(value, i, 1)) < 0)
            return "redacted";
    return value;
}

@addMethod(CR4MapMenu)
event OnPlannerRequestSessionJournalCatalogue(requestId : int, context : string) : void
{
    var journal : CWitcherJournalManager;
    var activated, seenEntries : array<CJournalBase>;
    var seenTags, validationTags : array<string>;
    var seenStatuses : array<EJournalStatus>;
    var currentQuest, parentQuest : CJournalQuest;
    var phase : CJournalQuestPhase;
    var objective : CJournalQuestObjective;
    var pin : CJournalQuestMapPin;
    var child, resolved : CJournalBase;
    var snapshot, questRow, objectiveRow : CScriptedFlashObject;
    var quests, objectives : CScriptedFlashArray;
    var questStatus, objectiveStatus : EJournalStatus;
    var questTag, objectiveTag : name;
    var questId, objectiveId, tagText, reason, questState, objectiveState : string;
    var i, j, k, l, n, countBefore, visited, childCount, phaseCount, pinCount, objectiveCount : int;
    var hasPin, duplicate, requestAccepted : bool;
    var publishedQuestCount, publishedObjectiveCount, localFinished, localMilliseconds : int;
    var localStarted : int = -1;
    var receiptResult : string;

    // Positive guard avoids bare event returns used by older annotation compilers.
    if (requestId > 0)
    {
        if (theGame) localStarted = theGame.GetLocalTimeAsMilliseconds();
        snapshot = GetMenuFlashValueStorage().CreateTempFlashObject();
        quests = GetMenuFlashValueStorage().CreateTempFlashArray();
        objectives = GetMenuFlashValueStorage().CreateTempFlashArray();
        snapshot.SetMemberFlashInt("schemaVersion", 2);
        snapshot.SetMemberFlashString("identityScope", "session_only");
        snapshot.SetMemberFlashString("owner", travelerSessionJournalOwner);
        snapshot.SetMemberFlashInt("bindingGeneration", travelerSessionJournalGeneration);
        snapshot.SetMemberFlashInt("requestId", requestId);
        snapshot.SetMemberFlashString("context", "");
        snapshot.SetMemberFlashString("scope", "activated_quests_revealed_objectives");
        snapshot.SetMemberFlashString("dependencyCoverage", "unknown");
        snapshot.SetMemberFlashString("eligibilityMeaning", "native_active_only");
        snapshot.SetMemberFlashInt("maxQuests", 256);
        snapshot.SetMemberFlashInt("maxObjectives", 4096);

        if (StrLen(context) < 1 || StrLen(context) > 128)
            reason = "invalid_context";
        else
            snapshot.SetMemberFlashString("context", context);
        if (reason == "")
        {
            reason = TravelerSessionJournalAcceptRequest(requestId, context);
            requestAccepted = reason == "";
            if (requestAccepted) travelerSessionJournalCatalogueComplete = false;
        }
        if (reason == "" && !theGame)
            reason = "no_session";
        if (reason == "")
        {
            journal = theGame.GetJournalManager();
            if (!journal)
                reason = "no_journal";
        }
        if (reason == "")
        {
            countBefore = journal.GetNumberOfActivatedOfType('CJournalQuest');
            if (countBefore < 0 || countBefore > 256)
                reason = "quest_bound";
            else
            {
                journal.GetActivatedOfType('CJournalQuest', activated);
                if (activated.Size() != countBefore)
                    reason = "partial_quest_query";
            }
        }
        for (i = 0; i < activated.Size() && reason == ""; i += 1)
        {
            currentQuest = (CJournalQuest)activated[i];
            if (!currentQuest)
            {
                reason = "invalid_quest";
                break;
            }
            questStatus = journal.GetEntryStatus(currentQuest);
            seenEntries.PushBack(currentQuest);
            seenStatuses.PushBack(questStatus);
            validationTags.PushBack("");
            if (questStatus == JS_Inactive)
                continue;
            if (questStatus != JS_Active && questStatus != JS_Success && questStatus != JS_Failed)
            {
                reason = "unsupported_status";
                break;
            }
            questId = TravelerSessionJournalRegister(currentQuest, currentQuest, "quest");
            if (questId == "") { reason = "registry_identity_unavailable"; break; }
            duplicate = seenTags.Contains(questId);
            if (duplicate) { reason = "duplicate_identity"; break; }
            seenTags.PushBack(questId);
            validationTags[validationTags.Size() - 1] = questId;
            questState = "active";
            if (questStatus == JS_Success) questState = "completed";
            else if (questStatus == JS_Failed) questState = "failed";
            questRow = GetMenuFlashValueStorage().CreateTempFlashObject();
            questRow.SetMemberFlashString("id", questId);
            questRow.SetMemberFlashString("title", GetLocStringById(currentQuest.GetTitleStringId()));
            questRow.SetMemberFlashString("state", questState);
            questRow.SetMemberFlashInt("nativeStatus", questStatus);
            quests.PushBackFlashObject(questRow);
            childCount = currentQuest.GetNumChildren();
            if (childCount < 0 || childCount > 256)
                reason = "hierarchy_bound";
            for (j = 0; j < childCount && reason == ""; j += 1)
            {
                visited += 1;
                if (visited > 8192) { reason = "visit_bound"; break; }
                child = currentQuest.GetChild(j);
                if (!child) { reason = "invalid_hierarchy"; break; }
                phase = (CJournalQuestPhase)child;
                if (!phase) continue;
                phaseCount = phase.GetNumChildren();
                if (phaseCount < 0 || phaseCount > 512) { reason = "hierarchy_bound"; break; }
                for (k = 0; k < phaseCount && reason == ""; k += 1)
                {
                    visited += 1;
                    if (visited > 8192) { reason = "visit_bound"; break; }
                    objective = (CJournalQuestObjective)phase.GetChild(k);
                    if (!objective) { reason = "invalid_hierarchy"; break; }
                    objectiveStatus = journal.GetEntryStatus(objective);
                    seenEntries.PushBack(objective);
                    seenStatuses.PushBack(objectiveStatus);
                    validationTags.PushBack("");
                    if (objectiveStatus == JS_Inactive) continue;
                    if (objectiveStatus != JS_Active && objectiveStatus != JS_Success && objectiveStatus != JS_Failed)
                    { reason = "unsupported_status"; break; }
                    objectiveCount += 1;
                    if (objectiveCount > 4096) { reason = "objective_bound"; break; }
                    parentQuest = objective.GetParentQuest();
                    if (!parentQuest || parentQuest.guid != currentQuest.guid) { reason = "parent_mismatch"; break; }
                    objectiveId = TravelerSessionJournalRegister(objective, currentQuest, "objective");
                    if (objectiveId == "") { reason = "registry_identity_unavailable"; break; }
                    duplicate = seenTags.Contains(objectiveId);
                    if (duplicate) { reason = "duplicate_identity"; break; }
                    seenTags.PushBack(objectiveId);
                    validationTags[validationTags.Size() - 1] = objectiveId;
                    objectiveState = "active";
                    if (objectiveStatus == JS_Success) objectiveState = "completed";
                    else if (objectiveStatus == JS_Failed) objectiveState = "failed";
                    hasPin = false;
                    pinCount = objective.GetNumChildren();
                    if (pinCount < 0 || pinCount > 128) { reason = "hierarchy_bound"; break; }
                    for (l = 0; l < pinCount; l += 1)
                    {
                        visited += 1;
                        if (visited > 8192) { reason = "visit_bound"; break; }
                        child = objective.GetChild(l);
                        if (!child) { reason = "invalid_hierarchy"; break; }
                        pin = (CJournalQuestMapPin)child;
                        if (pin && pin.GetMapPinID() != '') hasPin = true;
                    }
                    if (reason != "") break;
                    objectiveRow = GetMenuFlashValueStorage().CreateTempFlashObject();
                    objectiveRow.SetMemberFlashString("id", objectiveId);
                    objectiveRow.SetMemberFlashString("questId", questId);
                    objectiveRow.SetMemberFlashString("title", GetLocStringById(objective.GetTitleStringId()) + GetQuestObjectiveCounterText(objective));
                    objectiveRow.SetMemberFlashString("state", objectiveState);
                    objectiveRow.SetMemberFlashInt("nativeStatus", objectiveStatus);
                    objectiveRow.SetMemberFlashBool("nativeActive", objectiveStatus == JS_Active);
                    objectiveRow.SetMemberFlashBool("completed", objectiveStatus == JS_Success);
                    objectiveRow.SetMemberFlashBool("eligible", objectiveStatus == JS_Active && questStatus == JS_Active);
                    objectiveRow.SetMemberFlashBool("hasPin", hasPin);
                    objectiveRow.SetMemberFlashBool("mutuallyExclusive", objective.IsMutuallyExclusive());
                    objectiveRow.SetMemberFlashString("dependencyCoverage", "unknown");
                    objectives.PushBackFlashObject(objectiveRow);
                }
            }
        }
        if (reason == "" && journal.GetNumberOfActivatedOfType('CJournalQuest') != countBefore)
            reason = "journal_changed";
        for (n = 0; n < seenEntries.Size() && reason == ""; n += 1)
        {
            if (journal.GetEntryStatus(seenEntries[n]) != seenStatuses[n])
                reason = "journal_changed";
            else if (validationTags[n] != "")
            {
                resolved = journal.GetEntryByGuid(seenEntries[n].guid);
                if (!resolved || resolved.guid != seenEntries[n].guid) reason = "journal_changed";
                objective = (CJournalQuestObjective)seenEntries[n];
                if (objective)
                {
                    parentQuest = objective.GetParentQuest();
                    if (!parentQuest || TravelerSessionJournalRegister(objective, parentQuest, "objective") != validationTags[n]) reason = "journal_changed";
                }
            }
        }
        if (reason == "" && !theGame)
            reason = "session_changed";
        else if (reason == "" && theGame.GetJournalManager() != journal)
            reason = "session_changed";
        if (requestAccepted && !TravelerSessionJournalRequestCurrent(requestId, context)) reason = "owner_changed";
        if (reason == "")
        {
            travelerSessionJournalPublished = seenTags;
            travelerSessionJournalCatalogueComplete = true;
        }
        if (reason != "")
        {
            // A rejected/partial read must never look like authoritative absence.
            quests = GetMenuFlashValueStorage().CreateTempFlashArray();
            objectives = GetMenuFlashValueStorage().CreateTempFlashArray();
        }
        snapshot.SetMemberFlashBool("complete", reason == "");
        snapshot.SetMemberFlashString("reason", reason);
        snapshot.SetMemberFlashArray("quests", quests);
        snapshot.SetMemberFlashArray("objectives", objectives);
        publishedQuestCount = quests.GetLength();
        publishedObjectiveCount = objectives.GetLength();
        GetMenuFlashValueStorage().SetFlashObject("map.planner.session.journal.catalogue", snapshot);
        // Receipt measures this synchronous handler including publication, not rendering.
        // -1 means no validated same-session monotonic local clock interval.
        localMilliseconds = -1;
        if (theGame && journal && theGame.GetJournalManager() == journal && localStarted >= 0 && reason != "session_changed")
        {
            localFinished = theGame.GetLocalTimeAsMilliseconds();
            if (localFinished >= localStarted) localMilliseconds = localFinished - localStarted;
        }
        receiptResult = "ok";
        if (reason != "") receiptResult = reason;
        LogChannel('TheTravelerProbe', "TRAVELER_SESSION_JOURNAL|request=" + requestId + "|context=" + TravelerSessionCatalogueReceiptContext(context) + "|result=" + receiptResult + "|quests=" + publishedQuestCount + "|objectives=" + publishedObjectiveCount + "|visited=" + visited + "|local_ms=" + localMilliseconds);
        if (requestAccepted) TravelerSessionJournalCompleteRequest(requestId, context);
    }
}

@addMethod(CR4MapMenu)
function TravelerSessionJournalPairCurrent(questId : string, objectiveId : string, selectedQuest : CJournalQuest, selectedObjective : CJournalQuestObjective, questStatus : EJournalStatus, objectiveStatus : EJournalStatus, requestId : int, context : string) : bool
{
    var currentQuest, parentQuest : CJournalQuest;
    var currentObjective : CJournalQuestObjective;
    if (!TravelerSessionJournalRequestCurrent(requestId, context)) return false;
    currentQuest = (CJournalQuest)TravelerSessionJournalResolve(questId, "quest");
    currentObjective = (CJournalQuestObjective)TravelerSessionJournalResolve(objectiveId, "objective");
    if (!currentQuest || !currentObjective || currentQuest.guid != selectedQuest.guid || currentObjective.guid != selectedObjective.guid) return false;
    parentQuest = currentObjective.GetParentQuest();
    if (!parentQuest || parentQuest.guid != currentQuest.guid) return false;
    if (travelerSessionJournalManager.GetEntryStatus(currentQuest) != questStatus || travelerSessionJournalManager.GetEntryStatus(currentObjective) != objectiveStatus) return false;
    return TravelerSessionJournalRequestCurrent(requestId, context);
}

@addMethod(CR4MapMenu)
function TravelerSessionDetailState(status : EJournalStatus) : string
{
    if (status == JS_Active) return "active";
    if (status == JS_Success) return "completed";
    if (status == JS_Failed) return "failed";
    return "unknown";
}

@addMethod(CR4MapMenu)
function TravelerSessionReadObjectiveDetails(questId : string, objectiveId : string, requestId : int, context : string, focus : bool) : void
{
    var journal : CWitcherJournalManager;
    var activated : array<CJournalBase>;
    var currentQuest, selectedQuest, parentQuest, trackedQuest : CJournalQuest;
    var phase : CJournalQuestPhase;
    var objective, selectedObjective : CJournalQuestObjective;
    var child, resolved : CJournalBase;
    var group : CJournalQuestDescriptionGroup;
    var descriptionEntry : CJournalQuestDescriptionEntry;
    var descriptions, readDescriptions : array<CJournalQuestDescriptionEntry>;
    var descriptionStatuses, readDescriptionStatuses : array<EJournalStatus>;
    var pin : CJournalQuestMapPin;
    var pinIds : array<name>;
    var envelope, request, fallback : CScriptedFlashObject;
    var pins : CScriptedFlashArray;
    var reason, questTagText, objectiveTagText, prose, questTitle, title : string;
    var i, j, k, n, countBefore, children, phaseChildren, visited, questMatches, objectiveMatches, objectiveCount : int;
    var questStatus, objectiveStatus, descriptionStatus : EJournalStatus;
    var descriptionRead, placed, tracked, focusSubmitted, requestAccepted : bool;

    if (requestId > 0)
    {
        envelope = GetMenuFlashValueStorage().CreateTempFlashObject();
        envelope.SetMemberFlashInt("schemaVersion", 2);
        envelope.SetMemberFlashString("identityScope", "session_only");
        envelope.SetMemberFlashString("owner", travelerSessionJournalOwner);
        envelope.SetMemberFlashInt("bindingGeneration", travelerSessionJournalGeneration);
        envelope.SetMemberFlashInt("requestId", requestId);
        envelope.SetMemberFlashString("context", "");
        envelope.SetMemberFlashString("questId", "");
        envelope.SetMemberFlashString("id", "");
        if (StrLen(questId) <= 96) envelope.SetMemberFlashString("questId", questId);
        if (StrLen(objectiveId) <= 96) envelope.SetMemberFlashString("id", objectiveId);
        envelope.SetMemberFlashBool("focusRequested", focus);
        if (StrLen(context) < 1 || StrLen(context) > 128) reason = "invalid_context";
        else envelope.SetMemberFlashString("context", context);
        if (reason == "" && (StrLen(questId) < 1 || StrLen(questId) > 96 || StrLen(objectiveId) < 1 || StrLen(objectiveId) > 96)) reason = "invalid_identity";
        if (reason == "" && !theGame) reason = "no_session";
        if (reason == "")
        {
            reason = TravelerSessionJournalAcceptRequest(requestId, context);
            requestAccepted = reason == "";
        }
        if (reason == "")
        {
            journal = theGame.GetJournalManager();
            if (!journal) reason = "no_journal";
        }
        if (reason == "")
        {
            countBefore = journal.GetNumberOfActivatedOfType('CJournalQuest');
            if (countBefore < 0 || countBefore > 256) reason = "quest_bound";
            else
            {
                journal.GetActivatedOfType('CJournalQuest', activated);
                if (activated.Size() != countBefore) reason = "partial_quest_query";
            }
        }
        if (reason == "")
        {
            selectedQuest = (CJournalQuest)TravelerSessionJournalResolve(questId, "quest");
            selectedObjective = (CJournalQuestObjective)TravelerSessionJournalResolve(objectiveId, "objective");
            if (!selectedQuest || !selectedObjective) reason = "foreign_or_unpublished_identity";
        }
        for (i = 0; i < activated.Size() && reason == ""; i += 1)
        {
            currentQuest = (CJournalQuest)activated[i];
            if (!currentQuest) { reason = "invalid_quest"; break; }
            if (currentQuest.guid == selectedQuest.guid) questMatches += 1;
            children = currentQuest.GetNumChildren();
            if (children < 0 || children > 256) { reason = "hierarchy_bound"; break; }
            for (j = 0; j < children && reason == ""; j += 1)
            {
                visited += 1;
                if (visited > 8192) { reason = "visit_bound"; break; }
                child = currentQuest.GetChild(j);
                if (!child) { reason = "invalid_hierarchy"; break; }
                phase = (CJournalQuestPhase)child;
                if (!phase) continue;
                phaseChildren = phase.GetNumChildren();
                if (phaseChildren < 0 || phaseChildren > 512) { reason = "hierarchy_bound"; break; }
                for (k = 0; k < phaseChildren; k += 1)
                {
                    visited += 1;
                    if (visited > 8192) { reason = "visit_bound"; break; }
                    objective = (CJournalQuestObjective)phase.GetChild(k);
                    if (!objective) { reason = "invalid_hierarchy"; break; }
                    objectiveCount += 1;
                    if (objectiveCount > 4096) { reason = "objective_bound"; break; }
                    if (objective.guid == selectedObjective.guid)
                    {
                        objectiveMatches += 1;
                        if (currentQuest.guid != selectedQuest.guid) reason = "parent_mismatch";
                    }
                }
            }
        }
        if (reason == "" && (questMatches > 1 || objectiveMatches > 1)) reason = "duplicate_identity";
        if (reason == "" && (questMatches != 1 || objectiveMatches != 1)) reason = "not_found";
        if (reason == "")
        {
            resolved = journal.GetEntryByGuid(selectedQuest.guid);
            if (!resolved || resolved.guid != selectedQuest.guid) reason = "identity_mismatch";
            resolved = journal.GetEntryByGuid(selectedObjective.guid);
            if (!resolved || resolved.guid != selectedObjective.guid) reason = "identity_mismatch";
            parentQuest = selectedObjective.GetParentQuest();
            if (!parentQuest || parentQuest.guid != selectedQuest.guid) reason = "parent_mismatch";
            questStatus = journal.GetEntryStatus(selectedQuest);
            objectiveStatus = journal.GetEntryStatus(selectedObjective);
            if (questStatus == JS_Inactive || objectiveStatus == JS_Inactive) reason = "not_revealed";
            else if (TravelerSessionDetailState(questStatus) == "unknown" || TravelerSessionDetailState(objectiveStatus) == "unknown") reason = "unsupported_status";
        }
        if (reason == "")
        {
            // Stock journalQuestMenu.GetDescription: first group, !=inactive, stable order.
            children = selectedQuest.GetNumChildren();
            if (children < 0 || children > 256) reason = "hierarchy_bound";
            for (i = 0; i < children && reason == ""; i += 1)
            {
                group = (CJournalQuestDescriptionGroup)selectedQuest.GetChild(i);
                if (group && !descriptionRead)
                {
                    descriptionRead = true;
                    n = group.GetNumChildren();
                    if (n < 0 || n > 256) { reason = "description_bound"; break; }
                    for (j = 0; j < n; j += 1)
                    {
                        descriptionEntry = (CJournalQuestDescriptionEntry)group.GetChild(j);
                        if (!descriptionEntry) { reason = "invalid_description"; break; }
                        descriptionStatus = journal.GetEntryStatus(descriptionEntry);
                        readDescriptions.PushBack(descriptionEntry);
                        readDescriptionStatuses.PushBack(descriptionStatus);
                        if (descriptionStatus == JS_Inactive) continue;
                        placed = false;
                        for (k = 0; k < descriptions.Size(); k += 1)
                            if (descriptions[k].GetOrder() > descriptionEntry.GetOrder())
                            {
                                descriptions.Insert(k, descriptionEntry);
                                descriptionStatuses.Insert(k, descriptionStatus);
                                placed = true;
                                break;
                            }
                        if (!placed) { descriptions.PushBack(descriptionEntry); descriptionStatuses.PushBack(descriptionStatus); }
                    }
                    break;
                }
            }
            for (i = 0; i < descriptions.Size() && reason == ""; i += 1)
            {
                prose += GetLocStringById(descriptions[i].GetDescriptionStringId()) + "<br>";
                if (StrLen(prose) > 65536) reason = "description_bound";
            }
            if (prose == "" || prose == "<br>") prose = GetLocStringByKeyExt("panel_journal_quest_empty_description");
            questTitle = GetLocStringById(selectedQuest.GetTitleStringId());
            title = GetLocStringById(selectedObjective.GetTitleStringId()) + GetQuestObjectiveCounterText(selectedObjective);
            n = selectedObjective.GetNumChildren();
            if (n < 0 || n > 128) reason = "pin_bound";
            for (i = 0; i < n && reason == ""; i += 1)
            {
                child = selectedObjective.GetChild(i);
                if (!child) { reason = "invalid_hierarchy"; break; }
                pin = (CJournalQuestMapPin)child;
                if (pin && pin.GetMapPinID() != '' && !pinIds.Contains(pin.GetMapPinID())) pinIds.PushBack(pin.GetMapPinID());
            }
        }
        if (reason == "" && (!theGame || theGame.GetJournalManager() != journal)) reason = "session_changed";
        if (reason == "")
        {
            resolved = journal.GetEntryByGuid(selectedQuest.guid);
            if (!resolved || resolved.guid != selectedQuest.guid) reason = "journal_changed";
            resolved = journal.GetEntryByGuid(selectedObjective.guid);
            parentQuest = selectedObjective.GetParentQuest();
            if (!resolved || resolved.guid != selectedObjective.guid || !parentQuest || parentQuest.guid != selectedQuest.guid) reason = "journal_changed";
            if (journal.GetNumberOfActivatedOfType('CJournalQuest') != countBefore || journal.GetEntryStatus(selectedQuest) != questStatus || journal.GetEntryStatus(selectedObjective) != objectiveStatus) reason = "journal_changed";
            for (i = 0; i < readDescriptions.Size() && reason == ""; i += 1)
                if (journal.GetEntryStatus(readDescriptions[i]) != readDescriptionStatuses[i]) reason = "journal_changed";
        }
        if (reason == "" && !TravelerSessionJournalRequestCurrent(requestId, context)) reason = "owner_changed";
        if (reason == "" && focus && (questStatus != JS_Active || objectiveStatus != JS_Active)) reason = "not_active";
        if (reason == "" && focus && pinIds.Size() == 0) reason = "no_pin";
        if (reason == "")
        {
            trackedQuest = journal.GetTrackedQuest();
            tracked = false;
            if (trackedQuest) tracked = trackedQuest.guid == selectedQuest.guid;
            if (!TravelerSessionJournalRequestCurrent(requestId, context)) reason = "owner_changed";
            else if (!TravelerSessionJournalPairCurrent(questId, objectiveId, selectedQuest, selectedObjective, questStatus, objectiveStatus, requestId, context)) reason = "journal_changed";
            if (focus && reason == "")
            {
                request = GetMenuFlashValueStorage().CreateTempFlashObject();
                fallback = GetMenuFlashValueStorage().CreateTempFlashObject();
                pins = GetMenuFlashValueStorage().CreateTempFlashArray();
                for (i = 0; i < pinIds.Size(); i += 1) pins.PushBackFlashInt(NameToFlashUInt(pinIds[i]));
                fallback.SetMemberFlashBool("tracked", tracked);
                fallback.SetMemberFlashString("label", questTitle);
                fallback.SetMemberFlashString("description", title);
                request.SetMemberFlashArray("array", pins);
                request.SetMemberFlashObject("fallbackData", fallback);
                request.SetMemberFlashInt("travelerSessionDetailRequestId", requestId);
                request.SetMemberFlashString("travelerSessionDetailContext", context);
                request.SetMemberFlashString("travelerSessionDetailQuestId", questId);
                request.SetMemberFlashString("travelerSessionDetailObjectiveId", objectiveId);
                if (TravelerSessionJournalRequestCurrent(requestId, context) && TravelerSessionJournalPairCurrent(questId, objectiveId, selectedQuest, selectedObjective, questStatus, objectiveStatus, requestId, context))
                {
                    GetMenuFlashValueStorage().SetFlashObject("map.show.pin.from.list", request);
                    focusSubmitted = true;
                }
                else if (!TravelerSessionJournalRequestCurrent(requestId, context)) reason = "owner_changed";
                else reason = "journal_changed";
            }
        }
        envelope.SetMemberFlashBool("success", reason == "");
        envelope.SetMemberFlashString("reason", reason);
        envelope.SetMemberFlashBool("focusSubmitted", focusSubmitted);
        envelope.SetMemberFlashString("questTitle", "");
        envelope.SetMemberFlashString("title", "");
        envelope.SetMemberFlashString("description", "");
        envelope.SetMemberFlashString("questState", "unknown");
        envelope.SetMemberFlashString("state", "unknown");
        envelope.SetMemberFlashInt("nativeStatus", -1);
        envelope.SetMemberFlashBool("hasPin", false);
        envelope.SetMemberFlashBool("tracked", false);
        if (reason == "")
        {
            envelope.SetMemberFlashString("questTitle", questTitle);
            envelope.SetMemberFlashString("title", title);
            envelope.SetMemberFlashString("description", prose);
            envelope.SetMemberFlashString("questState", TravelerSessionDetailState(questStatus));
            envelope.SetMemberFlashString("state", TravelerSessionDetailState(objectiveStatus));
            envelope.SetMemberFlashInt("nativeStatus", objectiveStatus);
            envelope.SetMemberFlashBool("hasPin", pinIds.Size() > 0);
            envelope.SetMemberFlashBool("tracked", tracked);
        }
        GetMenuFlashValueStorage().SetFlashObject("map.planner.session.objective.details", envelope);
        if (requestAccepted) TravelerSessionJournalCompleteRequest(requestId, context);
    }
}

@addMethod(CR4MapMenu)
event OnPlannerRequestSessionObjectiveDetails(questId : string, objectiveId : string, requestId : int, context : string) : void
{
    if (requestId > 0) TravelerSessionReadObjectiveDetails(questId, objectiveId, requestId, context, false);
}

@addMethod(CR4MapMenu)
event OnPlannerFocusSessionCatalogueObjective(questId : string, objectiveId : string, requestId : int, context : string) : void
{
    if (requestId > 0) TravelerSessionReadObjectiveDetails(questId, objectiveId, requestId, context, true);
}

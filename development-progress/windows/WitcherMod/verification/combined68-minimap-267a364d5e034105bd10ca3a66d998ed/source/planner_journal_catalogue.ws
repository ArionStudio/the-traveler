// Isolated candidate. Compilation/loading/deployment are recorded by external receipts.
// Read-only activated-quest/revealed-objective query, not the full authored journal.
// Full opaque native script-tag strings are identities, never titles/indices/CName hashes.
// Tag<=1024 code units; emitted quest.id + objective.id + objective.questId sum<=262144.
// These browser IDs may exceed the isolated itinerary core's96-unit ID bound.
// Identity is checked through native GetEntryByTag().guid; no GUID string API assumed.
// Complete means this bounded native source query succeeded. Future objectives,
// dependencies, conditional branches, usable destinations and route safety are unknown.
// eligible means native objective+parent active ONLY. A verified controller must gate it.
// Final validation rechecks every read status, including inactive entries. It detects
// count/status/tag drift, not every possible concurrent hierarchy replacement. The
// handler assumes native journal reads are stable within a synchronous invocation;
// that engine assumption and actual latency still require native verification.
// Caller owns fresh request/context correlation. Context is echoed, not a detected save ID.

@addMethod(CR4MapMenu)
function TravelerCatalogueTagValid(value : string) : bool
{
    // Native script tags are opaque strings, including spaces/punctuation/Unicode.
    // Only explicit resource bounds apply; never strip, normalize or truncate them.
    return StrLen(value) >= 1 && StrLen(value) <= 1024;
}

@addMethod(CR4MapMenu)
function TravelerCatalogueReceiptContext(value : string) : string
{
    var i : int;
    if (StrLen(value) < 1 || StrLen(value) > 128) return "invalid";
    for (i = 0; i < StrLen(value); i += 1)
        if (StrFindFirst("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:/-", StrMid(value, i, 1)) < 0)
            return "redacted";
    return value;
}

@addMethod(CR4MapMenu)
function TravelerCatalogueDiagnosticText(value : string) : string
{
    // Bounded structural metadata only; escape receipt delimiters and line breaks.
    value = StrMid(value, 0, 96);
    value = StrReplaceAll(value, "\\", "\\\\");
    value = StrReplaceAll(value, "\r", "\\r");
    value = StrReplaceAll(value, "\n", "\\n");
    return StrReplaceAll(value, "|", "%7C");
}

@addMethod(CR4MapMenu)
function TravelerCatalogueIdentityReceipt(requestId : int, journal : CWitcherJournalManager, journalEntry : CJournalBase, kind : string, ordinal : int, expectedParent : CJournalQuest, failureReason : string) : void
{
    var tagText, baseName : string;
    var resolved : CJournalBase;
    var objective : CJournalQuestObjective;
    var actualParent : CJournalQuest;
    var guidRoundtrip, parentPresent, parentMatch : bool;
    if (journal && journalEntry)
    {
        tagText = NameToString(journalEntry.GetUniqueScriptTag());
        baseName = journalEntry.baseName;
        resolved = journal.GetEntryByGuid(journalEntry.guid);
        if (resolved) guidRoundtrip = resolved.guid == journalEntry.guid;
        objective = (CJournalQuestObjective)journalEntry;
        if (objective)
        {
            actualParent = objective.GetParentQuest();
            if (actualParent) parentPresent = true;
            if (actualParent && expectedParent) parentMatch = actualParent.guid == expectedParent.guid;
        }
        LogChannel('TheTravelerProbe', "TRAVELER_JOURNAL_IDENTITY|request=" + requestId + "|kind=" + kind + "|ordinal=" + ordinal + "|tag_length=" + StrLen(tagText) + "|tag=" + TravelerCatalogueDiagnosticText(tagText) + "|tag_valid=" + TravelerCatalogueTagValid(tagText) + "|tag_truncated=" + (StrLen(tagText) > 96) + "|base_name=" + TravelerCatalogueDiagnosticText(baseName) + "|guid_roundtrip=" + guidRoundtrip + "|parent_present=" + parentPresent + "|parent_match=" + parentMatch + "|guid_text_available=false|failure_reason=" + failureReason);
    }
}

@addMethod(CR4MapMenu)
event OnPlannerRequestJournalCatalogue(requestId : int, context : string) : void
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
    var i, j, k, l, n, countBefore, visited, childCount, phaseCount, pinCount, objectiveCount, identityPayload : int;
    var hasPin, duplicate : bool;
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
        snapshot.SetMemberFlashInt("schemaVersion", 1);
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
            questTag = currentQuest.GetUniqueScriptTag();
            tagText = NameToString(questTag);
            if (!TravelerCatalogueTagValid(tagText))
            {
                reason = "invalid_identity";
                if (StrLen(tagText) > 1024) reason = "identity_bound";
                TravelerCatalogueIdentityReceipt(requestId, journal, currentQuest, "quest", i, NULL, reason);
                break;
            }
            duplicate = seenTags.Contains(tagText);
            if (duplicate)
            {
                TravelerCatalogueIdentityReceipt(requestId, journal, currentQuest, "quest", i, NULL, "duplicate_identity");
                reason = "duplicate_identity";
                break;
            }
            resolved = journal.GetEntryByTag(questTag);
            if (!resolved || resolved.guid != currentQuest.guid)
            {
                TravelerCatalogueIdentityReceipt(requestId, journal, currentQuest, "quest", i, NULL, "identity_mismatch");
                reason = "identity_mismatch";
                break;
            }
            seenTags.PushBack(tagText);
            validationTags[validationTags.Size() - 1] = tagText;
            questId = "quest:" + tagText;
            identityPayload += StrLen(questId);
            if (identityPayload > 262144) { reason = "identity_payload_bound"; break; }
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
                    objectiveTag = objective.GetUniqueScriptTag();
                    tagText = NameToString(objectiveTag);
                    if (!TravelerCatalogueTagValid(tagText)) { reason = "invalid_identity"; if (StrLen(tagText) > 1024) reason = "identity_bound"; TravelerCatalogueIdentityReceipt(requestId, journal, objective, "objective", objectiveCount - 1, currentQuest, reason); break; }
                    duplicate = seenTags.Contains(tagText);
                    if (duplicate) { TravelerCatalogueIdentityReceipt(requestId, journal, objective, "objective", objectiveCount - 1, currentQuest, "duplicate_identity"); reason = "duplicate_identity"; break; }
                    resolved = journal.GetEntryByTag(objectiveTag);
                    if (!resolved || resolved.guid != objective.guid) { TravelerCatalogueIdentityReceipt(requestId, journal, objective, "objective", objectiveCount - 1, currentQuest, "identity_mismatch"); reason = "identity_mismatch"; break; }
                    seenTags.PushBack(tagText);
                    validationTags[validationTags.Size() - 1] = tagText;
                    objectiveId = "journal:" + tagText;
                    identityPayload += StrLen(objectiveId) + StrLen(questId);
                    if (identityPayload > 262144) { reason = "identity_payload_bound"; break; }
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
                resolved = journal.GetEntryByTag(seenEntries[n].GetUniqueScriptTag());
                if (!resolved || resolved.guid != seenEntries[n].guid || NameToString(seenEntries[n].GetUniqueScriptTag()) != validationTags[n])
                    reason = "journal_changed";
            }
        }
        if (reason == "" && !theGame)
            reason = "session_changed";
        else if (reason == "" && theGame.GetJournalManager() != journal)
            reason = "session_changed";
        if (reason != "")
        {
            // A rejected/partial read must never look like authoritative absence.
            quests = GetMenuFlashValueStorage().CreateTempFlashArray();
            objectives = GetMenuFlashValueStorage().CreateTempFlashArray();
        }
        TravelerAcquisitionPublish(snapshot);
        snapshot.SetMemberFlashBool("complete", reason == "");
        snapshot.SetMemberFlashString("reason", reason);
        snapshot.SetMemberFlashArray("quests", quests);
        snapshot.SetMemberFlashArray("objectives", objectives);
        publishedQuestCount = quests.GetLength();
        publishedObjectiveCount = objectives.GetLength();
        GetMenuFlashValueStorage().SetFlashObject("map.planner.journal.catalogue", snapshot);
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
        LogChannel('TheTravelerProbe', "TRAVELER_JOURNAL|request=" + requestId + "|context=" + TravelerCatalogueReceiptContext(context) + "|result=" + receiptResult + "|quests=" + publishedQuestCount + "|objectives=" + publishedObjectiveCount + "|visited=" + visited + "|local_ms=" + localMilliseconds);
    }
}

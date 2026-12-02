// Isolated explicit-objective reader/focus candidate. No automatic hooks or journal writes.
// Qualified string IDs are matched against native script tags; no string->CName API assumed.
// Context is caller-owned correlation, not a native save/playthrough identity.
// Bounded activated-query uniqueness, GUID roundtrip and final status checks do not prove
// every concurrent hierarchy replacement; synchronous native read stability needs runtime proof.
// FocusSubmitted means stock pin-list request sent, never proof a pin exists on shown map.
@addMethod(CR4MapMenu)
function TravelerDetailTagValid(value : string) : bool
{
    // Keep the complete native opaque tag; transport escaping is handled by Flash.
    return StrLen(value) >= 1 && StrLen(value) <= 1024;
}

@addMethod(CR4MapMenu)
function TravelerDetailState(status : EJournalStatus) : string
{
    if (status == JS_Active) return "active";
    if (status == JS_Success) return "completed";
    if (status == JS_Failed) return "failed";
    return "unknown";
}

@addMethod(CR4MapMenu)
function TravelerReadObjectiveDetails(questId : string, objectiveId : string, requestId : int, context : string, focus : bool) : void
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
    var descriptionRead, placed, tracked, focusSubmitted, requestAccepted, citationSubject : bool;

    TravelerJournalBrowserReceipt("detail_attempt", requestId, context, "", focus, false, -1, -1);
    if (requestId > 0)
    {
        envelope = GetMenuFlashValueStorage().CreateTempFlashObject();
        envelope.SetMemberFlashInt("schemaVersion", 1);
        envelope.SetMemberFlashInt("requestId", requestId);
        envelope.SetMemberFlashString("context", "");
        envelope.SetMemberFlashString("questId", "");
        envelope.SetMemberFlashString("id", "");
        if (StrLen(questId) <= 1030) envelope.SetMemberFlashString("questId", questId);
        if (StrLen(objectiveId) <= 1032) envelope.SetMemberFlashString("id", objectiveId);
        envelope.SetMemberFlashBool("focusRequested", focus);
        if (StrLen(context) < 1 || StrLen(context) > 128) reason = "invalid_context";
        else envelope.SetMemberFlashString("context", context);
        if (reason == "" && (StrLen(questId) < 7 || StrLen(questId) > 1030 || StrLen(objectiveId) < 9 || StrLen(objectiveId) > 1032)) reason = "invalid_identity";
        if (reason == "")
        {
            questTagText = StrMid(questId, 6, StrLen(questId));
            objectiveTagText = StrMid(objectiveId, 8, StrLen(objectiveId));
        }
        if (reason == "" && (StrMid(questId, 0, 6) != "quest:" || StrMid(objectiveId, 0, 8) != "journal:" || !TravelerDetailTagValid(questTagText) || !TravelerDetailTagValid(objectiveTagText) || questTagText == objectiveTagText)) reason = "invalid_identity";
        if (reason == "" && !theGame) reason = "no_session";
        if (reason == "")
        {
            reason = TravelerJournalBrowserAcceptRequest(requestId, context);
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
        // Scan all activated quest objectives, including inactive rows, for ambiguity.
        for (i = 0; i < activated.Size() && reason == ""; i += 1)
        {
            currentQuest = (CJournalQuest)activated[i];
            if (!currentQuest) { reason = "invalid_quest"; break; }
            if (NameToString(currentQuest.GetUniqueScriptTag()) == questTagText)
            {
                questMatches += 1;
                selectedQuest = currentQuest;
            }
            // A quest carrying the requested objective tag is also an identity collision.
            if (NameToString(currentQuest.GetUniqueScriptTag()) == objectiveTagText) { reason = "duplicate_identity"; break; }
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
                    if (NameToString(objective.GetUniqueScriptTag()) == questTagText) { reason = "duplicate_identity"; break; }
                    if (NameToString(objective.GetUniqueScriptTag()) == objectiveTagText)
                    {
                        objectiveMatches += 1;
                        selectedObjective = objective;
                    }
                }
            }
        }
        if (reason == "" && (questMatches > 1 || objectiveMatches > 1)) reason = "duplicate_identity";
        if (reason == "" && (questMatches != 1 || objectiveMatches != 1)) reason = "not_found";
        if (reason == "")
        {
            resolved = journal.GetEntryByTag(selectedQuest.GetUniqueScriptTag());
            if (!resolved || resolved.guid != selectedQuest.guid) reason = "identity_mismatch";
            resolved = journal.GetEntryByTag(selectedObjective.GetUniqueScriptTag());
            if (!resolved || resolved.guid != selectedObjective.guid) reason = "identity_mismatch";
            parentQuest = selectedObjective.GetParentQuest();
            if (!parentQuest || parentQuest.guid != selectedQuest.guid) reason = "parent_mismatch";
            questStatus = journal.GetEntryStatus(selectedQuest);
            objectiveStatus = journal.GetEntryStatus(selectedObjective);
            if (questStatus == JS_Inactive || objectiveStatus == JS_Inactive) reason = "not_revealed";
            else if (TravelerDetailState(questStatus) == "unknown" || TravelerDetailState(objectiveStatus) == "unknown") reason = "unsupported_status";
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
        if (reason == "") citationSubject = TravelerCitationSubjectMatches(selectedQuest);
        if (reason == "" && (!theGame || theGame.GetJournalManager() != journal)) reason = "session_changed";
        if (reason == "")
        {
            resolved = journal.GetEntryByTag(selectedQuest.GetUniqueScriptTag());
            if (!resolved || resolved.guid != selectedQuest.guid || NameToString(selectedQuest.GetUniqueScriptTag()) != questTagText) reason = "journal_changed";
            resolved = journal.GetEntryByTag(selectedObjective.GetUniqueScriptTag());
            parentQuest = selectedObjective.GetParentQuest();
            if (!resolved || resolved.guid != selectedObjective.guid || NameToString(selectedObjective.GetUniqueScriptTag()) != objectiveTagText || !parentQuest || parentQuest.guid != selectedQuest.guid) reason = "journal_changed";
            if (journal.GetNumberOfActivatedOfType('CJournalQuest') != countBefore || journal.GetEntryStatus(selectedQuest) != questStatus || journal.GetEntryStatus(selectedObjective) != objectiveStatus) reason = "journal_changed";
            for (i = 0; i < readDescriptions.Size() && reason == ""; i += 1)
                if (journal.GetEntryStatus(readDescriptions[i]) != readDescriptionStatuses[i]) reason = "journal_changed";
        }
        if (reason == "" && !TravelerJournalBrowserRequestCurrent(requestId, context)) reason = "owner_changed";
        if (reason == "" && focus && (questStatus != JS_Active || objectiveStatus != JS_Active)) reason = "not_active";
        if (reason == "" && focus && pinIds.Size() == 0) reason = "no_pin";
        if (reason == "")
        {
            trackedQuest = journal.GetTrackedQuest();
            tracked = false;
            if (trackedQuest) tracked = trackedQuest.guid == selectedQuest.guid;
            if (!TravelerJournalBrowserRequestCurrent(requestId, context)) reason = "owner_changed";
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
                request.SetMemberFlashInt("travelerDetailRequestId", requestId);
                request.SetMemberFlashString("travelerDetailContext", context);
                request.SetMemberFlashString("travelerDetailQuestId", questId);
                request.SetMemberFlashString("travelerDetailObjectiveId", objectiveId);
                if (TravelerJournalBrowserRequestCurrent(requestId, context))
                {
                    GetMenuFlashValueStorage().SetFlashObject("map.show.pin.from.list", request);
                    focusSubmitted = true;
                    TravelerJournalBrowserReceipt("focus_list_submitted", requestId, context, "", true, true, activated.Size(), objectiveCount);
                }
                else reason = "owner_changed";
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
            envelope.SetMemberFlashString("questState", TravelerDetailState(questStatus));
            envelope.SetMemberFlashString("state", TravelerDetailState(objectiveStatus));
            envelope.SetMemberFlashInt("nativeStatus", objectiveStatus);
            envelope.SetMemberFlashBool("hasPin", pinIds.Size() > 0);
            envelope.SetMemberFlashBool("tracked", tracked);
            if (citationSubject && TravelerJournalBrowserRequestCurrent(requestId, context)) TravelerCitationPublish(envelope);
        }
        GetMenuFlashValueStorage().SetFlashObject("map.planner.objective.details", envelope);
        TravelerJournalBrowserReceipt("detail_published", requestId, context, reason, focus, focusSubmitted, activated.Size(), objectiveCount);
        if (requestAccepted) TravelerJournalBrowserCompleteRequest(requestId, context);
    }
    else TravelerJournalBrowserReceipt("detail_rejected", requestId, context, "invalid_request", focus, false, -1, -1);
}

@addMethod(CR4MapMenu)
event OnPlannerRequestObjectiveDetails(questId : string, objectiveId : string, requestId : int, context : string) : void
{
    if (requestId > 0) TravelerReadObjectiveDetails(questId, objectiveId, requestId, context, false);
    else TravelerJournalBrowserReceipt("detail_rejected", requestId, context, "invalid_request", false, false, -1, -1);
}

@addMethod(CR4MapMenu)
event OnPlannerFocusCatalogueObjective(questId : string, objectiveId : string, requestId : int, context : string) : void
{
    if (requestId > 0) TravelerReadObjectiveDetails(questId, objectiveId, requestId, context, true);
    else TravelerJournalBrowserReceipt("detail_rejected", requestId, context, "invalid_request", true, false, -1, -1);
}

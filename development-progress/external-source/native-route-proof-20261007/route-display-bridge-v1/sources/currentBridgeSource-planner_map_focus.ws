// Read-only journal snapshot and native map focus for The Traveler planner.
// Never changes quest tracking, objective highlighting, journal status or saves.
@addMethod(CR4MapMenu)
event OnPlannerRequestData(requestId : int) : void
{
    var journal : CWitcherJournalManager;
    var currentQuest : CJournalQuest;
    var phase : CJournalQuestPhase;
    var objective : CJournalQuestObjective;
    var pin : CJournalQuestMapPin;
    var group : CJournalQuestDescriptionGroup;
    var descriptionEntry : CJournalQuestDescriptionEntry;
    var descriptionEntries : array<CJournalQuestDescriptionEntry>;
    var status : EJournalStatus;
    var snapshot, row : CScriptedFlashObject;
    var rows : CScriptedFlashArray;
    var description, objectiveState : string;
    var i, j, k : int;
    var hasPin : bool;
    var descriptionRead : bool = false;
    var descriptionPlaced : bool;

    if (requestId > 0)
    {
        journal = theGame.GetJournalManager();
        currentQuest = journal.GetTrackedQuest();
        snapshot = GetMenuFlashValueStorage().CreateTempFlashObject();
        rows = GetMenuFlashValueStorage().CreateTempFlashArray();
        snapshot.SetMemberFlashInt("requestId", requestId);
        snapshot.SetMemberFlashUInt("questTag", 0);
        snapshot.SetMemberFlashString("questName", "");
        snapshot.SetMemberFlashString("description", "");
    
        if (currentQuest)
        {
            snapshot.SetMemberFlashUInt("questTag", NameToFlashUInt(currentQuest.GetUniqueScriptTag()));
            snapshot.SetMemberFlashString("questName", GetLocStringById(currentQuest.GetTitleStringId()));
            for (i = 0; i < currentQuest.GetNumChildren(); i += 1)
            {
                group = (CJournalQuestDescriptionGroup)currentQuest.GetChild(i);
                if (group && !descriptionRead)
                {
                    descriptionRead = true;
                    for (j = 0; j < group.GetNumChildren(); j += 1)
                    {
                        descriptionEntry = (CJournalQuestDescriptionEntry)group.GetChild(j);
                        if (descriptionEntry && journal.GetEntryStatus(descriptionEntry) != JS_Inactive)
                        {
                            descriptionPlaced = false;
                            for (k = 0; k < descriptionEntries.Size(); k += 1)
                            {
                                if (descriptionEntries[k].GetOrder() > descriptionEntry.GetOrder())
                                {
                                    descriptionEntries.Insert(k, descriptionEntry);
                                    descriptionPlaced = true;
                                    break;
                                }
                            }
                            if (!descriptionPlaced)
                                descriptionEntries.PushBack(descriptionEntry);
                        }
                    }
                }
                phase = (CJournalQuestPhase)currentQuest.GetChild(i);
                if (phase)
                {
                    for (j = 0; j < phase.GetNumChildren(); j += 1)
                    {
                        objective = (CJournalQuestObjective)phase.GetChild(j);
                        if (!objective)
                            continue;
                        status = journal.GetEntryStatus(objective);
                        if (status != JS_Active && status != JS_Success && status != JS_Failed)
                            continue;
                        objectiveState = "active";
                        if (status == JS_Success)
                            objectiveState = "completed";
                        else if (status == JS_Failed)
                            objectiveState = "failed";
                        hasPin = false;
                        for (k = 0; k < objective.GetNumChildren(); k += 1)
                        {
                            pin = (CJournalQuestMapPin)objective.GetChild(k);
                            if (pin && pin.GetMapPinID() != '')
                                hasPin = true;
                        }
                        row = GetMenuFlashValueStorage().CreateTempFlashObject();
                        row.SetMemberFlashUInt("tag", NameToFlashUInt(objective.GetUniqueScriptTag()));
                        row.SetMemberFlashString("title", GetLocStringById(objective.GetTitleStringId()) + GetQuestObjectiveCounterText(objective));
                        row.SetMemberFlashString("state", objectiveState);
                        row.SetMemberFlashBool("hasPin", hasPin);
                        rows.PushBackFlashObject(row);
                    }
                }
            }
            for (i = 0; i < descriptionEntries.Size(); i += 1)
                description += GetLocStringById(descriptionEntries[i].GetDescriptionStringId()) + "<br>";
            if (description == "" || description == "<br>")
                description = GetLocStringByKeyExt("panel_journal_quest_empty_description");
            snapshot.SetMemberFlashString("description", description);
        }
        snapshot.SetMemberFlashArray("objectives", rows);
        GetMenuFlashValueStorage().SetFlashObject("map.planner.snapshot", snapshot);
    }
}

@addMethod(CR4MapMenu)
event OnPlannerFocusObjective(questTag : name, tag : name, requestId : int) : void
{
    var journal : CWitcherJournalManager;
    var trackedQuest, parentQuest : CJournalQuest;
    var objective : CJournalQuestObjective;
    var pin : CJournalQuestMapPin;
    var request, fallback : CScriptedFlashObject;
    var pins : CScriptedFlashArray;
    var i : int;

    if (requestId > 0)
    {
        journal = theGame.GetJournalManager();
        trackedQuest = journal.GetTrackedQuest();
        objective = (CJournalQuestObjective)journal.GetEntryByTag(tag);
        if (trackedQuest && trackedQuest.GetUniqueScriptTag() == questTag && objective)
        {
            parentQuest = objective.GetParentQuest();
            if (parentQuest && parentQuest.guid == trackedQuest.guid && journal.GetEntryStatus(objective) == JS_Active)
            {
                request = GetMenuFlashValueStorage().CreateTempFlashObject();
                fallback = GetMenuFlashValueStorage().CreateTempFlashObject();
                pins = GetMenuFlashValueStorage().CreateTempFlashArray();
                for (i = 0; i < objective.GetNumChildren(); i += 1)
                {
                    pin = (CJournalQuestMapPin)objective.GetChild(i);
                    if (pin && pin.GetMapPinID() != '')
                        pins.PushBackFlashInt(NameToFlashUInt(pin.GetMapPinID()));
                }
                fallback.SetMemberFlashBool("tracked", true);
                fallback.SetMemberFlashString("label", GetLocStringById(trackedQuest.GetTitleStringId()));
                fallback.SetMemberFlashString("description", GetLocStringById(objective.GetTitleStringId()) + GetQuestObjectiveCounterText(objective));
                request.SetMemberFlashArray("array", pins);
                request.SetMemberFlashObject("fallbackData", fallback);
                request.SetMemberFlashUInt("plannerQuestTag", NameToFlashUInt(questTag));
                request.SetMemberFlashUInt("plannerObjectiveTag", NameToFlashUInt(tag));
                request.SetMemberFlashInt("plannerRequestId", requestId);
                GetMenuFlashValueStorage().SetFlashObject("map.show.pin.from.list", request);
            }
        }
        OnPlannerRequestData(requestId);
    }
}

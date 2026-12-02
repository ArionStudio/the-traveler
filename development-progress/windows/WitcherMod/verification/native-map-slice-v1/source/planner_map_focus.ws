// Native map focus only. Uses active objectives of the tracked quest.
// Event added through officially supported annotation. No journal/save writes.
@addMethod(CR4MapMenu)
event OnPlannerFocusObjective(tag : name) : void
{
    var trackedQuest : CJournalQuest;
    var objectives : array<SJournalQuestObjectiveData>;
    var i : int;
    var focused : bool = false;
    trackedQuest = theGame.GetJournalManager().GetTrackedQuest();
    if (trackedQuest)
    {
        theGame.GetJournalManager().GetTrackedQuestObjectivesData(objectives);
        for (i = 0; i < objectives.Size(); i += 1)
        {
            if (!focused && objectives[i].status == JS_Active && objectives[i].objectiveEntry)
            {
                if (objectives[i].objectiveEntry.GetUniqueScriptTag() == tag)
                {
                    OnShowObjectiveOnMap(trackedQuest.GetUniqueScriptTag(), tag);
                    focused = true;
                }
            }
        }
    }
}

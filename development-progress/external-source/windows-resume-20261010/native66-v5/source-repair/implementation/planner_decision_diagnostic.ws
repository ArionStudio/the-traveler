// Opt-in diagnostic only. No hooks, saved fields, fact writes, or UI publication.
// Static graph evidence does not establish native save persistence or runtime choice recovery.
struct TravelerPlannerDecisionDiagnostic
{
    var token, loadSerial, revision : int;
    var worldPath, reason, candidateOptionId : string;
    var helpedBefore, facedBefore, completedBefore : int;
    var helpedAfter, facedAfter, completedAfter : int;
}

@addMethod(CR4Game)
function TravelerDecisionDiagnosticSubject(journal : CWitcherJournalManager) : bool
{
    var nativeQuest, questCandidate : CJournalQuest;
    var objective, candidate : CJournalQuestObjective;
    var phase, phaseCandidate : CJournalQuestPhase;
    var resolved : CJournalBase;
    var parentQuest : CJournalQuest;
    var activated : array<CJournalBase>;
    var questState, objectiveState : EJournalStatus;
    var questCount, phaseCount, questMatches, phaseMatches, count, i, matches : int;
    if (!journal) return false;
    questCount = journal.GetNumberOfActivatedOfType('CJournalQuest');
    if (questCount < 1 || questCount > 256) return false;
    journal.GetActivatedOfType('CJournalQuest', activated);
    if (activated.Size() != questCount) return false;
    questMatches = 0;
    for (i = 0; i < activated.Size(); i += 1)
    {
        questCandidate = (CJournalQuest)activated[i];
        if (!questCandidate) return false;
        if (NameToString(questCandidate.GetUniqueScriptTag()) == "STORY - Chapter 3 - Preparations in Novigrad EDCCCDF6-49D327D0-307CDABA-D4DB1F8A")
        { nativeQuest = questCandidate; questMatches += 1; }
    }
    if (questMatches != 1 || journal.GetNumberOfActivatedOfType('CJournalQuest') != questCount) return false;
    resolved = journal.GetEntryByTag(nativeQuest.GetUniqueScriptTag());
    if (!resolved || resolved.guid != nativeQuest.guid) return false;
    phaseCount = nativeQuest.GetNumChildren();
    if (phaseCount < 1 || phaseCount > 256) return false;
    phaseMatches = 0;
    for (i = 0; i < phaseCount; i += 1)
    {
        phaseCandidate = (CJournalQuestPhase)nativeQuest.GetChild(i);
        if (phaseCandidate && NameToString(phaseCandidate.GetUniqueScriptTag()) == "Q310 Gather Lodge 3931F3E4-4B2E6D1B-7CB47CB7-09154FE5")
        { phase = phaseCandidate; phaseMatches += 1; }
    }
    if (phaseMatches != 1 || nativeQuest.GetNumChildren() != phaseCount) return false;
    if (phase.GetLinkedParentGUID() != nativeQuest.guid) return false;
    resolved = journal.GetEntryByTag(phase.GetUniqueScriptTag());
    if (!resolved || resolved.guid != phase.guid) return false;
    count = phase.GetNumChildren();
    if (count < 1 || count > 64) return false;
    matches = 0;
    for (i = 0; i < count; i += 1)
    {
        candidate = (CJournalQuestObjective)phase.GetChild(i);
        if (candidate && NameToString(candidate.GetUniqueScriptTag()) == "Head back to Dandelion's to meet with the Lodge 5251FB1B-4C949B48-69522180-4A9930EE")
        { objective = candidate; matches += 1; }
    }
    if (matches != 1 || phase.GetNumChildren() != count) return false;
    if (!nativeQuest || !objective) return false;
    if (NameToString(nativeQuest.GetUniqueScriptTag()) != "STORY - Chapter 3 - Preparations in Novigrad EDCCCDF6-49D327D0-307CDABA-D4DB1F8A" ||
        NameToString(objective.GetUniqueScriptTag()) != "Head back to Dandelion's to meet with the Lodge 5251FB1B-4C949B48-69522180-4A9930EE") return false;
    resolved = journal.GetEntryByTag(objective.GetUniqueScriptTag());
    if (!resolved || resolved.guid != objective.guid) return false;
    parentQuest = objective.GetParentQuest();
    if (!parentQuest || parentQuest.guid != nativeQuest.guid) return false;
    questState = journal.GetEntryStatus(nativeQuest); objectiveState = journal.GetEntryStatus(objective);
    if (journal.GetNumberOfActivatedOfType('CJournalQuest') != questCount || nativeQuest.GetNumChildren() != phaseCount || phase.GetNumChildren() != count) return false;
    return (questState == JS_Active || questState == JS_Success || questState == JS_Failed) &&
        (objectiveState == JS_Active || objectiveState == JS_Success || objectiveState == JS_Failed);
}

@addMethod(CR4Game)
function TravelerDecisionDiagnosticCurrent(load : int, revision : int, world : CWorld, journal : CWitcherJournalManager, path : string) : bool
{
    if (theGame != this || !world || !journal || !TravelerPlannerCheckpointCurrent(load, revision)) return false;
    if (!TravelerDecisionDiagnosticSubject(journal)) return false;
    if (world.GetDepotPath() != path) return false;
    if (GetWorld() != world || GetJournalManager() != journal) return false;
    return theGame == this && TravelerPlannerCheckpointCurrent(load, revision);
}

@addMethod(CR4Game)
function TravelerDecisionDiagnosticLog(result : TravelerPlannerDecisionDiagnostic) : TravelerPlannerDecisionDiagnostic
{
    LogChannel('TheTravelerProbe', "TRAVELER_DECISION_DIAGNOSTIC|rule=ciri-lodge:scene28:phase5810:v1|scene_sha256=5be1df6b52fac44306b5a61e144a16d6201b87cd12ad9aa39f7e832a5ae204b7|phase_sha256=335eec3f8ad9bff0bbc5768fe5ee9ea2859523ed114c35965df413b4bd190a2a|journal_sha256=06233c82559ecd8a35634b9e3c720cff3162fbe02f64b1738f8dfa6166312d79|token=" + result.token + "|load=" + result.loadSerial + "|revision=" + result.revision + "|world=" + result.worldPath + "|helped_before=" + result.helpedBefore + "|faced_before=" + result.facedBefore + "|completed_before=" + result.completedBefore + "|helped_after=" + result.helpedAfter + "|faced_after=" + result.facedAfter + "|completed_after=" + result.completedAfter + "|reason=" + result.reason + "|candidate=" + result.candidateOptionId + "|runtime_verified=false|route_authority=false|history_changed=false|unsampled_value=-1");
    return result;
}

@addMethod(CR4Game)
function TravelerDecisionDiagnostic(token : int) : TravelerPlannerDecisionDiagnostic
{
    var result : TravelerPlannerDecisionDiagnostic;
    var checkpoint : TravelerPlannerCheckpointState;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    result.token = token; result.reason = "invalid_scope";
    result.helpedBefore = -1; result.facedBefore = -1; result.completedBefore = -1;
    result.helpedAfter = -1; result.facedAfter = -1; result.completedAfter = -1;
    if (token < 1 || theGame != this) return TravelerDecisionDiagnosticLog(result);
    checkpoint = TravelerPlannerCheckpointRead();
    result.loadSerial = checkpoint.loadSerial; result.revision = checkpoint.revision;
    world = GetWorld(); journal = GetJournalManager();
    if (!checkpoint.success || !world || !journal) return TravelerDecisionDiagnosticLog(result);
    result.worldPath = world.GetDepotPath();
    if (StrLen(result.worldPath) < 1 || StrLen(result.worldPath) > 512) return TravelerDecisionDiagnosticLog(result);
    result.reason = "subject_or_scope_unavailable";
    if (!TravelerDecisionDiagnosticCurrent(result.loadSerial, result.revision, world, journal, result.worldPath)) return TravelerDecisionDiagnosticLog(result);
    result.helpedBefore = FactsQuerySum("q310_geralt_helped_ciri_talk");
    result.facedBefore = FactsQuerySum("q310_ciri_faced_lodge");
    result.completedBefore = FactsQuerySum("q310_lodge_talk_done");
    result.reason = "scope_changed";
    if (!TravelerDecisionDiagnosticCurrent(result.loadSerial, result.revision, world, journal, result.worldPath)) return TravelerDecisionDiagnosticLog(result);
    result.helpedAfter = FactsQuerySum("q310_geralt_helped_ciri_talk");
    result.facedAfter = FactsQuerySum("q310_ciri_faced_lodge");
    result.completedAfter = FactsQuerySum("q310_lodge_talk_done");
    if (!TravelerDecisionDiagnosticCurrent(result.loadSerial, result.revision, world, journal, result.worldPath)) return TravelerDecisionDiagnosticLog(result);
    if (result.helpedBefore < 0 || result.facedBefore < 0 || result.completedBefore < 0 || result.helpedAfter < 0 || result.facedAfter < 0 || result.completedAfter < 0) result.reason = "unsupported_fact_value";
    else if (result.helpedBefore != result.helpedAfter || result.facedBefore != result.facedAfter || result.completedBefore != result.completedAfter) result.reason = "facts_changed";
    else if (result.helpedAfter > 0 && result.facedAfter > 0) result.reason = "contradictory_branch_facts";
    else if (result.helpedAfter == 0 && result.facedAfter == 0) result.reason = "no_distinguishing_branch_fact";
    else
    {
        result.reason = "static_branch_fact_match";
        if (result.helpedAfter > 0) result.candidateOptionId = "together";
        else result.candidateOptionId = "alone";
    }
    return TravelerDecisionDiagnosticLog(result);
}

// Console entry is explicit and never registered with planner flows.
exec function traveler_decision_diagnostic(token : int)
{
    if (theGame) theGame.TravelerDecisionDiagnostic(token);
}

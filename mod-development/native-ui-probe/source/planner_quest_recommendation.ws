// Read-only parent QUEST recommendation, matching stock journalQuestMenu table/NG+ rules.
// This is NOT objective-specific activity evidence. Never feed it as verified activityLevel.
// Requires the existing manual-selection resolver, browser owner and checkpoint helpers.
struct TravelerQuestRecommendation
{
    var success, known, newGamePlus, activityLevelVerified : bool;
    var reason, scope, questId, objectiveId : string;
    var baseLevel, suggestedLevel, matches, visitedRows, localMs : int;
}
function traveler_quest_level_parse(value : name) : int
{
    var text, character : string;
    var i, digit, parsed : int;
    text = NameToString(value);
    if (StrLen(text) < 1 || StrLen(text) > 4) return -1;
    for (i = 0; i < StrLen(text); i += 1)
    {
        character = StrMid(text, i, 1);
        digit = StrFindFirst("0123456789", character);
        if (digit < 0) return -1;
        parsed = parsed * 10 + digit;
        if (parsed > 1000) return -1;
    }
    return parsed;
}
@addMethod(CR4MapMenu)
function TravelerReadQuestRecommendation(questId : string, objectiveId : string, owner : string, generation : int, loadSerial : int, revision : int) : TravelerQuestRecommendation
{
    var result : TravelerQuestRecommendation;
    var game : CR4Game;
    var world : CWorld;
    var gui : CR4GuiManager;
    var journal : CWitcherJournalManager;
    var selection : TravelerManualSelectionResult;
    var pairs : array<TravelerManualSelectionPair>;
    var pair : TravelerManualSelectionPair;
    var nativeQuest, parentQuest : CJournalQuest;
    var objective : CJournalQuestObjective;
    var resolved : CJournalBase;
    var tables : array<C2dArray>;
    var counts : array<int>;
    var table : C2dArray;
    var params : W3GameParams;
    var targetName : string;
    var levelValue : name;
    var i, j, count, rows, started, matchedTable, matchedRow, level, offset, maxLevel : int;
    result.scope = "parent_quest";
    result.questId = questId; result.objectiveId = objectiveId; result.localMs = -1;
    if (!traveler_manual_selection_identity(questId, objectiveId)) { result.reason = "invalid_identity"; return result; }
    if (!theGame || !thePlayer) { result.reason = "no_session"; return result; }
    game = theGame; gui = game.GetGuiManager(); world = game.GetWorld(); journal = game.GetJournalManager();
    if (!gui || !world || !journal || !TravelerManualSelectionBrowserCurrent(owner, generation) || !game.TravelerPlannerCheckpointCurrent(loadSerial, revision)) { result.reason = "context_changed"; return result; }
    started = game.GetLocalTimeAsMilliseconds();
    if (started < 0) { result.reason = "invalid_clock"; return result; }
    pair.questId = questId; pair.objectiveId = objectiveId; pairs.PushBack(pair);
    selection = traveler_manual_selection_resolve(journal, pairs);
    if (!selection.success) result.reason = selection.reason;
    else if (selection.rows.Size() != 1 || !selection.rows[0].resolved) result.reason = "objective_not_revealed";
    if (result.reason != "") return result;
    nativeQuest = selection.rows[0].nativeQuest; objective = selection.rows[0].objective;
    targetName = nativeQuest.baseName;
    if (targetName == "") result.reason = "missing_quest_base_name";
    count = game.questLevelsContainer.Size();
    if (count < 0 || count > 32) result.reason = "table_bound";
    for (i = 0; i < count && result.reason == ""; i += 1)
    {
        result.reason = traveler_manual_selection_clock(started);
        if (result.reason != "") break;
        table = game.questLevelsContainer[i];
        if (!table) { result.reason = "invalid_table"; break; }
        rows = table.GetNumRows();
        if (rows < 0 || rows > 4096 || result.visitedRows + rows > 4096) { result.reason = "row_bound"; break; }
        tables.PushBack(table); counts.PushBack(rows);
        for (j = 0; j < rows && result.reason == ""; j += 1)
        {
            result.reason = traveler_manual_selection_clock(started);
            if (result.reason != "") break;
            result.visitedRows += 1;
            if (NameToString(table.GetValueAtAsName(0, j)) != targetName) continue;
            result.matches += 1;
            if (result.matches > 1) { result.reason = "ambiguous_quest_level"; break; }
            levelValue = table.GetValueAtAsName(1, j);
            level = traveler_quest_level_parse(levelValue);
            if (level < 0) { result.reason = "invalid_quest_level"; break; }
            matchedTable = i; matchedRow = j;
        }
    }
    if (result.reason == "" && result.matches == 1)
    {
        result.baseLevel = level; result.suggestedLevel = level;
        result.newGamePlus = FactsQuerySum("NewGamePlus") > 0;
        if (result.newGamePlus && level > 1)
        {
            params = game.params;
            if (!params || !GetWitcherPlayer()) result.reason = "level_context_unavailable";
            else
            {
                offset = params.GetNewGamePlusLevel(); maxLevel = GetWitcherPlayer().GetMaxLevel();
                if (offset < 0 || offset > 1000 || maxLevel < 1 || maxLevel > 1000) result.reason = "invalid_level_context";
                else { result.suggestedLevel += offset; if (result.suggestedLevel > maxLevel) result.suggestedLevel = maxLevel; }
            }
        }
        // Stock journal suppresses recommendations <=1. No fabricated level for missing rows.
        result.known = result.suggestedLevel > 1;
    }
    if (result.reason == "" && result.matches == 1)
    {
        if ((FactsQuerySum("NewGamePlus") > 0) != result.newGamePlus) result.reason = "level_context_changed";
        if (result.reason == "" && result.newGamePlus && level > 1)
        {
            if (game.params != params || !GetWitcherPlayer()) result.reason = "level_context_changed";
            else if (params.GetNewGamePlusLevel() != offset || GetWitcherPlayer().GetMaxLevel() != maxLevel) result.reason = "level_context_changed";
        }
    }
    if (result.reason == "")
    {
        if (game.questLevelsContainer.Size() != count) result.reason = "tables_changed";
        for (i = 0; i < tables.Size() && result.reason == ""; i += 1)
            if (game.questLevelsContainer[i] != tables[i] || tables[i].GetNumRows() != counts[i]) result.reason = "tables_changed";
        if (result.matches == 1 && (NameToString(tables[matchedTable].GetValueAtAsName(0, matchedRow)) != targetName || tables[matchedTable].GetValueAtAsName(1, matchedRow) != levelValue)) result.reason = "tables_changed";
        resolved = journal.GetEntryByTag(nativeQuest.GetUniqueScriptTag());
        if (!resolved || resolved.guid != nativeQuest.guid) result.reason = "journal_changed";
        resolved = journal.GetEntryByTag(objective.GetUniqueScriptTag()); parentQuest = objective.GetParentQuest();
        if (!resolved || resolved.guid != objective.guid || !parentQuest || parentQuest.guid != nativeQuest.guid || nativeQuest.baseName != targetName || NameToString(nativeQuest.GetUniqueScriptTag()) != StrMid(questId, 6, StrLen(questId)) || NameToString(objective.GetUniqueScriptTag()) != StrMid(objectiveId, 8, StrLen(objectiveId)) || journal.GetEntryStatus(nativeQuest) != selection.rows[0].questStatus || journal.GetEntryStatus(objective) != selection.rows[0].objectiveStatus) result.reason = "journal_changed";
    }
    if (result.reason == "" && (!TravelerManualSelectionBrowserCurrent(owner, generation) || game.GetGuiManager() != gui || game.GetWorld() != world || game.GetJournalManager() != journal || theGame != game)) result.reason = "context_changed";
    if (result.reason == "") result.reason = traveler_manual_selection_clock(started);
    if (theGame == game) result.localMs = game.GetLocalTimeAsMilliseconds() - started;
    if (result.reason == "" && (result.localMs < 0 || result.localMs > 25)) result.reason = "time_budget";
    if (result.reason == "" && (theGame != game || !game.TravelerPlannerCheckpointCurrent(loadSerial, revision) || !travelerJournalBrowserActive || travelerJournalBrowserOwner != owner || travelerJournalBrowserGeneration != generation || travelerJournalBrowserWorld != world || travelerJournalBrowserJournal != journal || travelerJournalBrowserGUI != gui || (result.newGamePlus && level > 1 && game.params != params))) result.reason = "context_changed";
    if (result.reason == "") result.success = true;
    else { result.known = false; result.baseLevel = 0; result.suggestedLevel = 0; }
    return result;
}

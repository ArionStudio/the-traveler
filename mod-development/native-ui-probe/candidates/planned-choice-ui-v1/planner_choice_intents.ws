// Planned intent is owned save metadata. It never records an actual choice,
// changes a fact, acquires content, creates a run/branch, or saves the game.
struct TravelerPlannerChoiceIntent
{
    saved var decisionId : string;
    saved var optionId : string;
}
struct TravelerPlannerChoiceIntentParse
{
    var valid : bool;
    var intents : array<TravelerPlannerChoiceIntent>;
}
@addField(CR4Game)
private saved var travelerPlannerChoiceIntents : array<TravelerPlannerChoiceIntent>;

// Static graph candidates alone do not establish a runtime mapping. The
// production admission gate stays closed until the paired native proof exists.
function TravelerPlannerChoiceOptionVerified(decisionId : string, optionId : string) : bool
{ return false; }
// Canonical choice IDs use ASCII so Flash UTF-16 and native StrLen count the
// same units. Localized player text is kept outside this identifier payload.
function TravelerPlannerChoiceIdentity(value : string) : bool
{
    var i : int;
    if (StrLen(value) < 1 || StrLen(value) > 128) return false;
    for (i = 0; i < StrLen(value); i += 1)
        if (StrFindFirst("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:-", StrMid(value, i, 1)) < 0) return false;
    return true;
}
function TravelerPlannerChoiceIntentsValid(intents : array<TravelerPlannerChoiceIntent>) : bool
{
    var i, j : int;
    if (intents.Size() > 32) return false;
    for (i = 0; i < intents.Size(); i += 1)
    {
        if (!TravelerPlannerChoiceIdentity(intents[i].decisionId) || !TravelerPlannerChoiceIdentity(intents[i].optionId)) return false;
        for (j = 0; j < i; j += 1) if (intents[i].decisionId == intents[j].decisionId) return false;
    }
    return true;
}
function TravelerPlannerChoiceIntentsPack(intents : array<TravelerPlannerChoiceIntent>) : string
{
    var result : string;
    var i : int;
    result = TravelerLibraryPack("1") + TravelerLibraryPack(IntToString(intents.Size()));
    for (i = 0; i < intents.Size(); i += 1) result += TravelerLibraryPack(intents[i].decisionId) + TravelerLibraryPack(intents[i].optionId);
    return result;
}
function TravelerPlannerChoiceIntentsParse(text : string) : TravelerPlannerChoiceIntentParse
{
    var result : TravelerPlannerChoiceIntentParse;
    var item : TravelerPlannerChoiceIntent;
    var field : string;
    var i, count : int;
    if (StrLen(text) > 9000 || !TravelerLibraryTake(text, 1, field) || field != "1" || !TravelerBranchPlanTakeInt(text, 32, count)) return result;
    for (i = 0; i < count; i += 1)
    {
        if (!TravelerLibraryTake(text, 128, item.decisionId) || !TravelerLibraryTake(text, 128, item.optionId)) return result;
        result.intents.PushBack(item);
    }
    result.valid = text == "" && TravelerPlannerChoiceIntentsValid(result.intents);
    return result;
}
@addMethod(CR4Game)
function TravelerPlannerChoiceIntentsRead() : string
{
    if (!TravelerPlannerChoiceIntentsValid(travelerPlannerChoiceIntents)) return "";
    return TravelerPlannerChoiceIntentsPack(travelerPlannerChoiceIntents);
}
@addMethod(CR4Game)
function TravelerPlannerCheckpointApplyChoiceIntentsFromMap(value : array<TravelerPlannerChoiceIntent>, loadSerial : int, revision : int, token : int, menu : CR4MapMenu) : string
{
    var reason : string;
    var currentNewGamePlus : bool;
    var i : int;
    if (token <= 0 || !TravelerPlannerCheckpointCurrent(loadSerial, revision)) return "stale_checkpoint";
    reason = TravelerPlannerCheckpointValidate();
    if (reason == "uninitialized") reason = "";
    if (reason != "") return reason;
    if (travelerPlannerCheckpointModeBoundary) return "mode_boundary_requires_new_list";
    if (!TravelerPlannerChoiceIntentsValid(value)) return "invalid_choice_intents";
    for (i = 0; i < value.Size(); i += 1)
        if (!TravelerPlannerChoiceOptionVerified(value[i].decisionId, value[i].optionId)) return "choice_mapping_unavailable";
    if (travelerPlannerCheckpointRevision >= 2147483647) return "revision_exhausted";
    currentNewGamePlus = FactsQuerySum("NewGamePlus") > 0;
    if (!menu || !menu.TravelerChoiceIntentsNativeCurrent(token, this) || !TravelerPlannerCheckpointCurrent(loadSerial, revision)) return "context_changed";
    if (travelerPlannerCheckpointSchema == 0) travelerPlannerCheckpointPreferences = traveler_planner_run_preferences_default();
    travelerPlannerChoiceIntents = value;
    travelerPlannerCheckpointSchema = 1;
    travelerPlannerCheckpointNewGamePlus = currentNewGamePlus;
    travelerPlannerCheckpointRevision += 1;
    return "";
}

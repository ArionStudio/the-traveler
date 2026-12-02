// Shared display/input preferences only. Never used for checkpoint state or run identity.
// Read never writes defaults. Setter return means immediate readback, not durable storage.
// No lifecycle hook and no gameplay-save call. Native settings flush may also persist
// unrelated settings already pending in the engine. Call only on explicit Apply.
function TravelerSharedPreferenceDefault(key : string) : string
{
    if (key == "map_planner_enabled") return "true";
    if (key == "minimap_guidance_enabled") return "true";
    if (key == "cutoff_alerts_enabled") return "true";
    if (key == "history_tools_enabled") return "true";
    if (key == "goal_tools_enabled") return "true";
    if (key == "show_native_quest_direction") return "false";
    if (key == "route_detail_view") return "automatic";
    if (key == "world_route_mode") return "witcher_senses";
    if (key == "world_route_remembered_mode") return "witcher_senses";
    if (key == "spoiler_protection_enabled") return "true";
    if (key == "spoiler_knowledge_basis") return "checkpoint";
    if (key == "minimap_lookahead_visits") return "5";
    if (key == "onboarding_completed") return "false";
    return "";
}

function TravelerSharedPreferenceValueValid(key : string, value : string) : bool
{
    if (key == "map_planner_enabled") return value == "true" || value == "false";
    if (key == "minimap_guidance_enabled") return value == "true" || value == "false";
    if (key == "cutoff_alerts_enabled") return value == "true" || value == "false";
    if (key == "history_tools_enabled") return value == "true" || value == "false";
    if (key == "goal_tools_enabled") return value == "true" || value == "false";
    if (key == "show_native_quest_direction") return value == "true" || value == "false";
    if (key == "route_detail_view") return value == "automatic" || value == "overview" || value == "detailed";
    if (key == "world_route_mode") return value == "none" || value == "witcher_senses" || value == "always";
    if (key == "world_route_remembered_mode") return value == "witcher_senses" || value == "always";
    if (key == "spoiler_protection_enabled") return value == "true" || value == "false";
    if (key == "spoiler_knowledge_basis") return value == "checkpoint" || value == "checkpoint_and_selected_archives";
    if (key == "minimap_lookahead_visits") return value == "1" || value == "2" || value == "3" || value == "4" || value == "5" || value == "6" || value == "7" || value == "8" || value == "9" || value == "10" || value == "11" || value == "12" || value == "13" || value == "14" || value == "15" || value == "16" || value == "17" || value == "18" || value == "19" || value == "20";
    if (key == "onboarding_completed") return value == "true" || value == "false";
    return false;
}

struct TravelerSharedPreferenceRead
{
    var available, storedValueValid, usedDefault : bool;
    var value, storedValue, reason : string;
}

function TravelerReadSharedPreference(key : string) : TravelerSharedPreferenceRead
{
    var result : TravelerSharedPreferenceRead;
    var config : CInGameConfigWrapper;
    var fallback, stored : string;
    fallback = TravelerSharedPreferenceDefault(key);
    if (fallback == "") { result.reason = "unknown_preference"; return result; }
    result.value = fallback;
    result.usedDefault = true;
    if (!theGame) { result.reason = "game_unavailable"; return result; }
    config = (CInGameConfigWrapper)theGame.GetInGameConfigWrapper();
    if (!config) { result.reason = "config_unavailable"; return result; }
    result.available = true;
    stored = config.GetRawConfigValueByStr("the_traveler_shared", key);
    if (StrLen(stored) > 128) { result.reason = "invalid_stored_value"; return result; }
    result.storedValue = stored;
    if (stored == "") { result.reason = "not_configured"; return result; }
    if (!TravelerSharedPreferenceValueValid(key, stored)) { result.reason = "invalid_stored_value"; return result; }
    result.value = stored;
    result.usedDefault = false;
    result.storedValueValid = true;
    return result;
}

// Validate the owner after native getters, which may reenter game lifecycle code.
function TravelerSharedPreferenceOwnerCurrent(game : CR4Game, config : CInGameConfigWrapper) : bool
{
    var current : CInGameConfigWrapper;
    if (!game || theGame != game || !config) return false;
    current = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    return theGame == game && current == config;
}

// Compare-and-set rejects stale panes. Empty expectedStored is allowed only for
// a missing native entry. Post-write uncertainty is reported without retry/rollback.
function TravelerApplySharedPreference(key : string, value : string, expectedStored : string) : string
{
    var config : CInGameConfigWrapper;
    var game : CR4Game;
    var actual : string;
    if (!TravelerSharedPreferenceValueValid(key, value)) return "invalid_preference";
    if (StrLen(expectedStored) > 128) return "invalid_expected_value";
    game = theGame;
    if (!game) return "game_unavailable";
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!config) return "config_unavailable";
    if (!TravelerSharedPreferenceOwnerCurrent(game, config)) return "context_changed";
    actual = config.GetRawConfigValueByStr("the_traveler_shared", key);
    if (!TravelerSharedPreferenceOwnerCurrent(game, config)) return "context_changed";
    if (actual != expectedStored) return "stale_preference";
    if (actual == value) return "unchanged";
    config.SetRawConfigValueByStr("the_traveler_shared", key, value);
    if (!TravelerSharedPreferenceOwnerCurrent(game, config)) return "write_context_changed_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_shared", key);
    if (!TravelerSharedPreferenceOwnerCurrent(game, config)) return "write_context_changed_uncertain";
    if (actual != value) return "write_readback_failed";
    game.SaveUserSettings();
    if (!TravelerSharedPreferenceOwnerCurrent(game, config)) return "flush_context_changed_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_shared", key);
    if (!TravelerSharedPreferenceOwnerCurrent(game, config)) return "flush_context_changed_uncertain";
    if (actual != value) return "flush_readback_failed";
    return "applied_durability_unverified";
}

// Native defaults/registration are provided by the scoped base INI + matrix XML.
// Base-default migration is configuration layering, not a script setter on read.
// A raw effective value may come from base defaults or user.settings; this API
// does not disclose that provenance and cannot establish restart durability.
function TravelerSharedPreferenceKeyAt(index : int) : string
{
    if (index == 0) return "map_planner_enabled";
    if (index == 1) return "minimap_guidance_enabled";
    if (index == 2) return "cutoff_alerts_enabled";
    if (index == 3) return "history_tools_enabled";
    if (index == 4) return "goal_tools_enabled";
    if (index == 5) return "show_native_quest_direction";
    if (index == 6) return "route_detail_view";
    if (index == 7) return "world_route_mode";
    if (index == 8) return "world_route_remembered_mode";
    if (index == 9) return "spoiler_protection_enabled";
    if (index == 10) return "spoiler_knowledge_basis";
    if (index == 11) return "minimap_lookahead_visits";
    if (index == 12) return "onboarding_completed";
    return "";
}

// This explicit diagnostic is read-only and available before a checkpoint load.
// No player, journal, quest or run-specific state is requested or serialized.
exec function traveler_shared_preferences_status(requestToken : int)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var index, groupIndex, groupCount, effectiveValid, missing, invalid : int;
    var key, value, reason : string;
    if (requestToken <= 0)
    {
        LogChannel('TheTravelerProbe', "TRAVELER_SHARED_PREFERENCES|schema=1|source_token=shared-registration-v1|request=0|reason=invalid_request|read_only=true|durability=unverified");
        return;
    }
    reason = "";
    game = theGame;
    if (!game) reason = "game_unavailable";
    if (game) config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (reason == "" && !config) reason = "config_unavailable";
    groupIndex = -1;
    if (reason == "")
    {
        groupIndex = config.GetGroupIdx("the_traveler_shared");
        if (!TravelerSharedPreferenceOwnerCurrent(game, config)) reason = "context_changed";
        if (reason == "")
        {
            groupCount = config.GetGroupsNum();
            if (!TravelerSharedPreferenceOwnerCurrent(game, config)) reason = "context_changed";
        }
        if (reason == "" && (groupCount < 0 || groupCount > 4096 || groupIndex < -1 || groupIndex >= groupCount)) reason = "invalid_group_metadata";
    }
    if (reason == "")
    {
        for (index = 0; index < 13; index += 1)
        {
            key = TravelerSharedPreferenceKeyAt(index);
            value = config.GetRawConfigValueByStr("the_traveler_shared", key);
            if (!TravelerSharedPreferenceOwnerCurrent(game, config))
            {
                reason = "context_changed";
                break;
            }
            if (value == "") missing += 1;
            else if (StrLen(value) > 128 || !TravelerSharedPreferenceValueValid(key, value)) invalid += 1;
            else effectiveValid += 1;
        }
        if (reason == "" && groupIndex < 0) reason = "group_metadata_missing";
        if (reason == "" && (missing > 0 || invalid > 0)) reason = "effective_values_incomplete";
    }
    LogChannel('TheTravelerProbe', "TRAVELER_SHARED_PREFERENCES|schema=1|source_token=shared-registration-v1|request=" + requestToken + "|reason=" + reason + "|group_index=" + groupIndex + "|effective_valid=" + effectiveValid + "|missing=" + missing + "|invalid=" + invalid + "|read_only=true|durability=unverified");
}

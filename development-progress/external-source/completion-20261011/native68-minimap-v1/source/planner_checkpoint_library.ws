// Independent, explicit native save library. Config storage is separate from
// CR4Game saved fields, so browsing at main menu requires no loaded player.
// Never SaveGame/LoadGame/DeleteSavedGame. Names are grouping, not ancestry.
struct TravelerLibraryRecord
{
    var filename, saveType, slot, displayName, runName, branchName, title, note : string;
    var runId, branchId : string;
}
struct TravelerLibrarySnapshot
{
    var success : bool;
    var reason, head : string;
    var bank, revision : int;
    var records : array<TravelerLibraryRecord>;
    var saves : array<SSavegameInfo>;
    var displays : array<string>;
}
@addField(CR4IngameMenu)
private var travelerLibraryRequest : int;
@addField(CR4IngameMenu)
private var travelerLibraryReadRequest : int;
@addField(CR4IngameMenu)
private var travelerLibraryActive : bool;
@addField(CR4IngameMenu)
private var travelerLibraryExecuting : bool;
@addField(CR4IngameMenu)
private var travelerLibraryReadReady : bool;
@addField(CR4IngameMenu)
private var travelerLibraryReadHead : string;
@addField(CR4IngameMenu)
private var travelerLibraryReadSnapshot : TravelerLibrarySnapshot;
@addField(CR4IngameMenu)
private var travelerLibraryKeyboard : TravelerLibraryTextInput;

function TravelerLibraryUnsigned(text : string, maximum : int) : int
{
    var i, value : int;
    if (StrLen(text) == 0 || StrLen(text) > 10) return -1;
    for (i = 0; i < StrLen(text); i += 1) if (StrFindFirst("0123456789", StrMid(text, i, 1)) < 0) return -1;
    value = StringToInt(text, -1);
    if (value < 0 || value > maximum || IntToString(value) != text) return -1;
    return value;
}
function TravelerLibraryPack(text : string) : string
{ return IntToString(StrLen(text)) + ":" + text; }
function TravelerLibraryTake(out remaining : string, maximum : int, out value : string) : bool
{
    var colon, length : int;
    colon = StrFindFirst(remaining, ":");
    if (colon < 1 || colon > 10) return false;
    length = TravelerLibraryUnsigned(StrMid(remaining, 0, colon), maximum);
    if (length < 0 || StrLen(remaining) - colon - 1 < length) return false;
    value = StrMid(remaining, colon + 1, length);
    remaining = StrMid(remaining, colon + 1 + length);
    return true;
}
function TravelerLibraryRecordValid(record : TravelerLibraryRecord) : bool
{
    return TravelerLibraryGroupIdentityValid(record) && (record.saveType == "manual" || record.saveType == "auto" || record.saveType == "quick" || record.saveType == "checkpoint" || record.saveType == "forced_checkpoint") && IntToString(StringToInt(record.slot, 0)) == record.slot && StrLen(record.filename) > 0 && StrLen(record.filename) <= 512 && StrLen(record.saveType) > 0 && StrLen(record.saveType) <= 32 && StrLen(record.slot) <= 12 && StrLen(record.displayName) <= 512 && StrLen(record.runName) <= 96 && StrLen(record.branchName) <= 96 && ((record.runName == "") == (record.branchName == "")) && StrLen(record.title) <= 160 && StrLen(record.note) <= 2048;
}
function TravelerLibraryRecordPack(record : TravelerLibraryRecord) : string
{
    return TravelerLibraryPack(record.filename) + TravelerLibraryPack(record.saveType) + TravelerLibraryPack(record.slot) + TravelerLibraryPack(record.displayName) + TravelerLibraryPack(record.runName) + TravelerLibraryPack(record.branchName) + TravelerLibraryPack(record.title) + TravelerLibraryPack(record.note) + TravelerLibraryPack(record.runId) + TravelerLibraryPack(record.branchId);
}
function TravelerLibraryRecordParse(text : string, out record : TravelerLibraryRecord) : bool
{
    if (StrLen(text) > 4096) return false;
    if (!TravelerLibraryTake(text, 512, record.filename) || !TravelerLibraryTake(text, 32, record.saveType) || !TravelerLibraryTake(text, 12, record.slot) || !TravelerLibraryTake(text, 512, record.displayName) || !TravelerLibraryTake(text, 96, record.runName) || !TravelerLibraryTake(text, 96, record.branchName) || !TravelerLibraryTake(text, 160, record.title) || !TravelerLibraryTake(text, 2048, record.note)) return false;
    record.runId = ""; record.branchId = "";
    if (text != "" && (!TravelerLibraryTake(text, 64, record.runId) || !TravelerLibraryTake(text, 64, record.branchId) || text != "")) return false;
    return TravelerLibraryRecordValid(record);
}
// v2 escapes actual literal CR/LF/tab, without StrChar's native control clamp.
// Other characters below SPACE are unsupported and rejected before bank writes.
function TravelerLibraryStorageSupported(text : string) : bool
{
    var i : int;
    var ch : string;
    if (StrLen(text) > 262144) return false;
    for (i = 0; i < StrLen(text); i += 1)
    {
        ch = StrMid(text, i, 1);
        if (ch != StrChar(269) && ch != StrChar(266) && ch != StrChar(265) && StrCmp(ch, StrChar(32), 1, false) < 0) return false;
    }
    return true;
}
function TravelerLibraryStorageLegacyEncode(text : string) : string
{
    text = StrReplaceAll(text, "%", "%P"); text = StrReplaceAll(text, StrChar(32), "%C00");
    text = StrReplaceAll(text, "\\", "%B"); text = StrReplaceAll(text, "\"", "%Q");
    text = StrReplaceAll(text, ";", "%S"); text = StrReplaceAll(text, "=", "%E");
    text = StrReplaceAll(text, "[", "%L"); text = StrReplaceAll(text, "]", "%R");
    return "v1:" + text;
}
function TravelerLibraryStorageOldEncode(text : string) : string
{
    if (StrLen(text) > 4096 || !TravelerLibraryStorageSupported(text)) return "";
    text = StrReplaceAll(text, "%", "%P");
    text = StrReplaceAll(text, StrChar(32), "%C32");
    text = StrReplaceAll(text, StrChar(269), "%C13"); text = StrReplaceAll(text, StrChar(266), "%C10"); text = StrReplaceAll(text, StrChar(265), "%C09");
    text = StrReplaceAll(text, "\\", "%B"); text = StrReplaceAll(text, "\"", "%Q");
    text = StrReplaceAll(text, ";", "%S"); text = StrReplaceAll(text, "=", "%E");
    text = StrReplaceAll(text, "[", "%L"); text = StrReplaceAll(text, "]", "%R");
    return "v2:" + text;
}
function TravelerLibraryStorageOldDecode(text : string, out decoded : string) : bool
{
    var legacy : bool;
    if (StrLen(text) < 3 || StrLen(text) > 24576) return false;
    legacy = StrMid(text, 0, 3) == "v1:";
    if (!legacy && StrMid(text, 0, 3) != "v2:") return false;
    decoded = StrMid(text, 3);
    if (legacy) decoded = StrReplaceAll(decoded, "%C00", StrChar(32));
    else
    {
        decoded = StrReplaceAll(decoded, "%C32", StrChar(32));
        decoded = StrReplaceAll(decoded, "%C13", StrChar(269)); decoded = StrReplaceAll(decoded, "%C10", StrChar(266)); decoded = StrReplaceAll(decoded, "%C09", StrChar(265));
    }
    decoded = StrReplaceAll(decoded, "%B", "\\"); decoded = StrReplaceAll(decoded, "%Q", "\"");
    decoded = StrReplaceAll(decoded, "%S", ";"); decoded = StrReplaceAll(decoded, "%E", "=");
    decoded = StrReplaceAll(decoded, "%L", "["); decoded = StrReplaceAll(decoded, "%R", "]");
    decoded = StrReplaceAll(decoded, "%P", "%");
    if (StrLen(decoded) > 4096 || !TravelerLibraryStorageSupported(decoded)) return false;
    if (legacy) return TravelerLibraryStorageLegacyEncode(decoded) == text;
    return TravelerLibraryStorageOldEncode(decoded) == text;
}
// v3 copies native TString bytes directly; StrReplaceAll trims split segments.
function TravelerLibraryStorageEncode(text : string) : string
{
    var i, inputBytes : int;
    var ch, encoded : string;
    inputBytes = StrLen(text);
    if (inputBytes > 4096 || !TravelerLibraryStorageSupported(text)) return "";
    for (i = 0; i < inputBytes; i += 1)
    {
        ch = StrMid(text, i, 1);
        if (ch == StrChar(37)) encoded += "%P";
        else if (ch == StrChar(32)) encoded += "%C32";
        else if (ch == StrChar(269)) encoded += "%C13";
        else if (ch == StrChar(266)) encoded += "%C10";
        else if (ch == StrChar(265)) encoded += "%C09";
        else if (ch == StrChar(92)) encoded += "%B";
        else if (ch == StrChar(34)) encoded += "%Q";
        else if (ch == StrChar(59)) encoded += "%S";
        else if (ch == StrChar(61)) encoded += "%E";
        else if (ch == StrChar(91)) encoded += "%L";
        else if (ch == StrChar(93)) encoded += "%R";
        else encoded += ch;
    }
    return "v3:" + encoded;
}
function TravelerLibraryStorageDecode(text : string, out decoded : string) : bool
{
    var i, inputBytes, width : int;
    var token, ch, result : string;
    inputBytes = StrLen(text);
    if (inputBytes < 3 || inputBytes > 24576) return false;
    if (StrMid(text, 0, 3) == "v1:" || StrMid(text, 0, 3) == "v2:")
        return TravelerLibraryStorageOldDecode(text, decoded);
    if (StrMid(text, 0, 3) != "v3:") return false;
    i = 3;
    while (i < inputBytes)
    {
        ch = StrMid(text, i, 1); width = 1;
        if (ch == StrChar(37))
        {
            token = StrMid(text, i, 2); width = 2;
            if (token == "%P") ch = StrChar(37);
            else if (token == "%B") ch = StrChar(92);
            else if (token == "%Q") ch = StrChar(34);
            else if (token == "%S") ch = StrChar(59);
            else if (token == "%E") ch = StrChar(61);
            else if (token == "%L") ch = StrChar(91);
            else if (token == "%R") ch = StrChar(93);
            else
            {
                token = StrMid(text, i, 4); width = 4;
                if (token == "%C32") ch = StrChar(32);
                else if (token == "%C13") ch = StrChar(269);
                else if (token == "%C10") ch = StrChar(266);
                else if (token == "%C09") ch = StrChar(265);
                else return false;
            }
            if (i + width > inputBytes) return false;
        }
        result += ch;
        if (StrLen(result) > 4096) return false;
        i += width;
    }
    if (!TravelerLibraryStorageSupported(result) || TravelerLibraryStorageEncode(result) != text) return false;
    decoded = result;
    return true;
}
function TravelerLibraryHead(bank : int, revision : int, count : int) : string
{ return "1:" + IntToString(bank) + ":" + IntToString(revision) + ":" + IntToString(count); }
function TravelerLibraryParseHead(text : string, out bank : int, out revision : int, out count : int) : bool
{
    var colon : int;
    var field : string;
    if (StrLen(text) > 40 || StrMid(text, 0, 2) != "1:") return false;
    text = StrMid(text, 2); colon = StrFindFirst(text, ":");
    if (colon < 1) return false;
    bank = TravelerLibraryUnsigned(StrMid(text, 0, colon), 1); text = StrMid(text, colon + 1);
    colon = StrFindFirst(text, ":"); if (colon < 1) return false;
    revision = TravelerLibraryUnsigned(StrMid(text, 0, colon), 2147483647); count = TravelerLibraryUnsigned(StrMid(text, colon + 1), 64);
    return bank >= 0 && revision >= 0 && count >= 0;
}
function TravelerLibraryKey(bank : int, index : int) : string
{ return "bank" + IntToString(bank) + "_" + IntToString(index); }
function TravelerLibrarySaveType(info : SSavegameInfo) : string
{
    if (info.slotType == SGT_Manual) return "manual";
    if (info.slotType == SGT_AutoSave) return "auto";
    if (info.slotType == SGT_QuickSave) return "quick";
    if (info.slotType == SGT_CheckPoint) return "checkpoint";
    if (info.slotType == SGT_ForcedCheckPoint) return "forced_checkpoint";
    return "native_unknown";
}
function TravelerLibraryMatches(record : TravelerLibraryRecord, info : SSavegameInfo, display : string) : bool
{ return record.filename == info.filename && record.saveType == TravelerLibrarySaveType(info) && record.slot == IntToString(info.slotIndex) && record.displayName == display; }
@addMethod(CR4IngameMenu)
function TravelerLibraryIntent(requestId : int, game : CR4Game) : bool
{ return game && theGame == game && travelerLibraryActive && requestId > 0 && requestId == travelerLibraryRequest; }
@addMethod(CR4IngameMenu)
function TravelerLibraryCurrent(requestId : int, game : CR4Game, config : CInGameConfigWrapper) : bool
{
    var gui : CR4GuiManager;
    var menu : CR4Menu;
    var depth : int;
    if (!TravelerLibraryIntent(requestId, game) || !config) return false;
    if ((CInGameConfigWrapper)game.GetInGameConfigWrapper() != config) return false;
    gui = game.GetGuiManager(); if (!gui) return false;
    menu = gui.GetRootMenu();
    for (depth = 0; depth < 8 && menu; depth += 1) { if (menu == this) break; menu = (CR4Menu)menu.GetSubMenu(); }
    if (game.GetGuiManager() != gui || (CInGameConfigWrapper)game.GetInGameConfigWrapper() != config) return false;
    // Re-observe the menu chain after config/GUI native reads.
    if (menu != this || depth >= 8) return false;
    menu = gui.GetRootMenu();
    for (depth = 0; depth < 8 && menu; depth += 1) { if (menu == this) break; menu = (CR4Menu)menu.GetSubMenu(); }
    return menu == this && depth < 8 && TravelerLibraryIntent(requestId, game);
}
@addMethod(CR4IngameMenu)
function TravelerLibraryReserve(requestId : int) : bool
{
    if (requestId <= travelerLibraryRequest || requestId <= 0) return false;
    travelerLibraryRequest = requestId; travelerLibraryActive = true; travelerLibraryExecuting = true;
    return true;
}
@addMethod(CR4IngameMenu)
event OnPlannerLibraryCancel(requestId : int)
{
    if (requestId == travelerLibraryRequest) { travelerLibraryActive = false; travelerLibraryReadReady = false; travelerLibraryExecuting = false; }
}
@addMethod(CR4IngameMenu)
function TravelerLibraryReadNative(requestId : int, game : CR4Game, config : CInGameConfigWrapper) : TravelerLibrarySnapshot
{
    var result : TravelerLibrarySnapshot;
    var row : TravelerLibraryRecord;
    var i, j, count, groupIndex, groupCount, bytes : int;
    var stored, decoded, currentHead : string;
    var info : SSavegameInfo;
    if (!TravelerLibraryCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    groupIndex = config.GetGroupIdx("the_traveler_library");
    if (!TravelerLibraryCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    groupCount = config.GetGroupsNum();
    if (!TravelerLibraryCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    if (groupIndex < 0 || groupCount <= 0 || groupCount > 4096 || groupIndex >= groupCount) { result.reason = "registry_unavailable"; return result; }
    result.head = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (!TravelerLibraryCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    if (!TravelerLibraryParseHead(result.head, result.bank, result.revision, count)) { result.reason = "invalid_registry"; return result; }
    stored = config.GetRawConfigValueByStr("the_traveler_library", "ready" + IntToString(result.bank));
    if (!TravelerLibraryCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    if (stored != result.head) { result.reason = "registry_incomplete"; return result; }
    for (i = 0; i < count; i += 1)
    {
        stored = config.GetRawConfigValueByStr("the_traveler_library", TravelerLibraryKey(result.bank, i));
        if (!TravelerLibraryCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
        bytes += StrLen(stored); if (bytes > 262144 || !TravelerLibraryStorageDecode(stored, decoded) || !TravelerLibraryRecordParse(decoded, row)) { result.reason = "invalid_registry"; return result; }
        for (j = 0; j < i; j += 1) if (result.records[j].filename == row.filename) { result.reason = "duplicate_registry_identity"; return result; }
        result.records.PushBack(row);
    }
    if (!TravelerLibraryGroupsConsistent(result.records, result.revision)) { result.reason = "invalid_group_registry"; return result; }
    if (!game.ListSavedGames(result.saves)) { result.reason = "native_saves_unavailable"; return result; }
    if (!TravelerLibraryCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
    if (result.saves.Size() > 512) { result.reason = "native_saves_over_limit"; return result; }
    for (i = 0; i < result.saves.Size(); i += 1)
    {
        info = result.saves[i];
        if (StrLen(info.filename) == 0 || StrLen(info.filename) > 512) { result.reason = "invalid_native_identity"; return result; }
        for (j = 0; j < i; j += 1) if (result.saves[j].filename == info.filename) { result.reason = "duplicate_native_identity"; return result; }
        stored = game.GetDisplayNameForSavedGame(info);
        if (!TravelerLibraryCurrent(requestId, game, config)) { result.reason = "context_changed"; return result; }
        bytes += StrLen(stored) + StrLen(info.filename);
        if (StrLen(stored) > 512 || bytes > 262144) { result.reason = "native_metadata_over_limit"; return result; }
        result.displays.PushBack(stored);
    }
    currentHead = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (!TravelerLibraryCurrent(requestId, game, config) || currentHead != result.head) { result.reason = "registry_changed"; return result; }
    if (!TravelerLibrarySavesCurrent(requestId, game, config, result)) { result.reason = "save_metadata_changed"; return result; }
    result.success = true; return result;
}
// Recheck actual filename/type/opaque-slot/combo and display metadata. This
// verifies observed metadata only; native APIs expose no save-byte hash/UID.
@addMethod(CR4IngameMenu)
function TravelerLibrarySavesCurrent(requestId : int, game : CR4Game, config : CInGameConfigWrapper, snapshot : TravelerLibrarySnapshot) : bool
{
    var saves : array<SSavegameInfo>;
    var i : int;
    var display : string;
    if (!game.ListSavedGames(saves)) return false;
    if (!TravelerLibraryCurrent(requestId, game, config) || saves.Size() != snapshot.saves.Size() || saves.Size() > 512) return false;
    for (i = 0; i < saves.Size(); i += 1)
    {
        if (saves[i].filename != snapshot.saves[i].filename || saves[i].slotType != snapshot.saves[i].slotType || saves[i].slotIndex != snapshot.saves[i].slotIndex || saves[i].comboStatus != snapshot.saves[i].comboStatus) return false;
        display = game.GetDisplayNameForSavedGame(saves[i]);
        if (!TravelerLibraryCurrent(requestId, game, config) || display != snapshot.displays[i]) return false;
    }
    return TravelerLibraryIntent(requestId, game);
}
@addMethod(CR4IngameMenu)
function TravelerLibraryPublish(requestId : int, kind : string, reason : string, applied : bool, snapshot : TravelerLibrarySnapshot, game : CR4Game, config : CInGameConfigWrapper, optional field : string, optional text : string) : void
{
    var storage : CScriptedFlashValueStorage;
    var envelope, row : CScriptedFlashObject;
    var rows, detached, planRows : CScriptedFlashArray;
    var loaded : TravelerPlannerLoadedBranch;
    var plans : TravelerPlannerBranchPlans;
    var plan : TravelerPlannerBranchPlan;
    var planHead : string;
    var i, j, index : int;
    var record : TravelerLibraryRecord;
    if (!TravelerLibraryCurrent(requestId, game, config)) return;
    loaded = game.TravelerPlannerLoadedBranchRead(snapshot);
    plans = TravelerBranchPlansRead(requestId, game, config);
    storage = GetMenuFlashValueStorage(); if (!storage) return;
    envelope = storage.CreateTempFlashObject(); rows = storage.CreateTempFlashArray(); detached = storage.CreateTempFlashArray();
    envelope.SetMemberFlashInt("schemaVersion", 3); envelope.SetMemberFlashInt("requestId", requestId);
    envelope.SetMemberFlashString("kind", kind); envelope.SetMemberFlashString("reason", reason);
    envelope.SetMemberFlashBool("success", snapshot.success && reason == ""); envelope.SetMemberFlashBool("applied", applied);
    envelope.SetMemberFlashBool("durabilityVerified", false); envelope.SetMemberFlashBool("byteIdentityVerified", false); envelope.SetMemberFlashBool("historyAvailable", false);
    envelope.SetMemberFlashBool("ancestryVerified", false);
    envelope.SetMemberFlashInt("readRequestId", travelerLibraryReadRequest);
    envelope.SetMemberFlashString("head", snapshot.head); envelope.SetMemberFlashInt("revision", snapshot.revision);
    if (snapshot.success && reason == "")
    {
        for (i = 0; i < snapshot.saves.Size(); i += 1)
        {
            index = -1;
            for (j = 0; j < snapshot.records.Size(); j += 1) if (TravelerLibraryMatches(snapshot.records[j], snapshot.saves[i], snapshot.displays[i])) index = j;
            row = storage.CreateTempFlashObject();
            row.SetMemberFlashInt("index", i); row.SetMemberFlashString("filename", snapshot.saves[i].filename);
            row.SetMemberFlashString("saveType", TravelerLibrarySaveType(snapshot.saves[i])); row.SetMemberFlashInt("slot", snapshot.saves[i].slotIndex); row.SetMemberFlashString("displayName", snapshot.displays[i]);
            row.SetMemberFlashBool("associationAssigned", index >= 0 && snapshot.records[index].runName != "");
            row.SetMemberFlashBool("metadataMismatch", false);
            for (j = 0; j < snapshot.records.Size(); j += 1) if (snapshot.records[j].filename == snapshot.saves[i].filename && index < 0) row.SetMemberFlashBool("metadataMismatch", true);
            if (index >= 0)
            {
                record = snapshot.records[index];
                row.SetMemberFlashString("runName", record.runName); row.SetMemberFlashString("branchName", record.branchName); row.SetMemberFlashString("title", record.title); row.SetMemberFlashString("note", record.note);
                row.SetMemberFlashString("runId", record.runId); row.SetMemberFlashString("branchId", record.branchId);
            }
            else
            { row.SetMemberFlashString("runName", ""); row.SetMemberFlashString("branchName", ""); row.SetMemberFlashString("title", ""); row.SetMemberFlashString("note", ""); row.SetMemberFlashString("runId", ""); row.SetMemberFlashString("branchId", ""); }
            row.SetMemberFlashBool("groupIdentityAssigned", index >= 0 && snapshot.records[index].runId != "");
            rows.PushBackFlashObject(row);
        }
        for (i = 0; i < snapshot.records.Size(); i += 1)
        {
            index = -1;
            for (j = 0; j < snapshot.saves.Size(); j += 1) if (TravelerLibraryMatches(snapshot.records[i], snapshot.saves[j], snapshot.displays[j])) index = j;
            if (index >= 0) continue;
            record = snapshot.records[i]; row = storage.CreateTempFlashObject();
            row.SetMemberFlashString("filename", record.filename); row.SetMemberFlashString("runName", record.runName); row.SetMemberFlashString("branchName", record.branchName); row.SetMemberFlashString("title", record.title); row.SetMemberFlashString("note", record.note);
            row.SetMemberFlashString("runId", record.runId); row.SetMemberFlashString("branchId", record.branchId);
            detached.PushBackFlashObject(row);
        }
    }
    envelope.SetMemberFlashArray("rows", rows); envelope.SetMemberFlashArray("detached", detached);
    envelope.SetMemberFlashBool("loadedGroupAvailable", loaded.success);
    if (loaded.success)
    {
        envelope.SetMemberFlashInt("loadedLoadSerial", loaded.loadSerial); envelope.SetMemberFlashInt("loadedCheckpointRevision", loaded.checkpointRevision);
        envelope.SetMemberFlashBool("loadedGroupAssigned", loaded.assigned); envelope.SetMemberFlashBool("loadedGroupRegistryMatched", loaded.registryMatched);
        envelope.SetMemberFlashString("loadedRunId", loaded.runId); envelope.SetMemberFlashString("loadedBranchId", loaded.branchId);
    }
    envelope.SetMemberFlashBool("planRegistryAvailable", plans.success);
    envelope.SetMemberFlashString("planHead", plans.head);
    envelope.SetMemberFlashBool("completeGoalPlanCoverage", false);
    planRows = storage.CreateTempFlashArray();
    if (plans.success)
    {
        for (i = 0; i < plans.plans.Size(); i += 1)
        {
            plan = plans.plans[i]; row = storage.CreateTempFlashObject();
            row.SetMemberFlashString("runId", plan.runId); row.SetMemberFlashString("branchId", plan.branchId);
            row.SetMemberFlashString("sourceBranchId", plan.sourceBranchId);
            row.SetMemberFlashInt("sourceLoadSerial", plan.sourceLoadSerial); row.SetMemberFlashInt("sourceCheckpointRevision", plan.sourceCheckpointRevision);
            row.SetMemberFlashInt("stopCount", plan.stops.Size()); row.SetMemberFlashInt("deferralCount", plan.deferrals.Size());
            row.SetMemberFlashBool("targetWitnessMatched", TravelerBranchWitnessMatches(snapshot, plan.runId, plan.branchId, plan.targetWitness));
            planRows.PushBackFlashObject(row);
        }
    }
    envelope.SetMemberFlashArray("branchPlans", planRows);

    if (kind == "text") { envelope.SetMemberFlashString("field", field); envelope.SetMemberFlashString("text", text); }
    if (!TravelerLibraryCurrent(requestId, game, config)) return;
    if (loaded.success && !game.TravelerPlannerLoadedBranchNativeCurrent(loaded)) return;
    if (plans.success)
    {
        planHead = config.GetRawConfigValueByStr("the_traveler_branch_plans", "head");
        if (planHead != plans.head) return;
    }
    if ((loaded.success && !game.TravelerPlannerLoadedBranchNativeCurrent(loaded)) || !TravelerLibraryCurrent(requestId, game, config)) return;
    if (!TravelerLibraryIntent(requestId, game) || (loaded.success && !game.TravelerPlannerLoadedBranchCurrent(loaded))) return;
    if (kind == "read" && snapshot.success && reason == "")
    { travelerLibraryLoadedRead = loaded; travelerLibraryPlansReadHead = plans.head; travelerLibraryReadSnapshot = snapshot; travelerLibraryReadRequest = requestId; travelerLibraryReadHead = snapshot.head; travelerLibraryReadReady = true; }
    travelerLibraryExecuting = false;
    storage.SetFlashObject("planner.library", envelope);
    LogChannel('TheTravelerProbe', "TRAVELER_LIBRARY|stage=published|request=" + requestId + "|kind=" + kind + "|success=" + (snapshot.success && reason == "") + "|applied=" + applied + "|count=" + snapshot.saves.Size() + "|revision=" + snapshot.revision + "|reason=" + reason + "|disk_durability=unverified|byte_identity=unverified");
}
@addMethod(CR4IngameMenu)
event OnPlannerLibraryRead(requestId : int)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var snapshot : TravelerLibrarySnapshot;
    if (!TravelerLibraryReserve(requestId)) return false;
    travelerLibraryReadReady = false; game = theGame; if (!game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    snapshot = TravelerLibraryReadNative(requestId, game, config);
    TravelerLibraryPublish(requestId, "read", snapshot.reason, false, snapshot, game, config);
    return true;
}
@addMethod(CR4IngameMenu)
function TravelerLibraryWrite(requestId : int, game : CR4Game, config : CInGameConfigWrapper, snapshot : TravelerLibrarySnapshot, records : array<TravelerLibraryRecord>) : string
{
    var newHead, actual, value : string;
    var bank, i, bytes : int;
    if (snapshot.revision >= 2147483647) return "revision_exhausted";
    if (records.Size() > 64) return "registry_full";
    if (!TravelerLibraryGroupsConsistent(records, snapshot.revision + 1)) return "invalid_group_registry";
    for (i = 0; i < records.Size(); i += 1)
    {
        if (!TravelerLibraryRecordValid(records[i])) return "invalid_registry";
        if (!TravelerLibraryStorageSupported(TravelerLibraryRecordPack(records[i]))) return "unsupported_storage_control";
        bytes += StrLen(TravelerLibraryStorageEncode(TravelerLibraryRecordPack(records[i])));
        if (bytes > 262144) return "registry_text_over_limit";
    }
    bank = 1 - snapshot.bank; newHead = TravelerLibraryHead(bank, snapshot.revision + 1, records.Size());
    actual = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (!TravelerLibraryCurrent(requestId, game, config) || actual != snapshot.head) return "stale_registry";
    // The published bank is never modified. A partial inactive bank is ignored.
    config.SetRawConfigValueByStr("the_traveler_library", "ready" + IntToString(bank), "pending");
    if (!TravelerLibraryCurrent(requestId, game, config)) return "write_context_changed_uncertain";
    for (i = 0; i < records.Size(); i += 1)
    {
        value = TravelerLibraryStorageEncode(TravelerLibraryRecordPack(records[i]));
        config.SetRawConfigValueByStr("the_traveler_library", TravelerLibraryKey(bank, i), value);
        if (!TravelerLibraryCurrent(requestId, game, config)) return "write_context_changed_uncertain";
        actual = config.GetRawConfigValueByStr("the_traveler_library", TravelerLibraryKey(bank, i));
        if (!TravelerLibraryCurrent(requestId, game, config) || actual != value) return "write_readback_failed_uncertain";
    }
    config.SetRawConfigValueByStr("the_traveler_library", "ready" + IntToString(bank), newHead);
    if (!TravelerLibraryCurrent(requestId, game, config)) return "write_context_changed_uncertain";
    game.SaveUserSettings();
    if (!TravelerLibraryCurrent(requestId, game, config)) return "flush_context_changed_uncertain";
    // Recheck every new row after flush, and old head immediately before commit.
    for (i = 0; i < records.Size(); i += 1)
    {
        actual = config.GetRawConfigValueByStr("the_traveler_library", TravelerLibraryKey(bank, i));
        if (!TravelerLibraryCurrent(requestId, game, config) || actual != TravelerLibraryStorageEncode(TravelerLibraryRecordPack(records[i]))) return "flush_readback_failed_uncertain";
    }
    actual = config.GetRawConfigValueByStr("the_traveler_library", "ready" + IntToString(bank));
    if (!TravelerLibraryCurrent(requestId, game, config) || actual != newHead) return "flush_readback_failed_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (!TravelerLibraryCurrent(requestId, game, config) || actual != snapshot.head) return "stale_registry_uncertain";
    if (!TravelerLibrarySavesCurrent(requestId, game, config, snapshot)) return "save_metadata_changed_uncertain";
    if (!TravelerLibraryCurrent(requestId, game, config)) return "stale_registry_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_library", "head");
    // No native getter follows this final CAS observation before its setter.
    if (!TravelerLibraryIntent(requestId, game) || actual != snapshot.head) return "stale_registry_uncertain";
    config.SetRawConfigValueByStr("the_traveler_library", "head", newHead);
    if (!TravelerLibraryCurrent(requestId, game, config)) return "commit_context_changed_uncertain";
    game.SaveUserSettings();
    if (!TravelerLibraryCurrent(requestId, game, config)) return "commit_flush_changed_uncertain";
    actual = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (!TravelerLibraryCurrent(requestId, game, config) || actual != newHead) return "commit_readback_failed_uncertain";
    return "";
}
@addMethod(CR4IngameMenu)
event OnPlannerLibraryApply(requestId : int, readRequestId : int, expectedHead : string, saveIndex : int, payload : string, unassignConfirmed : bool, replaceConfirmed : bool)
{
    return OnPlannerLibraryApplyIdentity(requestId, readRequestId, expectedHead, saveIndex, payload, unassignConfirmed, replaceConfirmed, "preserve");
}
@addMethod(CR4IngameMenu)
event OnPlannerLibraryApplyIdentity(requestId : int, readRequestId : int, expectedHead : string, saveIndex : int, payload : string, unassignConfirmed : bool, replaceConfirmed : bool, groupAction : string)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var snapshot, after : TravelerLibrarySnapshot;
    var record : TravelerLibraryRecord;
    var planned : TravelerLibraryGroupPlan;
    var records : array<TravelerLibraryRecord>;
    var i, found : int;
    var reason : string;
    var applied : bool;
    if (groupAction != "preserve" && groupAction != "create_run" && groupAction != "create_branch" && groupAction != "move") return false;
    if (!travelerLibraryActive || travelerLibraryExecuting || !travelerLibraryReadReady || readRequestId != travelerLibraryReadRequest || expectedHead != travelerLibraryReadHead || saveIndex < 0 || saveIndex >= travelerLibraryReadSnapshot.saves.Size() || !TravelerLibraryRecordParse(payload, record)) return false;
    if (!TravelerLibraryMatches(record, travelerLibraryReadSnapshot.saves[saveIndex], travelerLibraryReadSnapshot.displays[saveIndex])) return false;
    if (!TravelerLibraryReserve(requestId)) return false;
    travelerLibraryReadReady = false; game = theGame; if (!game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    snapshot = TravelerLibraryReadNative(requestId, game, config);
    if (!TravelerLibraryCurrent(requestId, game, config)) return false;
    reason = snapshot.reason;
    if (reason == "" && (snapshot.head != expectedHead || saveIndex >= snapshot.saves.Size() || !TravelerLibraryMatches(record, snapshot.saves[saveIndex], snapshot.displays[saveIndex]))) reason = "stale_save_or_registry";
    found = -1;
    if (reason == "")
    {
        records = snapshot.records;
        for (i = 0; i < records.Size(); i += 1) if (records[i].filename == record.filename) found = i;
        if (found >= 0 && !TravelerLibraryMatches(records[found], snapshot.saves[saveIndex], snapshot.displays[saveIndex]) && !replaceConfirmed) reason = "replacement_confirmation_required";
        if (found >= 0 && records[found].runName != "" && record.runName == "" && !unassignConfirmed) reason = "unassign_confirmation_required";
        if (found < 0 && records.Size() == 64) reason = "registry_full";
    }
    if (reason == "")
    {
        planned = TravelerLibraryGroupsPlan(snapshot, record, groupAction, found);
        reason = planned.reason;
        if (planned.success) reason = TravelerLibraryWrite(requestId, game, config, snapshot, planned.records);
        applied = reason == "";
    }
    if (!TravelerLibraryCurrent(requestId, game, config)) return false;
    after = TravelerLibraryReadNative(requestId, game, config);
    if (reason == "" && !after.success) reason = "applied_readback_unavailable_uncertain";
    TravelerLibraryPublish(requestId, "apply", reason, applied, after, game, config);
    return true;
}
// Separate owned latent text input works at main or pause menu without player.
statemachine class TravelerLibraryTextInput extends CR4MenuBase
{
    public var menu : CR4IngameMenu;
    public var game : CR4Game;
    public var input : CInputManager;
    public var config : SVirtualKeyboardConfig;
    public var requestId, readRequestId : int;
    public var head, field : string;
    default autoState = 'Idle';
    public function Finish() { GotoState('Idle'); }
    public function Start() { GotoState('Editing'); }
}
state Idle in TravelerLibraryTextInput {}
state Editing in TravelerLibraryTextInput
{
    event OnEnterState(previous : name) { super.OnEnterState(previous); Edit(); }
    entry function Edit() : void
    {
        var text : string;
        if (!parent.menu || !parent.game || !parent.input || theGame != parent.game || theInput != parent.input) return;
        if (!parent.menu.TravelerLibraryTextCurrent(parent.requestId, parent.readRequestId, parent.head, parent.game)) return;
        text = parent.input.OpenVirtualKeyboard(parent.config);
        if (theGame != parent.game || theInput != parent.input || !parent.menu) return;
        parent.menu.TravelerLibraryTextReceived(parent.requestId, parent.readRequestId, parent.head, parent.field, text, parent.game);
        parent.Finish();
    }
}
function TravelerLibraryFieldMaximum(field : string) : int
{
    if (field == "runName" || field == "branchName") return 96;
    if (field == "title") return 160;
    if (field == "note") return 2048;
    return 0;
}
@addMethod(CR4IngameMenu)
function TravelerLibraryTextCurrent(requestId : int, readRequestId : int, head : string, game : CR4Game) : bool
{
    var config : CInGameConfigWrapper;
    var actual : string;
    if (!game || theGame != game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    if (!TravelerLibraryCurrent(requestId, game, config) || !travelerLibraryReadReady || readRequestId != travelerLibraryReadRequest || head != travelerLibraryReadHead) return false;
    actual = config.GetRawConfigValueByStr("the_traveler_library", "head");
    if (!TravelerLibraryCurrent(requestId, game, config)) return false;
    return actual == head && travelerLibraryReadReady && readRequestId == travelerLibraryReadRequest && head == travelerLibraryReadHead && TravelerLibraryIntent(requestId, game);
}
@addMethod(CR4IngameMenu)
function TravelerLibraryTextReceived(requestId : int, readRequestId : int, head : string, field : string, text : string, game : CR4Game) : void
{
    var config : CInGameConfigWrapper;
    var snapshot : TravelerLibrarySnapshot;
    var reason : string;
    if (!TravelerLibraryTextCurrent(requestId, readRequestId, head, game)) return;
    if (StrLen(text) == 0) reason = "input_cancelled";
    else if (TravelerLibraryFieldMaximum(field) == 0 || StrLen(text) > TravelerLibraryFieldMaximum(field)) reason = "invalid_labels";
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    snapshot = travelerLibraryReadSnapshot;
    if (reason != "") text = "";
    if (!TravelerLibraryTextCurrent(requestId, readRequestId, head, game)) return;
    TravelerLibraryPublish(requestId, "text", reason, false, snapshot, game, config, field, text);
}
@addMethod(CR4IngameMenu)
event OnPlannerLibraryEdit(requestId : int, readRequestId : int, expectedHead : string, field : string, current : string)
{
    var game : CR4Game;
    var keyboard : TravelerLibraryTextInput;
    var keyboardConfig : SVirtualKeyboardConfig;
    var titleKey : string;
    if (TravelerLibraryFieldMaximum(field) == 0 || StrLen(current) > TravelerLibraryFieldMaximum(field) || travelerLibraryExecuting || !travelerLibraryReadReady || readRequestId != travelerLibraryReadRequest || expectedHead != travelerLibraryReadHead) return false;
    if (!TravelerLibraryReserve(requestId)) return false;
    game = theGame;
    if (!TravelerLibraryTextCurrent(requestId, readRequestId, expectedHead, game)) return false;
    titleKey = "plannerRunName";
    if (field == "branchName") titleKey = "plannerBranchName";
    else if (field == "title") titleKey = "plannerCheckpointTitle";
    else if (field == "note") titleKey = "plannerCheckpointNote";
    keyboardConfig.titleStr = GetLocStringByKeyExt("the_traveler_planner_" + titleKey);
    keyboardConfig.defaultStr = current;
    keyboard = new TravelerLibraryTextInput in this;
    if (!keyboard || !TravelerLibraryTextCurrent(requestId, readRequestId, expectedHead, game)) return false;
    keyboard.menu = this; keyboard.game = game; keyboard.input = theInput; keyboard.config = keyboardConfig;
    keyboard.requestId = requestId; keyboard.readRequestId = readRequestId; keyboard.head = expectedHead; keyboard.field = field;
    if (!TravelerLibraryTextCurrent(requestId, readRequestId, expectedHead, game)) return false;
    travelerLibraryKeyboard = keyboard; keyboard.Start(); return true;
}
// Forget removes only an explicit registry row. It never deletes a native save.
@addMethod(CR4IngameMenu)
event OnPlannerLibraryForget(requestId : int, readRequestId : int, expectedHead : string, filename : string, confirmed : bool)
{
    var game : CR4Game;
    var config : CInGameConfigWrapper;
    var snapshot, after : TravelerLibrarySnapshot;
    var records : array<TravelerLibraryRecord>;
    var i, found : int;
    var reason : string;
    var applied : bool;
    if (!confirmed || StrLen(filename) == 0 || StrLen(filename) > 512 || travelerLibraryExecuting || !travelerLibraryActive || !travelerLibraryReadReady || readRequestId != travelerLibraryReadRequest || expectedHead != travelerLibraryReadHead) return false;
    if (!TravelerLibraryReserve(requestId)) return false;
    travelerLibraryReadReady = false; game = theGame; if (!game) return false;
    config = (CInGameConfigWrapper)game.GetInGameConfigWrapper();
    snapshot = TravelerLibraryReadNative(requestId, game, config); reason = snapshot.reason; found = -1;
    if (!TravelerLibraryCurrent(requestId, game, config)) return false;
    if (reason == "" && snapshot.head != expectedHead) reason = "stale_registry";
    if (reason == "")
    {
        for (i = 0; i < snapshot.records.Size(); i += 1)
        { if (snapshot.records[i].filename == filename) found = i; else records.PushBack(snapshot.records[i]); }
        if (found < 0) reason = "association_missing";
    }
    if (reason == "") { reason = TravelerLibraryWrite(requestId, game, config, snapshot, records); applied = reason == ""; }
    if (!TravelerLibraryCurrent(requestId, game, config)) return false;
    after = TravelerLibraryReadNative(requestId, game, config);
    if (reason == "" && !after.success) reason = "applied_readback_unavailable_uncertain";
    TravelerLibraryPublish(requestId, "forget", reason, applied, after, game, config); return true;
}

// Immutable planner grouping IDs. They identify metadata groups, not native
// save bytes, game ancestry, actual choices or a checkpoint rollback history.
// All writes use the existing Library two-bank transaction and native save CAS.
struct TravelerLibraryGroupPlan
{
    var success : bool;
    var reason : string;
    var records : array<TravelerLibraryRecord>;
}
function TravelerLibraryGroupNumber(identity : string, prefix : string) : int
{
    if (StrLen(identity) <= StrLen(prefix) || StrLen(identity) > 64 || StrMid(identity, 0, StrLen(prefix)) != prefix) return -1;
    return TravelerLibraryUnsigned(StrMid(identity, StrLen(prefix)), 2147483647);
}
function TravelerLibraryGroupIdentityValid(record : TravelerLibraryRecord) : bool
{
    if (record.runId == "" && record.branchId == "") return true;
    return record.runName != "" && record.branchName != "" && TravelerLibraryGroupNumber(record.runId, "planner-run:") > 0 && TravelerLibraryGroupNumber(record.branchId, "planner-branch:") > 0;
}
function TravelerLibraryGroupsConsistent(records : array<TravelerLibraryRecord>, revision : int) : bool
{
    var i, j : int;
    if (records.Size() > 64 || revision < 0) return false;
    for (i = 0; i < records.Size(); i += 1)
    {
        if (!TravelerLibraryRecordValid(records[i])) return false;
        for (j = 0; j < i; j += 1) if (records[i].filename == records[j].filename) return false;
        if (records[i].runId == "") continue;
        if (TravelerLibraryGroupNumber(records[i].runId, "planner-run:") > revision || TravelerLibraryGroupNumber(records[i].branchId, "planner-branch:") > revision) return false;
        for (j = 0; j < i; j += 1)
        {
            if (records[i].runId == records[j].runId && records[i].runName != records[j].runName) return false;
            if (records[i].branchId == records[j].branchId && (records[i].runId != records[j].runId || records[i].branchName != records[j].branchName)) return false;
        }
    }
    return true;
}
function TravelerLibraryGroupsPlan(snapshot : TravelerLibrarySnapshot, record : TravelerLibraryRecord, action : string, found : int) : TravelerLibraryGroupPlan
{
    var result : TravelerLibraryGroupPlan;
    var i, target : int;
    var runId, branchId, oldRunId, oldBranchId : string;
    var row : TravelerLibraryRecord;
    if (!snapshot.success || snapshot.revision >= 2147483647 || !TravelerLibraryGroupsConsistent(snapshot.records, snapshot.revision) || found < -1 || found >= snapshot.records.Size() || !TravelerLibraryRecordValid(record)) { result.reason = "invalid_group_plan"; return result; }
    if (action != "preserve" && action != "create_run" && action != "create_branch" && action != "move") { result.reason = "invalid_group_action"; return result; }
    if (found >= 0 && snapshot.records[found].filename != record.filename) { result.reason = "invalid_group_plan"; return result; }
    // IDs may be accepted only from the observed registry, never supplied new IDs.
    if (record.runId != "")
    {
        target = -1;
        for (i = 0; i < snapshot.records.Size(); i += 1)
            if (snapshot.records[i].runId == record.runId && snapshot.records[i].branchId == record.branchId) target = i;
        if (target < 0) { result.reason = "unknown_group_identity"; return result; }
    }
    if (record.runName == "")
    {
        if (action != "preserve") { result.reason = "group_name_required"; return result; }
        record.runId = ""; record.branchId = "";
    }
    else if (action == "move")
    {
        if (record.runId == "") { result.reason = "target_group_required"; return result; }
        record.runName = snapshot.records[target].runName;
        record.branchName = snapshot.records[target].branchName;
    }
    else if (action == "create_run")
    {
        record.runId = "planner-run:" + IntToString(snapshot.revision + 1);
        record.branchId = "planner-branch:" + IntToString(snapshot.revision + 1);
    }
    else if (action == "create_branch")
    {
        if (record.runId == "") { result.reason = "target_run_required"; return result; }
        record.runName = snapshot.records[target].runName;
        record.branchId = "planner-branch:" + IntToString(snapshot.revision + 1);
    }
    else if (found >= 0 && snapshot.records[found].runId != "" && snapshot.records[found].saveType == record.saveType && snapshot.records[found].slot == record.slot && snapshot.records[found].displayName == record.displayName)
    {
        oldRunId = snapshot.records[found].runId; oldBranchId = snapshot.records[found].branchId;
        if (record.runId != "" && (record.runId != oldRunId || record.branchId != oldBranchId)) { result.reason = "explicit_move_required"; return result; }
        // The existing text editors rename groups. A rename never allocates IDs.
        record.runId = oldRunId; record.branchId = oldBranchId;
    }
    else
    {
        if (record.runId != "") { result.reason = "explicit_move_required"; return result; }
        runId = ""; branchId = "";
        for (i = 0; i < snapshot.records.Size(); i += 1)
        {
            row = snapshot.records[i];
            if (row.runId == "" || row.runName != record.runName) continue;
            if (runId != "" && runId != row.runId) { result.reason = "ambiguous_run_name"; return result; }
            runId = row.runId;
            if (row.branchName == record.branchName)
            {
                if (branchId != "" && branchId != row.branchId) { result.reason = "ambiguous_branch_name"; return result; }
                branchId = row.branchId;
            }
        }
        if (runId == "") runId = "planner-run:" + IntToString(snapshot.revision + 1);
        if (branchId == "") branchId = "planner-branch:" + IntToString(snapshot.revision + 1);
        record.runId = runId; record.branchId = branchId;
    }
    result.records = snapshot.records;
    if (action == "preserve" && oldRunId != "" && record.runName != "")
    {
        // Whole-group rename is atomic with the selected save's title/note.
        for (i = 0; i < result.records.Size(); i += 1)
        {
            if (result.records[i].runId == oldRunId) result.records[i].runName = record.runName;
            if (result.records[i].branchId == oldBranchId) result.records[i].branchName = record.branchName;
        }
    }
    if (found < 0) result.records.PushBack(record); else result.records[found] = record;
    if (!TravelerLibraryGroupsConsistent(result.records, snapshot.revision + 1)) { result.records.Clear(); result.reason = "invalid_group_registry"; return result; }
    result.success = true;
    return result;
}

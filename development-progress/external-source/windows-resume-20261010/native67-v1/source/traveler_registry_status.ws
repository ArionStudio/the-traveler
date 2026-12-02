// Verification clone only. Exact protected session; structural registry reads.
// No record bodies, settings writes, save/load, lock or planner mutations.
struct TravelerPlannerRegistryProbeRow
{
    var groupName, head, ready0, reason : string;
    var groupIndex, groupCount, bank, revision, count : int;
    var headValid, ready0Valid, ready0Matches, selectedReadyMatches : bool;
}
@addField(CR4Game)
private var travelerRegistryProbeLastRequest : int;
@addField(CR4Game)
private var travelerRegistryProbeBusyRequest : int;

function traveler_registry_probe_escape(text : string) : string
{
    text = StrReplaceAll(text, "%", "%P");
    text = StrReplaceAll(text, "\r", "%C13"); text = StrReplaceAll(text, "\n", "%C10"); text = StrReplaceAll(text, "\t", "%C09");
    text = StrReplaceAll(text, "|", "%V"); text = StrReplaceAll(text, "=", "%E");
    return "probe1:" + text;
}
@addMethod(CR4Game)
function TravelerRegistryProbeIntent(sessionToken : int, requestToken : int, world : CWorld) : bool
{
    return theGame == this && sessionToken > 0 && sessionToken == travelerCheckpointProbeSessionToken && requestToken == travelerRegistryProbeLastRequest && requestToken == travelerRegistryProbeBusyRequest && !travelerTestClosePrepared && travelerTestLockOwned && travelerTestPauseOwned && travelerTestLockWorld == world && travelerTestPauseWorld == world;
}
@addMethod(CR4Game)
function TravelerRegistryProbeRead(sessionToken : int, requestToken : int) : void
{
    var config : CInGameConfigWrapper;
    var gui : CR4GuiManager;
    var world : CWorld;
    var rows : array<TravelerPlannerRegistryProbeRow>;
    var row : TravelerPlannerRegistryProbeRow;
    var reason, ready : string;
    var i, b, revision, count, limit : int;
    if (requestToken <= 0 || requestToken <= travelerRegistryProbeLastRequest || travelerRegistryProbeBusyRequest > 0) reason = "invalid_request";
    else
    {
        travelerRegistryProbeLastRequest = requestToken; travelerRegistryProbeBusyRequest = requestToken;
        reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "")
        {
            world = travelerTestLockWorld; gui = GetGuiManager(); config = (CInGameConfigWrapper)GetInGameConfigWrapper();
            if (!gui || !config) reason = "native_context_missing";
        }
        for (i = 0; i < 4 && reason == ""; i += 1)
        {
            if (i == 0) { row.groupName = "the_traveler_library"; limit = 64; }
            else if (i == 1) { row.groupName = "the_traveler_presets"; limit = 32; }
            else if (i == 2) { row.groupName = "the_traveler_branch_plans"; limit = 16; }
            else { row.groupName = "the_traveler_run_copies"; limit = 32; }
            row.reason = ""; row.head = ""; row.ready0 = ""; row.bank = 0; row.revision = 0; row.count = 0;
            row.headValid = false; row.ready0Valid = false; row.ready0Matches = false; row.selectedReadyMatches = false;
            row.groupIndex = config.GetGroupIdx(row.groupName); row.groupCount = config.GetGroupsNum();
            if (row.groupCount < 0 || row.groupCount > 4096 || row.groupIndex < -1 || row.groupIndex >= row.groupCount) row.reason = "invalid_group_metadata";
            else if (row.groupIndex < 0) row.reason = "group_missing";
            else
            {
                row.head = config.GetRawConfigValueByStr(row.groupName, "head"); row.ready0 = config.GetRawConfigValueByStr(row.groupName, "ready0");
                if (StrLen(row.head) > 128 || StrLen(row.ready0) > 128) { row.head = ""; row.ready0 = ""; row.reason = "header_over_limit"; }
                else
                {
                    row.headValid = TravelerLibraryParseHead(row.head, row.bank, row.revision, row.count) && row.count <= limit;
                    row.ready0Valid = TravelerLibraryParseHead(row.ready0, b, revision, count) && count <= limit;
                    row.ready0Matches = row.headValid && row.ready0 == row.head;
                    if (row.headValid)
                    {
                        ready = row.ready0;
                        if (row.bank == 1) ready = config.GetRawConfigValueByStr(row.groupName, "ready1");
                        row.selectedReadyMatches = ready == row.head;
                    }
                    if (!row.headValid) row.reason = "invalid_head";
                    else if (!row.selectedReadyMatches) row.reason = "incomplete_bank";
                }
            }
            reason = TravelerCheckpointProbeSafety(sessionToken);
            if (reason == "" && !TravelerRegistryProbeIntent(sessionToken, requestToken, world)) reason = "request_changed";
            if (reason == "") rows.PushBack(row);
        }
        if (reason == "") reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "" && ((CInGameConfigWrapper)GetInGameConfigWrapper() != config || GetGuiManager() != gui || GetWorld() != world)) reason = "native_context_changed";
        if (reason == "" && !TravelerRegistryProbeIntent(sessionToken, requestToken, world)) reason = "request_changed";
        for (i = 0; i < rows.Size() && reason == ""; i += 1)
        {
            if (!TravelerRegistryProbeIntent(sessionToken, requestToken, world)) { reason = "request_changed"; break; }
            row = rows[i];
            LogChannel('TheTravelerProbe', "TRAVELER_REGISTRY_STATUS|schema=1|source_token=registry-status-v1|session=" + sessionToken + "|request=" + requestToken + "|group=" + row.groupName + "|reason=" + row.reason + "|group_index=" + row.groupIndex + "|group_count=" + row.groupCount + "|head=" + traveler_registry_probe_escape(row.head) + "|ready0=" + traveler_registry_probe_escape(row.ready0) + "|head_valid=" + row.headValid + "|ready0_valid=" + row.ready0Valid + "|ready0_matches=" + row.ready0Matches + "|selected_ready_matches=" + row.selectedReadyMatches);
        }
    }
    if (reason == "" && !TravelerRegistryProbeIntent(sessionToken, requestToken, world)) reason = "request_changed";
    if (travelerRegistryProbeBusyRequest == requestToken) travelerRegistryProbeBusyRequest = 0;
    if (reason == "") reason = "ok";
    LogChannel('TheTravelerProbe', "TRAVELER_REGISTRY_STATUS_END|schema=1|source_token=registry-status-v1|session=" + sessionToken + "|request=" + requestToken + "|result=" + reason + "|groups=" + rows.Size() + "|read_only=true|disk_durability=unverified");
}
exec function traveler_registry_status(sessionToken : int, requestToken : int)
{
    if (theGame) theGame.TravelerRegistryProbeRead(sessionToken, requestToken);
    else LogChannel('TheTravelerProbe', "TRAVELER_REGISTRY_STATUS_END|schema=1|source_token=registry-status-v1|session=" + sessionToken + "|request=" + requestToken + "|result=no_game|groups=0|read_only=true|disk_durability=unverified");
}

function traveler_storage_codec_roundtrip(text : string) : bool
{
    var encoded, decoded : string;
    encoded = TravelerLibraryStorageEncode(text);
    return encoded != "" && TravelerLibraryStorageDecode(encoded, decoded) && decoded == text;
}
@addMethod(CR4Game)
function TravelerStorageCodecProbeRead(sessionToken : int, requestToken : int) : void
{
    var world : CWorld;
    var gui : CR4GuiManager;
    var sample, legacy, decoded, reason : string;
    var clampVerified, literalRoundtrip, legacyRoundtrip, lexicalBoundary, singleLine : bool;
    var i, cmpTab, cmpSpace, cmpAscii, cmpHan, tabLength, unicodeLength : int;
    var unicodeLiteral, tabEncoded, spaceEncoded, unicodeEncoded, truncatedEncoded : string;
    var unicodeLiteralRoundtrip, strcharUnicodeTruncated, literalTabSingleChar, literalTabEqualsStrChar : bool;
    if (requestToken <= 0 || requestToken <= travelerRegistryProbeLastRequest || travelerRegistryProbeBusyRequest > 0) reason = "invalid_request";
    else
    {
        travelerRegistryProbeLastRequest = requestToken; travelerRegistryProbeBusyRequest = requestToken;
        reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "")
        {
            world = travelerTestLockWorld; gui = GetGuiManager();
            if (!gui) reason = "native_context_missing";
            unicodeLiteral = "漢字";
            sample = "Space CR" + "\r" + "LF" + "\n" + "TAB" + "\t" + "%C00%P" + StrChar(92) + StrChar(34) + ";=[]|" + unicodeLiteral;
            clampVerified = true;
            for (i = 0; i < 32; i += 1) if (StrChar(i) != " ") clampVerified = false;
            cmpTab = StrCmp("\t", " ", 1, false); cmpSpace = StrCmp(" ", " ", 1, false);
            cmpAscii = StrCmp("A", " ", 1, false); cmpHan = StrCmp(unicodeLiteral, " ", 1, false);
            tabLength = StrLen("\t"); unicodeLength = StrLen(unicodeLiteral);
            literalTabSingleChar = tabLength == 1; literalTabEqualsStrChar = "\t" == StrChar(9);
            strcharUnicodeTruncated = StrChar(28450) == StrChar(34) && StrChar(23383) == StrChar(87);
            unicodeLiteralRoundtrip = traveler_storage_codec_roundtrip(unicodeLiteral);
            tabEncoded = traveler_registry_probe_escape(TravelerLibraryStorageEncode("\t"));
            spaceEncoded = traveler_registry_probe_escape(TravelerLibraryStorageEncode(" "));
            unicodeEncoded = traveler_registry_probe_escape(TravelerLibraryStorageEncode(unicodeLiteral));
            truncatedEncoded = traveler_registry_probe_escape(TravelerLibraryStorageEncode(StrChar(28450) + StrChar(23383)));
            lexicalBoundary = cmpTab < 0 && cmpSpace == 0 && cmpAscii > 0 && cmpHan > 0;
            literalRoundtrip = traveler_storage_codec_roundtrip(sample);
            legacy = TravelerLibraryStorageLegacyEncode(sample);
            legacyRoundtrip = TravelerLibraryStorageDecode(legacy, decoded) && decoded == sample;
            decoded = TravelerLibraryStorageEncode(sample);
            singleLine = StrFindFirst(decoded, "\r") < 0 && StrFindFirst(decoded, "\n") < 0 && StrFindFirst(decoded, "\t") < 0;
            if (!clampVerified || !lexicalBoundary || !literalRoundtrip || !legacyRoundtrip || !singleLine || !unicodeLiteralRoundtrip || !literalTabSingleChar) reason = "codec_boundary_unverified";
        }
        if (reason == "") reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "" && (GetGuiManager() != gui || GetWorld() != world)) reason = "native_context_changed";
        if (reason == "" && !TravelerRegistryProbeIntent(sessionToken, requestToken, world)) reason = "request_changed";
    }
    if (travelerRegistryProbeBusyRequest == requestToken) travelerRegistryProbeBusyRequest = 0;
    if (reason == "") reason = "ok";
    LogChannel('TheTravelerProbe', "TRAVELER_STORAGE_CODEC|schema=1|source_token=literal-storage-v2|session=" + sessionToken + "|request=" + requestToken + "|result=" + reason + "|strchar_clamp=" + clampVerified + "|literal_roundtrip=" + literalRoundtrip + "|legacy_roundtrip=" + legacyRoundtrip + "|lexical_boundary=" + lexicalBoundary + "|single_line=" + singleLine + "|cmp_tab=" + cmpTab + "|cmp_space=" + cmpSpace + "|cmp_ascii=" + cmpAscii + "|cmp_han=" + cmpHan + "|literal_tab_length=" + tabLength + "|unicode_literal_length=" + unicodeLength + "|literal_tab_single_char=" + literalTabSingleChar + "|literal_tab_equals_strchar=" + literalTabEqualsStrChar + "|strchar_unicode_truncated=" + strcharUnicodeTruncated + "|unicode_literal_roundtrip=" + unicodeLiteralRoundtrip + "|literal_tab_encoded=" + tabEncoded + "|literal_space_encoded=" + spaceEncoded + "|unicode_literal_encoded=" + unicodeEncoded + "|strchar_unicode_encoded=" + truncatedEncoded + "|read_only=true|disk_durability=unverified");
}
exec function traveler_storage_codec_status(sessionToken : int, requestToken : int)
{
    if (theGame) theGame.TravelerStorageCodecProbeRead(sessionToken, requestToken);
    else LogChannel('TheTravelerProbe', "TRAVELER_STORAGE_CODEC|schema=1|source_token=literal-storage-v2|session=" + sessionToken + "|request=" + requestToken + "|result=no_game|read_only=true|disk_durability=unverified");
}

// Separate protected diagnostic. Never replaces the active literal probe.
@addMethod(CR4Game)
function TravelerStorageControlsProbeRead(sessionToken : int, requestToken : int) : void
{
    var world : CWorld;
    var gui : CR4GuiManager;
    var reason, cr, lf, tab, sample, encoded, decoded : string;
    var constructed, supported, roundtrip, legacyRoundtrip, singleLine, otherControlsRejected, unicodeRoundtrip : bool;
    var i, cmpCR, cmpLF, cmpTab, cmpHan : int;
    var space, spaceEncoded, spaceEscaped, directLiteralSpace, directConstructedSpace : string;
    var literalSpaceLength, constructedSpaceLength, constructedSpaceEncodedLength : int;
    var literalSpaceMatch, directLiteralSpaceReplacement, directConstructedSpaceReplacement, spaceCanonical, spaceEscapeCanonical, spaceRoundtrip : bool;
    if (requestToken <= 0 || requestToken <= travelerRegistryProbeLastRequest || travelerRegistryProbeBusyRequest > 0) reason = "invalid_request";
    else
    {
        travelerRegistryProbeLastRequest = requestToken; travelerRegistryProbeBusyRequest = requestToken;
        reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "")
        {
            world = travelerTestLockWorld; gui = GetGuiManager();
            if (!gui) reason = "native_context_missing";
            cr = StrChar(269); lf = StrChar(266); tab = StrChar(265);
            constructed = StrLen(cr) == 1 && StrLen(lf) == 1 && StrLen(tab) == 1 && cr != " " && lf != " " && tab != " " && cr != lf && cr != tab && lf != tab;
            cmpCR = StrCmp(cr, StrChar(32), 1, false); cmpLF = StrCmp(lf, StrChar(32), 1, false); cmpTab = StrCmp(tab, StrChar(32), 1, false);
            cmpHan = StrCmp("漢字", StrChar(32), 1, false);
            sample = "Space " + cr + lf + tab + "%C13%C10%C09|漢字";
            supported = TravelerLibraryStorageSupported(sample);
            encoded = TravelerLibraryStorageEncode(sample);
            roundtrip = encoded != "" && TravelerLibraryStorageDecode(encoded, decoded) && decoded == sample;
            singleLine = encoded != "" && StrFindFirst(encoded, cr) < 0 && StrFindFirst(encoded, lf) < 0 && StrFindFirst(encoded, tab) < 0;
            legacyRoundtrip = TravelerLibraryStorageDecode(TravelerLibraryStorageLegacyEncode(sample), decoded) && decoded == sample;
            unicodeRoundtrip = traveler_storage_codec_roundtrip("漢字");
            space = StrChar(32); literalSpaceLength = StrLen(" "); constructedSpaceLength = StrLen(space);
            literalSpaceMatch = " " == space;
            directLiteralSpace = StrReplaceAll(space, " ", "%C32"); directConstructedSpace = StrReplaceAll(space, StrChar(32), "%C32");
            directLiteralSpaceReplacement = directLiteralSpace == "%C32"; directConstructedSpaceReplacement = directConstructedSpace == "%C32";
            spaceEncoded = TravelerLibraryStorageEncode(space); constructedSpaceEncodedLength = StrLen(spaceEncoded);
            spaceEscaped = traveler_registry_probe_escape(spaceEncoded);
            spaceCanonical = spaceEncoded == "v2:%C32"; spaceEscapeCanonical = spaceEscaped == "probe1:v2:%PC32";
            spaceRoundtrip = TravelerLibraryStorageDecode(spaceEncoded, decoded) && decoded == space;
            otherControlsRejected = true;
            // NUL construction returns empty. This does not assert native NUL support.
            for (i = 1; i < 32; i += 1)
                if (i != 9 && i != 10 && i != 13 && TravelerLibraryStorageSupported("x" + StrChar(256 + i) + "y")) otherControlsRejected = false;
            if (!constructed || cmpCR >= 0 || cmpLF >= 0 || cmpTab >= 0 || cmpHan <= 0 || !supported || !roundtrip || !singleLine || !legacyRoundtrip || !unicodeRoundtrip || !otherControlsRejected || constructedSpaceLength != 1 || !directConstructedSpaceReplacement || !spaceCanonical || !spaceEscapeCanonical || !spaceRoundtrip) reason = "control_boundary_unverified";
        }
        if (reason == "") reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "" && (GetGuiManager() != gui || GetWorld() != world)) reason = "native_context_changed";
        if (reason == "" && !TravelerRegistryProbeIntent(sessionToken, requestToken, world)) reason = "request_changed";
    }
    if (travelerRegistryProbeBusyRequest == requestToken) travelerRegistryProbeBusyRequest = 0;
    if (reason == "") reason = "ok";
    LogChannel('TheTravelerProbe', "TRAVELER_STORAGE_CONTROLS|schema=1|source_token=native-storage-controls-v1|session=" + sessionToken + "|request=" + requestToken + "|result=" + reason + "|constructed=" + constructed + "|cmp_cr=" + cmpCR + "|cmp_lf=" + cmpLF + "|cmp_tab=" + cmpTab + "|cmp_han=" + cmpHan + "|supported=" + supported + "|roundtrip=" + roundtrip + "|legacy_roundtrip=" + legacyRoundtrip + "|single_line=" + singleLine + "|other_controls_rejected=" + otherControlsRejected + "|unicode_roundtrip=" + unicodeRoundtrip + "|literal_space_length=" + literalSpaceLength + "|constructed_space_length=" + constructedSpaceLength + "|literal_space_match=" + literalSpaceMatch + "|direct_literal_space_replacement=" + directLiteralSpaceReplacement + "|direct_constructed_space_replacement=" + directConstructedSpaceReplacement + "|constructed_space_encoded_length=" + constructedSpaceEncodedLength + "|space_canonical=" + spaceCanonical + "|space_escape_canonical=" + spaceEscapeCanonical + "|space_roundtrip=" + spaceRoundtrip + "|nul_support_verified=false|read_only=true|disk_durability=unverified");
}
exec function traveler_storage_controls_status(sessionToken : int, requestToken : int)
{
    if (theGame) theGame.TravelerStorageControlsProbeRead(sessionToken, requestToken);
    else LogChannel('TheTravelerProbe', "TRAVELER_STORAGE_CONTROLS|schema=1|source_token=native-storage-controls-v1|session=" + sessionToken + "|request=" + requestToken + "|result=no_game|read_only=true|disk_durability=unverified");
}

// Protected read-only diagnostic: no registry/config/Save/Load mutations.
@addMethod(CR4Game)
function TravelerStorageScannerProbeRead(sessionToken : int, requestToken : int) : void
{
    var world : CWorld;
    var gui : CR4GuiManager;
    var reason, space, cr, lf, tab, sample, encoded, decoded : string;
    var nativeTrim, spaceCanonical, spaceRoundtrip, mixedRoundtrip, unicodeRoundtrip, singleLine, unsupportedRejected : bool;
    var count, i : int;
    if (requestToken <= 0 || requestToken <= travelerRegistryProbeLastRequest || travelerRegistryProbeBusyRequest > 0) reason = "invalid_request";
    else
    {
        travelerRegistryProbeLastRequest = requestToken; travelerRegistryProbeBusyRequest = requestToken;
        reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "")
        {
            world = travelerTestLockWorld; gui = GetGuiManager();
            if (!gui) reason = "native_context_missing";
            space = StrChar(32); cr = StrChar(269); lf = StrChar(266); tab = StrChar(265);
            nativeTrim = StrReplaceAll(space, "%", "%P") == "";
            encoded = TravelerLibraryStorageEncode(space); count = StrLen(encoded);
            spaceCanonical = encoded == "v3:%C32";
            spaceRoundtrip = TravelerLibraryStorageDecode(encoded, decoded) && decoded == space;
            sample = space + "%" + space + cr + lf + tab + StrChar(92) + StrChar(34) + ";=[]|漢字" + space;
            encoded = TravelerLibraryStorageEncode(sample);
            mixedRoundtrip = TravelerLibraryStorageDecode(encoded, decoded) && decoded == sample;
            singleLine = encoded != "" && StrFindFirst(encoded, cr) < 0 && StrFindFirst(encoded, lf) < 0 && StrFindFirst(encoded, tab) < 0;
            encoded = TravelerLibraryStorageEncode("漢字");
            unicodeRoundtrip = TravelerLibraryStorageDecode(encoded, decoded) && decoded == "漢字";
            unsupportedRejected = true;
            for (i = 1; i < 32; i += 1)
                if (i != 9 && i != 10 && i != 13 && TravelerLibraryStorageEncode("x" + StrChar(256 + i) + "y") != "") unsupportedRejected = false;
            if (!spaceCanonical || !spaceRoundtrip || !mixedRoundtrip || !singleLine || !unicodeRoundtrip || !unsupportedRejected) reason = "scanner_boundary_unverified";
        }
        if (reason == "") reason = TravelerCheckpointProbeSafety(sessionToken);
        if (reason == "" && (GetGuiManager() != gui || GetWorld() != world)) reason = "native_context_changed";
        if (reason == "" && !TravelerRegistryProbeIntent(sessionToken, requestToken, world)) reason = "request_changed";
    }
    if (travelerRegistryProbeBusyRequest == requestToken) travelerRegistryProbeBusyRequest = 0;
    if (reason == "") reason = "ok";
    LogChannel('TheTravelerProbe', "TRAVELER_STORAGE_SCANNER|schema=1|source_token=native-storage-scanner-v3|session=" + sessionToken + "|request=" + requestToken + "|result=" + reason + "|native_trim=" + nativeTrim + "|space_encoded_length=" + count + "|space_canonical=" + spaceCanonical + "|space_roundtrip=" + spaceRoundtrip + "|mixed_roundtrip=" + mixedRoundtrip + "|unicode_roundtrip=" + unicodeRoundtrip + "|single_line=" + singleLine + "|unsupported_rejected=" + unsupportedRejected + "|read_only=true|disk_durability=unverified");
}
exec function traveler_storage_scanner_status(sessionToken : int, requestToken : int)
{
    if (theGame) theGame.TravelerStorageScannerProbeRead(sessionToken, requestToken);
    else LogChannel('TheTravelerProbe', "TRAVELER_STORAGE_SCANNER|schema=1|source_token=native-storage-scanner-v3|session=" + sessionToken + "|request=" + requestToken + "|result=no_game|read_only=true|disk_durability=unverified");
}

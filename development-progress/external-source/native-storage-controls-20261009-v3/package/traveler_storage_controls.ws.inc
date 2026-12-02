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

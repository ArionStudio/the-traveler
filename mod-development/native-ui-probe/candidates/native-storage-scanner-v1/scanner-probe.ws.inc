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

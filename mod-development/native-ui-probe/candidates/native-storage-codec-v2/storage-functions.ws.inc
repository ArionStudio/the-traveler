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
        if (ch != "\r" && ch != "\n" && ch != "\t" && StrCmp(ch, " ", 1, false) < 0) return false;
    }
    return true;
}
function TravelerLibraryStorageLegacyEncode(text : string) : string
{
    text = StrReplaceAll(text, "%", "%P"); text = StrReplaceAll(text, " ", "%C00");
    text = StrReplaceAll(text, "\\", "%B"); text = StrReplaceAll(text, "\"", "%Q");
    text = StrReplaceAll(text, ";", "%S"); text = StrReplaceAll(text, "=", "%E");
    text = StrReplaceAll(text, "[", "%L"); text = StrReplaceAll(text, "]", "%R");
    return "v1:" + text;
}
function TravelerLibraryStorageEncode(text : string) : string
{
    if (StrLen(text) > 4096 || !TravelerLibraryStorageSupported(text)) return "";
    text = StrReplaceAll(text, "%", "%P");
    text = StrReplaceAll(text, " ", "%C32");
    text = StrReplaceAll(text, "\r", "%C13"); text = StrReplaceAll(text, "\n", "%C10"); text = StrReplaceAll(text, "\t", "%C09");
    text = StrReplaceAll(text, "\\", "%B"); text = StrReplaceAll(text, "\"", "%Q");
    text = StrReplaceAll(text, ";", "%S"); text = StrReplaceAll(text, "=", "%E");
    text = StrReplaceAll(text, "[", "%L"); text = StrReplaceAll(text, "]", "%R");
    return "v2:" + text;
}
function TravelerLibraryStorageDecode(text : string, out decoded : string) : bool
{
    var legacy : bool;
    if (StrLen(text) < 3 || StrLen(text) > 24576) return false;
    legacy = StrMid(text, 0, 3) == "v1:";
    if (!legacy && StrMid(text, 0, 3) != "v2:") return false;
    decoded = StrMid(text, 3);
    if (legacy) decoded = StrReplaceAll(decoded, "%C00", " ");
    else
    {
        decoded = StrReplaceAll(decoded, "%C32", " ");
        decoded = StrReplaceAll(decoded, "%C13", "\r"); decoded = StrReplaceAll(decoded, "%C10", "\n"); decoded = StrReplaceAll(decoded, "%C09", "\t");
    }
    decoded = StrReplaceAll(decoded, "%B", "\\"); decoded = StrReplaceAll(decoded, "%Q", "\"");
    decoded = StrReplaceAll(decoded, "%S", ";"); decoded = StrReplaceAll(decoded, "%E", "=");
    decoded = StrReplaceAll(decoded, "%L", "["); decoded = StrReplaceAll(decoded, "%R", "]");
    decoded = StrReplaceAll(decoded, "%P", "%");
    if (StrLen(decoded) > 4096 || !TravelerLibraryStorageSupported(decoded)) return false;
    if (legacy) return TravelerLibraryStorageLegacyEncode(decoded) == text;
    return TravelerLibraryStorageEncode(decoded) == text;
}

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

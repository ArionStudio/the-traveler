#!/usr/bin/env python3
"""Generate bounded, localized native pages from the authored identity index.

The endpoint publishes design metadata only. Availability, progress, prerequisites
and route coordinates must come from separate fresh native reads.
"""
from pathlib import Path
import argparse, hashlib, json

CHUNK = 32


def literal(value):
    if not isinstance(value, str) or len(value) > 2048 or any(ord(c) < 32 for c in value):
        raise ValueError('Invalid bounded native string')
    return json.dumps(value, ensure_ascii=False)


def generate(index):
    if index['format'] != 'traveler-authored-identity-index-v2' or index['nativeRuntimeVerified'] is not False:
        raise ValueError('Collision-audited authored index required')
    quests = index['records']
    records, ranges = [], []
    for quest in quests:
        native = quest['native']
        records.append(dict(key=quest['key'], questKey=quest['key'], kind='quest', status=quest['status'],
                            native=native, questId='', objectiveId='', binding=False))
    for quest in quests:
        ranges.append((quest['key'], len(records), len(quest['checkpoints'])))
        for objective in quest['checkpoints']:
            binding = objective.get('runtimeBindingAvailable') is True and objective['status'] == 'native_objective'
            records.append(dict(key=objective['id'], questKey=quest['key'], kind='objective', status=objective['status'],
                                native=objective['native'], questId=objective.get('questId', '') if binding else '',
                                objectiveId=objective.get('objectiveId', '') if binding else '', binding=binding))
    if len({r['key'] for r in records}) != len(records):
        raise ValueError('Duplicate authored display identity')
    header = '''// Generated from the collision-audited authored corpus. Read-only static
// metadata; localized native titles do not imply discovery or availability.
// At most 32 rows per request, and 32 entries per generated dispatch method.
struct TravelerAuthoredCatalogueRange
{
    var found : bool;
    var offset, count : int;
}
@addMethod(CR4MapMenu)
function TravelerAuthoredCatalogueMakeRow(ordinal : int, key : string, questKey : string, kind : string, identityStatus : string, titleId : int, nativeFile : string, nativeGuid : string, nativeQuestId : string, nativeObjectiveId : string, runtimeBinding : bool) : CScriptedFlashObject
{
    var row : CScriptedFlashObject;
    var title : string;
    row = GetMenuFlashValueStorage().CreateTempFlashObject();
    if (titleId > 0) title = GetLocStringById(titleId);
    row.SetMemberFlashInt("ordinal", ordinal);
    row.SetMemberFlashString("key", key);
    row.SetMemberFlashString("questKey", questKey);
    row.SetMemberFlashString("kind", kind);
    row.SetMemberFlashString("identityStatus", identityStatus);
    row.SetMemberFlashInt("titleStringId", titleId);
    row.SetMemberFlashString("title", title);
    row.SetMemberFlashBool("titleAvailable", title != "");
    row.SetMemberFlashString("nativeFile", nativeFile);
    row.SetMemberFlashString("nativeGuid", nativeGuid);
    row.SetMemberFlashString("nativeQuestId", nativeQuestId);
    row.SetMemberFlashString("nativeObjectiveId", nativeObjectiveId);
    row.SetMemberFlashBool("runtimeBindingAvailable", runtimeBinding);
    row.SetMemberFlashString("progress", "unknown");
    row.SetMemberFlashString("availability", "unknown");
    row.SetMemberFlashString("dependencyCoverage", "unknown");
    row.SetMemberFlashBool("routeEligible", false);
    return row;
}
'''
    chunks = []
    for start in range(0, len(records), CHUNK):
        number = start // CHUNK
        body = '@addMethod(CR4MapMenu)\nfunction TravelerAuthoredCatalogueRows' + str(number) + '(ordinal : int) : CScriptedFlashObject\n{\n'
        for ordinal, row in enumerate(records[start:start + CHUNK], start):
            native = row['native'] or {}
            title_id = native.get('titleStringId') or 0
            if type(title_id) is not int or not 0 <= title_id <= 2147483647:
                raise ValueError('Native localized title exceeds signed Flash transport')
            args = [str(ordinal)] + [literal(row[k]) for k in ['key', 'questKey', 'kind', 'status']]
            args += [str(title_id)] + [literal(v) for v in [native.get('nativeFile', ''), native.get('guid', ''), row['questId'], row['objectiveId']]]
            args += ['true' if row['binding'] else 'false']
            body += '    if (ordinal == ' + str(ordinal) + ') return TravelerAuthoredCatalogueMakeRow(' + ', '.join(args) + ');\n'
        chunks.append(body + '    return NULL;\n}\n')
    dispatch = '@addMethod(CR4MapMenu)\nfunction TravelerAuthoredCatalogueRowAt(ordinal : int) : CScriptedFlashObject\n{\n'
    dispatch += '    if (ordinal < 0 || ordinal >= ' + str(len(records)) + ') return NULL;\n'
    for number in range(len(chunks)):
        dispatch += '    if (ordinal < ' + str((number + 1) * CHUNK) + ') return TravelerAuthoredCatalogueRows' + str(number) + '(ordinal);\n'
    dispatch += '    return NULL;\n}\n'
    range_chunks = []
    for start in range(0, len(ranges), CHUNK):
        body = '@addMethod(CR4MapMenu)\nfunction TravelerAuthoredCatalogueRange' + str(start // CHUNK) + '(key : string) : TravelerAuthoredCatalogueRange\n{\n    var result : TravelerAuthoredCatalogueRange;\n'
        for key, offset, count in ranges[start:start + CHUNK]:
            body += '    if (key == ' + literal(key) + ') { result.found = true; result.offset = ' + str(offset) + '; result.count = ' + str(count) + '; return result; }\n'
        range_chunks.append(body + '    return result;\n}\n')
    range_dispatch = '@addMethod(CR4MapMenu)\nfunction TravelerAuthoredCatalogueFindRange(key : string) : TravelerAuthoredCatalogueRange\n{\n    var result : TravelerAuthoredCatalogueRange;\n'
    range_dispatch += '    if (key == "") { result.found = true; result.count = ' + str(len(quests)) + '; return result; }\n'
    for number in range(len(range_chunks)):
        range_dispatch += '    result = TravelerAuthoredCatalogueRange' + str(number) + '(key); if (result.found) return result;\n'
    range_dispatch += '    return result;\n}\n'
    endpoint = '''@addMethod(CR4MapMenu)
event OnPlannerRequestAuthoredCatalogue(requestId : int, context : string, questKey : string, offset : int, limit : int) : void
{
    var range : TravelerAuthoredCatalogueRange;
    var envelope, row : CScriptedFlashObject;
    var rows : CScriptedFlashArray;
    var reason : string;
    var i, end : int;
    if (requestId > 0)
    {
        envelope = GetMenuFlashValueStorage().CreateTempFlashObject();
        rows = GetMenuFlashValueStorage().CreateTempFlashArray();
        envelope.SetMemberFlashInt("schemaVersion", 1);
        envelope.SetMemberFlashInt("requestId", requestId);
        envelope.SetMemberFlashString("context", "");
        envelope.SetMemberFlashString("questKey", "");
        envelope.SetMemberFlashString("scope", "authored_design_metadata");
        envelope.SetMemberFlashString("languageSource", "native_localized_title_ids");
        envelope.SetMemberFlashInt("offset", offset);
        envelope.SetMemberFlashInt("limit", limit);
        if (StrLen(context) < 1 || StrLen(context) > 128) reason = "invalid_context";
        else envelope.SetMemberFlashString("context", context);
        if (StrLen(questKey) > 96) reason = "invalid_quest_key";
        else envelope.SetMemberFlashString("questKey", questKey);
        if (reason == "" && (offset < 0 || limit < 1 || limit > 32)) reason = "page_bounds";
        if (reason == "")
        {
            range = TravelerAuthoredCatalogueFindRange(questKey);
            if (!range.found) reason = "unknown_quest_key";
            else if (offset > range.count) reason = "page_bounds";
        }
        if (reason == "")
        {
            end = Min(offset + limit, range.count);
            for (i = offset; i < end; i += 1)
            {
                row = TravelerAuthoredCatalogueRowAt(range.offset + i);
                if (!row) { reason = "authored_row_unavailable"; break; }
                rows.PushBackFlashObject(row);
            }
        }
        if (reason != "") rows = GetMenuFlashValueStorage().CreateTempFlashArray();
        envelope.SetMemberFlashBool("success", reason == "");
        envelope.SetMemberFlashString("reason", reason);
        envelope.SetMemberFlashInt("total", range.count);
        envelope.SetMemberFlashBool("hasMore", reason == "" && end < range.count);
        envelope.SetMemberFlashArray("rows", rows);
        GetMenuFlashValueStorage().SetFlashObject("map.planner.authored.catalogue", envelope);
    }
}
'''
    return header + '\n'.join(chunks) + dispatch + '\n'.join(range_chunks) + range_dispatch + endpoint


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError('Fresh generated output required')
    data = args.index.read_bytes()
    source = generate(json.loads(data))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(source, encoding='utf-8-sig')
    print(json.dumps(dict(indexSHA256=hashlib.sha256(data).hexdigest(), sourceSHA256=hashlib.sha256(args.out.read_bytes()).hexdigest(),
                          rows=sum(1 + len(q['checkpoints']) for q in json.loads(data)['records']), maxPageSize=CHUNK)))

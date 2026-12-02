#!/usr/bin/env python3
"""Join design-time activities to authored native identities, never save state."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse, hashlib, json, re


def guid(value):
    if value is None or value == '':
        return None
    if not isinstance(value, str) or not re.fullmatch(r'(?:[0-9a-fA-F]{32}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{8}){3})', value):
        raise ValueError('Malformed authored GUID')
    return value.replace('-', '').lower()


def index(catalogue, journals):
    if catalogue['format'] != 'witcher-native-catalog-v1' or catalogue['runtimeVerified'] is not False:
        raise ValueError('Design-time catalogue required')
    by_guid, by_node = defaultdict(list), {}
    for node in journals:
        key = (node['file'], node['index'])
        if key in by_node:
            raise ValueError('Duplicate native file/index')
        by_node[key] = node
        identity = guid(node['props'].get('guid'))
        if identity:
            by_guid[identity].append(node)

    def parent_quest(node):
        seen = set()
        for _ in range(64):
            key = (node['file'], node['index'])
            if key in seen:
                return None, 'native_parent_cycle'
            seen.add(key)
            if node['class'] == 'CJournalQuest':
                return node, ''
            parent = by_node.get((node['file'], node['parent']))
            if parent is None:
                return None, 'native_parent_missing'
            expected = guid(node['props'].get('parentGuid'))
            actual = guid(parent['props'].get('guid'))
            if expected is not None and actual is not None and expected != actual:
                return None, 'native_parent_guid_mismatch'
            node = parent
        return None, 'native_parent_bound'

    def native_identity(node):
        tag = node['props'].get('uniqueScriptIdentifier')
        title = node['props'].get('title')
        if not isinstance(tag, str) or not 1 <= len(tag) <= 1024:
            raise ValueError('Invalid full native script identifier')
        if title is not None and (type(title) is not int or not 0 < title <= 0xffffffff):
            raise ValueError('Invalid native localized title ID')
        return dict(nativeClass=node['class'], nativeFile=node['file'], nativeIndex=node['index'],
                    guid=guid(node['props']['guid']), scriptTag=tag, titleStringId=title)

    # Distinct native entries can reuse BOTH opaque tags, even within one file.
    # Check the entire authored corpus, including objectives omitted by the
    # curated catalogue. A GUID-qualified design record is still displayable,
    # but cannot bind to a runtime protocol carrying only these two tags.
    native_pairs = defaultdict(set)
    for node in journals:
        if node['class'] != 'CJournalQuestObjective':
            continue
        parent, reason = parent_quest(node)
        objective_tag = node['props'].get('uniqueScriptIdentifier')
        quest_tag = parent['props'].get('uniqueScriptIdentifier') if parent else None
        if isinstance(objective_tag, str) and objective_tag and isinstance(quest_tag, str) and quest_tag:
            native_pairs[('quest:' + quest_tag, 'journal:' + objective_tag)].add(
                (node['file'], node['index'], guid(node['props'].get('guid'))))

    output, statuses, pairs, quest_keys, checkpoint_ids = [], Counter(), defaultdict(list), set(), set()
    for quest in catalogue['catalog']['quests']:
        key = quest['key']
        if key in quest_keys:
            raise ValueError('Duplicate catalogue quest key')
        quest_keys.add(key)
        matches = by_guid.get(guid(quest.get('guid')), [])
        root = None
        row = dict(key=key, status='native_identity_unavailable', native=None, checkpoints=[])
        if len(matches) == 1 and matches[0]['class'] in ('CJournalQuest', 'CJournalQuestObjective'):
            target = matches[0]
            root, reason = parent_quest(target)
            if root is not None:
                row['status'] = 'native_quest' if target is root else 'native_objective_alias'
                row['native'] = native_identity(target)
                row['parentQuest'] = native_identity(root)
            else:
                row['status'] = reason
        elif len(matches) > 1:
            row['status'] = 'ambiguous_native_quest'
        elif matches:
            row['status'] = 'native_class_mismatch'
        statuses[row['status']] += 1
        for checkpoint in quest['checkpoints']:
            checkpoint_id = checkpoint['id']
            if checkpoint_id in checkpoint_ids:
                raise ValueError('Duplicate catalogue checkpoint ID')
            checkpoint_ids.add(checkpoint_id)
            candidates = by_guid.get(guid(checkpoint.get('guid')), [])
            native_file = quest.get('nativeFile')
            if native_file:
                candidates = [n for n in candidates if n['file'] == native_file]
            resolved = []
            for candidate in candidates:
                if candidate['class'] != 'CJournalQuestObjective':
                    continue
                parent, reason = parent_quest(candidate)
                if parent is None or root is None or guid(parent['props']['guid']) != guid(root['props']['guid']):
                    continue
                resolved.append((candidate, parent))
            detail = dict(id=checkpoint_id, status='native_identity_unavailable', native=None)
            if len(resolved) == 1:
                target, parent = resolved[0]
                detail.update(status='native_objective', native=native_identity(target),
                              questId='quest:' + native_identity(parent)['scriptTag'],
                              objectiveId='journal:' + native_identity(target)['scriptTag'])
                pair = (detail['questId'], detail['objectiveId'])
                if len(native_pairs[pair]) != 1:
                    detail['status'] = 'ambiguous_native_script_pair'
                    detail['runtimeBindingAvailable'] = False
                else:
                    detail['runtimeBindingAvailable'] = True
                    pairs[pair].append((key, checkpoint_id))
            elif len(resolved) > 1:
                detail['status'] = 'ambiguous_native_objective'
            elif candidates:
                detail['status'] = 'native_parent_or_class_mismatch'
            statuses[detail['status']] += 1
            row['checkpoints'].append(detail)
        output.append(row)
    return dict(format='traveler-authored-identity-index-v2', gameVersion=catalogue['gameVersion'],
                sourceCatalogueSHA256=None, sourceJournalSHA256=None, records=output,
                counts=dict(quests=len(quest_keys), checkpoints=len(checkpoint_ids), statuses=dict(statuses),
                            uniqueNativePairs=len(pairs), sharedCataloguePairs=sum(len(v) > 1 for v in pairs.values()),
                            ambiguousNativeScriptPairs=sum(len(v) > 1 for v in native_pairs.values())),
                sharedCataloguePairs=[dict(questId=q, objectiveId=o, references=[dict(questKey=k, checkpointId=c) for k, c in values])
                                      for (q, o), values in pairs.items() if len(values) > 1],
                coordinateDataIncluded=False, saveProgressIncluded=False, availabilityInferred=False,
                prerequisiteSemanticsVerified=False, choiceSemanticsVerified=False, nativeRuntimeVerified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue', type=Path, required=True)
    parser.add_argument('--journals', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError('Fresh index output required')
    catalogue_bytes, journal_bytes = args.catalogue.read_bytes(), args.journals.read_bytes()
    result = index(json.loads(catalogue_bytes), json.loads(journal_bytes))
    result['sourceCatalogueSHA256'] = hashlib.sha256(catalogue_bytes).hexdigest()
    result['sourceJournalSHA256'] = hashlib.sha256(journal_bytes).hexdigest()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result['counts'], indent=2))

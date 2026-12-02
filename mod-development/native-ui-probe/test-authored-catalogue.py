#!/usr/bin/env python3
"""Check authored identity joins against the recovered corpus and bad hierarchies."""
from pathlib import Path
import copy, hashlib, importlib.util, json, unittest

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('authored_index', ROOT / 'index-authored-catalogue.py')
I = importlib.util.module_from_spec(spec)
spec.loader.exec_module(I)
CATALOGUE = json.loads((ROOT.parent / 'native-catalog-v1.json').read_text())
JOURNAL_PATH = Path('/home/user/.local/share/witcher-world-sources/inputs/journals.json')
journal_bytes = JOURNAL_PATH.read_bytes()
if hashlib.sha256(journal_bytes).hexdigest() != 'ba6ab4463dcf4e671659c1c16147308dea665df19ddb1028cd97c36c719a5228':
    raise ValueError('Recovered native corpus differs from the recorded 5.00c source')
JOURNALS = json.loads(journal_bytes)


class AuthoredCatalogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = I.index(CATALOGUE, JOURNALS)
        cls.quests = {r['key']: r for r in cls.result['records']}

    def test_every_curated_identity_retained_without_imported_progress(self):
        self.assertEqual(self.result['counts']['quests'], 452)
        self.assertEqual(self.result['counts']['checkpoints'], 2946)
        self.assertEqual({q['key'] for q in CATALOGUE['catalog']['quests']}, set(self.quests))
        for source in CATALOGUE['catalog']['quests']:
            self.assertEqual([c['id'] for c in source['checkpoints']], [c['id'] for c in self.quests[source['key']]['checkpoints']])
        text = json.dumps(self.result)
        for field in ['saveState', 'JS_Success', 'completed', 'discovered', 'position']:
            self.assertNotIn('"' + field + '"', text)
        self.assertFalse(self.result['availabilityInferred'])

    def test_four_objective_aliases_have_the_actual_native_parent_quest(self):
        for key in ['quest-447', 'quest-451', 'quest-448', 'quest-352']:
            row = self.quests[key]
            self.assertEqual(row['status'], 'native_objective_alias')
            self.assertEqual(row['native']['nativeClass'], 'CJournalQuestObjective')
            self.assertEqual(row['parentQuest']['nativeClass'], 'CJournalQuest')
            self.assertNotEqual(row['native']['guid'], row['parentQuest']['guid'])

    def test_duplicate_guids_resolve_by_file_and_real_parent_not_first_hit(self):
        for key, objective in [('quest-405', '78130c134a5bb579445a62a7a451239c'), ('quest-407', '5489583b4d619093c771749cae1b12e5')]:
            source = next(q for q in CATALOGUE['catalog']['quests'] if q['key'] == key)
            row = next(c for c in self.quests[key]['checkpoints'] if c['id'] == key + ':' + objective)
            self.assertEqual(row['status'], 'native_objective')
            self.assertEqual(row['native']['nativeFile'], source['nativeFile'])
            self.assertEqual(row['questId'], 'quest:' + self.quests[key]['parentQuest']['scriptTag'])

    def test_shared_native_activities_are_explicit_aliases_not_duplicate_game_facts(self):
        self.assertEqual(self.result['counts']['uniqueNativePairs'], 2005)
        self.assertEqual(self.result['counts']['sharedCataloguePairs'], 5)
        self.assertEqual(sum(len(r['references']) - 1 for r in self.result['sharedCataloguePairs']), 5)

    def test_distinct_native_entries_reusing_both_tags_cannot_bind_saved_state(self):
        ambiguous = [c for q in self.result['records'] for c in q['checkpoints']
                     if c['status'] == 'ambiguous_native_script_pair']
        self.assertEqual(len(ambiguous), 12)
        self.assertEqual(self.result['counts']['ambiguousNativeScriptPairs'], 6)
        for row in ambiguous:
            self.assertIsNotNone(row['native'])  # Static native title remains usable.
            self.assertFalse(row['runtimeBindingAvailable'])
            self.assertFalse(any(row['id'] == ref['checkpointId']
                                 for pair in self.result['sharedCataloguePairs'] for ref in pair['references']))

    def test_collision_in_uncurated_native_entry_still_disables_binding(self):
        journals = copy.deepcopy(JOURNALS)
        objective = next(n for n in journals if n['class'] == 'CJournalQuestObjective'
                         and I.guid(n['props'].get('guid')) == self.result['records'][0]['checkpoints'][0]['native']['guid'])
        extra = copy.deepcopy(objective)
        extra['index'] = max(n['index'] for n in journals if n['file'] == extra['file']) + 1
        extra['props']['guid'] = '0123456789abcdef0123456789abcdef'
        journals.append(extra)
        row = I.index(CATALOGUE, journals)['records'][0]['checkpoints'][0]
        self.assertEqual(row['status'], 'ambiguous_native_script_pair')
        self.assertFalse(row['runtimeBindingAvailable'])

    def test_wrong_native_file_and_parent_cannot_bind_a_checkpoint(self):
        candidate = copy.deepcopy(CATALOGUE)
        quest = candidate['catalog']['quests'][0]
        quest['nativeFile'] = 'foreign.journal'
        result = I.index(candidate, JOURNALS)
        self.assertTrue(all(c['native'] is None for c in result['records'][0]['checkpoints']))
        candidate = copy.deepcopy(CATALOGUE)
        candidate['catalog']['quests'][0]['guid'] = candidate['catalog']['quests'][1]['guid']
        result = I.index(candidate, JOURNALS)
        self.assertTrue(all(c['native'] is None for c in result['records'][0]['checkpoints']))

    def test_malformed_duplicate_identity_and_bad_title_fail_before_publication(self):
        for mutate in [lambda c: c['catalog']['quests'].append(copy.deepcopy(c['catalog']['quests'][0])),
                       lambda c: c['catalog']['quests'][0]['checkpoints'].append(copy.deepcopy(c['catalog']['quests'][0]['checkpoints'][0])),
                       lambda c: c['catalog']['quests'][0].update(guid='fake')]:
            candidate = copy.deepcopy(CATALOGUE)
            mutate(candidate)
            with self.assertRaises(ValueError):
                I.index(candidate, JOURNALS)
        native = copy.deepcopy(JOURNALS)
        native.append(copy.deepcopy(native[0]))
        with self.assertRaises(ValueError):
            I.index(CATALOGUE, native)
        for field, value in [('title', True), ('title', -1), ('uniqueScriptIdentifier', 'x' * 1025)]:
            native = copy.deepcopy(JOURNALS)
            first = self.result['records'][0]['native']
            target = next(n for n in native if n['file'] == first['nativeFile'] and n['index'] == first['nativeIndex'])
            target['props'][field] = value
            with self.assertRaises(ValueError):
                I.index(CATALOGUE, native)

    def test_parent_guid_conflict_and_cycle_are_rejected_without_guessing(self):
        alias = self.quests['quest-447']['native']
        native = copy.deepcopy(JOURNALS)
        target = next(n for n in native if n['file'] == alias['nativeFile'] and n['index'] == alias['nativeIndex'])
        target['props']['parentGuid'] = '0' * 32
        result = I.index(CATALOGUE, native)
        self.assertEqual(next(q for q in result['records'] if q['key'] == 'quest-447')['status'], 'native_parent_guid_mismatch')
        target['parent'] = target['index']
        target['props']['parentGuid'] = target['props']['guid']
        result = I.index(CATALOGUE, native)
        self.assertEqual(next(q for q in result['records'] if q['key'] == 'quest-447')['status'], 'native_parent_cycle')


if __name__ == '__main__':
    unittest.main()

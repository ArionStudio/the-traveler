#!/usr/bin/env python3
"""Raw CRC-checked native graph tests, with genuine private source regressions."""
import copy
import hashlib
import importlib.util
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('quest_evidence', HERE / 'quest_graph_evidence.py')
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
G = E._reader


def fixture():
    g = G.Graph()
    g.name('CJournalResource')
    def ptr(value): return struct.pack('<i', value)
    def name(value): return struct.pack('<H', g.name(value))
    g.imports.append(('gameplay\\journal\\quests\\fixture.journal', 'CJournalResource', 4))
    g.chunk('CQuestPhase', 0, g.obj([]))
    g.chunk('CQuestPauseConditionBlock', 1, g.obj([('guid', 'CGUID', bytes(range(16))), ('conditions', 'array:2,0,ptr:IQuestCondition', struct.pack('<Ii', 1, 3))]))
    g.chunk('CQuestFactsDBCondition', 2, g.obj([('factId', 'String', G.string('fixture_choice')), ('value', 'Int32', ptr(1)), ('compareFunc', 'ECompareFunc', name('CF_GreaterEqual'))]))
    g.chunk('CJournalQuestBlock', 1, g.obj([('questEntry', 'ptr:CJournalPath', ptr(5))]))
    g.chunk('CJournalPath', 0, g.obj([('guid', 'CGUID', bytes(range(16))), ('resource', 'soft:CResource', struct.pack('<H', 1))]))
    g.chunk('CQuestGraphSocket', 0, g.obj([('block', 'ptr:CGraphBlock', ptr(2)), ('direction', 'EGraphSocketDirection', name('LSD_Output')), ('name', 'String', G.string('Out'))]))
    g.chunk('CQuestGraphSocket', 0, g.obj([('block', 'ptr:CGraphBlock', ptr(4)), ('name', 'String', G.string('Failure'))]))
    g.chunk('CGraphConnection', 0, g.obj([('source', 'ptr:CGraphSocket', ptr(6)), ('destination', 'ptr:CGraphSocket', ptr(7))]))
    g.chunk('CGraphConnection', 0, g.obj([('source', 'ptr:CGraphSocket', ptr(7)), ('destination', 'ptr:CGraphSocket', ptr(6))]))
    return g


def extract(g):
    raw = g.write()
    return E.extract(raw, E.digest(raw), 'quests/fixture.w2phase')


class Evidence(unittest.TestCase):
    def test_raw_mirrored_connections_have_one_output_directed_candidate(self):
        result = extract(fixture())
        self.assertEqual(len(result['directedEdges']), 1)
        edge = result['directedEdges'][0]
        self.assertEqual((edge['source'], edge['destination']), (2, 4))
        self.assertEqual(edge['serializedAliases'], [8, 9])
        self.assertFalse(edge['inputDirectionExplicit'])
        self.assertEqual(result['structuralFailurePaths'][0]['guard'], 2)

    def test_native_guid_and_resource_import_are_exact(self):
        result = extract(fixture())
        self.assertEqual(result['journalSetters'][0]['targetGuid'], '03020100070605040b0a09080f0e0d0c')
        self.assertEqual(result['journalSetters'][0]['path'][0]['resource'], 'gameplay\\journal\\quests\\fixture.journal')

    def test_query_defaults_and_mandatory_prerequisites_remain_unknown(self):
        result = extract(fixture())
        condition = result['conditionBlocks'][0]['conditions'][0]['properties']
        self.assertNotIn('queryFact', condition)
        self.assertFalse(result['conditionBlocks'][0]['queryDefaultsInferred'])
        self.assertEqual(result['mandatoryPrerequisites'], [])
        self.assertEqual(result['decisionOutcomeRules'], [])
        self.assertFalse(result['structuralFailurePaths'][0]['cutoffTimingVerified'])
        self.assertFalse(result['nativeRuntimeVerified'])

    def test_raw_property_and_resource_crc_mutation_rejected(self):
        raw = bytearray(fixture().write());raw[-4] ^= 1
        with self.assertRaisesRegex(ValueError, 'CRC'):
            E.extract(bytes(raw), E.digest(raw), 'quests/x.w2phase')

    def test_wrong_source_pin_or_unscoped_depot_path_rejected(self):
        raw = fixture().write()
        with self.assertRaisesRegex(ValueError, 'hash'):
            E.extract(raw, '0' * 64, 'quests/x.w2phase')
        for relative in ['../x.w2phase', 'C:/x.w2phase', '/x.w2phase', 'quests//x.w2phase', 'quests/x.sav']:
            with self.assertRaises(ValueError): E.extract(raw, E.digest(raw), relative)

    def test_ambiguous_direction_never_becomes_a_dependency(self):
        g = fixture();g.chunks[6][3] = g.obj([('block', 'ptr:CGraphBlock', struct.pack('<i', 4)), ('direction', 'EGraphSocketDirection', struct.pack('<H', g.name('LSD_Output')))])
        result = extract(g)
        self.assertEqual(result['directedEdges'], [])
        self.assertEqual(len(result['unsupportedConnections']), 2)
        self.assertEqual(result['structuralFailurePaths'], [])

    def test_specialized_cut_control_socket_is_not_an_ordinary_failure_path(self):
        g = fixture();g.chunks[6][0] = 'CQuestCutControlGraphSocket';g.name('CQuestCutControlGraphSocket')
        result = extract(g)
        self.assertEqual(len(result['directedEdges']), 1)
        self.assertFalse(result['directedEdges'][0]['ordinaryFlowCandidate'])
        self.assertEqual(result['structuralFailurePaths'], [])

    def test_choice_line_requires_exact_native_parent_ownership(self):
        g = fixture()
        g.chunk('CStorySceneChoice', 0, g.obj([('choiceLines', 'array:2,0,ptr:CStorySceneChoiceLine', struct.pack('<Ii', 1, 11))]))
        g.chunk('CStorySceneChoiceLine', 10, g.obj([('choiceLine', 'LocalizedString', struct.pack('<I', 99))]))
        result = extract(g)
        self.assertEqual(result['sceneChoices'][0]['options'][0]['properties']['choiceLine'], 99)
        g.chunks[10][2] = 1
        with self.assertRaisesRegex(ValueError, 'ownership'): extract(g)

    def test_pointer_and_cyclic_journal_path_fail_closed(self):
        g = fixture();g.chunks[4][3] = g.obj([('guid', 'CGUID', bytes(16)), ('child', 'ptr:CJournalPath', struct.pack('<i', 5))])
        with self.assertRaisesRegex(ValueError, 'cyclic'): extract(g)
        g = fixture();g.chunks[5][3] = g.obj([('block', 'ptr:CGraphBlock', struct.pack('<i', 200)), ('direction', 'EGraphSocketDirection', struct.pack('<H', g.name('LSD_Output')))])
        with self.assertRaisesRegex(ValueError, 'pointer'): extract(g)

    def test_property_collection_is_bounded_before_shared_field_parser(self):
        g = fixture();g.chunks[2][3] = g.obj([(f'p{i}', 'Int32', struct.pack('<i', i)) for i in range(257)])
        with self.assertRaisesRegex(ValueError, 'property-count'): extract(g)

    def test_array_count_and_string_lengths_must_match_raw_bytes(self):
        with self.assertRaises(ValueError): E.scalar('array:2,0,ptr:IQuestCondition', struct.pack('<Ii', 5000, 1), [''])
        with self.assertRaises(ValueError): E.scalar('String', b'\x83ab', [''])

    def test_duplicate_native_properties_rejected(self):
        g = fixture();g.chunks[2][3] = g.obj([('value', 'Int32', struct.pack('<i', 1)), ('value', 'Int32', struct.pack('<i', 2))])
        with self.assertRaisesRegex(ValueError, 'Duplicate'): extract(g)

    def test_dense_raw_reverse_graph_rejects_before_pending_queue_exceeds_budget(self):
        g = fixture()
        g.chunk('CQuestGraphSocket', 0, g.obj([
            ('block', 'ptr:CGraphBlock', struct.pack('<i', 2)),
            ('direction', 'EGraphSocketDirection', struct.pack('<H', g.name('LSD_Input')))]))
        target_index = len(g.chunks)
        for _ in range(4096):
            g.chunk('CQuestPhase', 0, g.obj([]));block_index = len(g.chunks)
            g.chunk('CQuestGraphSocket', 0, g.obj([
                ('block', 'ptr:CGraphBlock', struct.pack('<i', block_index)),
                ('direction', 'EGraphSocketDirection', struct.pack('<H', g.name('LSD_Output')))]))
            socket_index = len(g.chunks)
            g.chunk('CGraphConnection', 0, g.obj([
                ('source', 'ptr:CGraphSocket', struct.pack('<i', socket_index)),
                ('destination', 'ptr:CGraphSocket', struct.pack('<i', target_index))]))
        original = E.deque
        maximum = [0]
        class MeasuredQueue(original):
            def append(self, item):
                super().append(item)
                maximum[0] = max(maximum[0], len(self))
        E.deque = MeasuredQueue
        try:
            with self.assertRaisesRegex(ValueError, 'structural trace bound'):
                extract(g)
            self.assertLessEqual(maximum[0], 4095)
        finally:
            E.deque = original

    def test_cli_real_output_no_overwrite_and_no_raw_resource_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.w2phase';out = Path(directory) / 'evidence.json'
            source.write_bytes(fixture().write());before = source.read_bytes()
            command = [sys.executable, str(HERE / 'quest_graph_evidence.py'), '--source', str(source), '--relative', 'quests/fixture.w2phase', '--sha256', E.digest(before), '--output', str(out)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(source.read_bytes(), before)
            self.assertFalse(json.loads(out.read_text())['storyStateWritten'])
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)

    def test_actual_native_mq3005_source_facts_failure_paths_and_guid_match_archive(self):
        path = Path('/tmp/witcher-cutoff-graphs/quests/minor_quests/novigrad/mq3005_bad_alley.w2phase')
        if not path.exists(): self.skipTest('Private native resource unavailable')
        r = E.extract(path.read_bytes(), 'fd8a8098928edf5a0a8283a9f2159023306be9ecc708d1bb0af511ba0289d3ee', 'quests/minor_quests/novigrad/mq3005_bad_alley.w2phase')
        self.assertEqual(r['source']['exports'], 984)
        self.assertEqual(len(r['directedEdges']), 162)
        self.assertTrue(any(x['guard'] == 186 and x['targetGuid'] == '6ef66a4f4a74160d9d1b88bf4891a5c4' for x in r['structuralFailurePaths']))
        self.assertTrue(any(x['properties'].get('factID') == 'mq3005_fdb_player_left' for x in r['factMutations']))

    def test_actual_native_scene_choices_have_owned_lines_and_localization_ids(self):
        relative = 'quests/sidequests/no_mans_land/quest_files/sq106_killbill/scenes/sq106_04_lambert_before_vienne.w2scene'
        path = Path('/tmp/witcher-cutoff-graphs') / relative
        if not path.exists(): self.skipTest('Private native resource unavailable')
        r = E.extract(path.read_bytes(), 'd3434a70fb0769075bbe8ad19bd246d47d3f79046b9fb35e9621534f5ed7455e', relative)
        self.assertEqual(len(r['sceneChoices']), 4)
        line = next(x for x in r['sceneChoices'] if x['index'] == 37)['options'][0]
        self.assertEqual(line['properties']['choiceLine'], 1035491)
        self.assertFalse(r['sceneChoices'][0]['actualOptionObserved'])


if __name__ == '__main__': unittest.main()

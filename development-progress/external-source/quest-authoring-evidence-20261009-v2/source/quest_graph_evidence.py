#!/usr/bin/env python3
"""Bounded, read-only authoring evidence from hash-pinned native quest resources.

Reuses the existing CRC-checked CR2W reader. Authored edges/conditions are not
mandatory prerequisites, current-save choices, or timely cutoff coverage.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import re
import struct
from collections import Counter, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('quest_crc_graph', HERE / 'prepare-world-trail-assets.py')
_reader = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_reader)
MAX_BYTES = 16 * 1024 * 1024
MAX_CHUNKS = 32768
MAX_PROPERTIES = 256
MAX_ARRAY = 4096
SUPPORTED = {
    'CGraphConnection', 'CQuestGraphSocket', 'CQuestCutControlGraphSocket', 'CStorySceneGraphSocket', 'CJournalPath',
    'CJournalQuestBlock', 'CJournalQuestObjectiveBlock', 'CJournalEntryBlock',
    'CQuestConditionBlock', 'CQuestPauseConditionBlock', 'CQuestFactsDBCondition',
    'CQuestFactsDBChangingBlock', 'CQuestLogicOperationCondition',
    'CQuestActorCondition', 'CQCDistanceTo', 'CStorySceneChoice', 'CStorySceneChoiceLine',
    'CStorySceneSectionBlock', 'CStorySceneFlowCondition', 'CStorySceneSection',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def scalar(kind, raw, names):
    def exact(size):
        if len(raw) != size:
            raise ValueError('Native scalar byte count mismatch')
    if kind == 'CGUID':
        exact(16)
        return ''.join(raw[k:k+4][::-1].hex() for k in range(0, 16, 4))
    if kind in ('Uint32', 'LocalizedString', 'Int32') or kind.startswith(('ptr:', 'handle:')):
        exact(4)
        return struct.unpack('<I' if kind in ('Uint32', 'LocalizedString') else '<i', raw)[0]
    if kind == 'Bool':
        exact(1)
        if raw[0] not in (0, 1):
            raise ValueError('Invalid native Bool')
        return bool(raw[0])
    if kind == 'Float':
        exact(4)
        value = struct.unpack('<f', raw)[0]
        if not math.isfinite(value):
            raise ValueError('Nonfinite native Float')
        return value
    if kind == 'CName' or kind.startswith('E'):
        if len(raw) != 2:
            return None
        index = struct.unpack('<H', raw)[0]
        if index >= len(names):
            raise ValueError('Native name index out of bounds')
        return names[index]
    if kind == 'String':
        if not raw:
            raise ValueError('Missing native string prefix')
        first = raw[0]
        count, at, shift, more = first & 63, 1, 6, first & 64
        while more:
            if at >= len(raw) or at > 5:
                raise ValueError('Native string prefix bound')
            byte = raw[at]
            count |= (byte & 127) << shift
            at, shift, more = at + 1, shift + 7, byte & 128
        width = 1 if first & 128 else 2
        if count > 4096 or at + count * width != len(raw):
            raise ValueError('Native string length bound')
        return raw[at:].decode('utf-8' if width == 1 else 'utf-16le', errors='strict')
    if kind.startswith('array:') and ',ptr:' in kind:
        if len(raw) < 4:
            raise ValueError('Missing native array count')
        count = struct.unpack_from('<I', raw)[0]
        if count > MAX_ARRAY or len(raw) != 4 + count * 4:
            raise ValueError('Native pointer-array bound')
        return list(struct.unpack_from('<' + 'i' * count, raw, 4))
    if kind == 'soft:CResource':
        exact(2)
        return {'importIndex': struct.unpack('<H', raw)[0]}
    return None


def read_nodes(raw):
    if len(raw) < 160 or len(raw) > MAX_BYTES:
        raise ValueError('Native resource byte bound')
    count = struct.unpack_from('<I', raw, 40 + 12 * 4 + 4)[0]
    if count == 0 or count > MAX_CHUNKS:
        raise ValueError('Native export-count bound')
    try:
        graph = _reader.Graph.read(raw)
        nodes = {}
        for index, chunk in enumerate(graph.chunks, 1):
            cls, _, parent, body, _ = chunk
            if cls not in SUPPORTED:
                continue
            # Bound field collection before the shared reader allocates its list.
            at, fields_seen = 1, 0
            if not body or body[0] != 0:
                raise ValueError('Unsupported native property prefix')
            while at + 2 <= len(body) and struct.unpack_from('<H', body, at)[0] != 0:
                fields_seen += 1
                if fields_seen > MAX_PROPERTIES or at + 8 > len(body):
                    raise ValueError('Native property-count/header bound')
                size = struct.unpack_from('<I', body, at + 4)[0]
                if size < 4 or at + 4 + size > len(body):
                    raise ValueError('Native property byte bound')
                at += 4 + size
            fields, tail = graph.fields(body)
            props, unknown = {}, []
            for name, kind, value in fields:
                if name in props or any(x['name'] == name for x in unknown):
                    raise ValueError('Duplicate native property')
                decoded = scalar(kind, value, graph.names)
                if decoded is None:
                    unknown.append({'name': name, 'type': kind, 'bytes': len(value), 'sha256': digest(value)})
                else:
                    props[name] = decoded
            nodes[index] = {'index': index, 'class': cls, 'parent': parent, 'properties': props,
                            'uninterpretedProperties': unknown, 'uninterpretedTailBytes': len(tail)}
        return graph, nodes
    except (IndexError, struct.error, UnicodeError) as error:
        raise ValueError('Invalid bounded native metadata') from error


def connections(nodes, all_chunks):
    edges, unsupported = {}, []
    for node in nodes.values():
        if node['class'] != 'CGraphConnection':
            continue
        pair = [nodes.get(node['properties'].get(key)) for key in ('source', 'destination')]
        if any(x is None or x['class'] not in ('CQuestGraphSocket', 'CQuestCutControlGraphSocket', 'CStorySceneGraphSocket') for x in pair):
            raise ValueError('Connection does not reference native sockets')
        outputs = [x['properties'].get('direction') == 'LSD_Output' for x in pair]
        if outputs[0] == outputs[1]:
            unsupported.append({'index': node['index'], 'reason': 'ambiguous_socket_direction'})
            continue
        source, target = pair if outputs[0] else pair[::-1]
        a, b = source['properties'].get('block'), target['properties'].get('block')
        if type(a) is not int or type(b) is not int or not (1 <= a <= len(all_chunks) and 1 <= b <= len(all_chunks)):
            raise ValueError('Socket block pointer out of bounds')
        direction = target['properties'].get('direction')
        if direction not in (None, 'LSD_Input'):
            raise ValueError('Unsupported native socket direction')
        key = source['index'], target['index']
        if key not in edges:
            edges[key] = {'source': a, 'destination': b, 'sourceSocket': source['index'], 'destinationSocket': target['index'],
                          'sourceName': source['properties'].get('name'), 'destinationName': target['properties'].get('name'),
                          'sourceSocketClass': source['class'], 'destinationSocketClass': target['class'],
                          'ordinaryFlowCandidate': all(x['class'] != 'CQuestCutControlGraphSocket' for x in pair),
                          'outputDirectionExplicit': True, 'inputDirectionExplicit': direction is not None, 'serializedAliases': []}
        edges[key]['serializedAliases'].append(node['index'])
    return list(edges.values()), unsupported


def journal_target(nodes, graph, pointer):
    chain, seen = [], set()
    while pointer:
        if type(pointer) is not int or pointer in seen or len(chain) >= 32:
            raise ValueError('Invalid/cyclic native journal path')
        node = nodes.get(pointer)
        if node is None or node['class'] != 'CJournalPath':
            raise ValueError('Journal path pointer class mismatch')
        seen.add(pointer)
        props = node['properties']
        guid = props.get('guid')
        if not isinstance(guid, str) or not re.fullmatch('[0-9a-f]{32}', guid):
            raise ValueError('Exact native journal GUID required')
        resource = props.get('resource')
        path = None
        if resource is not None:
            i = resource['importIndex']
            if i <= 0 or i > len(graph.imports) or graph.imports[i-1][1] != 'CJournalResource':
                raise ValueError('Journal resource import mismatch')
            path = graph.imports[i-1][0]
        chain.append({'index': pointer, 'guid': guid, 'resource': path})
        pointer = props.get('child', 0)
    return chain


def extract(raw, expected_sha256, relative):
    if not isinstance(expected_sha256, str) or not re.fullmatch('[0-9a-f]{64}', expected_sha256) or digest(raw) != expected_sha256:
        raise ValueError('Pinned native resource hash required')
    parts = relative.replace('\\', '/').split('/')
    if not relative or relative.startswith(('/', '\\')) or ':' in relative or any(x in ('', '.', '..') for x in parts):
        raise ValueError('Exact relative depot resource required')
    if not relative.endswith(('.w2phase', '.w2quest', '.w2scene')):
        raise ValueError('Native quest/scene resource required')
    graph, nodes = read_nodes(raw)
    edges, unsupported = connections(nodes, graph.chunks)
    setters, facts, choices, guards = [], [], [], []
    incoming = {}
    for edge in edges:
        if edge['ordinaryFlowCandidate']:
            incoming.setdefault(edge['destination'], []).append(edge)
    for node in nodes.values():
        props = node['properties']
        if node['class'] in ('CJournalQuestBlock', 'CJournalQuestObjectiveBlock', 'CJournalEntryBlock'):
            pointer = props.get('questEntry', props.get('journalEntry'))
            chain = journal_target(nodes, graph, pointer) if pointer else []
            setters.append({'index': node['index'], 'class': node['class'], 'path': chain,
                            'targetGuid': chain[-1]['guid'] if chain else None, 'incomingEdges': incoming.get(node['index'], [])})
        elif node['class'] == 'CQuestFactsDBChangingBlock':
            facts.append({'index': node['index'], 'properties': props, 'runtimeChoiceObserved': False})
        elif node['class'] == 'CStorySceneChoice':
            lines = props.get('choiceLines', [])
            options = []
            for pointer in lines:
                line = nodes.get(pointer)
                if line is None or line['class'] != 'CStorySceneChoiceLine' or line['parent'] != node['index']:
                    raise ValueError('Native scene choice-line ownership mismatch')
                options.append({'index': pointer, 'properties': line['properties']})
            choices.append({'index': node['index'], 'elementId': props.get('elementID'), 'options': options,
                            'consequentialDecisionVerified': False, 'actualOptionObserved': False})
        elif node['class'] in ('CQuestConditionBlock', 'CQuestPauseConditionBlock'):
            refs = props.get('conditions', [props['questCondition']] if 'questCondition' in props else [])
            conditions = []
            for ref in refs:
                child = nodes.get(ref)
                conditions.append({'index': ref, 'class': graph.chunks[ref-1][0] if type(ref) is int and 0 < ref <= len(graph.chunks) else None,
                                   'properties': child['properties'] if child else None})
            guards.append({'index': node['index'], 'conditions': conditions, 'queryDefaultsInferred': False})
    traces = []
    # Structural reverse paths only. Phase activation, joins, scripts and default
    # query operators remain unaudited and cannot create AND prerequisites.
    for setter in setters:
        for final in setter['incomingEdges']:
            if final['destinationName'] != 'Failure':
                continue
            queue = deque([(final['source'], [final])]); visited = set(); iterations = 0
            while queue:
                current, path = queue.popleft(); iterations += 1
                if iterations > 4096 or len(traces) >= 512:
                    raise ValueError('Native structural trace bound')
                if current in visited:
                    continue
                visited.add(current)
                if current in nodes and nodes[current]['class'] in ('CQuestConditionBlock', 'CQuestPauseConditionBlock'):
                    traces.append({'guard': current, 'targetGuid': setter['targetGuid'], 'setter': setter['index'], 'edges': path,
                                   'activationVerified': False, 'cutoffTimingVerified': False, 'runtimeOutcomeVerified': False})
                if len(path) < 8:
                    for previous in incoming.get(current, []):
                        if previous['source'] not in visited:
                            if iterations + len(queue) >= 4096:
                                raise ValueError('Native queued structural trace bound')
                            queue.append((previous['source'], [previous] + path))
    return {'schemaVersion': 1, 'kind': 'native_quest_graph_authoring_evidence', 'source': {'relative': relative, 'sha256': expected_sha256, 'bytes': len(raw),
            'version': graph.header[0], 'exports': len(graph.chunks), 'CRCChecked': True, 'sourceMatchesCurrentGameRuntime': False},
            'supportedNodes': list(nodes.values()), 'classCounts': dict(Counter(c[0] for c in graph.chunks)), 'directedEdges': edges,
            'unsupportedConnections': unsupported, 'journalSetters': setters, 'factMutations': facts, 'conditionBlocks': guards,
            'sceneChoices': choices, 'structuralFailurePaths': traces, 'mandatoryPrerequisites': [],
            'mandatoryPrerequisiteCoverage': 'unknown', 'decisionOutcomeRules': [], 'automaticCutoffRules': [],
            'semanticValidationComplete': False, 'nativeRuntimeVerified': False, 'storyStateWritten': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--relative', required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    # Never overwrite an archive or include proprietary raw resources in output.
    if args.output.exists() or args.source.is_symlink() or not args.source.is_file() or args.source.stat().st_size > MAX_BYTES:
        raise ValueError('Regular bounded source and new output required')
    with args.source.open('rb') as source:
        raw = source.read(MAX_BYTES + 1)
    result = extract(raw, args.sha256, args.relative)
    encoded = (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if len(encoded) > 16 * 1024 * 1024:
        raise ValueError('Evidence output byte bound')
    with args.output.open('xb') as out:
        out.write(encoded)
    print(json.dumps({'sourceSHA256': result['source']['sha256'], 'journalSetters': len(result['journalSetters']),
                      'choices': len(result['sceneChoices']), 'structuralFailurePaths': len(result['structuralFailurePaths']), 'semanticProof': False}))


if __name__ == '__main__':
    main()

"""Bounded offline diagnostic contract for an unverified native decision mapping.

An adapter may supply current loaded-state reads. This module ships no game
adapter and never returns a verified actual choice or alters facts/history.
"""
from collections.abc import Callable

FACTS = ('q310_geralt_helped_ciri_talk', 'q310_ciri_faced_lodge', 'q310_lodge_talk_done')
MAX_INT = 2147483647
SCOPE_KEYS = ('owner', 'bindingGeneration', 'loadSerial', 'checkpointRevision', 'world')

def scope_copy(raw):
    if type(raw) is not dict or set(raw) != set(SCOPE_KEYS):
        return None
    value = {key: raw[key] for key in SCOPE_KEYS}
    if any(type(value[key]) is not str or not 1 <= len(value[key]) <= 128 for key in ('owner', 'world')):
        return None
    for key in ('bindingGeneration', 'loadSerial', 'checkpointRevision'):
        if type(value[key]) is not int or not (0 if key == 'checkpointRevision' else 1) <= value[key] <= MAX_INT:
            return None
    return value

def result(reason, status='unresolved', candidate=None, scope=None, samples=None):
    return dict(decisionId='ciri-lodge', status=status, reason=reason,
                candidateOptionId=candidate, actualOptionId=None,
                evidenceKind='static_graph_candidate', nativeDetectionVerified=False,
                routeAvailabilityVerified=False, historyChanged=False,
                scope=scope, samples=samples)

def _probe(read_scope: Callable, query_sum: Callable):
    """At most three scope reads and six fixed-name fact reads, without retries.

    Equality of repeated reads only detects drift visible in those samples. It
    does not prove engine atomicity or detect ABA changes. Zero never establishes
    an option. Both-positive and unsupported values remain unresolved.
    """
    try:
        initial = scope_copy(read_scope())
        if initial is None:
            return result('invalid_scope')
        before = [query_sum(name) for name in FACTS]
        middle = scope_copy(read_scope())
        if middle != initial:
            return result('scope_changed')
        after = [query_sum(name) for name in FACTS]
        final = scope_copy(read_scope())
    except Exception:
        return result('read_failed')
    if final != initial:
        return result('scope_changed')
    if any(type(value) is not int or not 0 <= value <= MAX_INT for value in before + after):
        return result('unsupported_fact_value')
    if before != after:
        return result('facts_changed')
    samples = dict(zip(FACTS, after))
    helped, faced, completed = after
    if helped > 0 and faced > 0:
        return result('contradictory_branch_facts', 'conflict', scope=initial, samples=samples)
    if helped == 0 and faced == 0:
        return result('no_distinguishing_branch_fact', scope=initial, samples=samples)
    return result('static_branch_fact_match', 'candidate', 'together' if helped > 0 else 'alone', initial, samples)

RULE_ID = 'ciri-lodge:scene28:phase5810:v1'
SOURCE_PINS = {
    'phase': '335eec3f8ad9bff0bbc5768fe5ee9ea2859523ed114c35965df413b4bd190a2a',
    'scene': '5be1df6b52fac44306b5a61e144a16d6201b87cd12ad9aa39f7e832a5ae204b7',
    'journal': '06233c82559ecd8a35634b9e3c720cff3162fbe02f64b1738f8dfa6166312d79',
}

def probe(read_scope: Callable, query_sum: Callable):
    """Return one bounded structured diagnostic event with every result."""
    scopes, samples = [], []
    def scope():
        raw = read_scope()
        scopes.append(scope_copy(raw))
        return raw
    def fact(name):
        value = query_sum(name)
        logged = value if type(value) is int and -2147483648 <= value <= MAX_INT else {'unsupportedType': type(value).__name__[:40]}
        samples.append({'fact': name, 'value': logged})
        return value
    value = _probe(scope, fact)
    value['diagnosticLog'] = dict(ruleId=RULE_ID, sourcePins=SOURCE_PINS.copy(),
        scopeSamples=scopes, rawFactSamples=samples, interpretedStatus=value['status'],
        reason=value['reason'], candidateOptionId=value['candidateOptionId'],
        runtimeVerified=False, adapter='offline_fixture_contract', historyChanged=False)
    return value

#!/usr/bin/env python3
"""Execute actual corridor WS through the existing restricted source translator.

Native navigation fixtures enforce the independently specified rotated 8x3 grid,
original heights, radius/flags, directed cardinal edges and 122-query maximum.
Official native compilation and user-operated traversal/display remain separate.
"""
import ast
import hashlib
import heapq
import math
from pathlib import Path
import re

import verify_map_route_bridge as bridge
import verify_local_route_probe as local

ROOT = Path(__file__).resolve().parent
SHORT = ROOT / 'traveler_map_route_library.ws'
CORRIDOR = ROOT / 'traveler_map_route_corridor_library.ws'
SHORT_SHA = 'c0fadb2e3c0f65c5242427f45f1328219804f6d7ccffa32819eb462b85dd9752'
HEADINGS = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def translated(corridor, shared):
    # Restricted syntax translation of every actual owned helper/wrapper/scan.
    # No source branch, query, budget check or logging behavior is copied.
    code = shared[shared.index('function traveler_map_route_budget_ok'):shared.index('function traveler_map_route_solve_local')] + corridor
    code = re.sub(r'//[^\n]*', '', code)
    def expression(text):
        parts = re.split(r"(\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')", text)
        for i in range(0, len(parts), 2):
            part = re.sub(r'(\d+)\.f\b', r'\1.0', parts[i])
            part = re.sub(r'(\d+(?:\.\d+)?)f\b', r'\1', part)
            part = part.replace('||', ' or ').replace('&&', ' and ')
            part = re.sub(r'!(?!=)', 'not ', part)
            part = re.sub(r'\btrue\b', 'True', part)
            parts[i] = re.sub(r'\bfalse\b', 'False', part)
        return ''.join(parts)
    output, indent = [], 0
    for line in code.splitlines():
        line = line.strip()
        if not line:
            continue
        if line == '{':
            indent += 1
            continue
        if line == '}':
            indent -= 1
            assert indent >= 0
            continue
        declaration = re.fullmatch(r'var ([\w, ]+) : ([\w<>]+);', line)
        header = re.fullmatch(r'function (\w+)\((.*)\)(?: : \w+)?', line)
        if declaration:
            names, kind = declaration.groups()
            initial = 'local.WSArray()' if kind.startswith('array<') else {
                'int': '0', 'float': '0.0', 'bool': 'False', 'string': 'local.WSString("")',
                'TravelerMapRouteResult': 'bridge.RouteResult()'}.get(kind, 'None')
            for name in names.split(','):
                output.append('    '*indent + name.strip() + ' = ' + initial)
            continue
        if header:
            name, args = header.groups()
            args = ','.join(re.sub(r'^out\s+', '', item.strip().split(':')[0].strip()) for item in args.split(',') if item.strip())
            converted = 'def ' + name + '(' + args + '):'
        elif line.startswith('if (') and line.endswith(')'):
            converted = 'if ' + expression(line[4:-1]) + ':'
        elif line.startswith('for ('):
            match = re.fullmatch(r'for \((\w+) = 0; \1 < (.+); \1 \+= 1\)', line)
            assert match, 'Unsupported loop: ' + line
            converted = 'for ' + match[1] + ' in range(' + expression(match[2]) + '):'
        elif line == 'zOk = world.NavigationComputeZ(sample, zMin, zMax, nativeZ);':
            converted = 'zOk, nativeZ = world.NavigationComputeZ(sample, zMin, zMax)'
        elif line.endswith(';'):
            converted = expression(line[:-1])
        else:
            raise ValueError('Unsupported source construct: ' + line)
        output.append('    '*indent + converted)
    assert indent == 0
    tree = local.StringConstants().visit(ast.parse('\n'.join(output)))
    ast.fix_missing_locations(tree)
    return compile(tree, '<owned-corridor-source>', 'exec')


class CorridorWorld(local.MockWorld):
    def node(self, point):
        hx, hy = self.heading
        rx, ry = point.X - self.origin.X, point.Y - self.origin.Y
        column = (rx * hx + ry * hy) / 2
        row = (-rx * hy + ry * hx) / 2 + 1
        assert column == int(column) and row == int(row), 'No densified/interpolated samples'
        assert 0 <= column < 8 and 0 <= row < 3, 'Outside fixed 14m corridor'
        return int(row) * 8 + int(column)

    def record(self, stage, start, end=None):
        super().record(stage, start, end)
        assert len(self.calls) <= 122
        z_nodes = [c[1] for c in self.calls if c[0] == 'z']
        assert z_nodes == list(range(len(z_nodes))), 'Declared row/column sampling order changed'
        assert len(z_nodes) <= 24
        assert sum(c[0] == 'circle' for c in self.calls) <= 24
        assert sum(c[0] == 'line' for c in self.calls) <= 74

    def NavigationLineTest(self, start, end, radius, ignore, no_endpoint_z, filters):
        a, b = self.node(start), self.node(end)
        assert abs(a // 8 - b // 8) + abs(a % 8 - b % 8) == 1, 'Directed cardinal neighbors only'
        assert self.circles.get(a, True) and self.circles.get(b, True), 'Blocked endpoint queried'
        for node, point in [(a, start), (b, end)]:
            ok, native_z = self.height(node)
            assert ok and math.isfinite(native_z) and self.origin.Z - 1 <= native_z <= self.origin.Z + 1
            assert point.Z == native_z, 'Invented height in segment'
        assert abs(start.Z - end.Z) <= 0.6
        assert radius == 0.4 and (ignore, no_endpoint_z, filters) == (False, False, False)
        assert (a, b) not in self.results, 'Directed edge queried twice'
        result = self.allowed_edges is None or (a, b) in self.allowed_edges
        self.results[a, b] = result
        self.record('line', a, b)
        return result


def solve(program, heading=(1, 0), **options):
    expire = options.pop('expire_stages', None)
    env, logs, old, game = local.environment(program, **options)
    world = CorridorWorld(old.origin, old.heights, old.circles, old.allowed_edges, old.costs, old.engine_frozen)
    world.heading = heading
    world.game = game
    if game.world is not None:
        game.world = world
    env['RouteResult'] = bridge.RouteResult
    env['local'], env['bridge'] = local, bridge
    env['LogChannel'] = lambda channel, message: logs.append(str(message))
    if expire:
        guard = env['traveler_map_route_budget_ok']
        def expired(started, local_started, calls, capacity, stage, result):
            if str(stage) in expire:
                game.local_now = 1026
            return guard(started, local_started, calls, capacity, stage, result)
        env['traveler_map_route_budget_ok'] = expired
    result = env['traveler_map_route_solve_corridor'](*heading)
    assert len(logs) <= 2 and all(line.startswith('CORRIDOR_NODE|') for line in logs), 'Unbounded/geometry diagnostic'
    world.logs = logs
    assert result.nativeCalls == len(world.calls) <= 122
    if result.status != 'complete':
        assert not result.points, 'Failure published partial geometry'
    return result, world, game


def reference_distance(world):
    """Independent shortest-distance reference using the specification graph."""
    def position(node):
        hx, hy = world.heading
        row, column = divmod(node, 8)
        return (world.origin.X + 2 * (hx * column - hy * (row - 1)),
                world.origin.Y + 2 * (hy * column + hx * (row - 1)), world.height(node)[1])
    def clear(node):
        ok, z = world.height(node)
        return ok and math.isfinite(z) and world.origin.Z - 1 <= z <= world.origin.Z + 1 and world.circles.get(node, True)
    queue, distances = [(0.0, 8)], {8: 0.0}
    while queue:
        distance, a = heapq.heappop(queue)
        if distance != distances[a]:
            continue
        if a == 15:
            return distance
        for b in range(24):
            if abs(a // 8 - b // 8) + abs(a % 8 - b % 8) != 1 or not clear(a) or not clear(b):
                continue
            if abs(position(a)[2] - position(b)[2]) > 0.6 or (world.allowed_edges is not None and (a, b) not in world.allowed_edges):
                continue
            candidate = distance + math.dist(position(a), position(b))
            if candidate < distances.get(b, math.inf):
                distances[b] = candidate
                heapq.heappush(queue, (candidate, b))
    return math.inf


def completed(result, world):
    assert result.status == 'complete'
    nodes = [world.node(point) for point in result.points]
    assert nodes[0] == 8 and nodes[-1] == 15
    assert 2 <= len(nodes) <= 24 and len(nodes) == len(set(nodes))
    assert math.isclose(result.length, reference_distance(world), rel_tol=1e-12)
    for node, point in zip(nodes, result.points):
        assert point.Z == world.height(node)[1]
    for a, b in zip(nodes, nodes[1:]):
        assert world.results[a, b] is True, 'Unqueried/reversed native edge adopted'
    return nodes


def checks(source, shared):
    program = translated(source, shared)
    count = 0
    for heading in HEADINGS:
        result, world, _ = solve(program, heading, engine_frozen=True)
        assert completed(result, world) == list(range(8, 16))
        assert result.length == 14 and len(world.calls) == 122
        assert result.points[-1].X - world.origin.X == heading[0] * 14
        assert result.points[-1].Y - world.origin.Y == heading[1] * 14
        count += 1
        for options in [{'circles': {11: False}}, {'heights': {11: (False, math.nan)}},
                        {'heights': {11: (True, 10.8)}}]:
            result, world, _ = solve(program, heading, **options)
            assert len(completed(result, world)) > 8 and result.length > 14
            count += 1
        forward = set(zip(range(8, 15), range(9, 16)))
        result, world, _ = solve(program, heading, allowed_edges=forward)
        assert completed(result, world) == list(range(8, 16))
        result, _, _ = solve(program, heading, allowed_edges={(b, a) for a, b in forward})
        assert result.status == 'disconnected'
        count += 1
    for heading in [(0, 0), (1, 1), (-1, 1), (2, 0), (-2, 0), (0, 2), (0, -2)]:
        result, world, _ = solve(program, heading)
        assert result.status == 'invalid_target' and not world.calls
        count += 1
    for expected, options in [
        ('no_session', {'game_present': False}), ('no_session', {'player_present': False}),
        ('no_world', {'world_present': False}), ('center_unavailable', {'circles': {8: False}}),
        ('target_unavailable', {'circles': {15: False}}),
        ('target_unavailable', {'heights': {15: (True, math.nan)}}),
        ('target_unavailable', {'heights': {15: (True, 11.1)}}),
        ('invalid_position', {'origin': local.Vector(math.inf, 200, 10)}),
        ('invalid_sample_position', {'origin': local.Vector(999999, 200, 10)}),
        ('disconnected', {'allowed_edges': set()}),
        ('time_budget', {'costs': {('z', 0, None): (0.03, 0)}}),
        ('time_budget', {'costs': {('circle', 0, None): (0, 26)}, 'engine_frozen': True}),
        ('time_budget', {'costs': {('line', 0, 1): (0, 26)}, 'engine_frozen': True}),
        ('invalid_clock', {'engine_reads': {2: math.nan}}),
        ('invalid_clock', {'engine_reads': {2: 9.0}}),
        ('invalid_clock', {'local_reads': {2: 999}}),
        ('invalid_clock', {'local_now': -1})]:
        result, _, _ = solve(program, **options)
        assert result.status == expected, (expected, result.status)
        count += 1
    for stage in ['dijkstra', 'reconstruct', 'before_publish']:
        result, _, _ = solve(program, expire_stages={stage}, engine_frozen=True)
        assert result.status == 'time_budget' and result.stage == stage
        count += 1
    _, _, game = solve(program)
    result, _, _ = solve(program, local_reads={game.local_count: 1026}, engine_frozen=True)
    assert result.status == 'time_budget' and result.stage == 'publish_measurement'
    assert result.localMilliseconds == 26
    result, _, _ = solve(program, local_reads={game.local_count: 1025}, engine_frozen=True)
    assert result.status == 'complete' and result.localMilliseconds == 25
    count += 1
    chain = [8,0,1,9,17,18,10,2,3,11,19,20,12,4,5,13,21,22,14,6,7,15]
    result, world, _ = solve(program, allowed_edges=set(zip(chain, chain[1:])))
    assert completed(result, world) == chain
    count += 1
    assert source.count('result.points = route;') == 1
    assert source.index('result.points = route;') > source.index('"before_publish", result)')
    assert 'exec function' not in source
    count += 1
    return count


def solve_scan(program, per_heading=None, on_guard=None, on_log=None, **options):
    env, logs, old, game = local.environment(program, **options)
    env['local'], env['bridge'] = local, bridge
    env['RouteResult'] = bridge.RouteResult
    attempts, clockpairs = [], []
    actual = env['traveler_map_route_solve_corridor_budgeted']
    def invoke(hx, hy, started, local_started):
        config = (per_heading or {}).get((hx, hy), {})
        world = CorridorWorld(old.origin, config.get('heights', {}), config.get('circles', {}),
                              config.get('allowed_edges'), config.get('costs', {}), options.get('engine_frozen', False))
        world.heading, world.game = (hx, hy), game
        if game.world is not None:
            game.world = world
        attempts.append(world)
        clockpairs.append((started, local_started))
        return actual(hx, hy, started, local_started)
    env['traveler_map_route_solve_corridor_budgeted'] = invoke
    guard = env['traveler_map_route_budget_ok']
    def guarded(started, local_started, calls, capacity, stage, result):
        if on_guard:
            on_guard(str(stage), env, game, attempts)
        return guard(started, local_started, calls, capacity, stage, result)
    env['traveler_map_route_budget_ok'] = guarded
    def log(channel, message):
        assert str(channel) == 'TheTravelerProbe'
        logs.append(str(message))
        if on_log:
            on_log(str(message), env, game, attempts)
    env['LogChannel'] = log
    result = env['traveler_map_route_solve_corridor_scan']()
    total = sum(len(world.calls) for world in attempts)
    assert result.nativeCalls == total <= 488
    assert len(attempts) <= 4
    assert all(len(world.calls) <= 122 for world in attempts)
    assert len(set(clockpairs)) <= 1, 'Heading clocks restarted'
    assert len(logs) <= 12 and all(line.startswith(('CORRIDOR_NODE|', 'CORRIDOR_SCAN|')) for line in logs)
    if result.status != 'complete':
        assert not result.points, 'Scan failure leaked partial geometry'
    return result, attempts, game, logs


def scan_checks(source, shared):
    program, count = translated(source, shared), 0
    # First available heading, deterministic order, original XYZ through a real
    # source solve. Previous failures must not contaminate selected geometry.
    for selected in range(4):
        previous = {heading: {'circles': {15: False}} for heading in HEADINGS[:selected]}
        result, attempts, _, logs = solve_scan(program, previous)
        assert [world.heading for world in attempts] == HEADINGS[:selected+1]
        assert completed(result, attempts[-1]) == list(range(8, 16))
        assert all('candidate_complete=' in line and '|selected=' not in line for line in logs if line.startswith('CORRIDOR_SCAN|'))
        count += 1
    result, attempts, _, _ = solve_scan(program, {heading: {'allowed_edges': set()} for heading in HEADINGS}, engine_frozen=True)
    assert result.status == 'no_corridor_available' and result.nativeCalls == 488
    assert [world.heading for world in attempts] == HEADINGS
    assert result.localMilliseconds == 0 and result.engineSeconds == 0
    count += 1
    result, attempts, _, _ = solve_scan(program, {heading: {'circles': {15: False}} for heading in HEADINGS})
    assert result.status == 'no_corridor_available' and len(attempts) == 4
    count += 1
    for heading in HEADINGS:
        options = {candidate: {'circles': {15: False}} for candidate in HEADINGS[:HEADINGS.index(heading)]}
        options[heading] = {'circles': {11: False}}
        result, attempts, _, _ = solve_scan(program, options)
        assert len(completed(result, attempts[-1])) > 8 and result.length > 14
        count += 1
    for metric in ['local', 'engine']:
        cost = (0, 13) if metric == 'local' else (0.013, 0)
        options = {HEADINGS[0]: {'circles': {15: False}, 'costs': {('z', 0, None): cost}},
                   HEADINGS[1]: {'costs': {('z', 0, None): cost}}}
        result, attempts, _, _ = solve_scan(program, options)
        assert result.status == 'time_budget' and len(attempts) == 2
        assert len(attempts[-1].calls) == 1, 'Shared deadline reset between headings'
        count += 1
    def between(stage, env, game, attempts):
        if stage == 'scan_before_heading' and len(attempts) == 1:
            game.local_now = 1026
    result, attempts, _, _ = solve_scan(program, {HEADINGS[0]: {'circles': {15: False}}}, on_guard=between, engine_frozen=True)
    assert result.status == 'time_budget' and len(attempts) == 1 and result.localMilliseconds == 26
    count += 1
    def backwards(stage, env, game, attempts):
        if stage == 'scan_before_heading' and len(attempts) == 1:
            game.local_now = 999
    result, attempts, _, _ = solve_scan(program, {HEADINGS[0]: {'circles': {15: False}}}, on_guard=backwards)
    assert result.status == 'invalid_clock' and len(attempts) == 1
    count += 1
    for costs in [{('z',0,None):(0,26)}, {('line',0,1):(0.03,0)}]:
        result, attempts, _, _ = solve_scan(program, {HEADINGS[0]: {'costs': costs}})
        assert result.status == 'time_budget' and len(attempts) == 1
        count += 1
    def receipt_expiry(message, env, game, attempts):
        if message.startswith('CORRIDOR_SCAN|'):
            game.local_now = 1026
    result, attempts, _, _ = solve_scan(program, on_log=receipt_expiry, engine_frozen=True)
    assert result.status == 'time_budget' and len(attempts) == 1
    assert result.stage == 'scan_after_heading' and result.localMilliseconds == 26
    count += 1
    for lost in ['theGame', 'thePlayer']:
        def lost_session(message, env, game, attempts, lost=lost):
            if message.startswith('CORRIDOR_SCAN|'):
                env[lost] = None
        result, attempts, _, _ = solve_scan(program, on_log=lost_session)
        assert result.status == 'no_session' and len(attempts) == 1
        count += 1
    for expected, options in [('no_session', {'game_present':False}), ('no_session', {'player_present':False}),
                             ('no_world', {'world_present':False}), ('invalid_clock', {'local_now':-1}),
                             ('invalid_clock', {'engine_reads':{2:math.nan}})]:
        result, attempts, _, _ = solve_scan(program, **options)
        assert result.status == expected and not result.nativeCalls
        count += 1
    # Precise diagnostics are from the actual sample/out-return, never a guessed
    # floor or prior query's out parameter. No debug navigation queries added.
    for node, label in [(8,'center'), (15,'target')]:
        for expected, config in [
            ('compute_z_false', {'heights':{node:(False,12345)}}),
            ('invalid_native_z', {'heights':{node:(True,math.nan)}}),
            ('z_out_of_band', {'heights':{node:(True,11.1)}}),
            ('circle_rejected', {'circles':{node:False}})]:
            result, world, _ = solve(program, **config)
            rows = [local.fields(line) for line in world.logs if '|node='+label+'|' in line]
            assert len(rows) == 1 and rows[0]['reason'] == expected
            assert float(rows[0]['requested_x']) == world.origin.X + (14 if node==15 else 0)
            assert float(rows[0]['requested_y']) == world.origin.Y
            assert float(rows[0]['z_min']) == 9 and float(rows[0]['z_max']) == 11
            if expected == 'compute_z_false':
                assert rows[0]['native_z'] == 'unavailable' and rows[0]['z_return'].lower() == 'false'
            assert rows[0]['circle_tested'].lower() == str(expected=='circle_rejected').lower()
            assert rows[0]['circle_result'] == ('false' if expected=='circle_rejected' else 'unavailable')
            count += 1
    return count


def main():
    source, shared = CORRIDOR.read_text(), SHORT.read_text()
    assert hashlib.sha256(SHORT.read_bytes()).hexdigest() == SHORT_SHA, 'Working short solver changed'
    original = (ROOT / 'traveler_local_route.ws').read_text()
    previous = bridge.solver_checks(shared, original)
    count = checks(source, shared)
    scan_count = scan_checks(source, shared)
    mutations = [
        ('false edge adopted', source.replace('edgeAllowed[edge] = lineOk;', 'edgeAllowed[edge] = true;')),
        ('endpoint height ignored', source.replace('0.4f, false, false, false', '0.4f, false, true, false')),
        ('origin moved', source.replace('distances[8] = 0.f;', 'distances[9] = 0.f;')),
        ('perpendicular sign reversed', source.replace('hx * (row - 1) * 2.f', '-hx * (row - 1) * 2.f')),
        ('final local budget removed', source.replace('localElapsed > 25', 'localElapsed > 10000')),
    ]
    for name, changed in mutations:
        assert changed != source
        try:
            checks(changed, shared)
        except AssertionError:
            pass
        else:
            raise AssertionError('Deliberate regression survived: ' + name)
    scan_mutations = [
        ('deadline restarted each heading', source.replace(
            'attempt = traveler_map_route_solve_corridor_budgeted(hx, hy, started, localStarted);',
            'attempt = traveler_map_route_solve_corridor_budgeted(hx, hy, theGame.GetEngineTimeAsSeconds(), theGame.GetLocalTimeAsMilliseconds());')),
        ('post-receipt budget skipped', source.replace(
            'if (!traveler_map_route_budget_ok(started, localStarted, 0, false, "scan_after_heading", guard))', 'if (false)')),
        ('only three headings scanned', source.replace('direction < 4', 'direction < 3')),
        ('stale failed native height reported', source.replace('nativeZText = "unavailable";', 'nativeZText = "" + nativeZ;')),
    ]
    for name, changed in scan_mutations:
        assert changed != source
        try:
            scan_checks(changed, shared)
        except AssertionError:
            pass
        else:
            raise AssertionError('Deliberate scan regression survived: ' + name)
    print(f'{len(previous)} unchanged short-solver/parity checks passed.')
    print(f'{count} corridor checks and {len(mutations)} deliberate regression controls passed.')
    print(f'{scan_count} shared-deadline scan/diagnostic checks and {len(scan_mutations)} scan regression controls passed.')
    print('traveler_map_route_corridor_library.ws SHA256 ' + hashlib.sha256(CORRIDOR.read_bytes()).hexdigest())
    print('Offline owned-source execution only; native compile, display and traversal are not verified here.')


if __name__ == '__main__':
    main()

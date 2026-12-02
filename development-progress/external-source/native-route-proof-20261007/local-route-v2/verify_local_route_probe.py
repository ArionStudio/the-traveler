#!/usr/bin/env python3
"""Execute the actual owned local-route source with mocked native navigation.

The restricted translator is an offline branch/geometry check, not a native VM.
No game source is reproduced, no native process is started, and no route is drawn.
"""

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re

from verify_authored_path_probe import WSArray, WSString, StringConstants
from verify_ground_surface_probe import Vector, DECLARATIONS as SURFACE_DECLARATIONS


DECLARATIONS = SURFACE_DECLARATIONS + [
    ("engine/game.ws", "GetLocalTimeAsMilliseconds", "import final function GetLocalTimeAsMilliseconds() : int;"),
    ("core/math.ws", "VecDistance", "import function VecDistance(from, to : Vector) : float;"),
]


def declaration_audit(root):
    observations = []
    for relative, symbol, signature in DECLARATIONS:
        path = root / "scripts" / relative
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
        if re.sub(r"\s+", "", signature) not in re.sub(r"\s+", "", text):
            raise ValueError(f"Exact native signature mismatch: {relative}:{symbol}")
        match = re.search(r"\bimport\b[^;{}]*\bfunction\s+" + symbol + r"\s*\(", text)
        if not match:
            raise ValueError(f"Missing native declaration: {relative}:{symbol}")
        observations.append({"file": "scripts/" + relative, "symbol": symbol,
                             "line": text.count("\n", 0, match.start()) + 1,
                             "sha256": hashlib.sha256(raw).hexdigest()})
    return observations


def translate(source):
    """Translate only the constructs used by this explicit owned probe."""
    code = re.sub(r"//[^\n]*", "", source)
    bare = re.sub(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''', "", code, flags=re.X)
    if re.findall(r"exec\s+function\s+(\w+)\s*\(([^)]*)\)", code) != [
            ("traveler_probe_local_route", "dx : int, dy : int")]:
        raise ValueError("Expected one exec with signed int dx/dy arguments")
    if re.findall(r"(?<!exec )function\s+(\w+)", code) != ["traveler_local_route_budget_ok"]:
        raise ValueError("Unexpected helper")
    if re.search(r"\b(event|timer|state|class)\s+\w+|@(?:add|wrap)Method", code):
        raise ValueError("Automatic lifecycle integration is forbidden")
    members = set(re.findall(r"\.\s*(\w+)\s*\(", bare))
    allowed_members = {"GetWorld", "GetDepotPath", "GetWorldPosition", "GetEngineTimeAsSeconds",
                       "GetLocalTimeAsMilliseconds", "NavigationComputeZ", "NavigationCircleTest",
                       "NavigationLineTest", "PushBack", "Size"}
    functions = set(re.findall(r"(?<![.\w])\b(\w+)\s*\(", bare))
    allowed_functions = {"if", "for", "traveler_probe_local_route", "traveler_local_route_budget_ok",
                         "LogChannel", "AbsF", "VecDistance", "Vector"}
    if members - allowed_members or functions - allowed_functions:
        raise ValueError(f"Unreviewed calls: {members - allowed_members}, {functions - allowed_functions}")
    if re.search(r"\b(?:theGame|thePlayer)\s*=", code) or "ground_verified=true" in source:
        raise ValueError("Native state writes and ground claims are forbidden")
    if re.findall(r"\b(\w+)\.([XYZ])\s*[-+*/]?=", code) != [("sample", "Z")]:
        raise ValueError("Only local sample.Z may receive native height")

    def expression(value):
        parts = re.split(r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')''', value)
        for index in range(0, len(parts), 2):
            part = re.sub(r"(\d+)\.f\b", r"\1.0", parts[index])
            part = re.sub(r"(\d+(?:\.\d+)?)f\b", r"\1", part)
            part = part.replace("||", " or ").replace("&&", " and ")
            part = re.sub(r"!(?!=)", "not ", part)
            part = re.sub(r"\btrue\b", "True", part)
            parts[index] = re.sub(r"\bfalse\b", "False", part)
        return "".join(parts)

    output, indent = [], 0
    for line in code.splitlines():
        line = line.strip()
        if not line:
            continue
        if line == "{":
            indent += 1
            continue
        if line == "}":
            indent -= 1
            if indent < 0:
                raise ValueError("Unbalanced blocks")
            continue
        var = re.fullmatch(r"var ([\w, ]+) : ([\w<>]+);", line)
        if var:
            names, kind = var.groups()
            initial = "WSArray()" if kind.startswith("array<") else {
                "int": "0", "float": "0.0", "string": '""', "bool": "False"}.get(kind, "None")
            for name in names.split(","):
                output.append("    " * indent + name.strip() + " = " + initial)
            continue
        if line == "function traveler_local_route_budget_ok(started : float, localStarted : int, calls : int, requireCapacity : bool, stage : string) : bool":
            converted = "def traveler_local_route_budget_ok(started, localStarted, calls, requireCapacity, stage):"
        elif line == "exec function traveler_probe_local_route(dx : int, dy : int)":
            converted = "def traveler_probe_local_route(dx, dy):"
        elif line.startswith("if (") and line.endswith(")"):
            converted = "if " + expression(line[4:-1]) + ":"
        elif line.startswith("for ("):
            match = re.fullmatch(r"for \((\w+) = 0; \1 < (.+); \1 \+= 1\)", line)
            if not match:
                raise ValueError("Unsupported loop: " + line)
            converted = "for " + match[1] + " in range(" + expression(match[2]) + "):"
        elif line == "zOk = world.NavigationComputeZ(sample, zMin, zMax, nativeZ);":
            converted = "zOk, nativeZ = world.NavigationComputeZ(sample, zMin, zMax)"
        elif line in ["return;", "continue;", "break;"]:
            converted = line[:-1]
        elif line.endswith(";"):
            converted = expression(line[:-1])
        else:
            raise ValueError("Unsupported line: " + line)
        output.append("    " * indent + converted)
    if indent:
        raise ValueError("Unbalanced source")
    tree = StringConstants().visit(ast.parse("\n".join(output)))
    ast.fix_missing_locations(tree)
    return compile(tree, "<owned-local-route-control-flow>", "exec")


class MockWorld:
    def __init__(self, origin, heights, circles, allowed_edges, costs, engine_frozen):
        self.origin, self.heights, self.circles = origin, heights, circles
        self.allowed_edges, self.costs, self.engine_frozen = allowed_edges, costs, engine_frozen
        self.calls, self.results, self.game = [], {}, None

    def GetDepotPath(self):
        return WSString("levels/local/local.w2w")

    def node(self, point):
        column = round((point.X - self.origin.X) / 2) + 2
        row = round((point.Y - self.origin.Y) / 2) + 2
        assert 0 <= column < 5 and 0 <= row < 5
        assert point.X == self.origin.X + (column - 2) * 2
        assert point.Y == self.origin.Y + (row - 2) * 2
        return row * 5 + column

    def height(self, node):
        return self.heights.get(node, (True, self.origin.Z + 0.05))

    def record(self, stage, start, end=None):
        self.calls.append((stage, start, end))
        assert len(self.calls) <= 130, "Native-call cap exceeded even with frozen clocks"
        assert sum(c[0] == "z" for c in self.calls) <= 25
        assert sum(c[0] == "circle" for c in self.calls) <= 25
        assert sum(c[0] == "line" for c in self.calls) <= 80
        engine_cost, local_cost = self.costs.get((stage, start, end), (0.0, 0))
        self.game.engine_now += 0.0 if self.engine_frozen else engine_cost
        self.game.local_now += local_cost

    def NavigationComputeZ(self, point, lower, upper):
        index = self.node(point)
        assert lower == self.origin.Z - 1 and upper == self.origin.Z + 1
        assert point.Z == self.origin.Z, "Every sample starts from original player band"
        assert not any(stage == "z" and node == index for stage, node, _ in self.calls)
        self.record("z", index)
        return self.height(index)

    def NavigationCircleTest(self, point, radius, ignore):
        index = self.node(point)
        ok, native_z = self.height(index)
        assert ok and math.isfinite(native_z) and self.origin.Z - 1 <= native_z <= self.origin.Z + 1
        assert point.Z == native_z and radius == 0.4 and ignore is False
        self.record("circle", index)
        return self.circles.get(index, True)

    def NavigationLineTest(self, start, end, radius, ignore, no_endpoint_z, filters):
        a, b = self.node(start), self.node(end)
        assert abs(a // 5 - b // 5) + abs(a % 5 - b % 5) == 1, "Only directed cardinal neighbors"
        assert self.circles.get(a, True) and self.circles.get(b, True), "No blocked endpoints"
        for node, point in [(a, start), (b, end)]:
            ok, height = self.height(node)
            assert ok and math.isfinite(height) and self.origin.Z - 1 <= height <= self.origin.Z + 1
            assert point.Z == height, "No invented/projected height in native links"
        assert abs(start.Z - end.Z) <= 0.6, "Conservative step-height gate"
        assert radius == 0.4 and (ignore, no_endpoint_z, filters) == (False, False, False)
        assert (a, b) not in self.results, "Each directed edge queried once"
        result = self.allowed_edges is None or (a, b) in self.allowed_edges
        self.results[a, b] = result
        self.record("line", a, b)
        return result


class MockGame:
    def __init__(self, world, engine_reads, local_reads, engine_now, local_now):
        self.world, self.engine_reads, self.local_reads = world, engine_reads, local_reads
        self.engine_now, self.local_now = engine_now, local_now
        self.engine_count, self.local_count = 0, 0
        world.game = self

    def GetWorld(self):
        return self.world

    def GetEngineTimeAsSeconds(self):
        self.engine_count += 1
        return self.engine_reads.get(self.engine_count, self.engine_now)

    def GetLocalTimeAsMilliseconds(self):
        self.local_count += 1
        return self.local_reads.get(self.local_count, self.local_now)


class MockPlayer:
    def __init__(self, origin):
        self.origin = origin

    def GetWorldPosition(self):
        # WS Vector assignments have value semantics.
        return Vector(*self.origin.xyz())


def environment(program, origin=None, heights=None, circles=None, allowed_edges=None, costs=None,
                engine_reads=None, local_reads=None, engine_now=10.0, local_now=1000,
                engine_frozen=False, game_present=True, player_present=True, world_present=True,
                local_expire_stages=None):
    origin = origin if origin is not None else Vector(100, 200, 10)
    world = MockWorld(origin, heights or {}, circles or {}, allowed_edges, costs or {}, engine_frozen)
    game = MockGame(world, engine_reads or {}, local_reads or {}, engine_now, local_now)
    if not world_present:
        game.world = None
    logs = []

    def log(channel, text):
        assert channel == "TheTravelerProbe"
        text = str(text)
        assert "local_only=true|read_only=true|ground_verified=false" in text
        logs.append(text)

    env = {"__builtins__": {"range": range}, "WSString": WSString, "WSArray": WSArray,
           "Vector": Vector, "AbsF": abs,
           "VecDistance": lambda a, b: math.dist(a.xyz(), b.xyz()), "LogChannel": log,
           "theGame": game if game_present else None,
           "thePlayer": MockPlayer(origin) if player_present else None}
    exec(program, env)
    if local_expire_stages:
        owned_guard = env["traveler_local_route_budget_ok"]

        def clock_fault(started, local_started, calls, require_capacity, stage):
            if str(stage) in local_expire_stages:
                game.local_now = 1026
            return owned_guard(started, local_started, calls, require_capacity, stage)

        env["traveler_local_route_budget_ok"] = clock_fault
    return env, logs, world, game


def execute(program, dx=2, dy=0, **options):
    env, logs, world, game = environment(program, **options)
    assert type(dx) is int and type(dy) is int, "Mock entry models native signed int arguments"
    env["traveler_probe_local_route"](dx, dy)
    return logs, world, game


def fields(line):
    return dict(part.split("=", 1) for part in line.split("|")[1:] if "=" in part)


def route_result(logs, world, dx=2, dy=0):
    points = [fields(line) for line in logs if line.startswith("LOCAL_ROUTE_POINT|")]
    headers = [fields(line) for line in logs if "|status=validated|" in line]
    assert len(headers) == 1 and logs[-1].startswith("LOCAL_ROUTE|status=complete|")
    header = headers[0]
    assert 2 <= len(points) <= 25 and int(header["point_count"]) == len(points)
    nodes = [int(point["node"]) for point in points]
    assert nodes[0] == 12 and nodes[-1] == (dy + 2) * 5 + dx + 2
    assert len(nodes) == len(set(nodes)), "Reconstructed route must be unique"
    assert [int(p["index"]) for p in points] == list(range(len(points)))
    total = 0.0
    previous = None
    for node, data in zip(nodes, points):
        x, y, z = (float(data[key]) for key in ["x", "y", "z"])
        assert x == world.origin.X + (node % 5 - 2) * 2
        assert y == world.origin.Y + (node // 5 - 2) * 2
        assert world.height(node)[0] and z == world.height(node)[1]
        assert world.circles.get(node, True)
        if previous is not None:
            prior_node, prior_xyz = previous
            assert world.results.get((prior_node, node)) is True, "Published edge requires actual true native result"
            total += math.dist(prior_xyz, (x, y, z))
        previous = node, (x, y, z)
    assert math.isclose(float(header["length"]), total, abs_tol=1e-5)
    assert int(header["native_calls"]) == len(world.calls) <= 130
    assert float(header["engine_seconds"]) <= 0.025 and int(header["local_ms"]) <= 25
    return nodes


def behavior_checks(program, source):
    passed = []

    def unavailable(name, status, **options):
        logs, world, game = execute(program, **options)
        assert any(fields(line).get("status") == status for line in logs), (name, logs)
        assert not any("LOCAL_ROUTE_POINT|" in line or "status=validated" in line or "status=complete" in line for line in logs)
        passed.append(name)
        return logs, world, game

    for name, status, options in [
        ("no game", "no_session", {"game_present": False}),
        ("no player", "no_session", {"player_present": False}),
        ("no world", "no_world", {"world_present": False}),
    ]:
        _, world, _ = unavailable(name, status, **options)
        assert not world.calls
    for dx, dy in [(0, 0), (-3, 0), (3, 0), (0, -3), (0, 3), (-2147483648, 2), (2147483647, -2)]:
        _, world, _ = unavailable("invalid signed target " + str((dx, dy)), "invalid_target", dx=dx, dy=dy)
        assert not world.calls
    for axis in ["X", "Y", "Z"]:
        for value in [math.nan, math.inf, -math.inf, 1000001.0]:
            origin = Vector(100, 200, 10)
            setattr(origin, axis, value)
            _, world, _ = unavailable("invalid origin " + axis + " " + str(value), "invalid_position", origin=origin)
            assert not world.calls
    for origin in [Vector(999999, 200, 10), Vector(-999999, 200, 10), Vector(100, 999999, 10)]:
        _, world, _ = unavailable("grid envelope " + str(origin.xyz()), "invalid_sample_position", origin=origin)
        assert not world.calls

    logs, world, _ = execute(program, engine_frozen=True)
    assert route_result(logs, world) == [12, 13, 14]
    assert len(world.calls) == 130
    assert sum(call[0] == "z" for call in world.calls) == 25
    assert sum(call[0] == "circle" for call in world.calls) == 25
    assert len(world.results) == 80 and all((b, a) in world.results for a, b in world.results)
    passed.append("frozen clocks still cap at25Z25circle80 directed lines; cached native route [12,13,14]")
    for dx, dy in [(-2, 0), (0, -2), (0, 2), (-2, -2), (2, 2)]:
        logs, world, _ = execute(program, dx=dx, dy=dy)
        route_result(logs, world, dx, dy)
        passed.append("signed grid target " + str((dx, dy)))

    unavailable("center blocked", "center_unavailable", circles={12: False})
    unavailable("center Z unavailable", "center_unavailable", heights={12: (False, math.nan)})
    for height in [(False, math.nan), (False, 10.05), (True, math.nan), (True, math.inf), (True, 8.9), (True, 11.1)]:
        unavailable("target height unavailable " + str(height), "target_unavailable", heights={14: height})
    unavailable("target circle blocked", "target_unavailable", circles={14: False})
    unavailable("no directed edges", "disconnected", allowed_edges=set())

    logs, world, _ = execute(program, circles={13: False})
    assert route_result(logs, world) == [12, 7, 8, 9, 14]
    assert not any(stage == "line" and 13 in [a, b] for stage, a, b in world.calls)
    passed.append("blocked direct node takes deterministic cardinal detour; no blocked endpoint queried")
    logs2, world2, _ = execute(program, circles={13: False})
    assert route_result(logs2, world2) == route_result(logs, world)
    passed.append("equal-cost ties repeat deterministically")
    logs, world, _ = execute(program, heights={13: (False, math.nan)})
    assert route_result(logs, world) == [12, 7, 8, 9, 14]
    assert not any(stage != "z" and a == 13 for stage, a, _ in world.calls)
    passed.append("missing intermediate Z is omitted rather than substituted")

    forward = {(12, 13), (13, 14)}
    logs, world, _ = execute(program, allowed_edges=forward)
    assert route_result(logs, world) == [12, 13, 14]
    assert world.results[13, 12] is False and world.results[12, 13] is True
    passed.append("directed asymmetry uses separately queried forward links")
    unavailable("reverse-only links do not imply forward reachability", "disconnected", allowed_edges={(13, 12), (14, 13)})
    unavailable("valid native Z but excessive step remains disconnected", "disconnected", heights={14: (True, 10.8)})
    logs, world, _ = execute(program, heights={13: (True, 11.1), 14: (True, 10.05)})
    assert route_result(logs, world) == [12, 7, 8, 9, 14]
    passed.append("neighbor wrong-floor band never enters graph")

    chain = [12, 13, 8, 7, 6, 11, 16, 17, 18, 19, 14, 9, 4, 3, 2, 1, 0, 5, 10, 15, 20, 21, 22, 23, 24]
    logs, world, _ = execute(program, dx=2, dy=2, allowed_edges=set(zip(chain, chain[1:])))
    assert route_result(logs, world, 2, 2) == chain
    passed.append("maximum25 unique-node reconstruction without smoothing or fallback")

    for stage, a, b in [("z", 0, None), ("circle", 0, None), ("line", 0, 1)]:
        logs, _, _ = unavailable("engine expiry after " + stage, "time_budget", costs={(stage, a, b): (0.03, 0)})
        assert fields(logs[-1])["stage"] == "after_" + stage
        logs, _, _ = unavailable("local expiry with frozen engine after " + stage, "time_budget",
                                  engine_frozen=True, costs={(stage, a, b): (0.0, 26)})
        assert fields(logs[-1])["stage"] == "after_" + stage
    for read, stage, calls in [(2, "before_z", 0), (4, "before_circle", 1), (102, "before_line", 50)]:
        logs, world, _ = unavailable("local budget before " + stage, "time_budget", local_reads={read: 1026}, engine_frozen=True)
        assert fields(logs[-1])["stage"] == stage and len(world.calls) == calls
    for stage in ["dijkstra", "reconstruct", "before_publish"]:
        logs, _, _ = unavailable("local budget during " + stage, "time_budget", local_expire_stages={stage}, engine_frozen=True)
        assert fields(logs[-1])["stage"] == stage
    _, _, baseline_game = execute(program)
    logs, _, _ = unavailable("local budget in final publication measurement", "time_budget",
                             local_reads={baseline_game.local_count: 1026}, engine_frozen=True)
    assert fields(logs[-1])["stage"] == "publish_measurement"
    for value in [math.nan, math.inf, 9.0]:
        _, world, _ = unavailable("invalid engine clock " + str(value), "invalid_clock", engine_reads={2: value})
        assert not world.calls
    for value in [999, -2147483648]:
        _, world, _ = unavailable("local backwards/rollover " + str(value), "invalid_clock", local_reads={2: value})
        assert not world.calls
    unavailable("negative local starting counter", "invalid_clock", local_now=-1)

    env, logs, _, _ = environment(program, engine_frozen=True)
    helper = env["traveler_local_route_budget_ok"]
    assert helper(10.0, 1000, 130, False, WSString("after")) is True
    for calls, capacity in [(-1, False), (130, True), (131, False)]:
        assert helper(10.0, 1000, calls, capacity, WSString("cap")) is False
        assert fields(logs[-1])["status"] == "call_cap"
    passed.append("capacity guard rejects131 calls or new call at130 independent of frozen clocks")

    # Fault injection executes the same source with only predecessor state corrupted.
    for name, altered in [
        ("predecessor outside grid", source.replace("predecessor = parents[current];", "predecessor = 30;")),
        ("predecessor cycle", source.replace("current = predecessor;", "current = target;")),
    ]:
        logs, _, _ = execute(translate(altered))
        assert any(fields(line).get("status") == "invalid_reconstruction" for line in logs)
        assert not any("LOCAL_ROUTE_POINT|" in line or "status=validated" in line for line in logs)
        passed.append("injected " + name + " aborts all geometry")
    return passed


def regression_checks(source):
    detected = []
    for name, changed in [
        ("adopt false native edge", source.replace("edgeAllowed[edge] = lineOk;", "edgeAllowed[edge] = true;")),
        ("ignore endpoint Z", source.replace("0.4f, false, false, false", "0.4f, false, true, false")),
        ("accept missing native height", source.replace("if (!zOk || nativeZ", "if (false || nativeZ")),
        ("remove local clock budget", source.replace("localElapsed > 25", "localElapsed > 10000")),
    ]:
        try:
            behavior_checks(translate(changed), changed)
        except AssertionError:
            detected.append(name)
        else:
            raise AssertionError("Regression not detected: " + name)
    return detected


def audit(root, probe):
    source = probe.read_text(encoding="utf-8")
    native = declaration_audit(root)
    cases = behavior_checks(translate(source), source)
    regressions = regression_checks(source)
    return {"kind": "local-route-source-and-control-flow-audit-v1", "probe": str(probe),
            "probeSHA256": hashlib.sha256(probe.read_bytes()).hexdigest(),
            "nativeDeclarations": native, "sourceControlFlowExecutedWithMocks": True,
            "behaviorChecksPassed": len(cases), "behaviorChecks": cases,
            "deliberateRegressionsDetected": regressions,
            "bounds": {"nodes": 25, "spacingMeters": 2, "originalZBandMeters": 1,
                       "maxAdjacentDeltaZMeters": 0.6, "radiusMeters": 0.4,
                       "nativeCalls": {"ComputeZ": 25, "CircleTest": 25, "directedLineTest": 80, "total": 130},
                       "engineBudgetSeconds": 0.025, "localBudgetMilliseconds": 25,
                       "dijkstraIterations": 25, "maxUniqueRoutePoints": 25},
            "sourceAuditPassed": True, "compileVerified": False, "runtimeVerified": False,
            "groundRouteVerified": False,
            "limitations": [
                "Owned-source mock execution is not REDkit VM execution.",
                "Individual synchronous native calls cannot be preempted by these guards.",
                "Both native clocks and their pause behavior require runtime measurement.",
                "The local grid is not road-network routing, correct-floor proof or actor traversal proof.",
                "Publication begins only after complete caching and a final budget check; logging is not preempted mid-route.",
            ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-source-root", type=Path, required=True)
    parser.add_argument("--probe", type=Path, default=Path(__file__).with_name("traveler_local_route.ws"))
    args = parser.parse_args()
    print(json.dumps(audit(args.native_source_root, args.probe), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

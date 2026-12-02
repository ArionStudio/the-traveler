#!/usr/bin/env python3
"""Audit exact native signatures and run owned surface-probe control flow offline."""

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re

from verify_authored_path_probe import WSArray, WSString, StringConstants


DECLARATIONS = [
    ("engine/game.ws", "GetWorld", "import final function GetWorld() : CWorld;"),
    ("engine/game.ws", "GetEngineTimeAsSeconds", "import final function GetEngineTimeAsSeconds() : Float;"),
    ("engine/world.ws", "GetDepotPath", "import final function GetDepotPath() : string;"),
    ("engine/node.ws", "GetWorldPosition", "import final function GetWorldPosition() : Vector;"),
    ("engine/world.ws", "NavigationComputeZ", "import final function NavigationComputeZ(position : Vector, zMin : float, zMax : float, out z : float) : bool;"),
    ("engine/world.ws", "NavigationCircleTest", "import final function NavigationCircleTest(position : Vector, radius : float, optional ignoreObstacles : bool) : bool;"),
    ("engine/world.ws", "NavigationLineTest", "import final function NavigationLineTest(pos1 : Vector, pos2 : Vector, radius : float, optional ignoreObstacles : bool, optional noEndpointZ : bool, optional filterObstacles : bool) : bool;"),
    ("core/math.ws", "AbsF", "import function AbsF(a : float) : float;"),
    ("core/misc.ws", "LogChannel", "import function LogChannel(channel : name, text : string);"),
]


def declaration_audit(root):
    result = []
    for relative, symbol, signature in DECLARATIONS:
        path = root / "scripts" / relative
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
        if re.sub(r"\s+", "", signature) not in re.sub(r"\s+", "", text):
            raise ValueError(f"Exact native signature mismatch: {relative}:{symbol}")
        match = re.search(r"\bimport\b[^;{}]*\bfunction\s+" + symbol + r"\s*\(", text)
        if not match:
            raise ValueError(f"Missing import declaration: {relative}:{symbol}")
        result.append({"file": "scripts/" + relative, "symbol": symbol,
                       "line": text.count("\n", 0, match.start()) + 1,
                       "sha256": hashlib.sha256(raw).hexdigest()})
    return result


def translate(source):
    """Execute this actual source through a deliberately restricted WS translator."""
    code = re.sub(r"//[^\n]*", "", source)
    strings_removed = re.sub(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''', "", code, flags=re.X)
    if re.findall(r"exec\s+function\s+(\w+)\s*\(\s*\)", code) != ["traveler_probe_ground_surface"]:
        raise ValueError("Exactly one argument-free exec command is required")
    if re.findall(r"(?<!exec )function\s+(\w+)", code) != ["traveler_surface_budget_ok"]:
        raise ValueError("Unexpected helper functions")
    if re.search(r"\b(event|timer|state|class)\s+\w+|@(?:add|wrap)Method", code):
        raise ValueError("Automatic entry points forbidden")
    members = set(re.findall(r"\.\s*(\w+)\s*\(", strings_removed))
    allowed_members = {"GetWorld", "GetDepotPath", "GetWorldPosition", "GetEngineTimeAsSeconds",
                       "NavigationComputeZ", "NavigationCircleTest", "NavigationLineTest", "PushBack"}
    functions = set(re.findall(r"(?<![.\w])\b(\w+)\s*\(", strings_removed))
    allowed_functions = {"if", "for", "traveler_surface_budget_ok", "traveler_probe_ground_surface",
                         "LogChannel", "AbsF", "Vector"}
    if members - allowed_members or functions - allowed_functions:
        raise ValueError(f"Unreviewed calls: {members - allowed_members}, {functions - allowed_functions}")
    if re.search(r"\b(?:theGame|thePlayer)\s*=", code) or "ground_verified=true" in source:
        raise ValueError("Native state write or false routing claim")
    writes = re.findall(r"\b(\w+)\.([XYZ])\s*[-+*/]?=", code)
    if writes != [("sample", "Z")]:
        raise ValueError("Only local sample.Z may receive the native surface result")
    vectors = re.findall(r"offsets.PushBack\(Vector\(([^)]+)\)\);", code)
    expected = ["0.f, 0.f, 0.f", "2.f, 0.f, 0.f", "-2.f, 0.f, 0.f", "0.f, 2.f, 0.f",
                "0.f, -2.f, 0.f", "2.f, 2.f, 0.f", "2.f, -2.f, 0.f", "-2.f, 2.f, 0.f", "-2.f, -2.f, 0.f"]
    if vectors != expected:
        raise ValueError("Expected exactly nine fixed surface offsets")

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
            value = "WSArray()" if kind.startswith("array<") else {
                "int": "0", "float": "0.0", "string": '""', "bool": "False"}.get(kind, "None")
            for name in names.split(","):
                output.append("    " * indent + name.strip() + " = " + value)
            continue
        if line == "function traveler_surface_budget_ok(started : float, index : int, stage : string) : bool":
            converted = "def traveler_surface_budget_ok(started, index, stage):"
        elif line == "exec function traveler_probe_ground_surface()":
            converted = "def traveler_probe_ground_surface():"
        elif line.startswith("if (") and line.endswith(")"):
            converted = "if " + expression(line[4:-1]) + ":"
        elif line.startswith("for ("):
            match = re.fullmatch(r"for \((\w+) = 0; \1 < (.+); \1 \+= 1\)", line)
            if not match:
                raise ValueError("Unsupported loop: " + line)
            converted = "for " + match[1] + " in range(" + expression(match[2]) + "):"
        elif line == "zOk = world.NavigationComputeZ(sample, zMin, zMax, nativeZ);":
            # Native out float is represented by a returned tuple in the mock.
            converted = "zOk, nativeZ = world.NavigationComputeZ(sample, zMin, zMax)"
        elif line in ["return;", "continue;"]:
            converted = line[:-1]
        elif line.endswith(";"):
            converted = expression(line[:-1])
        else:
            raise ValueError("Unsupported source line: " + line)
        output.append("    " * indent + converted)
    if indent:
        raise ValueError("Unbalanced source")
    tree = StringConstants().visit(ast.parse("\n".join(output)))
    ast.fix_missing_locations(tree)
    return compile(tree, "<owned-ground-surface-control-flow>", "exec")


class Vector:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.X, self.Y, self.Z = x, y, z

    def __add__(self, other):
        return Vector(self.X + other.X, self.Y + other.Y, self.Z + other.Z)

    def xyz(self):
        return self.X, self.Y, self.Z


class MockWorld:
    def __init__(self, origin, z_results, circles, lines, costs):
        self.origin = origin
        self.z_results, self.circles, self.lines, self.costs = z_results, circles, lines, costs
        self.calls, self.index, self.game = [], -1, None

    def GetDepotPath(self):
        return WSString("levels/surface/surface.w2w")

    def record(self, stage, point):
        self.calls.append((stage, self.index, point.xyz()))
        self.game.now += self.costs.get((stage, self.index), 0.0)

    def NavigationComputeZ(self, point, lower, upper):
        self.index += 1
        assert self.index < 9, "Nine sample-query cap exceeded"
        assert lower == self.origin.Z - 1 and upper == self.origin.Z + 1
        assert point.Z == self.origin.Z, "Sample must begin in original player Z band"
        self.record("z", point)
        return self.z_results.get(self.index, (True, self.origin.Z + 0.05))

    def NavigationCircleTest(self, point, radius, ignore):
        assert radius == 0.4 and ignore is False
        self.record("circle", point)
        return self.circles.get(self.index, True)

    def NavigationLineTest(self, center, point, radius, ignore, no_endpoint_z, filters):
        assert self.index > 0, "No self-line or unavailable-center links"
        assert radius == 0.4 and (ignore, no_endpoint_z, filters) == (False, False, False)
        assert center.xyz() == (self.origin.X, self.origin.Y, self.z_results.get(0, (True, self.origin.Z + 0.05))[1])
        self.record("line", point)
        return self.lines.get(self.index, True)


class MockGame:
    def __init__(self, world, clock_reads):
        self.world, self.now, self.clock_reads, self.clock_count = world, 10.0, clock_reads, 0
        if world:
            world.game = self

    def GetWorld(self):
        return self.world

    def GetEngineTimeAsSeconds(self):
        self.clock_count += 1
        return self.clock_reads.get(self.clock_count, self.now)


class MockPlayer:
    def __init__(self, origin):
        self.origin = origin

    def GetWorldPosition(self):
        return self.origin


def execute(program, origin=None, z_results=None, circles=None, lines=None, costs=None,
            clock_reads=None, game_present=True, player_present=True, world_present=True):
    origin = origin if origin is not None else Vector(100, 200, 10)
    world = MockWorld(origin, z_results or {}, circles or {}, lines or {}, costs or {})
    game = MockGame(world if world_present else None, clock_reads or {})
    logs = []

    def log(channel, text):
        assert channel == "TheTravelerProbe"
        logs.append(str(text))

    env = {"__builtins__": {"range": range}, "WSString": WSString, "WSArray": WSArray,
           "Vector": Vector, "AbsF": abs, "LogChannel": log,
           "theGame": game if game_present else None,
           "thePlayer": MockPlayer(origin) if player_present else None}
    exec(program, env)
    env["traveler_probe_ground_surface"]()
    assert not any("ground_verified=true" in line for line in logs)
    return logs, world.calls


def checks(program):
    passed = []
    for name, status, options in [
        ("no game", "no_session", {"game_present": False}),
        ("no player", "no_session", {"player_present": False}),
        ("no world", "no_world", {"world_present": False}),
    ]:
        logs, calls = execute(program, **options)
        assert logs == [f"SURFACE|status={status}|ground_verified=false"] and not calls
        passed.append(name)
    for axis in ["X", "Y", "Z"]:
        for value in [math.nan, math.inf, -math.inf, 1000001.0]:
            point = Vector(100, 200, 10)
            setattr(point, axis, value)
            logs, calls = execute(program, origin=point)
            assert logs == ["SURFACE|status=invalid_position|ground_verified=false"] and not calls
            passed.append("invalid origin " + axis + " " + str(value))

    logs, calls = execute(program)
    assert len(calls) == 26 and [c[0] for c in calls].count("z") == 9
    nodes = [line for line in logs if line.startswith("SURFACE_NODE")]
    assert len(nodes) == 9 and "status=center_clear" in nodes[0]
    assert all("status=sample_clear" in line for line in nodes[1:])
    assert logs[-1] == "SURFACE|status=complete|sample_count=9|ground_verified=false"
    expected_xy = [(100, 200), (102, 200), (98, 200), (100, 202), (100, 198),
                   (102, 202), (102, 198), (98, 202), (98, 198)]
    assert [(point[0], point[1]) for stage, _, point in calls if stage == "z"] == expected_xy
    assert all(point[2] == 10.05 for stage, _, point in calls if stage in ["circle", "line"])
    passed.append("nine fixed samples and 26 bounded native calls with original band and native Z")

    for value, status in [((False, math.nan), "z_unavailable"), ((True, math.nan), "invalid_native_z"),
                          ((True, math.inf), "invalid_native_z"), ((True, 8.9), "invalid_native_z"),
                          ((True, 11.1), "invalid_native_z")]:
        logs, calls = execute(program, z_results={0: value})
        assert len(calls) == 1 and f"status={status}" in logs[-1]
        assert "|z=" not in logs[-1] and "circle_tested=false|line_tested=false" in logs[-1]
        passed.append("center stops: " + status + " " + str(value))
    logs, calls = execute(program, circles={0: False})
    assert [c[0] for c in calls] == ["z", "circle"] and "status=circle_blocked" in logs[-1]
    passed.append("blocked center circle stops before any line")

    logs, calls = execute(program, z_results={1: (False, math.nan), 2: (True, 11.1)}, circles={3: False}, lines={4: False})
    statuses = [line for line in logs if line.startswith("SURFACE_NODE")]
    assert "status=z_unavailable" in statuses[1] and "status=invalid_native_z" in statuses[2]
    assert "status=circle_blocked" in statuses[3] and "status=line_blocked" in statuses[4]
    assert [s for s, i, _ in calls if i == 1] == ["z"]
    assert [s for s, i, _ in calls if i == 2] == ["z"]
    assert [s for s, i, _ in calls if i == 3] == ["z", "circle"]
    assert "status=complete" in logs[-1] and "status=sample_clear" in statuses[8]
    passed.append("unavailable or invalid non-center nodes never fabricate circle/line; later samples continue")

    # Upper/lower floors and a bridge deck must remain in the ORIGINAL band.
    logs, calls = execute(program, origin=Vector(100, 200, 30),
                          z_results={0: (True, 30.05), 1: (True, 10), 2: (False, 29.5)}, lines={3: False})
    assert not any(i in [1, 2] and stage == "line" for stage, i, _ in calls)
    assert "status=invalid_native_z" in logs[2] and "status=z_unavailable" in logs[3]
    assert "status=line_blocked" in logs[4]
    passed.append("bridge/lower floor is not projected into valid center links")
    for height in [9.0, 11.0]:
        logs, calls = execute(program, z_results={0: (True, height)})
        assert len(calls) == 26 and "status=complete" in logs[-1]
        passed.append("inclusive original Z boundary " + str(height))

    for stage in ["z", "circle", "line"]:
        index = 1 if stage == "line" else 0
        logs, calls = execute(program, costs={(stage, index): 0.03})
        assert calls[-1][:2] == (stage, index)
        assert f"stage=after_{stage}" in logs[-2] and f"status=budget_after_{stage}" in logs[-1]
        assert not any("status=complete" in line for line in logs)
        passed.append("time budget stops after native " + stage)
    for count, stage, expected_calls in [(2, "before_z", 0), (4, "before_circle", 1), (10, "before_line", 4)]:
        logs, calls = execute(program, clock_reads={count: 10.03})
        assert len(calls) == expected_calls and f"stage={stage}" in logs[-1]
        passed.append("time budget prevents native " + stage)
    for clock in [math.nan, math.inf, 9.0]:
        logs, calls = execute(program, clock_reads={2: clock})
        assert not calls and "status=time_budget" in logs[-1]
        passed.append("invalid/backwards engine clock " + str(clock))
    return passed


def audit(root, probe):
    source = probe.read_text(encoding="utf-8")
    declarations = declaration_audit(root)
    program = translate(source)
    cases = checks(program)
    return {"kind": "ground-surface-source-and-control-flow-audit-v1", "probe": str(probe),
            "probeSHA256": hashlib.sha256(probe.read_bytes()).hexdigest(),
            "nativeDeclarations": declarations, "sourceControlFlowExecutedWithMocks": True,
            "behaviorChecksPassed": len(cases), "behaviorChecks": cases,
            "sampleCap": 9, "nativeCallCaps": {"ComputeZ": 9, "CircleTest": 9, "LineTest": 8, "total": 26},
            "elapsedBudgetSeconds": 0.025, "sourceAuditPassed": True,
            "compileVerified": False, "runtimeVerified": False, "groundRouteVerified": False,
            "limitations": ["Mock source execution is not REDkit VM execution.",
                            "The elapsed-time guard cannot preempt an individual synchronous native call.",
                            "Engine-time progression while paused must be checked in native runtime.",
                            "Valid local Z/circle/segment diagnostics do not prove complete routes or floor identity."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-source-root", type=Path, required=True)
    parser.add_argument("--probe", type=Path, default=Path(__file__).with_name("traveler_ground_surface.ws"))
    args = parser.parse_args()
    print(json.dumps(audit(args.native_source_root, args.probe), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

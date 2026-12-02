#!/usr/bin/env python3
"""Check native signatures and execute the owned WS control flow with mock handles.

The small source translator supports only this probe's explicit syntax. Tests run
the translated probe itself; they do not replace it with a handwritten model.
This is neither REDkit compilation nor native runtime verification.
"""

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re


DECLARATIONS = [
    ("engine/game.ws", "GetWorld", "import final function GetWorld() : CWorld;"),
    ("engine/game.ws", "GetEntitiesByTag", "import final function GetEntitiesByTag(tag : name, out entities : array<CEntity>);"),
    ("engine/world.ws", "GetDepotPath", "import final function GetDepotPath() : string;"),
    ("engine/node.ws", "GetWorldPosition", "import final function GetWorldPosition() : Vector;"),
    ("engine/entity.ws", "GetComponentByClassName", "import function GetComponentByClassName(className : name) : CComponent;"),
    ("engine/pathComponent.ws", "GetPointsCount", "import final function GetPointsCount() : int;"),
    ("engine/pathComponent.ws", "GetWorldPoint", "import final function GetWorldPoint(index : int) : Vector;"),
    ("core/string.ws", "NameToString", "import function NameToString(n : name) : string;"),
    ("core/string.ws", "StrLen", "import function StrLen(str : string) : int;"),
    ("core/string.ws", "StrMid", "import function StrMid(str : string, first : int, optional length : int) : string;"),
    ("core/string.ws", "StrFindFirst", "import function StrFindFirst(str, match : string) : int;"),
    ("core/math.ws", "AbsF", "import function AbsF(a : float) : float;"),
    ("core/math.ws", "VecDistance", "import function VecDistance(from, to : Vector) : float;"),
    ("core/misc.ws", "LogChannel", "import function LogChannel(channel : name, text : string);"),
]
MEMBERS = {"GetWorld", "GetDepotPath", "GetWorldPosition", "GetEntitiesByTag",
           "GetComponentByClassName", "GetPointsCount", "GetWorldPoint", "Size", "PushBack"}
GLOBALS = {"NameToString", "StrLen", "StrMid", "StrFindFirst", "AbsF", "VecDistance", "LogChannel"}


def signature_audit(native_root):
    observations = []
    for relative, symbol, signature in DECLARATIONS:
        path = native_root / "scripts" / relative
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
        compact = lambda s: re.sub(r"\s+", "", s)
        if compact(signature) not in compact(text):
            raise ValueError(f"Exact native signature mismatch: {relative}:{symbol}")
        match = re.search(r"\bimport\b[^;{}]*\bfunction\s+" + symbol + r"\s*\(", text)
        if not match:
            raise ValueError(f"Missing declaration: {relative}:{symbol}")
        observations.append({"file": "scripts/" + relative, "symbol": symbol,
                             "line": text.count("\n", 0, match.start()) + 1,
                             "sha256": hashlib.sha256(raw).hexdigest()})
    return observations


class WSString(str):
    def __add__(self, other):
        return WSString(str(self) + (str(other).lower() if isinstance(other, bool) else str(other)))


class WSArray(list):
    def Size(self):
        return len(self)

    def PushBack(self, value):
        self.append(value)


class StringConstants(ast.NodeTransformer):
    def visit_Constant(self, node):
        if isinstance(node.value, str):
            return ast.copy_location(ast.Call(func=ast.Name(id="WSString", ctx=ast.Load()),
                                             args=[node], keywords=[]), node)
        return node


def translate(source):
    """Translate this restricted owned source, rejecting unsupported statements."""
    code = re.sub(r"//[^\n]*", "", source)
    if re.findall(r"exec\s+function\s+(\w+)", code) != ["traveler_probe_authored_path"]:
        raise ValueError("Expected one explicit authored-path entry point")
    if re.search(r"\b(event|timer|state|class)\s+\w+|@(?:add|wrap)Method", code):
        raise ValueError("Automatic/integrated entry points are forbidden")
    members = set(re.findall(r"\.\s*(\w+)\s*\(", code))
    globals_used = set(re.findall(r"(?<![.\w])\b(\w+)\s*\(", code)) - {
        "if", "for", "traveler_probe_authored_path"}
    if members - MEMBERS or globals_used - GLOBALS:
        raise ValueError(f"Unreviewed calls: {members - MEMBERS}, {globals_used - GLOBALS}")
    if "ground_verified=true" in code or re.search(r"\bVector\s*\(", code):
        raise ValueError("Ground claims and synthesized points are forbidden")
    if re.search(r"\b(?:theGame|thePlayer)\s*=|\.\s*[XYZ]\s*[-+*/]?=", code):
        raise ValueError("Native state/point writes are forbidden")
    if re.findall(r"\b(\w+)\.PushBack\((\w+)\)", code) != [
            ("points", "point"), ("paths", "path"), ("counts", "count")]:
        raise ValueError("Only unchanged native points and local handles/counts may be cached")

    def expression(value):
        # Preserve native log strings verbatim while translating operators.
        parts = re.split(r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')''', value)
        for index in range(0, len(parts), 2):
            part = re.sub(r"(\d+)\.f\b", r"\1.0", parts[index])
            part = re.sub(r"(\d+(?:\.\d+)?)f\b", r"\1", part)
            part = part.replace("||", " or ").replace("&&", " and ")
            part = re.sub(r"!(?!=)", "not ", part)
            part = re.sub(r"\btrue\b", "True", part)
            parts[index] = re.sub(r"\bfalse\b", "False", part)
        value = "".join(parts)
        value = re.sub(r"\(CPathComponent\)(.*)", r"native_cast_path(\1)", value)
        return value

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
                raise ValueError("Unbalanced block")
            continue
        declaration = re.fullmatch(r"var ([\w, ]+) : ([\w<>]+);", line)
        if declaration:
            names, kind = declaration.groups()
            initial = "WSArray()" if kind.startswith("array<") else {
                "int": "0", "float": "0.0", "string": '""'}.get(kind, "None")
            for name in names.split(","):
                output.append("    " * indent + name.strip() + " = " + initial)
            continue
        if line == "exec function traveler_probe_authored_path(tag : name, targetWorld : string)":
            converted = "def traveler_probe_authored_path(tag, targetWorld):"
        elif line.startswith("if (") and line.endswith(")"):
            converted = "if " + expression(line[4:-1]) + ":"
        elif line.startswith("for ("):
            match = re.fullmatch(r"for \((\w+) = 0; \1 < (.+); \1 \+= 1\)", line)
            if not match:
                raise ValueError("Unsupported for loop: " + line)
            converted = "for " + match[1] + " in range(" + expression(match[2]) + "):"
        elif line == "return;":
            converted = "return"
        elif line.endswith(";"):
            converted = expression(line[:-1])
        else:
            raise ValueError("Unsupported source line: " + line)
        output.append("    " * indent + converted)
    if indent:
        raise ValueError("Unbalanced source")
    tree = StringConstants().visit(ast.parse("\n".join(output)))
    ast.fix_missing_locations(tree)
    return compile(tree, "<owned-authored-probe-control-flow>", "exec")


class Vector:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.X, self.Y, self.Z = x, y, z


class MockPath:
    def __init__(self, points=None, count=None):
        self.points = points if points is not None else [Vector(), Vector(2, 1, 0)]
        self.count = len(self.points) if count is None else count
        self.count_reads, self.point_reads = 0, []

    def GetPointsCount(self):
        self.count_reads += 1
        return self.count

    def GetWorldPoint(self, index):
        self.point_reads.append(index)
        return self.points[index]


class MockEntity:
    def __init__(self, path):
        self.path, self.component_reads = path, 0

    def GetComponentByClassName(self, name):
        assert name == "CPathComponent"
        self.component_reads += 1
        return self.path


class MockWorld:
    def GetDepotPath(self):
        return WSString("levels/test/test.w2w")


class MockGame:
    def __init__(self, entities, world):
        self.entities, self.world, self.tag_queries = entities, world, 0

    def GetWorld(self):
        return self.world

    def GetEntitiesByTag(self, tag, output):
        assert tag == "verified_path"
        self.tag_queries += 1
        output.extend(self.entities)


class MockPlayer:
    def __init__(self, origin):
        self.origin = origin

    def GetWorldPosition(self):
        return self.origin


def execute(program, entities=None, tag="verified_path", target="levels/test/test.w2w",
            game_present=True, player_present=True, world_present=True, origin=None):
    logs = []
    world = MockWorld() if world_present else None
    game = MockGame(entities or [], world)
    player = MockPlayer(origin if origin is not None else Vector())

    def log(channel, message):
        assert channel == "TheTravelerProbe"
        logs.append(str(message))

    def distance(a, b):
        return math.dist((a.X, a.Y, a.Z), (b.X, b.Y, b.Z))

    environment = {
        "__builtins__": {"range": range}, "WSString": WSString, "WSArray": WSArray,
        "theGame": game if game_present else None,
        "thePlayer": player if player_present else None,
        "NameToString": WSString, "StrLen": len,
        "StrMid": lambda value, start, length: WSString(value[start:start + length]),
        "StrFindFirst": lambda value, match: value.find(match),
        "AbsF": abs, "VecDistance": distance, "LogChannel": log,
        "native_cast_path": lambda handle: handle if isinstance(handle, MockPath) else None,
    }
    exec(program, environment)
    environment["traveler_probe_authored_path"](WSString(tag), WSString(target))
    return logs, game


def behavior_checks(program):
    passed = []

    def reject(name, status, entities=None, queries=1, **options):
        logs, game = execute(program, entities, **options)
        assert logs == [f"AUTHORED|status={status}|ground_verified=false"], (name, logs)
        assert game.tag_queries == queries, (name, game.tag_queries)
        assert not any("AUTHORED_POINT" in line or "status=validated" in line for line in logs)
        passed.append(name)

    good = lambda: MockEntity(MockPath())
    reject("missing game", "no_session", game_present=False, queries=0)
    reject("missing player", "no_session", player_present=False, queries=0)
    reject("missing world", "no_world", world_present=False, queries=0)
    reject("different world", "world_mismatch", target="another.w2w", queries=0)
    for tag in ["", "x" * 129, "path\nspoof", "path|spoof", "path name"]:
        reject("invalid tag " + repr(tag), "invalid_tag", tag=tag, queries=0)
    reject("invalid player coordinates", "invalid_origin", origin=Vector(float("nan")), queries=0)
    reject("empty tag result", "entity_count_rejected")
    oversized = [good() for _ in range(9)]
    reject("nine entities", "entity_count_rejected", oversized)
    assert all(e.component_reads == 0 for e in oversized)
    reject("null entity after valid path", "missing_entity", [good(), None])
    entity = good()
    reject("duplicate entity", "duplicate_entity", [entity, entity])
    assert entity.component_reads == 1
    path = MockPath()
    reject("duplicate path handles", "duplicate_path", [MockEntity(path), MockEntity(path)])
    assert path.count_reads == 1
    reject("missing path after valid path", "missing_path", [good(), MockEntity(None)])
    reject("component cannot cast to path", "missing_path", [MockEntity(object())])
    for count in [-1, 0, 1, 65, 1000000]:
        path = MockPath(count=count)
        reject("rejected point count " + str(count), "point_count_rejected", [MockEntity(path)])
        assert not path.point_reads
    for axis in ["X", "Y", "Z"]:
        for value in [float("nan"), float("inf"), -float("inf"), 1000001.0]:
            point = Vector(2, 1, 0)
            setattr(point, axis, value)
            path = MockPath([Vector(), point])
            reject("invalid native " + axis + " " + str(value), "invalid_point", [good(), MockEntity(path)])
    reject("path outside player-local extent", "extent_rejected", [MockEntity(MockPath([Vector(257), Vector(258)]))])
    reject("path beyond first-point extent", "extent_rejected", [MockEntity(MockPath([Vector(), Vector(129)]))])
    long_path = MockPath([Vector(i % 2 * 128) for i in range(6)])
    reject("bounded extent but excessive accumulated length", "length_rejected", [MockEntity(long_path)])
    assert len(long_path.point_reads) == 6

    paths = [MockPath([Vector(j * 0.5, i * 0.1, j * 0.01) for j in range(64)]) for i in range(8)]
    logs, game = execute(program, [MockEntity(p) for p in paths])
    assert game.tag_queries == 1
    assert logs[0].endswith("|path_count=8|point_count=512|ground_verified=false")
    expected = [f"AUTHORED_POINT|path_index={i}|index={j}|x={p.X}|y={p.Y}|z={p.Z}"
                for i, path in enumerate(paths) for j, p in enumerate(path.points)]
    assert logs[1:-1] == expected, "Original native points/order/Z must be preserved"
    assert logs[-1] == "AUTHORED|status=complete|ground_verified=false"
    assert all(p.count_reads == 1 and p.point_reads == list(range(64)) for p in paths)
    passed.append("maximum eight paths and 512 original points read once then logged in native order")

    boundary = MockPath([Vector(128), Vector(256)])
    logs, _ = execute(program, [MockEntity(boundary)])
    assert len(logs) == 4 and "status=complete" in logs[-1]
    passed.append("inclusive 128m path extent and 256m player distance")
    return passed


def audit(native_root, probe):
    source = probe.read_text(encoding="utf-8")
    declarations = signature_audit(native_root)
    program = translate(source)
    checks = behavior_checks(program)
    return {
        "kind": "authored-path-probe-source-and-control-flow-audit-v1",
        "probe": str(probe), "probeSHA256": hashlib.sha256(probe.read_bytes()).hexdigest(),
        "nativeDeclarations": declarations,
        "sourceControlFlowExecutedWithMocks": True,
        "behaviorChecksPassed": len(checks), "behaviorChecks": checks,
        "limits": {"maxEntities": 8, "pointsPerPath": [2, 64], "maxCachedNativePoints": 512,
                   "maxPlayerDistanceMeters": 256, "maxFirstPointExtentMeters": 128,
                   "maxPathLengthMeters": 512, "nativeTagQueries": 1},
        "sourceAuditPassed": True, "compileVerified": False, "runtimeVerified": False,
        "groundRouteVerified": False,
        "limitations": [
            "Mock execution checks owned source branches and native-call ordering; it does not implement REDkit's VM.",
            "GetEntitiesByTag's native internal lookup/allocation time is not bounded by the exposed signature.",
            "A verified exact loaded path tag/world is required; no fabricated default tag is provided.",
            "Indexed authored geometry does not prove walkability, connected road graph, floor/door access or horse suitability.",
            "Real log-channel visibility and console name/string argument syntax need manual native acceptance.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-source-root", type=Path, required=True)
    parser.add_argument("--probe", type=Path, default=Path(__file__).with_name("traveler_authored_path.ws"))
    args = parser.parse_args()
    print(json.dumps(audit(args.native_source_root, args.probe), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

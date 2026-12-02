#!/usr/bin/env python3
"""Audit the owned probe against private native declarations without executing it."""

import argparse
import hashlib
import json
from pathlib import Path
import re


DECLARATIONS = [
    ("scripts/engine/game.ws", "GetWorld", r"import\s+final\s+function\s+GetWorld\s*\(\s*\)\s*:\s*CWorld"),
    ("scripts/engine/game.ws", "GetEngineTimeAsSeconds", r"import\s+final\s+function\s+GetEngineTimeAsSeconds\s*\(\s*\)\s*:\s*Float"),
    ("scripts/game/r4Game.ws", "GetVolumePathManager", r"import\s+final\s+function\s+GetVolumePathManager\s*\(\s*\)\s*:\s*CVolumePathManager"),
    ("scripts/engine/world.ws", "NavigationLineTest", r"import\s+final\s+function\s+NavigationLineTest\s*\(\s*pos1\s*:\s*Vector\s*,\s*pos2\s*:\s*Vector\s*,\s*radius\s*:\s*float"),
    ("scripts/engine/world.ws", "GetDepotPath", r"import\s+final\s+function\s+GetDepotPath\s*\(\s*\)\s*:\s*string"),
    ("scripts/game/ai/volumePathManager.ws", "GetPath", r"import\s+function\s+GetPath\s*\(\s*start\s*:\s*Vector\s*,\s*end\s*:\s*Vector\s*,\s*out\s+resultPath\s*:\s*array<Vector>"),
]


def audit(native_root, probe):
    observations = []
    for relative, symbol, pattern in DECLARATIONS:
        path = native_root / relative
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
        match = re.search(pattern, text)
        if not match:
            raise ValueError(f"Native declaration not found: {relative}:{symbol}")
        observations.append({
            "file": relative, "symbol": symbol,
            "line": text.count("\n", 0, match.start()) + 1,
            "sha256": hashlib.sha256(raw).hexdigest(),
        })
    source = probe.read_text(encoding="utf-8")
    code = re.sub(r"//[^\n]*", "", source)
    call_names = set(re.findall(r"\.([A-Za-z_]\w*)\s*\(", code))
    allowed = {"GetWorld", "GetWorldPosition", "GetDepotPath", "GetVolumePathManager",
               "GetEngineTimeAsSeconds", "NavigationLineTest", "GetPath", "Size"}
    if call_names - allowed:
        raise ValueError("Unreviewed native/member calls: " + ", ".join(sorted(call_names - allowed)))
    commands = re.findall(r"exec\s+function\s+(\w+)", code)
    if commands != ["traveler_probe_position", "traveler_probe_path"]:
        raise ValueError("Unexpected entry points")
    if re.search(r"\b(event|timer|state)\s+\w+", code) or "@wrapMethod" in code or "@addMethod" in code:
        raise ValueError("Automatic/integrated entry point in isolated probe")
    if "ground_verified=true" in source:
        raise ValueError("Probe must not claim ground routing proof")
    if re.search(r"\b(?:points|path)\s*\.\s*(?:PushBack|Insert|Resize)\s*\(", code):
        raise ValueError("Synthesized points are forbidden in this native-output probe")
    return {
        "kind": "native-path-query-probe-source-audit-v1",
        "probe": str(probe), "probeSHA256": hashlib.sha256(probe.read_bytes()).hexdigest(),
        "nativeDeclarations": observations,
        "entryPoints": commands, "memberCalls": sorted(call_names),
        "sourceAuditPassed": True,
        "compileVerified": False, "runtimeVerified": False, "groundRouteVerified": False,
        "limits": {
            "maximumEndpointSpanMeters": 30, "maximumLoggedNativePoints": 64,
            "nativeGetPathCallsPerTrigger": 1, "maximumLineTestsPerTrigger": 64,
            "nativeQueryInternalTimeBoundVerified": False,
        },
        "gaps": [
            "Declarations come from private captured source; isolated compilation must use the current REDkit depot.",
            "GetPath is used by flying/underwater tasks and is not a verified ground or horse solver.",
            "NavigationLineTest is a segment diagnostic, not a complete arbitrary route solver.",
            "Native synchronous query time and temporary array size are not script-budgeted by these declarations.",
            "TheTravelerProbe log-channel visibility must be confirmed before accepting any runtime result.",
            "No renderer was exercised; native minimap path IDs and lifetime ownership remain unproven.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-source-root", type=Path, required=True)
    parser.add_argument("--probe", type=Path, default=Path(__file__).with_name("traveler_path_query.ws"))
    args = parser.parse_args()
    print(json.dumps(audit(args.native_source_root, args.probe), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

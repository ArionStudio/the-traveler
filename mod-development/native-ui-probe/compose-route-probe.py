#!/usr/bin/env python3
"""Compose isolated owned route hooks into a PRIVATE existing v23 MapMenu copy."""

import argparse
import hashlib
import json
from pathlib import Path
import re


def planner_methods(source):
    methods = {}
    for match in re.finditer(r"(?:private|public)\s+function\s+(wp\w+)\s*\(", source):
        start = source.index("{", match.end())
        depth, position = 1, start + 1
        while depth:
            if position >= len(source):
                raise ValueError("Unbalanced Planner method: " + match[1])
            depth += (source[position] == "{") - (source[position] == "}")
            position += 1
        methods[match[1]] = source[match.start():position]
    if len(methods) != 35:
        raise ValueError("Expected the existing 35-method v23 Planner baseline")
    return methods


def compose(base, display, driver):
    before = planner_methods(base)
    if "trpConfigureMap" in base or "RequestTravelerRouteProbe" in base:
        raise ValueError("Already composed: use the original private v23 baseline")
    required_imports = ["flash.display.Sprite", "flash.events.Event", "flash.geom.Point",
                        "flash.geom.Rectangle", "flash.utils.getTimer"]
    for name in required_imports:
        if "import " + name + ";" not in base:
            raise ValueError("Missing native import: " + name)

    def replace_once(source, old, new):
        if source.count(old) != 1:
            raise ValueError("Expected one native seam: " + old.strip())
        return source.replace(old, new, 1)

    marker = "\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;"
    result = replace_once(base, marker, display + "\n" + driver + "\n" + marker)
    result = replace_once(result, "\t\t\tsuper.configUI();",
                          "\t\t\tsuper.configUI();\n            trdInit();")
    settings = "\t\t\tmcHubMap.SetMapSettings( mapSize, tileCount, textureSize, minLod, maxLod, imagePath, mcVisibleArea, previewAvailable, previewMode );"
    result = replace_once(result, settings,
                          '            trdCancel("map_settings");\n' + settings +
                          "\n            trpConfigureMap(mapSize, textureSize, imagePath);")
    for native_call, reason in [("\t\t\tmcHubMap.ReinitializeMap();", "reinitialize"), ("\t\t\tmcHubMap.setCurrentAreaId( areaId );", "current_area")]:
        result = replace_once(result, native_call,
                              '            trdCancel("' + reason + '");\n            trpInvalidateMap();\n' + native_call)
    result = replace_once(result, "\t\t\twpClose();\n",
                          "            trdClose();\n            trpClose();\n\t\t\twpClose();\n")
    if planner_methods(result) != before:
        raise ValueError("Existing Planner method changed during composition")
    return result, {name: hashlib.sha256(text.encode()).hexdigest() for name, text in before.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    destination = args.out.resolve()
    if not destination.is_relative_to(Path("/tmp")):
        raise ValueError("Composed native game source must remain private under /tmp")
    if destination == args.base.resolve():
        raise ValueError("Cannot overwrite the baseline source")
    root = Path(__file__).resolve().parent
    base = args.base.read_bytes().decode("utf-8-sig")
    display_path = root / "source/PlannerRouteDisplayProbe.as.inc"
    driver_path = root / "source/PlannerRouteRequestProbe.as.inc"
    result, methods = compose(base, display_path.read_text(), driver_path.read_text())
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    destination.write_text(result)
    destination.chmod(0o600)
    print(json.dumps({"kind": "private-route-mapmenu-composition-v1", "baseline": str(args.base),
                      "baselineSHA256": hashlib.sha256(args.base.read_bytes()).hexdigest(),
                      "output": str(destination), "outputSHA256": hashlib.sha256(destination.read_bytes()).hexdigest(),
                      "displayFragmentSHA256": hashlib.sha256(display_path.read_bytes()).hexdigest(),
                      "driverFragmentSHA256": hashlib.sha256(driver_path.read_bytes()).hexdigest(),
                      "plannerMethodHashesUnchanged": methods, "plannerMethodsUnchanged": len(methods),
                      "automaticNavigationRequest": False, "nativeRuntimeVerified": False,
                      "liveFilesChanged": False}, indent=2))


if __name__ == "__main__":
    main()

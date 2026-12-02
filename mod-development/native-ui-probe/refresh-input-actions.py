#!/usr/bin/env python3
"""Refresh owned click-only actions in an existing private native candidate."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("input_action_seams", ROOT / "compose-route-candidates.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def compose(base, destination, settings):
    before = R.methods(base)
    for name in ("wmNativeReservedInput", "wmRefreshPlannerEntry", "rsInit", "ndInit"):
        if name not in before:
            raise ValueError("Reviewed input-policy/settings baseline required: " + name)
    if 'private function ndMakeAction(' in base:
        raise ValueError("Already refreshed click-only actions")
    start = base.index("        // Product actions inside the existing Planner scope:")
    middle = base.index("        // Explicit per-checkpoint settings draft.", start)
    end = base.index("\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;", middle)
    destination = R.J.once(destination, "        private function ndInit():void\n        {", "        private function ndInit():void\n        {\n            rsInit();")
    destination = R.J.once(destination, "        private function ndCapture(serial:int):Object\n        {", "        private function ndCapture(serial:int):Object\n        {\n            if(rsActive) return null;")
    destination = R.J.once(destination, "        private function ndDrawDetails():void\n        {", "        private function ndDrawDetails():void\n        {\n            if(rsEntry!=null) rsEntry.visible=false;")
    result = base[:start] + destination + "\n" + settings + "\n" + base[end:]
    for name, old, new in (
        ("wmDraw", "wmLayout([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,ndNextButton,ndFollowButton],wmActions);", "ndLayoutActions([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,ndNextButton,ndFollowButton],wmActions);"),
        ("wmRefreshHints", "if(rsEntry!=null) rsEntry.updateDataFromStage();", 'if(rsEntry!=null) ndSetAction(rsEntry,"runSettingsTitle");'),
    ):
        current = R.methods(result)[name]
        replacement = R.J.once(current, old, new)
        result = R.J.once(result, current, replacement)
    method = R.methods(result)["wmDraw"]
    result = R.J.once(result, method, R.J.once(method, "wmLayout([wmKnownButton,wmSelectedButton],wmTabs);", "rsLayoutTabs();"))
    after = R.methods(result)
    allowed = {"wmDraw", "wmRefreshHints"}
    changed = []
    for name, method in before.items():
        if after[name] != method:
            if not name.startswith(("nd", "rs")) and name not in allowed:
                raise ValueError("Unexpected method change: " + name)
            changed.append(name)
    if R.J.methods(base, r"wp\w+", None) != R.J.methods(result, r"wp\w+", None):
        raise ValueError("Native planner methods changed")
    if R.J.methods(base, R.J.ROUTE_METHODS, None) != R.J.methods(result, R.J.ROUTE_METHODS, None):
        raise ValueError("Route display/protocol changed")
    return result, sorted(changed)


def refresh_settings_layout(base, settings):
    before = R.methods(base)
    if "ndMakeAction" not in before or "rsLayoutTabs" in before:
        raise ValueError("Frozen click-only baseline without the layout repair required")
    start = base.index("        // Explicit per-checkpoint settings draft.")
    end = base.index("\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;", start)
    result = base[:start] + settings + "\n" + base[end:]
    old = R.methods(result)["wmDraw"]
    result = R.J.once(result, old, R.J.once(old, "wmLayout([wmKnownButton,wmSelectedButton],wmTabs);", "rsLayoutTabs();"))
    after = R.methods(result)
    changed = []
    for name, method in before.items():
        if after[name] != method:
            if name not in ("rsDraw", "wmDraw"):
                raise ValueError("Unexpected layout-repair method change: " + name)
            changed.append(name)
    if sorted(changed) != ["rsDraw", "wmDraw"] or "rsLayoutTabs" not in after:
        raise ValueError("Exact two-method repair and one helper required")
    return result, sorted(changed)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--layout-only", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(Path("/tmp")) or out.exists() or out == args.base.resolve():
        raise ValueError("New private /tmp output required")
    if args.layout_only:
        source, changed = refresh_settings_layout(args.base.read_text(encoding="utf-8-sig"), (ROOT / "source/PlannerRunPreferences.as.inc").read_text())
    else:
        source, changed = compose(args.base.read_text(encoding="utf-8-sig"), (ROOT / "source/PlannerDestination.as.inc").read_text(), (ROOT / "source/PlannerRunPreferences.as.inc").read_text())
    out.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    out.write_text(source)
    out.chmod(0o600)
    print(json.dumps({"baseline": str(args.base), "baselineSHA256": hashlib.sha256(args.base.read_bytes()).hexdigest(), "output": str(out), "outputSHA256": hashlib.sha256(out.read_bytes()).hexdigest(), "changedMethods": changed, "allWpMethodsUnchanged": True, "nativeRouteMethodsUnchanged": True, "nativeRuntimeVerified": False, "controllerEntryAndActionsVerified": False, "liveFilesChanged": False}, indent=2))


if __name__ == "__main__":
    main()

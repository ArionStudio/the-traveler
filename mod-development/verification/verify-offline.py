#!/usr/bin/env python3
"""Run owned logic checks on Linux. Does not connect to Windows or deploy files."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / "mod-development/native-ui-probe"
VERIFY = ROOT / "mod-development/verification"


def checks_for(suite):
    groups = {
        "automation": [
            ("desktop-runner", [sys.executable, "-m", "unittest", "discover", "-s",
                                str(VERIFY / "desktop-runner"), "-p", "test_*.py"]),
            ("offline-runner", [sys.executable, str(VERIFY / "test_offline.py")]),
            ("native-test-session", [sys.executable, str(VERIFY / "desktop-runner/test_session.py"), "--mutations"]),
        ],
        "planner": [
            ("management", [sys.executable, str(UI / "test-management.py"), "--mutations"]),
            ("management-ui", [sys.executable, str(UI / "test-management-ui.py"), "--mutations"]),
            ("checkpoint-overview", [sys.executable, str(UI / "test-checkpoint-overview.py"), "--mutations"]),
            ("checkpoint-overview-ui", [sys.executable, str(UI / "test-checkpoint-overview-ui.py"), "--mutations"]),
            ("branch-working-plans", [sys.executable, str(UI / "test-branch-working-plans.py"), "--mutations"]),
            ("branch-working-plans-ui", [sys.executable, str(UI / "test-branch-working-plans-ui.py"), "--mutations"]),
            ("branch-plan-localization", [sys.executable, str(UI / "test-branch-plan-localization.py")]),
            ("branch-plan-registration", [sys.executable, str(UI / "test-branch-plan-registration.py")]),
            ("native-storage-codec", [sys.executable, str(UI / "test-native-storage-codec.py"), "--mutations"]),
            ("native-wcc-bundle", [sys.executable, str(UI / "test-wcc-bundle.py")]),
            ("registry-status", [sys.executable, str(UI / "test-registry-status.py"), "--mutations"]),
            ("run-preferences-copy", [sys.executable, str(UI / "test-run-preferences-copy.py"), "--mutations"]),
            ("run-preferences-copy-ui", [sys.executable, str(UI / "test-run-preferences-copy-ui.py"), "--mutations"]),
            ("run-copy-codec-pipeline", [sys.executable, str(UI / "test-run-copy-codec-pipeline.py")]),
            ("run-copy-registration", [sys.executable, str(UI / "test-run-copy-registration.py")]),
            ("run-copy-localization", [sys.executable, str(UI / "test-run-copy-localization.py")]),
            ("run-copy-overlays", [sys.executable, str(UI / "test-run-copy-overlays.py")]),
            ("planner-ui-state", [sys.executable, str(UI / "test-projection.py")]),
            ("journal-adapter", [sys.executable, str(UI / "test-journal-adapter.py"), "--verify-mutations"]),
            ("localization", [sys.executable, str(UI / "test-localization.py")]),
            ("manual-itinerary", [sys.executable, str(UI / "test-itinerary.py"), "--mutations"]),
            ("checkpoint-probe", [sys.executable, str(UI / "test-checkpoint-probe.py"), "--mutations"]),
            ("checkpoint-snapshot-export", [sys.executable, str(UI / "test-checkpoint-snapshot-export.py"), "--mutations"]),
            ("checkpoint-snapshot-compare", [sys.executable, str(UI / "test-checkpoint-snapshot-compare.py")]),
            ("checkpoint-state", [sys.executable, str(UI / "test-checkpoint-state.py"), "--mutations"]),
            ("shared-preferences", [sys.executable, str(UI / "test-shared-preferences.py")]),
            ("shared-preferences-registration", [sys.executable, str(UI / "test-shared-preferences-registration.py")]),
            ("run-preferences-bridge", [sys.executable, str(UI / "test-run-preferences-bridge.py"), "--mutations"]),
            ("run-preferences-ui", [sys.executable, str(UI / "test-run-preferences-ui.py"), "--mutations"]),
            ("run-preferences-localization", [sys.executable, str(UI / "test-run-preferences-localization.py")]),
            ("destination-localization", [sys.executable, str(UI / "test-destination-localization.py")]),
            ("manual-selection", [sys.executable, str(UI / "test-manual-selection.py"), "--mutations"]),
            ("manual-selection-bridge", [sys.executable, str(UI / "test-manual-selection-bridge.py"), "--mutations"]),
            ("manual-selection-adapter", [sys.executable, str(UI / "test-manual-selection-adapter.py"), "--mutations"]),
            ("manual-selection-ui", [sys.executable, str(UI / "test-manual-selection-ui.py"), "--mutations"]),
            ("bytecode-structure", [sys.executable, str(UI / "test-bytecode-structure.py")]),
            ("manual-localization", [sys.executable, str(UI / "test-manual-localization.py")]),
            ("journal-catalogue", [sys.executable, str(UI / "test-journal-catalogue.py"), "--mutations"]),
            ("journal-session", [sys.executable, str(UI / "test-journal-session.py"), "--mutations"]),
            ("journal-pipeline", [sys.executable, str(UI / "test-journal-pipeline.py")]),
            ("journal-browser", [sys.executable, str(UI / "test-journal-browser.py"), "--mutations"]),
            ("objective-details", [sys.executable, str(UI / "test-objective-details.py"), "--mutations"]),
            ("browser-localization", [sys.executable, str(UI / "test-browser-localization.py")]),
        ],
        "routes": [
            ("ground-search", [sys.executable, str(UI / "test-ground-search.py"), "--mutations"]),
            ("streamed-ground-search", [sys.executable, str(UI / "test-streamed-ground-search.py"), "--mutations"]),
            ("ground-route-bridge", [sys.executable, str(UI / "test-ground-route-bridge.py"), "--mutations"]),
            ("ground-route-glue", [sys.executable, str(UI / "test-ground-route-glue.py"), "--mutations"]),
            ("ground-guidance", [sys.executable, str(UI / "test-ground-guidance.py"), "--mutations"]),
            ("ground-recompute", [sys.executable, str(UI / "test-ground-recompute.py"), "--mutations"]),
            ("ground-successor", [sys.executable, str(UI / "test-ground-successor.py"), "--mutations"]),
            ("minimap-guidance", [sys.executable, str(UI / "test-minimap-guidance.py"), "--mutations"]),
            ("minimap-publisher", [sys.executable, str(UI / "test-minimap-publisher.py"), "--mutations"]),
            ("minimap-ground-pipeline", [sys.executable, str(UI / "test-minimap-ground-pipeline.py"), "--mutations"]),
            ("journey-planner", [sys.executable, str(UI / "test-journey-planner.py"), "--mutations"]),
            ("journey-glue", [sys.executable, str(UI / "test-journey-glue.py"), "--mutations"]),
            ("objective-follow", [sys.executable, str(UI / "test-objective-follow.py"), "--mutations"]),
            ("next-destination", [sys.executable, str(UI / "test-next-destination.py"), "--mutations"]),
            ("deferred-stops", [sys.executable, str(UI / "test-deferred-stops.py"), "--mutations"]),
            ("deferred-checkpoint", [sys.executable, str(UI / "test-deferred-checkpoint.py"), "--mutations"]),
            ("destination-glue", [sys.executable, str(UI / "test-destination-glue.py"), "--mutations"]),
            ("destination-pipeline", [sys.executable, str(UI / "test-destination-pipeline.py")]),
            ("objective-endpoints", [sys.executable, str(UI / "test-objective-endpoints.py"), "--mutations"]),
            ("objective-endpoint-glue", [sys.executable, str(UI / "test-objective-endpoint-glue.py"), "--mutations"]),
            ("route-candidates", [sys.executable, str(UI / "test-route-candidates.py"), "--mutations"]),
            ("route-policy-glue", [sys.executable, str(UI / "test-route-policy-glue.py"), "--mutations"]),
            ("route-display", [sys.executable, str(UI / "test-route-display-probe.py")]),
            ("route-request", [sys.executable, str(UI / "test-route-request-probe.py")]),
            ("route-corridor", [sys.executable, str(VERIFY / "probes/verify_map_route_corridor.py")]),
            ("route-bridge", [sys.executable, str(VERIFY / "probes/verify_map_route_bridge.py")]),
        ],
    }
    return [check for name, checks in groups.items() if suite in ("all", name) for check in checks]


def stop_group(process):
    """The check owns this new process group, including Node child processes."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        pass
    # A child can ignore TERM even after its Python parent exits.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=2)


def run_checks(checks, directory, timeout, *, cwd=ROOT):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    results = []
    for name, command in checks:
        started = time.monotonic()
        log = directory / (name + ".log")
        status, exit_code = "failed", None
        error = None
        with log.open("wb") as output:
            try:
                process = subprocess.Popen(command, cwd=cwd, stdout=output, stderr=subprocess.STDOUT,
                                           start_new_session=True)
                try:
                    exit_code = process.wait(timeout=timeout)
                    status = "passed" if exit_code == 0 else "failed"
                    try:
                        os.killpg(process.pid, 0)
                    except ProcessLookupError:
                        pass
                    else:
                        stop_group(process)
                        status, error = "failed", "Check left a descendant running; owned process group terminated"
                except subprocess.TimeoutExpired:
                    stop_group(process)
                    status, error = "timed_out", "Owned check process group terminated after deadline"
                except BaseException:
                    stop_group(process)
                    raise
            except OSError as exception:
                error = str(exception)
        result = {"name": name, "status": status, "exitCode": exit_code,
                  "elapsedSeconds": round(time.monotonic() - started, 3),
                  "command": command, "log": str(log.resolve())}
        if error:
            result["error"] = error
        results.append(result)
        print(name + ": " + status, flush=True)
    return results


def source_hashes():
    folders = [UI, VERIFY, ROOT / "source/ui"]
    files = {path for folder in folders for path in folder.rglob("*")
             if path.is_file() and "__pycache__" not in path.parts and
             (path.suffix in (".py", ".ws", ".as", ".ps1", ".json", ".java", ".cs") or path.name.endswith(".as.inc"))}
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("all", "automation", "planner", "routes"), default="all")
    parser.add_argument("--output", type=Path, help="New evidence directory; default is a private temporary directory")
    parser.add_argument("--timeout", type=float, default=60, help="Seconds per owned check, including its children")
    parser.add_argument("--list", action="store_true", help="Print selected commands without executing them")
    args = parser.parse_args()
    if not 0 < args.timeout <= 600:
        parser.error("--timeout must be greater than zero and at most 600 seconds")
    checks = checks_for(args.suite)
    if args.list:
        print(json.dumps(dict(checks), indent=2))
        return 0
    if args.output:
        directory = args.output.resolve()
        directory.mkdir(parents=True, exist_ok=False)
    else:
        directory = Path(tempfile.mkdtemp(prefix="traveler-offline-"))
    before = source_hashes()
    results = run_checks(checks, directory, args.timeout)
    changed = before != source_hashes()
    passed = bool(results) and all(result["status"] == "passed" for result in results) and not changed
    report = {"atUtc": datetime.now(timezone.utc).isoformat(), "suite": args.suite,
              "passed": passed, "sourceChangedDuringRun": changed, "sources": before,
              "checks": results, "windowsContacted": False, "nativeRuntimeVerified": False,
              "nativeCompilationVerified": False,
              "limits": "Actual owned logic executed with fixtures; does not prove native VM, renderer, gameplay, or deployment."}
    path = directory / "report.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print("Report: " + str(path))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

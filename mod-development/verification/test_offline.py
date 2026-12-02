"""Failure and cleanup contracts for the Linux-only check runner."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("offline", Path(__file__).with_name("verify-offline.py"))
offline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(offline)


class OfflineTests(unittest.TestCase):
    def test_catalogue_json_is_part_of_source_freshness(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            ui = root / "ui"
            ui.mkdir()
            catalogue = ui / "planner-locales.json"
            catalogue.write_text('{"EN":"before"}')
            with patch.object(offline, "ROOT", root), patch.object(offline, "UI", ui), patch.object(offline, "VERIFY", root / "verification"):
                before = offline.source_hashes()
                catalogue.write_text('{"EN":"after"}')
                self.assertNotEqual(before, offline.source_hashes())

    def test_failure_and_missing_executable_do_not_hide_later_results(self):
        with tempfile.TemporaryDirectory() as folder:
            results = offline.run_checks([
                ("broken", [sys.executable, "-c", "print('specific failure'); raise SystemExit(7)"]),
                ("missing", [folder + "/absent-tool"]),
                ("working", [sys.executable, "-c", "print('verified')"]),
            ], folder, 3)
            self.assertEqual([r["status"] for r in results], ["failed", "failed", "passed"])
            self.assertEqual(results[0]["exitCode"], 7)
            self.assertIn("specific failure", Path(results[0]["log"]).read_text())
            self.assertIn("error", results[1])
            self.assertIn("verified", Path(results[2]["log"]).read_text())

    def test_deadline_terminates_child_that_ignores_termination(self):
        with tempfile.TemporaryDirectory() as folder:
            marker = str(Path(folder) / "child-survived")
            child = "import signal,time,pathlib; signal.signal(signal.SIGTERM,signal.SIG_IGN); time.sleep(1); pathlib.Path(" + repr(marker) + ").write_text('bad')"
            parent = "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c'," + repr(child) + "]); time.sleep(20)"
            result = offline.run_checks([("bounded", [sys.executable, "-c", parent])], folder, .3)[0]
            self.assertEqual(result["status"], "timed_out")
            time.sleep(1.1)
            self.assertFalse(Path(marker).exists(), "Node/Python descendants must not outlive an expired check")

    def test_successful_parent_cannot_leave_background_child_and_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            marker = str(Path(folder) / "child-survived")
            child = "import time,pathlib; time.sleep(1); pathlib.Path(" + repr(marker) + ").write_text('bad')"
            parent = "import subprocess,sys; subprocess.Popen([sys.executable,'-c'," + repr(child) + "])"
            result = offline.run_checks([("orphaned", [sys.executable, "-c", parent])], folder, 3)[0]
            self.assertEqual(result["exitCode"], 0)
            self.assertEqual(result["status"], "failed")
            self.assertIn("descendant", result["error"])
            time.sleep(1.1)
            self.assertFalse(Path(marker).exists())


if __name__ == "__main__":
    unittest.main()

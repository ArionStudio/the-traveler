"""Local checks only. No SSH, scheduled tasks, or desktop input."""

from argparse import Namespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from control import Controller, ps_quote


class ControllerChecks(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.controller = Controller(Namespace(
            target="user@example", remote_dir="C:/private/check", task="TestTask",
            output_dir=self.directory.name, editor_path="C:/editor.exe",
        ))
        self.controller.ps = Mock()
        self.controller.upload = Mock()

    def test_running_task_is_not_overwritten(self):
        self.controller.ps.return_value = "Running"
        with self.assertRaisesRegex(RuntimeError, "still running"):
            self.controller.run("gamekey", {"key": "M", "expectedPid": 123})
        self.controller.upload.assert_not_called()
        self.assertEqual(list(Path(self.directory.name).glob("*-job.json")), [])

    def test_job_identity_cannot_be_overridden(self):
        for payload in [{"id": "key-00000000"}, {"action": "launch"}]:
            with self.assertRaisesRegex(ValueError, "assigned"):
                self.controller.run("snapshot", payload)
        self.controller.ps.assert_not_called()
        self.controller.upload.assert_not_called()

    def test_result_rejects_path_traversal_before_remote_read(self):
        with self.assertRaisesRegex(ValueError, "Invalid job id"):
            self.controller.result("../job")
        self.controller.ps.assert_not_called()

    def test_recovering_result_does_not_restart_task(self):
        self.controller.ps.return_value = "True"
        self.controller.read = Mock(return_value='{"Success": true, "Name": "Planer źródło"}'.encode("utf-8"))
        result = self.controller.result("snapshot-abcdef12")
        self.assertTrue(result["Success"])
        self.assertEqual(result["Name"], "Planer źródło")
        self.assertTrue((Path(self.directory.name) / "snapshot-abcdef12.json").exists())
        self.assertEqual(self.controller.ps.call_count, 1)
        self.assertNotIn("Start-ScheduledTask", self.controller.ps.call_args.args[0])
        self.controller.upload.assert_not_called()

    def test_existing_task_is_guarded_before_registration(self):
        self.controller.ps.side_effect = RuntimeError("Task already exists; inspect first")
        with self.assertRaisesRegex(RuntimeError, "already exists"):
            self.controller.setup(r"HOST\user")
        self.controller.upload.assert_not_called()

    def test_powershell_single_quote_is_preserved_as_literal(self):
        self.assertEqual(ps_quote("C:/a'b/file"), "'C:/a''b/file'")


if __name__ == "__main__":
    unittest.main()

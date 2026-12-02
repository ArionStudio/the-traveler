#!/usr/bin/env python3
"""Verify native diagnostics cannot be accepted merely because WCC exits zero."""
from pathlib import Path
import importlib.util, unittest

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('isolated_compile', ROOT / 'run-isolated-native-compile.py')
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
BASELINE = Path('/mnt/data/user/agent-state/the-traveler/completion-20261011/compile69-next-window20-v1/logs/compile-combined69-stdout.txt').read_text()


class NativeDiagnostics(unittest.TestCase):
    def test_recorded_baseline_retained_without_broad_error_suppression(self):
        result = C.validate_logs(BASELINE, BASELINE)
        self.assertEqual(result['baselineErrorLines'], 611)
        self.assertEqual(result['scriptErrors'], [])
        self.assertEqual(result['unexpectedNativeErrors'], [])

    def test_timestamp_changes_do_not_reclassify_existing_diagnostics(self):
        result = C.validate_logs(BASELINE.replace('2026.10.11 04:26:15', '2026.10.11 14:00:00'), BASELINE)
        self.assertEqual(result['unexpectedNativeErrors'], [])

    def test_new_core_errors_are_not_hidden_by_baseline_error_count(self):
        with self.assertRaises(ValueError):
            C.validate_logs(BASELINE + '\n[2026.10.11 14:00:00][Error][Core] New file failed to load', BASELINE)

    def test_script_errors_are_rejected_even_if_present_in_the_supplied_baseline(self):
        for error in ['[Error][CoreScript] Compile failed', '[Error][Script] Type mismatch', '[Error][WCC] Invalid patch', 'Error [content0]planner.ws(20): syntax error']:
            with self.subTest(error=error), self.assertRaises(ValueError):
                C.validate_logs(BASELINE + '\n' + error, BASELINE + '\n' + error)

    def test_resolved_baseline_errors_do_not_require_reproducing_old_failures(self):
        self.assertEqual(C.validate_logs('', BASELINE)['unexpectedNativeErrors'], [])


if __name__ == '__main__':
    unittest.main()

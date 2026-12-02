"""Protocol tests with a worker-shaped SFTP boundary, no remote operations."""
import errno
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch, MagicMock

import client


class FakeClock:
    def __init__(self):
        self.now = 0
        self.sleeps = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class Upload(io.BytesIO):
    def __init__(self, files, path):
        super().__init__()
        self.files, self.path = files, path

    def close(self):
        if not self.closed:
            self.files[self.path] = self.getvalue()
        super().close()


class FakeSFTP:
    def __init__(self, clock):
        self.clock = clock
        self.files = {}
        self.requests = []
        self.renames = []
        self.downloads = []
        self.closed = 0
        self.delay = 0
        self.respond = True
        self.rename_failure = False
        self.read_failure = None
        self.transient_read_failures = []
        self.worker_ok = True
        self.elapsed = 3
        self.result_transform = lambda row: row

    def open(self, path, mode):
        if mode == "wb":
            return Upload(self.files, path)
        if self.transient_read_failures:
            raise self.transient_read_failures.pop(0)
        if self.read_failure:
            raise self.read_failure
        if path not in self.files:
            raise FileNotFoundError(errno.ENOENT, "Not available")
        content, available = self.files[path] if isinstance(self.files[path], tuple) else (self.files[path], 0)
        if self.clock.now < available:
            raise FileNotFoundError(errno.ENOENT, "Not available yet")
        return io.BytesIO(content)

    def rename(self, source, target):
        assert source.endswith(".tmp") and target.endswith(".json")
        assert target not in self.files
        payload = json.loads(self.files[source])
        assert target.endswith(payload["id"] + ".json")
        self.files[target] = self.files.pop(source)
        self.renames.append((source, target))
        self.requests.append(payload)
        if self.respond:
            response = self.result_transform({"id": payload["id"], "ok": self.worker_ok,
                                              "elapsedMs": self.elapsed, "filename": payload["id"] + ".png"})
            result_path = target.replace("/inbox/", "/outbox/")
            self.files[result_path] = json.dumps(response).encode(), self.clock.now + self.delay
        if self.rename_failure:
            raise ConnectionError("Connection lost after worker received request")

    def get(self, remote, local):
        self.downloads.append((remote, local))
        Path(local).write_bytes(b"PNG fixture")

    def close(self):
        self.closed += 1


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.remote = FakeSFTP(self.clock)
        self.runner = client.DesktopRunner(sftp=self.remote)
        self.monotonic = patch.object(client.time, "monotonic", self.clock.monotonic)
        self.sleep = patch.object(client.time, "sleep", self.clock.sleep)
        self.monotonic.start()
        self.sleep.start()

    def tearDown(self):
        self.monotonic.stop()
        self.sleep.stop()

    def test_atomic_complete_json_activation_and_unicode(self):
        response = self.runner.request("text", text="Zażółć")
        job = self.remote.requests[0]
        self.assertEqual(job["text"], "Zażółć")
        self.assertRegex(job["id"], r"^[0-9a-f]{32}$")
        self.assertEqual(response["id"], job["id"])
        self.assertEqual(len(self.remote.renames), 1)
        self.assertNotIn(self.remote.renames[0][0], self.remote.files)

    def test_sequence_reuses_same_sftp_and_unique_ids(self):
        rows = [self.runner.request(action) for action in ("status", "windows", "key")]
        self.assertEqual(len({row["id"] for row in rows}), 3)
        self.assertIs(self.runner.sftp, self.remote)
        self.assertEqual([r["action"] for r in self.remote.requests], ["status", "windows", "key"])

    def test_twenty_ms_poll_and_separate_client_worker_times(self):
        self.remote.delay = .050
        response = self.runner.request("status")
        self.assertAlmostEqual(response["clientElapsedMs"], 60)
        self.assertEqual(response["elapsedMs"], 3)
        self.assertEqual(self.clock.sleeps, [.020, .020, .020])

    def test_timeout_preserves_id_without_repeating_input_and_recovery(self):
        self.remote.delay = .1
        with self.assertRaises(client.RequestTimeout) as failure:
            self.runner.request("key", timeout=.045, key="P")
        request_id = failure.exception.request_id
        self.assertEqual(request_id, self.remote.requests[0]["id"])
        self.assertLessEqual(self.clock.now, .045)
        self.assertTrue(all(s <= .02 for s in self.clock.sleeps))
        self.assertIsNone(self.runner.result(request_id))
        self.clock.now = .1
        response = self.runner.wait_result(request_id)
        self.assertEqual(response["id"], request_id)
        self.assertEqual(len(self.remote.requests), 1)

    def test_result_is_read_only_immutable_and_has_no_local_timing(self):
        row = self.runner.request("status")
        recovered = self.runner.result(row["id"])
        self.assertNotIn("clientElapsedMs", recovered)
        self.assertEqual(self.runner.result(row["id"]), recovered)
        self.assertEqual(len(self.remote.requests), 1)

    def test_uncertain_rename_never_retries_and_same_id_can_be_recovered(self):
        self.remote.rename_failure = True
        with self.assertRaises(client.SubmissionUncertain) as failure:
            self.runner.request("click", x=4, y=6)
        self.assertEqual(len(self.remote.requests), 1)
        self.assertEqual(self.runner.result(failure.exception.request_id)["ok"], True)

    def test_worker_rejection_returned_without_repeating(self):
        self.remote.worker_ok = False
        row = self.runner.request("invoke")
        self.assertIs(row["ok"], False)
        self.assertEqual(len(self.remote.requests), 1)

    def test_only_missing_file_means_pending(self):
        self.remote.read_failure = PermissionError(errno.EACCES, "Denied")
        with self.assertRaises(PermissionError):
            self.runner.result("a" * 32)

    def test_transport_loss_after_submission_keeps_recoverable_id(self):
        self.remote.read_failure = ConnectionError("Lost while waiting")
        with self.assertRaises(client.SubmissionUncertain) as failure:
            self.runner.request("key", key="P")
        self.assertEqual(len(self.remote.requests), 1)
        self.assertEqual(failure.exception.request_id, self.remote.requests[0]["id"])
        self.remote.read_failure = None
        self.assertTrue(self.runner.result(failure.exception.request_id)["ok"])

    def test_transient_generic_sftp_result_failures_retry_same_id_without_resubmitting(self):
        self.remote.transient_read_failures = [OSError("Failure"), OSError("Failure")]
        response = self.runner.request("key", timeout=.100, key="P")
        self.assertTrue(response["ok"])
        self.assertEqual(response["id"], self.remote.requests[0]["id"])
        self.assertEqual(len(self.remote.requests), 1)
        self.assertEqual(len(self.remote.renames), 1)
        self.assertEqual(self.clock.sleeps, [.020, .020])

    def test_persistent_generic_sftp_failure_uses_original_deadline_and_retains_request_id(self):
        self.remote.read_failure = OSError("Failure")
        with self.assertRaises(client.RequestTimeout) as failure:
            self.runner.request("key", timeout=.045, key="P")
        self.assertEqual(failure.exception.request_id, self.remote.requests[0]["id"])
        self.assertEqual(len(self.remote.requests), 1)
        self.assertAlmostEqual(self.clock.now, .045)
        self.remote.read_failure = None
        self.assertTrue(self.runner.result(failure.exception.request_id)["ok"])

    def test_generic_sftp_retry_does_not_hide_permission_or_other_failures(self):
        for error in (PermissionError(errno.EACCES, "Failure"), OSError("Other failure"), ConnectionError("Failure")):
            self.remote.read_failure = error
            before = len(self.remote.requests)
            with self.assertRaises(client.SubmissionUncertain) as failure:
                self.runner.request("key", timeout=.100, key="P")
            self.assertEqual(len(self.remote.requests), before + 1)
            self.assertEqual(failure.exception.request_id, self.remote.requests[-1]["id"])

    def recovery_transport(self, fresh):
        fresh.files = self.remote.files
        transport = MagicMock()
        transport.is_active.return_value = True
        self.runner.ssh = MagicMock()
        self.runner.ssh.get_transport.return_value = transport
        self.sftp_factory = self.enterContext(patch.object(client.paramiko, "SFTPClient", return_value=fresh))
        return transport

    def test_result_timeout_opens_one_new_channel_and_recovers_same_id(self):
        self.remote.read_failure = TimeoutError("stale result channel")
        fresh = FakeSFTP(self.clock);transport = self.recovery_transport(fresh)
        row = self.runner.request("key", timeout=.100, key="M")
        self.assertEqual(row["id"], self.remote.requests[0]["id"])
        self.assertEqual(len(self.remote.renames), 1)
        self.assertEqual(len(fresh.requests), 0)
        transport.open_session.assert_called_once()
        transport.open_session.return_value.invoke_subsystem.assert_called_once_with("sftp")
        self.assertIs(self.runner.sftp, fresh);self.assertEqual(self.remote.closed, 1)

    def test_result_recovery_setup_consumes_original_deadline_without_resubmission(self):
        self.remote.read_failure = TimeoutError("stale result channel")
        fresh = FakeSFTP(self.clock);transport = self.recovery_transport(fresh)
        channel=transport.open_session.return_value
        def late(*args,**kwargs):self.clock.now += .101;return channel
        transport.open_session.side_effect=late
        with self.assertRaises(client.RequestTimeout) as error:
            self.runner.request("key", timeout=.100, key="M")
        self.assertEqual(error.exception.request_id,self.remote.requests[0]["id"])
        self.assertEqual(len(self.remote.requests),1);self.assertEqual(len(fresh.requests),0)
        channel.close.assert_called_once();channel.invoke_subsystem.assert_not_called()

    def test_second_channel_failure_does_not_open_another_or_resubmit(self):
        self.remote.read_failure = EOFError("stale channel")
        fresh = FakeSFTP(self.clock);fresh.read_failure=TimeoutError("second failure")
        transport=self.recovery_transport(fresh)
        with self.assertRaises(client.SubmissionUncertain) as error:self.runner.request("key",timeout=.100,key="M")
        self.assertEqual(error.exception.request_id,self.remote.requests[0]["id"])
        transport.open_session.assert_called_once();self.assertEqual(len(self.remote.requests),1)

    def test_new_channel_receipt_still_checks_identity_and_response_size(self):
        for malformed in [json.dumps(dict(id='b'*32,ok=True,elapsedMs=1)).encode(),b'x'*(client.MAX_RESPONSE_BYTES+1)]:
            self.remote.read_failure=TimeoutError("stale channel")
            fresh=FakeSFTP(self.clock);transport=self.recovery_transport(fresh)
            self.remote.result_transform=lambda row:{**row,"id":"b"*32}
            original=fresh.open
            fresh.open=lambda path,mode:io.BytesIO(malformed)if mode=='rb'else original(path,mode)
            with self.assertRaises(client.SubmissionUncertain):self.runner.request("key",timeout=.100,key="M")
            transport.open_session.assert_called_once();self.runner.sftp=self.remote

    def test_permission_or_inactive_transport_does_not_trigger_new_channel(self):
        fresh=FakeSFTP(self.clock);transport=self.recovery_transport(fresh)
        self.remote.read_failure=PermissionError(errno.EACCES,"denied")
        with self.assertRaises(client.SubmissionUncertain):self.runner.request("status")
        transport.open_session.assert_not_called()
        transport.is_active.return_value=False;self.remote.read_failure=TimeoutError("closed transport")
        with self.assertRaises(client.SubmissionUncertain):self.runner.request("status")
        transport.open_session.assert_not_called()

    def test_new_channel_handshake_failure_keeps_same_request_unknown(self):
        self.remote.read_failure=TimeoutError("stale channel")
        fresh=FakeSFTP(self.clock);transport=self.recovery_transport(fresh)
        channel=transport.open_session.return_value
        channel.invoke_subsystem.side_effect=client.paramiko.SSHException("subsystem refused")
        with self.assertRaises(client.SubmissionUncertain) as error:self.runner.request("key",timeout=.100,key="M")
        self.assertEqual(error.exception.request_id,self.remote.requests[0]["id"])
        self.assertEqual(len(self.remote.requests),1);self.assertIs(self.runner.sftp,self.remote)
        channel.close.assert_called_once();self.sftp_factory.assert_not_called()

    def test_expired_new_channel_receipt_retains_id_without_reporting_success(self):
        self.remote.read_failure=TimeoutError("stale channel")
        fresh=FakeSFTP(self.clock);transport=self.recovery_transport(fresh)
        original=fresh.open
        def late(path,mode):
            response=original(path,mode)
            if mode=='rb':self.clock.now+=.101
            return response
        fresh.open=late
        with self.assertRaises(client.RequestTimeout) as error:self.runner.request("key",timeout=.100,key="M")
        self.assertEqual(error.exception.request_id,self.remote.requests[0]["id"])
        self.assertEqual(len(self.remote.requests),1);transport.open_session.assert_called_once()

    def test_wait_network_timeout_is_bounded_and_reset_for_next_upload(self):
        channel = MagicMock()
        self.remote.get_channel = lambda: channel
        self.remote.delay = .030
        row = self.runner.request("status", timeout=.050)
        settings = [call.args[0] for call in channel.settimeout.call_args_list]
        self.assertTrue(all(0 < seconds <= .05 for seconds in settings if seconds != self.runner.connect_timeout))
        self.assertEqual(settings[-1], self.runner.connect_timeout)
        self.assertTrue(row["ok"])

    def test_response_identity_status_and_elapsed_are_verified(self):
        for update in ({"id": "b" * 32}, {"ok": 1}, {"elapsedMs": -1}, {"elapsedMs": True}, {"elapsedMs": float("nan")}):
            with self.subTest(update=update):
                self.remote.result_transform = lambda row: {**row, **update}
                with self.assertRaises(client.SubmissionUncertain) as failure:
                    self.runner.request("status")
                request_id = failure.exception.request_id
                self.assertEqual(request_id, self.remote.requests[-1]["id"])
                with self.assertRaises(ValueError):
                    self.runner.result(request_id)

    def test_slow_connection_exhausts_budget_without_submitting_input(self):
        original = self.runner.connect
        def slow_connect():
            self.clock.now += .100
            return original()
        self.runner.connect = slow_connect
        with self.assertRaises(client.RequestTimeout):
            self.runner.request("key", timeout=.050, key="P")
        self.assertEqual(self.remote.requests, [])

    def test_expired_upload_never_activates_the_input_request(self):
        original = self.remote.open
        def slow_open(path, mode):
            result = original(path, mode)
            if mode == "wb":self.clock.now += .100
            return result
        self.remote.open = slow_open
        with self.assertRaises((client.RequestTimeout, client.SubmissionUncertain)):
            self.runner.request("key", timeout=.050, key="P")
        self.assertEqual(self.remote.requests, [])
        self.assertEqual(self.remote.renames, [])

    def test_result_arriving_after_deadline_keeps_id_and_is_not_reported_on_time(self):
        original = self.remote.open
        def slow_response(path, mode):
            result = original(path, mode)
            if mode == "rb":self.clock.now += .100
            return result
        self.remote.open = slow_response
        with self.assertRaises(client.RequestTimeout) as failure:
            self.runner.request("key", timeout=.050, key="P")
        self.assertEqual(len(self.remote.requests), 1)
        self.remote.open = original
        self.assertTrue(self.runner.result(failure.exception.request_id)["ok"])

    def test_capture_is_not_downloaded_implicitly(self):
        self.runner.request("capture")
        self.assertEqual(self.remote.downloads, [])

    def test_explicit_capture_confined_to_exact_owned_id(self):
        row = self.runner.request("capture")
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "native.png"
            self.runner.capture_download(row, destination)
            self.assertEqual(destination.read_bytes(), b"PNG fixture")
            self.assertEqual(self.remote.downloads[0][0], client.REMOTE_ROOT + "/captures/" + row["id"] + ".png")
            self.runner.capture_download({**row, "filename": "captures/" + row["filename"]}, destination)
            for filename in ("../secret.png", "captures/../secret.png", "C:/secret.png", "b" * 32 + ".png", row["filename"] + "/../secret"):
                with self.subTest(filename=filename), self.assertRaises(ValueError):
                    self.runner.capture_download({**row, "filename": filename}, destination)
            with self.assertRaises(ValueError):
                self.runner.capture_download({**row, "ok": False}, destination)
            self.assertEqual(len(self.remote.downloads), 2)

    def test_invalid_identity_payload_and_timeout_do_not_submit(self):
        for request_id in ("../x", "A" * 32, "a" * 31, None):
            with self.assertRaises(ValueError):
                self.runner.result(request_id)
        for timeout in (0, -1, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                self.runner.request("key", timeout=timeout)
        with self.assertRaises(ValueError):
            self.runner.request("key", id="a" * 32)
        with self.assertRaises(ValueError):
            self.runner.request("click", x=float("nan"))
        self.assertEqual(self.remote.requests, [])

    def test_close_is_once_and_does_not_reconnect(self):
        self.runner.close()
        self.runner.close()
        self.assertEqual(self.remote.closed, 1)
        with self.assertRaises(RuntimeError):
            self.runner.request("status")

    def test_benchmark_only_read_only_actions_and_separate_percentiles(self):
        self.remote.delay = .02
        summary = self.runner.benchmark(samples=20, action="ping")
        self.assertEqual(summary["samples"], 20)
        self.assertAlmostEqual(summary["client"]["p50Ms"], 20)
        self.assertAlmostEqual(summary["client"]["p95Ms"], 20)
        self.assertEqual(summary["worker"], {"p50Ms": 3, "p95Ms": 3})
        self.assertEqual({row["action"] for row in self.remote.requests}, {"ping"})
        for action in ("key", "capture", "launch"):
            with self.assertRaises(ValueError):
                self.runner.benchmark(action=action)
        for samples in (0, 201, True, 1.5):
            with self.assertRaises(ValueError):
                self.runner.benchmark(samples=samples)

    def test_ssh_config_host_identity_agent_and_strict_host_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config"
            config.write_text("Host protected\n HostName windows.test\n User tester\n Port 2222\n IdentityFile ~/.ssh/fixture\n")
            with patch.object(client.paramiko, "SSHClient") as factory:
                ssh = factory.return_value
                runner = client.DesktopRunner("protected", ssh_config=config, known_hosts=Path(directory) / "known_hosts")
                runner.connect();runner.connect()
                factory.assert_called_once()
                ssh.load_system_host_keys.assert_called_once()
                ssh.load_host_keys.assert_called_once()
                self.assertIsInstance(ssh.set_missing_host_key_policy.call_args.args[0], client.paramiko.RejectPolicy)
                kwargs = ssh.connect.call_args.kwargs
                self.assertEqual((kwargs["hostname"], kwargs["username"], kwargs["port"]), ("windows.test", "tester", 2222))
                self.assertTrue(kwargs["allow_agent"] and kwargs["look_for_keys"])
                self.assertEqual(kwargs["key_filename"], [str(Path.home() / ".ssh/fixture")])
                ssh.open_sftp.assert_called_once()
                runner.close();runner.close();ssh.close.assert_called_once()

    def test_unknown_host_failure_closes_connection_without_submission(self):
        with patch.object(client.paramiko, "SSHClient") as factory:
            factory.return_value.connect.side_effect = client.paramiko.SSHException("Unknown host")
            runner = client.DesktopRunner("unknown")
            with self.assertRaises(client.paramiko.SSHException):
                runner.request("key", key="P")
            factory.return_value.open_sftp.assert_not_called()
            factory.return_value.close.assert_called_once()


class ChannelRecoveryTests(unittest.TestCase):
    def test_actual_paramiko_subsystem_wait_is_woken_by_bounded_channel_close(self):
        transport=MagicMock();transport.is_active.return_value=True
        transport.get_exception.return_value=None
        channel=client.paramiko.Channel(1)
        channel.transport=transport;channel.active=True;channel.remote_chanid=7
        transport.open_session.return_value=channel
        runner=client.DesktopRunner(sftp=MagicMock())
        runner.ssh=MagicMock();runner.ssh.get_transport.return_value=transport
        previous=runner.sftp;started=time.monotonic()
        with self.assertRaises(client.paramiko.SSHException):
            runner._replace_result_channel('a'*32,started+.05)
        self.assertLess(time.monotonic()-started,.5)
        self.assertTrue(channel.closed);self.assertIs(runner.sftp,previous)
        transport.open_session.assert_called_once()


if __name__ == "__main__":
    unittest.main()

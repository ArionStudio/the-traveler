#!/usr/bin/env python3
"""Persistent SFTP control of the interactive Windows desktop worker.

Timeouts mean outcome unknown. Recover the same ID with result()/wait_result();
never repeat an input action merely because its response was delayed.
"""
import argparse
import errno
import json
import math
from pathlib import Path
import re
import threading
import time
import uuid

import paramiko

REMOTE_ROOT = "C:/WitcherMod/verification/desktop-runner-v1"
ID_PATTERN = re.compile(r"[0-9a-f]{32}\Z")
MAX_RESPONSE_BYTES = 1024 * 1024


class RequestTimeout(TimeoutError):
    def __init__(self, request_id):
        self.request_id = request_id
        super().__init__(f"Request {request_id} has no result yet; recover this ID, do not resend input")


class SubmissionUncertain(ConnectionError):
    def __init__(self, request_id):
        self.request_id = request_id
        super().__init__(f"Submission outcome unknown for {request_id}; recover this ID before any new input")


def validate_id(request_id):
    if not isinstance(request_id, str) or not ID_PATTERN.fullmatch(request_id):
        raise ValueError("Request ID must be 32 lowercase hexadecimal characters")
    return request_id


def positive_seconds(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value <= 0:
        raise ValueError("Timeout must be a positive finite number")
    return float(value)


def percentile(values, percentage):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * percentage / 100) - 1)]


class DesktopRunner:
    def __init__(self, host=None, *, username=None, port=None, remote_root=REMOTE_ROOT,
                 ssh_config=None, known_hosts=None, connect_timeout=10, sftp=None):
        self.host = host
        self.username = username
        self.port = port
        self.remote_root = remote_root.rstrip("/")
        self.ssh_config = Path(ssh_config).expanduser() if ssh_config else Path.home() / ".ssh/config"
        self.known_hosts = Path(known_hosts).expanduser() if known_hosts else None
        self.connect_timeout = positive_seconds(connect_timeout)
        self.sftp = sftp
        self.ssh = None
        self.proxy = None
        self.closed = False

    def connect(self):
        if self.closed:
            raise RuntimeError("Client is closed; create a new client to recover existing IDs")
        if self.sftp is not None:
            return self
        if not self.host:
            raise ValueError("SSH host is required")
        config = paramiko.SSHConfig()
        if self.ssh_config.exists():
            with self.ssh_config.open() as file:
                config.parse(file)
        options = config.lookup(self.host)
        ssh = paramiko.SSHClient()
        ssh.load_system_host_keys()
        if self.known_hosts:
            ssh.load_host_keys(str(self.known_hosts))
        ssh.set_missing_host_key_policy(paramiko.RejectPolicy())
        parameters = dict(hostname=options.get("hostname", self.host),
                          port=self.port if self.port is not None else int(options.get("port", 22)),
                          username=self.username or options.get("user"),
                          key_filename=options.get("identityfile"),
                          allow_agent=True, look_for_keys=True,
                          timeout=self.connect_timeout, banner_timeout=self.connect_timeout,
                          auth_timeout=self.connect_timeout)
        if options.get("proxycommand") not in (None, "none"):
            self.proxy = paramiko.ProxyCommand(options["proxycommand"])
            parameters["sock"] = self.proxy
        try:
            ssh.connect(**parameters)
            self.sftp = ssh.open_sftp()
            self.sftp.get_channel().settimeout(self.connect_timeout)
            self.ssh = ssh
        except Exception:
            ssh.close()
            if self.proxy:
                self.proxy.close()
                self.proxy = None
            raise
        return self

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            if self.sftp:
                self.sftp.close()
        finally:
            if self.ssh:
                self.ssh.close()
            if self.proxy:
                self.proxy.close()

    def __enter__(self):
        return self.connect()

    def __exit__(self, *_):
        self.close()

    def _path(self, area, name):
        return self.remote_root + "/" + area + "/" + name

    def result(self, request_id):
        """Read one immutable result; None means not available. Never submits."""
        validate_id(request_id)
        self.connect()
        try:
            with self.sftp.open(self._path("outbox", request_id + ".json"), "rb") as file:
                raw = file.read(MAX_RESPONSE_BYTES + 1)
        except OSError as error:
            if error.errno == errno.ENOENT:
                return None
            raise
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ValueError("Worker result exceeds the response limit")
        response = json.loads(raw)
        if not isinstance(response, dict) or response.get("id") != request_id or type(response.get("ok")) is not bool:
            raise ValueError("Worker result has invalid identity or status")
        elapsed = response.get("elapsedMs")
        if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) or not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("Worker result has invalid elapsedMs")
        return response

    def _replace_result_channel(self, request_id, deadline):
        """One fresh SFTP channel on the same authenticated transport, no jobs."""
        transport = self.ssh.get_transport() if self.ssh is not None else None
        if transport is None or not transport.is_active():
            return False
        def budget():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RequestTimeout(request_id)
            return min(self.connect_timeout, remaining)
        channel = transport.open_session(timeout=budget())
        watchdog = None
        adopted = False
        try:
            channel.settimeout(budget())
            # Paramiko 2.12 invoke_subsystem waits on an event without using the
            # channel timeout. Closing this new channel wakes that wait.
            watchdog = threading.Timer(budget(), channel.close)
            watchdog.daemon = True
            watchdog.start()
            channel.invoke_subsystem("sftp")
            fresh = paramiko.SFTPClient(channel)
            budget()
            old = self.sftp
            self.sftp = fresh
            adopted = True
            try:
                old.close()
            except (OSError, EOFError, paramiko.SSHException):
                pass
            return True
        finally:
            if watchdog is not None:
                watchdog.cancel()
            if not adopted:
                channel.close()

    def wait_result(self, request_id, timeout=15):
        """Wait for an existing ID; safe recovery after an uncertain timeout."""
        validate_id(request_id)
        deadline = time.monotonic() + positive_seconds(timeout)
        replaced_channel = False
        while True:
            self.connect()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RequestTimeout(request_id)
            channel = self.sftp.get_channel() if hasattr(self.sftp, "get_channel") else None
            try:
                if channel:
                    channel.settimeout(min(self.connect_timeout, remaining))
                try:
                    response = self.result(request_id)
                except (OSError, EOFError, paramiko.SSHException) as error:
                    # Windows SFTP sometimes reports its generic status while
                    # the immutable result is becoming available. Retry only
                    # this read, with the same ID and unchanged deadline.
                    if type(error) is OSError and error.errno is None and error.args == ("Failure",):
                        response = None
                    elif (not replaced_channel and
                          (isinstance(error, (TimeoutError, EOFError, paramiko.SSHException)) or
                           isinstance(error, OSError) and error.errno in
                           (errno.ECONNRESET, errno.EPIPE, errno.ENOTCONN, errno.ETIMEDOUT))):
                        replaced_channel = True
                        if not self._replace_result_channel(request_id, deadline):
                            raise
                        response = None
                    else:
                        raise
            finally:
                if channel:
                    channel.settimeout(self.connect_timeout)
            if time.monotonic() >= deadline:
                raise RequestTimeout(request_id)
            if response is not None:
                return response
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RequestTimeout(request_id)
            time.sleep(min(0.020, remaining))

    def request(self, action, timeout=15, **data):
        if not isinstance(action, str) or not action or len(action) > 64:
            raise ValueError("Action must be a nonempty string of at most 64 characters")
        if "id" in data or "action" in data:
            raise ValueError("Request identity and action cannot be overridden")
        timeout = positive_seconds(timeout)
        request_id = uuid.uuid4().hex
        payload = json.dumps({"id": request_id, "action": action, **data}, ensure_ascii=False, allow_nan=False).encode("utf-8")
        started = time.monotonic()
        deadline = started + timeout
        connection_timeout = self.connect_timeout
        try:
            self.connect_timeout = min(connection_timeout, timeout)
            self.connect()
        finally:
            self.connect_timeout = connection_timeout
        channel = self.sftp.get_channel() if hasattr(self.sftp, "get_channel") else None
        def budget():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RequestTimeout(request_id)
            if channel:
                channel.settimeout(min(connection_timeout, remaining))
            return remaining
        budget()
        temporary = self._path("inbox", request_id + ".tmp")
        # The worker sees only final .json names. No partial request is eligible.
        try:
            with self.sftp.open(temporary, "wb") as file:
                budget()
                file.write(payload)
            budget()
            self.sftp.rename(temporary, self._path("inbox", request_id + ".json"))
        except RequestTimeout:
            raise
        except Exception as error:
            raise SubmissionUncertain(request_id) from error
        finally:
            if channel:
                channel.settimeout(connection_timeout)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RequestTimeout(request_id)
        try:
            response = self.wait_result(request_id, remaining)
        except RequestTimeout:
            raise
        except (OSError, EOFError, paramiko.SSHException, ValueError, TypeError) as error:
            raise SubmissionUncertain(request_id) from error
        return {**response, "clientElapsedMs": (time.monotonic() - started) * 1000}

    def capture_download(self, response, local_path):
        """Explicit download of this successful request's owned capture only."""
        if not isinstance(response, dict) or response.get("ok") is not True:
            raise ValueError("A successful capture result is required")
        request_id = validate_id(response.get("id"))
        filename = response.get("filename")
        if filename not in (request_id + ".png", "captures/" + request_id + ".png"):
            raise ValueError("Capture filename must refer to this request's captures/<id>.png")
        self.connect()
        self.sftp.get(self._path("captures", request_id + ".png"), str(local_path))
        return Path(local_path)

    def benchmark(self, samples=20, action="status", timeout=15):
        """Measure transport versus worker time using read-only status/ping."""
        if type(samples) is not int or not 1 <= samples <= 200:
            raise ValueError("Samples must be an integer between 1 and 200")
        if action not in ("status", "ping"):
            raise ValueError("Benchmark action must be status or ping")
        results = [self.request(action, timeout) for _ in range(samples)]
        if not all(row["ok"] for row in results):
            raise RuntimeError("Worker rejected a benchmark request")
        return {"action": action, "samples": samples,
                "client": {"p50Ms": percentile([r["clientElapsedMs"] for r in results], 50),
                           "p95Ms": percentile([r["clientElapsedMs"] for r in results], 95)},
                "worker": {"p50Ms": percentile([r["elapsedMs"] for r in results], 50),
                           "p95Ms": percentile([r["elapsedMs"] for r in results], 95)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="SSH hostname or ~/.ssh/config alias")
    parser.add_argument("action", help="Worker action, result, benchmark, or run")
    parser.add_argument("--data", default="{}", help="JSON request fields; run accepts an array of requests")
    parser.add_argument("--id", help="Existing request ID for result recovery")
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--download", type=Path, help="Explicit capture destination")
    parser.add_argument("--known-hosts", type=Path)
    parser.add_argument("--remote-root", default=REMOTE_ROOT)
    args = parser.parse_args()
    try:
        with DesktopRunner(args.host, known_hosts=args.known_hosts, remote_root=args.remote_root) as runner:
            if args.action == "result":
                output = runner.wait_result(args.id, args.timeout)
            elif args.action == "benchmark":
                output = runner.benchmark(args.samples, timeout=args.timeout)
            elif args.action == "run":
                sequence = json.loads(args.data)
                if not isinstance(sequence, list):
                    raise ValueError("Run data must be a JSON array")
                output = []
                for command in sequence:
                    if not isinstance(command, dict) or not isinstance(command.get("action"), str):
                        raise ValueError("Each sequence item requires an action")
                    response = runner.request(timeout=args.timeout, **command)
                    output.append(response)
                    if not response["ok"]:
                        break
            else:
                data = json.loads(args.data)
                if not isinstance(data, dict):
                    raise ValueError("Request data must be a JSON object")
                output = runner.request(args.action, args.timeout, **data)
            if args.download:
                if not isinstance(output, dict):
                    raise ValueError("Download requires one capture result")
                runner.capture_download(output, args.download)
            print(json.dumps(output, ensure_ascii=False))
            successful = all(row["ok"] for row in output) if isinstance(output, list) else output.get("ok", True)
            return 0 if successful else 1
    except (RequestTimeout, SubmissionUncertain) as error:
        print(json.dumps({"ok": False, "outcome": "unknown", "id": error.request_id, "error": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Guarded lifecycle of the isolated REDkit clone, not gameplay smoke proof."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import time

from client import DesktopRunner, RequestTimeout, SubmissionUncertain, positive_seconds, validate_id

PROJECT = "C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/traveler_automation.w3edit"
FIXTURE = "C:/WitcherMod/verification/desktop-runner-v1/baseline/gamesaves/AutoSave_11eed1_7ea49800_4ee2eca.sav"
EDITOR_LOG = "C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit/bin/editor.log"
CLONE = "traveler_automation"
CLOSE_GAME = 34149
CLOSE_TITLE = "Are you certain you wish to proceed? The game will be closed."
CLOSE_BODY = "Do you wish to close the current game?"
TOOLBAR_RECT = (-8, -8, 2568, 1400)
LOAD_BUTTON = (706, 95)
LOAD_TOOLTIP = "Load a saved game"
PROJECT_DIALOG = "Select a file"
SAVE_DIALOG = "Load a game"
MAX_LOAD_SECONDS = 600
READ_ONLY_ACTIONS = frozenset(("ping", "status", "windows", "capture", "winappCapture", "menus", "inspect", "focused", "keymap"))


class LifecycleError(RuntimeError):
    pass


def utc_now():
    return datetime.now(timezone.utc)


def parse_not_after(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset().total_seconds() != 0:
        raise ValueError("Authorization deadline must be an explicit UTC datetime")
    return value.astimezone(timezone.utc)


def utc_text(value):
    return value.isoformat().replace("+00:00", "Z")


def identity(row):
    if type(row.get("pid")) is not int or row["pid"] <= 0 or not row.get("startedUtc"):
        raise LifecycleError("Invalid process identity")
    return row["pid"], row["startedUtc"]


def same_process(row, owner):
    return row.get("pid") == owner.get("pid") and row.get("startedUtc") == owner.get("startedUtc")


def validate_session(session):
    if not isinstance(session, dict):
        raise LifecycleError("Invalid recorded lifecycle session")
    identity(session)
    if (session.get("project") != PROJECT or session.get("fixture") != FIXTURE or
            session.get("state") not in ("launched", "project_open", "fixture_load_started", "fixture_loaded", "game_close_started", "game_closed", "closed")):
        raise LifecycleError("Recorded session does not own the isolated lifecycle resources")


def window_state(row):
    title = row.get("title", "")
    if title == "Welcome":
        return "welcome"
    if "The Witcher 3 REDkit" in title:
        project = title.split(" - ", 1)[0]
        if project.replace("*", "").strip() != CLONE:
            return "personal_project"
        return "unsaved" if "*" in project else "clone"
    return "other"


def owned_main(rows, owner, allow_welcome=False):
    matches = [row for row in rows if same_process(row, owner) and
               window_state(row) in (("clone", "welcome") if allow_welcome else ("clone",))]
    unsafe = [row for row in rows if same_process(row, owner) and window_state(row) in ("unsaved", "personal_project")]
    if unsafe:
        raise LifecycleError("Refusing personal project or unsaved editor")
    if len(matches) > 1:
        raise LifecycleError("Owned main window is ambiguous")
    return matches[0] if matches else None


def editor_processes(status):
    if "editorProcesses" not in status or not isinstance(status["editorProcesses"], list):
        raise LifecycleError("Worker status must include editorProcesses; visible windows do not prove exit")
    return status["editorProcesses"]


def one_control(controls, predicate, description):
    matches = [row for row in controls if predicate(row)]
    if len(matches) != 1:
        raise LifecycleError(description + " is absent or ambiguous")
    return matches[0]


def file_edit(controls):
    return one_control(controls, lambda row: row.get("type") == "ControlType.Edit" and
                       (row.get("id") == "1148" or row.get("name") in ("File name:", "File name")) and
                       type(row.get("nativeHandle")) is int and row["nativeHandle"] > 0 and
                       row.get("isPassword") is False and row.get("readOnly") is False and
                       isinstance(row.get("value"), str), "Writable native filename edit")


def available_file_edit(controls):
    candidates = [row for row in controls if row.get("type") == "ControlType.Edit" and
                  (row.get("id") == "1148" or row.get("name") in ("File name:", "File name"))]
    if len(candidates) > 1:
        raise LifecycleError("UIA filename edit is ambiguous")
    if not candidates:
        return None
    row = candidates[0]
    if row.get("isPassword") is True or row.get("readOnly") is True:
        raise LifecycleError("UIA filename edit is protected")
    if not isinstance(row.get("value"), str) or row.get("readOnly") is None:
        return None
    return file_edit(controls)


def control_point(control, window):
    x, y, width, height = control["rect"]
    left, top, right, bottom = window["rect"]
    cx, cy = x + width / 2, y + height / 2
    if width <= 0 or height <= 0 or not left <= cx < right or not top <= cy < bottom:
        raise LifecycleError("Control bounds lie outside the owned window")
    return int(cx - left), int(cy - top)


def close_confirmation(controls):
    names = [row.get("name") for row in controls]
    if CLOSE_BODY not in names or "Yes" not in names or "No" not in names:
        raise LifecycleError("Unrecognized close-game confirmation; no response sent")
    windows = [row.get("name") for row in controls if row.get("type") == "ControlType.Window"]
    if any(name not in (CLOSE_TITLE,) for name in windows):
        raise LifecycleError("Unexpected modal while confirming game closure")
    return one_control(controls, lambda row: row.get("name") == "Yes", "Close confirmation Yes")


def has_menu(rows, command):
    return any(row.get("command") == command or has_menu(row.get("children", []), command) for row in rows)


def load_evidence(lines):
    """Ordered, fresh native load evidence; general startup is insufficient."""
    saw_fixture = saw_started = False
    for line in lines:
        if PureWindowsPath(FIXTURE).name.casefold() in line.casefold() and "[GameSave]" in line:
            saw_fixture = True
        elif saw_fixture and "[Engine] Game started" in line:
            saw_started = True
        elif saw_started and "NoSave unlock 'LoadingScreen'. Lock count: 0" in line:
            return True
    return False


def ready_evidence(lines):
    """Latest healthy, paused native receipt; lock-only presence is insufficient."""
    ready = False
    for line in lines:
        if "ProcessUnconscious" in line or "NoSave lock 'player_death'" in line or "NoSave lock 'LoadingScreen'" in line:
            ready = False
        if "TRAVELER_TEST|" in line:
            fields = dict(part.split("=", 1) for part in line.split("TRAVELER_TEST|", 1)[1].strip().split("|") if "=" in part)
            ready = fields.get("operation") in ("begin", "status") and all(
                fields.get(key) == value for key, value in
                (("ready_schema", "2"), ("error", "0"), ("game", "true"), ("player", "true"), ("world", "true"), ("ready", "true"), ("lock_owned", "true"), ("saves_locked", "true"),
                 ("alive", "true"), ("loading", "false"), ("fading", "false"), ("blackscreen", "false"),
                 ("blackscreen_requested", "false"), ("pause_owned", "true"), ("pause_active", "true")))
    return ready


class LoadProgress:
    """Advance once per observed native milestone, never on ordinary log spam."""
    def __init__(self):
        self.stage = 0
        self.fixture = self.started = False

    def update(self, lines):
        previous = self.stage
        for line in lines:
            if "NoSave lock 'LoadingScreen'" in line and self.stage < 1:
                self.stage = 1
            if PureWindowsPath(FIXTURE).name.casefold() in line.casefold() and "[GameSave]" in line:
                self.fixture = True
                self.stage = max(self.stage, 2)
            if self.fixture and "[Engine] Game started" in line:
                self.started = True
                self.stage = max(self.stage, 3)
            if self.started and "StartGame_WaitForPlayer" in line:
                self.stage = max(self.stage, 4)
            if self.started and "NoSave unlock 'LoadingScreen'. Lock count: 0" in line:
                self.stage = 5
        return self.stage > previous


class FreshLog:
    CONSOLE_CURSOR_PROTOCOL = "traveler.console.byte-cursor.v1"
    READ_BUDGET = 262144
    READ_BLOCK = 32768

    def __init__(self, runner, path=EDITOR_LOG):
        self.runner, self.path = runner, path
        self.offset = 0
        self.head = None
        self.head_length = 0
        self.partial = b""
        self.generation = 0

    def checkpoint(self):
        with self.runner.sftp.open(self.path, "rb") as file:
            offset = file.stat().st_size
            head_length = min(offset, 128)
            head = self._header(file, head_length)
        self.offset, self.head_length, self.head = offset, head_length, head
        self.partial = b""

    @staticmethod
    def _header(file, length):
        file.seek(0)
        data = file.read(length)
        if not isinstance(data, bytes) or len(data) != length:
            raise LifecycleError("Incomplete native log header read")
        return hashlib.sha256(data).digest()

    @classmethod
    def _payload(cls, file, offset, length):
        if not length:
            return b""
        # Paramiko 2.12 schedules the complete readv batch before yielding data.
        # Eight 32 KiB requests bound prefetch without depending on newer kwargs.
        chunks = [(pos, min(cls.READ_BLOCK, offset + length - pos))
                  for pos in range(offset, offset + length, cls.READ_BLOCK)]
        if callable(getattr(file, "readv", None)):
            blocks = iter(file.readv(chunks))
            data = []
            for _, expected in chunks:
                try:
                    block = next(blocks)
                except StopIteration as error:
                    raise LifecycleError("Incomplete native log readv") from error
                if not isinstance(block, bytes) or len(block) != expected:
                    raise LifecycleError("Incomplete native log readv block")
                data.append(block)
            try:
                next(blocks)
            except StopIteration:
                return b"".join(data)
            raise LifecycleError("Unexpected native log readv block")
        # In-memory test/embedded transports may lack readv; never retry a
        # failed native readv through this compatibility path.
        file.seek(offset)
        data = file.read(length)
        if not isinstance(data, bytes) or len(data) != length:
            raise LifecycleError("Incomplete native log payload read")
        return data

    def read(self):
        offset, head, head_length = self.offset, self.head, self.head_length
        partial, generation = self.partial, self.generation
        with self.runner.sftp.open(self.path, "rb") as file:
            size = file.stat().st_size
            if size < offset or self._header(file, head_length) != head:
                generation += 1
                offset, partial = 0, b""
                head_length = min(size, 128)
                head = self._header(file, head_length)
            data = self._payload(file, offset, min(self.READ_BUDGET, max(0, size - offset)))
        if data:
            # Reopen the path: readv may cache the first block of a rotated log,
            # so rereading its header through that handle could return old bytes.
            # Growth is valid; truncation/header replacement during transfer is
            # uncertain and leaves every accepted cursor field untouched.
            with self.runner.sftp.open(self.path, "rb") as current:
                if current.stat().st_size < size or self._header(current, head_length) != head:
                    raise LifecycleError("Native log changed during pipelined read")
        rows = (partial + data).split(b"\n") if data else []
        partial = rows.pop() if data else partial
        self.offset, self.head, self.head_length = offset + len(data), head, head_length
        self.partial, self.generation = partial, generation
        return [line.decode("utf-8", "replace").rstrip("\r") for line in rows]


class Lifecycle:
    def __init__(self, runner, evidence_dir, *, exclusive_desktop=False, log=None, not_after=None, save_cache_dir=None):
        self.runner = runner
        self.directory = Path(evidence_dir)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.save_cache_dir=Path(save_cache_dir) if save_cache_dir is not None else Path('/mnt/data/user/agent-state/the-traveler/save-cache-v1')
        self.session_path = self.directory / "session.json"
        self.session = json.loads(self.session_path.read_text()) if self.session_path.exists() else None
        if self.session is not None:
            validate_session(self.session)
        supplied = parse_not_after(not_after)
        stored = parse_not_after(self.session.get("notAfterUtc")) if self.session else None
        self.not_after = min(supplied, stored) if supplied and stored else (supplied or stored)
        self.exclusive = exclusive_desktop
        self.log = log or FreshLog(runner)
        self.deadline = None
        self.sequence = 0
        self.lines = []
        self.load_hard_deadline = None
        self.load_idle_seconds = 180
        if self.session and self.not_after:
            self.persist()

    def record(self, kind, value):
        self.sequence += 1
        target = self.directory / f"{time.time_ns()}-{self.sequence:04d}-{kind}.json"
        target.write_text(json.dumps(value, ensure_ascii=False, indent=2))

    def persist(self):
        if self.session and self.not_after:
            self.session["notAfterUtc"] = utc_text(self.not_after)
        temporary = self.session_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.session, indent=2))
        temporary.replace(self.session_path)

    def remaining(self):
        seconds = self.deadline - time.monotonic()
        if seconds <= 0:
            raise LifecycleError("Lifecycle deadline exceeded; state requires reconciliation")
        return seconds

    def request(self, action, **data):
        mutating = action not in READ_ONLY_ACTIONS and not (action == "nativeFilename" and "value" not in data)
        if mutating and self.not_after:
            if utc_now() >= self.not_after:
                raise LifecycleError("Desktop mutation authorization has expired; read-only reconciliation remains available")
            data["notAfterUtc"] = utc_text(self.not_after)
        try:
            # The first native UIA tree read after opening the copied project
            # has taken 25 seconds. Give that read room without lengthening
            # input requests or exceeding the operation's existing deadline.
            request_limit = 45 if action == "inspect" else 15
            response = self.runner.request(action, timeout=min(request_limit, self.remaining()), **data)
            self.record(action, response)
        except (RequestTimeout, SubmissionUncertain) as error:
            self.record("unknown-request", {"action": action, "id": error.request_id, "outcome": "unknown"})
            raise LifecycleError("Request outcome unknown; recover ID " + error.request_id) from error
        if not response.get("ok"):
            raise LifecycleError("Worker rejected " + action + ": " + str(response.get("error", "unknown error")))
        self.remaining()
        return response

    def remote_io(self, operation, *args):
        seconds = self.remaining()
        channel = self.runner.sftp.get_channel() if hasattr(self.runner.sftp, "get_channel") else None
        default_timeout = getattr(self.runner, "connect_timeout", 10)
        try:
            if channel:
                channel.settimeout(min(default_timeout, seconds))
            result = operation(*args)
        finally:
            if channel:
                channel.settimeout(default_timeout)
        self.remaining()
        return result

    def status(self, timeout=15):
        self.deadline = time.monotonic() + positive_seconds(timeout)
        result = self.request("status")
        result["ownedSession"] = self.session
        result["smokeVerified"] = False
        return result

    def observe(self):
        status = self.request("status")
        if self.session and not any(same_process(row, self.session) for row in editor_processes(status)):
            raise LifecycleError("Owned editor exited or PID/start time changed")
        return status

    def reject_unexpected_modal(self, status, allowed_dialogs=()):
        if not self.session:
            return
        rows = [row for row in status["windows"] if same_process(row, self.session)]
        mains = [row for row in rows if window_state(row) in ("welcome", "clone", "unsaved", "personal_project")]
        for row in rows:
            title = row.get("title", "")
            blocked_foreground = (any(not main.get("enabled") for main in mains) and
                                  row.get("hwnd") == status.get("foreground") and title and
                                  window_state(row) == "other" and title not in ("Asset Browser", "AssetBrowser"))
            if title not in allowed_dialogs and (title in ("Error", "Warning") or blocked_foreground):
                self.record("unexpected-modal", {"window": row, "automaticAnswerSent": False})
                raise LifecycleError("Unexpected owned modal: " + title + "; no automatic answer sent")

    def wait(self, predicate, *, allowed_dialogs=()):
        while True:
            self.remaining()
            status = self.observe()
            self.reject_unexpected_modal(status, allowed_dialogs)
            result = predicate(status)
            self.reject_unexpected_modal(status, allowed_dialogs)
            if result is not None:
                return result
            time.sleep(min(.25, self.remaining()))

    def inspect(self, window):
        return self.request("inspect", **self.target(window))["controls"]

    def target(self, window):
        if not self.session or not same_process(window, self.session):
            raise LifecycleError("Window is not owned by this lifecycle session")
        identity(window)
        return {key: window[key] for key in ("pid", "startedUtc", "hwnd")}

    def mutate(self, action, window, **data):
        if not self.exclusive:
            raise LifecycleError("An explicit exclusive desktop lease is required for UI mutation")
        status = self.observe()
        current = one_control(status["windows"], lambda row: same_process(row, window) and row.get("hwnd") == window["hwnd"], "Current target window")
        if not current.get("enabled") or status.get("foreground") != current["hwnd"]:
            raise LifecycleError("Desktop lease lost or target disabled; no refocus or retry")
        if action == "click" and current.get("rect") != window.get("rect"):
            raise LifecycleError("Target geometry changed; coordinates require fresh inspection")
        if window_state(current) in ("personal_project", "unsaved"):
            raise LifecycleError("Refusing personal project or unsaved editor")
        return self.request(action, **self.target(current), requireForeground=True, **data)

    def click_control(self, window, control):
        x, y = control_point(control, window)
        return self.mutate("click", window, x=x, y=y)

    def _acquire_boundary_focus(self, window, required_state, expected_window, attempt_key, *, owned_foreground_only=False, foreground_title=None):
        if (not self.exclusive or not self.session or self.session.get("state") != required_state or
                self.session.get(attempt_key)):
            raise LifecycleError("Boundary focus requires fresh recorded state and exclusive desktop lease")
        status = self.observe()
        current = owned_main(status["windows"], self.session, allow_welcome=expected_window == "welcome")
        if (not current or current.get("hwnd") != window.get("hwnd") or
                window_state(current) != expected_window or not current.get("enabled")):
            raise LifecycleError("Boundary focus target is not the enabled owned expected window")
        extra = {}
        if owned_foreground_only:
            if not any(same_process(row, self.session) and row.get("hwnd") == status.get("foreground") and
                       (foreground_title is None or row.get("title") == foreground_title) for row in status["windows"]):
                raise LifecycleError("Desktop lease lost to another app; no project-transition refocus")
            extra["expectedForeground"] = status["foreground"]
        self.session[attempt_key] = True
        self.persist()
        response = self.request("focus", **self.target(current), **extra)
        if response.get("foreground") != current["hwnd"]:
            raise LifecycleError("Boundary focus receipt did not identify the owned target window")
        status = self.observe()
        focused = owned_main(status["windows"], self.session, allow_welcome=expected_window == "welcome")
        if (not focused or focused.get("hwnd") != current["hwnd"] or window_state(focused) != expected_window or
                not focused.get("enabled") or status.get("foreground") != focused["hwnd"]):
            raise LifecycleError("Desktop lease lost after boundary focus; no refocus or retry")
        return focused

    def _acquire_startup_focus(self, window):
        return self._acquire_boundary_focus(window, "launched", "welcome", "startupFocusAttempted")

    def _project_transition_focus(self, window):
        status = self.observe()
        current = owned_main(status["windows"], self.session)
        if not current or current.get("hwnd") != window.get("hwnd") or not current.get("enabled"):
            raise LifecycleError("Owned project is unavailable or blocked")
        if status.get("foreground") == current["hwnd"]:
            return current
        if not any(same_process(row,self.session) and row.get("hwnd") == status.get("foreground") and
                   row.get("title") == "Asset Browser" for row in status["windows"]):
            raise LifecycleError("Desktop lease lost to another app or unrecognized sibling; no project-transition refocus")
        return self._acquire_boundary_focus(current, "project_open", "clone", "projectFocusAttempted", owned_foreground_only=True, foreground_title="Asset Browser")

    def file_dialog(self, expected_title):
        if expected_title not in (PROJECT_DIALOG, SAVE_DIALOG):
            raise LifecycleError("Unrecognized file-dialog stage")
        def find(status):
            rows = [row for row in status["windows"] if same_process(row, self.session) and
                    row.get("title") == expected_title]
            if len(rows) > 1:
                raise LifecycleError("File dialog is ambiguous")
            return rows[0] if rows else None
        return self.wait(find, allowed_dialogs=(expected_title,))

    def open_file(self, window, path):
        if window.get("title") not in (PROJECT_DIALOG, SAVE_DIALOG):
            raise LifecycleError("Exact observed file dialog required")
        controls = self.inspect(window)
        edit = available_file_edit(controls)
        native_path = str(PureWindowsPath(path))
        if edit is not None:
            self.mutate("setValue", window, childHwnd=edit["nativeHandle"], value=native_path)
            controls = self.inspect(window)
            if file_edit(controls)["value"].casefold() != native_path.casefold():
                raise LifecycleError("Filename readback did not match isolated resource")
        else:
            response = self.mutate("nativeFilename", window, expectedTitle=window["title"], value=native_path)
            if (response.get("filenameValueSet") is not True or response.get("filenameValue") != native_path or
                    type(response.get("filenameHwnd")) is not int or response["filenameHwnd"] <= 0 or
                    response.get("filenameClass") != "Edit" or response.get("filenameControlId") != 1148 or
                    response.get("filenameDialogTitle") != window["title"]):
                raise LifecycleError("Native filename readback or control identity did not match")
            controls = self.inspect(window)
        button = one_control(controls, lambda row: row.get("name") in ("Open", "&Open"), "File dialog Open")
        self.click_control(window, button)

    def capture_window(self, window):
        status = self.observe()
        current = one_control(status["windows"], lambda row: same_process(row, window) and row.get("hwnd") == window.get("hwnd"), "Owned capture target")
        screen = current.get("enabled") and current.get("minimized") is False and status.get("foreground") == current["hwnd"]
        result = self.request("capture" if screen else "winappCapture", **self.target(current))
        after = self.observe()
        one_control(after["windows"], lambda row: same_process(row, current) and row.get("hwnd") == current["hwnd"], "Capture target after request")
        if screen and (result.get("foreground") != current["hwnd"] or after.get("foreground") != current["hwnd"]):
            raise LifecycleError("Screen capture foreground changed; pixels require reconciliation")
        target = self.directory / (validate_id(result.get("id")) + ".png")
        self.remote_io(self.runner.capture_download, result, target)
        return {"file": str(target), "captureMode": result.get("captureMode"), "targetPixelsVerified": False,
                "visualStateVerified": False, "visualPending": True}

    def capture(self, timeout=15):
        self.deadline = time.monotonic() + positive_seconds(timeout)
        if not self.session:
            raise LifecycleError("No recorded owned session")
        window = owned_main(self.observe()["windows"], self.session, allow_welcome=True)
        if not window:
            raise LifecycleError("Owned main window absent")
        return self.capture_window(window)

    def start(self, timeout=180):
        self._loading_deadlines(timeout)
        if not self.exclusive:
            raise LifecycleError("Start requires an explicit exclusive desktop lease")
        status = self.request("status")
        if editor_processes(status):
            raise LifecycleError("Editor already exists; reconcile it instead of launching another")
        for path in (PROJECT, FIXTURE):
            self.remote_io(self.runner.sftp.stat, path)
        from save_snapshot import capture as snapshot_saves
        snapshot=snapshot_saves(self)
        self.record('save-snapshot-before-launch',snapshot)
        # A new editor appearing during backup also blocks this launch.
        if editor_processes(self.request('status')):
            raise LifecycleError('Editor appeared during prelaunch save backup; launch withheld')
        self.remote_io(self.log.checkpoint)
        launch = self.request("launch")
        launched_pid = launch.get("launchedPid")
        if type(launched_pid) is not int or launched_pid <= 0:
            raise LifecycleError("Worker launch did not identify the new process")
        def welcome(status):
            processes = [row for row in editor_processes(status) if row.get("pid") == launched_pid]
            if len(processes) == 1 and self.session is None:
                pid, started = identity(processes[0])
                self.session = {"pid": pid, "startedUtc": started, "project": PROJECT, "fixture": FIXTURE, "state": "launched",
                                'saveSnapshot':snapshot['manifestPath']}
                self.persist()
            if self.session:
                return owned_main(status["windows"], self.session, allow_welcome=True)
            return None
        self.session = None
        window = self.wait(welcome)
        if window_state(window) != "welcome":
            raise LifecycleError("Launch did not reach Welcome; no automatic project replacement")
        window = self._acquire_startup_focus(window)
        controls = self.inspect(window)
        picker = one_control(controls, lambda row: row.get("name") == "m_filePickerOpenProject", "Existing-project Browse")
        self.click_control(window, picker)
        self.open_file(self.file_dialog(PROJECT_DIALOG), PROJECT)
        main = self.wait(lambda status: owned_main(status["windows"], self.session))
        self.session["state"] = "project_open"
        self.persist()
        main = self._project_transition_focus(main)
        return self._load_fixture(main, "start-complete")

    def resume(self, timeout=180, *, before_fixture_load=None):
        self._loading_deadlines(timeout)
        if not self.exclusive or not self.session or self.session.get("state") != "project_open":
            raise LifecycleError("Resume requires recorded project_open session and explicit exclusive desktop lease")
        validate_session(self.session)
        if self.session.get("beforeFixtureLoadRequired") and before_fixture_load is None:
            raise LifecycleError("Previously required before-fixture verification callback must be supplied")
        main = owned_main(self.observe()["windows"], self.session)
        if not main or not main.get("enabled"):
            raise LifecycleError("Owned project is unavailable or blocked")
        main = self._acquire_boundary_focus(main, "project_open", "clone", "resumeFocusAttempted")
        if before_fixture_load is not None:
            before_fixture_load(self)
        return self._load_fixture(main, "resume-complete")

    def _loading_deadlines(self, timeout):
        seconds = positive_seconds(timeout)
        now = time.monotonic()
        self.deadline = now + min(seconds, MAX_LOAD_SECONDS)
        self.load_hard_deadline = now + MAX_LOAD_SECONDS
        self.load_idle_seconds = min(seconds, 180)

    def discover_load_button(self, main, controls):
        buttons = [row for row in controls if row.get("type") == "ControlType.Button" and
                   row.get("name", "").casefold() in ("load saved game", "load a saved game")]
        if len(buttons) > 1:
            raise LifecycleError("Load-saved-game control ambiguous")
        if buttons:
            return control_point(buttons[0], main)
        anchor = one_control(controls, lambda row: row.get("id") == "-31269", "Native game-resource toolbar anchor")
        control_point(anchor, main)
        ax, ay, width, height = anchor["rect"]
        left, top, right, bottom = main["rect"]
        px, py = ax + width + 94 * (width / 108), ay + height / 2
        x, y = int(px - left + .5), int(py - top)
        if not 0 <= x < right - left or not 0 <= y < bottom - top:
            raise LifecycleError("Derived load candidate lies outside the owned window")
        self.mutate("hover", main, x=x, y=y)
        def tooltip(status):
            current = one_control(status["windows"], lambda row: same_process(row, main) and row.get("hwnd") == main["hwnd"], "Toolbar target")
            if current.get("rect") != main.get("rect") or status.get("foreground") != main["hwnd"]:
                raise LifecycleError("Toolbar geometry or foreground changed during hover")
            candidates = []
            for row in status["windows"]:
                if not same_process(row, self.session) or row.get("title") or not row.get("enabled"):
                    continue
                tx, ty, tr, tb = row["rect"]
                if not (0 < tr-tx <= 600 and 0 < tb-ty <= 120 and
                        abs(tx-px) <= max(64, width) and 0 <= ty-py <= max(80, height*4)):
                    continue
                named = [control for control in self.inspect(row) if control.get("name") == LOAD_TOOLTIP and
                         control.get("nativeHandle") == row["hwnd"]]
                if named:
                    one_control(named, lambda control: True, "Owned load tooltip")
                    candidates.append(row)
            if len(candidates) > 1:
                raise LifecycleError("Owned load tooltip is ambiguous")
            if candidates:
                self.record("load-toolbar-proof", {"anchor": anchor, "candidateRelative": [x,y],
                                                    "tooltip": candidates[0], "tooltipName": LOAD_TOOLTIP})
                return (x,y)
            return None
        return self.wait(tooltip)

    def _load_fixture(self, main, completion_kind):
        if self.session.get("createdSaveLoadSHA256"):
            raise LifecycleError("Bound created-save loader required; baseline fallback forbidden")
        if not self.exclusive or self.session.get("state") != "project_open":
            raise LifecycleError("Fixture load requires owned project_open session and desktop lease")
        self.remote_io(self.runner.sftp.stat, FIXTURE)
        self.capture_window(main)
        controls = self.inspect(main)
        focus_attempted = self.session.get("projectFocusAttempted",False)
        current = self._project_transition_focus(main)
        if (current.get("rect") != main.get("rect") or
                (not focus_attempted and self.session.get("projectFocusAttempted",False))):
            controls = self.inspect(current)
        main = current
        load_point = self.discover_load_button(main, controls)
        self.remote_io(self.log.checkpoint)
        self.lines = []
        log_generation = getattr(self.log, "generation", 0)
        progress = LoadProgress()
        self.session["state"] = "fixture_load_started"
        self.persist()
        self.mutate("click", main, x=load_point[0], y=load_point[1])
        self.open_file(self.file_dialog(SAVE_DIALOG), FIXTURE)
        def loaded(status):
            nonlocal log_generation, progress
            main = owned_main(status["windows"], self.session)
            fresh = self.remote_io(self.log.read)
            generation = getattr(self.log, "generation", 0)
            if generation != log_generation:
                self.lines = []
                log_generation = generation
                progress = LoadProgress()
            if fresh:
                with (self.directory / "fresh-load.log").open("a") as file:
                    file.write("\n".join(fresh) + "\n")
                self.lines.extend(fresh)
                if progress.update(fresh):
                    self.deadline = min(self.load_hard_deadline, max(self.deadline, time.monotonic() + self.load_idle_seconds))
                    self.record("load-progress", {"stage": progress.stage, "logGeneration": log_generation,
                                                  "remainingSeconds": self.deadline - time.monotonic(),
                                                  "hardRemainingSeconds": self.load_hard_deadline - time.monotonic()})
            return main if main and main.get("enabled") and load_evidence(self.lines) else None
        main = self.wait(loaded)
        self.session["state"] = "fixture_loaded"
        self.persist()
        result = {"state": "fixture_loaded", "session": self.session, "nativeLoadVerified": True,
                  "readyVerified": ready_evidence(self.lines), "smokeVerified": False,
                  "capture": self.capture_window(main)}
        self.record(completion_kind, result)
        return result

    def close(self, timeout=60):
        self.deadline = time.monotonic() + positive_seconds(timeout)
        if not self.exclusive or not self.session:
            raise LifecycleError("Close requires owned session and exclusive desktop lease")
        if self.session.get("state") in ("fixture_load_started", "game_close_started"):
            raise LifecycleError("Pending fixture load or game close requires reconciliation before close")
        status = self.request("status")
        processes = editor_processes(status)
        if not processes:
            return {"state": "already_absent", "cleanCloseVerified": False}
        if not any(same_process(row, self.session) for row in processes):
            raise LifecycleError("Recorded process changed; another editor will not be closed")
        main = owned_main(status["windows"], self.session)
        if not main or not main.get("enabled"):
            raise LifecycleError("Owned editor absent or blocked by a modal")
        controls = self.inspect(main)
        extra = [row for row in controls if row.get("type") == "ControlType.Window" and row.get("name") != main["title"]]
        if extra:
            raise LifecycleError("Unexpected or unsaved modal; no close request sent")
        if self.session.get("state") == "fixture_loaded":
            menus = self.request("menus", **self.target(main))["menus"]
            if not has_menu(menus, CLOSE_GAME):
                raise LifecycleError("Native Close Game command is absent")
            self.session["state"] = "game_close_started"
            self.persist()
            self.mutate("menu", main, command=CLOSE_GAME)
            def confirm(status):
                rows = [row for row in status["windows"] if same_process(row, self.session) and row.get("title") == CLOSE_TITLE]
                if len(rows) > 1:
                    raise LifecycleError("Close confirmation ambiguous")
                return rows[0] if rows else None
            dialog = self.wait(confirm, allowed_dialogs=(CLOSE_TITLE,))
            self.click_control(dialog, close_confirmation(self.inspect(dialog)))
            def game_closed(status):
                if any(same_process(row, self.session) and row.get("title") == CLOSE_TITLE for row in status["windows"]):
                    return None
                current = owned_main(status["windows"], self.session)
                return current if current and current.get("enabled") else None
            main = self.wait(game_closed, allowed_dialogs=(CLOSE_TITLE,))
            self.session["state"] = "game_closed"
            self.persist()
            self.record("game-close-confirmed", {"evidence": "confirmation_dismissed_owned_main_enabled",
                                                 "nativeStopVerified": False, "session": self.session})
        if self.session.get("state") == "game_closed":
            status = self.observe()
            current = owned_main(status["windows"], self.session)
            if not current or current.get("hwnd") != main["hwnd"] or not current.get("enabled"):
                raise LifecycleError("Owned editor is unavailable after game-close confirmation")
            main = current
            if status.get("foreground") != main["hwnd"]:
                main = self._acquire_boundary_focus(main, "game_closed", "clone", "gameCloseFocusAttempted", owned_foreground_only=True)
        self.mutate("close", main)
        while True:
            status = self.request("status")
            processes = editor_processes(status)
            if not any(same_process(row, self.session) for row in processes):
                if any(row.get("pid") == self.session["pid"] for row in processes):
                    raise LifecycleError("PID was reused during close")
                self.session["state"] = "closed"
                self.persist()
                result = {"state": "closed", "cleanCloseVerified": True, "smokeVerified": False}
                self.record("close-complete", result)
                return result
            main = owned_main(status["windows"], self.session)
            if main and not main.get("enabled"):
                raise LifecycleError("Close blocked by a modal; no automatic answer or force kill")
            time.sleep(min(.25, self.remaining()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "start", "resume", "capture", "close"))
    parser.add_argument("--host", default="windows-pc")
    parser.add_argument("--username", default="user")
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--exclusive-desktop", action="store_true", help="Operator grants this bounded command sole use of the desktop")
    parser.add_argument("--timeout", type=float)
    parser.add_argument("--not-after", help="Explicit UTC cutoff for desktop mutations; persisted with the owned session")
    args = parser.parse_args()
    controller = None
    try:
        with DesktopRunner(args.host, username=args.username) as runner:
            controller = Lifecycle(runner, args.evidence_dir, exclusive_desktop=args.exclusive_desktop, not_after=args.not_after)
            method = getattr(controller, args.command)
            result = method() if args.timeout is None else method(timeout=args.timeout)
            print(json.dumps(result, ensure_ascii=False))
            return 0
    except Exception as error:
        result = {"ok": False, "command": args.command, "error": str(error), "smokeVerified": False,
                  "atUtc": datetime.now(timezone.utc).isoformat()}
        if controller:
            controller.record("failure", result)
        print(json.dumps(result, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

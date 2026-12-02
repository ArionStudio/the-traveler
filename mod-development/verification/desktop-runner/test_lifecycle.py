"""Execute lifecycle decisions against a stateful worker/log boundary."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

import lifecycle as life
from client import RequestTimeout


OWNER = {"pid": 100, "startedUtc": "2026-10-07T17:00:00.0000000Z"}
TITLE = "traveler_automation - The Witcher 3 REDkit - Build (D3D12)"


def window(title=TITLE, hwnd=1, enabled=True):
    return {**OWNER, "title": title, "hwnd": hwnd, "enabled": enabled, "minimized": False, "rect": list(life.TOOLBAR_RECT)}


def node(name, *, kind="ControlType.Pane", rect=(20, 50, 80, 25), **fields):
    return {"name": name, "type": kind, "rect": list(rect), **fields}


def load_lines():
    return ["[Info][GameSave] file '" + life.FIXTURE + "'",
            "[Info][Engine] Game started", "[Info][Save] NoSave unlock 'LoadingScreen'. Lock count: 0"]


def ready_line():
    return ("TRAVELER_TEST|operation=begin|ready_schema=2|error=0|game=true|player=true|world=true|ready=true|lock_owned=true|saves_locked=true"
            "|alive=true|loading=false|fading=false|blackscreen=false|blackscreen_requested=false|pause_owned=true|pause_active=true")


class Clock:
    def __init__(self):
        self.now = 0
    def monotonic(self):
        return self.now
    def sleep(self, seconds):
        self.now += seconds


class FakeLog:
    CONSOLE_CURSOR_PROTOCOL = "traveler.console.test-generation-only.v1"
    def __init__(self, runner):
        self.runner, self.checkpoints = runner, 0
    def checkpoint(self):
        self.checkpoints += 1
    def read(self):
        if self.runner.phase == "loaded" and self.checkpoints >= 1 and self.runner.fresh_load:
            self.runner.fresh_load = False
            return load_lines()
        return []


class FakeRunner:
    def __init__(self):
        from test_save_snapshot import FakeSaves
        self.save_files = FakeSaves()
        self.ssh = self.save_files
        self.phase = "absent"
        self.jobs = []
        self.sftp = self
        self.edit_value = "old filename"
        self.fresh_load = True
        self.personal = self.unsaved = self.modal = self.lose_focus = self.block_exit = False
        self.timeout_action = None
        self.focus_response_wrong = self.focus_lost_after = False
        self.pane_filename = False
        self.native_filename_rejected = False
        self.native_filename_patch = {}
        self.capture_foreground_wrong = False
        self.project_sibling_foreground = False
        self.close_sibling_foreground = False
        self.focused_project = False
        self.hovered = False
        self.hover_point = None
        self.tooltip_name = life.LOAD_TOOLTIP

    def stat(self, path):
        if path not in (life.PROJECT, life.FIXTURE):
            raise AssertionError("Only isolated resources may be checked")
        return object()

    def open(self, path, mode):
        return self.save_files.open(path, mode)

    def rows(self):
        if self.phase in ("absent", "closed"):
            return []
        if self.phase == "welcome":
            return [window("Welcome")]
        if self.phase == "project_dialog":
            return [window("Welcome", enabled=False), window("Select a file", hwnd=2)]
        title = TITLE
        if self.personal:
            title = TITLE.replace("traveler_automation", "the_traveler")
        if self.unsaved:
            title = title.replace("traveler_automation", "traveler_automation*")
        rows = [window(title, enabled=self.phase not in ("fixture_dialog", "confirm", "exit_blocked"))]
        if self.phase == "fixture_dialog":
            rows.append(window("Load a game", hwnd=2))
        if self.phase == "confirm":
            rows.append(window(life.CLOSE_TITLE, hwnd=3))
        if (self.phase == "project" and self.project_sibling_foreground) or (self.phase == "project_empty" and self.close_sibling_foreground):
            rows.append(window("Asset Browser", hwnd=4))
        if self.phase == "project" and self.hovered:
            x,y=self.hover_point
            left,top,_,_=rows[0]["rect"]
            tip=window("",hwnd=5);tip["rect"]=[left+x,top+y+22,left+x+160,top+y+47]
            rows.append(tip)
        return rows

    def controls(self, target):
        if target["hwnd"] == 5:
            return [node(self.tooltip_name,nativeHandle=5)]
        if target["hwnd"] == 2:
            if self.pane_filename:
                return [node("", id="1148", nativeHandle=handle) for handle in (8194458, 8129186, 7539142)] + [node("Open")]
            return [node("File name:", kind="ControlType.Edit", id="1148", nativeHandle=22,
                         isPassword=False, readOnly=False, value=self.edit_value), node("Open")]
        if target["hwnd"] == 3:
            return [node(life.CLOSE_TITLE, kind="ControlType.Window"), node(life.CLOSE_BODY), node("Yes"), node("No")]
        if self.phase == "welcome":
            return [node("Browse", id="-30900", rect=(1522, 606, 75, 23)),
                    node("m_filePickerOpenProject", id="-31012", rect=(1517, 982, 75, 23)),
                    node("Browse", id="-30896", rect=(1517, 982, 75, 23))]
        controls = [node(self.rows()[0]["title"], kind="ControlType.Window")]
        if self.phase == "project":controls.append(node("novigrad_part1.redgame",id="-31269",rect=(496,76,108,23)))
        if self.modal:
            controls.append(node("Save modified files?", kind="ControlType.Window"))
        return controls

    def request(self, action, timeout=15, **data):
        self.jobs.append((action, data))
        if action == self.timeout_action:
            raise RequestTimeout("a" * 32)
        response = {"id": f"{len(self.jobs):032x}", "ok": True, "elapsedMs": 1}
        if action == "status":
            rows = self.rows()
            foreground = 900 if self.lose_focus else (rows[-1]["hwnd"] if rows else 0)
            if self.phase in ("project", "project_empty") and self.focused_project:foreground = 1
            if self.phase == "project" and self.hovered and not self.lose_focus:foreground = 1
            response.update(windows=rows, editorProcesses=[OWNER] if rows else [], foreground=foreground)
        elif action == "launch":
            self.phase = "welcome"
            response["launchedPid"] = OWNER["pid"]
        elif action == "focus":
            response["foreground"] = 900 if self.focus_response_wrong else data["hwnd"]
            self.lose_focus = self.focus_lost_after
            if self.phase in ("project", "project_empty"):self.focused_project = True
        elif action == "inspect":
            response["controls"] = self.controls(data)
        elif action == "setValue":
            self.edit_value = data["value"]
            response["valueSet"] = True
        elif action == "nativeFilename":
            assert data["expectedTitle"] == self.rows()[-1]["title"]
            if self.native_filename_rejected:
                response.update(ok=False, error="Unique writable single-line filename Edit required")
            else:
                if "value" in data:self.edit_value = data["value"]
                response.update(filenameValue=self.edit_value, filenameHwnd=7539142, filenameClass="Edit",
                                filenameControlId=1148, filenameDialogTitle=data["expectedTitle"],
                                filenameValueSet="value" in data)
                response.update(self.native_filename_patch)
        elif action == "hover":
            self.hovered=True;self.hover_point=(data["x"],data["y"])
            response["pointerMoved"]=True
        elif action == "menus":
            response["menus"] = [{"name": "File", "command": -1, "children": [{"name": "Close Game", "command": life.CLOSE_GAME}]}]
        elif action == "click":
            transitions = {"welcome": "project_dialog", "project_dialog": "project", "project": "fixture_dialog", "fixture_dialog": "loaded", "confirm": "project_empty"}
            if self.phase in ("project_dialog", "fixture_dialog"):
                expected = life.PROJECT if self.phase == "project_dialog" else life.FIXTURE
                assert self.edit_value == str(life.PureWindowsPath(expected))
            self.phase = transitions[self.phase]
        elif action == "menu":
            assert data["command"] == life.CLOSE_GAME
            self.phase = "confirm"
        elif action == "close":
            self.phase = "exit_blocked" if self.block_exit else "closed"
        elif action in ("winappCapture", "capture"):
            response.update(filename=response["id"] + ".png", captureMode="winapp-wgc" if action == "winappCapture" else "visible-screen-region", targetPixelsVerified=False,
                            foreground=900 if self.capture_foreground_wrong else data["hwnd"])
        else:
            raise AssertionError("Unexpected action " + action)
        return response

    def capture_download(self, response, path):
        Path(path).write_bytes(b"window capture fixture")


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.runner = FakeRunner()
        self.clock = Clock()
        self.clock_patch = patch.object(life.time, "monotonic", self.clock.monotonic)
        self.sleep_patch = patch.object(life.time, "sleep", self.clock.sleep)
        self.clock_patch.start();self.sleep_patch.start()
        self.controller = life.Lifecycle(self.runner, self.directory.name, exclusive_desktop=True, log=FakeLog(self.runner), save_cache_dir=Path(self.directory.name)/'cache')

    def tearDown(self):
        self.clock_patch.stop();self.sleep_patch.stop();self.directory.cleanup()

    def owned_loaded(self):
        self.runner.phase = "loaded"
        self.controller.session = {**OWNER, "state": "fixture_loaded", "project": life.PROJECT, "fixture": life.FIXTURE}

    def test_cold_uia_read_can_complete_after_25_seconds_without_extending_input_budget(self):
        self.controller.deadline = 60
        def slow_inspect(action, timeout, **data):
            self.assertEqual(action, "inspect")
            if timeout < 25:
                raise RequestTimeout("a" * 32)
            self.clock.sleep(25)
            return {"ok": True, "controls": []}
        with patch.object(self.runner, "request", side_effect=slow_inspect) as request:
            self.assertEqual(self.controller.request("inspect")["controls"], [])
            request.assert_called_once()
        with patch.object(self.runner, "request", return_value={"ok": True}) as request:
            self.controller.request("key", key="M")
            self.assertEqual(request.call_args.kwargs["timeout"], 15)

    def test_cold_uia_read_still_respects_shorter_operation_deadline(self):
        self.controller.deadline = 9
        with patch.object(self.runner, "request", side_effect=RequestTimeout("a" * 32)) as request:
            with self.assertRaisesRegex(life.LifecycleError, "outcome unknown"):
                self.controller.request("inspect")
            request.assert_called_once_with("inspect", timeout=9)

    def test_start_loads_only_isolated_paths_with_verified_log_and_no_smoke_claim(self):
        result = self.controller.start()
        self.assertEqual(result["state"], "fixture_loaded")
        self.assertTrue(result["nativeLoadVerified"])
        self.assertFalse(result["readyVerified"] or result["smokeVerified"])
        mutations = [(a, d) for a, d in self.runner.jobs if a in ("click", "setValue")]
        self.assertTrue(all(d["requireForeground"] for _, d in mutations))
        self.assertEqual((mutations[0][1]["x"], mutations[0][1]["y"]), (1562, 1001))
        self.assertEqual([d["value"] for a, d in mutations if a == "setValue"],
                         [str(life.PureWindowsPath(life.PROJECT)), str(life.PureWindowsPath(life.FIXTURE))])
        self.assertTrue(Path(result["capture"]["file"]).exists())
        persisted = json.loads(self.controller.session_path.read_text())
        self.assertEqual(persisted["pid"], OWNER["pid"])

    def test_start_refuses_existing_editor_without_replacement(self):
        self.runner.phase = "loaded"
        with self.assertRaisesRegex(life.LifecycleError, "already exists"):
            self.controller.start()
        self.assertEqual([a for a, _ in self.runner.jobs], ["status"])

    def test_start_requires_exclusive_lease_before_any_request(self):
        self.controller.exclusive = False
        with self.assertRaises(life.LifecycleError):self.controller.start()
        self.assertEqual(self.runner.jobs, [])

    def test_mutation_cutoff_blocks_launch_focus_and_input_but_allows_readonly_status(self):
        cutoff = datetime(2026, 10, 8, 8, tzinfo=timezone.utc)
        controller = life.Lifecycle(self.runner, self.directory.name, exclusive_desktop=True, log=FakeLog(self.runner), not_after=cutoff)
        controller.deadline = 10
        with patch.object(life, "utc_now", return_value=cutoff):
            for action in ("launch", "focus", "click", "setValue", "nativeFilename", "menu", "close", "key", "text"):
                with self.assertRaisesRegex(life.LifecycleError, "authorization.*expired"):
                    controller.request(action, **({"value": "path"} if action == "nativeFilename" else {}))
            controller.status()
        self.assertEqual([action for action, _ in self.runner.jobs], ["status"])

    def test_authorization_deadline_requires_explicit_utc(self):
        for value in ("2026-10-08T08:00:00", "2026-10-08T10:00:00+02:00", "bad date", 7):
            with self.assertRaises(ValueError):
                life.Lifecycle(self.runner, self.directory.name, not_after=value)
        self.assertEqual(self.runner.jobs, [])

    def test_readiness_requires_native_schema_and_every_health_guard(self):
        receipt = ready_line()
        self.assertTrue(life.ready_evidence([receipt]))
        for key, old, new in (("ready_schema", "2", "1"), ("alive", "true", "false"),
                              ("loading", "false", "true"), ("fading", "false", "true"),
                              ("blackscreen", "false", "true"), ("blackscreen_requested", "false", "true"),
                              ("pause_owned", "true", "false"), ("pause_active", "true", "false"),
                              ("game", "true", "false"), ("player", "true", "false"), ("world", "true", "false")):
            with self.subTest(key=key):
                self.assertFalse(life.ready_evidence([receipt.replace(key + "=" + old, key + "=" + new)]))
        self.assertFalse(life.ready_evidence([receipt.replace("|ready_schema=2", "")]))

    def test_authorization_deadline_is_persisted_and_attached_to_mutations_only(self):
        cutoff = datetime(2026, 10, 8, 8, tzinfo=timezone.utc)
        controller = life.Lifecycle(self.runner, self.directory.name, exclusive_desktop=True, log=FakeLog(self.runner), not_after="2026-10-08T08:00:00Z", save_cache_dir=Path(self.directory.name)/'cache')
        with patch.object(life, "utc_now", return_value=cutoff - timedelta(seconds=1)):
            controller.start()
        saved = json.loads(controller.session_path.read_text())
        self.assertEqual(saved["notAfterUtc"], "2026-10-08T08:00:00Z")
        for action, data in self.runner.jobs:
            if action in ("launch", "focus", "click", "setValue"):
                self.assertEqual(data["notAfterUtc"], "2026-10-08T08:00:00Z")
            if action in ("status", "inspect", "capture"):
                self.assertNotIn("notAfterUtc", data)
        reopened = life.Lifecycle(self.runner, self.directory.name)
        self.assertEqual(reopened.not_after, cutoff)

    def test_persisted_cutoff_cannot_be_implicitly_extended_by_new_controller(self):
        self.owned_loaded();self.controller.session["notAfterUtc"] = "2026-10-08T08:00:00Z";self.controller.persist()
        controller = life.Lifecycle(self.runner, self.directory.name, not_after="2026-10-09T08:00:00Z")
        self.assertEqual(controller.not_after, datetime(2026, 10, 8, 8, tzinfo=timezone.utc))

    def test_progress_extends_slow_native_loading_without_accepting_noise_as_ready(self):
        class SlowProgress:
            calls = 0
            def checkpoint(inner):pass
            def read(inner):
                if self.runner.phase != "loaded":return []
                inner.calls += 1
                self.clock.now += .7
                if inner.calls == 1:return ["[Save] NoSave lock 'LoadingScreen'. Lock count: 1"]
                if inner.calls == 2:return load_lines()[:1]
                if inner.calls == 3:return load_lines()[1:2]
                return load_lines()[2:]
        self.controller.log = SlowProgress()
        result = self.controller.start(timeout=1)
        self.assertTrue(result["nativeLoadVerified"])
        self.assertGreater(self.clock.now, 1)
        self.assertFalse(result["smokeVerified"])

    def test_log_spam_and_duplicate_milestones_do_not_extend_loading_forever(self):
        class RepeatedProgress:
            def checkpoint(inner):pass
            def read(inner):
                return ["[Save] NoSave lock 'LoadingScreen'. Lock count: 1", "HairWorks ordinary tick"] if self.runner.phase == "loaded" else []
        self.controller.log = RepeatedProgress()
        with self.assertRaisesRegex(life.LifecycleError, "deadline"):
            self.controller.start(timeout=1)
        self.assertLessEqual(self.clock.now, 1.25)

    def test_loading_budget_is_capped_at_ten_minutes(self):
        self.controller._loading_deadlines(5000)
        self.assertEqual(self.controller.deadline, 600)
        self.assertEqual(self.controller.load_hard_deadline, 600)

    def test_resume_project_open_finishes_only_fixture_without_relaunch_or_project_open(self):
        self.runner.phase = "project"
        self.controller.session = {**OWNER, "state": "project_open", "project": life.PROJECT, "fixture": life.FIXTURE}
        self.controller.persist();self.runner.lose_focus = True
        result = self.controller.resume()
        self.assertTrue(result["nativeLoadVerified"])
        self.assertFalse(any(action == "launch" for action, _ in self.runner.jobs))
        self.assertEqual([data["value"] for action, data in self.runner.jobs if action == "setValue"], [str(life.PureWindowsPath(life.FIXTURE))])
        self.assertEqual(sum(action == "focus" for action, _ in self.runner.jobs), 1)
        self.assertEqual(self.controller.session["state"], "fixture_loaded")

    def test_resume_requires_exclusive_lease_and_exact_project_open_session(self):
        self.owned_loaded()
        with self.assertRaises(life.LifecycleError):self.controller.resume()
        self.controller.session["state"] = "project_open";self.controller.exclusive = False
        with self.assertRaises(life.LifecycleError):self.controller.resume()
        self.assertEqual(self.runner.jobs, [])

    def test_resume_refuses_personal_project_or_reused_pid_before_focus(self):
        self.runner.phase = "project"
        self.controller.session = {**OWNER, "state": "project_open", "project": life.PROJECT, "fixture": life.FIXTURE}
        self.runner.personal = True
        with self.assertRaises(life.LifecycleError):self.controller.resume()
        self.assertFalse(any(action == "focus" for action, _ in self.runner.jobs))
        self.runner.personal = False;self.controller.session["startedUtc"] = "old"
        with self.assertRaises(life.LifecycleError):self.controller.resume()
        self.assertFalse(any(action == "focus" for action, _ in self.runner.jobs))

    def test_pending_fixture_load_cannot_be_replayed_by_resume(self):
        self.runner.phase = "project"
        self.controller.session = {**OWNER, "state": "project_open", "project": life.PROJECT, "fixture": life.FIXTURE}
        self.runner.timeout_action = "click"
        with self.assertRaisesRegex(life.LifecycleError, "recover ID"):
            self.controller.resume()
        self.assertEqual(self.controller.session["state"], "fixture_load_started")
        before = list(self.runner.jobs)
        with self.assertRaises(life.LifecycleError):self.controller.resume()
        self.assertEqual(self.runner.jobs, before)

    def test_start_refocuses_owned_editor_sibling_once_at_project_transition(self):
        self.runner.project_sibling_foreground = True
        self.controller.start()
        focuses = [data for action, data in self.runner.jobs if action == "focus"]
        self.assertEqual(len(focuses), 2)
        self.assertEqual(focuses[1]["expectedForeground"], 4)
        self.assertEqual(focuses[1]["hwnd"], 1)

    def test_late_asset_browser_transition_after_inspection_focuses_once_and_reinspects(self):
        original=self.runner.request
        inspected=0
        def late(action,**data):
            nonlocal inspected
            response=original(action,**data)
            if action=="inspect" and self.runner.phase=="project" and data["hwnd"]==1:
                inspected+=1
                if inspected==1:
                    self.runner.project_sibling_foreground=True
                    self.runner.focused_project=False
            return response
        self.runner.request=late
        result=self.controller.start()
        self.assertTrue(result["nativeLoadVerified"])
        focuses=[data for action,data in self.runner.jobs if action=="focus"]
        self.assertEqual(len(focuses),2)
        self.assertEqual(focuses[1]["expectedForeground"],4)
        self.assertEqual(inspected,2)
        self.assertEqual(sum(action=="hover" for action,_ in self.runner.jobs),1)
        self.assertTrue(self.controller.session["projectFocusAttempted"])

    def test_late_foreign_foreground_after_inspection_does_not_refocus_or_hover(self):
        original=self.runner.request
        def late(action,**data):
            response=original(action,**data)
            if action=="inspect" and self.runner.phase=="project":self.runner.lose_focus=True
            return response
        self.runner.request=late
        with self.assertRaisesRegex(life.LifecycleError,"lease lost"):
            self.controller.start()
        self.assertEqual(sum(action=="focus" for action,_ in self.runner.jobs),1)
        self.assertFalse(any(action=="hover" for action,_ in self.runner.jobs))

    def test_owned_other_popup_cannot_substitute_for_asset_browser_transition(self):
        self.runner.phase="project";self.runner.project_sibling_foreground=True
        original=self.runner.rows
        def rows():
            result=original();result[-1]["title"]="Properties"
            return result
        self.runner.rows=rows
        self.controller.session={**OWNER,"state":"project_open","project":life.PROJECT,"fixture":life.FIXTURE}
        self.controller.deadline=1
        with self.assertRaisesRegex(life.LifecycleError,"unrecognized sibling"):
            self.controller._project_transition_focus(window())
        self.assertFalse(any(action=="focus" for action,_ in self.runner.jobs))

    def test_asset_browser_race_to_other_owned_popup_before_acquire_withholds_focus(self):
        self.runner.phase="project";self.runner.project_sibling_foreground=True
        original=self.runner.request
        calls=0
        def raced(action,**data):
            nonlocal calls
            response=original(action,**data)
            if action=="status":
                calls+=1
                if calls==2:response["windows"][-1]["title"]="Properties"
            return response
        self.runner.request=raced
        self.controller.session={**OWNER,"state":"project_open","project":life.PROJECT,"fixture":life.FIXTURE}
        self.controller.deadline=1
        with self.assertRaisesRegex(life.LifecycleError,"lease lost"):
            self.controller._project_transition_focus(window())
        self.assertFalse(any(action=="focus" for action,_ in self.runner.jobs))

    def test_late_second_asset_browser_transition_cannot_repeat_project_focus(self):
        self.runner.project_sibling_foreground=True
        original=self.runner.request
        def late(action,**data):
            response=original(action,**data)
            if action=="inspect" and self.runner.phase=="project":self.runner.focused_project=False
            return response
        self.runner.request=late
        with self.assertRaisesRegex(life.LifecycleError,"Boundary focus"):
            self.controller.start()
        self.assertEqual(sum(action=="focus" for action,_ in self.runner.jobs),2)
        self.assertFalse(any(action=="hover" for action,_ in self.runner.jobs))

    def test_project_transition_does_not_reacquire_focus_from_foreign_app(self):
        original = self.runner.request
        def foreign(action, **data):
            response = original(action, **data)
            if action == "status" and self.runner.phase == "project":response["foreground"] = 900
            return response
        self.runner.request = foreign
        with self.assertRaisesRegex(life.LifecycleError, "lease lost"):
            self.controller.start()
        self.assertEqual(sum(action == "focus" for action, _ in self.runner.jobs), 1)

    def test_start_acquires_focus_once_for_owned_welcome_before_first_inspection(self):
        self.runner.lose_focus = True
        result = self.controller.start()
        self.assertTrue(result["nativeLoadVerified"])
        focuses = [(i, data) for i, (action, data) in enumerate(self.runner.jobs) if action == "focus"]
        self.assertEqual(len(focuses), 1)
        index, target = focuses[0]
        self.assertEqual(target, {**OWNER, "hwnd": 1})
        self.assertLess(index, next(i for i, (action, _) in enumerate(self.runner.jobs) if action == "inspect"))

    def test_wrong_focus_receipt_stops_before_inspection_or_input_without_retry(self):
        self.runner.focus_response_wrong = True
        with self.assertRaisesRegex(life.LifecycleError, "focus"):
            self.controller.start()
        self.assertEqual(sum(action == "focus" for action, _ in self.runner.jobs), 1)
        self.assertFalse(any(action in ("inspect", "click", "setValue") for action, _ in self.runner.jobs))

    def test_focus_loss_after_startup_acquisition_never_reacquires(self):
        self.runner.focus_lost_after = True
        with self.assertRaisesRegex(life.LifecycleError, "lease lost"):
            self.controller.start()
        self.assertEqual(sum(action == "focus" for action, _ in self.runner.jobs), 1)
        self.assertFalse(any(action in ("click", "setValue") for action, _ in self.runner.jobs))

    def test_uncertain_startup_focus_keeps_id_and_does_not_repeat(self):
        self.runner.timeout_action = "focus"
        with self.assertRaisesRegex(life.LifecycleError, "recover ID"):
            self.controller.start()
        self.assertEqual(sum(action == "focus" for action, _ in self.runner.jobs), 1)
        self.assertFalse(any(action in ("inspect", "click", "setValue") for action, _ in self.runner.jobs))

    def test_persisted_session_must_identify_only_the_isolated_resources(self):
        manifest = {**OWNER, "state": "fixture_loaded", "project": life.PROJECT, "fixture": life.FIXTURE}
        for change in ({"project": "C:/personal/project.w3edit"}, {"fixture": "C:/personal/save.sav"},
                       {"pid": True}, {"startedUtc": ""}, {"state": "unknown"}):
            self.controller.session_path.write_text(json.dumps({**manifest, **change}))
            with self.assertRaises(life.LifecycleError):
                life.Lifecycle(self.runner, self.directory.name)
        self.assertEqual(self.runner.jobs, [])

    def test_load_evidence_cannot_join_across_log_rotation(self):
        class RotatingLog:
            generation = 0
            calls = 0
            def checkpoint(self):pass
            def read(inner):
                if self.runner.phase != "loaded":return []
                inner.calls += 1
                if inner.calls == 1:return load_lines()[:2]
                if inner.calls == 2:
                    inner.generation += 1
                    return load_lines()[2:]
                return []
        self.controller.log = RotatingLog()
        with self.assertRaisesRegex(life.LifecycleError, "deadline"):
            self.controller.start(timeout=1)
        self.assertNotEqual(self.controller.session["state"], "fixture_loaded")

    def test_file_dialog_requires_the_exact_observed_title_for_its_stage(self):
        self.owned_loaded();self.controller.deadline = 1
        self.runner.phase = "fixture_dialog"
        with self.assertRaisesRegex(life.LifecycleError, "Unexpected owned modal"):
            self.controller.file_dialog(life.PROJECT_DIALOG)
        self.assertFalse(any(a in ("click", "setValue") for a, _ in self.runner.jobs))
        self.controller.deadline = self.clock.now + 1
        self.assertEqual(self.controller.file_dialog(life.SAVE_DIALOG)["title"], "Load a game")
        with self.assertRaisesRegex(life.LifecycleError, "stage"):
            self.controller.file_dialog("Open")

    def test_start_rejects_generic_open_dialog_without_entering_a_filename(self):
        original = self.runner.rows
        def unexpected():
            rows = original()
            if self.runner.phase == "project_dialog":rows[-1]["title"] = "Open"
            return rows
        self.runner.rows = unexpected
        with self.assertRaisesRegex(life.LifecycleError, "Unexpected owned modal"):
            self.controller.start(timeout=1)
        self.assertFalse(any(a == "setValue" for a, _ in self.runner.jobs))

    def test_close_normal_game_confirmation_then_window_close_and_process_exit(self):
        self.owned_loaded()
        result = self.controller.close()
        self.assertTrue(result["cleanCloseVerified"])
        mutations = [a for a, _ in self.runner.jobs if a in ("menu", "click", "close")]
        self.assertEqual(mutations, ["menu", "click", "close"])
        self.assertEqual(self.controller.session["state"], "closed")

    def test_close_game_sibling_transition_focuses_once_without_native_command_replay(self):
        self.owned_loaded();self.runner.close_sibling_foreground = True
        result = self.controller.close()
        self.assertTrue(result["cleanCloseVerified"])
        focuses = [data for action, data in self.runner.jobs if action == "focus"]
        self.assertEqual(len(focuses), 1)
        self.assertEqual(focuses[0]["expectedForeground"], 4)
        self.assertEqual(sum(action == "menu" for action, _ in self.runner.jobs), 1)

    def test_close_game_foreign_focus_preserves_confirmed_state_for_no_replay_recovery(self):
        self.owned_loaded()
        original = self.runner.request
        def foreign(action, **data):
            result = original(action, **data)
            if action == "status" and self.runner.phase == "project_empty":result["foreground"] = 900
            return result
        self.runner.request = foreign
        with self.assertRaisesRegex(life.LifecycleError, "lease lost"):
            self.controller.close()
        self.assertEqual(self.controller.session["state"], "game_closed")
        self.assertEqual(json.loads(self.controller.session_path.read_text())["state"], "game_closed")
        self.assertFalse(any(action in ("focus", "close") for action, _ in self.runner.jobs))
        recovered = life.Lifecycle(self.runner, self.directory.name, exclusive_desktop=True)
        self.runner.request = original
        result = recovered.close()
        self.assertTrue(result["cleanCloseVerified"])
        self.assertEqual(sum(action == "menu" for action, _ in self.runner.jobs), 1)

    def test_uncertain_close_game_command_cannot_be_replayed_by_next_close(self):
        self.owned_loaded();self.runner.timeout_action = "menu"
        with self.assertRaisesRegex(life.LifecycleError, "recover ID"):
            self.controller.close()
        self.assertEqual(self.controller.session["state"], "game_close_started")
        self.runner.timeout_action = None
        recovered = life.Lifecycle(self.runner, self.directory.name, exclusive_desktop=True)
        with self.assertRaisesRegex(life.LifecycleError, "reconciliation"):
            recovered.close()
        self.assertEqual(sum(action == "menu" for action, _ in self.runner.jobs), 1)

    def test_close_refuses_personal_and_unsaved_project_without_mutation(self):
        for flag in ("personal", "unsaved"):
            self.owned_loaded();self.runner.jobs = [];setattr(self.runner, flag, True)
            with self.assertRaises(life.LifecycleError):self.controller.close()
            self.assertFalse(any(a in ("menu", "click", "close") for a, _ in self.runner.jobs))
            setattr(self.runner, flag, False)

    def test_close_refuses_unknown_save_prompt_without_answer(self):
        self.owned_loaded();self.runner.modal = True
        with self.assertRaisesRegex(life.LifecycleError, "modal"):
            self.controller.close()
        self.assertFalse(any(a in ("menu", "click", "close") for a, _ in self.runner.jobs))

    def test_lease_loss_does_not_focus_or_repeat_input(self):
        self.owned_loaded();self.runner.lose_focus = True
        with self.assertRaisesRegex(life.LifecycleError, "lease lost"):
            self.controller.close()
        self.assertFalse(any(a in ("focus", "menu", "click", "close") for a, _ in self.runner.jobs))

    def test_changed_geometry_rejects_cached_coordinate_click(self):
        self.owned_loaded();self.controller.deadline = 10
        stale = window();stale["rect"] = [0, 0, 800, 600]
        with self.assertRaisesRegex(life.LifecycleError, "geometry changed"):
            self.controller.mutate("click", stale, x=20, y=30)
        self.assertFalse(any(a == "click" for a, _ in self.runner.jobs))

    def test_dynamic_toolbar_uses_anchor_scale_and_exact_owned_tooltip(self):
        for rect,anchor,expected in (([-8,-8,2568,1400],(496,76,108,23),(706,95)),
                                     ([-10,-10,2170,3790],(620,95,135,29),(883,119))):
            self.runner.phase="project";self.runner.hovered=False
            self.controller.session={**OWNER,"state":"project_open","project":life.PROJECT,"fixture":life.FIXTURE}
            self.controller.deadline=self.clock.now+1
            main=window();main["rect"]=rect
            oldrows=self.runner.rows
            def rows():
                rows=oldrows();rows[0]["rect"]=rect
                if self.runner.hovered:
                    x,y=self.runner.hover_point;rows[-1]["rect"]=[rect[0]+x,rect[1]+y+22,rect[0]+x+160,rect[1]+y+47]
                return rows
            self.runner.rows=rows
            try:
                point=self.controller.discover_load_button(main,[node("novigrad_part1.redgame",id="-31269",rect=anchor)])
                self.assertEqual(point,expected)
                self.assertEqual(self.runner.hover_point,expected)
            finally:self.runner.rows=oldrows
        self.assertFalse(any(action=="click" for action,_ in self.runner.jobs))

    def test_wrong_tooltip_never_approves_load_click(self):
        self.runner.phase="project";self.runner.tooltip_name="Play Game"
        self.controller.session={**OWNER,"state":"project_open","project":life.PROJECT,"fixture":life.FIXTURE}
        self.controller.deadline=.1
        with self.assertRaisesRegex(life.LifecycleError,"deadline"):
            self.controller.discover_load_button(window(),[node("novigrad_part1.redgame",id="-31269",rect=(496,76,108,23))])
        self.assertFalse(any(action=="click" for action,_ in self.runner.jobs))

    def test_named_tooltip_pane_is_not_mistaken_for_a_toolbar_button(self):
        self.runner.phase="project"
        self.controller.session={**OWNER,"state":"project_open","project":life.PROJECT,"fixture":life.FIXTURE}
        self.controller.deadline=1
        controls=[node(life.LOAD_TOOLTIP,nativeHandle=5),node("novigrad_part1.redgame",id="-31269",rect=(496,76,108,23))]
        self.assertEqual(self.controller.discover_load_button(window(),controls),(706,95))
        self.assertEqual(sum(action=="hover" for action,_ in self.runner.jobs),1)

    def test_start_encoding_error_modal_fails_fast_without_answering(self):
        original=self.runner.rows
        def rows():
            rows=original()
            if self.runner.phase=="project":
                rows[0]["enabled"]=False;rows.append(window("Error",hwnd=6))
            return rows
        self.runner.rows=rows
        with self.assertRaisesRegex(life.LifecycleError,"Unexpected owned modal: Error"):
            self.controller.start(timeout=180)
        self.assertLess(self.clock.now,1)
        self.assertFalse(any(action in ("key","close","menu") for action,_ in self.runner.jobs))
        self.assertFalse(any(data.get("hwnd")==6 for action,data in self.runner.jobs if action=="click"))

    def test_changed_toolbar_geometry_refuses_fallback_before_load_dialog(self):
        original = self.runner.rows
        def resized():
            rows = original()
            if self.runner.phase == "project":rows[0]["rect"] = [0, 0, 650, 600]
            return rows
        self.runner.rows = resized
        with self.assertRaisesRegex(life.LifecycleError, "candidate lies outside"):
            self.controller.start()
        self.assertEqual(self.runner.phase, "project")

    def test_blocked_window_close_does_not_force_terminate_or_answer(self):
        self.owned_loaded();self.runner.block_exit = True
        with self.assertRaisesRegex(life.LifecycleError, "modal"):
            self.controller.close()
        self.assertEqual(sum(a == "close" for a, _ in self.runner.jobs), 1)
        self.assertFalse(any(a in ("kill", "launch", "invoke") for a, _ in self.runner.jobs))

    def test_unknown_input_outcome_records_id_without_repeating(self):
        self.owned_loaded();self.runner.timeout_action = "menu"
        with self.assertRaisesRegex(life.LifecycleError, "recover ID"):
            self.controller.close()
        self.assertEqual(sum(a == "menu" for a, _ in self.runner.jobs), 1)
        receipts = [json.loads(path.read_text()) for path in Path(self.directory.name).glob("*unknown-request.json")]
        self.assertEqual(receipts[0]["id"], "a" * 32)

    def test_deadline_missing_fresh_load_is_failure_not_successful_screenshot(self):
        self.runner.fresh_load = False
        with self.assertRaisesRegex(life.LifecycleError, "deadline"):
            self.controller.start(timeout=1)
        self.assertNotEqual(self.controller.session["state"], "fixture_loaded")

    def test_pid_reuse_rejects_close(self):
        self.owned_loaded();self.controller.session["startedUtc"] = "old-start"
        with self.assertRaisesRegex(life.LifecycleError, "process changed"):
            self.controller.close()
        self.assertEqual([a for a, _ in self.runner.jobs], ["status"])

    def test_no_process_is_already_absent_without_clean_close_claim(self):
        self.owned_loaded();self.runner.phase = "closed"
        result = self.controller.close()
        self.assertEqual(result["state"], "already_absent")
        self.assertFalse(result["cleanCloseVerified"])

    def test_capture_normalizes_owned_capture_prefix_to_local_evidence_file(self):
        self.owned_loaded()
        original = self.runner.request
        def prefixed(action, **data):
            response = original(action, **data)
            if action in ("capture", "winappCapture"):response["filename"] = "captures/" + response["filename"]
            return response
        self.runner.request = prefixed
        result = self.controller.capture()
        path = Path(result["file"])
        self.assertEqual(path.parent, Path(self.directory.name))
        self.assertTrue(path.exists())

    def test_foreground_owned_capture_prefers_screen_pixels_without_visual_claim(self):
        self.owned_loaded()
        result = self.controller.capture()
        self.assertEqual(result["captureMode"], "visible-screen-region")
        self.assertFalse(result["targetPixelsVerified"] or result["visualStateVerified"])
        self.assertFalse(any(action in ("focus", "winappCapture") for action, _ in self.runner.jobs))

    def test_screen_capture_foreground_mismatch_rejects_before_download(self):
        self.owned_loaded();self.runner.capture_foreground_wrong = True
        with self.assertRaisesRegex(life.LifecycleError, "capture.*foreground"):
            self.controller.capture()
        self.assertFalse(any(Path(self.directory.name).glob("*.png")))

    def test_background_or_minimized_capture_uses_wgc_without_refocusing(self):
        self.owned_loaded();self.runner.lose_focus = True
        result = self.controller.capture()
        self.assertEqual(result["captureMode"], "winapp-wgc")
        self.assertFalse(result["targetPixelsVerified"])
        self.assertFalse(any(action == "focus" for action, _ in self.runner.jobs))
        self.runner.lose_focus = False
        original = self.runner.rows
        def minimized():
            rows = original();rows[0]["minimized"] = True;return rows
        self.runner.rows = minimized
        self.assertEqual(self.controller.capture()["captureMode"], "winapp-wgc")

    def test_log_read_past_deadline_cannot_mark_the_fixture_loaded(self):
        original = self.controller.log.read
        def slow_read():
            rows = original()
            self.clock.now += 2
            return rows
        self.controller.log.read = slow_read
        with self.assertRaisesRegex(life.LifecycleError, "deadline"):
            self.controller.start(timeout=1)
        self.assertNotEqual(self.controller.session["state"], "fixture_loaded")

    def test_visible_window_absence_does_not_prove_process_exit(self):
        with self.assertRaises(life.LifecycleError):life.editor_processes({"windows": []})

    def test_load_evidence_requires_fixture_and_ordered_completion(self):
        rows = load_lines()
        self.assertTrue(life.load_evidence(rows))
        self.assertFalse(life.load_evidence(rows[1:]))
        self.assertFalse(life.load_evidence(list(reversed(rows))))
        self.assertFalse(life.load_evidence([rows[0], rows[1]]))
        self.assertFalse(life.load_evidence([rows[0].replace(life.FIXTURE, "other.sav"), *rows[1:]]))

    def test_ready_evidence_rejects_old_success_after_failed_or_ended_status(self):
        success = ready_line()
        self.assertTrue(life.ready_evidence([success]))
        self.assertFalse(life.ready_evidence([success, success.replace("error=0", "error=4")]))
        self.assertFalse(life.ready_evidence([success, success.replace("operation=begin", "operation=end")]))

    def test_readiness_lock_receipt_does_not_survive_death_or_new_loading(self):
        success = ready_line()
        presence_only = "TRAVELER_TEST|operation=begin|error=0|ready=true|lock_owned=true|saves_locked=true"
        for blocker in ("[Save] NoSave lock 'player_death'. Lock count: 3", "ProcessUnconscious", "[Save] NoSave lock 'LoadingScreen'. Lock count: 1"):
            self.assertFalse(life.ready_evidence([success, blocker]))
            self.assertFalse(life.ready_evidence([blocker, presence_only]))
        self.assertTrue(life.ready_evidence(["[Save] NoSave lock 'LoadingScreen'. Lock count: 1", load_lines()[-1], success]))

    def test_file_edit_requires_exact_native_nonpassword_writable_handle(self):
        row = node("File name:", kind="ControlType.Edit", id="1148", nativeHandle=22,
                   isPassword=False, readOnly=False, value="old")
        self.assertEqual(life.file_edit([row]), row)
        for change in ({"nativeHandle": 0}, {"isPassword": True}, {"readOnly": True}, {"value": None}):
            with self.assertRaises(life.LifecycleError):life.file_edit([{**row, **change}])
        with self.assertRaises(life.LifecycleError):life.file_edit([row, row])

    def test_pane_wrappers_use_narrow_native_filename_path_without_automatic_enter(self):
        self.runner.pane_filename = True
        result = self.controller.start()
        self.assertTrue(result["nativeLoadVerified"])
        requests = [data for action, data in self.runner.jobs if action == "nativeFilename"]
        self.assertEqual([data["expectedTitle"] for data in requests], ["Select a file", "Load a game"])
        self.assertEqual([data["value"] for data in requests], [str(life.PureWindowsPath(life.PROJECT)), str(life.PureWindowsPath(life.FIXTURE))])
        self.assertTrue(all(data["requireForeground"] for data in requests))
        self.assertFalse(any(action in ("setValue", "key", "text") for action, _ in self.runner.jobs))

    def test_strict_uia_value_pattern_is_preferred_to_native_fallback(self):
        self.controller.start()
        self.assertEqual(sum(action == "setValue" for action, _ in self.runner.jobs), 2)
        self.assertFalse(any(action == "nativeFilename" for action, _ in self.runner.jobs))

    def test_missing_value_pattern_uses_native_fallback_but_protected_or_ambiguous_edits_do_not(self):
        good = node("File name:", kind="ControlType.Edit", id="1148", nativeHandle=22,
                    isPassword=False, readOnly=False, value="old")
        self.assertIsNone(life.available_file_edit([{key: value for key, value in good.items() if key not in ("value", "readOnly")}]))
        for rows in ([{**good, "isPassword": True}], [{**good, "readOnly": True}], [good, good]):
            with self.assertRaises(life.LifecycleError):life.available_file_edit(rows)

    def test_native_filename_rejection_never_clicks_open_or_retries_input(self):
        self.runner.pane_filename = self.runner.native_filename_rejected = True
        with self.assertRaisesRegex(life.LifecycleError, "Worker rejected nativeFilename"):
            self.controller.start()
        self.assertEqual(self.runner.phase, "project_dialog")
        self.assertEqual(sum(action == "nativeFilename" for action, _ in self.runner.jobs), 1)
        self.assertEqual(sum(action == "click" for action, _ in self.runner.jobs), 1)

    def test_native_filename_receipt_requires_exact_value_and_control_identity_before_open(self):
        self.runner.pane_filename = True
        self.controller.session = {**OWNER, "state": "launched", "project": life.PROJECT, "fixture": life.FIXTURE}
        self.controller.deadline = 10
        for change in ({"filenameValue": "C:\\other.w3edit"}, {"filenameHwnd": 0}, {"filenameClass": "ComboBox"},
                       {"filenameControlId": 1001}, {"filenameDialogTitle": "Open"}, {"filenameValueSet": False}):
            self.runner.phase = "project_dialog";self.runner.jobs = [];self.runner.native_filename_patch = change
            with self.assertRaisesRegex(life.LifecycleError, "readback or control identity"):
                self.controller.open_file(self.runner.rows()[-1], life.PROJECT)
            self.assertFalse(any(action == "click" for action, _ in self.runner.jobs))
            self.assertEqual(sum(action == "nativeFilename" for action, _ in self.runner.jobs), 1)

    def test_uncertain_native_filename_write_keeps_id_without_open_or_replay(self):
        self.runner.pane_filename = True;self.runner.timeout_action = "nativeFilename"
        with self.assertRaisesRegex(life.LifecycleError, "recover ID"):
            self.controller.start()
        self.assertEqual(self.runner.phase, "project_dialog")
        self.assertEqual(sum(action == "nativeFilename" for action, _ in self.runner.jobs), 1)
        self.assertEqual(sum(action == "click" for action, _ in self.runner.jobs), 1)

    def test_generic_or_unknown_file_dialog_cannot_trigger_filename_access(self):
        for title in ("Open", "Save modified files?", "Welcome"):
            with self.assertRaisesRegex(life.LifecycleError, "Exact observed file dialog"):
                self.controller.open_file(window(title), life.PROJECT)
        self.assertEqual(self.runner.jobs, [])

    def test_close_confirmation_requires_exact_prompt_and_unambiguous_yes(self):
        rows = [node(life.CLOSE_TITLE, kind="ControlType.Window"), node(life.CLOSE_BODY), node("Yes"), node("No")]
        self.assertEqual(life.close_confirmation(rows)["name"], "Yes")
        with self.assertRaises(life.LifecycleError):life.close_confirmation(rows + [node("Save your changes?", kind="ControlType.Window")])
        with self.assertRaises(life.LifecycleError):life.close_confirmation(rows + [node("Yes")])
        with self.assertRaises(life.LifecycleError):life.close_confirmation([r for r in rows if r["name"] != life.CLOSE_BODY])

    def test_control_geometry_refuses_out_of_window_coordinates(self):
        self.assertEqual(life.control_point(node("Open"), window()), (68, 70))
        with self.assertRaises(life.LifecycleError):life.control_point(node("Open", rect=(9000, 50, 80, 25)), window())


class LogTests(unittest.TestCase):
    def test_fresh_log_ignores_old_bytes_and_handles_rotation_and_partial_lines(self):
        class Remote:
            data = b"old success\n"
            def open(self, *_):
                file = io.BytesIO(self.data)
                file.stat = lambda: type("Stat", (), {"st_size": len(self.data)})()
                return file
        remote = Remote()
        runner = type("Runner", (), {"sftp": remote})()
        reader = life.FreshLog(runner)
        reader.checkpoint()
        self.assertEqual(reader.read(), [])
        remote.data += b"new line\n"
        self.assertEqual(reader.read(), ["new line"])
        remote.data = b"H" * 128 + b"old success\n"
        reader.checkpoint()
        remote.data += "new ż".encode()[:5]
        self.assertEqual(reader.read(), [])
        remote.data += "ż\n".encode()[1:]
        self.assertEqual(reader.read(), ["new ż"])
        remote.data = b"rotated native log\n"
        self.assertEqual(reader.read(), ["rotated native log"])


if __name__ == "__main__":
    unittest.main()

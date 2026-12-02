#!/usr/bin/env python3
"""One-shot console jobs with fresh native receipts and explicit visual proof."""
import hashlib
import json
import re
import time
from pathlib import Path

from client import positive_seconds, validate_id
from lifecycle import LifecycleError, one_control, owned_main, parse_not_after, ready_evidence, same_process, utc_now, utc_text
from console_state import cursor, write_state


class SmokeError(LifecycleError):
    pass

CLOSE_SOURCE_TOKEN = 'test-session-close-guard-v3'

def receipt(line):
    if "TRAVELER_TEST|" not in line:
        return None
    result = {}
    for part in line.split("TRAVELER_TEST|", 1)[1].strip().split("|"):
        if "=" not in part:
            raise SmokeError("Malformed native test receipt")
        key, value = part.split("=", 1)
        if not key or key in result:
            raise SmokeError("Ambiguous native test receipt")
        result[key] = value
    return result


def unsafe_transition(line):
    return any(marker in line for marker in ("ProcessUnconscious", "NoSave lock 'player_death'", "NoSave lock 'LoadingScreen'"))


def map_initialized(lines):
    """Observed native initialization order, not rendered map/pixel proof."""
    configured = False
    for line in lines:
        if unsafe_transition(line):
            return False
        if "GFX CONFIG UI [ MapMenu ]" in line:
            configured = True
        if configured and "[Script_MapTimer] UpdateData END" in line:
            return True
    return False


class ConsoleReceiptDriver:
    def __init__(self, lifecycle, *, source_token):
        if not isinstance(source_token, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,96}", source_token):
            raise ValueError("Explicit bounded native source token required")
        self.life = lifecycle
        self.source_token = source_token
        self.last_receipt = None
        self.map_checkpoint = None

    def _proof(self, proof):
        if not isinstance(proof, dict):
            raise SmokeError("Explicit console-open visual proof required")
        proof_id = validate_id(proof.get("id"))
        if proof.get("consoleOpenVerified") is not True or proof.get("consoleInputEmptyVerified") is not True:
            raise SmokeError("Console must be visually verified open with an empty input")
        observed = parse_not_after(proof.get("observedAtUtc"))
        if observed is None or not 0 <= (utc_now() - observed).total_seconds() <= 30:
            raise SmokeError("Console-open proof is stale or from the future")
        if not same_process(proof, self.life.session or {}) or type(proof.get("hwnd")) is not int:
            raise SmokeError("Console proof does not identify the owned process/window")
        path = Path(proof.get("evidencePath", ""))
        if not path.is_file() or path.stat().st_size == 0:
            raise SmokeError("Console visual evidence file is absent or empty")
        status = self.life.observe()
        target = owned_main(status["windows"], self.life.session)
        if (not target or target.get("hwnd") != proof["hwnd"] or not target.get("enabled") or
                status.get("foreground") != target["hwnd"]):
            raise SmokeError("Console proof target lost foreground; no refocus")
        consumed = self.life.directory / ("console-proof-" + proof_id + ".json")
        try:
            with consumed.open("x") as file:
                json.dump({**proof, "evidenceSha256": hashlib.sha256(path.read_bytes()).hexdigest()}, file)
        except FileExistsError as error:
            raise SmokeError("Console-open proof already consumed; no command replay") from error
        return target

    def _fresh(self, generation, operation, lines):
        fresh = self.life.remote_io(self.life.log.read)
        if getattr(self.life.log, "generation", 0) != generation:
            raise SmokeError("Native log rotated during command; receipt requires reconciliation")
        if fresh:
            with (self.life.directory / "console-receipts.log").open("a") as file:
                file.write("\n".join(fresh) + "\n")
            lines.extend(fresh)
        if operation != "end" and any(unsafe_transition(line) for line in fresh):
            raise SmokeError("Player death or loading transition invalidated smoke readiness")
        if operation=='prepare_close' and any("NoSave unlock 'TheTravelerVerificationSession'" in line for line in fresh):
            raise SmokeError('Owned save protection was released before game close; close proof invalidated')
        return fresh

    def execute(self, operation, proof, *, request_token, timeout=20):
        if operation not in ("begin", "status", "end", "prepare_close"):
            raise ValueError("Only native test begin/status/end/prepare_close commands are supported")
        if type(request_token) is not int or not 1 <= request_token <= 2147483647:
            raise ValueError("Positive 31-bit native request token required")
        self.last_receipt = None
        self.life.deadline = time.monotonic() + positive_seconds(timeout)
        if not self.life.exclusive or not self.life.session or self.life.session.get("state") != "fixture_loaded":
            raise SmokeError("Console job requires owned loaded fixture and exclusive desktop lease")
        reservation = self.life.directory / ("console-request-" + str(request_token) + ".json")
        expected_source=CLOSE_SOURCE_TOKEN if operation=='prepare_close' else self.source_token
        if reservation.exists():
            raise SmokeError("Native request token already used; reconcile instead of resubmitting")
        target = self._proof(proof)
        try:
            with reservation.open("x") as file:
                json.dump({"operation": operation, "sourceToken": expected_source, "requestToken": request_token}, file)
        except FileExistsError as error:
            raise SmokeError("Native request token already used; no command replay") from error
        health_path=self.life.directory/'console-session-state.json'
        write_state(health_path,{'schemaVersion':1,'healthy':False,'operation':operation,
                                 'requestToken':request_token,'identity':self.life.target(target)})
        self.life.remote_io(self.life.log.checkpoint)
        generation = getattr(self.life.log, "generation", 0)
        lines = []
        command = "traveler_test_" + operation + "(" + str(request_token) + ")"
        self.life.record("console-job", {"operation": operation, "requestToken": request_token,
                                        "sourceToken": expected_source, "command": command, "proofId": proof["id"]})
        # A failure/unknown outcome at either stage exits. Neither input is retried.
        typed = self.life.mutate("typekeys", target, text=command)
        if typed.get("inputDispatched") is not True:
            raise SmokeError("Console character delivery unconfirmed; Enter withheld")
        entered = self.life.mutate("key", target, key="ENTER")
        if entered.get("inputDispatched") is not True:
            raise SmokeError("Console Enter delivery unconfirmed; no replay")
        while True:
            self.life.remaining()
            self.life.observe()
            self._fresh(generation, operation, lines)
            matched = [fields for fields in (receipt(line) for line in lines) if fields is not None and
                       fields.get("operation") == operation and fields.get("ready_schema") == "2" and
                       fields.get("source_token") == expected_source and fields.get("request_token") == str(request_token)]
            if matched:
                # Drain once more after a process observation. Later native death in
                # this observed interval must override an earlier healthy receipt.
                self.life.observe()
                self._fresh(generation, operation, lines)
                matched = [fields for fields in (receipt(line) for line in lines) if fields is not None and
                           fields.get("operation") == operation and fields.get("ready_schema") == "2" and
                           fields.get("source_token") == expected_source and fields.get("request_token") == str(request_token)]
                fields = matched[-1]
                if fields.get("error") != "0":
                    raise SmokeError("Native test command rejected: " + fields.get("error", "missing error"))
                if operation == "end":
                    if fields.get("lock_owned") != "false" or fields.get("pause_owned") != "false":
                        raise SmokeError("Native cleanup did not release its owned lock/pause")
                elif operation=='prepare_close':
                    if (fields.get('closing_schema')!='1' or fields.get('close_prepared')!='true' or
                        not ready_evidence(['TRAVELER_TEST|'+'|'.join(k+'='+v for k,v in {**fields,'operation':'status'}.items())])):
                        raise SmokeError('Native close preparation did not retain healthy owned lock/pause')
                elif not ready_evidence(["TRAVELER_TEST|" + "|".join(key + "=" + value for key, value in fields.items())]):
                    raise SmokeError("Native command receipt does not prove healthy owned paused readiness")
                self.last_receipt = fields
                result = {"receipt": fields, "readyVerified": operation in ('begin','status'),
                          'closeProtectedVerified':operation=='prepare_close',"smokeVerified": False}
                write_state(health_path,{'schemaVersion':1,'healthy':operation in ('begin','status'),
                    'identity':self.life.target(target),'observedAtUtc':utc_text(utc_now()),
                    'receipt':fields,'logCursor':cursor(self.life.log)})
                self.life.record("console-receipt", result)
                return result
            time.sleep(min(.05, self.life.remaining()))

    def activate_viewport(self, *, open_map=False, timeout=15):
        """Left-click once; optional M needs native init plus later visual review."""
        if type(open_map) is not bool:
            raise ValueError("open_map must be an explicit boolean")
        self.life.deadline = time.monotonic() + positive_seconds(timeout)
        if (not self.life.exclusive or not self.life.session or
                self.life.session.get("state") != "fixture_loaded"):
            raise SmokeError("Viewport activation requires owned loaded fixture and exclusive desktop lease")
        if self.life.session.get("viewportActivationAttempted"):
            raise SmokeError("Viewport activation already attempted; reconcile instead of replaying input")
        status = self.life.observe()
        main = owned_main(status["windows"], self.life.session)
        if not main or not main.get("enabled") or status.get("foreground") != main["hwnd"]:
            raise SmokeError("Viewport activation target lost foreground; no refocus")
        viewport = one_control(self.life.inspect(main), lambda row: row.get("name") == "EditorViewport", "Owned UIA EditorViewport")
        if (viewport.get("type") != "ControlType.Pane" or type(viewport.get("nativeHandle")) is not int or
                viewport["nativeHandle"] <= 0 or viewport["nativeHandle"] == main["hwnd"]):
            raise SmokeError("Viewport must identify the unique native UIA child pane")
        x,y,width,height = viewport["rect"]
        left,top,right,bottom = main["rect"]
        if width <= 0 or height <= 0 or x < left or y < top or x+width > right or y+height > bottom:
            raise SmokeError("Viewport bounds lie outside the owned main window")
        self.life.session["viewportActivationAttempted"] = True
        self.life.persist()
        self.life.record("viewport-activation", {"viewport": viewport, "main": main, "openMapRequested": open_map})
        clicked = self.life.click_control(main, viewport)
        if clicked.get("inputDispatched") is not True:
            raise SmokeError("Viewport click delivery unconfirmed; no subsequent key")
        native_map = False
        if open_map:
            self.checkpoint_map(timeout=self.life.remaining())
            # M20 passed five warm native reopens; keep native/visual gates.
            # Other keyboard actions retain their existing timing.
            keyed = self.life.mutate("key", main, key="M", holdMs=20)
            if keyed.get("inputDispatched") is not True:
                raise SmokeError("Map key delivery unconfirmed; no replay")
            self.wait_map_initialized(timeout=self.life.remaining())
            native_map = True
        status = self.life.observe()
        current = owned_main(status["windows"], self.life.session)
        if (not current or current.get("hwnd") != main["hwnd"] or current.get("rect") != main.get("rect") or
                not current.get("enabled") or status.get("foreground") != current["hwnd"]):
            raise SmokeError("Viewport target changed after input; no refocus or retry")
        result = {"viewportInputDispatched": True, "gameInputActiveVerified": False,
                  "nativeMapInitialized": native_map, "mapRenderedVerified": False,
                  "consoleOpenVerified": False, "visualReviewRequired": True,
                  "capture": self.life.capture_window(current), "smokeVerified": False}
        self.life.record("viewport-activation-result", result)
        return result

    def stop_and_close(self, *, proof=None, request_token=None, timeout=60):
        """Retain native pause/save lock THROUGH normal game and editor closure."""
        deadline = time.monotonic() + positive_seconds(timeout)
        if not self.life.session:
            raise SmokeError("No owned lifecycle session")
        if self.life.session.get("state") == "fixture_loaded":
            if proof is None or request_token is None:
                raise SmokeError("Loaded fixture needs fresh console proof and protected-close receipt before close")
            self.execute("prepare_close", proof, request_token=request_token, timeout=min(20, timeout))
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SmokeError("Cleanup deadline expired; no subsequent close request")
        return self.life.close(timeout=remaining)

    def checkpoint_map(self, *, timeout=15):
        """Call BEFORE externally guarded one-shot M. Sends no input."""
        if not self.life.session or self.life.session.get("state") != "fixture_loaded":
            raise SmokeError("Map checkpoint requires an owned loaded fixture")
        self.life.deadline = time.monotonic() + positive_seconds(timeout)
        self.life.observe()
        self.life.remote_io(self.life.log.checkpoint)
        self.map_checkpoint = (getattr(self.life.log, "generation", 0), self.life.deadline)

    def wait_map_initialized(self, *, timeout=15):
        """Consume the prior EOF checkpoint; initialization is not pixel proof."""
        if self.map_checkpoint is None:
            raise SmokeError("A fresh pre-M map checkpoint is required")
        generation, deadline = self.map_checkpoint
        self.map_checkpoint = None
        self.life.deadline = min(deadline, time.monotonic() + positive_seconds(timeout))
        lines = []
        while True:
            self.life.remaining()
            self.life.observe()
            self._fresh(generation, "status", lines)
            if map_initialized(lines):
                result = {"nativeMapInitialized": True, "mapRenderedVerified": False, "visualReviewRequired": True}
                self.life.record("native-map-init", result)
                return result
            time.sleep(min(.05, self.life.remaining()))

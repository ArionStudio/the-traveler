#!/usr/bin/env python3
"""Bounded owned-clone preparation and correlated native console operations."""
import argparse
from pathlib import Path
import json
import hashlib
import time
import uuid

from client import DesktopRunner, positive_seconds
from lifecycle import Lifecycle, LifecycleError, owned_main, parse_not_after, utc_now, utc_text
from smoke import ConsoleReceiptDriver
from native_map import NativeMapDriver

SOURCE_TOKEN = "test-session-paused-v2"


class ScenarioLifecycle(Lifecycle):
    """Keep every inherited request/log wait within the scenario-wide budget."""
    operation_deadline = None

    def remaining(self):
        seconds = super().remaining()
        if self.operation_deadline is not None:
            bounded = self.operation_deadline-time.monotonic()
            if bounded <= 0:
                raise LifecycleError("Scenario deadline exceeded; state requires reconciliation")
            seconds = min(seconds,bounded)
        return seconds


class Scenario:
    def __init__(self, lifecycle):
        if not isinstance(lifecycle,ScenarioLifecycle):
            raise TypeError("Scenario requires its budgeted ScenarioLifecycle")
        self.life = lifecycle
        self.driver = ConsoleReceiptDriver(lifecycle, source_token=SOURCE_TOKEN)
        self.attempt_path = lifecycle.directory / "scenario-prepare.json"

    def _reserve_prepare(self, resume, map_mode):
        attempt = {"id":uuid.uuid4().hex, "mode":"resume" if resume else "start", "mapMode":map_mode,"stage":"lifecycle", "complete":False}
        if self.attempt_path.exists():
            previous = json.loads(self.attempt_path.read_text())
            if (not resume or previous.get("mode") != "start" or previous.get("failed") is not True or previous.get("stage") != "lifecycle" or
                    not self.life.session or self.life.session.get("state") != "project_open"):
                raise LifecycleError("Preparation already attempted; reconcile its recorded outcome before new input")
            # An explicit resume can finish a stable project_open transition, but
            # cannot replay fixture/viewport/console input from an earlier attempt.
            attempt["resumedAttempt"] = previous["id"]
            self._save_attempt(attempt)
        else:
            with self.attempt_path.open("x") as file:
                json.dump(attempt,file,indent=2)
        return attempt

    def _save_attempt(self, attempt):
        temporary = self.attempt_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(attempt,indent=2))
        temporary.replace(self.attempt_path)

    def prepare(self, *, resume=False, timeout=600, map_mode='keyboard'):
        if map_mode not in ('keyboard','native'):
            raise ValueError('map_mode must be keyboard or native')
        if type(resume) is not bool:
            raise ValueError("resume must be an explicit boolean")
        if not self.life.exclusive or self.life.not_after is None:
            raise LifecycleError("Preparation requires exclusive desktop and an explicit UTC authorization cutoff")
        if utc_now() >= self.life.not_after:
            raise LifecycleError("Desktop mutation authorization has expired")
        if resume and (not self.life.session or self.life.session.get("state") != "project_open"):
            raise LifecycleError("Explicit resume requires recorded project_open session")
        if not resume and self.life.session and self.life.session.get("state") != "closed":
            raise LifecycleError("Owned session already exists; explicit project_open resume or reconciliation required")
        deadline = time.monotonic() + min(600,positive_seconds(timeout))
        def remaining():
            value = deadline-time.monotonic()
            if value <= 0:
                raise LifecycleError("Scenario deadline exceeded; reconcile without replaying preparation")
            return value
        attempt = self._reserve_prepare(resume,map_mode)
        self.life.operation_deadline = deadline
        try:
            method = self.life.resume if resume else self.life.start
            method(timeout=min(180,remaining()))
            remaining()
            attempt["stage"] = "viewport"
            self._save_attempt(attempt)
            activation = self.driver.activate_viewport(open_map=map_mode=='keyboard',timeout=min(30,remaining()))
            if remaining() < 1:
                raise LifecycleError("Scenario deadline cannot cover bounded map settle")
            time.sleep(1)
            self.life.deadline = time.monotonic()+min(15,remaining())
            main = owned_main(self.life.observe()["windows"],self.life.session)
            if not main:
                raise LifecycleError("Owned main disappeared before console preparation")
            attempt["stage"] = "console"
            self._save_attempt(attempt)
            dispatched = self.life.mutate("key",main,key="CONSOLE")
            if dispatched.get("inputDispatched") is not True:
                raise LifecycleError("Console toggle delivery unconfirmed; no repeat")
            capture = self.life.capture_window(main)
            remaining()
            template = {"id":uuid.uuid4().hex, **self.life.target(main), "observedAtUtc":utc_text(utc_now()),
                        "evidencePath":capture["file"],"evidenceSHA256":hashlib.sha256(Path(capture['file']).read_bytes()).hexdigest(),
                        "windowRect":list(main['rect']),"consoleOpenVerified":False, "consoleInputEmptyVerified":False}
            result = {"state":"visual_pending", "session":self.life.session, "capture":capture,
                      "consoleProofTemplate":template, "nativeMapInitialized":activation["nativeMapInitialized"],
                      "mapMode":map_mode,"expectedVisualState":"map_console" if map_mode=='keyboard' else 'gameplay_console',
                      "visualPending":True, "readyVerified":False, "smokeVerified":False}
            attempt["complete"] = True
            attempt["stage"] = "complete"
            attempt["result"] = result
            self._save_attempt(attempt)
            self.life.record("scenario-prepare-result",result)
            return result
        except Exception as error:
            attempt["failed"] = True
            attempt["error"] = str(error)
            self._save_attempt(attempt)
            raise
        finally:
            self.life.operation_deadline = None

    def execute(self, operation, proof, *, request_token, timeout=20):
        return self.driver.execute(operation,proof,request_token=request_token,timeout=timeout)

    def finish(self, proof, *, request_token, timeout=60):
        return self.driver.stop_and_close(proof=proof,request_token=request_token,timeout=timeout)

    def map(self,operation,proof,*,request_token,map_token=None,timeout=20):
        return NativeMapDriver(self.life).execute_map(operation,proof,request_token=request_token,map_token=map_token,timeout=timeout)


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("prepare","execute","finish","map"))
    parser.add_argument("--host",default="windows-pc")
    parser.add_argument("--username",default="user")
    parser.add_argument("--evidence-dir",type=Path,required=True)
    parser.add_argument("--exclusive-desktop",action="store_true",required=True)
    parser.add_argument("--not-after",type=parse_not_after,required=True,help="Explicit UTC authorization cutoff")
    parser.add_argument("--timeout",type=lambda value:positive_seconds(float(value)))
    parser.add_argument("--resume",action="store_true",help="Prepare only from recorded project_open")
    parser.add_argument("--operation",choices=("begin","status","end","prepare_close","open","close"))
    parser.add_argument('--map-mode',choices=('keyboard','native'),default=None,help='Prepare only; keyboard remains the default')
    parser.add_argument('--map-token',type=int,help='Map status/close only; the accepted open request token')
    parser.add_argument("--proof",type=Path,help="Fresh explicitly reviewed empty-console proof JSON")
    parser.add_argument("--request-token",type=int)
    args = parser.parse_args(argv)
    if utc_now() >= args.not_after:
        parser.error("--not-after has expired; no desktop input authorized")
    if args.command == "prepare":
        if args.operation or args.proof or args.request_token is not None or args.map_token is not None:
            parser.error("prepare cannot issue a native console command")
    else:
        if args.resume:
            parser.error("--resume applies only to prepare")
        if args.map_mode is not None:
            parser.error('--map-mode applies only to prepare')
        if args.proof is None or args.request_token is None or not 1 <= args.request_token <= 2147483647:
            parser.error("execute/finish require --proof and a positive 31-bit --request-token")
        if args.command == "execute" and args.operation not in ('begin','status','end','prepare_close'):
            parser.error("execute requires --operation begin/status/end/prepare_close")
        if args.command == "finish" and args.operation is not None:
            parser.error("finish always performs protected prepare_close then normal close")
        if args.command=='map':
            if args.operation not in ('open','status','close'):parser.error('map requires --operation open/status/close')
            if args.operation=='open' and args.map_token is not None:parser.error('map open allocates the request token')
            if args.operation!='open' and (args.map_token is None or not 1<=args.map_token<=2147483647):parser.error('map status/close requires positive --map-token')
        elif args.map_token is not None:parser.error('--map-token applies only to map')
    return args


def main(argv=None):
    args = arguments(argv)
    controller = None
    try:
        proof = json.loads(args.proof.read_text()) if args.proof else None
        with DesktopRunner(args.host,username=args.username) as runner:
            controller = ScenarioLifecycle(runner,args.evidence_dir,exclusive_desktop=args.exclusive_desktop,not_after=args.not_after)
            scenario = Scenario(controller)
            if args.command == "prepare":
                result = scenario.prepare(resume=args.resume,timeout=args.timeout or 600,map_mode=args.map_mode or 'keyboard')
            elif args.command == "execute":
                result = scenario.execute(args.operation,proof,request_token=args.request_token,timeout=args.timeout or 20)
            elif args.command=='map':
                result=scenario.map(args.operation,proof,request_token=args.request_token,map_token=args.map_token,timeout=args.timeout or 20)
            else:
                result = scenario.finish(proof,request_token=args.request_token,timeout=args.timeout or 60)
            print(json.dumps(result,ensure_ascii=False))
            return 0
    except Exception as error:
        result = {"ok":False,"command":args.command,"error":str(error),"smokeVerified":False,"atUtc":utc_text(utc_now())}
        if controller:
            controller.record("scenario-failure",result)
        print(json.dumps(result,ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

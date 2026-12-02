#!/usr/bin/env python3
"""Drive the project-owned REDkit desktop worker through an existing SSH route.

Setup and run change the remote desktop/task state. Status and result are reads.
No credentials are stored; SSH uses the caller's normal keys and known_hosts.
"""

import argparse
import base64
import fcntl
import json
from pathlib import Path
import re
import subprocess
import time
import uuid


def ps_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


class Controller:
    def __init__(self, args):
        self.target = args.target
        self.remote = args.remote_dir.rstrip("/\\") + "/"
        self.task = args.task
        self.output = Path(args.output_dir).expanduser()
        self.output.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.editor_path = args.editor_path

    def ps(self, script):
        code = "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';" + script
        encoded = base64.b64encode(code.encode("utf-16le")).decode("ascii")
        if len(encoded) > 7000:
            raise ValueError("PowerShell command too long; upload a script instead")
        result = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", self.target,
             "powershell.exe -NoLogo -NoProfile -NonInteractive -EncodedCommand " + encoded],
            capture_output=True, text=True, timeout=40, check=False,
        )
        if result.returncode:
            raise RuntimeError(result.stderr[:1500] or result.stdout[:1500])
        return result.stdout.strip()

    def upload(self, local, remote):
        subprocess.run(
            ["scp", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
             str(local), self.target + ":" + remote],
            capture_output=True, text=True, timeout=40, check=True,
        )

    def read(self, remote):
        encoded = self.ps("[Convert]::ToBase64String([IO.File]::ReadAllBytes(" + ps_quote(remote) + "))")
        return base64.b64decode(encoded)

    def status(self):
        return self.ps("(Get-ScheduledTask -TaskName " + ps_quote(self.task) + ").State.ToString()")

    def setup(self, windows_user):
        # Preserve any task already used by a session.
        self.ps("if(Get-ScheduledTask -TaskName " + ps_quote(self.task) +
                " -ErrorAction SilentlyContinue){throw 'Task already exists; inspect first'};" +
                "New-Item -ItemType Directory -Path " + ps_quote(self.remote) + " -Force|Out-Null")
        self.upload(Path(__file__).with_name("worker.ps1"), self.remote + "worker.ps1")
        worker = self.remote.replace("/", "\\") + "worker.ps1"
        arguments = '-NoLogo -NoProfile -STA -WindowStyle Hidden -File "' + worker + '"'
        return self.ps(
            "$action=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument " + ps_quote(arguments) + ";" +
            "$principal=New-ScheduledTaskPrincipal -UserId " + ps_quote(windows_user) +
            " -LogonType Interactive -RunLevel Limited;" +
            "$settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 2);" +
            "Register-ScheduledTask -TaskName " + ps_quote(self.task) +
            " -Action $action -Principal $principal -Settings $settings|" +
            "Select-Object TaskName,State|ConvertTo-Json -Compress"
        )

    def result(self, ident):
        if not re.fullmatch(r"[a-z]+-[a-f0-9]{8}", ident):
            raise ValueError("Invalid job id")
        remote_json = self.remote + ident + ".json"
        if self.ps("Test-Path -LiteralPath " + ps_quote(remote_json)) != "True":
            return None
        data = json.loads(self.read(remote_json).decode("utf-8-sig"))
        (self.output / (ident + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        if data.get("Screenshot"):
            # Download only our known per-job path, never a filename from arbitrary UI text.
            (self.output / (ident + ".png")).write_bytes(self.read(self.remote + ident + ".png"))
        return data

    def run(self, action, payload):
        if not isinstance(payload, dict):
            raise ValueError("Job data must be a JSON object")
        if "id" in payload or "action" in payload:
            raise ValueError("Job id and action are assigned by the controller")
        if self.status() == "Running":
            raise RuntimeError("Previous desktop action is still running; inspect its result")
        ident = action + "-" + uuid.uuid4().hex[:8]
        job = {"id": ident, "action": action, "editorPath": self.editor_path, **payload}
        local_job = self.output / (ident + "-job.json")
        local_job.write_text(json.dumps(job, ensure_ascii=False))
        self.upload(local_job, self.remote + "job.json")
        self.ps("if((Get-ScheduledTask -TaskName " + ps_quote(self.task) +
                ").State.ToString() -eq 'Running'){throw 'Task started elsewhere; do not retry input'};" +
                "Start-ScheduledTask -TaskName " + ps_quote(self.task))
        print(json.dumps({"jobId": ident, "state": "started"}), flush=True)
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            data = self.result(ident)
            if data is not None:
                return data
            time.sleep(1)
        raise RuntimeError("Action still pending: " + ident + ". Read that result before sending another action.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, help="Existing SSH route, such as user@host")
    parser.add_argument("--remote-dir", default="C:/WitcherMod/verification/remote-redkit")
    parser.add_argument("--task", default="TravelerDesktopControl")
    parser.add_argument("--output-dir", default=str(Path.home() / ".cache/witcher-audit/remote-redkit"))
    parser.add_argument("--editor-path", default=r"C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3 REDkit\bin\x64_RedKit\editor.exe")
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup", help="Install the worker and create an Interactive Limited task")
    setup.add_argument("--windows-user", required=True, help=r"Logged-in desktop account, such as HOST\user")
    commands.add_parser("status", help="Read task state")
    result = commands.add_parser("result", help="Recover the existing result after an interrupted wait")
    result.add_argument("job_id")
    run = commands.add_parser("run", help="Run one bounded desktop action")
    run.add_argument("action", choices=["launch", "snapshot", "windows", "menus", "integrity", "maximize", "search", "invoke", "directclick", "hover", "focusgame", "click", "doubleclick", "gamekey", "key"])
    run.add_argument("data", nargs="?", default="{}", help="JSON payload; input actions require inspected expectedPid")
    args = parser.parse_args()
    if args.target.startswith("-") or any(c.isspace() for c in args.target):
        parser.error("Invalid SSH target")
    if any(c in args.remote_dir for c in '\n\r"'):
        parser.error("Invalid remote directory")
    controller = Controller(args)
    # Serialize callers on this host before touching the task's shared job.json.
    lock_path = controller.output / "controller.lock"
    with lock_path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Another controller is running; inspect its existing operation")
        if args.command == "setup":
            value = controller.setup(args.windows_user)
        elif args.command == "status":
            value = controller.status()
        elif args.command == "result":
            value = controller.result(args.job_id)
        else:
            value = controller.run(args.action, json.loads(args.data))
        print(json.dumps(value, ensure_ascii=False, indent=2))
        if isinstance(value, dict) and value.get("Success") is False:
            raise SystemExit(2)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from error

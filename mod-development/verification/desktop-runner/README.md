# Persistent REDkit desktop runner

Current session, 11 October 2026: the user authorized continued isolated work until project completion, then explicitly said the PC is in use and to continue local work. Desktop input is suspended until the PC is released. The exact created test save is loaded in candidate71; this does not establish catalogue, region or minimap acceptance.

The user requested minimum available graphics after observing about 3 FPS. [minimum_graphics.py](minimum_graphics.py) prepares the captured native Low preset plus disabled supported effects offline. It preserves unrelated input, locale, setup and viewport settings. [minimum_graphics_gate.py](minimum_graphics_gate.py) checks every minimum value against one exact owned-profile observation before a later fixture load. The old FXAA gate remains unchanged. A separate pinned launch candidate prefers NVIDIA with the engine vendor enum `1`; the existing Intel workaround uses `3`. Native NVIDIA selection, engine settings, minimum viewport/resolution and FPS still require Windows verification. Preparation has not changed the running worker or Windows settings.

User recovery instruction, 2026-10-08: hung owned REDkit test processes may be ended and restarted without another permission question. Match the process ID, start time and verification executable before ending it. Record forced termination honestly, preserve evidence, and protect unsaved user work. This supersedes the earlier normal-close-only restriction for hung test sessions.

Earlier native session, completed 2026-10-08 at 23:04 UTC: owned PID 5176 loaded Novigrad, opened the map and reached the custom Planner tab using the stock PageUp tab navigation. The Planner displayed eight objectives across six quests. Enter opened quest details, Escape returned to the list, and Right/Down/Enter selected and opened “Your list.” First-use stock tutorials required Space dismissal before continuing tab navigation. The action selection behaved correctly, but its white outline appeared left of the selected button. The geometry repair is compiled and reviewed; rendered acceptance remains pending. Evidence: `/mnt/data/user/agent-state/the-traveler/completion-20261008/native-planner-candidate-5176.json`.

This session ended with protected normal game/editor closure and the exact process absent. The final comparison verified all 89 personal save-related files unchanged, with no extra files. Test input ended at 23:00 UTC; the brief cleanup extension covered closure and verification only. These results do not establish that all earlier crashes are resolved or that the full feature list is complete.

This runner lets Linux submit REDkit desktop operations to one Windows process in the logged-in user's interactive session. It reuses the SSH/SFTP connection and loads Windows UI Automation and input helpers once. It replaces the older one-task-per-action helper in [remote-redkit](../remote-redkit/).

Status on 2026-10-08: cycle 17 completed the 18-step native manual-list sequence: explicit empty-list creation, add two different objectives, reorder, details, close/reopen the map, verify retained order, then remove both entries. The controlling agent reviewed every resulting capture; an independent reviewer checked the catalog, reordered list, retained order and final empty list. The fixture exposed eight revealed objectives across six quests. This is a bounded functional pass, not complete product acceptance.

The interface now labels each objective with its quest and shows the visible range and total quest/objective counts. “Your list” replaces “Selected stops.” The list contains only objectives explicitly added by the user; it does not claim a valid dependency order or navigable route. Cycle 17 found clipped empty-list guidance and repeated nonempty help covering the preview. The v5 correction is installed in the verification clone. Cycle 18 independently verified complete empty-list guidance, removal of the empty action strip, and the restored nonempty quest preview in English. Other locales and display sizes remain unverified.

Cycle 14 exposed malformed compiler output in the manual-selection UI: an implicit constructor omitted the class operand and underflowed the AVM2 stack. The explicit constructor repair changes only the support ABC; the native MapMenu ABC and 852 asset tags are identical. The [emitted-bytecode gate](../../native-ui-probe/BYTECODE-GATE.md) rejects that failing artifact and checks required owned initializer/method bodies in the repaired SWF and imported GFX. Cycle 16 separately found that PageDown reordered the list but also switched the stock CommonMenu to Inventory. Comma/period replace those reorder keys; cycle 17 verified that period reorders while keeping the Planner open. Compilation and native receipt success alone must never be treated as rendered acceptance.

The map-opening key is held for 20 ms. Earlier longer holds sometimes produced an empty CommonMenu; stock key-up handling can close a newly created MapMenu before configuration. That mechanism is consistent with the failure but has not been instrumented conclusively. Cycle 13 independently verified direct native map open/status/close through the verification helper, including fresh map initialization and rendered captures. This helper is a separate path, not evidence that keyboard opening passed.

Cycle 12 verified an eight-point visible local route. Dependency-valid planning and a usable global ground route remain unverified. Absolute dragging still produces excessive map displacement despite stable OS cursor measurements in cycle 13. Cycle 18 verified a small relative pan and zoom-out with the local route attached to the same map location. This single trial does not establish exact input-to-map distances or arbitrary repeatability.

Windows authorization ends at 2026-10-08 08:00 UTC (10:00 Warsaw). Mutations carry that explicit cutoff. Control stopped during cycle 15 when foreground and geometry changed. The user reported moving REDkit between monitors, a crash, and a manual restart, then explicitly released the desktop again. The cause of that crash is unconfirmed. The restarted verification clone and the later completed test cycles were closed normally. Cycle 21 finished at 07:32 UTC, before the cutoff. REDkit is closed, the worker task is stopped, and the personal editor INI was restored to its recorded before-automation bytes. The final cleanup receipt independently verifies those results.

All 80 save-related files matched their recorded hashes after cycle 16: 71 baseline files and nine older files independently downloaded by Steam at 06:05 local time. Their cloud log and supplemental manifest are archived. Cycle 18 later exposed an autosave incident: releasing the lock before Close Game allowed a timed autosave, and an older three-file set disappeared. All three were recovered with exact hashes from protected copies, including an existing Windows shadow copy, and restored. The test-created autosave was archived outside the live folder. The post-recovery comparison again matches all 80 original files with no unexpected live files. This was a changed-then-restored incident, not uninterrupted preservation. The original project, map resource and localization DB remain unchanged. Cycle 21 subsequently verified the protected-close implementation: it retained the owned save lock and pause until normal closure, produced no autosave event after preparation, and left all 80 save files unchanged. The personal INI was restored after editor exit. Durable evidence is under `/mnt/data/user/agent-state/the-traveler/windows-resume-20261008`; the functional report is `planner-journal-browser-ui-20261008-v4/native-functional-cycle17-20261008.json` under the same parent archive.

Cycle 21 also verified the reusable native-map driver through open, configured status, close and closed status. The controlling agent and an independent reviewer checked all four captures. The final 23 offline suites passed on the deployed sources. These results cover one English fixture and the observed desktop geometry. The full mod still needs persistent plans and dependency-aware ground routing. The final build is installed only in `C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/traveler_automation.w3edit`; the original project remains unchanged.

## Verified operating notes, 10 October 2026

These observations belong to source66 in owned PID 9716, native start `2026-10-10T13:12:55.7327540Z`. Review fresh captures before input in another session; the controls below are not permission to reuse its process or window IDs.

The copied editor's process-local `-useGpuByVendorId=3` argument selected Intel UHD and passed the load position where the earlier Microsoft Basic Render Driver/WARP run stalled. `3` is the engine's Intel vendor enum, not an adapter index or PCI vendor ID. No driver, global GPU setting or executable patch was required. The [static flag trace](/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/gpu-static-review/report.json) and [native adapter/load observation](/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/intel-native-observation.json) establish this machine-specific result, not a universal stall remedy.

| Task | Observed input and result |
| --- | --- |
| Open native map | Send `M` with `holdMs=20`, as in [isolated_session.py](isolated_session.py). |
| Reach Planner | From Map, individual `PAGEUP` actions traverse Quests, Character, Meditation, then Planner. Three first-use tutorial panels required their displayed Space/Continue action; they did not prompt again later in this session. Inspect each transition. `N` remains native Meditation. |
| Planner actions | Right enters action focus; Up/Down selects an action, Enter activates, Escape returns. |
| Goals settings | Inside the module, Right adjusts the selected value. Down from the last field focuses Apply. Right here is not a shortcut to Apply. |
| Cancel / Apply | Cancelling a mode-1 draft and reopening showed mode 0, “Fit nearby activities.” Explicit Apply showed mode 1, “Keep mission stages together,” with “Changes applied to this playthrough.” |
| Mouse targeting | Absolute runner clicks did not move the game's custom cursor in this session. Do not repeat a click blindly when the intended game target has not moved or highlighted; use the observed keyboard path or the bounded relative-cursor procedure in this guide. |

The [native UI acceptance report](/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/native-ui-acceptance66-observed-v1/report.json) pins the list/details/Back, Cancel/Apply, and unavailable-choice captures. It also records duplicated unavailable prose and an action outline extending into an adjacent button. Those are source66 observations; the separate UI repair needs its own rendered acceptance. They do not establish save/reload persistence.

Normal protected [`stop_and_close`](smoke.py) worked for this session: retain the owned pause and save lock through game/editor closure, then verify process absence. The [close receipt](/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/cold66-intel-dda120d6187a44049089c4e3dc9c2815/lifecycle/1791649084105114025-0757-close-complete.json) records `closed` and `cleanCloseVerified:true`.

Save request `660101` exposed a catalogue-identity defect: inserting the new save renumbered existing slot indices, so the completed-list guard rejected preserved filenames/types. Keep that attempt's uncertain outcome intact. The [bounded persistence repair](/mnt/data/user/agent-state/the-traveler/persistence-catalogue-identity67-linux-20261010-v1/report.json) permits that post-save renumbering while preserving strict pre-Save and pre-Load checks. Native67 [official compilation passed](/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/compile67-v2/logs/compile-combined67-receipt.json); warm save/load acceptance was still pending when these notes were recorded. This section makes no native67 runtime or complete-product claim.

## Files and ownership

| File | Purpose |
| --- | --- |
| [install.py](install.py) | Uploads the worker, verifies its SHA-256, sets task priority 4 and verifies that setting before starting its interactive task. |
| [worker.ps1](worker.ps1) | Serializes desktop operations, checks targets and writes immutable results. |
| [client.py](client.py) | Keeps one Paramiko SSH/SFTP connection for a sequence of requests. |
| [test_client.py](test_client.py) | Exercises submission, response validation, timeout recovery and transport reuse offline. |
| [lifecycle.py](lifecycle.py) | Drives the isolated clone through guarded startup, fixture load, capture and normal closure. Repeated cold acceptance remains bounded to the recorded trials. |
| [test_lifecycle.py](test_lifecycle.py) | Exercises process identity, exact dialogs, fresh load evidence, deadlines and loss of foreground without Windows. |
| [traveler_test_session.ws](traveler_test_session.ws) | Explicit verification-session commands and an owned no-save lock. Requires a separate native build/install. |

The installed directory is `C:/WitcherMod/verification/desktop-runner-v1`. The scheduled task is `TravelerPersistentDesktopV1`, runs as the logged-in user with Limited privileges and has an eight-hour execution limit. Its named mutex prevents two worker processes from operating concurrently in the same session.

Task priority must be **4 (Normal)**. The earlier installer omitted this setting, leaving the Task Scheduler default of 7 (Below Normal). The updated installer sets priority 4 for new tasks and changes only that field on existing settings, preserving other settings, actions, triggers and the interactive principal. It reads the task back before removing the stop marker or starting the worker; a mismatched priority stops installation. Five local tests, an independent source review and nine native PowerShell checks passed. The actual installation receipt confirms priority 4. [Microsoft documents the priority mapping](https://learn.microsoft.com/en-us/windows/win32/taskschd/tasksettings-priority).

On 2026-10-08, copied editor PID 5176 remained in a progressing `r4data` directory scan. Its measured CPU priority was Below Normal, I/O priority 1 and memory priority 2. At 22:28:02 UTC, the controlling agent normalized that exact owned process to CPU Normal, I/O priority 2 and memory priority 5; native status queries verified the changes. The agent observed the project window by 22:31 UTC, after the process had already been running for over 38 minutes. The replacement worker PID 14520 was reported at Normal with task priority 4. These observations support scheduling priority as a likely contributor to the slow scan; a fresh launch must verify inherited priorities and project-load time before claiming the startup issue resolved. They do not establish a fix for the separate gameplay crashes. Evidence is under `/mnt/data/user/agent-state/the-traveler/worker-task-priority-20261009-v1/`; the exact before/after process receipt is `completion-20261008/startup-hang-minidump-5176/priority-normalization.json` under the same parent archive.

The client writes a unique `<id>.tmp` job over SFTP, then renames it to `inbox/<id>.json`. The worker records `started/<id>.json` before execution and publishes `outbox/<id>.json` through an atomic rename. It does not rerun an ID with an existing result or an interrupted-attempt marker. Screenshots live in `captures/` and download only when requested. There is no new listening network service.

Receipt reads can recover once from a broken SFTP channel by opening a replacement channel on the same authenticated SSH connection. Recovery retains the original request ID and deadline and never resubmits input. A controlled Windows receipt-read timeout recovered the original result in 671 ms. This verifies the injected failure case, not every transport failure. The client, lifecycle, isolated-session and smoke regression suites passed 149 checks. Native evidence: `/mnt/data/user/agent-state/the-traveler/completion-20261008/client-recovery-native.json`.

## Install and connect

Windows must be powered on, logged in and have a usable unlocked desktop for physical input. SSH runs outside that desktop; the interactive task supplies the desktop process. Locking Windows, a secure UAC screen, or a disconnected RDP session can make input unavailable. The runner cannot log in or unlock Windows.

Current game automation requires reserved foreground time on Windows. Simultaneous human use of that desktop can steal focus and stop game input. Use a dedicated Windows test desktop or environment for unattended work alongside personal use; this tool does not make game input fully background. Working on Linux avoids competing for the Windows cursor, but Windows must remain reachable and its test desktop usable. The successful trial used about two minutes of exclusive foreground time. That is an observed trial condition, not a required wait in every recipe.

Linux needs Python 3, Paramiko, OpenSSH and the existing verified Windows SSH key. The client rejects unknown host keys. Use an existing environment with Paramiko rather than changing system Python.

From the repository root:

```bash
python3 mod-development/verification/desktop-runner/install.py --target user@windows-pc
```

Installation starts the worker, not REDkit. Updating requests a normal worker stop and waits up to eight seconds; if it remains busy, the installer refuses the update. It does not kill REDkit. An existing task is reused, so inspect its action/principal if someone changed the task manually. Installer success does not establish that the worker is responsive; send `ping` next.

For CLI commands, configure a dedicated SSH alias in `~/.ssh/config`:

```sshconfig
Host traveler-windows
    HostName windows-pc
    User user
```

Keep the existing verified identity configuration. Then:

```bash
python3 mod-development/verification/desktop-runner/client.py traveler-windows ping
python3 mod-development/verification/desktop-runner/client.py traveler-windows status
python3 mod-development/verification/desktop-runner/client.py traveler-windows benchmark --samples 20
python3 mod-development/verification/desktop-runner/test_client.py
```

Separate CLI invocations reconnect. Use one `DesktopRunner` instance, or the CLI `run` action, for a sequence that should share a connection. Benchmark measures read-only status calls, not project loading or complete test cycles.

Run all local automation checks without contacting Windows:

```bash
python3 mod-development/verification/verify-offline.py --suite automation
```

The lifecycle CLI takes `status`, `start`, `resume`, `capture` or `close`, plus `--evidence-dir PATH`. Mutating commands require `--exclusive-desktop` and stop when their target loses foreground. Optional `--not-after UTC` persists the authorization cutoff and attaches it to mutating worker jobs. `resume` accepts only the recorded `project_open` state and cannot replay an uncertain fixture load. Loading advances its timeout only on distinct native milestones, with an absolute ten-minute cap. The native load button is discovered by a DPI-scaled toolbar-anchor hover and the exact owned tooltip before clicking. Unexpected modals stop the operation without an automatic answer. The session binds commands to the launched process identity and exact verification project/save. It does not adopt an arbitrary running editor. The CLI handles lifecycle operations; the separate smoke API handles correlated console receipts.

The transport, lifecycle and acceptance suites run locally through `verify-offline.py --suite automation`. The client preserves request IDs after uncertain submission or malformed responses and never automatically repeats an input. Expired uploads cannot activate a new queued request. Lifecycle checks discard pre-rotation load evidence and reject results arriving after the command deadline. Socket timeouts bound individual operations; they are not preemptive cancellation of an already executing Windows action.

## Local checks and smoke API

Run the local transport, lifecycle and smoke checks without Windows:

```bash
python3 -m unittest discover -s mod-development/verification/desktop-runner -p 'test_*.py'
python3 mod-development/verification/desktop-runner/test_session.py --mutations
```

The native session checks execute the owned WitcherScript through syntax adaptation with native API effects stubbed. They prove decision and receipt behavior. They do not prove native input, rendering or restart durability.

`ConsoleReceiptDriver` in [smoke.py](smoke.py) uses an existing `Lifecycle` connection and owned session. Construct it with `source_token="test-session-paused-v2"`. The token names the receipt contract; verify deployed source hashes separately.

`activate_viewport(open_map=False)` locates the unique native UIA `EditorViewport` and left-clicks its centre once. It captures the result and reports `gameInputActiveVerified=false`. Review the capture or native input-state evidence before proceeding. Optional `open_map=True` adds one `M` with a 20 ms hold, a fresh log checkpoint and a bounded wait for map initialization. The first `M` can merely resume input. Missing map initialization is a failure, and the helper never repeats the key or claims that the map rendered. A persisted activation attempt prevents replay after an uncertain outcome.

For an already activated viewport, call `checkpoint_map()` before an externally guarded one-shot `M`, then `wait_map_initialized()`. The gate requires ordered fresh `GFX CONFIG UI [ MapMenu ]` and `Script_MapTimer` completion events. It returns `mapRenderedVerified=false`; inspect a fresh capture before Planner input.

Console execution requires an explicit recent visual proof containing `id` as a fresh UUID hex, exact `pid`, `startedUtc`, `hwnd`, `observedAtUtc` in UTC, `evidencePath` to the reviewed screenshot, `consoleOpenVerified=true` and `consoleInputEmptyVerified=true`. Open the console with unshifted `CONSOLE`; the driver never guesses console state or toggles it itself. A proof expires after thirty seconds and is consumed once.

Call `execute("begin"|"status"|"end", proof, request_token=TOKEN, timeout=20)` with a fresh positive 31-bit integer. The driver types the allowlisted command, sends Enter once, and waits for a fresh matching operation, schema, source and request token. Readiness comes from that exact receipt's health/owned-pause fields. Log rotation, death or loading reject the job. Timeouts retain uncertain worker IDs without repeating input. Tokens are reserved on disk once even across client restarts.

`stop_and_close(proof=..., request_token=...)` requires a matching protected-close receipt with both owned pause and save lock retained, then uses normal lifecycle closure. It never releases the lock with end before stopping the game. Pending load/close states require reconciliation. Successful input or console receipts never set `smokeVerified=true`.

## Scenario CLI

`scenario.py` reuses one SSH/SFTP connection for a bounded preparation or console job. Every command requires `--exclusive-desktop` and `--not-after` with a UTC cutoff. Use a new evidence directory for each cold cycle; preparation attempts persist and cannot be replayed after an uncertain result.

```bash
python3 mod-development/verification/desktop-runner/scenario.py prepare \
  --evidence-dir /mnt/data/user/agent-state/the-traveler/cycle-08 \
  --exclusive-desktop --not-after 2026-10-08T08:00:00Z
```

Preparation starts the owned clone, loads the fixed fixture, left-clicks the native viewport, sends one `M`, waits for fresh map initialization and a one-second settle, then sends one unshifted `CONSOLE` and captures. Its JSON result is `visual_pending`; neither console state nor health is self-certified. Review the image, then create a fresh console-proof JSON using the returned template and set both console verification fields only after confirming an open, empty console. The thirty-second proof age still applies.

Explicit `prepare --resume` is restricted to recorded `project_open`. If a prior preparation exists, only a failed startup at that lifecycle boundary can resume. An in-flight attempt, pending fixture load, viewport/console attempt or completed preparation cannot be repeated. Preparation has a scenario-wide deadline capped at ten minutes, including inherited native load-progress waits.

```bash
python3 mod-development/verification/desktop-runner/scenario.py execute \
  --operation begin --proof /path/to/fresh-console-proof.json --request-token 801 \
  --evidence-dir /mnt/data/user/agent-state/the-traveler/cycle-08 \
  --exclusive-desktop --not-after 2026-10-08T08:00:00Z
```

Use `--operation status` or `--operation end` with another reviewed proof and unique token for later commands. `finish --proof PATH --request-token TOKEN` requires the protected-close receipt retaining the save lock and pause, then requests normal game/editor closure. It preserves unresolved outcomes and never force-kills or repeats input. Images are reviewed by the caller; the CLI does not require a human confirmation flow or infer pixels from successful key delivery.

## Acceptance steps with image review

`acceptance.py` runs one reserved step at a time, in this order: `planner_list`, `planner_details`, `planner_return`, `planner_close`, `map_close`, `map_open`, `console_open`, `route_scan`. It starts from an already healthy owned fixture with a reviewed native map and closed Planner/console. Use `scenario.py` for native health begin/status/end and normal cleanup.

```bash
python3 mod-development/verification/desktop-runner/acceptance.py planner_list \
  --proof /path/to/reviewed-map.json --evidence-dir /path/to/cold-cycle \
  --exclusive-desktop --not-after 2026-10-08T08:00:00Z --timeout 30
```

The proof JSON identifies the current `pid`, `startedUtc`, `hwnd`, a unique hexadecimal `id`, `observedAtUtc`, `evidencePath`, its `evidenceSHA256`, `visualVerified:true`, and the reviewed `state`. States are `map`, `planner_list`, `planner_details`, `gameplay` or `console`. The `planner_list` action clicks the reviewed visible Planner entry; it sends no P key. Its proof additionally requires `plannerEntryVerified:true`, `windowRect:[left,top,right,bottom]` matching the reviewed current window, and `plannerEntryPoint:{"x":INTEGER,"y":INTEGER}` measured relative to that window’s top-left corner. Both coordinates must be nonnegative integers inside the window (booleans and fractional values reject). Review the actual button position; never copy coordinates from another capture. Each subsequent proof must review the preceding step's exact captured file/hash. Console proofs additionally require `consoleOpenVerified:true` and `consoleInputEmptyVerified:true`. Acceptance proofs and preceding captures must be at most 120 seconds old, allowing the observed model-review delay while retaining fresh native cursor, owner, process and foreground checks before input. Proofs are consumed once. The separate native-console driver still requires a thirty-second console observation.

If native initialization completed before the map fade finished, run `acceptance.py capture --evidence-dir PATH --exclusive-desktop --not-after UTC`. The API equivalent is `Acceptance(life).recapture(timeout=15)`. This sends only status/capture/log reads, supersedes the latest visual-pending image, preserves its full capture/hash/time history, and leaves input reservations unchanged. Review the new image before advancing. The persisted native log cursor covers intervening events across CLI restarts; death/loading, rotation, owned journal closure/binding changes and a cleared successful route stop recapture. Tail reads drain the observed EOF under the step deadline with a two-megabyte/eight-chunk cap; an oversized interval stops rather than skipping unread events. Partial lines remain buffered. Read-only recapture remains available after the mutation cutoff.

Every result remains `visual_pending` with `smokeVerified:false`. Native journal receipts bind the fresh open seed, owner, generation and request; route receipts bind the fresh GUI token/generation and scan result. Native map initialization does not prove that its fade finished. Review the map image before further screen input. Route drawing commands do not prove visible pixels or a usable ground route; zero-point failure/clear outcomes remain explicit failures to find geometry.

The route step uses `typekeys` followed by one Enter. Unicode `text` injection has not executed commands in the native REDkit console and is not used. Failed or uncertain step reservations cannot be replayed, including after restarting the client. Inspect the saved worker IDs, native log and step receipt, then perform separately verified native cleanup. This sequence does not yet test wheel/drag pan and zoom, tracked-quest equality, save-file equality, or repeated cold/warm acceptance automatically.

## Select a fresh target and capture

Targeted operations require the current `pid`, `hwnd` and exact `startedUtc` from `status`. Never copy a handle from an earlier editor process. REDkit's main process title can refer to an Asset Browser; choose the main window from the returned window list.

This example selects the largest visible editor window, inspects its controls and downloads a screen-region capture. It performs no game input:

```python
import sys
from pathlib import Path

sys.path.insert(0, "mod-development/verification/desktop-runner")
from client import DesktopRunner

with DesktopRunner("windows-pc", username="user") as runner:
    status = runner.request("status")
    assert status["ok"] and status["windows"], status
    window = max(status["windows"], key=lambda w:
                 (w["rect"][2] - w["rect"][0]) *
                 (w["rect"][3] - w["rect"][1]))
    target = {key: window[key] for key in ("pid", "hwnd", "startedUtc")}
    controls = runner.request("inspect", **target)
    print(controls)
    capture = runner.request("capture", **target)
    runner.capture_download(capture, Path("/tmp/traveler-desktop.png"))
```

`capture` uses `CopyFromScreen` and reports `targetPixelsVerified=false`. Occlusion or minimization can produce another window's pixels. Review the returned foreground handle and image before treating it as editor evidence.

`winappCapture` invokes the portable Microsoft `winapp 0.7.1` at `tools/winapp-0.7.1/winapp.exe` under the installed directory. The installer does not download that tool. Its default screenshot path uses Windows Graphics Capture, with native fallback when unavailable, and can capture GPU windows that are occluded. Inspect `toolOutput`, `toolError`, `toolExit` and the image; the worker's `captureMode` label alone does not verify which backend succeeded. Only the owned capture subprocess can be terminated after its eight-second timeout.

The pinned [official x64 ZIP](https://github.com/microsoft/winappCli/releases/download/v0.7.1/winappcli-x64.zip) has SHA-256 `d925d1e32cdc320b6d271f653fd2cd3c05b5d7558deb20d1b548bead77900fcf`. It is self-contained and requires no separate .NET installation. Keep it outside PATH and verify the archive before extracting. See [Microsoft's pinned UI documentation](https://github.com/microsoft/winappCli/blob/v0.7.1/docs/ui-automation.md).

## Actions and guards

| Action | Behavior and important condition |
| --- | --- |
| `ping`, `status`, `windows` | Worker/session health and visible editor windows. |
| `inspect` | UIA control tree, at most 250 nodes and depth five. |
| `menus` | Current native menu names and command IDs. |
| `focus` | Activates the validated window and verifies foreground ownership. |
| `capture`, `winappCapture` | Explicit screenshot, with the distinctions above. |
| `key` | Whitelisted key events with `holdMs` between 20 and 500, default 60. Use the validated action-specific hold; full map opening currently uses 20 ms. Single-key controls include X, Y, PAGEUP and PAGEDOWN; the key-sequence allowlist stays narrower. |
| `text` | Single line, at most 1,024 UTF-16 characters, eight-character chunks with foreground checks. Does not press Enter. |
| `typekeys` | Console-character key events, at most 160 characters from the supported ASCII set. Does not press Enter; delivery still needs a native console receipt. |
| `click`, `doubleclick`, `hover` | Window-relative coordinates, inside its bounds, with a process-ownership check at the point. |
| `moveRelative` | Experimental button-up motion from the current cursor, with no initial warp. Requires all explicit guards below. Integer `dx`/`dy` have `abs(dx)+abs(dy) <= 256` and cannot both be zero; duration 100–2,000 ms, 2–32 steps, each packet at most 32 units in total. |
| `dragRelative` | Experimental relative packets from the current cursor, with no initial warp. Requires exact clone target, exclusive foreground and cutoff; `dx`/`dy` are integers with `abs(dx)+abs(dy) <= 256`, duration 100–2,000 ms and 2–32 steps. Each packet has `abs(dx)+abs(dy) <= 32`. |
| `focused`, `childfocus` | Inspects or changes an editor-owned input child. Fresh handles and actual viewport state still matter. |
| `setValue` | Sets one exact owned non-password edit control, at most 2,048 single-line characters, with value readback. |
| `gamefocus` | Legacy right-click of the unique UIA `EditorViewport` center. It did not activate game input in cycle 05; use the verified left-click activation sequence below. |
| `invoke` | Invokes one uniquely named control; ambiguous or missing controls fail. |
| `menu` | Posts a command only if its ID exists in the current menu. It does not prove that the command is enabled or completed. |
| `launch` | Starts the configured Steam REDkit executable only when no `editor` process exists. Does not open a project. |
| `launchIsolated` | Starts the verified UUID-owned runtime at Welcome only. Requires the adopted full-copy artifact hashes, exact copied executable/config bytes, exclusive desktop and original copy cutoff. A durable per-runtime reservation prevents relaunch after an uncertain result. Native profile isolation remains a separate proof. |
| `close` | Requests normal window closure. Dialogs and asynchronous shutdown still require inspection. |

`dragRelative` uses OS relative-motion units, which can be affected by existing mouse acceleration and sensitivity. Its requested deltas are not a promise of screen-pixel distance or map distance. Cursor receipts keep DPI-aware screen drift and physical cursor coordinates separate. The worker reserves an owned reach envelope before each packet, rechecks the measured endpoint, stops if the cursor drifts by more than one pixel during a wait, and releases the button in `finally`. The 129-pixel moving-axis envelope is an experiment limit, not a measured OS acceleration factor; corner ownership checks do not prove every interior point is unobstructed. Mouse settings and the original absolute `drag` are unchanged. Native compilation, executor checks and one small native pan passed; wider repeatability remains unverified.

`moveRelative` sends only relative pointer packets. It rejects any of the five physical mouse buttons held before or between packets, and does not inject or release buttons. It checks process, foreground, geometry and cutoff before each increment and after each wait. Drift over one screen pixel during a wait aborts the job. The entire packet schedule is validated before dispatch; a small `steps` value can therefore be rejected even when the total delta is within 256 units.

Supply every guard explicitly from a fresh owned editor observation and the current desktop lease:

```python
result = runner.request(
    "moveRelative", timeout=5,
    pid=editor_pid,
    hwnd=main_hwnd,
    startedUtc=editor_started_utc,
    expectedRect=[left, top, right, bottom],
    exclusiveDesktop=True,
    requireForeground=True,
    notAfterUtc=authorization_cutoff_utc,
    dx=8, dy=0, durationMs=200, steps=4,
)
```

`expectedRect` contains absolute OS window edges, not width/height or game coordinates. `startedUtc` must match the process start exactly. `notAfterUtc` must be a future UTC authorization cutoff; the worker does not acquire a desktop lease from these fields. The current pointer must already be inside the owned window and have enough room for the reserved reach envelope.

The result identifies `relativePacketUnits="OS-relative-motion"`, `requestedDelta`, `requireButtonsUp=true`, `buttonDownInjected=false` and `nativeCursorVerified=false`. Review `cursorObservations`, `completedIncrements` and `inputOutcomeUnknown` before another action. An uncertain or partially dispatched job must not be replayed automatically. Native PowerShell/C# compilation and the actual C# mock passed. Cycle 23 independently verified relative positioning followed by a native Selected-row reorder in one English Novigrad fixture. Fresh screenshot calibration remains required; neither OS cursor movement nor `ok=true` proves that game cursor movement matched it.

Use a closed feedback loop for native mouse tests:

1. Keep the owned test pause and save protection held. Verify the current process/start/window, exclusive foreground and fully visible map with the console closed. Capture the custom game cursor and record the separate OS cursor observation.
2. Send one small button-up probe, such as `dx=8, dy=0, durationMs=200, steps=4`, then capture again. Compare the game cursor and map landmarks before making another move. Stop on unexpected pan, lost focus, uncertain delivery or an unobserved cursor.
3. Position toward the intended row using bounded relative packets and fresh captures. Do not derive a constant pixel multiplier from one movement or use absolute positioning to correct it. Cycle 23 observed acceleration and edge clamping in the OS cursor receipts.
4. Verify the intended selected row, target row and current native membership revision before a single `dragRelative`. Then require release confirmation, a fresh native successful move receipt and a reviewed capture showing the intended new order. A dispatched drag alone is insufficient.

The cycle-23 drag requested `(0,48)` relative units over 12 increments. Windows measured a 44-pixel vertical change and confirmed button release; the fresh native bridge receipt reported a completed, applied move with two rows. Reviewed captures changed Velen/Novigrad to Novigrad/Velen. This verifies that particular row-drag workflow, not a universal coordinate recipe or broader mouse/controller parity.

Before input, the worker validates the editor process name, session, start time and window owner. With `requireForeground=true`, it aborts on lost foreground instead of activating the editor again. Use this setting throughout an acquired game-input sequence. Without it, the worker intentionally activates its validated target. Key holds check foreground every ten milliseconds and release keys in `finally` when focus changes. Mouse releases also run in `finally`. Disabled main windows indicate a modal dialog and are rejected. Mutating jobs older than five seconds according to the Windows inbox file time are rejected. UTF-8 request decoding preserves Polish text.

The verified cycle-05 activation sequence is: locate the exact owned UIA `EditorViewport`, left-click its centre, send `M`, and wait for native map initialization and a rendered map capture. Main-window foreground or child focus alone left engine input stopped. Use unshifted `CONSOLE` to open the console; `TILDE` sends Shift and opened an overlay. Confirm a fresh empty console capture before typing. Matching schema-2 source/request/operation receipts then confirmed unattended commands. This still requires exclusive foreground desktop use.

Additional native observations from the isolated 9 October session `3a253ff1ec90457fb419f37db3b4c297`:

- Worker `click` coordinates are relative to the captured window, not the desktop. It adds the window's left/top internally.
- Send `CONSOLE` and `PAGEUP` as individual `key` actions. They are outside the narrower `keySequence` allowlist, which rejects the sequence before dispatch.
- `PAGEUP` advances the native top tabs toward Planner. First-use tutorials can consume input, so inspect the active tab and dismiss a visible tutorial with its displayed Space action. Do not assume four key deliveries mean four tab transitions. `N` remains native Meditation.
- In a checkpoint single-line editor, Enter accepts the field draft. In Notes, Enter inserts a newline; Tab then Enter accepts the text. The checkpoint's separate Apply action commits the drafts. Applying does not save the game.
- Within a run-settings module, Left/Right adjust the selected value. From the first settings row, Up enters the action controls; Enter on the highlighted Apply commits the draft. Do not use Right to reach Apply inside a module. Require the native "Changes applied to this playthrough" result.
- After adding two objectives, Do later immediately showed Deferred without Refresh. The native persistence Arm receipt captured two selected stops and one deferral. Save/load durability was still pending at this observation.

Evidence is under `/mnt/data/user/agent-state/the-traveler/completion-20261008/cold-session-3a253ff1ec90457fb419f37db3b4c297/lifecycle/`. These observations describe that installed build; review fresh pixels after layout or input changes.

`ok=true` means the operation completed without a worker error. `inputDispatched=true` means insertion or posting succeeded. Neither proves Play started, the map opened, a command ran, a save completed, or REDkit exited. Confirm the resulting UI, native logs and process state. Coordinates must come from the current layout; there is no resolution-independent coordinate recipe.

For a separately prepared and adopted full runtime copy, use the Welcome-only controller:

```bash
python3 mod-development/verification/desktop-runner/isolated_launch.py launch \
  --host WINDOWS_HOST --username WINDOWS_USER \
  --copy-directory /private/evidence/adopted-copy \
  --evidence-dir /private/evidence/welcome-launch --exclusive-desktop
```

The copy directory must contain the actual coordinator's `manifest.json`, `verified-copy.json`, `adopted.json`, `spec.json`, `copy.receipt.json`, `runtime-inventory.json` and `runtime-readback.json`. Their native counterparts must remain in the fixed owned `isolation-operations/<operationId>` directory. The controller derives the executable, profile title and cutoff from those proofs; callers cannot supply arbitrary launch paths or arguments. It does not upload artifacts, acquire foreground, open a project or load a save. Both the local attempt and worker launch reservation survive failures. Recover an uncertain request with `recover --request-id ORIGINAL_ID` using the same directories; do not repeat `launch`. `status` observes the exact new PID/start and Welcome window without input.

This launch path checks receipt bytes and critical runtime files again, rather than performing another atomic hash of the entire runtime. The native full-copy readback is the dependency evidence. A Welcome observation keeps `nativePathsVerified`, `gameplayAuthorized` and `saveTrialAuthorized` false. Validate fresh process-bound native root/save/settings paths with `isolated_profile.observe_bootstrap`, plus personal-file integrity, before authorizing any protected game test. Copied-editor launch and native isolation proof remain pending runtime verification.

UIA provider calls have no overall worker-operation deadline. A slow provider can hold the queue beyond the client's timeout despite the node cap. The worker's `health.json` is startup metadata, not a heartbeat. Use `ping` to establish responsiveness.

## Verification project and save protection

Run lifecycle tests in an owned verification clone. Back up and manifest the original project, editor configuration and game save directory before starting a test. A project clone does not isolate global REDkit settings, shared depot files, game saves, Steam Cloud or other user data. The installer performs none of these backups or restorations.

The current startup configuration points at `C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/traveler_automation.w3edit`. The personal project baseline is `C:/WitcherMod/project/the_traveler/the_traveler.w3edit`. Preserve both until reconciliation completes. The remote backup directory is `C:/WitcherMod/verification/desktop-runner-v1/baseline`, containing the original `r4LavaEditor2.ini`, `gamesaves/` with 71 files totaling 30,658,869 bytes, and `saves-manifest.json` with names, lengths and SHA-256 values. Those backup counts do not prove that the current saves are unchanged.

Private local evidence contains `r4LavaEditor2.before.ini` and `r4LavaEditor2.test.ini`. Restore the original personal INI only after confirming REDkit has closed normally, to avoid its shutdown overwriting the restoration. Compare current saves with the manifest before reporting save preservation. Save comparisons passed after cycles 03 and 05. Final INI restoration remains pending while further verification cycles run.

When the verification script is separately installed and Play has a player/world, explicit console commands are available:

```text
traveler_test_begin(501)
traveler_test_status(503)
traveler_test_prepare_close(504)
```

Use a fresh unique positive request token for every command; the numbers above are examples already consumed in cycle 05. Continue only after a matching schema-2 `TRAVELER_TEST` receipt reports a healthy alive player, no loading/fade/black screen, `ready=true`, and both the owned save lock and owned gameplay pause. Use scenario.py finish for automated shutdown; it keeps the owned save lock and pause active through normal game/editor closure. Explicit manual end allows saves again and is not a shutdown step. The script owns one transient lock and refuses to release a possibly recycled handle after a world change. It does not automatically run at game start or persist fields into a save.

A no-save lock is not save-directory isolation. Forced checkpoints may bypass locks, and shutdown/crash behavior still needs native evidence. Keep the backup and compare save manifests after the test. Do not infer save protection merely from official compilation or a successful input request.

## Timeout and recovery

1. If the client returns exit code 2 with `outcome="unknown"`, retain its request ID. Do not submit another copy of the input.
2. Reconnect and recover that same ID:

   ```bash
   python3 mod-development/verification/desktop-runner/client.py traveler-windows result --id <32-character-request-id> --timeout 15
   ```

3. If there is no result, inspect the worker task, process and that ID's `started/` entry. A client timeout does not cancel the worker. Reconcile the editor/game state before issuing new input. Preserve interrupted markers and results as evidence.
4. To stop the worker normally, create `stop.request` in its installed directory and wait for the scheduled task to stop. The worker checks the file between batches, so a blocked operation can delay stopping. Never force-kill REDkit to recover the automation worker.
5. After an update or restart, send `ping`, rediscover editor windows, obtain fresh target fields and verify the current mode. `launch` and `close` remain explicit actions. Reopen the verification clone only after confirming the original editor's normal closure and save state.

For the next resume, first reconcile the existing scheduled task and worker, pending inbox/started/outbox IDs, editor processes, current project and save-lock state. Check the latest dated completion receipts; do not infer current state from an older run. Do not assume Windows became clean merely because SSH stopped responding, and do not launch a second editor or overwrite startup configuration before this check. Preserve the baseline, then complete save comparison and normal-close INI restoration.

## Native evidence and timing limits

### Manual selected-stop acceptance

The controlling agent can run the complete lifecycle without asking the user to launch, stop or close REDkit. Windows must remain unlocked and reserved for the stated desktop lease. The agent still reviews fresh images between actions; a receipt or compiler exit code cannot certify what the user sees.

Use a new evidence directory for each cold cycle. Reconcile the existing worker, editor identity, pending request IDs and save baseline before starting; a new directory does not reset native state. The owned project is `C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/traveler_automation.w3edit`; the fixture is the preserved `baseline/gamesaves/AutoSave_11eed1_7ea49800_4ee2eca.sav` under the same verification root. Do not substitute the personal project.

Every new cold `prepare` or `Lifecycle.start` now backs up the current live save directory before launching the editor. The scope is every regular file in `C:/Users/user/Documents/The Witcher 3/gamesaves`, including Steam saves, JSON/PNG companions and `steam_autocloud.vdf`; it does not filter by save extension. The fixed read-only Windows command hashes the source files. Missing hashes are downloaded into the private Linux cache `/mnt/data/user/agent-state/the-traveler/save-cache-v1`; reused cache files are hashed again. A second source manifest must match the first, and every cached file must still match before the complete cycle manifest is written and synced. Failed reads, changed files, directories/symlinks, corrupt cached content or exceeded bounds prevent launch. Bounds are 512 files, 128 MiB per file and 512 MiB total.

The cycle contains `save-snapshot-attempt.json` and, only after successful backup, `save-snapshot-before-launch.json`. The latter records each exact filename, byte count, SHA-256, modification identity and cached path; the owned editor session references it. Hash-command failures also preserve `save-hash-failure-*.json` with the exit code, source/script hashes and error, plus observed raw stdout/stderr files capped at 64 KiB and 8 KiB. The receipt marks any retained-output truncation and does not claim complete output after an interrupted read. PowerShell progress is suppressed before module initialization; nonempty stderr and nonzero exit codes still reject the backup. Cycle 20 verified that the old progress output blocked launch rather than silently weakening that gate. A failed attempt cannot be replayed automatically. Existing-project `--resume` never creates a retrospective backup or claims that it protected the original launch. The source comparison is observational: another process could change files after the final comparison, so normal protected close and final full-directory comparison remain required.

An existing owned local archive can seed the cache without contacting Windows. This command verifies the actual archive files and copies their content; it never hard-links mutable archive files or restores anything on Windows:

```bash
python3 mod-development/verification/desktop-runner/save_snapshot.py seed \
  --manifest /mnt/data/user/agent-state/the-traveler/windows-resume-20261008/saves-before-protected-close19-v2/manifest.json
```

Seeding reduces later downloads but does not replace the fresh prelaunch source hash and comparison. Cycle 21 verified this prelaunch path on Windows: its complete manifest contains all 80 files, 34,243,339 bytes, 78 verified cached files and two downloaded files totaling 1,188,248 bytes. The subsequently launched owned session references that manifest. Its later protected shutdown completed normally, and the final hash comparison found the same 80 files with no differences or unexpected additions. Evidence is `windows-resume-20261008/cycle21/save-snapshot-before-launch.json` and `windows-resume-20261008/after-protected-close21-save-integrity.json` under `/mnt/data/user/agent-state/the-traveler`. These observations do not claim atomic source isolation or guarantee every future shutdown.

The following commands use shell variables supplied by the operator: `cycle` is a new evidence directory, `cutoff` is an explicit future UTC cutoff, and each `*_token` is a fresh positive 31-bit request token. Each proof file is written only after reviewing its corresponding capture.

```bash
python3 mod-development/verification/desktop-runner/scenario.py prepare \
  --evidence-dir "$cycle" --exclusive-desktop --not-after "$cutoff"

python3 mod-development/verification/desktop-runner/scenario.py execute \
  --operation begin --request-token "$begin_token" \
  --proof "$cycle/console-begin-proof.json" \
  --evidence-dir "$cycle" --exclusive-desktop --not-after "$cutoff"

python3 mod-development/verification/desktop-runner/manual_acceptance.py open \
  --proof "$cycle/map-proof.json" \
  --evidence-dir "$cycle" --exclusive-desktop --not-after "$cutoff"

python3 mod-development/verification/desktop-runner/scenario.py finish \
  --request-token "$close_token" --proof "$cycle/console-close-proof.json" \
  --evidence-dir "$cycle" --exclusive-desktop --not-after "$cutoff"
```

These commands are milestones, not a batch to run without intervening checks:

1. `prepare` launches the owned clone, loads its fixture, activates the viewport, opens the map and console, and captures the result. Inspect the image and complete the returned console proof template. Console proof requires the exact PID/start/handle, a unique proof ID, capture path and UTC observation time, with the console visibly open and its input empty. It expires after 30 seconds and is consumed once. `--resume` is limited to a recorded `project_open` boundary; it is not a general retry flag.
2. `execute --operation begin` acquires the owned save lock and pause. Require a fresh correlated `TRAVELER_TEST` receipt with `ready_schema=2`, `source_token=test-session-paused-v2` and the chosen request token. The driver checks live player/world health, loading/fade/black-screen flags and owned lock/pause. A later death or loading line invalidates an earlier healthy receipt. Close the console with one guarded `CONSOLE` key through the existing `Lifecycle.mutate` path, capture again and review that the map is visible with the console closed. This transition is not a `scenario.py execute` operation.
3. Run the 18 manual steps below one at a time. Review each resulting capture before writing the next proof. The final removal also needs explicit image review; there is no following step to consume that proof automatically.
4. After the final review, use guarded input to close the Planner to the map, open the console once and capture a fresh, empty-console proof. `finish` sends correlated `traveler_test_prepare_close`, requires retained owned lock/pause, invokes native Close Game with its exact confirmation, and closes the owned editor normally. Protection stays held while the game remains alive; normal process destruction disposes of the transient state. Require `state=closed`, `cleanCloseVerified=true` and disappearance of the same PID/start identity. If normal close fails, protection remains armed; there is no automatic unlock, `end`, force kill or input retry.
5. Compare all recorded save-related hashes, preserve any independently explained additions, and restore the personal INI only after final normal closure. Session end and process exit do not replace save comparison. Archive the final reviewed image and a scoped acceptance decision separately from the structural receipts.

`manual_acceptance.py` is a separate one-shot flow; import does not contact Windows or alter the browser/route acceptance state. Repeat its CLI command with the next exact step name and a fresh proof. The current sequence is:

| Step names, in order | Input | Required visible outcome |
| --- | --- | --- |
| `open`, `selected_empty`, `begin_empty` | Reviewed Planner-entry click, Right, Y | Planner, Your list, then explicit empty-list creation. |
| `known`, `add_first`, `next_known`, `add_second` | Left, X, Down, X | Two different revealed objectives added from Known. |
| `selected`, `move_first_down` | Right, **Period** | Two selected objectives reordered while the Planner stays open. |
| `details`, `back` | Enter, Esc | The selected objective's details, then the same list. |
| `planner_close`, `map_close`, `map_open`, `reopen` | Esc, M, M held 20 ms, reviewed Planner-entry click | Full map closure and reopening, then a fresh Planner binding. |
| `selected_retained`, `remove_first`, `remove_last` | Right, X, X | Exact retained order, one remaining objective, then an empty list. |

Do not use PageDown for reordering: cycle 16 changed the native store but also switched the stock CommonMenu to Inventory, so that visual acceptance failed. Period passed in cycle 17. Each invocation reserves one step and returns `visual_pending`, with `smokeVerified=false`. An unknown or failed reserved step cannot be replayed; reconcile its immutable worker ID, input outcome and native logs first.

Manual `open` and `reopen` also require `plannerEntryVerified:true` and a fresh `plannerEntryPoint:{"x":INTEGER,"y":INTEGER}` relative to the exact reviewed window rectangle. They click the visible entry and send no P key. Invalid/missing points reject before reservation; a failed or uncertain dispatched click remains reserved and cannot be replayed. Manual proofs require the exact preceding capture path/hash, current editor PID/start/handle, `visualVerified=true`, `observedAtUtc` no older than 120 seconds, the required `state`, and current `windowRect` as four screen edges. Action-specific facts include an actually visible New empty list button and absent previous list with integer `selectedCountVerified=0`, the active tab, a different second Known stop, enabled Add/Move/Remove controls, and reviewed retained order. `begin_empty` never discards a previous list. An initialized empty list after removal is not a fresh uninitialized list. Use `capture` to refresh pending visual evidence without input; if the monitor, window geometry, foreground, process, browser binding or native map context changed, obtain fresh evidence rather than reusing an old proof.

Native receipts correlate the positive UI dispatch token with bridge publication and store epoch/revision/count. UI acceptance legitimately reports request zero after consuming its pending request and may precede the publication log; the runner accounts for this. Reopen requires a fresh map/browser binding and unchanged same-GUI store epoch/revision/count. Exact stop identities, order, localization, details and visible rendering remain screenshot-review facts. No selected dependencies, navigation, quest tracking, completion or save persistence are inferred. Geometry checks use fresh observations before dispatch, during waiting and after capture; they are observations, not an atomic guarantee against a window change inside the existing single-key worker action.

Cycle 18 exposed a cleanup defect: `end` released protection while the game was alive, and a queued autosave then wrote and rotated save-related files. Automated finish must never use that sequence. Ordinary explicit manual `end` still releases an unarmed session and may allow saves; it is not the automated shutdown command. Once protected close is armed, `end`, new test actions and repeated preparation reject with error 14. The guarded close receipt requires `source_token=test-session-close-guard-v3`, `ready_schema=2`, `closing_schema=1`, `close_prepared=true`, error zero and all owned health/lock/pause fields intact. The driver rejects an observed verification-lock unlock before Close Game. The corrected helper passed its official isolated build and was deployed to the clone. Cycle 21 finish token 2190 then passed that retained-protection receipt, returned `state=closed` with `cleanCloseVerified=true`, and preserved all 80 expected save-directory files with no extras. Evidence is `cycle21/console-session-state.json`, `cycle21/session.json` and `after-protected-close21-save-integrity.json` beneath the archive above. An older installed helper cannot satisfy the new receipt gate. No script teardown hook unlocks the session during game unload.

Cycle 17 completed this 18-step functional sequence with agent-reviewed captures, same-GUI retention and final empty count. Its archive is `windows-resume-20261008/cycle17` under `/mnt/data/user/agent-state/the-traveler`; `manual-acceptance-state.json` records `nextIndex=18`, epoch 1, revision 7 and count 0. Its normal-close receipt records `cleanCloseVerified=true` while retaining `smokeVerified=false`. The functional review, save comparison and pause/lock cleanup are separate evidence. This pass does not certify the later v5 layout, every locale's typography, dependency-valid ordering, global routes or restart persistence.

Cycle 21's final cleanup completed at 07:32:15 UTC. The local before-automation INI was restored and hash-verified after normal editor closure; its difference from the remote baseline was reconciled and both backups preserved. The original project, map resource and localization database hashes remained unchanged. The final receipt records no editor process, no worker PID, task state `Ready`, and no save events after protected close preparation. Evidence is `windows-resume-20261008/final-cleanup21/receipt.json`; the combined cycle report links that receipt, all four independently reviewed map captures and the exact save comparison.

### Explicit native map lifecycle probe

The installed clone source is `C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/scripts/local/travelerprobes/traveler_test_map_lifecycle.ws`. The verified local source SHA-256 is `372c9d860835493c0987cb3cf6b0b74e4589d3488d0354d9ef966bbfcc1e4a15`, as recorded in `manual-selection-ui-20261008-v1/deployment-manifest-v3.json`. Compare the deployed source before interpreting a new trial; the marker below identifies the protocol, not the file hash.

This is an explicit diagnostic path, separate from the keyboard acceptance sequence. The optional mode and guarded driver completed native cycle 21: open token 2110 returned `requested`, status 2111 returned `configured`, close 2112 returned `closing` and status 2113 returned `closed`. The controlling agent reviewed the map opening and return to gameplay in the corresponding captures, with the console open and empty. The driver still returns `visual_pending` with render/keyboard/smoke verification flags false; screenshots and reviewed claims remain separate. Protected final shutdown also passed, as recorded above. Keyboard preparation remains the default. To avoid a first M input, prepare with:

```bash
python3 mod-development/verification/desktop-runner/scenario.py prepare \
  --map-mode native --evidence-dir "$cycle" \
  --exclusive-desktop --not-after "$cutoff"
```

Native mode activates the viewport, attempts one console toggle and captures the result. It does not send M, begin a test session or open the map implicitly. The image can still show gameplay if the startup toggle was swallowed; do not type commands or replay that reserved toggle automatically. Reconcile the observed state and obtain fresh, positive empty-console proof before using `execute --operation begin` as above. The session driver persists its correlated healthy receipt, process/window identity and native-log cursor in `console-session-state.json`; a failed, unknown or ended session command invalidates that health proof. Map commands require a healthy receipt no older than 120 seconds, a fresh empty-console proof no older than 30 seconds, exact capture SHA-256 and current `windowRect`. An explicit successful session `status` refreshes health without starting another session.

`scenario.py map` exposes only the native map helper's three operations. Each invocation needs a new reviewed console proof and increasing request token:

```bash
python3 mod-development/verification/desktop-runner/scenario.py map \
  --operation open --request-token "$map_open_token" \
  --proof "$cycle/map-open-console-proof.json" \
  --evidence-dir "$cycle" --exclusive-desktop --not-after "$cutoff"

python3 mod-development/verification/desktop-runner/scenario.py map \
  --operation status --map-token "$map_open_token" --request-token "$map_status_token" \
  --proof "$cycle/map-status-console-proof.json" \
  --evidence-dir "$cycle" --exclusive-desktop --not-after "$cutoff"
```

Use the same form with `--operation close` only after configured status, then another `status` with a newer token to observe closure. `scenario.py execute` allows only session `begin`, `status`, explicit manual `end` and diagnostic `prepare_close`; arbitrary console commands are rejected. Normal automated shutdown uses `finish`, which prepares close itself. Do not explicitly arm close and then call `finish` again: repeated preparation fails closed, and the recorded armed state must be reconciled before normal lifecycle closure. `native-map-request-<token>.json` reserves each attempt and records immutable worker input IDs. `native-map-state.json` binds the fixed open token to the exact editor identity and last observed phase. The driver drains bounded intervening native logs before input and after capture, rejecting rotation, foreign transitions, health loss, geometry changes and lost foreground. A status call can inspect an uncertain transition with a new token; it cannot replay the attempted open or close.

The underlying allowlisted native calls are:

```text
traveler_test_map_open(openToken)
traveler_test_map_status(openToken, newerRequestToken)
traveler_test_map_close(openToken, stillNewerRequestToken)
traveler_test_map_status(openToken, nextRequestToken)
```

Supply actual positive integer tokens, strictly increasing for every helper call in that game instance. `openToken` stays fixed as the transition identity. Open must produce `requested`; status may first report `pending` or `allocated`. Wait for a correlated `configured` status before closing: that call claims the exact native CommonMenu/MapMenu handles. Issue close once, then status with fresh tokens until `closed`. Do not repeat an uncertain open/close or mix keyboard map closure into a claimed helper transition. Rejected or unknown context requires reconciliation; the helper never closes an unrelated menu.

Match `TRAVELER_TEST_MAP`, `schema=1`, `source_token=native-map-lifecycle-v1`, the operation, request token and fixed map token. Require empty `reason` for successful phases. `request_accepted=true` proves native request acceptance; `configured=true` proves the owned MapMenu's configuration fields. All receipts deliberately report `ready=false`, `render_verified=false`, `keyboard_verified=false`. Review fresh map/gameplay captures for visible opening and closure. The cycle 13 native helper trial is evidence for this direct path only; it cannot certify M-key handling or substitute for the full manual-list trial.

### Copied-runtime checkpoint persistence trial

`isolated_persistence.py` is a separate, opt-in broker for one save/reload test.
Its native source is `traveler_isolated_persistence.ws`. Install the inert file
only as a verification-project patch while the editor is closed, with the
ordinary installed-editor launch guard already active. The copied Welcome
process loads no project scripts; observe its Root, Base, save and settings paths
and attach the isolation proof before loading the project. The ordinary
installed-editor launch must stay blocked while this probe is present, and the
exact probe must be removed before an installed-editor launch. It depends on the existing checkpoint, selection and
protected-session scripts; placing it in the base `r4data/scripts` layer is not
a supported integration. Do not include it in the ordinary project or product.

Construct `IsolatedPersistenceDriver(lifecycle, manifest, bootstrapProof,
copyReceipt, attachment=isolatedAttachment)` after loading the owned fixture.
The attachment is the unchanged `isolated-attachment.json` created while the
Welcome proof was fresh. It remains historical; the broker never re-dates it or
claims Welcome is still open during gameplay. Before every stage the broker
reads the live copied executable/hash, native paths and both save memberships.
The raw editor log is bounded to 64 MiB and read in batches; receipts record its
actual byte/hash/header observations and any append growth. No filtered excerpt
is presented as the whole current file.

While an official-runtime copy is running, inspect immutable `copy.receipt.json` or read mutable progress through PowerShell `File.Open` with `FileShare.ReadWrite | FileShare.Delete`. Do not poll `copy.progress.json` with SFTP: a reader without delete sharing caused the v4 atomic-progress publication failure. The v6 nine-case native cache fixture passed; it does not prove completion of the running full copy.

The reusable `isolated_prepare.py` helper accepts `--personal-snapshot` pointing
to an explicit complete `save_snapshot` backup receipt. It verifies the receipt
schema, exact names/counts and every real cached file's bytes/hash locally, then
compares the same full personal membership before and after native log transfer.
Both integrity receipts bind the selected snapshot's raw SHA-256. Use a fresh
snapshot after an authorized user game session changes autosaves; do not restore
old autosaves or claim the historical baseline stayed unchanged. The optional
historical 71-plus-nine default is retained for old callers and still rejects
any current mismatch. Invalid or partial snapshots reject before connection;
a valid older backup does not bypass the fresh live comparisons.

From the repository root, supply the adopted copy directory, its exact copied
Welcome `launched.json`, a fresh complete personal snapshot receipt, and a new
evidence directory:

```bash
python3 mod-development/verification/desktop-runner/isolated_prepare.py stage-and-load \
  --copy-directory "$ADOPTED_COPY_DIR" \
  --owner "$LAUNCHED_RECEIPT" \
  --personal-snapshot "$PERSONAL_SNAPSHOT_RECEIPT" \
  --evidence-dir "$NEW_EVIDENCE_DIR" \
  --exclusive-desktop --not-after "$AUTHORIZED_CUTOFF_UTC"
```

For an already loaded copied session, use `isolated_session.py` rather than the
ordinary `scenario.py`/acceptance CLIs: those constructors use the installed
editor’s log. The copied-session client reconstructs the exact durable attachment
and its copied `FreshLog`; it never launches, loads, saves or unlocks anything.
Start with a read-only capture:

```bash
python3 mod-development/verification/desktop-runner/isolated_session.py capture \
  --manifest "$ADOPTED_COPY_DIR/manifest.json" --owner "$LAUNCHED_RECEIPT" \
  --bootstrap-proof "$NEW_EVIDENCE_DIR/proof.json" \
  --fixture-spec "$NEW_EVIDENCE_DIR/fixture/fixture-spec.json" \
  --fixture-receipt "$NEW_EVIDENCE_DIR/fixture.receipt.native.json" \
  --evidence-dir "$NEW_EVIDENCE_DIR/lifecycle" \
  --exclusive-desktop --not-after "$AUTHORIZED_CUTOFF_UTC"
```

With the same attachment arguments, `key --key CONSOLE --proof PATH` or
`click --proof PATH` requires a reviewed capture produced by this client within
30 seconds. The proof identifies its exact file/hash, PID/start/HWND and
`windowRect`, has a fresh unique hexadecimal `id`, `observedAtUtc` and
`visualVerified:true`. A key additionally needs `keyActionVerified:true` and the
exact `key`; a click needs `clickTargetVerified:true` and window-relative
`clickPoint:{"x":INTEGER,"y":INTEGER}`. Coordinates must lie inside the reviewed
window. N, F and C are allowlisted only to test the preserved native meditation,
tracked-quest and zoom actions; this adds no mod shortcuts. An uncertain input
remains reserved; never repeat it with a new proof to guess its outcome.

`activate-viewport` delegates the existing one-shot UIA activation (`--open-map`
is explicit). `begin`, `status` and `prepare-close` use the existing console proof
and fresh `--request-token`; `close` delegates protected preparation followed by
normal game/editor closure. There is no `end`/unlock command. `acceptance --step
NAME` and `manual --step NAME` use the existing controllers with the copied log;
their `--proof` formats and native gates stay unchanged. `--step capture` sends no
input and needs no proof. Captures remain visually unverified, and native use of
this wrapper is a separate runtime gate.

`observe` performs the read-only observation and prepares the fixture artifacts.
`stage-and-load` additionally reserves and executes one fixture-staging attempt,
attaches the exact copied process, and uses the existing project/fixture loader.
Keep the same-ID records when an outcome is unknown; do not repeat the command
as an input recovery step. This helper does not launch an editor or perform a
save/reload persistence trial. It can also run by its absolute checkout path
from another working directory; no temporary helper location is required.

Use `execute_persistence(stage, freshEmptyConsoleProof, token=operationToken,
session_token=protectedBeginToken, slot=-1)` for `arm`, then
the same operation token with separately reviewed proofs for `save`, `load` and
`verify`. Only the stock new-manual-save sentinel `-1` is accepted. `arm` captures a
complete native manual-save baseline (at most 255 entries), checks available
finite capacity or native unlimited capacity, and captures the real selected
order and run preferences. `save` releases only the test's own save lock while keeping
its named pause, submits one manual save, and re-acquires its lock before the
preserved stock completion callback. Completion requires exactly one new native
filename and preservation of every prior native filename/type/slot index; native
slot indexes remain opaque and are not guessed. `load` accepts only that actual
new native save info after its file hash and original-file preservation are checked. `verify`
requires a newer load serial, the saved revision, exact ordered identities and
all run preferences, plus the applied manual selection in the current GUI.

Every stage has a durable reservation before console input. A timeout or
unconfirmed command cannot be replayed. `status` observes the retained phase;
explicit `abort` can re-lock after an uncertain save completion but never saves
again. Neither call fabricates successful completion. Keep the pause and lock
through normal closure; never call `traveler_test_end` to prepare shutdown.
After loading, independently obtain a fresh protected-session status and inspect
the current native pause/lock/world ownership. Saved-data comparison does not
certify protection continuity. If the load loses the unsaved memo or protection,
close the owned copied process normally; do not force, rebind or release an old
handle or fabricate a new memo. Personal
save changes, unrelated new owned saves or changed created-save bytes stop the
trial. Existing native-map and ordinary keyboard acceptance are unchanged.

The manual-save probe explicitly filters `slotType` after `ListSavedGames`, as
the stock in-game menu does. The native list can include the fixture autosave
even when a manual type was requested. The entire returned list stays bounded;
manual identities, duplicates, capacity and exact created-save delta remain
checked. External inventories still cover every owned and personal save file.

A correlated `arm_rejected` receipt at native phase `0`, with an explicit
`save_submitted=false`, is recorded as `native_arm_rejected` after the fresh
inventory and complete reply interval checks. It echoes the validated attempted
authorization without creating a native Arm memo. It does not permit Save,
Load, status, abort or a new Arm from that broker state. Close normally and use
a new process for a corrected trial. Legacy rejections with blank authority
remain unknown to the broker; retain their original evidence for read-only
incident reconciliation. Arm 206002 was such a phase-zero rejection, not a
save or durability result.

There is one narrower recovery for an Arm command explicitly rejected before
typing. The old worker rejected ASCII double quotes with the exact error
`Bounded console command required`; the rejection happened before its first
key, although it could focus the target. `Unsupported console character` from
that worker could follow partial typing and is **not** recoverable this way.
The repaired worker accepts ASCII double quotes and validates the entire key
plan before target focus or input. The full command remains limited to 160
characters; the session 21 Arm command was 153 characters. The broker checks
this bound before reserving any stage, including a Load with a long filename.

For that explicit Arm rejection, retain the current copied process and pause.
Before sending any further input, use the existing attached persistence driver:

```python
recovery = broker.recover_rejected_arm(
    life.directory / "1791546574666524486-0615-typekeys.json",
    life.directory / "1791546574666682131-0616-isolated-persistence-failure.json",
    timeout=120,
)
```

This method works on both ordinary and cold attached drivers. It sends no
input. It checks the original adjacent response/failure, exact Arm reservation,
process/window, retained health cursor, current isolation and unchanged save
inventories. Later input or unknown-request records, a native persistence
callback, or any attempted later stage prevent recovery. An empty `inputIds`
array alone never qualifies. It archives the exact unknown state as
`isolated-persistence-206001-rejected-arm-state.json`, keeps the original
reservation and events, and records hashes in an explicit local retirement
state. It never declares native Arm or save success.

After recovery, deploy and activate the reviewed worker fix through the existing
worker maintenance procedure, preserving the editor process and checking queued
requests first. Obtain fresh protected Begin health and a newly reviewed empty
console proof, then call Arm with a **new** operation token. All ordinary Arm
gates still apply. Never reuse 206001, erase its reservation, or apply this
procedure to a timeout, uncertain input, Save, Load, or missing response.
The PowerShell regression `test_typekeys.ps1` parses the full worker and executes
its extracted typing action with fake key/focus boundaries; it never injects
input. Linux `test_typekeys.py` checks the actual source contract. These checks
do not replace native worker activation and typing verification.

The first copied process can use an inert project probe installed before Welcome,
with the ordinary installed-editor presence guard already active. Welcome loads
no project scripts. Observe its schema 1 isolation proof, attach immediately,
then open the verification project and owned fixture in that same PID. Record
`isolated-attachment.json` while the Welcome proof is fresh; do not re-date or
refresh Welcome after project loading. A slow project load does not invalidate
that historical attachment, but every later console proof and process/path/save
inspection must be current. Cold schema 2 relaunch proofs retain
`saveTrialAuthorized=false`; an explicit trial additionally requires the
`ColdIsolatedPersistenceDriver` below. The ordinary CLI remains schema 1 only.

The explicit CLI reconstructs only that existing attachment; it does not launch,
load a fixture, deploy the probe or accept arbitrary console commands. Set the
following task variables to the actual archived JSON paths, cutoff and positive
operation token. `planner_copy_receipt` is the adopted verified-copy receipt,
not a generic progress/status file. Use the original protected Begin token for
`arm`; create a fresh reviewed empty-console proof for every separate stage:

```bash
planner_persistence() {
  python3 mod-development/verification/desktop-runner/isolated_persistence.py "$@" \
    --evidence-dir "$planner_cycle_dir" \
    --manifest "$planner_manifest" --owner "$planner_copied_owner" \
    --bootstrap-proof "$planner_welcome_proof" \
    --fixture-spec "$planner_fixture_spec" --fixture-receipt "$planner_fixture_receipt" \
    --copy-receipt "$planner_copy_receipt" --console-proof "$planner_console_proof" \
    --token "$planner_save_token" --not-after "$planner_cutoff" --timeout 90 \
    --authorize-isolated-save-trial --exclusive-desktop
}
planner_persistence arm --session-token "$planner_begin_token" --slot -1
```

After each successful stage, inspect its result and update `planner_console_proof`
to a new capture that was actually reviewed. Then issue `planner_persistence save`,
`planner_persistence load`, and `planner_persistence verify` separately. Never
run these as a blind chained script. `save` must report `save_completed`, owned
lock/pause restored and exact created-file provenance; `load` reports only
`load_submitted`, so wait for a visibly loaded safe fixture before `verify`.
Obtain fresh protected-session status after load separately: a restored-data
receipt with `protectedLoadContinuityVerified=false` is not a healthy-session
receipt. `status` or `abort` is reconciliation only, never permission to replay
an uncertain Save or Load. Use protected normal closure without an end/unlock.

For an already loaded schema 2 cold session, use the existing persistent
Lifecycle reconstructed by `isolated_relaunch.load_attached_relaunched`:

```python
from isolated_persistence import ColdIsolatedPersistenceDriver
broker = ColdIsolatedPersistenceDriver(
    life, manifest, cold_proof, verified_copy_receipt,
    relaunch_spec=relaunch_spec, owner=cold_owner,
    profile_observation=historical_cold_profile_receipt,
    authorize_isolated_save_trial=True,
    desktop_renewal=desktop_renewal_receipt,  # None when the original cold lease remains valid.
)
# Separately review each fresh console proof and result. Example: Arm only.
result = broker.execute_persistence(
    "arm", reviewed_console_proof, token=save_token,
    session_token=protected_begin_token, slot=-1, timeout=90,
)
```

The driver rechecks the exact on-disk historical attachment and current session,
including any pinned lease renewal, without re-dating Welcome or extending the
lease. It requires fresh native Root/Base/Save and command evidence, exact
copied executable/configuration/title, non-reparse profile inventory, unchanged
baseline fixture, and both save memberships. The complete owned save membership
must also match the independent current profile inventory. Successful native
settings reads remain unverified; the accepted historical settings paths are
combined with current title/configuration/ancestry evidence. The expired original
copy deadline provides no cold-session input authority.

Do not insert `traveler_test_status`, `end`, `prepare_close`, or another session
command between Arm, Save, Load, and Verify. Any such native session receipt
invalidates the broker's held-health interval. Obtain separate protected-session
status and perform protected closure after Verify. Death, conflicting receipts,
or late changes observed during the final inspection reject acceptance and leave
the reserved stage unknown; they never permit replay. Expected loading markers
are accepted only within the explicit Load chain. These source checks do not
verify native Save callbacks or disk serialization. The current probe compares
list/settings and run/branch keys; it does not compare deferred rules/history or
later named-checkpoint metadata.

Offline checks execute the actual native probe through mocked API boundaries:

```bash
python3 mod-development/verification/desktop-runner/test_isolated_persistence_ws.py --mutations
python3 mod-development/verification/desktop-runner/test_isolated_persistence.py
python3 mod-development/verification/desktop-runner/test_isolated_cold_persistence.py
```

These checks do not establish native callback linkage, serialization, isolated
OS save paths or pause/lock continuity after loading. The trial receipt can
confirm one exact saved checkpoint only after those native stages actually run;
it does not certify every save, run association, branch history or game version.

### Earlier evidence and timing

The durable native evidence directory is `/mnt/data/user/agent-state/the-traveler/desktop-runner-v1`. `editor-controls.json`, `menus.json`, clone captures and the isolated WCC receipt document the editor/UI/compiler checks. The successful game UI captures `exclusive-M.png`, `exclusive-P.png` and `exclusive-ENTER.png` are archived there, with `acceptance-progress.json`. The list and details screenshots were visually inspected.

Warm transport research ran 100 read-only pings across five twenty-sample variants. The retained baseline batch had client p50 347.5 ms and p95 365.0 ms. Connection setup, agent dispatch, GUI input and visual confirmation are excluded. `transport-optimization-findings.json` records why speculative socket/pipelining changes were not adopted. Single observed `P` and `Enter` input requests took about 470 ms and 488 ms respectively; those are not repeated input benchmarks or guaranteed UI-ready times.

Cycle 05 established one completed native lifecycle assembled from guarded runner operations and reviewed captures. Twenty warm Planner sequences passed, followed by matching healthy status and cleanup receipts. Final personal INI restoration was later completed and hash-verified in cycle 21's cleanup receipt. Five repeated cold cycles, twenty full map reloads and arbitrary-dialog recovery remain separate pending gates. No editor process was force-killed to obtain these lifecycle results.

## Windows focus handoff

The user clarified on 2026-10-08 that the foreground loss during the copied project opening was their own input. When the next test needs exclusive Windows focus, stop and yield the conversation with a ready-to-test notice. Wait for the user to release Windows before taking control again. Do not repeatedly refocus over their input.

The worker now returns `focusDiagnostics` whenever it attempts activation,
including on a failed request. It records the target and previous foreground
handles, process/thread IDs, each activation call's Boolean result, and the
foreground observed after the bounded wait. `Target did not become foreground`
means that the worker could not confirm activation; it is not a Windows error
code. Last-error values are recorded only for failed calls with a documented
last-error contract, not for `SetForegroundWindow`.

With `requireForeground=true`, both foreground checks reject a changed window.
The second check must not activate the target if focus changed after the first
check. Per-job diagnostics are cleared before dispatch to avoid retaining a
previous request's result.

Verification on 2026-10-08 passed 74 local worker tests and nine Windows
PowerShell handler cases. The latter execute the actual handler and response
publication code with controlled activation/deadline boundaries; they do not
prove native Windows activation. A separate real activation of the copied
REDkit Welcome window succeeded in 72.75 ms of worker time and 447.03 ms of
client time. This establishes that activation worked in that observation, not
the cause of the earlier failure. Receipts are retained under
`/mnt/data/user/agent-state/the-traveler/completion-20261008/focus-repair/`.

### Copied-editor graphics check before loading a save

On 2026-10-08, project initialization rewrote the isolated
`editoruser.settings` with heavy graphics values even when it, `user.settings`
and `dx12user.settings` were seeded before launch. The resulting values matched
37 of 39 observable entries of the copied runtime's RT Ultra preset. This does
not identify the function that applied them or prove the cause of the DX12 crash.

The verified editor route is **View → Game Settings → video.general**.
Discover its native menu command from `menus`; the observed command was 34212.
The general **View → Settings** window is a different panel. Graphics preset
radio controls expose a 100-by-50 automation rectangle that includes blank
space. Review a fresh capture and click the visible radio circle, rather than
assuming the rectangle center activates it. Medium, then Low, visibly updated
the ray-tracing controls to Off in the copied editor. An initially selected Low
radio did not establish Low values: the RT checkboxes were still On.

The Save action and persisted-value readback are required. A later run in copied
editor PID 13460 completed Medium → Low → Save. The readback matched 47 preset
values, including all 13 required selectors. The only present difference was
`PostProcess/SSAOEnabled=0`, which the native XML explicitly defines as Off,
instead of the preset's GTAO value `3`. The gate retains that difference as a
named exception; other mismatches still reject loading. Nine unpersisted values
remain unobserved, and this does not prove the entire in-memory preset.

Applying a preset temporarily opens `Reloading textures` and can return focus
to the same editor's main window. Wait for the reload window to disappear, then
use a guarded transition back to the settings window, requiring the observed
owned main window as `expectedForeground`. An external foreground window still
ends input. The Save control is discovered through fresh UIA by name.

Evidence for that run is in
`cold-session-1415e1323ca8439db16531406cef2683/lifecycle/` below the completion
directory. The read-only XML-based Low gate is under
`/mnt/data/user/agent-state/the-traveler/completion-20261008/owned-graphics-seed-candidate/`;
earlier pre-Save captures are in `cold-session-123fc8a09e40434491888b82f0be572a/lifecycle/`.

The later copied session `142e132500614c8f855029d23c755a27` applied Low and
selected FXAA through the native settings panel. Its persisted `AAMode=1`
matches the native XML's FXAA option. That one fixture rendered successfully,
the protected session and native map were verified, and the editor closed
normally. This is a working setting for that trial, not a GPU-driver diagnosis
or proof that all future loads are stable.

A separate one-key startup experiment then inserted `Hidden/HasSetup=true`
into the exact saved Low+FXAA `editoruser.settings`. It left the user and DX12
seed files unchanged. Copied session `32e7aa2d598449babe4aaf75b21247a7`, PID 3412,
opened the project with no graphics clicks and retained the exact candidate
SHA `073dce62c5feb62d252b725d3b2de7ca267af51fd1af6ff20701f63bf0486a43`.
The Low gate again found 47 matches and all 13 required selectors. Earlier
startup without that marker had replaced the saved Low file with the heavy
`60135227…` file. This single controlled startup supports using the setup
marker in the owned profile; the native reset function remains unidentified.
No fixture was loaded in this marker trial. Input stopped when the user's
external Search window became foreground.

Use the reusable callback before a future fixture load:

```python
import sys
sys.path.insert(0, "/mnt/data/user/agent-state/the-traveler/completion-20261008/owned-graphics-seed-candidate")
import fxaa_hassetup_gate
# Pass to isolated_cold_prepare.run_cycle(...), after renewed authorization:
before_fixture_load = fxaa_hassetup_gate.gate
```

The callback reads persisted Low selectors, FXAA and `HasSetup=true`. It binds
the exact returned observation ID, settings SHA and settings/receipt filenames,
then checks the process and cutoff again. It never chooses the newest file by
mtime. A mismatch raises and withholds fixture loading; it does not change
settings or send input. The result still does not prove the full in-memory
preset. Native experiment evidence is in
`owned-hassetup-experiment/native-startup-result.json` below the completion
directory. Marker rollback must happen before another editor launch and
requires the unchanged candidate hash; it never overwrites later settings.

After the Windows reboot on this date, Windows UTC was two hours behind the
synchronized Linux clock and Microsoft's HTTP Date. Fresh profile observations
therefore failed their age check. The existing `w32time` service reported
`Local CMOS Clock` and no successful synchronization. `w32tm /resync` succeeded,
and a fresh UTC readback agreed with Linux. Check clock agreement when newly
collected native evidence appears stale; the permanent cause was not established.

### Returning to a minimized, still-running test (2026-10-09 observation)

After the user explicitly returned Windows, the exact owned process was restored
once with `focus` and the observed foreground handle as `expectedForeground`.
The restored main window and even `childfocus` on the actual `EditorViewport`
did not restore engine keyboard input. `CONSOLE` and `winappConsole` dispatched
but subsequent captures still showed the closed console. One `gamefocus`
right-click of the freshly inspected, unobscured viewport, followed by
`CONSOLE`, restored input in this particular resumed session. The captured empty
console then accepted protected `prepare_close`; normal game/editor closure
completed with the save lock and pause retained.

Prefer the existing verified left-click viewport activation when entering a new
fixture. Do not treat successful OS delivery or main-window foreground as proof
of engine input. On a returned desktop, inspect the current viewport and activate
it once before sending a game key; inspect the resulting image instead of
repeatedly trying keyboard transports. A changed monitor arrangement can restore
the editor at a different size. Do not reuse prior click coordinates.

Evidence: `completion-20261008/cold-session-eba860a4205e4386a2d9c1cdf26d892e/`
under `/mnt/data/user/agent-state/the-traveler/`; console capture
`lifecycle/9a2d0cde05c54cc48825e529ec7e3b7e.png`, close request `104350`.

### Restoring a usable test window

On 2026-10-09 the maximized portrait desktop clipped the right side of the native game viewport. A title-bar double-click was captured by the game and did not restore the window; UIA had no unique Restore control. `testWindowLayout` now restores and places the exact foreground verification editor in a 1600×1000 window (bounded by its current monitor), without moving it to another monitor or changing display settings. It requires fresh `expectedRect`, process/start/window identity, verification-project title and the current desktop cutoff. It records the before, requested and actual rectangles. A separate screenshot confirmed the complete map after layout. The first receipt's rectangle expression was malformed; the actual window reached `[20,40,1620,1040]`, independently observed, and the receipt expression was corrected. Installed worker SHA-256: `22fc3fbfe13c9f48b431c2557aae7fbae356c63a4b24995a6df14ffaf7b3b569`.

Finish any input sequence before updating the worker. An update during a sequence caused its next queued key to expire; the worker rejected it without replay. Capture the current screen and resume from the observed view.

Cold-session lesson, 2026-10-09: `observe_and_load` returns a loaded fixture before the native viewport necessarily owns input. An inactive viewport can show `Game Paused By: CGame`, a frozen character and a growing layer-streaming timer while rendering at 60 FPS. In session `ad25069d88c3413aa594eaecedfb214d`, the explicit `activate_viewport(open_map=False)` action immediately resumed it. Perform that one-shot action and inspect its capture before toggling the console. A command string dispatched while the console is absent is not proof of execution; preserve its failed request and use a distinct token after reconciling the log. Never mark console-open proof fields from a gameplay-only screenshot.

### Worker lifetime during extended tests

On 2026-10-09 the worker launched at 01:35:22 UTC reached its configured `PT8H` execution limit after the owned editor closed normally. Subsequent `status` requests remained in the inbox with no worker process; this was not a REDkit crash. Before restarting the exact `TravelerPersistentDesktopV1` task, observe its state, verify editor absence, and inspect queued requests. In this recovery both queued requests were `status`; restarting processed their existing IDs without sending new input. The failed deployment receipt was still in preflight with all files pending and no uploads, so a distinct checked deployment could proceed. Preserve the failed receipt and recovered request results. Do not assume every missing response has this cause, and do not restart a worker with unexamined mutating requests. Evidence: `checkpoint-settings-focus-20261009-v1/worker-restart.json` beneath the project agent-state directory.

On 2026-10-09 the bounded status collector passed 11 collector and 12 identity tests in Windows PowerShell 5.1.26100.9444. Those tests mock native window calls. After normal editor closure, worker `4d3271a759d08b9a3da904be8242d4a3c953827b3241851b35e59e22c14ff68b` was installed; three real status requests with no editor running took 264.6172, 129.9794 and 129.0229 ms. A collection exceeding 2000 ms now fails; at most one unfinished collector is retained, and its late result cannot authorize a later request. Runspace setup, worker file IO and other actions remain outside that bound. Evidence: `/mnt/data/user/agent-state/the-traveler/bounded-status-native-20261009-v2/`.

### Save completion and catalogue refresh

In isolated operation `208001`, the engine wrote `ManualSave_11eed1_7ea4a000_3f37cba` successfully, but the diagnostic synchronously read the old save catalogue inside `OnSaveCompleted`. The log shows the `save list update` lock before that callback and catalogue enumeration one second later. `OnSaveCompleted(..., true)` therefore does not establish catalogue readiness; use the separate `OnGameSaveListUpdated` event with the original operation context and bounded validation. The created file set includes same-stem `.sav`, `.png` and `.json` metadata. Preserve and validate all three. This operation remains diagnostic-uncertain; its successful file creation is not a passed restoration test. Its raw log, unchanged personal-save inventory and copied created files are retained under `completion-20261008/cold-session-3a253ff1ec90457fb419f37db3b4c297/` in the project agent-state directory.

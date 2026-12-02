# Bounded desktop status candidate

Private proposal and Linux-tested implementation, 9 October 2026. No installed worker or Windows process was changed.

The worker's status path is synchronous and has no execution deadline. The client timeout stops waiting for a result; it does not cancel the action already running in the worker. Consequently a blocked status read can prevent all subsequent worker requests from running.

The reported request `8a1a105cd765425f99789299290f810b` began at 12:47:04 UTC and returned `elapsedMs=263652.8485`, shortly before editor PID26780's reported GPU crash at 12:51:35 UTC. Those values were supplied by root; this audit did not locate their raw receipt locally. They show a long worker action and temporal proximity to the crash. They do **not** identify which API blocked or prove that `StatusRows` itself consumed the entire interval. The worker stopwatch also includes request parsing and writing the started marker.

## What the source establishes

| Boundary | Current behavior | Implication |
| --- | --- | --- |
| `WindowRows` | Enumerates all visible windows, then reads owner process identity, window rectangle, caption and state | Several synchronous kernel/user32 and process-query boundaries, without a deadline |
| `EditorProcessRows` | Queries editors again, including start time and exit state | Preserves a later process snapshot for the PID/start-time join |
| `StatusRows` | Keeps windows only when PID and start time match that later snapshot | Do not remove this check or substitute cached process identities |
| `status` action | Reads foreground handle and worker session after `StatusRows` | These native calls also need to be inside the bounded collector |
| Client `request` / `wait_result` | Uses an SFTP deadline; can recover the same result ID later | Does not interrupt a running Windows API or unblock the worker loop |

There is no source-based justification for blaming `HasExited` or removing it. The .NET Framework implementation checks process state with `GetExitCodeProcess` and a zero-time process-handle wait. `StartTime` reaches `GetProcessTimes`. Neither deliberately waits for the target GUI to respond. [Microsoft .NET Framework reference source](https://github.com/microsoft/referencesource/blob/main/System/services/monitoring/system/diagnosticts/Process.cs)

The worker also reads captions from a different process. `GetWindowText` is explicitly designed to avoid waiting on that foreign application's window procedure. Replacing it with a sent `WM_GETTEXT` would introduce a different risk and is not this fix. [Microsoft explanation of GetWindowText](https://devblogs.microsoft.com/oldnewthing/20030821-00/?p=42833)

To attribute a future stall, capture the blocked collector thread's stack or add per-call entry/exit tracing. This candidate exposes only its collection phase: `WindowRows`, `EditorProcessRows`, `GetForegroundWindow` or `CurrentSession`. A phase narrows the location; it is not an exact API diagnosis.

## Narrow patch

`ReadStatusRowsBounded.ps1.inc` adds one function. `prepare.py` copies the current worker into a new `/tmp` directory and changes only the `status` switch arm to call it. The four existing process/window functions, client, all input actions, exact process guards and installed worker remain unchanged.

The helper executes the existing process/window functions in a separate PowerShell runspace, then reads foreground and current session there. It waits for at most 2000 ms before failing with `status unavailable`. This is an error, never successful empty process/window arrays. Only a result completed within the current request's deadline can be returned.

At most one blocked collector exists. Further status requests fail immediately while it is still running. Once it finishes, its late result is discarded and a new request starts a fresh collection. The helper never calls `Stop`, `Dispose` or `EndInvoke` on a running collector: synchronous cancellation or disposal can itself block. [Microsoft pipeline disposal behavior](https://learn.microsoft.com/en-us/dotnet/api/system.management.automation.runspaces.pipeline?view=powershellsdk-7.4.0)

This protects worker responsiveness against a hung **collection call**, subject to OS scheduling. It does not make the editor responsive, authorize input after failed status, prove absence, or allow retries of uncertain writes. It does not bound worker JSON/file IO, PowerShell runspace creation/cleanup, unrelated `windows`, `capture`, `inspect` or input actions, or a kernel-wide stall. A permanently stuck collector keeps future status unavailable until the worker is replaced; it cannot spawn an unbounded number of stuck threads.

## Checks and handoff

The actual helper and actual `StatusRows` join were executed in a local .NET host using PowerShell SDK7.6 on Linux. Native process/window boundaries were mocked. Eleven cases cover fresh snapshots, no cached healthy result, absence, PID reuse, a blocked collector, immediate second-request rejection, late-result discard, errors, recovery and a blocked foreground read. The existing twelve process/window identity checks also pass. A mutation that returns a previous request's late snapshot is rejected. Three source checks verify exact patch ownership and that the whole status action's native reads moved into the collector. The unchanged Python client/lifecycle/smoke/absence suites pass 150 tests.

PowerShell5.1 execution and real Windows timing are not verified. Root should run `test-bounded-status.ps1` and the existing `test_worker_status.ps1` in a fresh PS5.1 process against the candidate first, then use a controlled worker replacement and read-only status benchmarks. A native hang test must not be simulated by injecting or changing editor/game state.

```bash
python3 mod-development/verification/desktop-runner/candidates/bounded-status-v1/prepare.py --out /tmp/witcher-audit/bounded-status-NEW
python3 mod-development/verification/desktop-runner/candidates/bounded-status-v1/test-source.py
```

The Linux test host is `/tmp/traveler-status-host`. Its SDK/runtime are test dependencies, not worker deployment dependencies. The installed Windows worker continues to use its existing PowerShell5.1 environment.

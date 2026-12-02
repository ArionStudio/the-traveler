#!/usr/bin/env python3
"""Run one prepared native compile and retain reconciliation evidence on failure.

No editor launch, desktop input, deployment or save write. The target's existing
one-shot tool runner reserves its name before starting WCC. An uncertain result
must be reconciled from that same operation rather than submitted again.
"""
from pathlib import Path
import argparse, base64, datetime, hashlib, json, re, subprocess

TARGET = 'user@windows-pc'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc(value):
    parsed = datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None or parsed.utcoffset() != datetime.timedelta(0):
        raise ValueError('Explicit UTC operational deadline required')
    return parsed


def validate_logs(text, baseline_text):
    def errors(value):
        return [re.sub(r'^\[[0-9. :]+\]', '', line).strip() for line in value.splitlines()
                if re.search(r'\[Error\]|^\s*Error\s*\[', line, re.I)]
    actual, previous = errors(text), set(errors(baseline_text))
    script = [line for line in actual if re.search(r'\[Error\]\[(?:CoreScript|Script|WCC)\]|^Error\s*\[', line, re.I)]
    new = sorted(set(actual) - previous)
    result = dict(scriptErrors=script, unexpectedNativeErrors=new, baselineErrorLines=len(actual))
    if script or new:
        raise ValueError('Native compiler diagnostics changed: ' + json.dumps(result)[:4000])
    return result


def run(bundle, baseline, baseline_log, evidence, not_after):
    bundle, baseline, evidence = bundle.resolve(), baseline.resolve(), evidence.resolve()
    pins = json.loads((bundle / 'bundle-sha256.json').read_text())
    if any(sha(bundle / name) != digest for name, digest in pins.items()):
        raise ValueError('Prepared native bundle changed')
    preparation = json.loads((bundle / 'preparation.json').read_text())
    remote = preparation['windowsRoot']
    if not re.fullmatch(r'C:/WitcherMod/verification/combined[0-9]+-[a-z0-9-]+', remote):
        raise ValueError('Owned isolated operation path required')
    invocation = json.loads((bundle / 'invocation.json').read_text())
    command = 'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ' + remote + '/compile.ps1'
    if invocation['command'] != command:
        raise ValueError('Exact prepared compile command required')
    expected = json.loads(baseline.read_text())
    if not isinstance(expected, dict) or len(expected) != 5 or any(not re.fullmatch('[0-9a-f]{64}', v) for v in expected.values()):
        raise ValueError('Complete protected project/resource baseline required')
    if evidence.exists():
        raise ValueError('Existing evidence means reconcile the recorded operation; replay withheld')

    def guard():
        remaining = (not_after - datetime.datetime.now(datetime.timezone.utc)).total_seconds()
        if remaining <= 0:
            raise TimeoutError('Operational compile deadline reached')
        return remaining

    def ps(script):
        guard()
        encoded = base64.b64encode(('$ErrorActionPreference="Stop";$ProgressPreference="SilentlyContinue";' + script).encode('utf-16le')).decode()
        result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', TARGET,
                                 'powershell.exe -NoLogo -NoProfile -NonInteractive -EncodedCommand ' + encoded],
                                capture_output=True, text=True, timeout=min(30, guard()))
        if result.returncode:
            raise RuntimeError(result.stderr[:1000])
        return result.stdout.strip()

    def protected():
        paths = ','.join("'" + p.replace("'", "''") + "'" for p in expected)
        actual = json.loads(ps('$h=@{};foreach($p in @(' + paths + ')){$h[$p]=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()};$h|ConvertTo-Json -Compress'))
        if actual != expected:
            raise ValueError('Protected source project or current isolated resources changed')
        return actual

    if ps('[Console]::Write(@(Get-Process -Name editor,wcc_lite -ErrorAction SilentlyContinue).Count);exit 0') != '0':
        raise ValueError('Editor and WCC must be absent before this isolated compile')
    if preparation['wccPath'] != 'C:/WitcherMod/verification/g0-isolated/toolkit/bin/x64_RedKit/wcc_lite.exe':
        raise ValueError('Pinned isolated toolkit required')
    if ps("(Get-FileHash -LiteralPath '" + preparation['wccPath'] + "' -Algorithm SHA256).Hash.ToLowerInvariant()") != preparation['wccSHA256']:
        raise ValueError('Native compiler hash changed')
    before = protected()
    if ps("[Console]::Write((Test-Path -LiteralPath '" + remote + "'));exit 0") != 'False':
        raise ValueError('Recorded target operation exists; inspect receipts before any retry')
    evidence.mkdir(parents=True, mode=0o700)
    state = dict(operation=preparation['operation'], windowsRoot=remote, phase='prepared',
                 sourceBundle=str(bundle), protectedBaselineSHA256=sha(baseline), baselineLogSHA256=sha(baseline_log),
                 startedAtUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 operationalNotAfter=not_after.isoformat(), desktopInput=False, deployment=False,
                 replayAllowed=False, outcomeUncertain=False)

    def store():
        (evidence / 'operation.json').write_text(json.dumps(state, indent=2) + '\n')

    store()
    (evidence / 'protected-before.json').write_text(json.dumps(before, indent=2) + '\n')
    (evidence / 'invocation.json').write_bytes((bundle / 'invocation.json').read_bytes())
    try:
        ps("if(Test-Path -LiteralPath '" + remote + "'){throw 'Recorded target operation exists'};[void][IO.Directory]::CreateDirectory('" + remote + "/source')")
        state['phase'] = 'uploading'
        store()
        for name in ['compile.ps1', 'run-tool.ps1', 'native-staged-source-hashes.json', 'source']:
            guard()
            subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', '-r',
                            str(bundle / name), TARGET + ':' + remote + '/'], check=True, timeout=min(60, guard()))
        state.update(phase='compile-submitted', outcomeUncertain=True)
        store()
        result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', TARGET, command],
                                capture_output=True, text=True, timeout=min(220, guard()))
        (evidence / 'stdout.txt').write_text(result.stdout)
        (evidence / 'stderr.txt').write_text(result.stderr)
        state.update(phase='collecting', sshExitCode=result.returncode)
        store()
        for name in ['logs', 'outputs']:
            subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', '-r',
                            TARGET + ':' + remote + '/' + name, str(evidence) + '/'], check=True, timeout=min(60, guard()))
        after = protected()
        (evidence / 'protected-after.json').write_text(json.dumps(after, indent=2) + '\n')
        receipt = json.loads((evidence / 'logs' / ('compile-combined' + str(preparation['candidateVersion']) + '-receipt.json')).read_text())
        state.update(processId=receipt['ProcessId'], compilerExitCode=receipt['ExitCode'],
                     outcomeUncertain=receipt['Status'] not in ('exited', 'timeout-owned-process-stopped'))
        store()
        if receipt['Status'] != 'exited' or receipt['ExitCode'] != 0 or result.returncode != 0:
            raise ValueError('Native compile did not exit successfully; inspect the retained receipt')
        prefix = 'compile-combined' + str(preparation['candidateVersion'])
        text = '\n'.join((evidence / 'logs' / (prefix + '-' + name + '.txt')).read_text()
                         for name in ['stdout', 'stderr'])
        validation = validate_logs(text, baseline_log.read_text())
        (evidence / 'validation.json').write_text(json.dumps(validation, indent=2) + '\n')
        blob = evidence / 'outputs/v1/blob.rsblob'
        if not blob.is_file() or blob.stat().st_size <= 0:
            raise ValueError('Compiled native blob missing')
        state.update(phase='complete', outcomeUncertain=False, processId=receipt['ProcessId'],
                     compilerExitCode=receipt['ExitCode'], blobSHA256=sha(blob), blobBytes=blob.stat().st_size,
                     protectedFilesUnchanged=True)
        store()
    except Exception as error:
        state.update(errorType=type(error).__name__, error=str(error)[:1000])
        store()
        raise
    return state


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--protected-baseline', type=Path, required=True)
    p.add_argument('--baseline-log', type=Path, required=True)
    p.add_argument('--evidence', type=Path, required=True)
    p.add_argument('--not-after', type=utc, required=True)
    a = p.parse_args()
    print(json.dumps(run(a.bundle, a.protected_baseline, a.baseline_log, a.evidence, a.not_after), indent=2))

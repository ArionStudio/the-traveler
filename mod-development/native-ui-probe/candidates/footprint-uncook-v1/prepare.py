#!/usr/bin/env python3
"""Prepare exact input/help discovery only; no transport or uncook execution."""
import argparse
import hashlib
import importlib.util
import json
import re
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = Path('/tmp/witcher-audit/branch-plans57-listready-native-20261009-v1/run-tool.ps1')
RUNNER_SHA = '7b6aa6da4efffe7b760fe9a959bbcc2469993083b1d804da6a20fd833cbb4ac8'
RAW = Path('/mnt/data/user/agent-state/the-traveler/world-route-native-fixtures-20261009-v1/observed-footprint-payloads')
PINS = {'left': '076216c080207732f8cdfe3e1d62bc9f1e66eed01ab0b9665601684f08ad283f',
        'right': '0d9417893a6bd63e475a108aee599d127bae5abae43505078e490bca76200e29'}
BASELINE = 'C:/WitcherMod/verification/branch-plans57-listready-native-20261009-v1'

HELP = r'''param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='@ROOT@';$g0='C:/WitcherMod/verification/g0-isolated'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$deadline=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Uncook help cutoff expired'}}
function NoReparse([string]$path){$current=[IO.Path]::GetFullPath($path);while($current){if(Test-Path -LiteralPath $current){$v=Get-Item -LiteralPath $current;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent}}
function Regular([string]$path){NoReparse $path;$v=Get-Item -LiteralPath $path;if($v.PSIsContainer -or $v.Length -lt 1){throw 'Nonempty regular file required'};return $v}
function Hash([string]$path,[long]$max){Deadline;$v=Regular $path;if($v.Length -gt $max){throw 'Read byte bound exceeded'};$before=$v.Length;$mtime=$v.LastWriteTimeUtc;$h=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();$after=Regular $path;Deadline;if($after.Length -ne $before -or $after.LastWriteTimeUtc -ne $mtime){throw 'Source changed during hash'};return $h}
function NewJSON([string]$path,$value){Deadline;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 10));$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
Deadline;NoReparse $root;NoReparse $g0
if((Hash ($root+'/run-tool.ps1') 65536) -cne '@RUNNER_SHA@'){throw 'Exact tool helper hash required'}
if((Hash ($root+'/input-hashes.json') 4096) -cne '@INPUT_SHA@'){throw 'Exact input manifest hash required'}
$rows=Get-Content -LiteralPath ($root+'/input-hashes.json') -Raw|ConvertFrom-Json
if(@($rows).Count -ne 2){throw 'Exact two input rows required'}
foreach($row in @($rows)){if((Hash ($root+'/unbundled/'+$row.path) 4096) -cne $row.sha256 -or (Regular ($root+'/unbundled/'+$row.path)).Length -ne $row.bytes){throw 'Exact footprint input bytes required'};Deadline}
$tool=$g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe';$toolSHA=Hash $tool 536870912
if(@(Get-Process wcc_lite -ErrorAction SilentlyContinue).Count -ne 0){throw 'Existing WCC blocks help discovery'}
Deadline
foreach($folder in @('logs','help-output','workspace','tool-temp')){NoReparse ($root+'/'+$folder);if(Test-Path -LiteralPath ($root+'/'+$folder)){throw 'Fresh help folders required'};[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
NewJSON ($root+'/logs/help-started.json') ([pscustomobject]@{schemaVersion=1;operationId='@OP@';kind='uncook_help';createdUtc=[DateTime]::UtcNow.ToString('o');replayAllowed=$false;inputFiles=2;uncookRequested=$false})
$errorText=$null;$status='unknown';$exit=$null
try{
 Deadline
 $remaining=[Math]::Min(180000,[Math]::Floor(($deadline-[DateTime]::UtcNow).TotalMilliseconds))
 if($remaining -lt 1){throw 'No remaining help budget'}
 & ($root+'/run-tool.ps1') -Name 'uncook-help' -TimeoutMs ([int]$remaining) -Arguments ('uncook -help -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/')
 $status='tool_returned'
}catch{$errorText=$_.Exception.Message}
Deadline
$receiptPath=$root+'/logs/uncook-help-receipt.json';$stdout=$root+'/logs/uncook-help-stdout.txt';$stderr=$root+'/logs/uncook-help-stderr.txt'
$receiptSHA=Hash $receiptPath 65536;$native=Get-Content -LiteralPath $receiptPath -Raw|ConvertFrom-Json
if($native.Name -cne 'uncook-help' -or $native.Executable -cne ($g0.Replace('/','\')+'\toolkit\bin\x64_RedKit\wcc_lite.exe') -or $native.GameLaunchRequested -ne $false){throw 'Exact help process receipt required'}
$stdoutSHA=Hash $stdout 8388608
# Empty stderr is allowed; hash directly after regular-file/byte bound inspection.
NoReparse $stderr;$err=Get-Item -LiteralPath $stderr;if($err.PSIsContainer -or $err.Length -gt 8388608){throw 'Bounded stderr required'};$stderrBytes=$err.Length;$stderrMtime=$err.LastWriteTimeUtc;$stderrSHA=(Get-FileHash -LiteralPath $stderr -Algorithm SHA256).Hash.ToLowerInvariant();$lastErr=Get-Item -LiteralPath $stderr;Deadline;if($lastErr.Length -ne $stderrBytes -or $lastErr.LastWriteTimeUtc -ne $stderrMtime){throw 'Stderr changed during readback'}
if((Hash $tool 536870912) -cne $toolSHA){throw 'Tool changed during help'}
foreach($row in @($rows)){if((Hash ($root+'/unbundled/'+$row.path) 4096) -cne $row.sha256){throw 'Help changed raw footprint input'}}
Deadline
$result=[pscustomobject]@{schemaVersion=1;kind='uncook_help_discovery';operationId='@OP@';root=$root;toolSHA256=$toolSHA;receiptSHA256=$receiptSHA;stdoutSHA256=$stdoutSHA;stderrSHA256=$stderrSHA;status=$native.Status;exitCode=$native.ExitCode;wrapperError=$errorText;helpTextReviewRequired=$true;uncookFlagsApproved=$false;uncookExecuted=$false;nativeResourceParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')}
NewJSON ($root+'/logs/help-discovery.json') $result
$result|ConvertTo-Json -Depth 10
'''


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def prepare(output):
    output = Path(output)
    if output.exists():
        raise ValueError('New private output required')
    runner = RUNNER.read_bytes()
    if sha(runner) != RUNNER_SHA:
        raise ValueError('Pinned tool helper changed')
    op = uuid.uuid4().hex
    remote = 'C:/WitcherMod/verification/footprint-uncook-discovery-'+op
    text = runner.decode()
    if text.count(BASELINE) != 1:
        raise ValueError('Exact tool-root substitution required')
    runner = text.replace(BASELINE, remote).encode()
    source = importlib.util.spec_from_file_location('footprint_validate', HERE/'validate-footprints.py')
    v = importlib.util.module_from_spec(source); source.loader.exec_module(v)
    rows = []; files = {}
    for side, digest in PINS.items():
        raw = v.bounded(RAW/('bob.bundle-human_footprint_shoe_'+side+'_mud.xbm'))
        if len(raw) != 1354 or sha(raw) != digest:
            raise ValueError('Exact native-extracted footprint pin required')
        info = v.texture(raw)
        if info['fullMipPayloadVerified']:
            raise ValueError('Expected original cooked input')
        path = v.PREFIX+'human_footprint_shoe_'+side+'_mud.xbm'
        files['unbundled/'+path] = raw
        rows.append(dict(path=path, bytes=len(raw), sha256=digest))
    inputs = (json.dumps(rows, indent=2)+'\n').encode()
    files.update({'run-tool.ps1': runner, 'input-hashes.json': inputs,
                  'validate-footprints.py': (HERE/'validate-footprints.py').read_bytes()})
    help_script = HELP.replace('@ROOT@', remote).replace('@RUNNER_SHA@', sha(runner)).replace('@INPUT_SHA@', sha(inputs)).replace('@OP@', op)
    files['discover-help.ps1'] = help_script.encode()
    plan = dict(schemaVersion=1, operationId=op, root=remote, sourceToolHelper=str(RUNNER),
                sourceToolHelperSHA256=RUNNER_SHA, helpReady=True, trialReady=False,
                action='discover-installed-uncook-help', WindowsOperationsPerformed=False,
                command='powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+remote+'/discover-help.ps1 -NotAfterUtc <fresh explicit UTC cutoff>',
                exactInputCount=2, inputRows=rows, nativeFlagsApproved=False,
                futureTrialPrerequisites=['Actual installed uncook-help stdout and exact tool hash reviewed',
                                         'Fresh trial directory and one-shot reservation separate from help',
                                         'Only exact two input files; no whole bundle/cache copy',
                                         'Bounded process/output/source readback and output membership'],
                futureOutputValidationCommand='python3 validate-footprints.py <downloaded uncooked output root> --require-full',
                inheritedRunnerOutputMemoryBounded=False,
                inheritedRunnerLimitation='ReadToEndAsync buffers stdout/stderr before post-exit8MiB readback rejection; process wait is bounded but output memory is not capped during execution.',
                nativeResourceParserVerified=False, nativeCookVerified=False, nativeRenderVerified=False)
    files['plan.json'] = (json.dumps(plan, indent=2)+'\n').encode()
    output.mkdir(parents=True)
    for name, raw in files.items():
        path = output/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    manifest = {name: sha(raw) for name, raw in files.items()}
    (output/'sha256-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return plan


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--output', type=Path, required=True)
    print(json.dumps(prepare(parser.parse_args().output), indent=2))

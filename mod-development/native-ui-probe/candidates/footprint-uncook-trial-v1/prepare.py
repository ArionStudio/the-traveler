#!/usr/bin/env python3
"""Prepare a one-shot, two-resource native uncook diagnostic. No transport."""
import argparse
import hashlib
import importlib.util
import json
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent/'footprint-uncook-v1'
USAGE = Path('/mnt/data/user/agent-state/the-traveler/footprint-tool-usage-native-20261009-v1/stdout.json')
TOOL_SHA = '37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'

SCRIPT = r'''param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='@ROOT@';$g0='C:/WitcherMod/verification/g0-isolated'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$deadline=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Uncook trial cutoff expired'}}
function NoReparse([string]$path){$current=[IO.Path]::GetFullPath($path);while($current){if(Test-Path -LiteralPath $current){$v=Get-Item -LiteralPath $current -Force;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent}}
function Regular([string]$path){NoReparse $path;$v=Get-Item -LiteralPath $path -Force;if($v.PSIsContainer -or $v.Length -lt 1){throw 'Nonempty regular file required'};return $v}
function Hash([string]$path,[long]$max){Deadline;$v=Regular $path;if($v.Length -gt $max){throw 'Read byte bound exceeded'};$before=$v.Length;$mtime=$v.LastWriteTimeUtc;$h=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();$after=Regular $path;Deadline;if($after.Length -ne $before -or $after.LastWriteTimeUtc -ne $mtime){throw 'Source changed during hash'};return $h}
function NewJSON([string]$path,$value){Deadline;NoReparse $path;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
function Inventory([string]$directory,[string[]]$allowed){
 Deadline;NoReparse $directory;$base=Get-Item -LiteralPath $directory -Force;if(!$base.PSIsContainer){throw 'Owned directory required'}
 $queue=[Collections.Generic.Queue[string]]::new();$queue.Enqueue($directory);$dirs=0;$entries=0;$files=[Collections.Generic.List[object]]::new();$total=[long]0
 while($queue.Count -gt 0){Deadline;$at=$queue.Dequeue();if(++$dirs -gt 16){throw 'Directory bound exceeded'};NoReparse $at
  $iterator=[IO.Directory]::EnumerateFileSystemEntries($at).GetEnumerator()
  try{while($true){Deadline;$more=$iterator.MoveNext();Deadline;if(!$more){break}
   if(++$entries -gt 19){throw 'Total entry bound exceeded'}
   $entry=[string]$iterator.Current;NoReparse $entry;$item=Get-Item -LiteralPath $entry -Force;Deadline
   if($item.PSIsContainer){if($queue.Count+$dirs -ge 16){throw 'Queued directory bound exceeded'};$queue.Enqueue($item.FullName);continue}
   if($files.Count -ge 4 -or $item.Length -lt 1 -or $item.Length -gt 4194304){throw 'File bound exceeded'}
   $relative=$item.FullName.Substring($base.FullName.Length+1).Replace('\','/')
   if($allowed -cnotcontains $relative){throw 'Unexpected output membership'}
   $total+=$item.Length;if($total -gt 16777216){throw 'Total output byte bound exceeded'}
   $digest=Hash $item.FullName 4194304;$again=Regular $item.FullName
   $files.Add([pscustomobject]@{path=$relative;bytes=$again.Length;modifiedUtc=$again.LastWriteTimeUtc.ToString('o');sha256=$digest})
  }}finally{$iterator.Dispose()}

 }
 Deadline;return @($files.ToArray()|Sort-Object path)
}
function RequireEmpty([string]$path){Deadline;NoReparse $path;$iterator=[IO.Directory]::EnumerateFileSystemEntries($path).GetEnumerator();try{$more=$iterator.MoveNext();Deadline;if($more){throw 'Bundled input must remain empty'}}finally{$iterator.Dispose()}}
function SameRows($a,$b){if(@($a).Count -ne @($b).Count){throw 'Output membership changed'};for($i=0;$i -lt @($a).Count;$i++){if($a[$i].path -cne $b[$i].path -or $a[$i].sha256 -cne $b[$i].sha256 -or $a[$i].bytes -ne $b[$i].bytes -or $a[$i].modifiedUtc -cne $b[$i].modifiedUtc){throw 'Output changed during readback'}}}
Deadline;NoReparse $root;NoReparse $g0
if((Hash ($root+'/run-tool.ps1') 65536) -cne '@RUNNER_SHA@'){throw 'Exact tool helper hash required'}
if((Hash ($root+'/input-hashes.json') 4096) -cne '@INPUT_SHA@'){throw 'Exact input manifest hash required'}
$rows=@((Get-Content -LiteralPath ($root+'/input-hashes.json') -Raw|ConvertFrom-Json))
if($rows.Count -ne 2){throw 'Exact two input rows required'}
$allowed=@();foreach($row in $rows){$allowed+=([string]$row.path);$allowed+=(([string]$row.path).Substring(0,$row.path.Length-4)+'.tga');if((Hash ($root+'/original-inputs/'+$row.path) 4096) -cne $row.sha256 -or (Regular ($root+'/original-inputs/'+$row.path)).Length -ne $row.bytes){throw 'Exact footprint input bytes required'}}
$before=@(Inventory ($root+'/original-inputs') @($rows|ForEach-Object{[string]$_.path}));if($before.Count -ne 2){throw 'Exact original input inventory required'}
$tool=$g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'
if((Hash $tool 536870912) -cne '@TOOL_SHA@'){throw 'Pinned observed tool required'}
if(@(Get-Process wcc_lite -ErrorAction SilentlyContinue).Count -ne 0){throw 'Existing WCC blocks trial'};Deadline
foreach($folder in @('logs','bundled-empty','unbundled','workspace','tool-temp')){NoReparse ($root+'/'+$folder);if(Test-Path -LiteralPath ($root+'/'+$folder)){throw 'Fresh trial folders required'}}
# Durable one-shot marker exists before creating writable resource copies.
NewJSON ($root+'/trial-started.json') ([pscustomobject]@{schemaVersion=1;operationId='@OP@';kind='two_footprint_uncook';createdUtc=[DateTime]::UtcNow.ToString('o');replayAllowed=$false;inputFiles=2})
foreach($folder in @('logs','bundled-empty','unbundled','workspace','tool-temp')){Deadline;[void][IO.Directory]::CreateDirectory($root+'/'+$folder)}
foreach($row in $rows){Deadline;$destination=$root+'/unbundled/'+$row.path;NoReparse $destination;[void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination));[IO.File]::Copy(($root+'/original-inputs/'+$row.path),$destination,$false);if((Hash $destination 4096) -cne $row.sha256){throw 'Seed readback mismatch'}}
$seed=@(Inventory ($root+'/unbundled') @($rows|ForEach-Object{[string]$_.path}));if($seed.Count -ne 2){throw 'Exact two resource seeds required'}
RequireEmpty ($root+'/bundled-empty');Deadline
$errorText=$null
try{
 $remaining=[Math]::Min(180000,[Math]::Floor(($deadline-[DateTime]::UtcNow).TotalMilliseconds));if($remaining -lt 1){throw 'No remaining trial budget'}
 $toolArguments='uncook -indir='+$root+'/bundled-empty/ -outdir='+$root+'/unbundled/ -uncookonly -uncookext=xbm -imgfmt=tga -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/'
 & ($root+'/run-tool.ps1') -Name 'two-footprint-uncook' -TimeoutMs ([int]$remaining) -Arguments $toolArguments
}catch{$errorText=$_.Exception.Message}
Deadline
$receiptPath=$root+'/logs/two-footprint-uncook-receipt.json';$receiptSHA=Hash $receiptPath 65536;$native=Get-Content -LiteralPath $receiptPath -Raw|ConvertFrom-Json
if($native.Name -cne 'two-footprint-uncook' -or $native.Executable -cne ($g0.Replace('/','\')+'\toolkit\bin\x64_RedKit\wcc_lite.exe') -or $native.GameLaunchRequested -ne $false){throw 'Exact tool process receipt required'}
$stdoutSHA=Hash ($root+'/logs/two-footprint-uncook-stdout.txt') 8388608
$stderr=$root+'/logs/two-footprint-uncook-stderr.txt';NoReparse $stderr;$err=Get-Item -LiteralPath $stderr;if($err.PSIsContainer -or $err.Length -gt 8388608){throw 'Bounded stderr required'};$stderrBytes=$err.Length;$stderrMtime=$err.LastWriteTimeUtc;$stderrSHA=(Get-FileHash -LiteralPath $stderr -Algorithm SHA256).Hash.ToLowerInvariant();$lastErr=Get-Item -LiteralPath $stderr;Deadline;if($lastErr.Length -ne $stderrBytes -or $lastErr.LastWriteTimeUtc -ne $stderrMtime){throw 'Stderr changed during readback'}
$output=@(Inventory ($root+'/unbundled') $allowed)
$originalAfter=@(Inventory ($root+'/original-inputs') @($rows|ForEach-Object{[string]$_.path}));SameRows $before $originalAfter
if((Hash $tool 536870912) -cne '@TOOL_SHA@'){throw 'Tool changed during trial'}
RequireEmpty ($root+'/bundled-empty');Deadline
$final=@(Inventory ($root+'/unbundled') $allowed);SameRows $output $final;Deadline
$result=[pscustomobject]@{schemaVersion=1;kind='two_footprint_uncook_diagnostic';operationId='@OP@';root=$root;toolSHA256='@TOOL_SHA@';receiptSHA256=$receiptSHA;stdoutSHA256=$stdoutSHA;stderrSHA256=$stderrSHA;status=$native.Status;exitCode=$native.ExitCode;wrapperError=$errorText;originalInputsVerified=$true;outputFiles=$output;outputOfflineValidationRequired=$true;nativeUpperMipAuthenticityVerified=$false;nativeTextureContentVerified=$false;nativeResourceParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')}
NewJSON ($root+'/logs/uncook-readback.json') $result;$result|ConvertTo-Json -Depth 12
'''


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def grounding(raw):
    d = json.loads(raw)
    if d['sha256'] != TOOL_SHA or d['bytes'] != 150681040 or d['nativeToolExecuted'] is not False:
        raise ValueError('Exact observed binary usage required')
    expected = {
        80480450: ['uncook -indir=<dirpath> -outdir=<dirpath>', '-indir    - Path to the bundled directory.', '-outdir   - Path to the unbundled directory.'],
        80481043: ['-uncookonly', 'Assumes data in unbundledir is unbundled already.'],
        80481139: ['-uncookext=<...>', '-imgfmt=<imgopt>'],
    }
    selected = []
    for offset, phrases in expected.items():
        matches = [h for h in d['hits'] if h['byteOffset'] == offset and h['term'] == {80480450:'uncook',80481043:'uncookonly',80481139:'uncookext'}[offset] and all(s in h['context'] for s in phrases)]
        if len(matches) != 1:
            raise ValueError('Exact installed usage excerpt required')
        selected.append(matches[0])
    return dict(toolSHA256=TOOL_SHA, toolBytes=d['bytes'], observedUsageSHA256=sha(raw),
                observedUsagePath=str(USAGE), hits=selected)


def prepare(output):
    output = Path(output)
    if output.exists():
        raise ValueError('New private output required')
    base = load('footprint_trial_base', SOURCE/'prepare.py')
    validator = load('footprint_trial_validate', SOURCE/'validate-footprints.py')
    native_usage = USAGE.read_bytes(); evidence = grounding(native_usage)
    runner = base.RUNNER.read_bytes()
    if sha(runner) != base.RUNNER_SHA:
        raise ValueError('Pinned tool helper changed')
    op = uuid.uuid4().hex
    root = 'C:/WitcherMod/verification/footprint-uncook-trial-'+op
    if runner.decode().count(base.BASELINE) != 1:
        raise ValueError('Exact runner root substitution required')
    runner = runner.decode().replace(base.BASELINE, root).encode()
    files = {}; rows = []
    for side, digest in base.PINS.items():
        raw = validator.bounded(base.RAW/('bob.bundle-human_footprint_shoe_'+side+'_mud.xbm'))
        if len(raw) != 1354 or sha(raw) != digest or validator.texture(raw)['fullMipPayloadVerified']:
            raise ValueError('Exact cooked footprint input required')
        path = validator.PREFIX+'human_footprint_shoe_'+side+'_mud.xbm'
        rows.append(dict(path=path, bytes=len(raw), sha256=digest)); files['original-inputs/'+path] = raw
    inputs = (json.dumps(rows, indent=2)+'\n').encode()
    files.update({'run-tool.ps1': runner, 'input-hashes.json': inputs,
                  'validate-footprints.py': (SOURCE/'validate-footprints.py').read_bytes(),
                  'usage-evidence.json': (json.dumps(evidence, indent=2)+'\n').encode()})
    script = SCRIPT.replace('@ROOT@', root).replace('@OP@', op).replace('@RUNNER_SHA@', sha(runner)).replace('@INPUT_SHA@', sha(inputs)).replace('@TOOL_SHA@', TOOL_SHA)
    files['uncook-trial.ps1'] = script.encode()
    files['test-ps5-array.ps1'] = (HERE/'test-ps5-array.ps1').read_bytes()
    plan = dict(schemaVersion=1, operationId=op, root=root, action='uncook-exact-two-resources',
        trialReady=True, WindowsOperationsPerformed=False, sourceToolHelper=str(base.RUNNER), sourceToolHelperSHA256=base.RUNNER_SHA,
        toolSHA256=TOOL_SHA, inputRows=rows, nativeUsageGrounded=True,
        command='powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/uncook-trial.ps1 -NotAfterUtc <fresh explicit UTC cutoff>',
        nativeArrayFixtureCommand='powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/test-ps5-array.ps1 -Script '+root+'/uncook-trial.ps1 -ExpectedSHA256 '+sha(script.encode()),
        inputDirectoryMeaning='Fresh empty bundled directory; no bundles available to scan.',
        outputDirectoryMeaning='Fresh private unbundled directory seeded with exactly two pinned cooked XBM files.',
        extractionNotRequested=True, nativeFlagsExecutionVerified=False,
        validationCommand='python3 validate-footprints.py <downloaded unbundled root> --require-full',
        validationMeaning='Complete serialized mip arrays and 256x256 TGA availability only; does not authenticate external upper-mip texture cache content.',
        inheritedRunnerOutputMemoryBounded=False,
        inheritedRunnerLimitation='ReadToEndAsync buffers stdout/stderr before post-exit8MiB rejection. Process wait is bounded; output memory and unpreemptible native writes are not capped during execution.',
        nativeUpperMipAuthenticityVerified=False, nativeTextureContentVerified=False, nativeResourceParserVerified=False,
        nativeCookVerified=False, nativeRenderVerified=False, replayAllowed=False)
    files['plan.json'] = (json.dumps(plan, indent=2)+'\n').encode()
    output.mkdir(parents=True)
    for name, raw in files.items():
        path = output/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    (output/'sha256-manifest.json').write_text(json.dumps({name: sha(raw) for name, raw in files.items()}, indent=2)+'\n')
    return plan


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--output', type=Path, required=True)
    print(json.dumps(prepare(p.parse_args().output), indent=2))

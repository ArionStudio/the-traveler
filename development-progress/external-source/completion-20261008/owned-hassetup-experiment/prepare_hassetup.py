"""Prepare one owned-profile experiment. No transport or Windows operations.

Generated PowerShell defaults to DryRun. Apply and rollback remain explicit,
hash-pinned operations; uncertainty requires inspection, never automatic retry.
"""
import argparse
import base64
import configparser
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import uuid

BASE = Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
ROOT = 'C:/Users/user/Documents/TheTraveler-Verification-568ae3db125749a98cd6387147e5eaf9'
GATE = BASE/'owned-graphics-seed-candidate/low_preset_gate.py'
XML = BASE/'runtime-config-graphics/r4game__user_config_matrix__pc__graphics.xml'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def candidate(data, expected_hash):
    if not isinstance(data, bytes) or not 0 < len(data) <= 65536:
        raise ValueError('Bounded settings bytes required')
    if not isinstance(expected_hash, str) or not re.fullmatch('[0-9a-f]{64}', expected_hash) or sha(data) != expected_hash:
        raise ValueError('Exact freshly captured settings hash required')
    text = data.decode('utf-8-sig')
    if '\x00' in text:
        raise ValueError('NUL forbidden')
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    parser.optionxform = str
    parser.read_string(text)
    if parser.defaults() or len({s.casefold() for s in parser.sections()}) != len(parser.sections()):
        raise ValueError('Ambiguous native sections')
    for section in parser.sections():
        if len({k.casefold() for k in parser[section]}) != len(parser[section]):
            raise ValueError('Ambiguous native keys')
    if not parser.has_section('Hidden') or any(k.casefold() == 'hassetup' for k in parser['Hidden']):
        raise ValueError('One existing Hidden section with absent HasSetup required')
    if parser.get('PostProcess', 'AAMode', fallback=None) != '1':
        raise ValueError('Saved FXAA required')
    spec = importlib.util.spec_from_file_location('has_setup_low_gate', GATE)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    evidence = gate.compare(XML.read_bytes(), data)
    if not evidence['persistedLowSelectorsVerified']:
        raise ValueError('Saved approved Low selectors required')
    matches = list(re.finditer(rb'(?m)^\[Hidden\](\r?\n)', data))
    if len(matches) != 1:
        raise ValueError('One exact newline-terminated Hidden header required')
    m = matches[0]
    insertion = b'HasSetup=true' + m[1]
    after = data[:m.end()] + insertion + data[m.end():]
    assert after[:m.end()] + after[m.end()+len(insertion):] == data
    return after, evidence


PS = r'''param([ValidateSet('DryRun','Apply','Rollback')][string]$Mode='DryRun')
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$root='__ROOT__'
$target=$root+'/editoruser.settings'
$backup=$root+'/editoruser.settings.before-hassetup-__ID__'
$archive=$root+'/editoruser.settings.hassetup-rollback-__ID__'
$pending=$root+'/editoruser.settings.hassetup-pending-__ID__'
$cutoff=[DateTimeOffset]::Parse('__CUTOFF__')
$before='__BEFORE__';$after='__AFTER__'
function Deadline {if([DateTimeOffset]::UtcNow -ge $cutoff){throw 'experiment cutoff expired'}}
function Absent {if(@(Get-Process -ErrorAction Stop|Where-Object {$_.ProcessName -ieq 'editor'}).Count){throw 'editor present'}}
function Plain([string]$path){
 $cursor=$path
 while($cursor){if(Test-Path -LiteralPath $cursor){if(([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint)){throw 'reparse ancestor'}};$cursor=[IO.Path]::GetDirectoryName($cursor)}
}
function Hash([string]$path){
 $item=Get-Item -LiteralPath $path -ErrorAction Stop
 if($item.PSIsContainer -or $item.Length -le 0 -or $item.Length -gt 65536){throw 'bounded regular settings required'}
 return (Get-FileHash -LiteralPath $path -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
}
function Guard([string]$expected){Deadline;Absent;Plain $root;Plain $target;if((Hash $target) -cne $expected){throw 'current settings changed'}}
Guard $(if($Mode -eq 'Rollback'){$after}else{$before})
foreach($path in @($backup,$archive,$pending)){Plain $path}
if($Mode -eq 'Rollback'){
 if((Hash $backup) -cne $before){throw 'original backup changed'}
 if((Test-Path -LiteralPath $archive) -or (Test-Path -LiteralPath $pending)){throw 'rollback already attempted'}
 $bytes=[IO.File]::ReadAllBytes($backup)
}else{
 if((Test-Path -LiteralPath $backup) -or (Test-Path -LiteralPath $pending)){throw 'apply already attempted or uncertain'}
 $bytes=[Convert]::FromBase64String('__BYTES__')
}
if($Mode -ne 'DryRun'){
 $stream=New-Object IO.FileStream($pending,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try{$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true)}finally{$stream.Dispose()}
 $wanted=$(if($Mode -eq 'Rollback'){$before}else{$after})
 if((Hash $pending) -cne $wanted){throw 'pending bytes changed'}
 Guard $(if($Mode -eq 'Rollback'){$after}else{$before})
 if($Mode -eq 'Rollback'){
  if((Hash $backup) -cne $before -or (Test-Path -LiteralPath $archive)){throw 'rollback backup/context changed'}
  [IO.File]::Replace($pending,$target,$archive)
 }else{
  if(Test-Path -LiteralPath $backup){throw 'backup appeared'}
  [IO.File]::Replace($pending,$target,$backup)
 }
 if((Hash $target) -cne $wanted -or (Hash $backup) -cne $before){throw 'mutation readback uncertain'}
 if($Mode -eq 'Rollback' -and (Hash $archive) -cne $after){throw 'rollback archive uncertain'}
 Deadline;Absent
}
$observed=Hash $target
Deadline;Absent
@{schemaVersion=1;experimentId='__ID__';mode=$Mode;target=$target;beforeSHA256=$before;candidateSHA256=$after;observedSHA256=$observed;backup=$backup;rollbackArchive=$archive;editorAbsent=$true;onlyEditorUserTarget=$true;userAndDX12SeedsChanged=$false;setupResetHypothesisProven=$false;runtimeGraphicsVerified=$false;nativeExecution=$true}|ConvertTo-Json -Compress
'''


def prepare(data, expected_hash, cutoff, experiment_id):
    if not re.fullmatch('[0-9a-f]{32}', experiment_id):
        raise ValueError('Unique lowercase experiment UUID required')
    parsed = datetime.fromisoformat(cutoff.replace('Z', '+00:00'))
    if parsed.utcoffset() is None or parsed.utcoffset().total_seconds() != 0 or not cutoff.endswith('Z'):
        raise ValueError('Explicit UTC cutoff required')
    after, evidence = candidate(data, expected_hash)
    values = dict(ROOT=ROOT, ID=experiment_id, CUTOFF=parsed.isoformat().replace('+00:00', 'Z'),
                  BEFORE=sha(data), AFTER=sha(after), BYTES=base64.b64encode(after).decode())
    ps = PS
    for key, value in values.items():
        ps = ps.replace('__'+key+'__', value)
    report = dict(schemaVersion=1, experimentId=experiment_id, target=ROOT+'/editoruser.settings',
                  beforeSHA256=sha(data), candidateSHA256=sha(after), beforeBytes=len(data),
                  candidateBytes=len(after), scriptSHA256=sha(ps.encode()), notAfterUtc=values['CUTOFF'],
                  change='Insert Hidden.HasSetup=true only', hypothesisProven=False,
                  remoteOperationsPerformed=False, nativeScriptExecutionVerified=False,
                  savedLowEvidence=evidence, expectedFXAA='1', defaultMode='DryRun',
                  rollback='Only before another editor launch; requires exact candidate hash and exact original backup. Later changed settings are never overwritten.')
    return after, ps, report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--settings', type=Path, required=True)
    p.add_argument('--expected-sha256', required=True)
    p.add_argument('--not-after', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--experiment-id', default=uuid.uuid4().hex)
    args = p.parse_args()
    after, script, report = prepare(args.settings.read_bytes(), args.expected_sha256, args.not_after, args.experiment_id)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out/'editoruser.candidate').write_bytes(after)
    (args.out/'experiment.ps1').write_text(script)
    (args.out/'plan.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: report[k] for k in ['experimentId','beforeSHA256','candidateSHA256','scriptSHA256','defaultMode']}))


if __name__ == '__main__':
    main()

"""One-shot official import into a new isolated source/output/workspace.
No GUI input, editor restart, live resource or localization installation.
If disconnected, inspect this operation's receipt instead of restarting it.
"""
from pathlib import Path
import datetime
import argparse
import hashlib
import json
import re
import subprocess
import sys

sys.path.insert(0, '/tmp/witcher-audit')
# Loading this module is offline. Only main() binds the remote transport.
TARGET='user@windows-pc'
def ps(*args,**kwargs): raise RuntimeError('Remote transport is not bound')
def read(*args,**kwargs): raise RuntimeError('Remote transport is not bound')

BUILD = Path(__file__).resolve().parent
NAME = 'import-traveler-combined66-affinity-worldmap-20261010-4456dccfa89040a3a64442b032fe54c2'
EXPECTED_SOURCE_SHA256 = 'befd4cd3f95e0be0f61215c211e1234032f0a0ff2052f26a378a3cff6ef63d64'
REMOTE = 'C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/' + NAME
SOURCE = REMOTE + '/source/panel_worldmap.swf'
OUTPUT = REMOTE + '/outputs/panel_worldmap.redswf'
WORKSPACE = REMOTE + '/workspace/'
HELPER = REMOTE + '/run-owned-affinity-import.ps1'
HELPER_SHA256 = 'd30d1bcb70fbbbd2fdd7b6dbc849e467ae3698c234c64dd0ad259b17797d5b4a'
LOGROOT = 'C:/WitcherMod/verification/g0-isolated/logs/'
PROTECTED = [
    'C:/WitcherMod/project/the_traveler/the_traveler.w3edit',
    'C:/WitcherMod/project/the_traveler/LocalEditorStringDataBaseW3_UTF8_mod.db',
    'C:/WitcherMod/project/the_traveler/workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf',
]


CLONE_RESOURCE = 'C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf'
PROTECTED.append(CLONE_RESOURCE)
PROTECTED.append('C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/gameplay/gui_new/swf/mainmenu/panel_ingamemenu.redswf')
def protected_baseline(path):
    expected = json.loads(Path(path).read_text())
    if not isinstance(expected, dict) or set(expected) != set(PROTECTED):
        raise RuntimeError('Exact fixed original/clone protected paths required')
    if any(not isinstance(value,str) or re.fullmatch(r'[0-9a-f]{64}',value) is None for value in expected.values()):
        raise RuntimeError('Exact SHA256 protected baselines required')
    return expected



def quote(value):
    return "'" + value.replace("'", "''") + "'"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protected_hashes():
    values = ','.join(quote(path) for path in PROTECTED)
    return json.loads(ps("$rows=@(" + values + ");$result=@{};foreach($path in $rows){if(!(Test-Path -LiteralPath $path)){throw ('Missing protected original '+$path)};$result[$path]=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLower()};$result|ConvertTo-Json -Compress"))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--not-after',required=True)
    parser.add_argument('--protected-baseline',type=Path,required=True)
    options=parser.parse_args(argv)
    deadline=datetime.datetime.fromisoformat(options.not_after.replace('Z','+00:00'))
    if deadline.tzinfo is None or deadline.utcoffset() != datetime.timedelta(0):
        raise RuntimeError('Explicit UTC cutoff required')
    expected_protected=protected_baseline(options.protected_baseline)
    if datetime.datetime.now(datetime.timezone.utc) >= deadline - datetime.timedelta(seconds=110):
        raise RuntimeError('Operational batch deadline reached; do not start native tool')
    plan_path = BUILD / 'native-import-plan.json'
    if plan_path.exists():
        raise RuntimeError('Operation already planned; inspect its recorded receipt')
    if sha(BUILD / 'run-owned-affinity-import.ps1') != HELPER_SHA256:
        raise RuntimeError('Pinned process-local diagnostic helper changed')
    if sha(BUILD / 'panel_worldmap.candidate.swf') != EXPECTED_SOURCE_SHA256:
        raise RuntimeError('Reviewed combined66 source hash changed')
    global ps,read
    from remote import ps as operator_ps,read as operator_read
    ps,read=operator_ps,operator_read
    # Private g0 toolkit/depot and new output only; no editor input or installation.
    if ps("@(Get-Process -Name wcc_lite -ErrorAction SilentlyContinue).Count") != '0':
        raise RuntimeError('Another WCC operation is active')
    args = ('import -depot=local -file=' + SOURCE + ' -out=' + OUTPUT +
            ' -agreetoterms -noninteractivecrash -uncookDir C:/WitcherMod/verification/g0-isolated/depot/' +
            ' -workspaceDir ' + WORKSPACE)
    plan = {'operation': NAME, 'target': TARGET, 'source': SOURCE, 'output': OUTPUT,
            'workspace': WORKSPACE, 'helper': HELPER, 'helperSHA256': HELPER_SHA256, 'affinityExperiment': True, 'timeoutMs': 90000, 'arguments': args,
            'sourceSHA256': sha(BUILD / 'panel_worldmap.candidate.swf'),
            'originalProjectFiles': PROTECTED[:3], 'protectedCloneResource': CLONE_RESOURCE, 'protectedCloneResources': PROTECTED[3:],
            'expectedProtectedBefore': expected_protected, 'nativeRuntimeVerified': False,
            'GUIInputRequested': False, 'liveFilesChanged': False, 'deadlineUtc': deadline.isoformat()}
    with plan_path.open('x') as stream:
        stream.write(json.dumps(plan, indent=2) + '\n')
    plan_path.chmod(0o600)
    before = protected_hashes()
    if before != expected_protected:
        raise RuntimeError("Protected original or exact support-repaired clone resource baseline changed; no import")
    if datetime.datetime.now(datetime.timezone.utc) >= deadline - datetime.timedelta(seconds=110):
        raise RuntimeError('Deadline too near for candidate staging')
    ps("if(Test-Path -LiteralPath " + quote(REMOTE) + "){throw 'Candidate directory already exists'};$null=New-Item -ItemType Directory -Path " +
       quote(REMOTE + '/source') + ',' + quote(REMOTE + '/outputs') + ',' + quote(WORKSPACE) + ' -Force')
    subprocess.run(['scp','-o','BatchMode=yes','-o','ConnectTimeout=10',str(BUILD/'run-owned-affinity-import.ps1'),TARGET+':'+HELPER],check=True,capture_output=True,timeout=30)
    if ps('(Get-FileHash -LiteralPath '+quote(HELPER)+' -Algorithm SHA256).Hash.ToLower()') != HELPER_SHA256:
        raise RuntimeError('Uploaded helper SHA mismatch')
    subprocess.run(['scp', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
                    str(BUILD / 'panel_worldmap.candidate.swf'), TARGET + ':' + SOURCE],
                   check=True, capture_output=True, timeout=30)
    remote_hash = ps('(Get-FileHash -LiteralPath ' + quote(SOURCE) + ').Hash.ToLower()')
    if remote_hash != plan['sourceSHA256']:
        raise RuntimeError('Uploaded candidate SHA mismatch')
    (BUILD / 'protected-before.json').write_text(json.dumps(before, indent=2) + '\n')
    # Immutable helper receipt records the owned PID immediately, then its result.
    if datetime.datetime.now(datetime.timezone.utc) >= deadline - datetime.timedelta(seconds=110):
        raise RuntimeError('Deadline too near after preparation; do not launch tool or replay operation')
    result = ps('& ' + quote(HELPER) + ' -Name ' + quote(NAME) + ' -Arguments ' + quote(args) + ' -TimeoutMs 90000')
    for suffix in ['receipt.json', 'stdout.txt', 'stderr.txt']:
        (BUILD / (NAME + '-' + suffix)).write_bytes(read(LOGROOT + NAME + '-' + suffix))
    receipt = json.loads((BUILD / (NAME + '-receipt.json')).read_text(encoding='utf-8-sig'))
    after = protected_hashes()
    (BUILD / 'protected-after.json').write_text(json.dumps(after, indent=2) + '\n')
    if after != before:
        raise RuntimeError('Original project protected hashes changed; investigate before any integration')
    if receipt.get('HelperSHA256') != HELPER_SHA256 or receipt.get('NoWccActiveBeforeStart') is not True or receipt.get('OutputCaptureComplete') is not True:
        raise RuntimeError('Owned affinity diagnostic receipt is incomplete or foreign')
    if receipt['Status'] != 'exited' or receipt['ExitCode'] != 0:
        raise RuntimeError('Official native import failed; inspect archived receipt/logs')
    native = BUILD / 'panel_worldmap.redswf'
    subprocess.run(['scp','-o','BatchMode=yes','-o','ConnectTimeout=10',TARGET+':'+OUTPUT,str(native)],check=True,capture_output=True,timeout=90)
    if native.read_bytes()[:4] != b'CR2W':
        raise RuntimeError('Output is not a native CR2W resource')
    log = (BUILD / (NAME + '-stdout.txt')).read_text()
    match = re.search(r"Saving stripped SWF file as '([^']+)'", log)
    if not match:
        raise RuntimeError('No official stripped GFX path in tool log')
    gfx_remote = match[1]
    normalized=gfx_remote.replace('\\','/')
    if re.fullmatch(r'C:/WitcherMod/verification/g0-isolated/tool-temp/gfximport\{[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{8}){3}\}/panel_worldmap/panel_worldmap.gfx',normalized,re.IGNORECASE) is None:
        raise RuntimeError('Unexpected official isolated GFX temporary output path')
    gfx = BUILD / 'panel_worldmap.gfx'
    subprocess.run(['scp','-o','BatchMode=yes','-o','ConnectTimeout=10',TARGET+':'+normalized,str(gfx)],check=True,capture_output=True,timeout=90)
    if gfx.read_bytes()[:3] not in (b'GFX', b'CFX', b'FWS', b'CWS'):
        raise RuntimeError('Unexpected imported GFX signature')
    evidence = {**plan, 'receipt': str(BUILD / (NAME + '-receipt.json')),
                'exitCode': receipt['ExitCode'], 'affinityApplied': receipt.get('AffinityApplied'), 'affinityBefore': receipt.get('AffinityBefore'), 'affinityAfter': receipt.get('AffinityAfter'), 'diagnosticSamples': receipt.get('Samples'), 'protectedOriginalHashes': after,
                'protectedOriginalFilesUnchanged': True, 'protectedCloneResourceUnchanged': True,
                'redswfSHA256': sha(native), 'redswfBytes': native.stat().st_size,
                'gfxRemote': gfx_remote, 'gfxSHA256': sha(gfx), 'gfxBytes': gfx.stat().st_size,
                'cloneInstalled': False, 'localizationInstalled': False,
                'nativeUIRuntimeVerified': False}
    (BUILD / 'native-import-evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
    print(json.dumps(evidence, indent=2), flush=True)


if __name__ == '__main__':
    main()

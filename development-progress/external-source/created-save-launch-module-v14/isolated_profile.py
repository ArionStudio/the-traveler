#!/usr/bin/env python3
"""Local-only isolated REDkit launch/profile manifest and review gates.

Does not copy, launch, contact Windows, save, or authorize a save trial. The
current desktop worker/lifecycle are deliberately not integrated. Caller must
collect native process/file/log/integrity observations; assertions are evidence
inputs, not independent proof produced by this module.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
from collections.abc import Mapping
from types import MappingProxyType

BASE = 'C:/WitcherMod/verification/desktop-runner-v1'
OFFICIAL_ROOT = 'C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit'
PROJECT = BASE+'/project/traveler_automation/traveler_automation.w3edit'
MAX_LOG_BYTES = 64*1024*1024  # Actual raw startup logs exceeded14MiB; never filter proof bytes.
MAX_INVENTORY_FILES = 300000
MAX_MANIFEST_BYTES = 256*1024*1024
PROOF_MAX_AGE_SECONDS = 120
HASH = re.compile(r'[0-9a-f]{64}\Z')
OPERATION = re.compile(r'[0-9a-f]{32}\Z')
RESERVED = re.compile(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?\Z', re.I)
TITLE = re.compile(r'(?m)^([ \t]*title[ \t]+)"([^"\r\n]+)"([ \t]*\r?$)')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(manifest):
    if type(manifest) is ValidatedManifest:return manifest._fingerprint
    return sha(json.dumps(manifest,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())


def _freeze_json(value):
    if isinstance(value,dict):return MappingProxyType({key:_freeze_json(item) for key,item in value.items()})
    if isinstance(value,list):return tuple(_freeze_json(item) for item in value)
    return value


class ValidatedManifest(Mapping):
    """One operation's independent immutable manifest, not a validation flag.

    Only invariant manifest checks are cached. Native process, proof, receipt,
    and authorization checks still run against their current supplied values.
    """
    __slots__=('_data','_fingerprint','_editor_hash')

    def __init__(self,manifest):
        raw=json.dumps(manifest,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
        if len(raw)>MAX_MANIFEST_BYTES:raise ValueError('Manifest snapshot exceeds bound')
        owned=json.loads(raw)
        validate_manifest(owned)
        editor_hash=next(row['destinationSHA256'] for row in owned['files'] if row['path'].casefold()=='bin/x64_redkit/editor.exe')
        object.__setattr__(self,'_data',_freeze_json(owned))
        object.__setattr__(self,'_fingerprint',sha(raw))
        object.__setattr__(self,'_editor_hash',editor_hash)

    def __getitem__(self,key):return self._data[key]
    def __iter__(self):return iter(self._data)
    def __len__(self):return len(self._data)
    def __setattr__(self,key,value):raise TypeError('Validated manifest is immutable')
    def __delattr__(self,key):raise TypeError('Validated manifest is immutable')


def validated_manifest(manifest):
    return manifest if type(manifest) is ValidatedManifest else ValidatedManifest(manifest)


def utc(value):
    if isinstance(value,str):
        try:value=datetime.fromisoformat(value.replace('Z','+00:00'))
        except ValueError as error:raise ValueError('Invalid UTC timestamp') from error
    if not isinstance(value,datetime) or value.tzinfo is None or value.utcoffset().total_seconds()!=0:
        raise ValueError('Timestamp must be explicitly UTC')
    return value


def relative(value):
    if not isinstance(value,str) or not value or len(value)>512:raise ValueError('Bounded relative path required')
    win=PureWindowsPath(value)
    if win.drive or win.root:raise ValueError('Drive/absolute/UNC path forbidden')
    parts=value.replace('\\','/').split('/')
    for part in parts:
        if (not part or part in ('.','..') or part.endswith((' ','.')) or
            RESERVED.fullmatch(part) or any(ord(c)<32 or c in '<>:"|?*' for c in part)):
            raise ValueError('Ambiguous/traversing/reserved Windows path')
    return '/'.join(parts)


def absolute(value):
    if not isinstance(value,str) or len(value)>1024:raise ValueError('Invalid absolute Windows path')
    value=value.replace('\\','/').rstrip('/')
    if not re.match(r'^[A-Za-z]:/',value):raise ValueError('Explicit local drive required')
    return value[0].upper()+':/'+relative(value[3:])


def equal_path(left,right):
    # Native Core logs can contain duplicate directory separators. Manifest
    # input remains strict; only observed Win32 path spelling is normalized.
    if not isinstance(left,str):raise ValueError('Observed path must be a string')
    native=left.replace('\\','/')
    if not re.match(r'^[A-Za-z]:/',native):raise ValueError('Observed local-drive path required')
    native=native[:3]+re.sub('/+','/',native[3:])
    return absolute(native).casefold()==absolute(right).casefold()


def require_hash(value):
    if not isinstance(value,str) or not HASH.fullmatch(value):raise ValueError('Exact lowercase SHA256 required')
    return value


def raw_transform(data,title):
    if not isinstance(data,bytes) or len(data)>65536:raise ValueError('Bounded gameconf bytes required')
    try:text=data.decode('utf-8')
    except UnicodeError as error:raise ValueError('gameconf must be UTF8') from error
    matches=list(TITLE.finditer(text))
    if len(matches)!=1 or matches[0][2]!='The Witcher 3':raise ValueError('Exactly one original gameconf title required')
    match=matches[0]
    return (text[:match.start(2)]+title+text[match.end(2):]).encode('utf-8')


def make_manifest(*, operation_id, inventory, inventory_complete, gameconf,
                  documents_root, fixture_path, fixture_sha256, fixture_bytes, not_after):
    if inventory_complete is not True:raise ValueError('Complete official runtime inventory required')
    if not isinstance(operation_id,str) or not OPERATION.fullmatch(operation_id):raise ValueError('Unique lowercase operation ID required')
    title='TheTraveler-Verification-'+operation_id
    profile=absolute(documents_root)+'/'+title
    transformed=raw_transform(gameconf,title)
    rows=[]
    if not isinstance(inventory,list) or not 1<=len(inventory)<=MAX_INVENTORY_FILES:raise ValueError('Bounded runtime inventory required')
    for row in inventory:
        if not isinstance(row,dict):raise ValueError('Invalid inventory row')
        path=relative(row.get('path'))
        source_hash=require_hash(row.get('sha256'))
        size=row.get('bytes')
        if type(size) is not int or size<0 or row.get('regular') is not True or row.get('reparsePoint') is not False:
            raise ValueError('Exact regular source-file observations required')
        changed=path.casefold()=='bin/gameconf.cfg'
        if changed and (source_hash!=sha(gameconf) or size!=len(gameconf)):raise ValueError('gameconf source changed')
        rows.append(dict(path=path,sourceSHA256=source_hash,sourceBytes=size,
                         destinationSHA256=sha(transformed) if changed else source_hash,
                         destinationBytes=len(transformed) if changed else size,
                         regular=True,reparsePoint=False))
    manifest=dict(schemaVersion=1,operationId=operation_id,sourceRuntimeRoot=OFFICIAL_ROOT,
        sourceInventoryComplete=True,runtimeRoot=BASE+'/runtime/'+operation_id,
        documentsRoot=absolute(documents_root),profileTitle=title,profileRoot=profile,saveRoot=profile+'/gamesaves',
        project=PROJECT,fixturePath=absolute(fixture_path),fixtureSHA256=fixture_sha256,fixtureBytes=fixture_bytes,
        notAfterUtc=utc(not_after).isoformat().replace('+00:00','Z'),files=rows,
        executable=BASE+'/runtime/'+operation_id+'/bin/x64_RedKit/editor.exe',
        arguments=['-forceshadercacheusage'])
    validate_manifest(manifest)
    return manifest


def validate_manifest(m):
    if type(m) is ValidatedManifest:return m
    if not isinstance(m,dict) or type(m.get('schemaVersion')) is not int or m['schemaVersion']!=1:
        raise ValueError('Manifest schemaVersion 1 required')
    op=m.get('operationId')
    if not isinstance(op,str) or not OPERATION.fullmatch(op):raise ValueError('Invalid operation ID')
    title='TheTraveler-Verification-'+op
    docs=absolute(m.get('documentsRoot'))
    if PureWindowsPath(docs).name.casefold()!='documents':raise ValueError('Explicit observed Documents known-folder root required')
    runtime=BASE+'/runtime/'+op
    expected={'sourceRuntimeRoot':OFFICIAL_ROOT,'runtimeRoot':runtime,'profileTitle':title,
              'profileRoot':docs+'/'+title,'saveRoot':docs+'/'+title+'/gamesaves',
              'project':PROJECT,'executable':runtime+'/bin/x64_RedKit/editor.exe'}
    for field,value in expected.items():
        if m.get(field)!=value:raise ValueError('Manifest resource ownership mismatch: '+field)
    if m.get('sourceInventoryComplete') is not True or m.get('arguments')!=['-forceshadercacheusage']:
        raise ValueError('Complete runtime copy and exact known launch arguments required')
    fixture=absolute(m.get('fixturePath'))
    if not fixture.casefold().startswith((BASE+'/baseline/').casefold()) or not fixture.lower().endswith('.sav'):
        raise ValueError('Only explicitly selected verification baseline SAV may be copied')
    require_hash(m.get('fixtureSHA256'))
    if type(m.get('fixtureBytes')) is not int or not 0<m['fixtureBytes']<=128*1024*1024:raise ValueError('Bounded fixture size required')
    utc(m.get('notAfterUtc'))
    rows=m.get('files')
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_INVENTORY_FILES:raise ValueError('Bounded complete file inventory required')
    seen=set()
    for row in rows:
        if not isinstance(row,dict):raise ValueError('Invalid file row')
        path=relative(row.get('path')).casefold()
        if path in seen:raise ValueError('Casefold duplicate source/destination')
        seen.add(path)
        for key in ('sourceSHA256','destinationSHA256'):require_hash(row.get(key))
        for key in ('sourceBytes','destinationBytes'):
            if type(row.get(key)) is not int or row[key]<0:raise ValueError('Nonnegative exact byte count required')
        if row.get('regular') is not True or row.get('reparsePoint') is not False:raise ValueError('Reparse/nonregular source forbidden')
        if path!='bin/gameconf.cfg' and (row['sourceSHA256']!=row['destinationSHA256'] or row['sourceBytes']!=row['destinationBytes']):
            raise ValueError('Official runtime files must remain byte-identical')
    for required in ('bin/gameconf.cfg','bin/x64_redkit/editor.exe'):
        if required not in seen:raise ValueError('Missing exact runtime dependency '+required)
    # These are necessary copied-tree groups grounded by native bootstrap
    # evidence, not a sufficient/minimal editor-dependency claim.
    for group in ('bin/x64_redkit/d3d12_0/','bin/config/','r4data/engine/','r4data/scripts/'):
        if not any(path.startswith(group) for path in seen):raise ValueError('Missing copied runtime group '+group)
    if not any(path.startswith('bin/x64_redkit/') and path.count('/')==2 and path.endswith('.dll') for path in seen):
        raise ValueError('Missing adjacent official DLL inventory')
    return m


def transformed_gameconf(m,source):
    validate_manifest(m)
    row=next(r for r in m['files'] if r['path'].casefold()=='bin/gameconf.cfg')
    if sha(source)!=row['sourceSHA256'] or len(source)!=row['sourceBytes']:raise ValueError('Changed source gameconf')
    transformed=raw_transform(source,m['profileTitle'])
    if sha(transformed)!=row['destinationSHA256'] or len(transformed)!=row['destinationBytes']:raise ValueError('Unexpected gameconf transformation')
    return transformed


def copy_plan(m):
    validate_manifest(m)
    return dict(schemaVersion=1,manifestSHA256=fingerprint(m),sourceRoot=OFFICIAL_ROOT,
        destinationRoot=m['runtimeRoot'],requireDestinationAbsent=True,requireNoReparseAncestors=True,
        preserveFullInventory=True,files=m['files'],personalProfileCopies=[],
        gameconfPatch=dict(path='bin/gameconf.cfg',beforeTitle='The Witcher 3',afterTitle=m['profileTitle']),
        explicitFixture=dict(source=m['fixturePath'],destination=m['saveRoot']+'/'+PureWindowsPath(m['fixturePath']).name,
            sha256=m['fixtureSHA256'],bytes=m['fixtureBytes'],requireDestinationAbsent=True),
        nativeEditorBootstrapVerified=False,minimalDependencySetClaimed=False,executorImplemented=False,
        requiresOneShotReservation=True,sourceEvidence=[
            dict(path='docs/reviews/feasibility-evidence/isolated-redkit-g0-trials.json',
                 finding='Copied title isolates WCC save/config paths; not initialized editor proof.'),
            dict(path='/tmp/witcher-redkit-isolated/ui-original-populated-control-swfimport-wcc.log',
                 sha256='441ae45d8dd9770178604e8f4cc9da2a7f79bbc28408ad9e02f8d58fa26bebc5',
                 lines=[19,24,28],finding='Native save, editoruser.settings and profile.settings paths use copied title.'),
            dict(path='mod-development/verification/desktop-runner/worker.ps1',
                 finding='Current launch still uses installed editor, exact forceshadercacheusage flag, executable-directory cwd.'),
            dict(path='docs/reviews/feasibility-evidence/native-checkpoint-extension-and-distribution.json',
                 finding='Official engine dependencies permitted; no custom DLL/loader/injection for product.')])


def verify_copy(m,receipt):
    validate_manifest(m)
    if not isinstance(receipt,dict) or receipt.get('manifestSHA256')!=fingerprint(m) or receipt.get('complete') is not True or receipt.get('runtimeRoot')!=m['runtimeRoot']:
        raise ValueError('Complete manifest-bound copy readback required')
    if not all(receipt.get(k) is True for k in ('sourceAncestorsVerified','runtimeAncestorsVerified','profileAncestorsVerified','destinationCreatedNew')):
        raise ValueError('Fresh non-reparse source/runtime/profile ancestry observations required')
    actual=receipt.get('files')
    if not isinstance(actual,list) or len(actual)!=len(m['files']):raise ValueError('Copied runtime membership mismatch')
    index={}
    for row in actual:
        if not isinstance(row,dict):raise ValueError('Invalid copy observation')
        key=relative(row.get('path')).casefold()
        if key in index or row.get('regular') is not True or row.get('reparsePoint') is not False:raise ValueError('Ambiguous copied runtime file')
        index[key]=row
    for expected in m['files']:
        observed=index.get(expected['path'].casefold())
        if not observed or observed.get('sha256')!=expected['destinationSHA256'] or type(observed.get('bytes')) is not int or observed['bytes']!=expected['destinationBytes']:
            raise ValueError('Copied runtime hash/size mismatch')


def check_deadline(m,now):
    if utc(now)>=utc(m['notAfterUtc']):raise ValueError('Isolation authorization expired; no mutation permitted')


def bootstrap_plan(m,copy_receipt,*,editor_present,exclusive,now):
    verify_copy(m,copy_receipt);check_deadline(m,now)
    if editor_present is not False or exclusive is not True:raise ValueError('Editor absence and explicit exclusive desktop required')
    return dict(manifestSHA256=fingerprint(m),phase='welcome_only',executable=m['executable'],
        workingDirectory=m['runtimeRoot']+'/bin/x64_RedKit',arguments=m['arguments'],
        notAfterUtc=m['notAfterUtc'],gameplayAuthorized=False,saveTrialAuthorized=False,
        requireFreshNativeProfileProof=True,requiresOneShotReservation=True,executorImplemented=False)


def validate_process(m,process):
    if not isinstance(process,dict) or type(process.get('pid')) is not int or process['pid']<=0:raise ValueError('Exact editor PID required')
    utc(process.get('startedUtc'))
    expected=m._editor_hash if type(m) is ValidatedManifest else next(r['destinationSHA256'] for r in m['files'] if r['path'].casefold()=='bin/x64_redkit/editor.exe')
    if not equal_path(process.get('executable'),m['executable']) or process.get('executableSHA256')!=expected:
        raise ValueError('Observed copied editor executable/hash mismatch')


def require_native_editor_command(m,native_log):
    """Shared exact launch marker check; caller owns process/log freshness."""
    if not isinstance(native_log,str) or len(native_log.encode())>MAX_LOG_BYTES:raise ValueError('Bounded fresh bootstrap log required')
    allowed_commands=('-forceshadercacheusage','-forceshadercacheusage -useGpuByVendorId=3')
    observed_commands=[]
    commands=re.findall(r"\[Engine\] Engine running with command line parameters '([^'\r\n]*)'",native_log)
    # Welcome can precede the Engine command marker. Its native Memory dump
    # includes commands for other running processes, so only editor/WCC rows
    # participate in this gate; ordinary browser rows are not launch evidence.
    memory_editor_commands=[]
    for command in re.findall(r'\[Memory\] Memory:[ \t]*CMD:[ \t]*([^\r\n]*)',native_log):
        parsed=re.fullmatch(r'"([^"\r\n]+)"([^\r\n]*)',command)
        if parsed is None:
            if re.search(r'(?:editor|wcc_lite)\.exe\b',command,re.I):
                raise ValueError('Malformed native editor/WCC Memory command evidence')
            continue
        executable,arguments=parsed.groups()
        basename=executable.replace('\\','/').rsplit('/',1)[-1].lower()
        if basename not in ('editor.exe','wcc_lite.exe'):continue
        if basename!='editor.exe' or not equal_path(executable,m['executable']) or arguments.strip() not in allowed_commands:
            raise ValueError('Foreign/conflicting native editor/WCC Memory command evidence')
        memory_editor_commands.append(command)
        observed_commands.append(arguments.strip())
    if (not commands and not memory_editor_commands) or any(command.strip() not in allowed_commands for command in commands):
        raise ValueError('Native editor bootstrap command-line evidence required; WCC logs rejected')
    observed_commands.extend(command.strip() for command in commands)
    if len(set(observed_commands))!=1:raise ValueError('Conflicting exact native editor command observations')


def observe_bootstrap(m,copy_receipt,*,process,native_log,observed_at,welcome_only,
                      personal_integrity_verified,personal_integrity_receipt_sha256,
                      log_observation):
    verify_copy(m,copy_receipt);validate_process(m,process);check_deadline(m,observed_at)
    if welcome_only is not True or personal_integrity_verified is not True:raise ValueError('Welcome-only and unchanged personal integrity observations required')
    require_hash(personal_integrity_receipt_sha256)
    if not isinstance(native_log,str) or len(native_log.encode())>MAX_LOG_BYTES:raise ValueError('Bounded fresh bootstrap log required')
    if (not isinstance(log_observation,dict) or log_observation.get('pid')!=process['pid'] or
        log_observation.get('startedUtc')!=process['startedUtc'] or log_observation.get('readAfterLaunch') is not True or
        not equal_path(log_observation.get('path'),m['runtimeRoot']+'/bin/editor.log') or
        log_observation.get('sha256')!=sha(native_log.encode()) or
        not utc(process['startedUtc'])<=utc(log_observation.get('modifiedUtc'))<=utc(observed_at)):
        raise ValueError('Fresh exact-process native log observation required')
    require_native_editor_command(m,native_log)
    expected={'Root path':m['runtimeRoot'],'Base path':m['runtimeRoot']+'/bin','Save directory set to':m['saveRoot']}
    for label,path in expected.items():
        values=re.findall(r'\[(?:Core|Engine)\] '+re.escape(label)+r":? '([^'\r\n]+)'",native_log)
        if not values or any(not equal_path(value,path) for value in values):raise ValueError('Absent/conflicting native '+label)
    # New unique title intentionally has no previous settings. Missing-file
    # native reads are valid path observations; they do not prove durable flush.
    for filename in ('editoruser.settings','profile.settings'):
        values=re.findall(r"CreateFile failed to open '([^'\r\n]*[\\/]"+re.escape(filename)+r")' for reading",native_log)
        if not values or any(not equal_path(value,m['profileRoot']+'/'+filename) for value in values):
            raise ValueError('Missing/conflicting native settings profile path')
    if utc(observed_at)<utc(process['startedUtc']):raise ValueError('Observation predates process')
    return dict(schemaVersion=1,manifestSHA256=fingerprint(m),process=dict(process),
        observedAtUtc=utc(observed_at).isoformat().replace('+00:00','Z'),nativeLogSHA256=sha(native_log.encode()),
        logObservation=dict(log_observation),
        personalIntegrityReceiptSHA256=personal_integrity_receipt_sha256,welcomeOnly=True,
        nativePathsVerified=True,settingsPathsVerified=True,personalIntegrityVerified=True,
        diskDurabilityVerified=False)


def authorize_play(m,proof,*,process,now):
    validate_manifest(m);check_deadline(m,now);validate_process(m,process)
    if not isinstance(proof,dict) or type(proof.get('schemaVersion')) is not int or proof['schemaVersion']!=1 or proof.get('manifestSHA256')!=fingerprint(m):
        raise ValueError('Manifest-bound native editor isolation proof required')
    if proof.get('process')!=process or not all(proof.get(k) is True for k in ('welcomeOnly','nativePathsVerified','settingsPathsVerified','personalIntegrityVerified')):
        raise ValueError('Current exact process/profile proof required')
    require_hash(proof.get('nativeLogSHA256'));require_hash(proof.get('personalIntegrityReceiptSHA256'))
    log=proof.get('logObservation')
    if (not isinstance(log,dict) or log.get('pid')!=process['pid'] or log.get('startedUtc')!=process['startedUtc'] or
        log.get('sha256')!=proof['nativeLogSHA256'] or log.get('readAfterLaunch') is not True or
        not equal_path(log.get('path'),m['runtimeRoot']+'/bin/editor.log') or
        not utc(process['startedUtc'])<=utc(log.get('modifiedUtc'))<=utc(proof.get('observedAtUtc'))):
        raise ValueError('Native log proof does not belong to current editor')
    age=(utc(now)-utc(proof.get('observedAtUtc'))).total_seconds()
    if not 0<=age<=PROOF_MAX_AGE_SECONDS:raise ValueError('Native bootstrap proof stale/future')
    return dict(manifestSHA256=fingerprint(m),process=dict(process),project=m['project'],
        fixturePath=m['fixturePath'],fixtureSHA256=m['fixtureSHA256'],saveRoot=m['saveRoot'],
        gameplayAuthorized=True,saveTrialAuthorized=False,diskDurabilityVerified=False,
        requireProtectionHeld=True,requiresExplicitSaveProtocol=True,
        requiresOneShotReservation=True,executorImplemented=False)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    args=parser.parse_args(argv)
    if args.manifest.stat().st_size>MAX_MANIFEST_BYTES:parser.error('Manifest exceeds bound')
    try:result=copy_plan(json.loads(args.manifest.read_text()))
    except (ValueError,OSError) as error:parser.error(str(error))
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=='__main__':main()

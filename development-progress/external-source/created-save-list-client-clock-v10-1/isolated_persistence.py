"""One-shot native save/reload trial for the explicitly copied REDkit runtime.

Import performs no IO. Caller supplies an already protected loaded fixture and
an initial accepted Welcome isolation proof; fresh process/log/hash observations
are collected again before every command. Never use the ordinary installed exe.
Native stage receipts are not disk serialization proof without file provenance
and a matching restored checkpoint. No retry, deletion, rollback or unlock/end.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime,timezone,timedelta
import math
import re
import time

import isolated_profile as profile
import save_snapshot
from client import positive_seconds
from console_state import cursor,drain,restore,write_state
from lifecycle import owned_main,same_process,utc_now,utc_text
from native_map import NativeMapDriver
from smoke import SmokeError,unsafe_transition,receipt as session_receipt

SOURCE_TOKEN='isolated-persistence-v1'
SAFE_NAME=re.compile(r'[A-Za-z0-9_.-]{1,128}\Z')

def validate_console_command(command):
    # Match the worker's closed ASCII alphabet and full 160-character bound.
    if not isinstance(command,str) or len(command)>160 or not re.fullmatch(r'[a-zA-Z0-9_(), ."-]+',command):
        raise SmokeError('Bounded console command required')
    return command
MAX_LOG=64*1024*1024
LOG_CHUNK=32*1024
LOG_BATCH_CHUNKS=32
MAX_JSON=1024*1024

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def signature(rows):
    return [[r['name'],r['bytes'],r['sha256']] for r in save_snapshot.validate_files({'files':rows})]

def parse_receipt(line):
    if 'TRAVELER_PERSISTENCE|' not in line:return None
    result={}
    for part in line.split('TRAVELER_PERSISTENCE|',1)[1].strip().split('|'):
        if '=' not in part:raise SmokeError('Malformed persistence receipt')
        k,v=part.split('=',1)
        if not k or k in result:raise SmokeError('Ambiguous persistence receipt')
        result[k]=v
    return result

def _stdin_read_wrapper(script,end):
    """Hash all bounded UTF8 stdin before parsing/executing any inspector code."""
    return """$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false)
$end=[DateTimeOffset]::Parse('%s')
$inputStream=$null;$memory=$null;$hash=$null
try{
 if([DateTimeOffset]::UtcNow -ge $end){throw 'Read-only inspection cutoff expired'}
 $inputStream=[Console]::OpenStandardInput();$memory=New-Object IO.MemoryStream;$buffer=New-Object byte[] 32768
 while($true){
  if([DateTimeOffset]::UtcNow -ge $end){throw 'Read-only payload deadline expired'}
  $count=$inputStream.Read($buffer,0,$buffer.Length)
  if(!$count){break}
  if($memory.Length+$count -gt 1048576){throw 'Read-only script payload exceeds bound'}
  $memory.Write($buffer,0,$count)
 }
 $payload=$memory.ToArray();$hash=[Security.Cryptography.SHA256]::Create()
 if(([BitConverter]::ToString($hash.ComputeHash($payload))).Replace('-','').ToLowerInvariant() -cne '%s'){throw 'Read-only script payload hash mismatch'}
 $encoding=New-Object Text.UTF8Encoding($false,$true);$text=$encoding.GetString($payload)
 $code=[ScriptBlock]::Create($text)
 if([DateTimeOffset]::UtcNow -ge $end){throw 'Read-only execution deadline expired'}
 & $code
 exit 0
}catch{[Console]::Error.WriteLine($_.Exception.Message);exit 1}
finally{if($inputStream){$inputStream.Dispose()};if($memory){$memory.Dispose()};if($hash){$hash.Dispose()}}
"""%(utc_text(end),hashlib.sha256(script.encode('utf-8')).hexdigest())


def read_json(life,script):
    """One bounded read-only execution; drain both channels and retain partial IO."""
    if not isinstance(script,str) or len(script.encode('utf-8'))>1048576:raise SmokeError('Bounded UTF8 inspector script required')
    seconds=min(30,life.remaining());end_monotonic=time.monotonic()+seconds
    if life.not_after is None or utc_now()>=life.not_after:raise SmokeError('Current inspector cutoff required')
    end=min(life.not_after,utc_now()+timedelta(seconds=seconds))
    def remaining():
        value=min(life.remaining(),end_monotonic-time.monotonic(),(end-utc_now()).total_seconds())
        if value<=0:raise TimeoutError('Read-only inspection original deadline expired')
        return value
    encoded=base64.b64encode(script.encode('utf-16-le')).decode();payload=None
    # Keep the OpenSSH argv below cmd.exe's8KiB limit. Hash the one stdin
    # payload before native execution; never retry a partial write/execution.
    if len(encoded)>6000:
        encoded=base64.b64encode(_stdin_read_wrapper(script,end).encode('utf-16-le')).decode();payload=script.encode('utf-8')
        if len(encoded)>6000:raise SmokeError('Read-only stdin wrapper exceeds command bound')
    command='powershell.exe -NoProfile -NonInteractive -EncodedCommand '+encoded
    streams=[];channel=None;data=bytearray();errors=bytearray();exit_code=None;phase='ssh_open'
    try:
        streams=list(life.runner.ssh.exec_command(command,timeout=remaining(),bufsize=0))
        incoming,out,err=streams;channel=out.channel
        if payload is not None:
            phase='stdin_write';incoming.channel.settimeout(remaining())
            incoming.write(payload);incoming.flush();incoming.channel.shutdown_write();remaining()
        phase='native_output'
        while True:
            remaining()
            # ChannelFile.read(maximum) waits for EOF and discards useful
            # partial evidence on timeout. Read ready bounded chunks from
            # both streams so stderr cannot fill its SSH window behind stdout.
            if channel.recv_ready():
                channel.settimeout(remaining());data.extend(channel.recv(min(32768,MAX_JSON+1-len(data))))
                if len(data)>MAX_JSON:raise SmokeError('Read-only persistence stdout exceeds bound')
            if channel.recv_stderr_ready():
                channel.settimeout(remaining());errors.extend(channel.recv_stderr(min(8192,8193-len(errors))))
                if len(errors)>8192:raise SmokeError('Read-only persistence stderr exceeds bound')
            if channel.exit_status_ready() and (channel.eof_received or channel.closed) and not channel.recv_ready() and not channel.recv_stderr_ready():
                exit_code=channel.recv_exit_status();remaining();break
            time.sleep(min(.01,remaining()))
        phase='validate_output'
        if exit_code!=0 or errors.strip():raise SmokeError('Read-only persistence inspection failed')
        return json.loads(data.decode('utf-8-sig'))
    except Exception as error:
        evidence={'schemaVersion':1,'sourceToken':SOURCE_TOKEN,'scriptSHA256':hashlib.sha256(script.encode()).hexdigest(),
            'exitCode':exit_code,'stdout':data[:65536].decode('utf-8','replace'),'stderr':errors[:8192].decode('utf-8','replace'),
            'stdoutObservedBytes':len(data),'stderrObservedBytes':len(errors),'error':str(error)[:2048],
            'errorType':type(error).__name__,'phase':phase,'completeOutputClaimed':False}
        life.record('isolated-persistence-inspection-failure',evidence)
        raise
    finally:
        # Paramiko ChannelFile.close() does not close its owning SSH Channel.
        # Release this one exec session on success, rejection and unknown IO;
        # closing it never authorizes a replay of its native script.
        try:
            for stream in streams:
                try:stream.close()
                except Exception:pass
        finally:
            if channel is not None:channel.close()

def inspect_saves(life,root):
    root=profile.absolute(root)
    if "'" in root:raise SmokeError('Ambiguous fixed save root')
    # Reuse the reviewed byte-for-byte hashing/membership loop with only its
    # explicit validated source changed; no caller shell expression is accepted.
    marker="$root='"+save_snapshot.SOURCE+"'"
    assert save_snapshot.HASH_SCRIPT.count(marker)==1
    script=save_snapshot.HASH_SCRIPT.replace(marker,"$root='"+root+"'")
    value=read_json(life,script)
    if not isinstance(value,dict) or value.get('schemaVersion')!=1 or value.get('source')!=root:raise SmokeError('Exact observed save root required')
    value['files']=save_snapshot.validate_files(value)
    if any(type(r.get('mtimeTicks')) is not int for r in value['files']):raise SmokeError('Save observation metadata missing')
    return value

def native_log_snapshot(life,path):
    """Raw fixed-at-start file snapshot; explicit growth/non-atomicity evidence.

    readv requests at most1MiB per batch; no filtered log is called a full file.
    Growing append-only logs may yield a prefix of the later file; truncation or
    header replacement rejects. Same-size interior replacement is not proven.
    """
    with life.remote_io(life.runner.sftp.open,path,'rb') as stream:
        before=life.remote_io(stream.stat);size=before.st_size
        if type(size) is not int or not 1<=size<=MAX_LOG:raise SmokeError('Native isolation log size exceeds bound')
        header_size=min(128,size)
        life.remote_io(stream.seek,0);header=life.remote_io(stream.read,header_size)
        if not isinstance(header,bytes) or len(header)!=header_size:raise SmokeError('Native isolation header incomplete')
        chunks=[]
        for offset in range(0,size,LOG_CHUNK*LOG_BATCH_CHUNKS):
            requested=[(start,min(LOG_CHUNK,size-start)) for start in range(offset,min(size,offset+LOG_CHUNK*LOG_BATCH_CHUNKS),LOG_CHUNK)]
            if callable(getattr(stream,'readv',None)):
                blocks=life.remote_io(lambda:list(stream.readv(requested)))
            else:
                life.remote_io(stream.seek,offset)
                blocks=[life.remote_io(stream.read,sum(n for _,n in requested))]
                requested=[(offset,sum(n for _,n in requested))]
            if len(blocks)!=len(requested) or any(not isinstance(data,bytes) or len(data)!=n for data,(_,n) in zip(blocks,requested)):
                raise SmokeError('Native isolation snapshot block incomplete')
            chunks.extend(blocks)
    # An old open handle can still expose a replaced file. Reopen the exact path
    # for the final current-path observation, like the native FreshLog reader.
    with life.remote_io(life.runner.sftp.open,path,'rb') as current:
        after=life.remote_io(current.stat)
        life.remote_io(current.seek,0);after_header=life.remote_io(current.read,header_size)
        if after.st_size<size or after_header!=header:raise SmokeError('Native isolation log truncated/header replaced')
    payload=b''.join(chunks)
    if len(payload)!=size or payload[:header_size]!=header:raise SmokeError('Native isolation byte snapshot mismatch')
    return payload,{'sourcePath':path,'sourceBytesBefore':size,'sourceBytesAfter':after.st_size,'capturedBytes':len(payload),
        'capturedSHA256':hashlib.sha256(payload).hexdigest(),'headerSHA256':hashlib.sha256(header).hexdigest(),
        'headerVerifiedAfterRead':True,'completeAtReadStart':True,'fullCurrentFileClaimed':after.st_size==size,
        'filteredText':False,'sourceAtomicityVerified':False,'modifiedSeconds':after.st_mtime}

def validate_log_snapshot(native,snapshot,path):
    if not isinstance(snapshot,dict) or snapshot.get('sourcePath')!=path:raise SmokeError('Raw native log snapshot provenance missing')
    encoded=native.encode('utf-8');size=snapshot.get('capturedBytes')
    if size==len(encoded)+3:encoded=b'\xef\xbb\xbf'+encoded
    if (type(size) is not int or not 1<=size<=MAX_LOG or len(encoded)!=size or
        snapshot.get('sourceBytesBefore')!=size or type(snapshot.get('sourceBytesAfter')) is not int or snapshot['sourceBytesAfter']<size or
        snapshot.get('capturedSHA256')!=hashlib.sha256(encoded).hexdigest() or
        snapshot.get('headerSHA256')!=hashlib.sha256(encoded[:min(128,size)]).hexdigest() or
        snapshot.get('headerVerifiedAfterRead') is not True or snapshot.get('completeAtReadStart') is not True or
        snapshot.get('fullCurrentFileClaimed') is not (snapshot['sourceBytesAfter']==size) or
        snapshot.get('filteredText') is not False or snapshot.get('sourceAtomicityVerified') is not False):
        raise SmokeError('Raw log size/hash/growth/header proof invalid or overclaims')

def inspect_isolation(life,manifest):
    """Actual read-only process hash + bounded copied log + both save trees."""
    profile.validate_manifest(manifest)
    identity=life.session or {};pid=identity.get('pid')
    if type(pid) is not int or pid<=0:raise SmokeError('Current owned PID missing')
    script="""$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$p=Get-Process -Id %d -ErrorAction Stop
$exe=$p.MainModule.FileName.Replace('\\','/')
$started=$p.StartTime.ToUniversalTime().ToString('o')
$f=Get-Item -LiteralPath $exe -Force
if($f.Length -gt 1073741824 -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'copied_executable_invalid'}
$hash=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
$after=Get-Item -LiteralPath $exe -Force
if($after.Length -ne $f.Length -or $after.LastWriteTimeUtc.Ticks -ne $f.LastWriteTimeUtc.Ticks){throw 'copied_executable_changed'}
$p.Refresh();if($p.HasExited){throw 'copied_process_exited'}
if($p.StartTime.ToUniversalTime().ToString('o') -cne $started -or $p.MainModule.FileName.Replace('\\','/') -ine $exe){throw 'copied_process_changed'}
@{pid=$p.Id;startedUtc=$started;executable=$exe;executableSHA256=$hash}|ConvertTo-Json -Compress
"""%pid
    process=read_json(life,script)
    path=manifest['runtimeRoot']+'/bin/editor.log'
    native,snapshot=native_log_snapshot(life,path)
    observation={'observedAtUtc':utc_text(utc_now()),'process':process,'nativeLog':native.decode('utf-8-sig'),
        'nativeLogPath':path,'nativeLogSHA256':hashlib.sha256(native.decode('utf-8-sig').encode()).hexdigest(),'nativeLogModifiedSeconds':snapshot['modifiedSeconds'],
        'nativeLogSnapshot':snapshot,
        'personal':inspect_saves(life,save_snapshot.SOURCE),'owned':inspect_saves(life,manifest['saveRoot'])}
    # Hashes and all raw root/command line observations are retained, never an
    # uncorrelated caller Boolean that simply says isolation is true.
    observation['observedAtUtc']=utc_text(utc_now())
    return observation

def validate_isolation(manifest,bootstrap,observation,identity,now,*,cold_scope=None,cold_client_observation=None):
    profile.validate_manifest(manifest)
    if cold_scope is None:profile.check_deadline(manifest,now)
    process=observation.get('process',{});profile.validate_process(manifest,process)
    if not same_process(process,identity):raise SmokeError('Live copied process differs from lease')
    if cold_scope is None and (bootstrap.get('manifestSHA256')!=profile.fingerprint(manifest) or bootstrap.get('process')!=process or
        not all(bootstrap.get(k) is True for k in ('welcomeOnly','nativePathsVerified','settingsPathsVerified','personalIntegrityVerified'))):
        raise SmokeError('Initial accepted exact copied Welcome isolation proof required')
    if not profile.utc(process['startedUtc'])<=profile.utc(bootstrap.get('observedAtUtc'))<=profile.utc(observation.get('observedAtUtc')):
        raise SmokeError('Welcome/current isolation chronology invalid')
    for key in (('nativeLogSHA256','personalIntegrityReceiptSHA256') if cold_scope is None else ('nativeLogSHA256',)):profile.require_hash(bootstrap.get(key))
    age=(profile.utc(now)-profile.utc(observation.get('observedAtUtc'))).total_seconds()
    if not 0<=age<=30:raise SmokeError('Fresh persistence isolation observation required')
    native=observation.get('nativeLog')
    if not isinstance(native,str) or len(native.encode())>MAX_LOG or hashlib.sha256(native.encode()).hexdigest()!=observation.get('nativeLogSHA256'):
        raise SmokeError('Native log bytes/hash invalid')
    if not profile.equal_path(observation.get('nativeLogPath'),manifest['runtimeRoot']+'/bin/editor.log'):
        raise SmokeError('Foreign native log path')
    validate_log_snapshot(native,observation.get('nativeLogSnapshot'),observation['nativeLogPath'])
    modified=observation.get('nativeLogModifiedSeconds')
    if type(modified) not in (int,float) or not math.isfinite(modified) or not profile.utc(process['startedUtc'])<=datetime.fromtimestamp(modified,tz=timezone.utc)<=profile.utc(observation['observedAtUtc']):
        raise SmokeError('Native copied log predates process or has future modification')
    profile.require_native_editor_command(manifest,native)
    for label,expected in (('Root path',manifest['runtimeRoot']),('Base path',manifest['runtimeRoot']+'/bin'),('Save directory set to',manifest['saveRoot'])):
        values=re.findall(r'\[(?:Core|Engine)\] '+re.escape(label)+r":? '([^'\r\n]+)'",native)
        if not values or any(not profile.equal_path(v,expected) for v in values):raise SmokeError('Native copied path missing/conflicting: '+label)
    for filename in ('editoruser.settings','profile.settings'):
        values=re.findall(r"CreateFile failed to open '([^'\r\n]*[\\/]"+re.escape(filename)+r")' for reading",native)
        if (not values and cold_scope is None) or any(not profile.equal_path(v,manifest['profileRoot']+'/'+filename) for v in values):raise SmokeError('Initial native settings path evidence missing/conflicting')
    if cold_scope is not None:validate_cold_profile(manifest,cold_scope,observation.get('coldProfile'),process,now,client_observation=cold_client_observation)
    for field,path in (('personal',save_snapshot.SOURCE),('owned',manifest['saveRoot'])):
        value=observation.get(field,{})
        if value.get('source')!=path:raise SmokeError('Observed save membership source mismatch')
        signature(value.get('files'))
    if cold_scope is not None:
        rows=observation['coldProfile']['files']
        current=[dict(name=row['path'][10:],bytes=row['bytes'],sha256=row['sha256']) for row in rows if row['path'].casefold().startswith('gamesaves/')]
        if signature(current)!=signature(observation['owned']['files']):raise SmokeError('Owned save/profile inventory observations disagree')
    return digest(observation)

def _persistence_matches(lines,stage,token,operation,authorization,*,allow_loading=False):
    # A loading marker belongs only to this explicitly reserved Load chain.
    # Death remains fatal even on the same line as an allowed loading marker.
    if any(unsafe_transition(line) and (not allow_loading or 'ProcessUnconscious' in line or "NoSave lock 'player_death'" in line) for line in lines):
        raise SmokeError('Unsafe native transition during persistence command')
    target={'arm':'armed','save':'save_completed','load':'load_submitted','verify':'restoration_matched','status':'status','abort':'uncertain'}[stage]
    matches=[]
    for line in lines:
        if session_receipt(line) is not None:raise SmokeError('Protected session changed during persistence interval')
        fields=parse_receipt(line)
        if not fields:continue
        if (fields.get('schema')!='1' or fields.get('source_token')!=SOURCE_TOKEN or fields.get('request')!=str(token) or
            fields.get('operation')!=operation or fields.get('external_proof')!=authorization):raise SmokeError('Foreign/uncorrelated persistence callback')
        if fields.get('native_filesystem_verified')!='false':raise SmokeError('Native receipt overclaims isolation')
        # Arm has no progress callbacks. Do not discard same-authority Save or
        # other transitions before certifying a phase-zero no-save rejection.
        if stage=='arm':
            if fields.get('stage') not in ('armed','arm_rejected'):
                raise SmokeError('Unexpected native transition during Arm')
            if fields.get('stage')=='armed' and (fields.get('phase')!='1' or fields.get('save_submitted') not in (None,'false')):
                raise SmokeError('Armed receipt has contradictory phase or save effect')
        if stage=='arm' and fields.get('stage')=='arm_rejected':
            if (fields.get('phase')!='0' or fields.get('save_submitted')!='false' or not fields.get('reason') or
                fields.get('created_filename')!='' or fields.get('metadata_verified')!='false' or fields.get('deferrals_verified')!='false'):
                raise SmokeError('Rejected Arm lacks exact phase-zero no-save evidence')
            matches.append(fields)
            continue
        if fields.get('reason') and stage not in ('status','abort'):raise SmokeError('Native persistence stopped: '+fields['reason'])
        if fields.get('stage')==target:matches.append(fields)
    if len(matches)>1:raise SmokeError('Duplicate native terminal completion; no acceptance')
    return matches


def created_save(before,after,native_name):
    if not isinstance(native_name,str) or not SAFE_NAME.fullmatch(native_name) or native_name in ('.','..'):raise SmokeError('Safe exact native save filename required')
    old={r['name']:r for r in save_snapshot.validate_files({'files':before})}
    new={r['name']:r for r in save_snapshot.validate_files({'files':after})}
    for name,row in old.items():
        if name not in new or (new[name]['bytes'],new[name]['sha256'])!=(row['bytes'],row['sha256']):raise SmokeError('Preexisting owned save changed unexpectedly')
    names=(native_name,) if native_name.lower().endswith('.sav') else (native_name+'.sav',)
    matches=[new[n] for n in names if n in new and n not in old]
    if len(matches)!=1 or matches[0]['bytes']<=0:raise SmokeError('Exact newly created native Manual save file not observed')
    stem=matches[0]['name'][:-4]
    if any(name not in old and name not in (stem+'.sav',stem+'.png',stem+'.jpg',stem+'.bmp',stem+'.json') for name in new):
        raise SmokeError('Unrelated new owned files appeared during explicit save')
    metadata=new.get(stem+'.json')
    if metadata is not None and stem+'.json' not in old and not 0<metadata['bytes']<=65536:
        raise SmokeError('Created native metadata exceeds bound')
    return matches[0]

class IsolatedPersistenceDriver(NativeMapDriver):
    """Explicit stages; every console input has durable one-shot reservation."""
    def __init__(self,lifecycle,manifest,bootstrap,copy_receipt,*,attachment=None,observer=inspect_isolation):
        super().__init__(lifecycle)
        profile.verify_copy(manifest,copy_receipt)
        # Initial authority is established only while the actual Welcome proof
        # is fresh; later actions require their own current read-only inspection.
        authorized_at=utc_now()
        if attachment is not None:
            if (attachment.get('schemaVersion')!=1 or attachment.get('manifestSHA256')!=profile.fingerprint(manifest) or
                attachment.get('proofSHA256')!=digest(bootstrap) or not isinstance(attachment.get('owner'),dict) or
                any(attachment['owner'].get(k)!=v for k,v in bootstrap.get('process',{}).items()) or
                attachment.get('requireProtectionHeld') is not True or attachment.get('saveTrialAuthorized') is not False):
                raise SmokeError('Durable initial isolated attachment authorization required')
            for key in ('fixtureReceiptSHA256','specSHA256'):profile.require_hash(attachment.get(key))
            authorized_at=profile.utc(attachment.get('createdUtc'))
            if authorized_at>utc_now():raise SmokeError('Initial attachment authorization is in the future')
        profile.authorize_play(manifest,bootstrap,process=bootstrap.get('process'),now=authorized_at)
        self.manifest=manifest;self.bootstrap=bootstrap;self.observer=observer
        self.path=lifecycle.directory/'isolated-persistence-state.json'
        self.state=json.loads(self.path.read_text()) if self.path.exists() else None
        if self.state and (self.state.get('schemaVersion')!=1 or self.state.get('sourceToken')!=SOURCE_TOKEN or
            self.state.get('manifestSHA256')!=profile.fingerprint(self.manifest) or self.state.get('operationId')!=self.manifest['operationId']):
            raise SmokeError('Persisted persistence operation schema/manifest scope changed')

    def _target(self,main):
        profile.check_deadline(self.manifest,utc_now())
        super()._target(main)

    def _inspect(self):
        observation=self.observer(self.life,self.manifest)
        validate_isolation(self.manifest,self.bootstrap,observation,self.life.session,utc_now())
        if self.state and signature(observation['personal']['files'])!=self.state['personalBefore']:
            raise SmokeError('Personal save membership/content changed; all persistence actions stopped')
        self.life.record('isolated-persistence-observation',observation)
        return observation

    def recover_rejected_arm(self,response_path,failure_path,*,timeout=30):
        """Retire only the recorded pre-key alphabet/length rejection of Arm.

        The legacy worker's exact Bounded error precedes every Key call. Its
        Unsupported-character error does not, and is deliberately ineligible.
        This local transition never submits a console command or clears evidence.
        """
        self.life.deadline=time.monotonic()+positive_seconds(timeout)
        if (not self.life.exclusive or not self.life.session or self.life.session.get('state')!='fixture_loaded' or
            not self.life.not_after or utc_now()>=self.life.not_after):
            raise SmokeError('Loaded fixture and exclusive unexpired desktop lease required')
        state_bytes=self.path.read_bytes();self.state=json.loads(state_bytes);state=self.state
        if (state.get('schemaVersion')!=1 or state.get('sourceToken')!=SOURCE_TOKEN or state.get('phase')!='unknown' or
            state.get('manifestSHA256')!=profile.fingerprint(self.manifest) or state.get('operationId')!=self.manifest['operationId'] or
            not same_process(state.get('identity',{}),self.life.session) or
            any(key in state for key in ('receipt','logCursor','createdSave','createdNativeName'))):
            raise SmokeError('Only an unobserved same-process Arm can be reconciled')
        token=state.get('token')
        if type(token) is not int or not 1<=token<=2147483647:raise SmokeError('Invalid retained Arm token')
        reservation=self.life.directory/f'isolated-persistence-{token}-arm.json'
        if set(self.life.directory.glob(f'isolated-persistence-{token}-*.json'))!={reservation}:
            raise SmokeError('Additional stage reservation prevents Arm recovery')
        reservation_bytes=reservation.read_bytes();reserved=json.loads(reservation_bytes)
        expected=f'traveler_isolated_persistence_arm({state["sessionToken"]},{token},"{state["operationId"]}","{state["authorizationSHA256"]}",-1)'
        if (reserved.get('stage')!='arm' or reserved.get('token')!=token or reserved.get('command')!=expected or
            reserved.get('identity')!=state['identity'] or reserved.get('authorizationSHA256')!=state['authorizationSHA256'] or
            reserved.get('inputIds')!=[] or state.get('slot')!=-1):
            raise SmokeError('Exact untouched Arm reservation required')
        evidence=[]
        for path,kind in ((Path(response_path),'typekeys'),(Path(failure_path),'isolated-persistence-failure')):
            match=re.fullmatch(r'(\d+)-(\d+)-'+kind+r'\.json',path.name)
            if path.parent.resolve()!=self.life.directory.resolve() or path.is_symlink() or not match:
                raise SmokeError('Original same-lifecycle rejection event required')
            evidence.append((path,path.read_bytes(),int(match[1]),int(match[2])))
        response=json.loads(evidence[0][1]);failure=json.loads(evidence[1][1])
        if (evidence[1][2]<=evidence[0][2] or evidence[1][3]!=evidence[0][3]+1 or
            response.get('ok') is not False or response.get('error')!='Bounded console command required' or
            not re.fullmatch(r'[0-9a-f]{32}',str(response.get('id',''))) or
            response.get('inputAttempted',False) is not False or response.get('inputDispatched',False) is not False or
            failure!={'stage':'arm','token':token,'error':'Worker rejected typekeys: Bounded console command required',
                     'phase':'unknown','saveRetried':False,'diskDurabilityVerified':False}):
            raise SmokeError('Explicit adjacent pre-key Arm rejection required; uncertainty cannot recover')
        # No second submission/unknown outcome may be hidden by choosing an older
        # rejection. Read-only observations and capture files remain harmless.
        def require_no_later_input():
            for path in self.life.directory.glob('*.json'):
                event=re.fullmatch(r'(\d+)-(\d+)-(.+)\.json',path.name)
                if event and int(event[1])>evidence[0][2] and event[3] in ('typekeys','key','unknown-request'):
                    raise SmokeError('Later input or unknown request requires reconciliation')
        require_no_later_input()
        # Retirement is local bookkeeping, so it must not require an input to
        # refresh the 120-second health proof. The subsequent new Arm retains
        # its ordinary fresh Begin/console-proof gates.
        health_path=self.life.directory/'console-session-state.json'
        health_bytes=health_path.read_bytes();health=json.loads(health_bytes)
        if health.get('identity')!=state['identity'] or health.get('receipt',{}).get('request_token')!=str(state['sessionToken']):
            raise SmokeError('Original protected process/window/token record required')
        before=self._inspect()
        if signature(before['owned']['files'])!=state['ownedBefore']:raise SmokeError('Owned save inventory changed')
        generation=restore(self.life.log,health['logCursor'])
        if any(unsafe_transition(line) or parse_receipt(line) is not None or session_receipt(line) is not None
               for line in drain(self.life,generation)):
            raise SmokeError('Native transition prevents rejected Arm recovery')
        main=owned_main(self.life.observe()['windows'],self.life.session)
        if not main or self.life.target(main)!=state['identity']:raise SmokeError('Original Arm window changed')
        self._target(main)
        if (self.path.read_bytes()!=state_bytes or reservation.read_bytes()!=reservation_bytes or
            health_path.read_bytes()!=health_bytes or any(path.read_bytes()!=data for path,data,_,_ in evidence)):
            raise SmokeError('Recovery evidence changed during inspection')
        if set(self.life.directory.glob(f'isolated-persistence-{token}-*.json'))!={reservation}:
            raise SmokeError('Additional stage reservation prevents Arm recovery')
        require_no_later_input()
        archive=self.life.directory/f'isolated-persistence-{token}-rejected-arm-state.json'
        with archive.open('xb') as file:file.write(state_bytes);file.flush();os.fsync(file.fileno())
        recovered={**state,'phase':'arm_rejected_before_input','recovery':{
            'archivePath':str(archive),'archiveSHA256':hashlib.sha256(state_bytes).hexdigest(),
            'reservationSHA256':hashlib.sha256(reservation_bytes).hexdigest(),
            'responsePath':str(evidence[0][0]),'responseSHA256':hashlib.sha256(evidence[0][1]).hexdigest(),
            'failurePath':str(evidence[1][0]),'failureSHA256':hashlib.sha256(evidence[1][1]).hexdigest(),
            'requestId':response['id'],'saveRetried':False,'inputDispatched':False}}
        write_state(self.path,recovered);self.state=recovered
        self.life.record('isolated-persistence-arm-reconciled',recovered['recovery'])
        return recovered['recovery']

    def _operation_health(self):
        health=self._health()
        renewal=self.state.get('protectionRenewal')
        if renewal:
            if digest(health)!=renewal.get('healthSHA256'):
                raise SmokeError('Protected renewal proof changed outside this operation')
        elif (health['receipt'].get('operation')!='begin' or
              health['receipt'].get('request_token')!=str(self.state['sessionToken']) or
              (self.state.get('originalProtection') is not None and health!=self.state['originalProtection'])):
            raise SmokeError('Original protected Begin required; unrelated status cannot renew persistence')
        return health

    def renew_protection(self,proof,*,token,request_token,timeout=30):
        """Read-only Status within the uninterrupted owned Arm/Save interval.

        Does not run Begin, change the native session token, repeat a save, or
        extend an old receipt's timestamp. A failed submission burns this
        renewal and leaves the operation unknown.
        """
        from lifecycle import ready_evidence
        if (type(token) is not int or type(request_token) is not int or
            not 1<=token<=2147483647 or not 1<=request_token<=2147483647):
            raise ValueError('Positive operation and fresh renewal tokens required')
        self.life.deadline=time.monotonic()+positive_seconds(timeout)
        if (not self.life.exclusive or not self.life.session or self.life.session.get('state')!='fixture_loaded' or
            not self.life.not_after or utc_now()>=self.life.not_after):
            raise SmokeError('Loaded fixture and exclusive unexpired desktop lease required')
        state_bytes=self.path.read_bytes();state=json.loads(state_bytes);self.state=state
        if (state.get('schemaVersion')!=1 or state.get('sourceToken')!=SOURCE_TOKEN or
            state.get('manifestSHA256')!=profile.fingerprint(self.manifest) or state.get('operationId')!=self.manifest['operationId'] or
            state.get('token')!=token or not same_process(state.get('identity',{}),self.life.session) or
            state.get('phase') not in ('armed','save_completed')):
            raise SmokeError('Exact accepted Arm or completed Save required for protection renewal')
        next_stage='save' if state['phase']=='armed' else 'load'
        if (self.life.directory/f'isolated-persistence-{token}-{next_stage}.json').exists():
            raise SmokeError('Next persistence stage already reserved; renewal cannot permit replay')
        health_path=self.life.directory/'console-session-state.json'
        health_bytes=health_path.read_bytes();health=json.loads(health_bytes)
        original=state.get('originalProtection',health)
        begin=original.get('receipt',{})
        if (health.get('identity')!=state['identity'] or original.get('identity')!=state['identity'] or
            original.get('healthy') is not True or original.get('schemaVersion')!=1 or
            begin.get('operation')!='begin' or begin.get('request_token')!=str(state['sessionToken']) or
            begin.get('source_token')!='test-session-paused-v2' or
            not ready_evidence(['TRAVELER_TEST|'+'|'.join(k+'='+v for k,v in begin.items())]) or
            not begin.get('world_path') or not re.fullmatch(r'[0-9]+',begin.get('lock_handle',''))):
            raise SmokeError('Exact original Begin context and owned lock required')
        if state.get('protectionRenewal'):
            if digest(health)!=state['protectionRenewal'].get('healthSHA256'):
                raise SmokeError('Protected renewal proof changed outside this operation')
        elif health!=original:
            raise SmokeError('Unowned session proof cannot renew persistence')
        native=state.get('receipt',{})
        if (native.get('session')!=str(state['sessionToken']) or native.get('request')!=str(token) or
            native.get('operation')!=state['operationId'] or native.get('external_proof')!=state['authorizationSHA256'] or
            native.get('stage')!=state['phase'] or native.get('phase')!=('1' if state['phase']=='armed' else '4') or
            native.get('lock_owned')!='true' or native.get('pause_owned')!='true'):
            raise SmokeError('Accepted native persistence ownership required')
        before=self._inspect()
        if state['phase']=='armed':
            if signature(before['owned']['files'])!=state['ownedBefore']:raise SmokeError('Owned saves changed before renewal')
        elif created_save(state['ownedBeforeRows'],before['owned']['files'],state['createdNativeName'])!=state['createdSave']:
            raise SmokeError('Created save changed before renewal')
        generation=restore(self.life.log,state['logCursor'])
        def matched(lines,expected=None):
            found=[]
            for line in lines:
                if unsafe_transition(line) or "NoSave unlock 'TheTravelerVerificationSession'" in line:
                    raise SmokeError('Unsafe native transition during protection renewal')
                if parse_receipt(line) is not None:
                    raise SmokeError('Unexpected persistence transition during protection renewal')
                fields=session_receipt(line)
                if fields is None:continue
                if (expected is None or fields.get('source_token')!='test-session-paused-v2' or
                    fields.get('request_token')!=str(expected) or fields.get('operation')!='status' or
                    not ready_evidence([line]) or fields.get('world_path')!=begin['world_path'] or
                    fields.get('closing_schema')!='1' or fields.get('close_prepared')!='false' or
                    fields.get('game_paused')!='true' or fields.get('game_time_paused')!='true' or
                    not re.fullmatch(r'[0-9]+',fields.get('lock_handle',''))):
                    raise SmokeError('Foreign or unhealthy protected-session renewal')
                # Save completion legitimately replaces this operation's lock.
                # Subsequent renewals must keep that first observed replacement.
                expected_handle=(health['receipt']['lock_handle'] if state.get('protectionRenewal') else begin['lock_handle'])
                if (native['stage']=='armed' or state.get('protectionRenewal',{}).get('phase')=='save_completed') and fields['lock_handle']!=expected_handle:
                    raise SmokeError('Owned lock changed during protection renewal')
                found.append(fields)
            if len(found)>1:raise SmokeError('Duplicate protected-session renewal receipt')
            return found
        matched(drain(self.life,generation))
        main=self._proof(proof)
        if (self.life.target(main)!=state['identity'] or proof.get('windowRect')!=main.get('rect') or
            hashlib.sha256(Path(proof['evidencePath']).read_bytes()).hexdigest()!=proof.get('evidenceSHA256')):
            raise SmokeError('Fresh exact renewal console geometry/hash proof required')
        self._target(main)
        reservation=self.life.directory/f'console-request-{request_token}.json'
        command=validate_console_command(f'traveler_test_status({request_token})')
        # Both checks precede every input. The exclusive console token also
        # prevents collision with ordinary Begin/Status/close commands.
        if self.path.read_bytes()!=state_bytes or health_path.read_bytes()!=health_bytes:
            raise SmokeError('Protection evidence changed before renewal')
        with reservation.open('x') as file:
            json.dump({'operation':'status','sourceToken':'test-session-paused-v2','requestToken':request_token,
                       'persistenceToken':token,'command':command,'inputIds':[]},file);file.flush();os.fsync(file.fileno())
        previous_phase=state['phase'];state['phase']='unknown';write_state(self.path,state)
        pending_bytes=self.path.read_bytes();lines=[]
        try:
            response=self.life.mutate('typekeys',main,text=command);self._input_id(reservation,response)
            if response.get('inputDispatched') is not True:raise SmokeError('Renewal characters unconfirmed; Enter withheld')
            self._target(main);response=self.life.mutate('key',main,key='ENTER');self._input_id(reservation,response)
            if response.get('inputDispatched') is not True:raise SmokeError('Renewal Enter unconfirmed; no replay')
            reservation_bytes=reservation.read_bytes()
            while True:
                self.life.remaining();self._target(main);lines.extend(drain(self.life,generation))
                rows=matched(lines,request_token)
                if rows:
                    observed=utc_text(utc_now());after=self._inspect();self._target(main)
                    lines.extend(drain(self.life,generation));rows=matched(lines,request_token)
                    if signature(after['owned']['files'])!=signature(before['owned']['files']):
                        raise SmokeError('Owned saves changed during protection renewal')
                    if (self.path.read_bytes()!=pending_bytes or health_path.read_bytes()!=health_bytes or
                        reservation.read_bytes()!=reservation_bytes or
                        (self.life.directory/f'isolated-persistence-{token}-{next_stage}.json').exists()):
                        raise SmokeError('Persistence evidence changed during protection renewal')
                    renewed={'schemaVersion':1,'healthy':True,'identity':state['identity'],
                             'observedAtUtc':observed,'receipt':rows[0],'logCursor':cursor(self.life.log)}
                    state.update(phase=previous_phase,originalProtection=original,logCursor=renewed['logCursor'],
                        protectionRenewal={'requestToken':request_token,'phase':previous_phase,'healthSHA256':digest(renewed)})
                    # Crash between writes is fail-closed: the prior state's
                    # proof hash cannot authorize the newly written health.
                    write_state(health_path,renewed);write_state(self.path,state);self.state=state
                    result={'protectionRenewed':True,'phase':previous_phase,'sessionToken':state['sessionToken'],
                            'requestToken':request_token,'saveSubmitted':False,'diskDurabilityVerified':False}
                    self.life.record('isolated-persistence-protection-renewed',result);return result
                time.sleep(min(.05,self.life.remaining()))
        except Exception as error:
            self.life.record('isolated-persistence-renewal-failure',{'token':token,'requestToken':request_token,
                             'error':str(error),'phase':'unknown','saveRetried':False})
            raise

    def execute_persistence(self,stage,proof,*,token,session_token=None,slot=None,timeout=30):
        if stage not in ('arm','save','load','verify','status','abort'):raise ValueError('Closed persistence stage allowlist')
        if type(token) is not int or not 1<=token<=2147483647:raise ValueError('Positive 31-bit operation token required')
        self.life.deadline=time.monotonic()+positive_seconds(timeout)
        if not self.life.exclusive or not self.life.session or self.life.session.get('state')!='fixture_loaded' or not self.life.not_after or utc_now()>=self.life.not_after:
            raise SmokeError('Loaded fixture and exclusive unexpired desktop lease required')
        self.state=json.loads(self.path.read_text()) if self.path.exists() else None
        if self.state and (self.state.get('schemaVersion')!=1 or self.state.get('sourceToken')!=SOURCE_TOKEN or self.state.get('manifestSHA256')!=profile.fingerprint(self.manifest) or self.state.get('operationId')!=self.manifest['operationId']):
            raise SmokeError('Persisted persistence operation schema/manifest scope changed')
        if stage=='arm':
            if self.state and self.state.get('phase')!='arm_rejected_before_input':raise SmokeError('Persistence operation already reserved; new process/cycle required')
            if self.state and token==self.state['token']:raise SmokeError('Recovered Arm requires a new token')
            if self.state and not same_process(self.state['identity'],self.life.session):raise SmokeError('Recovered Arm process changed')
            if type(slot) is not int or slot!=-1:raise ValueError('Documented new-manual allocator sentinel -1 required')
            health=self._health()
            if health['receipt'].get('operation')!='begin' or session_token!=int(health['receipt']['request_token']):raise SmokeError('Exact current protected Begin token required')
        else:
            if not self.state or self.state['token']!=token or not same_process(self.state['identity'],self.life.session):raise SmokeError('Foreign persistence operation')
            if self.state.get('phase') in ('arm_rejected_before_input','arm_rejected'):raise SmokeError('Rejected Arm has no native operation')
            expected={'save':'armed','load':'save_completed','verify':'load_submitted'}
            if stage in expected and self.state['phase']!=expected[stage]:raise SmokeError('Persistence stage not accepted; no replay')
        before=self._inspect()
        if stage=='arm' and self.state and signature(before['owned']['files'])!=self.state['ownedBefore']:
            raise SmokeError('Owned save inventory changed after rejected Arm')
        if stage in ('save','load'):
            health=self._operation_health()
            if self.state and stage=='save' and signature(before['owned']['files'])!=self.state['ownedBefore']:raise SmokeError('Owned save membership changed before Save')
            if stage=='load':
                if created_save(self.state['ownedBeforeRows'],before['owned']['files'],self.state['createdNativeName'])!=self.state['createdSave']:
                    raise SmokeError('Created save bytes/metadata changed before Load')
        # Drain the persisted proof interval BEFORE a fresh command. Discarding
        # it via checkpoint would hide late ownership/death/save callbacks.
        health_cursor=(health['logCursor'] if stage=='arm' else self.state.get('logCursor'))
        if not health_cursor:raise SmokeError('Persisted fresh native log cursor required')
        generation=restore(self.life.log,health_cursor)
        intervening=drain(self.life,generation)
        allow_prior_loading=stage in ('verify','status','abort') and self.state and self.state.get('phase')=='load_submitted'
        if any(unsafe_transition(line) and (not allow_prior_loading or 'ProcessUnconscious' in line or "NoSave lock 'player_death'" in line) for line in intervening):raise SmokeError('Unsafe native transition before command')
        for line in intervening:
            if session_receipt(line) is not None:raise SmokeError('Protected session changed before persistence command')
            fields=parse_receipt(line)
            if fields and (not self.state or fields.get('request')!=str(token) or fields.get('operation')!=self.manifest['operationId'] or fields.get('source_token')!=SOURCE_TOKEN):
                raise SmokeError('Foreign persistence transition before command')
        main=self._proof(proof)
        if stage in ('arm','save','load') and health['identity'].get('hwnd')!=main.get('hwnd'):
            raise SmokeError('Protected health belongs to a different main window')
        if self.state and self.state['identity'].get('hwnd')!=main.get('hwnd'):
            raise SmokeError('Persistence operation main window changed')
        if proof.get('windowRect')!=main.get('rect') or hashlib.sha256(Path(proof['evidencePath']).read_bytes()).hexdigest()!=proof.get('evidenceSHA256'):
            raise SmokeError('Fresh console geometry/hash proof required')
        self._target(main)
        operation=self.manifest['operationId'];authorization=digest(before)
        if stage=='arm':command=f'traveler_isolated_persistence_arm({session_token},{token},"{operation}","{authorization}",{slot})'
        elif stage=='load':command=f'traveler_isolated_persistence_load({token},"{self.state["createdNativeName"]}")'
        else:command=f'traveler_isolated_persistence_{stage}({token})'
        validate_console_command(command)
        if stage=='arm':
            self.state={'schemaVersion':1,'sourceToken':SOURCE_TOKEN,'token':token,'sessionToken':session_token,'slot':slot,'operationId':operation,
                'manifestSHA256':profile.fingerprint(self.manifest),
                'identity':self.life.target(main),'personalBefore':signature(before['personal']['files']),
                'ownedBefore':signature(before['owned']['files']),'ownedBeforeRows':before['owned']['files'],'authorizationSHA256':authorization,'phase':'unknown',
                'originalProtection':health}
        reservation=self.life.directory/f'isolated-persistence-{token}-{stage}.json'
        if reservation.exists():raise SmokeError('Stage already reserved; uncertainty requires status/reconciliation, never replay')
        with reservation.open('x') as file:
            json.dump({'stage':stage,'token':token,'command':command,'identity':self.state['identity'],'authorizationSHA256':authorization,'inputIds':[]},file,indent=2)
            file.flush();os.fsync(file.fileno())
        previous_phase=self.state['phase']
        self.state['phase']='unknown';write_state(self.path,self.state)
        # Existing history is never a completion receipt for this reserved call.
        # FreshLog.checkpoint returns None; generation is its explicit property.
        generation=getattr(self.life.log,'generation',0);lines=[]
        try:
            response=self.life.mutate('typekeys',main,text=command);self._input_id(reservation,response)
            if response.get('inputDispatched') is not True:raise SmokeError('Characters unconfirmed; Enter withheld')
            self._target(main);response=self.life.mutate('key',main,key='ENTER');self._input_id(reservation,response)
            if response.get('inputDispatched') is not True:raise SmokeError('Enter unconfirmed; no command replay')
            target_stage={'arm':'armed','save':'save_completed','load':'load_submitted','verify':'restoration_matched','status':'status','abort':'uncertain'}[stage]
            allow_loading=stage=='load' or bool(allow_prior_loading)
            while True:
                self.life.remaining();self._target(main)
                lines.extend(drain(self.life,generation))
                matches=_persistence_matches(lines,stage,token,operation,self.state['authorizationSHA256'],allow_loading=allow_loading)
                if matches:
                    after=self._inspect()
                    # Observation can take time. Drain the complete bounded
                    # available interval again before committing an accepted
                    # receipt/cursor; late death/foreign/duplicate overrides it.
                    self._target(main);lines.extend(drain(self.life,generation))
                    matches=_persistence_matches(lines,stage,token,operation,self.state['authorizationSHA256'],allow_loading=allow_loading)
                    fields=matches[0]
                    if signature(after['personal']['files'])!=self.state['personalBefore']:raise SmokeError('Personal save changed during command')
                    arm_rejected=stage=='arm' and fields.get('stage')=='arm_rejected'
                    if arm_rejected:
                        if fields.get('session')!=str(self.state['sessionToken']):raise SmokeError('Rejected Arm protected session differs')
                        if signature(after['owned']['files'])!=self.state['ownedBefore']:raise SmokeError('Owned save inventory changed during rejected Arm')
                        target_stage='arm_rejected'
                    if stage=='save':
                        self.state['createdNativeName']=fields['created_filename']
                        self.state['createdNativeSlot']=int(fields['slot'])
                        self.state['createdSave']=created_save(self.state['ownedBeforeRows'],after['owned']['files'],fields['created_filename'])
                    next_phase=previous_phase if stage=='status' else target_stage
                    self.state.update(phase=next_phase,receipt=fields,logCursor=cursor(self.life.log));write_state(self.path,self.state)
                    result={'state':'native_arm_rejected' if arm_rejected else 'native_stage_observed','stage':target_stage,'receipt':fields,'personalIntegrityVerified':True,
                        'restoredCheckpointMatched':stage=='verify','diskDurabilityVerified':stage=='verify' and 'createdSave' in self.state,
                        'visualReviewed':False,'protectedLoadContinuityVerified':False}
                    if arm_rejected:result['noSaveSubmitted']=True
                    self.life.record('isolated-persistence-result',result);return result
                time.sleep(min(.05,self.life.remaining()))
        except Exception as error:
            self.life.record('isolated-persistence-failure',{'stage':stage,'token':token,'error':str(error),'phase':'unknown','saveRetried':False,'diskDurabilityVerified':False})
            raise



def _native_read_functions():
    """Copy only existing pure/read-only PS guards, never the worker loop."""
    path=Path(__file__).with_name('worker.ps1')
    if any(at.is_symlink() for at in (path,*path.parents)):raise SmokeError('Regular pinned native worker required')
    with path.open('rb')as stream:raw=stream.read(103808+1)
    if len(raw)!=103808 or hashlib.sha256(raw).hexdigest()!='149fc482497b577424824c5ab05d192a70886c35d63b0d942fbc211f321a9f8f':raise SmokeError('Pinned native read-only worker changed')
    source=raw.decode('utf-8')
    names=('InputInteger','IsolatedNoReparse','IsolatedHash','RelaunchRelative','RelaunchJSON',
           'RelaunchTree','RelaunchSameFiles','RelaunchOverlays','RelaunchConfig','RelaunchCritical','RelaunchProbe')
    pieces=[]
    for name in names:
        matched=re.search(r'^function '+name+r'\([^\n]*\)\{\n.*?(?=^function |\Z)',source,re.M|re.S)
        if not matched:raise SmokeError('Existing native read-only guard missing: '+name)
        pieces.append(matched[0])
    return '\n'.join(pieces)


def cold_profile_script(life,manifest,spec,owner):
    """Bounded native read-only inspection at gameplay; no Welcome/UIA/focus API.

    Exact source functions are shared with the shipped worker's cold inspectors.
    The pinned native spec is read at its fixed path, not embedded in a command.
    """
    import isolated_relaunch as cold
    from client import validate_id
    operation=validate_id(manifest['operationId']);attempt=validate_id(spec['attemptId'])
    path=cold.bootstrap.OPERATIONS+'/'+operation+'/relaunch/'+attempt+'/spec.json'
    end=min(profile.utc(life.not_after),utc_now()+timedelta(seconds=life.remaining()))
    process={k:owner[k] for k in ('pid','startedUtc','executable','executableSHA256')}
    encoded=base64.b64encode(json.dumps(process,separators=(',',':')).encode()).decode()
    return """$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$cutoff=[DateTimeOffset]::Parse('%s')
function AssertDeadline{if([DateTimeOffset]::UtcNow -ge $cutoff){throw 'Cold persistence inspection deadline expired'}}
%s
$spec=RelaunchJSON '%s' '%s'
$owner=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('%s'))|ConvertFrom-Json
function AssertColdProcess{
 AssertDeadline
 $rows=@(Get-Process -Name editor -ErrorAction SilentlyContinue)
 if($rows.Count -ne 1 -or $rows[0].Id -ne $owner.pid -or $rows[0].StartTime.ToUniversalTime().ToString('o') -cne $owner.startedUtc -or $rows[0].MainModule.FileName.Replace('\\','/') -ine $owner.executable){throw 'Sole exact copied process required'}
 $rows[0].Refresh();if($rows[0].HasExited){throw 'Copied process exited'}
 AssertDeadline
}
AssertColdProcess
RelaunchCritical $spec;RelaunchConfig $spec;RelaunchProbe $spec
IsolatedNoReparse $spec.saveRoot
$tree=RelaunchTree $spec.profileRoot
AssertColdProcess
@{operationId=$spec.operationId;attemptId=$spec.attemptId;relaunchSpecSHA256='%s';profileRoot=$spec.profileRoot;files=@($tree.files);directories=@($tree.directories);process=$owner;complete=$true;ancestorsVerified=$true;criticalRuntimeVerified=$true;configInventoryVerified=$true;projectProbeVerified=$true;observedAtUtc=[DateTime]::UtcNow.ToString('o');freshNativeSettingsReadVerified=$false;wholeRuntimeUnchangedVerified=$false;saveTrialAuthorized=$false}|ConvertTo-Json -Depth 8 -Compress
"""%(utc_text(end),_native_read_functions(),path,profile.sha(cold.raw_bytes(spec)),encoded,profile.sha(cold.raw_bytes(spec)))


def validate_cold_profile(manifest,spec,value,process,now,*,client_observation=None):
    import isolated_relaunch as cold
    try:
        fresh=cold.validate_profile_freshness(value,observation=client_observation,attempt_id=spec['attemptId'],now=profile.utc(now),action='coldProfile',maximum_seconds=30) if isinstance(value,dict) else False
    except (ValueError,TypeError):
        fresh=False
    if (not isinstance(value,dict) or value.get('operationId')!=manifest['operationId'] or value.get('attemptId')!=spec['attemptId'] or
        value.get('relaunchSpecSHA256')!=profile.sha(cold.raw_bytes(spec)) or value.get('profileRoot')!=manifest['profileRoot'] or
        value.get('process')!=process or not all(value.get(k) is False for k in
            ('freshNativeSettingsReadVerified','wholeRuntimeUnchangedVerified','saveTrialAuthorized')) or not all(value.get(k) is True for k in
            ('complete','ancestorsVerified','criticalRuntimeVerified','configInventoryVerified','projectProbeVerified')) or
        not fresh):
        raise SmokeError('Fresh exact cold process/profile/config observation required')
    files=cold.file_rows(value.get('files'));cold.directories(value.get('directories'),files)
    from pathlib import PureWindowsPath
    fixture='gamesaves/'+PureWindowsPath(manifest['fixturePath']).name
    matches=[r for r in files if r['path'].casefold()==fixture.casefold()]
    if len(matches)!=1 or matches[0]['sha256']!=manifest['fixtureSHA256'] or matches[0]['bytes']!=manifest['fixtureBytes']:
        raise SmokeError('Fresh owned baseline fixture bytes changed')


class ColdIsolatedPersistenceDriver(IsolatedPersistenceDriver):
    """Explicit save trial on an existing exact schema2 cold attachment only.

    Historical settings evidence is retained at its original timestamp. Fresh
    current title/config/ancestry observations are required at every stage;
    successful native settings reads remain unverified. No launch/load adoption.
    """
    def __init__(self,lifecycle,manifest,bootstrap,copy_receipt,*,relaunch_spec,owner,profile_observation,
                 authorize_isolated_save_trial=False,desktop_renewal=None,observer=None):
        if authorize_isolated_save_trial is not True:raise ValueError('Explicit isolated save trial authorization required')
        NativeMapDriver.__init__(self,lifecycle)
        self.manifest=profile.validated_manifest(manifest);profile.verify_copy(self.manifest,copy_receipt)
        # Own all historical protocol inputs so callers cannot change a live
        # broker's identity/authority by mutating their original dictionaries.
        self.bootstrap=json.loads(json.dumps(bootstrap));self.cold_spec=json.loads(json.dumps(relaunch_spec))
        self.cold_owner=json.loads(json.dumps(owner));self.cold_profile=json.loads(json.dumps(profile_observation))
        self.desktop_renewal=json.loads(json.dumps(desktop_renewal)) if desktop_renewal is not None else None
        self._cold_authority()
        self.observer=observer if observer is not None else self._observe_cold
        self.path=lifecycle.directory/'isolated-persistence-state.json'
        self.state=json.loads(self.path.read_text()) if self.path.exists() else None
        if self.state and (self.state.get('schemaVersion')!=1 or self.state.get('sourceToken')!=SOURCE_TOKEN or
            self.state.get('manifestSHA256')!=profile.fingerprint(self.manifest) or self.state.get('operationId')!=self.manifest['operationId'] or
            not same_process(self.state.get('identity',{}),lifecycle.session)):
            raise SmokeError('Persisted cold persistence operation scope changed')

    def _cold_authority(self):
        import isolated_relaunch as cold
        directory,stored,binding=cold._relaunch_attachment(self.life.directory,self.manifest,self.cold_spec,self.cold_owner,self.bootstrap,self.cold_profile)
        authority=profile.utc(self.cold_spec['notAfterUtc'])
        if self.desktop_renewal is not None:
            from isolated_lease import validate_renewal
            authority=validate_renewal(directory,self.manifest,self.cold_spec,self.cold_owner,binding,stored,self.desktop_renewal)
        end=min(authority,profile.utc(stored.get('notAfterUtc')))
        if (not self.life.exclusive or self.life.not_after is None or profile.utc(self.life.not_after)>end or utc_now()>=profile.utc(self.life.not_after) or
            digest(stored)!=digest(self.life.session) or stored.get('state')!='fixture_loaded'):
            raise SmokeError('Exact loaded cold session and current unexpired lease required')
        return binding

    def _observe_cold(self,life,manifest):
        value=inspect_isolation(life,manifest)
        import isolated_relaunch as cold
        started=time.monotonic()
        value['coldProfile']=read_json(life,cold_profile_script(life,manifest,self.cold_spec,self.cold_owner))
        received=time.monotonic()
        self._cold_profile_receipt=cold.observe_profile_inventory(value['coldProfile'],
            attempt_id=self.cold_spec['attemptId'],received_at=utc_now(),request_started=started,
            received_monotonic=received,action='coldProfile',maximum_seconds=30)
        value['coldProfileClientReceipt']=self._cold_profile_receipt.receipt()
        value['observedAtUtc']=utc_text(utc_now())
        return value

    def _target(self,main):
        self._cold_authority()
        NativeMapDriver._target(self,main)
        self._cold_authority()

    def _inspect(self):
        self._cold_authority()
        self._cold_profile_receipt=None
        observation=self.observer(self.life,self.manifest)
        validate_isolation(self.manifest,self.bootstrap,observation,self.life.session,utc_now(),cold_scope=self.cold_spec,cold_client_observation=self._cold_profile_receipt)
        self._cold_authority()
        if self.state and signature(observation['personal']['files'])!=self.state['personalBefore']:
            raise SmokeError('Personal save membership/content changed; all persistence actions stopped')
        self.life.record('isolated-persistence-observation',observation)
        return observation

def parser():
    """One existing schema1 attachment only; no launch, deploy or arbitrary exec."""
    import argparse
    result=argparse.ArgumentParser(description=__doc__)
    result.add_argument('stage',choices=('arm','save','load','verify','status','abort'))
    for name in ('manifest','owner','bootstrap-proof','fixture-spec','fixture-receipt','copy-receipt','console-proof','evidence-dir'):
        result.add_argument('--'+name,type=Path,required=True)
    result.add_argument('--token',type=int,required=True)
    result.add_argument('--session-token',type=int)
    result.add_argument('--slot',type=int,help='Arm only: explicit stock new-manual sentinel -1')
    result.add_argument('--authorize-isolated-save-trial',action='store_true')
    result.add_argument('--exclusive-desktop',action='store_true')
    result.add_argument('--not-after',required=True,help='Explicit UTC lease cutoff; cannot extend manifest cutoff')
    result.add_argument('--timeout',type=lambda value:positive_seconds(float(value)),default=60)
    result.add_argument('--host',default='windows-pc')
    result.add_argument('--username',default='user')
    return result


def main(argv=None):
    arguments=parser();args=arguments.parse_args(argv)
    # Validate the explicit operator scope before connecting to Windows. This
    # flag is authorization, not observed filesystem isolation or save success.
    if not args.authorize_isolated_save_trial or not args.exclusive_desktop:
        arguments.error('Explicit --authorize-isolated-save-trial and --exclusive-desktop required')
    if not 1<=args.token<=2147483647:arguments.error('Positive31bit operation token required')
    if args.stage=='arm':
        if args.slot!=-1 or args.session_token is None or not 1<=args.session_token<=2147483647:
            arguments.error('Arm requires --slot -1 and exact positive --session-token')
    elif args.slot is not None or args.session_token is not None:
        arguments.error('--slot and --session-token are Arm only; retained operation owns later stages')
    import isolated_bootstrap as bootstrap
    import isolated_lifecycle
    from client import DesktopRunner
    loaded={name:bootstrap.bounded_json(getattr(args,name))[0] for name in
        ('manifest','owner','bootstrap_proof','fixture_spec','fixture_receipt','copy_receipt','console_proof')}
    cutoff=min(profile.utc(args.not_after),profile.utc(loaded['manifest']['notAfterUtc']))
    if utc_now()>=cutoff:arguments.error('Explicit authorization expired; no input')
    with DesktopRunner(args.host,username=args.username) as runner:
        life=isolated_lifecycle.load_attached(runner,args.evidence_dir,loaded['manifest'],loaded['owner'],loaded['bootstrap_proof'],
            loaded['fixture_spec'],loaded['fixture_receipt'],exclusive=True,not_after=cutoff)
        attachment=bootstrap.bounded_json(args.evidence_dir/'isolated-attachment.json')[0]
        driver=IsolatedPersistenceDriver(life,loaded['manifest'],loaded['bootstrap_proof'],loaded['copy_receipt'],attachment=attachment)
        life.record('isolated-save-trial-authorization',{'schemaVersion':1,'stage':args.stage,'token':args.token,
            'manifestSHA256':profile.fingerprint(loaded['manifest']),'bootstrapProofSHA256':digest(loaded['bootstrap_proof']),
            'owner':loaded['owner'],'authorizedAtUtc':utc_text(utc_now()),'notAfterUtc':utc_text(cutoff),
            'explicitSaveTrialAuthorized':True,'filesystemIsolationClaimed':False,'saveDurabilityClaimed':False})
        result=driver.execute_persistence(args.stage,loaded['console_proof'],token=args.token,
            session_token=args.session_token,slot=args.slot,timeout=args.timeout)
    print(json.dumps(result,ensure_ascii=False))
    return result


if __name__=='__main__':main()

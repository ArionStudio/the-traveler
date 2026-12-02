"""Explicit cold load of an observed created save; never repairs native memo.

This module writes only new local evidence/binding files. Its loader uses the
existing guarded native file dialog once; no Save or in-process native Load.
"""
import hashlib
import json
from pathlib import Path,PureWindowsPath
import re
import importlib.util
import isolated_persistence as p
import isolated_relaunch as cold
import isolated_bootstrap as bootstrap
import lifecycle
from smoke import receipt as session_receipt,unsafe_transition

SOURCE='isolated-observed-created-save-v1'
CONTEXT='created-save-load-context.json'

def _sha(raw):return hashlib.sha256(raw).hexdigest()
def _read(path):
    value,expected=bootstrap.bounded_json(path)
    raw=Path(path).read_bytes()
    if _sha(raw)!=expected:raise ValueError('Evidence changed during bounded read')
    return value,raw

def _created(before,after,name):
    # Exact existing delta rule, with REDkit's bounded same-stem metadata sibling.
    before=p.save_snapshot.validate_files({'files':before});after=p.save_snapshot.validate_files({'files':after})
    old={r['name']:r for r in before};new={r['name']:r for r in after}
    if not p.SAFE_NAME.fullmatch(name) or name in ('.','..'):raise ValueError('Bounded native save name required')
    stem=name[:-4] if name.endswith('.sav') else name
    metadata=new.get(stem+'.json')
    if metadata is not None and stem+'.json' not in old:
        if not 0<metadata['bytes']<=65536:raise ValueError('Bounded exact metadata companion required')
        filtered=[r for r in after if r['name']!=stem+'.json']
    else:filtered=after
    return p.created_save(before,filtered,name)

def observed_receipts(raw,state):
    saved=state.get('logCursor',{})
    offset=saved.get('offset')
    if (saved.get('generation')!=0 or type(offset)is not int or not 0<offset<=len(raw) or saved.get('partial')!='' or
        saved.get('head_length')!=128 or saved.get('head')!=_sha(raw[:128]) or raw[offset-1:offset]!=b'\n'):
        raise ValueError('Exact complete pre-Save cursor in retained native bytes required')
    receipts=[];starts=[];completions=[];names=[]
    for number,line in enumerate(raw[offset:].decode('utf-8').splitlines()):
        if unsafe_transition(line) or session_receipt(line) is not None:raise ValueError('Protected native interval changed during observed Save')
        fields=p.parse_receipt(line)
        if fields:
            if any(fields.get(k)!=v for k,v in {'schema':'1','source_token':p.SOURCE_TOKEN,'request':str(state['token']),
                'operation':state['operationId'],'external_proof':state['authorizationSHA256'],'session':str(state['sessionToken']),
                'native_filesystem_verified':'false'}.items()):raise ValueError('Foreign observed persistence authority')
            receipts.append((number,fields))
        if '[Script_Savegame] OnSaveStarted ' in line:starts.append((number,line.rsplit('OnSaveStarted ',1)[1]))
        if '[Script_Savegame] OnSaveCompleted ' in line:completions.append((number,line.rsplit('OnSaveCompleted ',1)[1]))
        if '[Session] Saving session dump to ' in line:
            match=re.search(r"\[Session\] Saving session dump to '([A-Za-z0-9_.-]{1,128})'$",line)
            if not match:raise ValueError('Ambiguous native session dump filename')
            names.append((number,match[1]))
    if len(starts)!=1 or starts[0][1]!='SGT_Manual' or len(completions)!=1 or completions[0][1]!='SGT_Manual true' or len(names)!=1:
        raise ValueError('Unique one-shot native manual success and filename required')
    shape=[(v.get('stage'),v.get('phase'),v.get('reason'))for _,v in receipts]
    legacy=[('save_submitted','2',''),('save_started','3',''),('uncertain','9','created_save_delta')]
    refreshed=[('save_submitted','2',''),('save_started','3',''),('save_native_completed_waiting_list','7',''),('uncertain','9','created_save_delta')]
    if shape==legacy:
        ordered=receipts[0][0]<receipts[1][0]<starts[0][0]<names[0][0]<receipts[2][0]<completions[0][0]
    elif shape==refreshed:
        ordered=receipts[0][0]<receipts[1][0]<starts[0][0]<names[0][0]<receipts[2][0]<completions[0][0]<receipts[3][0]
        if receipts[2][1].get('lock_owned')!='true' or receipts[2][1].get('pause_owned')!='true':
            raise ValueError('Owned pause/lock required while awaiting catalogue')
    else:raise ValueError('Exact retained catalogue-delta failure sequence required')
    if not ordered:raise ValueError('Native save callback and filename order changed')
    terminal=receipts[-1][1]
    if terminal.get('lock_owned')!='true' or terminal.get('pause_owned')!='true':
        raise ValueError('Owned pause/lock must remain held after observed Save')
    return names[0][1],terminal

def prepare_observed(state_path,reservation_path,native_log_path,inspection_path,files_directory,output):
    state,state_raw=_read(state_path);reservation,reservation_raw=_read(reservation_path);observed,observed_raw=_read(inspection_path)
    if state.get('sourceToken')!=p.SOURCE_TOKEN or state.get('schemaVersion')!=1 or state.get('phase')!='unknown':
        raise ValueError('Retained unknown broker state required; native phase4 cannot be fabricated')
    expected=f'traveler_isolated_persistence_save({state["token"]})'
    if (reservation.get('stage')!='save' or reservation.get('token')!=state['token'] or reservation.get('command')!=expected or
        reservation.get('identity')!=state['identity'] or len(reservation.get('inputIds',[]))!=2 or len(set(reservation['inputIds']))!=2):
        raise ValueError('Exact once-submitted Save reservation required')
    for index,kind in enumerate(('typekeys','key')):
        events=[]
        for path in Path(state_path).parent.glob('*-'+kind+'.json'):
            value,_=_read(path)
            if value.get('id')==reservation['inputIds'][index] and value.get('inputDispatched')is True:events.append(value)
        if len(events)!=1:raise ValueError('Exact dispatched Save event required')
    raw=Path(native_log_path).read_bytes()
    if not 1<=len(raw)<=p.MAX_LOG:raise ValueError('Bounded complete native snapshot required')
    name,native=observed_receipts(raw,state)
    p.validate_log_snapshot(observed['nativeLog'],observed['nativeLogSnapshot'],observed['nativeLogPath'])
    current=observed['nativeLog'].encode('utf-8')
    if observed['nativeLogSnapshot']['capturedBytes']==len(current)+3:current=b'\xef\xbb\xbf'+current
    if not current.startswith(raw):raise ValueError('Retained native log must be exact inspected prefix')
    observed_receipts(current,state)
    if not lifecycle.same_process(observed['process'],state['identity']):raise ValueError('Save observation process changed')
    if p.signature(observed['personal']['files'])!=state['personalBefore']:raise ValueError('Personal save integrity changed')
    saved=_created(state['ownedBeforeRows'],observed['owned']['files'],name)
    created=[r for r in observed['owned']['files'] if r['name']not in {b['name']for b in state['ownedBeforeRows']}]
    root=Path(files_directory)
    for row in created:
        path=root/row['name']
        if path.is_symlink() or not path.is_file() or path.stat().st_size!=row['bytes'] or _sha(path.read_bytes())!=row['sha256']:
            raise ValueError('Exact archived created file bytes required')
    value={'schemaVersion':1,'sourceToken':SOURCE,'kind':'observed_created_save','operationId':state['operationId'],
        'manifestSHA256':state['manifestSHA256'],'previousIdentity':state['identity'],'token':state['token'],'sessionToken':state['sessionToken'],
        'saveRoot':observed['owned']['source'],'createdNativeName':name,'createdSave':saved,'ownedFiles':observed['owned']['files'],
        'baselineFiles':state['ownedBeforeRows'],'personalFiles':observed['personal']['files'],'nativeReceipt':native,
        'evidence':{'stateSHA256':_sha(state_raw),'reservationSHA256':_sha(reservation_raw),'nativeLogSHA256':_sha(raw),
                    'inspectionSHA256':_sha(observed_raw),'inputIds':reservation['inputIds']},
        'nativeAcceptedPhase4':False,'nativeMemoPhase':9,'brokerPhase':'unknown','inProcessLoadAuthorized':False,
        'checkpointRestorationVerified':False,'diskDurabilityVerified':False}
    if any(Path(path).read_bytes()!=data for path,data in ((state_path,state_raw),(reservation_path,reservation_raw),(native_log_path,raw),(inspection_path,observed_raw))):
        raise ValueError('Observed save evidence changed before descriptor publication')
    bootstrap.atomic_new(Path(output),value)
    return value

def validate_selection(value,m,spec,current):
    if (value.get('schemaVersion')!=1 or value.get('sourceToken')!=SOURCE or value.get('kind')!='observed_created_save' or
        value.get('operationId')!=m['operationId'] or value.get('manifestSHA256')!=p.profile.fingerprint(m) or
        value.get('saveRoot')!=m['saveRoot'] or not lifecycle.same_process(value.get('previousIdentity',{}),spec.get('previousProcess',{})) or
        value.get('nativeAcceptedPhase4')is not False or value.get('nativeMemoPhase')!=9 or value.get('brokerPhase')!='unknown' or
        any(value.get(k)is not False for k in ('inProcessLoadAuthorized','checkpointRestorationVerified','diskDurabilityVerified'))):
        raise ValueError('Exact observed-created-save provenance and prior closed process required')
    native=value.get('nativeReceipt',{})
    if any(native.get(k)!=v for k,v in {'schema':'1','source_token':p.SOURCE_TOKEN,'request':str(value.get('token')),'operation':m['operationId'],'session':str(value.get('sessionToken')),'stage':'uncertain','phase':'9','reason':'created_save_delta','lock_owned':'true','pause_owned':'true','native_filesystem_verified':'false'}.items()):
        raise ValueError('Exact retained native uncertainty required')
    for key in ('stateSHA256','reservationSHA256','nativeLogSHA256','inspectionSHA256'):p.profile.require_hash(value['evidence'].get(key))
    if (spec.get('closedSession',{}).get('state')!='closed' or spec.get('normalClose',{}).get('cleanCloseVerified')is not True or spec.get('normalClose',{}).get('forcedTermination')is not False):
        raise ValueError('Existing exact normally closed prior session required')
    saved=_created(value['baselineFiles'],value['ownedFiles'],value['createdNativeName'])
    if saved!=value['createdSave']:raise ValueError('Created file identity changed')
    expected={r['name']:(r['bytes'],r['sha256'])for r in value['ownedFiles']}
    for rows in (spec['profileFiles'],current['files']):
        actual={r['path'][len('gamesaves/'): ]:(r['bytes'],r['sha256'])for r in cold.file_rows(rows)if r['path'].startswith('gamesaves/')}
        if actual!=expected:raise ValueError('Exact post-Save owned inventory must survive cold restart')
    return m['saveRoot']+'/'+saved['name']

def bind_created_save(base,m,spec,owner,proof,current,selection):
    # Existing schema2 attachment remains intact and fully validated.
    cold._relaunch_attachment(base.directory,m,spec,owner,proof,current)
    if base.session.get('state')!='launched':raise ValueError('New exact cold Welcome attachment required')
    validate_selection(selection,m,spec,current)
    context=dict(schemaVersion=1,manifest=m,spec=spec,owner=owner,proof=proof,profile=current,selection=selection)
    bootstrap.atomic_new(base.directory/CONTEXT,context)
    base.session['createdSaveLoadSHA256']=p.digest(context);base.persist()
    return adopt_bound(base)

def adopt_bound(base):
    _context(base)
    from created_save_loader import CreatedSaveLifecycle
    result=CreatedSaveLifecycle.__new__(CreatedSaveLifecycle);result.__dict__=base.__dict__.copy()
    return result

def _context(life):
    context,raw=_read(life.directory/CONTEXT)
    if context.get('schemaVersion')!=1 or life.session.get('createdSaveLoadSHA256')!=p.digest(context):
        raise ValueError('Exact durable created-save load binding required')
    _,stored,_=cold._relaunch_attachment(life.directory,context['manifest'],context['spec'],context['owner'],context['proof'],context['profile'])
    if p.digest(stored)!=p.digest(life.session):raise ValueError('Cold session changed during created-save binding read')
    return context,raw

def load_target(life,*,refresh=False):
    context,raw=_context(life);m=context['manifest'];spec=context['spec'];owner=context['owner'];selection=context['selection']
    target=validate_selection(selection,m,spec,context['profile'])
    if refresh:
        if not life.exclusive or life.not_after is None or p.utc_now()>=life.not_after:raise ValueError('Current exclusive load lease required')
        observation=p.read_json(life,p.cold_profile_script(life,m,spec,owner))
        process={k:owner[k]for k in ('pid','startedUtc','executable','executableSHA256')}
        p.validate_cold_profile(m,spec,observation,process,p.utc_now());validate_selection(selection,m,spec,observation)
        personal=p.inspect_saves(life,p.save_snapshot.SOURCE)
        if p.signature(personal['files'])!=p.signature(selection['personalFiles']):raise ValueError('Personal saves changed before cold load')
        p.validate_cold_profile(m,spec,observation,process,p.utc_now())
        if (life.directory/CONTEXT).read_bytes()!=raw:raise ValueError('Created-save binding changed during native inspection')
        # Revalidate attachment/session after all native read boundaries.
        _context(life)
        life.record('created-save-before-load',{'selectionSHA256':p.digest(selection),'path':target,'sha256':selection['createdSave']['sha256'],
                    'nativeLoadVerified':False,'checkpointRestorationVerified':False,'diskDurabilityVerified':False})
    return target,PureWindowsPath(target).name

def mentions_save(line,name):
    return '[GameSave]' in line and re.search(r'(?<![A-Za-z0-9_.-])'+re.escape(name)+r'(?![A-Za-z0-9_.-])',line,re.I)is not None

def load_evidence(lines,name):
    saved=started=False
    for line in lines:
        if mentions_save(line,name):saved=True
        elif saved and '[Engine] Game started'in line:started=True
        elif started and "NoSave unlock 'LoadingScreen'. Lock count: 0"in line:return True
    return False

class LoadProgress:
    def __init__(self,name):self.name=name;self.stage=0;self.fixture=self.started=False
    def update(self,lines):
        previous=self.stage
        for line in lines:
            if "NoSave lock 'LoadingScreen'"in line and self.stage<1:self.stage=1
            if mentions_save(line,self.name):self.fixture=True;self.stage=max(self.stage,2)
            if self.fixture and '[Engine] Game started'in line:self.started=True;self.stage=max(self.stage,3)
            if self.started and 'StartGame_WaitForPlayer'in line:self.stage=max(self.stage,4)
            if self.started and "NoSave unlock 'LoadingScreen'. Lock count: 0"in line:self.stage=5
        return self.stage>previous


_original_validate_selection=validate_selection
from created_save_chain import validate_selection

from created_save_operation import context as _context,load_target

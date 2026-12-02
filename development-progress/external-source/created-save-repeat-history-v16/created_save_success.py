"""Cold-load selection from an accepted one-shot Save. Local evidence only."""
import json
from pathlib import Path
import created_save_load as load
import created_save_chain as chain
from smoke import unsafe_transition,receipt as session_receipt
SOURCE='isolated-accepted-created-save-v1'
KIND='accepted_created_save'
KEYS={'beforeSave','state','reservation','saveResult','inspection','nativeLog','typed','entered'}

def _json(pin):return chain._read_pin(pin)[0]
def _raw(pin,maximum):
    if set(pin)!={'path','bytes','sha256'} or type(pin['bytes'])is not int or not 0<pin['bytes']<=maximum:raise ValueError('Bounded exact evidence pin required')
    raw=chain._raw(pin['path'],maximum)
    if len(raw)!=pin['bytes'] or load._sha(raw)!=pin['sha256']:raise ValueError('Successful Save evidence changed')
    return raw

def _receipt(fields,state,stage,phase,lock='true'):
    expected={'schema':'1','source_token':load.p.SOURCE_TOKEN,'request':str(state['token']),'operation':state['operationId'],
              'external_proof':state['authorizationSHA256'],'session':str(state['sessionToken']),'stage':stage,'phase':str(phase),'reason':'',
              'lock_owned':lock,'pause_owned':'true','native_filesystem_verified':'false'}
    if not isinstance(fields,dict) or any(fields.get(k)!=v for k,v in expected.items()):raise ValueError('Exact accepted native persistence receipt required')

def _derive(pins,archive):
    if set(pins)!=KEYS:raise ValueError('Exact successful Save evidence set required')
    before=_json(pins['beforeSave']);state=_json(pins['state']);reservation=_json(pins['reservation']);result=_json(pins['saveResult']);inspection=_json(pins['inspection'])
    raw=_raw(pins['nativeLog'],load.p.MAX_LOG)
    for value in (before,state):
        if value.get('schemaVersion')!=1 or value.get('sourceToken')!=load.p.SOURCE_TOKEN:raise ValueError('Exact broker state required')
        for key in ('token','sessionToken'):
            if type(value.get(key))is not int or not 0<value[key]<2147483648:raise ValueError('Bounded correlated token required')
    if before.get('phase')!='armed' or state.get('phase') not in ('save_completed','restoration_matched'):raise ValueError('Accepted Arm and Save or Verify required')
    for key in ('token','sessionToken','operationId','manifestSHA256','identity','personalBefore','ownedBefore','ownedBeforeRows','authorizationSHA256','slot'):
        if before.get(key)!=state.get(key):raise ValueError('Broker authority or baseline changed')
    if before.get('slot')!=-1 or load.p.signature(before['ownedBeforeRows'])!=before['ownedBefore']:raise ValueError('Original allocator and exact baseline required')
    _receipt(before.get('receipt'),before,'armed',1)
    if reservation.get('stage')!='save' or reservation.get('token')!=state['token'] or reservation.get('command')!=f'traveler_isolated_persistence_save({state["token"]})' or reservation.get('identity')!=state['identity']:
        raise ValueError('Exact once-submitted Save reservation required')
    ids=reservation.get('inputIds')
    if not isinstance(ids,list) or len(ids)!=2 or len(set(ids))!=2:raise ValueError('Two distinct confirmed Save inputs required')
    for request_id in ids:load.cold.validate_id(request_id)
    for index,key in enumerate(('typed','entered')):
        event=_json(pins[key])
        if event.get('id')!=ids[index] or event.get('ok')is not True or event.get('inputDispatched')is not True:raise ValueError('Exact dispatched Save events required')
    terminal=result.get('receipt');_receipt(terminal,state,'save_completed',4)
    if result.get('state')!='native_stage_observed' or result.get('stage')!='save_completed' or result.get('personalIntegrityVerified')is not True:raise ValueError('Accepted broker Save result required')
    _receipt(state.get('receipt'),state,'save_completed' if state['phase']=='save_completed' else 'restoration_matched',4 if state['phase']=='save_completed' else 6)
    if state['phase']=='save_completed' and state['receipt']!=terminal:raise ValueError('Save terminal changed')
    name=terminal.get('created_filename')
    if state.get('createdNativeName')!=name or str(state.get('createdNativeSlot'))!=terminal.get('slot'):raise ValueError('Created native save identity changed')
    cursor=before.get('logCursor',{});offset=cursor.get('offset')
    if cursor.get('generation')!=0 or type(offset)is not int or not 0<offset<=len(raw) or cursor.get('partial')!='' or cursor.get('head_length')!=128 or cursor.get('head')!=load._sha(raw[:128]) or raw[offset-1:offset]!=b'\n':raise ValueError('Exact complete pre-Save cursor required')
    lines=raw[offset:].decode('utf-8').splitlines();matched=[];start=[];completion=[];names=[];end=None
    for index,line in enumerate(lines):
        if unsafe_transition(line) or session_receipt(line)is not None:raise ValueError('Protected Save interval changed')
        fields=load.p.parse_receipt(line)
        if fields:
            if fields.get('request')!=str(state['token']) or fields.get('operation')!=state['operationId'] or fields.get('external_proof')!=state['authorizationSHA256']:raise ValueError('Foreign Save receipt')
            matched.append((index,fields))
            if fields.get('stage')=='save_completed':end=index;break
        if '[Script_Savegame] OnSaveStarted 'in line:start.append((index,line.rsplit('OnSaveStarted ',1)[1]))
        if '[Script_Savegame] OnSaveCompleted 'in line:completion.append((index,line.rsplit('OnSaveCompleted ',1)[1]))
        if '[Session] Saving session dump to 'in line:
            import re
            found=re.search(r"\[Session\] Saving session dump to '([A-Za-z0-9_.-]{1,128})'$",line)
            if not found:raise ValueError('Ambiguous saved filename')
            names.append((index,found[1]))
    if [f.get('stage')for _,f in matched]!=['save_submitted','save_started','save_native_completed_waiting_list','save_completed'] or end is None:raise ValueError('Exact successful Save lifecycle required')
    if matched[-1][1]!=terminal:raise ValueError('Result differs from native Save terminal')
    for (_,fields),(stage,phase,lock) in zip(matched,[('save_submitted',2,'false'),('save_started',3,'false'),('save_native_completed_waiting_list',7,'true'),('save_completed',4,'true')]):_receipt(fields,state,stage,phase,lock)
    if len(start)!=1 or start[0][1]!='SGT_Manual' or len(completion)!=1 or completion[0][1]!='SGT_Manual true' or len(names)!=1 or names[0][1]!=name:raise ValueError('Unique native success/name required')
    if not matched[0][0]<matched[1][0]<start[0][0]<names[0][0]<matched[2][0]<completion[0][0]<end:raise ValueError('Native Save ordering changed')
    # Inspection is captured after Save acceptance and before another stage.
    # Reject late receipts, session changes or a second Save in its full interval.
    for line in lines[end+1:]:
        if unsafe_transition(line) or session_receipt(line)is not None or load.p.parse_receipt(line)is not None or '[Script_Savegame] OnSave'in line or '[Session] Saving session dump to 'in line:raise ValueError('Post-Save interval changed before evidence capture')
    load.p.validate_log_snapshot(inspection['nativeLog'],inspection['nativeLogSnapshot'],inspection['nativeLogPath'])
    encoded=inspection['nativeLog'].encode('utf-8')
    if inspection['nativeLogSnapshot']['capturedBytes']==len(encoded)+3:encoded=b'\xef\xbb\xbf'+encoded
    if encoded!=raw:raise ValueError('Exact inspected native bytes required')
    if not load.lifecycle.same_process(inspection['process'],state['identity']) or load.p.signature(inspection['personal']['files'])!=state['personalBefore'] or inspection['personal'].get('source')!=load.p.save_snapshot.SOURCE:raise ValueError('Save process/personal integrity changed')
    saved=load.p.created_save(before['ownedBeforeRows'],inspection['owned']['files'],name)
    if saved!=state.get('createdSave'):raise ValueError('Created Save hash/size differs from accepted broker state')
    created=[row for row in inspection['owned']['files'] if row['name']not in {r['name']for r in before['ownedBeforeRows']}]
    if set(archive)!={r['name']for r in created}:raise ValueError('Archive every created Save companion exactly')
    for row in created:
        pin=archive[row['name']]
        if pin['bytes']!=row['bytes'] or pin['sha256']!=row['sha256']:raise ValueError('Archived Save metadata differs')
        _raw(pin,load.p.MAX_LOG)
    for key,pin in pins.items():_raw(pin,load.p.MAX_LOG if key=='nativeLog' else 256*1024*1024)
    for pin in archive.values():_raw(pin,load.p.MAX_LOG)
    return dict(schemaVersion=1,sourceToken=SOURCE,kind=KIND,operationId=state['operationId'],manifestSHA256=state['manifestSHA256'],previousIdentity=state['identity'],token=state['token'],sessionToken=state['sessionToken'],saveRoot=inspection['owned']['source'],createdNativeName=name,createdSave=saved,ownedFiles=inspection['owned']['files'],baselineFiles=before['ownedBeforeRows'],personalFiles=inspection['personal']['files'],nativeReceipt=terminal,nativeAcceptedPhase4=True,nativeMemoPhase=4 if state['phase']=='save_completed' else 6,brokerPhase=state['phase'],checkpointRestorationVerified=False,diskDurabilityVerified=False,evidence=pins,archivedFiles=archive)

def prepare_successful(before_save,state,reservation,save_result,inspection,native_log,typed,entered,files_directory,output):
    paths=dict(beforeSave=before_save,state=state,reservation=reservation,saveResult=save_result,inspection=inspection,nativeLog=native_log,typed=typed,entered=entered)
    pins={k:chain._pin(v)for k,v in paths.items()}
    observed=_json(pins['inspection']);baseline=_json(pins['beforeSave'])['ownedBeforeRows'];old={r['name']for r in baseline}
    archive={r['name']:chain._pin(Path(files_directory)/r['name'])for r in observed['owned']['files']if r['name']not in old}
    value=_derive(pins,archive)
    if value!=_derive(pins,archive):raise ValueError('Successful Save evidence changed before publication')
    load.bootstrap.atomic_new(Path(output),value);return value

def validate_selection(value,m,spec,current):
    if value.get('kind')!=KIND:raise ValueError('Exact successful Save selection required')
    if value!=_derive(value.get('evidence',{}),value.get('archivedFiles',{})):raise ValueError('Successful Save descriptor changed')
    if value['operationId']!=m['operationId'] or value['manifestSHA256']!=load.p.profile.fingerprint(m) or value['saveRoot']!=m['saveRoot'] or not load.lifecycle.same_process(value['previousIdentity'],spec.get('previousProcess',{})):raise ValueError('Successful Save scope changed')
    normal=spec.get('normalClose',{})
    if spec.get('closedSession',{}).get('state')!='closed' or not load.lifecycle.same_process(spec['closedSession'],value['previousIdentity']) or normal.get('state')!='closed' or normal.get('cleanCloseVerified')is not True or normal.get('forcedTermination')is not False or normal.get('editorAbsentObserved')is not True or normal.get('previousProcess')!=spec.get('previousProcess') or normal.get('operationId')!=m['operationId'] or normal.get('manifestSHA256')!=load.p.profile.fingerprint(m):raise ValueError('Exact normally closed saved process required')
    expected=load.p.signature(value['ownedFiles'])
    for rows in (spec['profileFiles'],current['files']):
        actual=[dict(name=row['path'][10:],bytes=row['bytes'],sha256=row['sha256'])for row in load.cold.file_rows(rows)if row['path'].casefold().startswith('gamesaves/')]
        if load.p.signature(actual)!=expected:raise ValueError('Created Save inventory changed across restart')
    return m['saveRoot']+'/'+value['createdSave']['name']

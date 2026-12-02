"""Carry an observed Save across one explicitly closed baseline session.

The baseline load is not a load of the selected Save. Original Save identity,
phase9 and file hashes remain unchanged. This grants no live desktop authority.
"""
import copy
import hashlib
import json
from pathlib import Path

SOURCE='isolated-created-save-intermediary-normal-close-v1'
KIND='intermediary_normal_close'
KEYS={'selection','originalRestart','spec','owner','proof','profile','loaded','restart','attachment'}
MAX_EVIDENCE=4*1024*1024

def _read_pin(pin):
    import created_save_chain as chain
    if set(pin)!={'path','sha256','bytes'} or type(pin.get('bytes'))is not int or not 0<pin['bytes']<=MAX_EVIDENCE:
        raise ValueError('Bounded intermediary evidence required')
    raw=chain._raw(pin['path'],pin['bytes'])
    if len(raw)!=pin['bytes'] or hashlib.sha256(raw).hexdigest()!=pin['sha256']:
        raise ValueError('Intermediary evidence pin changed')
    return json.loads(raw),raw

def _history(value,m):
    import created_save_chain as chain
    import created_save_load as original
    import isolated_relaunch as cold
    import lifecycle
    p=original.p;m=p.profile.validated_manifest(m)
    pins=value['priorEvidence']
    if set(pins)!=KEYS:raise ValueError('Exact intermediary evidence set required')
    values={};raws={}
    for key,pin in pins.items():
        values[key],raws[key]=_read_pin(pin)
    prior=values['selection'];spec=values['spec'];owner=values['owner'];proof=values['proof'];profile=values['profile']
    loaded=values['loaded'];result=loaded.get('result',{});session=result.get('session',{})
    original_restart=values['originalRestart'];restart=values['restart'];closed=restart['closedSession']
    if (prior.get('kind')!='observed_created_save' or value.get('originalSelection')!=prior or
        value.get('originalSelectionSHA256')!=p.digest(prior)):
        raise ValueError('Original observed Save provenance required without identity rebinding')
    # The intervening launch must have been authorized by the ORIGINAL Save
    # owner's real normal close. It is not enough to supply an unrelated PID.
    original_closed=original_restart['closedSession'];original_close=original_restart['closeResult']
    lifecycle.validate_session(original_closed)
    normal=spec.get('normalClose',{})
    process=dict(pid=original_closed['pid'],startedUtc=original_closed['startedUtc'],
        executable=original_closed['isolatedExecutable'],executableSHA256=original_closed['isolatedExecutableSHA256'])
    if (p.digest(spec.get('closedSession'))!=p.digest(original_closed) or
        not lifecycle.same_process(process,prior['previousIdentity']) or spec.get('previousProcess')!=process or
        original_closed.get('state')!='closed' or original_close.get('state')!='closed' or
        original_close.get('cleanCloseVerified')is not True or normal.get('resultSHA256')!=p.digest(original_close) or
        normal.get('previousProcess')!=process or normal.get('cleanCloseVerified')is not True or
        normal.get('forcedTermination')is not False or normal.get('editorAbsentObserved')is not True):
        raise ValueError('Intermediary must follow the exact original normal close')
    cold.validate_recorded_relaunch_attachment(m,spec,owner,proof,profile,values['attachment'],session)
    target=original._original_validate_selection(prior,m,spec,profile)
    lifecycle.validate_session(closed)
    current_process={k:owner[k]for k in ('pid','startedUtc','executable','executableSHA256')}
    if (type(loaded.get('schemaVersion'))is not int or loaded.get('schemaVersion')!=1 or loaded.get('phase')!='fixture_loaded_visual_pending' or
        p.digest(loaded.get('process'))!=p.digest(current_process) or
        result.get('state')!='fixture_loaded' or result.get('nativeLoadVerified')is not True or
        session.get('state')!='fixture_loaded' or session.get('fixture')!=lifecycle.FIXTURE or
        'loadedSavePath' in result or 'createdSaveLoadSHA256' in session or 'createdSaveLoadSHA256' in closed or
        closed.get('state')!='closed' or
        any(type(closed.get(k))is not type(v) or closed.get(k)!=v for k,v in session.items()if k!='state') or
        restart.get('closeResult',{}).get('state')!='closed' or restart['closeResult'].get('cleanCloseVerified')is not True):
        raise ValueError('Exact normal-closed baseline session required; selected Save was not loaded')
    for key,raw in raws.items():
        if chain._raw(pins[key]['path'],MAX_EVIDENCE)!=raw:
            raise ValueError('Intermediary evidence changed before acceptance')
    return prior,closed,restart['closeResult'],target,spec

def validate_selection(value,m,spec,current,*,operation=None):
    import created_save_load as original
    p=original.p;m=p.profile.validated_manifest(m)
    if value.get('schemaVersion')!=1 or value.get('kind')!=KIND or value.get('sourceToken')!=SOURCE:
        raise ValueError('Explicit intermediary selection required')
    if operation is None:history=_history(value,m)
    else:
        from created_save_operation import HistorySnapshot
        if type(operation)is not HistorySnapshot:raise ValueError('Exact immutable history snapshot required')
        history=operation.verify(value,m)
    prior,closed,close_result,target,prior_spec=history
    expected=copy.deepcopy(prior);expected.update(kind=KIND,sourceToken=SOURCE,originalSelection=prior,
        originalSelectionSHA256=p.digest(prior),priorEvidence=value['priorEvidence'],
        intermediaryBaselineLoadVerified=True,createdSavePreviouslyLoaded=False)
    if p.digest(value)!=p.digest(expected):raise ValueError('Only exact intermediary history may extend Save provenance')
    process=dict(pid=closed['pid'],startedUtc=closed['startedUtc'],executable=closed['isolatedExecutable'],
        executableSHA256=closed['isolatedExecutableSHA256'])
    normal=spec.get('normalClose',{})
    if (p.digest(spec.get('closedSession'))!=p.digest(closed) or spec.get('previousProcess')!=process or
        normal.get('previousProcess')!=process or normal.get('resultSHA256')!=p.digest(close_result) or
        normal.get('operationId')!=m['operationId'] or normal.get('manifestSHA256')!=p.profile.fingerprint(m) or
        normal.get('state')!='closed' or normal.get('cleanCloseVerified')is not True or
        normal.get('forcedTermination')is not False or normal.get('editorAbsentObserved')is not True):
        raise ValueError('Fresh launch must follow the exact intermediary normal close')
    # Retain original Save owner in historical spec. Check new inventory against
    # all original post-Save files before opening the exact selected file once.
    historical=dict(prior_spec,profileFiles=spec['profileFiles'])
    if original._original_validate_selection(prior,m,historical,current)!=target:
        raise ValueError('Intermediary changed selected Save target')
    return target

def _prepare(selection,original_restart,intermediary_directory,loaded_result,restart_inputs):
    import created_save_chain as chain
    import created_save_load as original
    base=Path(intermediary_directory)
    loaded=json.loads(chain._raw(loaded_result,MAX_EVIDENCE))
    observation=Path(loaded['observationDirectory'])
    paths=dict(selection=selection,originalRestart=original_restart,spec=base/'spec.json',owner=base/'launched.json',
        proof=observation/'proof.json',profile=observation/'owned-profile-current.json',loaded=loaded_result,
        restart=restart_inputs,attachment=base/'lifecycle/isolated-relaunch-attachment.json')
    pins={}
    for key,path in paths.items():
        raw=chain._raw(path,MAX_EVIDENCE)
        pins[key]=dict(path=str(Path(path).absolute()),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
    prior,_=_read_pin(pins['selection'])
    value=copy.deepcopy(prior);value.update(kind=KIND,sourceToken=SOURCE,originalSelection=prior,
        originalSelectionSHA256=original.p.digest(prior),priorEvidence=pins,
        intermediaryBaselineLoadVerified=True,createdSavePreviouslyLoaded=False)
    return value

def prepare_intermediary(selection,original_restart,intermediary_directory,loaded_result,restart_inputs,manifest,output):
    import created_save_load as original
    value=_prepare(selection,original_restart,intermediary_directory,loaded_result,restart_inputs)
    _history(value,manifest)
    original.bootstrap.atomic_new(Path(output),value)
    return value

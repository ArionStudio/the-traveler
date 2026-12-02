"""Repeat an explicitly confirmed cold load without rebinding original Save provenance."""
from pathlib import Path
import copy
import hashlib
import json

SOURCE='isolated-previously-loaded-created-save-v1'
MAX_HISTORY_DEPTH=4

def _raw(path,limit):
    path=Path(path).absolute()
    if any(p.is_symlink() for p in (path,*path.parents)) or not path.is_file():
        raise ValueError('Regular owned local historical evidence required')
    size=path.stat().st_size
    if not 0<size<=limit:raise ValueError('Bounded historical evidence required')
    with path.open('rb')as file:raw=file.read(limit+1)
    if len(raw)!=size or path.stat().st_size!=size:raise ValueError('Historical evidence changed during read')
    return raw

def _pin(path):
    raw=_raw(path,256*1024*1024)
    return dict(path=str(Path(path).absolute()),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))

def _read_pin(pin):
    if set(pin)!= {'path','sha256','bytes'} or type(pin['bytes'])is not int:raise ValueError('Exact historical evidence pin required')
    raw=_raw(pin['path'],256*1024*1024)
    if len(raw)!=pin['bytes'] or hashlib.sha256(raw).hexdigest()!=pin['sha256']:raise ValueError('Historical evidence pin changed')
    return json.loads(raw),raw


def _prior_target(prior,m,spec,current,depth=0):
    if depth>MAX_HISTORY_DEPTH:raise ValueError("Historical chain depth bound")
    import created_save_load as original
    if prior.get('kind')=='intermediary_normal_close':
        from created_save_intermediary import validate_selection as intermediary
        return intermediary(prior,m,spec,current)
    if prior.get('kind')=='previously_loaded_created_save':
        return validate_selection(prior,m,spec,current,_depth=depth+1)
    if prior.get('kind')!='observed_created_save':raise ValueError('Confirmed original or recorded load history required')
    return original._original_validate_selection(prior,m,spec,current)

def _nested_pins(prior,depth=0):
    if depth>MAX_HISTORY_DEPTH:raise ValueError('Historical chain depth bound')
    kind=prior.get('kind')
    if kind=='previously_loaded_created_save':
        pins=prior['priorEvidence']
        if set(pins)!={'context','loaded','restart','attachment'}:raise ValueError('Exact prior load evidence set required')
        result={'load_'+k:v for k,v in pins.items()}
        result.update({'nested_'+k:v for k,v in _nested_pins(prior['originalSelection'],depth+1).items()})
        return result
    if kind!='intermediary_normal_close':return {}
    from created_save_intermediary import KEYS
    pins=prior['priorEvidence']
    if set(pins)!=KEYS:raise ValueError('Exact nine nested intermediary pins required')
    return pins

def _history(value,m,depth=0):
    if depth>MAX_HISTORY_DEPTH:raise ValueError("Historical chain depth bound")
    import created_save_load as original
    import isolated_relaunch as cold
    import lifecycle
    p=original.p
    pins=value['priorEvidence']
    if set(pins)!= {'context','loaded','restart','attachment'}:raise ValueError('Exact prior load evidence set required')
    context,context_raw=_read_pin(pins['context']);loaded,loaded_raw=_read_pin(pins['loaded'])
    restart,restart_raw=_read_pin(pins['restart']);attachment,attachment_raw=_read_pin(pins['attachment'])
    prior=context['selection'];closed=restart['closedSession'];session=loaded.get('session',{})
    m=p.profile.validated_manifest(m)
    prior_manifest=p.profile.validated_manifest(context['manifest'])
    if (value.get('originalSelection')!=prior or value.get('originalSelectionSHA256')!=p.digest(prior) or
        p.profile.fingerprint(prior_manifest)!=p.profile.fingerprint(m)):
        raise ValueError('Original created-save provenance or manifest changed')
    # Validate the ACTUAL recorded loaded session, not a fabricated reopening of
    # the now-closed session. The helper is an exact extraction of the existing
    # historical attachment validator with its two disk reads supplied explicitly.
    cold.validate_recorded_relaunch_attachment(prior_manifest,context['spec'],context['owner'],context['proof'],context['profile'],attachment,session)
    target=_prior_target(prior,m,context['spec'],context['profile'],depth)
    lifecycle.validate_session(closed)
    if (closed.get('state')!='closed' or loaded.get('state')!='fixture_loaded' or session.get('state')!='fixture_loaded' or
        loaded.get('nativeLoadVerified')is not True or loaded.get('loadedSavePath')!=target or
        loaded.get('createdSaveSelectionSHA256')!=p.digest(context) or session.get('createdSaveLoadSHA256')!=p.digest(context) or
        closed.get('createdSaveLoadSHA256')!=p.digest(context) or
        any(closed.get(k)!=v or type(closed.get(k))is not type(v) for k,v in session.items() if k!='state') or
        restart.get('closeResult',{}).get('state')!='closed' or restart['closeResult'].get('cleanCloseVerified')is not True):
        raise ValueError('Confirmed exact prior created-save load and closed session required')
    # Everything used above must remain byte-exact after all validation getters.
    for name,raw in (('context',context_raw),('loaded',loaded_raw),('restart',restart_raw),('attachment',attachment_raw)):
        if _raw(pins[name]['path'],256*1024*1024)!=raw:raise ValueError('Historical evidence changed before chain acceptance')
    nested_read=_read_pin
    for pin in _nested_pins(prior,depth).values():nested_read(pin)
    return prior,closed,restart['closeResult'],target,context['spec']

def validate_selection(value,m,spec,current,*,operation=None,_depth=0):
    if _depth>MAX_HISTORY_DEPTH:raise ValueError("Historical chain depth bound")
    import created_save_load as original
    if value.get('kind')=='accepted_created_save':
        from created_save_success import validate_selection as accepted
        return accepted(value,m,spec,current)
    if value.get('kind')=='intermediary_normal_close':
        from created_save_intermediary import validate_selection as intermediary
        return intermediary(value,m,spec,current,operation=operation)
    if value.get('kind')!='previously_loaded_created_save':return original._original_validate_selection(value,m,spec,current)
    p=original.p
    m=p.profile.validated_manifest(m)
    if value.get('schemaVersion')!=1 or value.get('sourceToken')!=SOURCE:raise ValueError('Exact chained selection schema required')
    if operation is None:
        history=_history(value,m,_depth)
    else:
        from created_save_operation import HistorySnapshot
        if type(operation)is not HistorySnapshot:raise ValueError('Exact validated historical operation required')
        history=operation.verify(value,m)
    prior,closed,close_result,target,prior_spec=history
    expected=copy.deepcopy(prior);expected.update(kind='previously_loaded_created_save',sourceToken=SOURCE,
        originalSelection=prior,originalSelectionSHA256=p.digest(prior),priorEvidence=value['priorEvidence'])
    if prior.get('kind')=='intermediary_normal_close':expected['createdSavePreviouslyLoaded']=True
    if p.digest(value)!=p.digest(expected):raise ValueError('Only explicit prior-load evidence may extend original selection')
    process=dict(pid=closed['pid'],startedUtc=closed['startedUtc'],executable=closed['isolatedExecutable'],executableSHA256=closed['isolatedExecutableSHA256'])
    normal=spec.get('normalClose',{})
    if (p.digest(spec.get('closedSession'))!=p.digest(closed) or spec.get('previousProcess')!=process or
        normal.get('previousProcess')!=process or normal.get('resultSHA256')!=p.digest(close_result) or
        normal.get('operationId')!=m['operationId'] or normal.get('manifestSHA256')!=p.profile.fingerprint(m) or
        normal.get('state')!='closed' or normal.get('cleanCloseVerified')is not True or normal.get('forcedTermination')is not False or normal.get('editorAbsentObserved')is not True):
        raise ValueError('New exact normal-close authority must match the confirmed loaded process')
    # Existing original validator keeps all native uncertainty and exact Save
    # inventory guards. Its original process remains in the historical spec;
    # only the new fresh profile rows are checked here, never identity-rebound.
    if operation is None:
        historical=dict(prior_spec,profileFiles=spec['profileFiles'])
        if _prior_target(prior,m,historical,current,_depth)!=target:raise ValueError('Chained save target changed')
    else:
        # verify() rehashes all original/nested pins and rejects selection or
        # manifest changes. Their invariant provenance was fully checked when
        # the exact immutable HistorySnapshot was built. Do not repeat that
        # work after taking a 30-second native observation.
        import isolated_relaunch as cold
        saved=original._created(value['baselineFiles'],value['ownedFiles'],value['createdNativeName'])
        if saved!=value['createdSave'] or target!=m['saveRoot']+'/'+saved['name']:
            raise ValueError('Cached created-save target changed')
        expected_files={r['name']:(r['bytes'],r['sha256']) for r in value['ownedFiles']}
        for rows in (spec['profileFiles'],current['files']):
            actual={r['path'][10:]:(r['bytes'],r['sha256']) for r in cold.file_rows(rows) if r['path'].startswith('gamesaves/')}
            if actual!=expected_files:raise ValueError('Exact post-Save owned inventory must survive cold restart')
    return target

def prepare_chain(lifecycle_directory,loaded_result,restart_inputs,output):
    import created_save_load as original
    directory=Path(lifecycle_directory)
    pins=dict(context=_pin(directory/original.CONTEXT),loaded=_pin(loaded_result),restart=_pin(restart_inputs),
              attachment=_pin(directory/'isolated-relaunch-attachment.json'))
    context,_=_read_pin(pins['context']);prior=context['selection']
    if prior.get('kind') not in ('observed_created_save','intermediary_normal_close','previously_loaded_created_save'):raise ValueError('Confirmed original or recorded load history required')
    value=copy.deepcopy(prior);value.update(kind='previously_loaded_created_save',sourceToken=SOURCE,
        originalSelection=prior,originalSelectionSHA256=original.p.digest(prior),priorEvidence=pins)
    if prior.get('kind')=='intermediary_normal_close':value['createdSavePreviouslyLoaded']=True
    _history(value,context['manifest'])
    original.bootstrap.atomic_new(Path(output),value)
    return value

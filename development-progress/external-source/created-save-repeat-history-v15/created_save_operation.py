"""Immutable per-lifecycle historical cache; every evidence use rehashes its file.

Only invariant historical JSON/manifest validation is reused. Current session,
attachment, lease, native profile/process, personal saves and cutoff stay live.
"""
import json
import time
from pathlib import Path,PureWindowsPath

class HistorySnapshot:
    __slots__=('_selection_digest','_manifest_fingerprint','_pins_json','_history_json','_created_utc')
    def __init__(self,selection,manifest):
        import created_save_chain as chain
        import created_save_load as load
        if selection.get('kind')=='intermediary_normal_close':
            from created_save_intermediary import _history,_read_pin
            history=_history(selection,manifest)
        else:
            history=chain._history(selection,manifest)
            _read_pin=chain._read_pin
        attachment,_=_read_pin(selection['priorEvidence']['attachment'])
        object.__setattr__(self,'_selection_digest',load.p.digest(selection))
        object.__setattr__(self,'_manifest_fingerprint',load.p.profile.fingerprint(manifest))
        pins=dict(selection['priorEvidence']);dates=[attachment['createdUtc']]
        if selection.get('kind')=='previously_loaded_created_save':
            prior=selection['originalSelection'];nested=chain._nested_pins(prior)
            if nested:
                nested_read=chain._read_pin
                for name,pin in nested.items():nested_read(pin);pins['intermediary_'+name]=pin
                for name,pin in nested.items():
                    if name.endswith('attachment'):
                        nested_attachment,_=nested_read(pin);dates.append(nested_attachment['createdUtc'])
        if len(pins)>29:raise ValueError('Historical pin count bound')
        object.__setattr__(self,'_pins_json',json.dumps(pins,sort_keys=True))
        object.__setattr__(self,'_history_json',json.dumps(history,sort_keys=True))
        object.__setattr__(self,'_created_utc',tuple(dates))
    def __setattr__(self,key,value):raise TypeError('Historical operation snapshot is immutable')
    def __delattr__(self,key):raise TypeError('Historical operation snapshot is immutable')
    def verify(self,selection,manifest):
        import created_save_chain as chain
        import created_save_load as load
        if (load.p.digest(selection)!=self._selection_digest or load.p.profile.fingerprint(manifest)!=self._manifest_fingerprint):
            raise ValueError('Historical operation authority changed')
        for pin in json.loads(self._pins_json).values():
            raw=chain._raw(pin['path'],pin['bytes'])
            if len(raw)!=pin['bytes']or load._sha(raw)!=pin['sha256']:raise ValueError('Historical evidence changed after validation')
        if any(load.p.profile.utc(value)>load.p.utc_now() for value in self._created_utc):raise ValueError('Historical attachment became future-dated')
        # Never hand out the cached mutable JSON. Each use gets independent small
        # copies; the full manifest is represented separately by ValidatedManifest.
        return tuple(json.loads(self._history_json))

class ContextSnapshot:
    __slots__=('_raw_sha','_context_digest','_manifest','_metadata_json','_history')
    def __init__(self,path):
        import created_save_chain as chain
        import created_save_load as load
        raw=chain._raw(path,256*1024*1024);context=json.loads(raw)
        if context.get('schemaVersion')!=1:raise ValueError('Exact created-save context schema required')
        context_digest=load.p.digest(context)
        manifest=load.p.profile.validated_manifest(context['manifest'])
        history=HistorySnapshot(context['selection'],manifest) if context['selection'].get('kind') in ('previously_loaded_created_save','intermediary_normal_close') else None
        metadata={key:value for key,value in context.items()if key!='manifest'}
        object.__setattr__(self,'_raw_sha',load._sha(raw));object.__setattr__(self,'_context_digest',context_digest)
        object.__setattr__(self,'_manifest',manifest);object.__setattr__(self,'_metadata_json',json.dumps(metadata,sort_keys=True))
        object.__setattr__(self,'_history',history)
    def __setattr__(self,key,value):raise TypeError('Created-save operation context is immutable')
    def __delattr__(self,key):raise TypeError('Created-save operation context is immutable')
    def read(self,path,expected_digest):
        import created_save_chain as chain
        import created_save_load as load
        raw=chain._raw(path,256*1024*1024)
        if load._sha(raw)!=self._raw_sha or expected_digest!=self._context_digest:
            raise ValueError('Created-save operation context changed')
        context=json.loads(self._metadata_json);context['manifest']=self._manifest
        return context,raw


def context(life):
    import created_save_load as load
    path=life.directory/load.CONTEXT
    snapshot=getattr(life,'_created_save_operation',None)
    if snapshot is None:
        snapshot=ContextSnapshot(path)
        life._created_save_operation=snapshot
    if type(snapshot)is not ContextSnapshot:raise ValueError('Exact owned created-save operation snapshot required')
    value,raw=snapshot.read(path,life.session.get('createdSaveLoadSHA256'))
    _,stored,_=load.cold._relaunch_attachment(life.directory,value['manifest'],value['spec'],value['owner'],value['proof'],value['profile'])
    if load.p.digest(stored)!=load.p.digest(life.session):raise ValueError('Cold session changed during created-save binding read')
    return value,raw


def _selection(life,value,m,spec,current):
    import created_save_load as load
    import created_save_chain as chain
    if value.get('kind') in ('previously_loaded_created_save','intermediary_normal_close'):
        return chain.validate_selection(value,m,spec,current,operation=life._created_save_operation._history)
    return load.validate_selection(value,m,spec,current)


def load_target(life,*,refresh=False):
    import created_save_load as load
    import created_save_chain as chain
    import isolated_relaunch as cold
    value,raw=context(life);m=value['manifest'];spec=value['spec'];owner=value['owner'];selection=value['selection']
    target=_selection(life,selection,m,spec,value['profile'])
    if refresh:
        if not life.exclusive or life.not_after is None or load.p.utc_now()>=life.not_after:raise ValueError('Current exclusive load lease required')
        started=time.monotonic()
        observation=load.p.read_json(life,load.p.cold_profile_script(life,m,spec,owner))
        received=time.monotonic()
        receipt=cold.observe_profile_inventory(observation,attempt_id=spec['attemptId'],
            received_at=load.p.utc_now(),request_started=started,received_monotonic=received,
            action='coldProfile',maximum_seconds=30)
        process={k:owner[k]for k in ('pid','startedUtc','executable','executableSHA256')}
        load.p.validate_cold_profile(m,spec,observation,process,load.p.utc_now(),client_observation=receipt);_selection(life,selection,m,spec,observation)
        personal=load.p.inspect_saves(life,load.p.save_snapshot.SOURCE)
        if load.p.signature(personal['files'])!=load.p.signature(selection['personalFiles']):raise ValueError('Personal saves changed before cold load')
        load.p.validate_cold_profile(m,spec,observation,process,load.p.utc_now(),client_observation=receipt)
        if chain._raw(life.directory/load.CONTEXT,256*1024*1024)!=raw:raise ValueError('Created-save binding changed during native inspection')
        # Re-run current on-disk session/attachment identity after every native
        # boundary; the immutable cache grants no current desktop authority.
        context(life)
        if load.p.utc_now()>=life.not_after:raise ValueError('Current exclusive load lease expired during inspection')
        life.record('created-save-before-load',{'selectionSHA256':load.p.digest(selection),'path':target,'sha256':selection['createdSave']['sha256'],
                    'nativeLoadVerified':False,'checkpointRestorationVerified':False,'diskDurabilityVerified':False})
    return target,PureWindowsPath(target).name

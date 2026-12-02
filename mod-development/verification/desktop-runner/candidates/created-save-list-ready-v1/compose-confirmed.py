"""One confirmed selected load after the reviewed intermediary baseline history."""
from pathlib import Path
import argparse, hashlib, json, shutil
BASE=Path('/tmp/witcher-audit/created-save-list-ready-v7')
PIN='e241a4603042e77f6615f053e0a02f0f7c89e432976b2b807c75623ed0209654'
def sha(b):return hashlib.sha256(b).hexdigest()
def once(source,old,new):
    if source.count(old)!=1:raise ValueError('Exact confirmed history seam missing')
    return source.replace(old,new)
def chain(source):
    helper='''
def _prior_target(prior,m,spec,current):
    import created_save_load as original
    if prior.get('kind')=='intermediary_normal_close':
        from created_save_intermediary import validate_selection
        return validate_selection(prior,m,spec,current)
    if prior.get('kind')!='observed_created_save':raise ValueError('Only original Save or one intermediary history may precede this confirmed load')
    return original._original_validate_selection(prior,m,spec,current)

def _nested_pins(prior):
    if prior.get('kind')!='intermediary_normal_close':return {}
    from created_save_intermediary import KEYS
    pins=prior['priorEvidence']
    if set(pins)!=KEYS:raise ValueError('Exact nine nested intermediary pins required')
    return pins

'''
    source=once(source,'def _history(value,m):',helper+'def _history(value,m):')
    source=once(source,'target=original._original_validate_selection(prior,m,context[\'spec\'],context[\'profile\'])','target=_prior_target(prior,m,context[\'spec\'],context[\'profile\'])')
    source=once(source,'    return prior,closed,restart[\'closeResult\'],target,context[\'spec\']',"    from created_save_intermediary import _read_pin as nested_read\n    for pin in _nested_pins(prior).values():nested_read(pin)\n    return prior,closed,restart['closeResult'],target,context['spec']")
    source=once(source,"    if p.digest(value)!=p.digest(expected):", "    if prior.get('kind')=='intermediary_normal_close':expected['createdSavePreviouslyLoaded']=True\n    if p.digest(value)!=p.digest(expected):")
    source=once(source,'if original._original_validate_selection(prior,m,historical,current)!=target:', 'if _prior_target(prior,m,historical,current)!=target:')
    source=once(source,"    if prior.get('kind')!='observed_created_save':raise ValueError('Only one explicit confirmed-load chain extension is supported')", "    if prior.get('kind') not in ('observed_created_save','intermediary_normal_close'):raise ValueError('Only original Save or one intermediary history may precede this confirmed load')")
    source=once(source,"    _history(value,context['manifest'])", "    if prior.get('kind')=='intermediary_normal_close':value['createdSavePreviouslyLoaded']=True\n    _history(value,context['manifest'])")
    return source
def operation(source):
    source=once(source,"        object.__setattr__(self,'_pins_json',json.dumps(selection['priorEvidence'],sort_keys=True))", """        pins=dict(selection['priorEvidence']);dates=[attachment['createdUtc']]
        if selection.get('kind')=='previously_loaded_created_save':
            prior=selection['originalSelection'];nested=chain._nested_pins(prior)
            if nested:
                from created_save_intermediary import _read_pin as nested_read
                for name,pin in nested.items():nested_read(pin);pins['intermediary_'+name]=pin
                nested_attachment,_=nested_read(nested['attachment']);dates.append(nested_attachment['createdUtc'])
        if len(pins)>13:raise ValueError('Historical pin count bound')
        object.__setattr__(self,'_pins_json',json.dumps(pins,sort_keys=True))""")
    source=once(source,"object.__setattr__(self,'_created_utc',attachment['createdUtc'])", "object.__setattr__(self,'_created_utc',tuple(dates))")
    source=once(source,"        if load.p.profile.utc(self._created_utc)>load.p.utc_now():raise ValueError('Historical attachment became future-dated')", "        if any(load.p.profile.utc(value)>load.p.utc_now() for value in self._created_utc):raise ValueError('Historical attachment became future-dated')")
    return source
def compose(output):
    raw=(BASE/'manifest.json').read_bytes()
    if sha(raw)!=PIN:raise ValueError('Approved v7 loader manifest changed')
    old=json.loads(raw)
    for n,pin in old['files'].items():
        if sha((BASE/n).read_bytes())!=pin:raise ValueError('Approved v7 module changed')
    output=Path(output);shutil.copytree(BASE,output)
    for name,transform in [('created_save_chain.py',chain),('created_save_operation.py',operation)]:
        (output/name).write_text(transform((BASE/name).read_text()))
    report={**old,'parentManifestSHA256':PIN,'parentFiles':old['files'],
        'files':{n:sha((output/n).read_bytes())for n in old['files']},
        'confirmedIntermediaryExtension':True,'historicalHelpersUnchanged':False,
        'maxHistoricalPins':13,'existingSavePhase9Preserved':True,'nativeCloseInvented':False,
        'nativeExecuted':False,'checkpointRestorationVerified':False,'diskDurabilityVerified':False}
    (output/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');return output
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(compose(p.parse_args().output))

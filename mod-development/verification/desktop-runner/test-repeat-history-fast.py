#!/usr/bin/env python3
"""Verify cached historical provenance against a real recorded load context."""
from pathlib import Path
import argparse, copy, json, sys, time


def check(package, context_path):
    sys.path.insert(0,str(package))
    import bootstrap_chain
    bootstrap_chain.load_private_modules(package)
    import created_save_operation as operation, created_save_chain as chain
    import isolated_profile as profile, isolated_persistence as persistence
    raw=context_path.read_bytes();value=json.loads(raw)
    started=time.monotonic();snapshot=operation.ContextSnapshot(context_path)
    context,_=snapshot.read(context_path,persistence.digest(value))
    print('Validated actual history in',round(time.monotonic()-started,3),'seconds',flush=True)
    m=context['manifest'];selection=context['selection'];spec=context['spec'];current=context['profile']
    target=m['saveRoot']+'/'+selection['createdSave']['name'];history=snapshot._history
    assert history is not None
    checks=0
    def validate(sel=selection,sp=spec,cur=current):
        return chain.validate_selection(sel,m,sp,cur,operation=history)
    def reject(fn):
        nonlocal checks
        try:fn()
        except (ValueError,TypeError):checks+=1;return
        raise AssertionError('Changed authority or inventory accepted')
    old_history=chain._history
    chain._history=lambda *a,**k:(_ for _ in ()).throw(AssertionError('Repeated invariant history validation'))
    started=time.monotonic();assert validate()==target;elapsed=time.monotonic()-started;checks+=1
    for source in ('profile','spec'):
        for change in ('hash','size','missing','extra'):
            cur=copy.deepcopy(current);sp=copy.deepcopy(spec)
            rows=cur['files'] if source=='profile' else sp['profileFiles']
            row=next(r for r in rows if r['path'].startswith('gamesaves/'))
            if change=='hash':row['sha256']='0'*64
            elif change=='size':row['bytes']+=1
            elif change=='missing':rows.remove(row)
            else:rows.append(dict(row,path='gamesaves/Unexpected.sav'))
            reject(lambda:validate(sp=sp,cur=cur))
    sel=copy.deepcopy(selection);sel['createdSave']['sha256']='0'*64
    reject(lambda:validate(sel=sel))
    sp=copy.deepcopy(spec);sp['previousProcess']['pid']+=1
    reject(lambda:validate(sp=sp))
    raw_reader=chain._raw
    pins=json.loads(history._pins_json)
    for name,pin in pins.items():
        def changed(path,limit,pin=pin):
            data=raw_reader(path,limit)
            return data+b'!' if str(path)==pin['path'] else data
        chain._raw=changed
        try:reject(validate)
        finally:chain._raw=raw_reader
    chain._history=old_history
    return {'checks':checks,'actualHistoryVerified':True,'nestedPinsChecked':len(pins),
            'cachedCurrentValidationSeconds':elapsed,'withinNativeFreshnessWindow':elapsed<30,
            'recursiveHistoryWasBlockedDuringCurrentValidation':True,'nativeExecuted':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',type=Path,required=True)
    p.add_argument('--context',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True)
    a=p.parse_args();result=check(a.package,a.context)
    with a.evidence.open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2));assert result['withinNativeFreshnessWindow']

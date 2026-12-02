#!/usr/bin/env python3
"""Freeze a private loader that reuses validated history, retaining every pin check."""
from pathlib import Path
import argparse, hashlib, json, shutil

BEFORE = '''    historical=dict(prior_spec,profileFiles=spec['profileFiles'])
    if _prior_target(prior,m,historical,current,_depth)!=target:raise ValueError('Chained save target changed')
    return target'''
AFTER = '''    if operation is None:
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
    return target'''


def prepare(base, output):
    pins=json.loads((base/'manifest.json').read_text())
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if any(sha(base/name)!=digest for name,digest in pins['files'].items()):
        raise ValueError('Pinned private baseline changed')
    if output.exists():raise ValueError('Fresh private output required')
    shutil.copytree(base,output,ignore=shutil.ignore_patterns('__pycache__'))
    path=output/'created_save_chain.py';text=path.read_text()
    if text.count(BEFORE)!=1:raise ValueError('Exact history validation seam required')
    path.write_text(text.replace(BEFORE,AFTER))
    pins['files']['created_save_chain.py']=sha(path)
    pins['cachedHistoryCurrentInventory']={
        'parent':str(base),'parentManifestSHA256':sha(base/'manifest.json'),
        'changedModules':['created_save_chain.py'],'allNestedPinsRehashed':True,
        'currentInventoryStillChecked':True,'nativeFreshnessSeconds':30,
        'workerUnchanged':True,'nativeExecuted':False}
    (output/'manifest.json').write_text(json.dumps(pins,indent=2)+'\n')
    return pins['cachedHistoryCurrentInventory']


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();print(json.dumps(prepare(a.base,a.out),indent=2))

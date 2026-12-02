"""Apply only the reviewed ten-overlay declaration to the approved Save loader."""
from pathlib import Path
import argparse,hashlib,json
HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/witcher-audit/created-save-list-ready-v5')
PATCH=Path('/tmp/witcher-audit/run-preferences-copy60-20261009-v6/automation-install')
BEFORE_SHA='49784f6b5302e297bf3a36b2630964b5704864cd8f516d1253cc684ad9f6cede'
AFTER_SHA='b05b486f345513f75cdafb40314e303d05d63cc14f355078457c382205cd01d1'
BASE_MANIFEST='48449ad63747a9f64ffb9ed6121361c6842edf315bd022a258cebe184f255fd6'
BROKER=Path('/tmp/witcher-audit/persistence-read-stream-v1/isolated_persistence.py')
BROKER_SHA='1ae87a8de44ebdff6c2c44405a6f848d3a373ec20a3e0a0a7170ca5667c91f11'
WORKER_SHA='9639e72d70c03b1a06898b0543f6b5e99dc5739453a47c330a1d400f3e2ddb13'
OLD_CONSTANT='ALL_OVERLAYS=BASE_OVERLAYS+BRANCH_PLAN_OVERLAYS'
NEW_CONSTANT="EIGHT_OVERLAYS=BASE_OVERLAYS+BRANCH_PLAN_OVERLAYS\nRUN_COPY_OVERLAYS=('bin/config/base/the_traveler_run_copies.ini', 'bin/config/r4game/user_config_matrix/pc/the_traveler_run_copies.xml')\nALL_OVERLAYS=EIGHT_OVERLAYS+RUN_COPY_OVERLAYS"
OLD_GUARD="""    overlay_rows=file_rows(overlays,limit=8)
    if overlay_rows and {r['path']for r in overlay_rows}not in (set(OVERLAYS),set(OVERLAYS+LIBRARY_OVERLAYS),set(BASE_OVERLAYS),set(ALL_OVERLAYS)):
        raise ValueError('Only exact shared pair, shared/library four, shared/library/preset six, or all eight including branch-plan overlays may be declared')"""
NEW_GUARD="""    overlay_rows=file_rows(overlays,limit=10)
    if overlay_rows and {r['path']for r in overlay_rows}not in (set(OVERLAYS),set(OVERLAYS+LIBRARY_OVERLAYS),set(BASE_OVERLAYS),set(EIGHT_OVERLAYS),set(ALL_OVERLAYS)):
        raise ValueError('Only exact shared pair, shared/library four, shared/library/preset six, eight including branch plans, or ten including run preference captures may be declared')"""
def sha(raw):return hashlib.sha256(raw).hexdigest()
def patch(source):
    if source.count(OLD_CONSTANT)!=1 or source.count(OLD_GUARD)!=1:
        raise ValueError('Exact prior eight-overlay seams required')
    return source.replace(OLD_CONSTANT,NEW_CONSTANT).replace(OLD_GUARD,NEW_GUARD)
def compose(output):
    manifest_raw=(BASE/'manifest.json').read_bytes()
    if sha(manifest_raw)!=BASE_MANIFEST:raise ValueError('Approved loader manifest changed')
    m=json.loads(manifest_raw);old=(PATCH/'isolated_relaunch.py.before').read_bytes();new=(PATCH/'isolated_relaunch.py').read_bytes()
    if sha(old)!=BEFORE_SHA or sha(new)!=AFTER_SHA or patch(old.decode()).encode()!=new:
        raise ValueError('Reviewed native integration differs from exact two-seam patch')
    sources={name:(BASE/name).read_bytes()for name in m['files']}
    for name,raw in sources.items():
        if sha(raw)!=m['files'][name]:raise ValueError('Approved loader source changed')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    for name,raw in sources.items():
        with (output/name).open('xb')as file:
            if name=='isolated_relaunch.py':raw=patch(raw.decode()).encode()
            elif name=='bootstrap_chain.py':
                needle="'isolated_relaunch','created_save_load'"
                if raw.decode().count(needle)!=1:raise ValueError('Exact private module order required')
                raw=raw.decode().replace(needle,"'isolated_relaunch','isolated_persistence','created_save_load'").encode()
            file.write(raw)
    broker=BROKER.read_bytes();worker=(PATCH/'worker.ps1').read_bytes()
    if sha(broker)!=BROKER_SHA or sha(worker)!=WORKER_SHA:
        raise ValueError('Approved private broker/native worker bytes changed')
    needle="    source=Path(__file__).with_name('worker.ps1').read_text()"
    if broker.decode().count(needle)!=1:raise ValueError('Exact native read-only extraction seam required')
    guard="""    path=Path(__file__).with_name('worker.ps1')
    if any(at.is_symlink() for at in (path,*path.parents)):raise SmokeError('Regular pinned native worker required')
    with path.open('rb')as stream:raw=stream.read(%d+1)
    if len(raw)!=%d or hashlib.sha256(raw).hexdigest()!='%s':raise SmokeError('Pinned native read-only worker changed')
    source=raw.decode('utf-8')"""%(len(worker),len(worker),WORKER_SHA)
    with (output/'isolated_persistence.py').open('xb')as file:file.write(broker.decode().replace(needle,guard).encode())
    with (output/'worker.ps1').open('xb')as file:file.write(worker)
    for name in ('save210001-selection.json','save210001-intermediary-selection.json'):
        with (output/name).open('xb')as file:file.write((BASE/name).read_bytes())
    result={**m,'parentManifestSHA256':BASE_MANIFEST,'parentFiles':m['files'],
        'files':{name:sha((output/name).read_bytes())for name in (*sources,'isolated_persistence.py','worker.ps1')},
        'overlayExtension':dict(beforeSHA256=BEFORE_SHA,afterSHA256=AFTER_SHA,exactCounts=[0,2,4,6,8,10],
            changedSeams=['overlay_constants','prepare_spec_exact_overlay_sets'],workerSourceSHA256=WORKER_SHA),
        'nativeReadBroker':dict(sourceSHA256=BROKER_SHA,changedSeams=['bounded_hash_pinned_native_worker_extraction']),
        'historicalHelpersUnchanged':True,'saveProvenanceUnchanged':True,'nativeExecuted':False}
    (output/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    return output
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    print(compose(parser.parse_args().output))

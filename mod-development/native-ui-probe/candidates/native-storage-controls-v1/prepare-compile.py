#!/usr/bin/env python3
"""Fresh official-tool bundle: exact frozen60 membership, two control substitutions."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, uuid
HERE=Path(__file__).resolve().parent
PRIOR=Path('/tmp/witcher-audit/run-preferences-copy60-20261009-v6')
CANDIDATE=Path('/tmp/witcher-audit/native-storage-controls-20261009-v3')
SOURCE_MANIFEST='53719b37b5dae6a1afaf771d7310e72353adb1101c90e3bb480b3b224a62e190'
CONTROL_PINS={'planner_checkpoint_library.ws':'ea61fa000030e4298e0156e9282c5e32e528b8739f69ab59e9eeacfeb9fa3fb4','traveler_registry_status.ws':'a4d7b9e1cd626a5d8994a400a53a7708c30e19a95ba84aeda4b0c6ba3f238b71'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def prepare(output):
    raw=(PRIOR/'native-staged-source-hashes.json').read_bytes();assert sha(raw)==SOURCE_MANIFEST
    before=json.loads(raw);assert len(before)==60
    controls={n:(CANDIDATE/n).read_bytes()for n in CONTROL_PINS}
    for n,b in controls.items():assert sha(b)==CONTROL_PINS[n]
    path=HERE.parent/'native-storage-codec-v2/prepare-wcc-bundle.py'
    spec=importlib.util.spec_from_file_location('control_wcc_roots',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    operation='native-storage-controls60-20261009-'+uuid.uuid4().hex
    output=Path(output);report=module.prepare(PRIOR,output,operation)
    after=dict(before)
    for n,b in controls.items():
        assert (PRIOR/'source'/n).read_bytes().startswith(b'\xef\xbb\xbf')
        native=b'\xef\xbb\xbf'+b;(output/'source'/n).write_bytes(native);after[n]=sha(native)
    changed=[n for n in before if after[n]!=before[n]];assert set(changed)==set(CONTROL_PINS)
    updated=(json.dumps(after,indent=2)+'\n').encode();(output/'native-staged-source-hashes.json').write_bytes(updated)
    script=(output/'compile.ps1').read_text();assert script.count(SOURCE_MANIFEST)==1
    script=script.replace(SOURCE_MANIFEST,sha(updated)).replace("-Name 'compile-run-preferences-copy60'","-Name 'compile-native-storage-controls60'")
    module.validate_runtime_roots(script,report['windowsRoot']);(output/'compile.ps1').write_text(script)
    for n,pin in after.items():assert sha((output/'source'/n).read_bytes())==pin
    report.update(sourceBytesUnchanged=False,sourceCount=60,unchangedSourceCount=58,sourceManifestSHA256=sha(updated),compileScriptSHA256=sha(script.encode()),
        substitutions={n:dict(beforeSHA256=before[n],nativeBOMSHA256=after[n],logicalSHA256=CONTROL_PINS[n])for n in changed},
        nativeCompiled=False,nativeControlRuntimeVerified=False,UIOrConfigurationIncluded=False)
    (output/'preparation.json').write_text(json.dumps(report,indent=2)+'\n')
    (output/'bundle-sha256.json').write_text(json.dumps({p.relative_to(output).as_posix():sha(p.read_bytes())for p in sorted(output.rglob('*'))if p.is_file()},indent=2)+'\n')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))

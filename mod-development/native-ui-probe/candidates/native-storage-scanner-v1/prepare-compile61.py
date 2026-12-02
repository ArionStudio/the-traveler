#!/usr/bin/env python3
"""Fresh official-tool bundle: exact frozen60 membership, two v3 scanner substitutions."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, uuid
HERE=Path(__file__).resolve().parent
PRIOR=Path('/tmp/witcher-audit/manual-insertion61-native-v1')
CANDIDATE=Path('/tmp/witcher-audit/native-storage-scanner-20261009-v1')
SOURCE_MANIFEST='f53631e4b3d56b12049d0983c55905dd5b626238eb079073b7d8704829e701a9'
CONTROL_PINS={'planner_checkpoint_library.ws':'af5dd523c3ea14280ada028a70dfb3815e002bad0d1df3976ca2578b0d1d45d7','traveler_registry_status.ws':'9dbf1c683e5e2cebe8e5db48d8d9d5fe326d73451300aef613049a683833592f'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def prepare(output):
    raw=(PRIOR/'native-staged-source-hashes.json').read_bytes();assert sha(raw)==SOURCE_MANIFEST
    before=json.loads(raw);assert len(before)==61
    controls={n:(CANDIDATE/n).read_bytes()for n in CONTROL_PINS}
    for n,b in controls.items():assert sha(b)==CONTROL_PINS[n]
    path=HERE.parent/'native-storage-codec-v2/prepare-wcc-bundle.py'
    spec=importlib.util.spec_from_file_location('control_wcc_roots',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    operation='native-storage-scanner-insertion61-20261009-'+uuid.uuid4().hex
    output=Path(output);report=module.prepare(PRIOR,output,operation)
    after=dict(before)
    for n,b in controls.items():
        assert (PRIOR/'source'/n).read_bytes().startswith(b'\xef\xbb\xbf')
        native=b'\xef\xbb\xbf'+b;(output/'source'/n).write_bytes(native);after[n]=sha(native)
    changed=[n for n in before if after[n]!=before[n]];assert set(changed)==set(CONTROL_PINS)
    updated=(json.dumps(after,indent=2)+'\n').encode();(output/'native-staged-source-hashes.json').write_bytes(updated)
    script=(output/'compile.ps1').read_text();assert script.count(SOURCE_MANIFEST)==1
    script=script.replace(SOURCE_MANIFEST,sha(updated)).replace("-Name 'compile-manual-insertion61'","-Name 'compile-native-storage-scanner-insertion61'")
    module.validate_runtime_roots(script,report['windowsRoot']);(output/'compile.ps1').write_text(script)
    for n,pin in after.items():assert sha((output/'source'/n).read_bytes())==pin
    report.update(sourceBytesUnchanged=False,sourceCount=61,unchangedSourceCount=59,sourceManifestSHA256=sha(updated),compileScriptSHA256=sha(script.encode()),
        substitutions={n:dict(beforeSHA256=before[n],nativeBOMSHA256=after[n],logicalSHA256=CONTROL_PINS[n])for n in changed},
        nativeCompiled=False,nativeControlRuntimeVerified=False,UIOrConfigurationIncluded=False)
    (output/'preparation.json').write_text(json.dumps(report,indent=2)+'\n')
    (output/'bundle-sha256.json').write_text(json.dumps({p.relative_to(output).as_posix():sha(p.read_bytes())for p in sorted(output.rglob('*'))if p.is_file()},indent=2)+'\n')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))

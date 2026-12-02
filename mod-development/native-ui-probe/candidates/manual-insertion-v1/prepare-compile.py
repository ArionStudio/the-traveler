#!/usr/bin/env python3
"""Stage exact installed controls60 plus reviewed Insert. No remote execution."""
import argparse
import hashlib
import importlib.util
import json
import uuid
from pathlib import Path

HERE=Path(__file__).resolve().parent
PRIOR=Path('/tmp/witcher-audit/native-storage-controls60-20261009-v2')
PINS={'planner_manual_insertion.ws':'d7a1bfdb1190efeb996b6758229e50c03ddc7015430110ae70c60709551a2852',
      'planner_manual_selection_bridge.ws':'73afb8ce1b9ffe17c6ee0520f6a096daff6561f844e15885a22e5523e2f4ddcd'}

def sha(data):return hashlib.sha256(data).hexdigest()

def prepare(output):
    output=Path(output)
    if not output.resolve().is_relative_to(Path('/tmp')):raise ValueError('Private output required')
    before_raw=(PRIOR/'native-staged-source-hashes.json').read_bytes()
    before=json.loads(before_raw)
    if len(before)!=60:raise ValueError('Exact installed60 source baseline required')
    sources={name:(HERE/name).read_bytes() for name in PINS}
    for name,pin in PINS.items():
        if sha(sources[name])!=pin:raise ValueError('Reviewed insertion source changed '+name)
    module_path=HERE.parent/'native-storage-codec-v2/prepare-wcc-bundle.py'
    spec=importlib.util.spec_from_file_location('insert_native_roots',module_path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    operation='manual-insertion61-20261009-'+uuid.uuid4().hex
    report=module.prepare(PRIOR,output,operation)
    after=dict(before)
    if 'planner_manual_insertion.ws' in before or 'planner_manual_selection_bridge.ws' not in before:
        raise ValueError('Unexpected baseline insertion membership')
    for name,data in sources.items():
        native=b'\xef\xbb\xbf'+data.removeprefix(b'\xef\xbb\xbf')
        (output/'source'/name).write_bytes(native);after[name]=sha(native)
    assert len(after)==61
    assert {name for name in before if after[name]!=before[name]}=={'planner_manual_selection_bridge.ws'}
    manifest=(json.dumps(after,indent=2)+'\n').encode()
    (output/'native-staged-source-hashes.json').write_bytes(manifest)
    script=(output/'compile.ps1').read_text()
    assert script.count(sha(before_raw))==1 and script.count(' -ne 60')==2
    old_name="-Name 'compile-native-storage-controls60'"
    assert script.count(old_name)==1
    script=script.replace(sha(before_raw),sha(manifest),1).replace(' -ne 60',' -ne 61').replace(old_name,"-Name 'compile-manual-insertion61'",1)
    module.validate_runtime_roots(script,report['windowsRoot']);(output/'compile.ps1').write_text(script)
    for name,pin in after.items():assert sha((output/'source'/name).read_bytes())==pin
    report.update(sourceBytesUnchanged=False,sourceCount=61,unchangedInstalledSources=59,
                  sourceManifestSHA256=sha(manifest),compileScriptSHA256=sha(script.encode()),
                  added=['planner_manual_insertion.ws'],replaced=['planner_manual_selection_bridge.ws'],
                  reviewedLogicalSourceHashes=PINS,UIOrConfigIncluded=False,nativeCompiled=False)
    (output/'preparation.json').write_text(json.dumps(report,indent=2)+'\n')
    (output/'bundle-sha256.json').write_text(json.dumps({p.relative_to(output).as_posix():sha(p.read_bytes())for p in sorted(output.rglob('*'))if p.is_file()},indent=2)+'\n')
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    print(json.dumps(prepare(parser.parse_args().output),indent=2))

#!/usr/bin/env python3
"""Prepare a separate product-only native compile; no Windows operation."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, shutil, uuid


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(template, product, output):
    parent=json.loads((template/'bundle-sha256.json').read_text())
    if any(sha(template/name)!=pin for name,pin in parent.items()):
        raise ValueError('Pinned native compile template changed')
    pins=json.loads((product/'native-staged-source-hashes.json').read_text())
    prep=json.loads((product/'preparation.json').read_text())
    if len(pins)!=52 or prep['sourceCount']!=52 or prep['nativeCompiled'] is not False:
        raise ValueError('Prepared product-only 52-source candidate required')
    if set(p.name for p in (product/'source').iterdir())!=set(pins):
        raise ValueError('Exact product source membership required')
    if any((product/'source'/name).is_symlink() or sha(product/'source'/name)!=pin for name,pin in pins.items()):
        raise ValueError('Pinned product source changed')
    if output.exists():raise ValueError('Fresh product compile output required')
    helper=Path(__file__).parent/'candidates/native-storage-codec-v2/prepare-wcc-bundle.py'
    spec=importlib.util.spec_from_file_location('native_compile_roots',helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    operation='combined72-product-'+uuid.uuid4().hex
    root=module.PREFIX+operation
    previous=json.loads((template/'preparation.json').read_text())
    runner=module.replace_root((template/'run-tool.ps1').read_text(),root)
    script=module.replace_root((template/'compile.ps1').read_text(),root)
    replacements={sha(template/'run-tool.ps1'):hashlib.sha256(runner.encode()).hexdigest(),
                  sha(template/'native-staged-source-hashes.json'):sha(product/'native-staged-source-hashes.json'),
                  "-Name 'compile-combined71'":"-Name 'compile-combined72'"}
    for before,after in replacements.items():
        if script.count(before)!=1:raise ValueError('Exact compile template seam required')
        script=script.replace(before,after)
    if script.count(' -ne 69')!=2:raise ValueError('Both compile source-count checks required')
    script=script.replace(' -ne 69',' -ne 52')
    module.validate_runtime_roots(script,root);module.validate_runtime_roots(runner,root)
    output.mkdir(parents=True,mode=0o700)
    shutil.copytree(product/'source',output/'source')
    shutil.copyfile(product/'native-staged-source-hashes.json',output/'native-staged-source-hashes.json')
    (output/'run-tool.ps1').write_text(runner)
    (output/'compile.ps1').write_text(script)
    invocation={'command':'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File '+root+'/compile.ps1'}
    (output/'invocation.json').write_text(json.dumps(invocation,indent=2)+'\n')
    report=dict(schemaVersion=1,operation=operation,windowsRoot=root,candidateVersion=72,
                sourceCount=52,sourceManifestSHA256=sha(output/'native-staged-source-hashes.json'),
                wccPath=previous['wccPath'],wccSHA256=previous['wccSHA256'],
                runnerSHA256=sha(output/'run-tool.ps1'),compileScriptSHA256=sha(output/'compile.ps1'),
                template=str(template),productSources=str(product),
                nativeExecuted=False,installed=False,releaseComplete=False,
                consoleTestCommandsIncluded=False,sourceBytesUnchanged=True)
    (output/'preparation.json').write_text(json.dumps(report,indent=2)+'\n')
    (output/'bundle-sha256.json').write_text(json.dumps({p.relative_to(output).as_posix():sha(p) for p in sorted(output.rglob('*')) if p.is_file()},indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('template','product','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(json.dumps(prepare(a.template,a.product,a.out),indent=2))

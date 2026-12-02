#!/usr/bin/env python3
"""Preserve a pinned native bundle and add saved-stop minimap publication."""
from pathlib import Path
import argparse,hashlib,json,shutil,uuid
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):p.write_text(json.dumps(value,indent=2)+'\n')
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    base=a.baseline;out=a.output
    if out.exists():raise ValueError('New output directory required')
    pins=json.loads((base/'native-staged-source-hashes.json').read_text())
    assert {p.name for p in (base/'source').glob('*.ws')}==set(pins)
    assert all(sha(base/'source'/name)==digest for name,digest in pins.items())
    prior=json.loads((base/'preparation.json').read_text())
    assert sha(base/'run-tool.ps1')==prior['runnerSHA256'] and sha(base/'compile.ps1')==prior['compileScriptSHA256']
    out.mkdir(parents=True);shutil.copytree(base/'source',out/'source')
    replacements={
      'planner_minimap_guidance.ws':HERE/'source/planner_minimap_guidance.ws',
      'planner_ground_lookahead.ws':HERE/'candidates/ground-lookahead-v1/planner_ground_lookahead.ws',
      'planner_minimap_lookahead.ws':HERE/'source/planner_minimap_lookahead.ws'}
    for name,path in replacements.items():
        (out/'source'/name).write_text(path.read_text(encoding='utf-8-sig'),encoding='utf-8-sig')
    current={p.name:sha(p) for p in sorted((out/'source').glob('*.ws'))}
    assert set(current)-set(pins)=={'planner_minimap_lookahead.ws'}
    assert {n for n in pins if pins[n]!=current[n]}=={'planner_minimap_guidance.ws','planner_ground_lookahead.ws'}
    write(out/'native-staged-source-hashes.json',current)
    operation='combined68-minimap-'+uuid.uuid4().hex;remote='C:/WitcherMod/verification/'+operation
    runner=(base/'run-tool.ps1').read_bytes().replace(prior['windowsRoot'].encode(),remote.encode());(out/'run-tool.ps1').write_bytes(runner)
    script=(base/'compile.ps1').read_bytes()
    for old,new in [(prior['windowsRoot'],remote),(prior['runnerSHA256'],sha(out/'run-tool.ps1')),(prior['sourceManifestSHA256'],sha(out/'native-staged-source-hashes.json')),("-Name 'compile-combined67'","-Name 'compile-combined68'"),("-ne 66","-ne 67")]:
        assert old.encode() in script;script=script.replace(old.encode(),new.encode())
    (out/'compile.ps1').write_bytes(script)
    result=dict(schemaVersion=1,operation=operation,windowsRoot=remote,base=str(base),candidateVersion=68,sourceCount=len(current),sourceManifestSHA256=sha(out/'native-staged-source-hashes.json'),runnerSHA256=sha(out/'run-tool.ps1'),compileScriptSHA256=sha(out/'compile.ps1'),wccPath=prior['wccPath'],wccSHA256=prior['wccSHA256'],changedSource=list(replacements),preservedSourceFiles=len(pins)-2,nativeExecuted=False)
    write(out/'preparation.json',result)
    write(out/'invocation.json',dict(command='powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File '+remote+'/compile.ps1',preparation=result,desktopInput=False))
    write(out/'bundle-sha256.json',{p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()})
    print(json.dumps(result))
if __name__=='__main__':main()

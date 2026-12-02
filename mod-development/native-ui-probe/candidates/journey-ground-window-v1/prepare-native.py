#!/usr/bin/env python3
"""Prepare the declaration-only repair of the reviewed combined native bundle.

No Windows IO. WCC must still compile the new immutable output separately.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PROBE=HERE.parents[1]
REPAIRS={
    'planner_ground_lookahead.ws': PROBE/'candidates/ground-lookahead-v1/planner_ground_lookahead.ws',
    'planner_journey_ground_window.ws': HERE/'planner_journey_ground_window.ws',
}
EXPECTED_ARTIFACTS={
    'MapMenu.as':'a42f4786df8dca9411c421a0da1542ddda0f1873a8f8c8e45f1fd9e205b58e3b',
    'panel_worldmap.candidate.swf':'e51669defab0eb5ee56589fae43f746d65d906a76e45665c73a48a000269593c',
    'panel_ingamemenu.candidate.swf':'1d5d3089db6e293f49ca3f7c9537298e42f47946d35f8ea5749d55212655e5ca',
}
FIELD=re.compile(r'(?m)^(@addField\(\w+\))\s*\n((?:private |protected |public )?var )([^:;]+)(\s*:[^;]+;)')

def sha(data):return hashlib.sha256(data).hexdigest()
def json_write(path,data):path.write_text(json.dumps(data,indent=2)+'\n')

def split_added_fields(source):
    def split(match):
        names=[name.strip() for name in match[3].split(',')]
        if any(not re.fullmatch(r'\w+',name) for name in names):raise ValueError('Invalid field identifier')
        if len(names)==1:return match[0]
        return '\n'.join(match[1]+'\n'+match[2]+name+' '+match[4].lstrip() for name in names)
    return FIELD.sub(split,source)

def audit_added_fields(source,label='<source>'):
    """WCC patch @addField grammar allows one field per annotation.

    Grouped local/struct declarations are a different production and remain
    unchanged. The JS syntax-lowering tests do not enforce this patch grammar.
    """
    count=0
    for annotation in re.finditer(r'(?m)^@addField\([^\n]+\)',source):
        declaration=source[annotation.end():].split(';',1)[0]
        if not re.fullmatch(r'\s*(?:(?:private|protected|public|saved)\s+)*var\s+[A-Za-z_]\w*\s*:[^;]+',declaration):
            line=source.count('\n',0,annotation.end())+2
            raise ValueError(f'{label}:{line}: @addField requires exactly one named declaration')
        count+=1
    return count

def prepare(baseline,out):
    baseline=baseline.resolve();out=out.resolve()
    if out.exists():raise ValueError('New immutable output directory required')
    pins=json.loads((baseline/'native-staged-source-hashes.json').read_text())
    sources={p.name:p.read_bytes() for p in (baseline/'source').glob('*.ws')}
    if len(sources)!=54 or set(sources)!=set(pins):raise ValueError('Exact 54-source baseline required')
    if any(sha(data)!=pins[name] for name,data in sources.items()):raise ValueError('Baseline native manifest mismatch')
    for name,expected in EXPECTED_ARTIFACTS.items():
        if sha((baseline/name).read_bytes())!=expected:raise ValueError('Reviewed artifact changed: '+name)
    replacements={};counts={}
    for name,path in REPAIRS.items():
        expected=split_added_fields(sources[name].decode('utf-8-sig')).encode('utf-8-sig')
        actual=path.read_text(encoding='utf-8-sig').encode('utf-8-sig')
        if actual!=expected or actual==sources[name]:raise ValueError('Expected declaration-only repair: '+name)
        replacements[name]=actual
    for name,data in sources.items():counts[name]=audit_added_fields(replacements.get(name,data).decode('utf-8-sig'),name)
    # All validation happens before output creation. Partial test outputs remain
    # distinct and cannot be confused with a successful report/manifest.
    shutil.copytree(baseline,out)
    for name in ('report.json','package-sha256.json','native-staged-source-hashes.json','README.md'):
        (out/name).chmod(0o644)
    for name in replacements:(out/'source'/name).chmod(0o644)
    history=out/'declaration-repair-evidence';history.mkdir()
    for name in ('report.json','package-sha256.json','native-staged-source-hashes.json','README.md'):
        shutil.copy2(baseline/name,history/('prior-'+name))
    for name,data in replacements.items():(out/'source'/name).write_bytes(data)
    staged={p.name:sha(p.read_bytes()) for p in sorted((out/'source').glob('*.ws'))}
    json_write(out/'native-staged-source-hashes.json',staged)
    checks=[(HERE/'test-native-preparation.py',[]),(PROBE/'test-ground-lookahead.py',['--mutations']),
            (HERE/'test-window.py',['--mutations'])]
    for script,args in checks:
        run=subprocess.run([sys.executable,str(script),*args],capture_output=True,text=True)
        (history/(script.stem+'.log')).write_text(run.stdout+run.stderr)
        if run.returncode:raise RuntimeError('Preparation regression failed: '+str(script))
    changed={'source/'+name for name in replacements}|{'report.json','package-sha256.json','native-staged-source-hashes.json','README.md'}
    preserved=[]
    for path in baseline.rglob('*'):
        if path.is_file() and str(path.relative_to(baseline)) not in changed:
            relative=str(path.relative_to(baseline))
            if path.read_bytes()!=(out/relative).read_bytes():raise ValueError('Unexpected artifact change: '+relative)
            preserved.append(relative)
    for path in [Path(__file__),HERE/'test-native-preparation.py',*REPAIRS.values()]:
        shutil.copy2(path,history/path.name)
    report={'schemaVersion':1,'kind':'journey-window-addfield-declaration-repair','status':'linux-prepared-native-compile-pending',
        'baseline':str(baseline),'baselineReportSHA256':sha((baseline/'report.json').read_bytes()),
        'sourceCount':54,'unchangedNativeSources':52,'changedNativeSources':{
            name:{'before':pins[name],'after':staged[name]} for name in replacements},
        'change':'Split four grouped @addField declarations into twelve separately annotated fields; function bodies unchanged.',
        'addedFieldDeclarationsChecked':sum(counts.values()),'preservedFiles':preserved,'preservedArtifacts':EXPECTED_ARTIFACTS,
        'sourceManifestSHA256':sha((out/'native-staged-source-hashes.json').read_bytes()),
        'checks':{'preparationRegressionCases':4,'lookaheadLog':'declaration-repair-evidence/test-ground-lookahead.log','windowLog':'declaration-repair-evidence/test-window.log'},
        'nativeCompileVerified':False,'nativeImportVerified':False,'runtimeVerified':False,'windowsOperations':False,
        'remaining':['Compile all 54 scripts with WCC into a new output directory.','Preserve reviewed map/menu/preset artifacts; native import/install need fresh live baseline checks.','Run the existing journey-window and cache acceptance cases.']}
    (out/'README.md').write_text('# Journey window declaration repair\n\nThe native WCC attempt rejected grouped `@addField` declarations at old lookahead line 53 and window line 18. This package splits all four affected groups, with one annotation per field. It changes two native source files; the other 52 sources and all reviewed Map, menu and preset artifacts retain their exact bytes. Function bodies are unchanged.\n\nLinux source/pipeline checks pass. Native compilation, import/install and runtime acceptance remain pending. Use a new WCC output directory; do not reuse failed outputs. Prior reports and manifests are retained in `declaration-repair-evidence`.\n')
    json_write(out/'report.json',report)
    files={str(p.relative_to(out)):{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size} for p in sorted(out.rglob('*')) if p.is_file() and p.name!='package-sha256.json'}
    json_write(out/'package-sha256.json',{'schemaVersion':1,'files':files})
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--baseline',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(prepare(args.baseline,args.output),indent=2))
if __name__=='__main__':main()

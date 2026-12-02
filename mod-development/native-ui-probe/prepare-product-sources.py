#!/usr/bin/env python3
"""Export pinned product WS sources without the isolated verification commands."""
from pathlib import Path
import argparse, hashlib, json, re

VERIFY_ONLY = {'traveler_'+name+'.ws' for name in (
    'authored_path','checkpoint_probe','isolated_persistence','journal_catalogue_probe',
    'manual_selection_probe','objective_endpoints_probe','objective_follow_probe',
    'registry_status','route_policy_probe','selected_endpoint_probe','test_map_lifecycle',
    'test_session','world_trail_trial','input_state','checkpoint_snapshot','ground_surface','local_route'
)} | {'planner_decision_diagnostic.ws'}


def code_mask(text):
    # Preserve positions and newlines while removing comments and string/name
    # literals. Braces inside diagnostics must never terminate a function.
    pattern=r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''
    return re.sub(pattern,lambda m:''.join('\n' if c=='\n' else ' ' for c in m[0]),text)


def body_span(text, declaration):
    mask=code_mask(text);matches=list(re.finditer(declaration,mask))
    if len(matches)!=1:raise ValueError('Expected unique exact function declaration')
    match=matches[0]
    start=mask.find('{',match.end());depth=0
    if start<0:raise ValueError('Missing function body')
    if ';' in mask[match.end():start]:raise ValueError('Function declaration has no body')
    for index in range(start,len(mask)):
        if mask[index]=='{':depth+=1
        elif mask[index]=='}':
            depth-=1
            if depth==0:return match.start(),index+1
    raise ValueError('Unterminated function')


def strip_exec(text):
    removed=[]
    while True:
        match=re.search(r'\bexec\s+function\s+(\w+)\s*\(',code_mask(text))
        if not match:return text,removed
        a,b=body_span(text,r'\bexec\s+function\s+'+re.escape(match[1])+r'\s*\(')
        removed.append(match[1]);text=text[:a]+text[b:]


def prepare(base,output):
    sha=lambda raw:hashlib.sha256(raw).hexdigest()
    pins=json.loads((base/'native-staged-source-hashes.json').read_text())
    if len(pins)!=69 or not VERIFY_ONLY.issubset(pins):raise ValueError('Exact integrated 69-source input required')
    if any(not re.fullmatch(r'[a-z][a-z0-9_]*\.ws',name) for name in pins):raise ValueError('Flat native source names required')
    if any((base/'source'/name).is_symlink() or sha((base/'source'/name).read_bytes())!=digest for name,digest in pins.items()):
        raise ValueError('Pinned integrated source changed')
    if output.exists():raise ValueError('Fresh product-source output required')
    texts={name:(base/'source'/name).read_text(encoding='utf-8-sig') for name in pins}
    probe=texts['traveler_manual_selection_probe.ws']
    a,b=body_span(probe,r'\bfunction\s+traveler_manual_selection_find_map\s*\(')
    helper='// Product native-map context lookup. No test commands or game-state writes.\n'+probe[a:b]+'\n'
    result={};removed={}
    for name,text in texts.items():
        if name in VERIFY_ONLY:continue
        clean,commands=strip_exec(text);result[name]=clean
        if commands:removed[name]=commands
    result['planner_native_context.ws']=helper
    definitions={}
    for name,text in texts.items():
        for symbol in re.findall(r'\b(?:function|event|struct|class|enum)\s+(\w+)',code_mask(text)):
            definitions.setdefault(symbol,set()).add(name)
    forbidden={symbol for symbol,files in definitions.items() if files.issubset(VERIFY_ONLY)}-{'traveler_manual_selection_find_map'}
    forbidden.update(command for commands in removed.values() for command in commands)
    for name,text in result.items():
        mask=code_mask(text)
        for symbol in forbidden:
            if re.search(r'\b'+re.escape(symbol)+r'\b',mask):raise ValueError('Product depends on verification symbol: '+name+':'+symbol)
        if re.search(r'\bexec\s+function\b',mask):raise ValueError('Console command retained')
    output.mkdir(parents=True,mode=0o700);(output/'source').mkdir()
    identical=[]
    for name,text in result.items():
        if name in texts:
            raw=(base/'source'/name).read_bytes()
            if text==texts[name]:
                cooked=raw;identical.append(name)
            else:
                cooked=text.encode('utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8')
        else:cooked=text.encode('utf-8-sig')
        (output/'source'/name).write_bytes(cooked)
    source_pins={name:sha((output/'source'/name).read_bytes()) for name in sorted(result)}
    report={'schemaVersion':1,'parent':str(base),'parentSourceManifestSHA256':sha((base/'native-staged-source-hashes.json').read_bytes()),
            'sourceCount':len(result),'excludedFiles':sorted(VERIFY_ONLY),'removedCommands':removed,
            'movedPureHelper':'traveler_manual_selection_find_map','verificationDependenciesRemaining':[],
            'retainedFilesByteIdentical':sorted(identical),
            'nativeCompiled':False,'installed':False,'releaseComplete':False}
    (output/'native-staged-source-hashes.json').write_text(json.dumps(source_pins,indent=2)+'\n')
    (output/'preparation.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    print(json.dumps(prepare(a.base,a.out),indent=2))

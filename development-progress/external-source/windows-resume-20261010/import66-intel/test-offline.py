from pathlib import Path
import ast, hashlib, json, types
B=Path(__file__).resolve().parent
prep=json.loads((B/'preparation.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
check('helper exact bytes',sha(B/'run-owned-tool.expected.ps1')==prep['expectedHelperSHA256'])
check('WCC exact bytes',sha(B.parent/'wcc_lite.exe')==prep['expectedWccSHA256'])
base=json.loads((B/'expected-protected-before.json').read_text())
original=json.loads((B.parent/'protected-five-before.json').read_text())
check('original three pins retained',all(base[k]==v for k,v in original.items() if '/project/the_traveler/' in k))
for kind,op in prep['operations'].items():
    path=B/kind/'import-candidate.py'
    source=path.read_text()
    ast.parse(source)
    m=types.ModuleType(kind);m.__file__=str(path)
    exec(compile(source,str(path),'exec'),m.__dict__)
    check(kind+' script pin',sha(path)==op['scriptSHA256'])
    check(kind+' source pin',sha(B/kind/('panel_'+kind+'.candidate.swf'))==op['sourceSHA256'])
    check(kind+' fresh operation',not (B/kind/'native-import-plan.json').exists())
    check(kind+' baseline shape',m.protected_baseline(B/'expected-protected-before.json')==base and len(base)==5)
    check(kind+' Intel only','-useGpuByVendorId=3' in source and '-forcedeterminism' not in source)
    check(kind+' timeout and exit gate','-TimeoutMs 60000' in source and "receipt['Status'] != 'exited' or receipt['ExitCode'] != 0" in source)
    check(kind+' guards before plan',max(source.index('if ps("@(Get-Process -Name editor'),source.index("if ps('(Get-FileHash -LiteralPath '+quote(HELPER)"),source.index("if ps('(Get-FileHash -LiteralPath '+quote(WCC)"))<source.index("with plan_path.open('x')"))
    check(kind+' before/after protected checks','if before != expected_protected:' in source and 'if after != before:' in source)
    try:m.main(['--protected-baseline',str(B/'expected-protected-before.json'),'--not-after','2000-01-01T00:00:00Z'])
    except RuntimeError as e:check(kind+' expired cutoff offline rejection','Operational batch deadline reached' in str(e))
    else:raise AssertionError('expired accepted')
    try:m.ps('not executed')
    except RuntimeError as e:check(kind+' no remote bound','Remote transport is not bound' in str(e))
    else:raise AssertionError('remote bound')
report={'passed':True,'checks':checks,'windowsCalls':False,'scriptsChanged':False,'officialImportSuccess':False}
(B/'offline-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'checks':len(checks),'windowsCalls':False}))

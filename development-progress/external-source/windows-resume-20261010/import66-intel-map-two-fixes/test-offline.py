from pathlib import Path
import hashlib,json,types
B=Path(__file__).resolve().parent;P=json.loads((B/'preparation.json').read_text());old=B.parent/'import66-intel';checks=[]
def check(name,ok):
 assert ok,name
 checks.append(name)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=B/'worldmap/import-candidate.py';s=p.read_text();m=types.ModuleType('candidate');m.__file__=str(p);exec(compile(s,str(p),'exec'),m.__dict__)
oldp=old/'worldmap/import-candidate.py';olds=oldp.read_text();o=types.ModuleType('old');o.__file__=str(oldp);exec(compile(olds,str(oldp),'exec'),o.__dict__)
check('exact declared source diff only',s.replace(m.NAME,o.NAME).replace(m.EXPECTED_SOURCE_SHA256,o.EXPECTED_SOURCE_SHA256)==olds)
check('script pin',sha(p)==P['scriptSHA256'])
check('source matches frozen manifest',sha(B/'worldmap/panel_worldmap.candidate.swf')==P['sourceSHA256']==json.loads((Path(P['sourcePackage'])/'package-sha256.json').read_text())['panel_worldmap.candidate.swf'])
check('manifest pin',sha(Path(P['sourcePackage'])/'package-sha256.json')==P['sourceManifestSHA256'])
check('protected five unchanged',m.protected_baseline(B/'expected-protected-before.json')==o.protected_baseline(old/'expected-protected-before.json')==P['expectedProtectedBefore'] and len(m.PROTECTED)==5)
check('protected baseline pin',sha(B/'expected-protected-before.json')==P['protectedBaselineSHA256'])
check('helper pinned',sha(B/'run-owned-tool.expected.ps1')==m.EXPECTED_HELPER_SHA256==P['helperSHA256'])
check('WCC pinned',sha(B.parent/'wcc_lite.exe')==m.EXPECTED_WCC_SHA256==P['wccSHA256'])
check('menu unchanged',sha(Path(P['menuScriptUnchanged']['path']))==P['menuScriptUnchanged']['sha256'])
check('fresh isolated map target',m.NAME!=o.NAME and m.OUTPUT==m.REMOTE+'/outputs/panel_worldmap.redswf' and not (B/'worldmap/native-import-plan.json').exists())
check('Intel only','-useGpuByVendorId=3' in s and '-forcedeterminism' not in s)
check('60 second timeout','-TimeoutMs 60000' in s)
check('normal exit0 remains required',"receipt['Status'] != 'exited' or receipt['ExitCode'] != 0" in s)
try:m.main(['--protected-baseline',str(B/'expected-protected-before.json'),'--not-after','2000-01-01T00:00:00Z'])
except RuntimeError as e:check('expired deadline before remote binding','Operational batch deadline reached' in str(e))
else:raise AssertionError('expired accepted')
try:m.ps('not executed')
except RuntimeError as e:check('remote not bound','Remote transport is not bound' in str(e))
else:raise AssertionError('remote bound')
report={'passed':True,'checks':checks,'WindowsOperationsPerformed':False,'officialImportExecuted':False,'nativeRuntimeVerified':False}
(B/'offline-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'checks':len(checks)}))

from pathlib import Path
import importlib.util,json,sys
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('pair',HERE/'prepare.py');D=importlib.util.module_from_spec(s);s.loader.exec_module(D)
def reject(fn):
 try:fn()
 except (ValueError,RuntimeError):return
 raise AssertionError('Expected rejection')
r=D.P.read(D.REVIEW/'menu-report.json');D.forensic(r);cases=['Exact menu forensic report accepted']
for key,value in [('kind','worldmap'),('allOrderedABCsExact',False),('textureReferencesComplete',False),('sourceSWFSHA256','0'*64),('priorNativeSHA256','0'*64),('failedImportStatus','exited'),('productionEligible',True)]:reject(lambda:D.forensic({**r,key:value}));cases.append('Reject altered menu '+key)
m,p=D.build();assert len(m['files'])==17;assert sum(x['expectNew']for x in m['files'])==5;assert m['diagnosticOnly']is True and m['productionEligible']is False and m['officialImportSucceeded']is False;assert len(m['failedImportReceipts'])==2 and all(x['exitCode']==-1 for x in m['failedImportReceipts']);cases.append('Full17-row diagnostic-only manifest retains both failed receipts and5 new native modules')
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner');import deploy;assert len(deploy.validate_manifest(m))==17;cases.append('Exact source/before hashes pass clone installer validation')
assert D.P.sha(D.D.OFFICIAL)==D.P.read(D.ROOT/'import66-deterministic/preparation.json')['offlineValidationPins']['prepare-deployment.py'];cases.append('Official preparer unchanged')
report={'offlineCases':len(cases),'cases':cases,'WindowsOperationsPerformed':False};(HERE/'offline-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

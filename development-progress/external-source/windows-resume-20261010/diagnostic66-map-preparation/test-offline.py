from pathlib import Path
import copy,importlib.util,json,sys
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('diagnostic',HERE/'prepare.py');D=importlib.util.module_from_spec(s);s.loader.exec_module(D)
cases=[]
def rejected(fn):
 try:fn()
 except (ValueError,RuntimeError):return
 raise AssertionError('Expected rejection')
report=D.P.read(D.REVIEW/'report.json');D.forensic(report);cases.append('Pinned forensic report accepted')
for field,value in [('allEightABCTagsByteExact',False),('gfxTextureReferencesComplete',False),('sourceSWFSHA256','0'*64),('redswfSHA256','0'*64),('gfxSHA256','0'*64),('deploymentEligible',True),('timeoutReceiptStatus','exited')]:
 rejected(lambda:D.forensic({**report,field:value}));cases.append('Reject altered forensic '+field)
r=D.P.read(D.ROOT/'compile66-v5/logs/compile-combined66-receipt.json');i=D.P.read(D.ROOT/'compile66-v5/invocation.json');rejected(lambda:D.P.validate_compile({**r,'ExitCode':1},i,D.NATIVE_SHA));cases.append('Reject failed native compile')
m,p=D.build();assert m['diagnosticOnly']is True and m['productionEligible']is False and m['officialImportSucceeded']is False;assert m['timeoutReceiptExitCode']==-1;assert len(m['files'])==16;assert not any(x['path']==D.P.ASSETS['ingamemenu']for x in m['files']);cases.append('Concrete diagnostic-only16-row manifest retains Menu61 and timeout state')
sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner');import deploy;assert len(deploy.validate_manifest(m))==16;cases.append('Clone installer validates exact source and before hashes')
old=D.P.read(D.ROOT/'import66-deterministic/preparation.json')['offlineValidationPins']['prepare-deployment.py'];assert D.P.sha(D.OFFICIAL)==old;cases.append('Official deployment preparer remains byte unchanged')
result={'offlineCases':len(cases),'cases':cases,'WindowsOperationsPerformed':False};(HERE/'offline-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

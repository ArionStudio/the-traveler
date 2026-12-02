from pathlib import Path
import datetime,hashlib,importlib.util,json,tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
def load(path):
 spec=importlib.util.spec_from_file_location('offline_'+path.parent.name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def rejects(fn):
 try:fn()
 except (ValueError,RuntimeError):return
 raise AssertionError('Expected rejection')
def run():
 c=load(HERE/'import-candidate.py');prep=json.loads((HERE/'preparation.json').read_text());cases=[]
 assert c.sha(HERE/'panel_worldmap.candidate.swf')==prep['sourceSHA256']=='3f6d90cbe25316ea9c666027e74bf2f178bedf24d53d0dbbef2d6a42283ba5e7';cases.append('Exact previously installed61 SWF pin')
 protected=c.protected_baseline(ROOT/'protected-five-before.json');assert len(protected)==5;cases.append('Exact protected-five baseline')
 rejects(lambda:c.main(['--protected-baseline',str(ROOT/'protected-five-before.json'),'--not-after','2000-01-01T00:00:00Z']));cases.append('Expired deadline rejects before remote binding')
 near=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=120)).isoformat();rejects(lambda:c.main(['--protected-baseline',str(ROOT/'protected-five-before.json'),'--not-after',near]));cases.append('Full180 seconds reserved before any remote binding')
 source=(HERE/'import-candidate.py').read_text();assert '-TimeoutMs 180000' in source and "'diagnosticOnly': True" in source and "'deploymentEligible': False" in source;cases.append('180-second diagnostic-only operation')
 with tempfile.TemporaryDirectory(prefix='offline-',dir=HERE) as tmp:
  imports=Path(tmp);(imports/'worldmap').mkdir();(imports/'worldmap/native-import-evidence.json').write_text(json.dumps({'operation':c.NAME,'sourceSHA256':c.EXPECTED_SOURCE_SHA256,'diagnosticOnly':True,'deploymentEligible':False}))
  for batch in ['import66','import66-v2']:
   d=load(ROOT/batch/'prepare-deployment.py');contracts={kind:d.load(ROOT/batch/kind/'import-candidate.py') for kind in d.ASSETS};rejects(lambda:d.verify_import('worldmap',imports,protected,contracts))
 cases.append('Both combined66 deployment helpers reject control operation')
 result={'cases':cases,'passed':len(cases),'WindowsOperationsPerformed':False};(HERE/'offline-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run()

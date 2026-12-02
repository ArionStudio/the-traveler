from pathlib import Path
import hashlib,json
BASE=Path('/tmp/witcher-audit/created-save-chain-20261009-v4');HERE=Path(__file__).resolve().parent
BASE_SHA='47410dbf8e7a23836844025ff1e88281827611cfc9e2bd4f090d40d3143a0eca'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def compose(out):
 if sha((BASE/'manifest.json').read_bytes())!=BASE_SHA:raise ValueError('Exact approved chain v4 manifest required')
 manifest=json.loads((BASE/'manifest.json').read_text());inputs={name:(BASE/name).read_bytes()for name in manifest['files']}
 for name,raw in inputs.items():
  if sha(raw)!=manifest['files'][name]:raise ValueError('Pinned chain v4 source changed')
 out=Path(out);out.mkdir(parents=True,exist_ok=False)
 for name,raw in inputs.items():(out/name).write_bytes(raw)
 selected=inputs['created_save_load.py'].decode()+'\nfrom created_save_operation import context as _context,load_target\n'
 (out/'created_save_load.py').write_text(selected)
 chain=inputs['created_save_chain.py'].decode();before='def validate_selection(value,m,spec,current):'
 assert chain.count(before)==1;chain=chain.replace(before,'def validate_selection(value,m,spec,current,*,operation=None):')
 before='    prior,closed,close_result,target,prior_spec=_history(value,m)';assert chain.count(before)==1
 chain=chain.replace(before,"    if operation is None:\n        history=_history(value,m)\n    else:\n        from created_save_operation import HistorySnapshot\n        if type(operation)is not HistorySnapshot:raise ValueError('Exact validated historical operation required')\n        history=operation.verify(value,m)\n    prior,closed,close_result,target,prior_spec=history")
 (out/'created_save_chain.py').write_text(chain)
 (out/'created_save_operation.py').write_bytes((HERE/'created_save_operation.py').read_bytes())
 # Import/cache modules are private additions; keep all original six bootstrap
 # checks plus one additional pinned module before importing the coordinator.
 bootstrap=inputs['bootstrap_chain.py'].decode();bootstrap=bootstrap.replace("'created_save_loader','isolated_cold_prepare'","'created_save_loader','created_save_operation','isolated_cold_prepare'")
 (out/'bootstrap_chain.py').write_text(bootstrap)
 for f in out.glob('*.py'):compile(f.read_text(),str(f),'exec')
 result=dict(sourceBaseline=manifest['files'],sourceManifestSHA256=sha((BASE/'manifest.json').read_bytes()),files={f.name:sha(f.read_bytes())for f in sorted(out.glob('*.py'))},nativeExecuted=False,runningPackageChanged=False)
 (out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n');return out
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);print(compose(p.parse_args().output))

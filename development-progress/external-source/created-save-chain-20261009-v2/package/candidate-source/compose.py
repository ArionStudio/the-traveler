"""Pinned, private v3 selected-loader + exact eight-overlay relaunch composition."""
from pathlib import Path
import ast,hashlib,json,shutil
HERE=Path(__file__).resolve().parent
V3=Path('/tmp/witcher-audit/created-save-cold-load-20261009-v3')
EIGHT=Path('/tmp/witcher-audit/branch-plans-eight-overlays-v1/isolated_relaunch.py')
PINS={'created_save_load.py':'c7d218566b4f60309832303726db41bf2fb1c4952b37c9210b4564ca552effdd','created_save_loader.py':'37a6f1df92108ef5b7cae2471758a9524f7a25d9861b460213f74646ff4ebc50','isolated_cold_prepare.py':'63d5e9343f7dafd707943375f82c4272b96a014d74c5070d9c9d2239173fa3bc','lifecycle.py':'76e37de1c534e56337f97b93e526b15c2e329f09e40995dc42afd71dab6ea939'}
EIGHT_SHA='49784f6b5302e297bf3a36b2630964b5704864cd8f516d1253cc684ad9f6cede'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def compose(out):
    inputs={name:(V3/name).read_bytes()for name in PINS}
    for name,raw in inputs.items():
        if sha(raw)!=PINS[name]:raise ValueError('Frozen v3 input mismatch: '+name)
    relaunch=EIGHT.read_text()
    if sha(EIGHT.read_bytes())!=EIGHT_SHA:raise ValueError('Frozen eight-overlay relaunch mismatch')
    tree=ast.parse(relaunch);method=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='_relaunch_attachment')
    body=''.join(relaunch.splitlines(keepends=True)[method.lineno-1:method.end_lineno])
    historical=body.replace('def _relaunch_attachment(evidence_dir,m,spec,owner,proof,profile_observation):','def validate_recorded_relaunch_attachment(m,spec,owner,proof,profile_observation,binding,stored):')
    historical=historical.replace("    directory=Path(evidence_dir)\n    binding,_=bootstrap.bounded_json(directory/'isolated-relaunch-attachment.json')\n    stored,_=bootstrap.bounded_json(directory/'session.json')\n",'')
    historical=historical.replace('    return directory,stored,binding','    return stored,binding')
    assert historical!=body and 'bounded_json'not in historical
    relaunch+='\n\n'+historical+'\n'
    seam="    if p.utc(now_utc())>=cutoff:raise ValueError('Cold session cutoff expired during lifecycle reconstruction')\n    return c"
    assert relaunch.count(seam)==1
    relaunch=relaunch.replace(seam,seam.replace('    return c','    if c.session.get("createdSaveLoadSHA256"):\n        from created_save_load import adopt_bound\n        return adopt_bound(c)\n    return c'))
    selected=inputs['created_save_load.py'].decode()+ '\n\n_original_validate_selection=validate_selection\nfrom created_save_chain import validate_selection\n'
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    for name,raw in inputs.items():(out/name).write_bytes(raw)
    (out/'created_save_load.py').write_text(selected)
    (out/'isolated_relaunch.py').write_text(relaunch)
    (out/'created_save_chain.py').write_bytes((HERE/'created_save_chain.py').read_bytes())
    (out/'bootstrap_chain.py').write_bytes((HERE/'bootstrap_chain.py').read_bytes())
    for path in out.glob('*.py'):compile(path.read_text(),str(path),'exec')
    manifest=dict(sourceBaseline=PINS,eightOverlayRelaunchSHA256=EIGHT_SHA,files={p.name:sha(p.read_bytes())for p in sorted(out.glob('*.py'))},nativeExecuted=False,sharedSourceEdited=False)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return out
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);print(compose(p.parse_args().output))

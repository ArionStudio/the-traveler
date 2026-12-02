#!/usr/bin/env python3
"""Generate private selected-save loader; shared runner source is never edited."""
from pathlib import Path
import argparse,ast,hashlib,json,re
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def compose(out):
    out=Path(out);out.mkdir(exist_ok=False,parents=True)
    source=(ROOT/'lifecycle.py').read_text();tree=ast.parse(source)
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='Lifecycle')
    method=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='_load_fixture')
    lines=source.splitlines(keepends=True);body=''.join(lines[method.lineno-1:method.end_lineno])
    body=body.replace('        self.remote_io(self.runner.sftp.stat, FIXTURE)','        load_path,load_name=load_target(self)\n        self.remote_io(self.runner.sftp.stat, load_path)')
    body=body.replace('        self.remote_io(self.log.checkpoint)','        load_target(self,refresh=True)\n        self.remote_io(self.log.checkpoint)')
    body=body.replace('LoadProgress()','LoadProgress(load_name)').replace('self.open_file(self.file_dialog(SAVE_DIALOG), FIXTURE)','self.open_file(self.file_dialog(SAVE_DIALOG), load_path)').replace('load_evidence(self.lines)','load_evidence(self.lines,load_name)')
    body=body.replace('        self.record(completion_kind, result)','        result.update(loadedSavePath=load_path,createdSaveSelectionSHA256=self.session["createdSaveLoadSHA256"],checkpointRestorationVerified=False,diskDurabilityVerified=False)\n        self.record(completion_kind, result)')
    (out/'created_save_loader.py').write_text('from lifecycle import *\nfrom created_save_load import load_target,LoadProgress,load_evidence\n\nclass CreatedSaveLifecycle(Lifecycle):\n'+body)
    guarded=source.replace('    def _load_fixture(self, main, completion_kind):\n','    def _load_fixture(self, main, completion_kind):\n        if self.session.get("createdSaveLoadSHA256"):\n            raise LifecycleError("Bound created-save loader required; baseline fallback forbidden")\n')
    assert guarded!=source
    (out/'lifecycle.py').write_text(guarded)
    relaunch=(ROOT/'isolated_relaunch.py').read_text()
    before="    if p.utc(now_utc())>=cutoff:raise ValueError('Cold session cutoff expired during lifecycle reconstruction')\n    return c"
    assert relaunch.count(before)==1
    relaunch=relaunch.replace(before,before.replace('    return c','    if c.session.get("createdSaveLoadSHA256"):\n        from created_save_load import adopt_bound\n        return adopt_bound(c)\n    return c'))
    (out/'isolated_relaunch.py').write_text(relaunch)
    (out/'created_save_load.py').write_bytes((HERE/'created_save_load.py').read_bytes())
    cold=(ROOT/'isolated_cold_prepare.py').read_text()
    before='return_lifecycle=False, before_fixture_load=None):';assert cold.count(before)==1
    cold=cold.replace(before,'return_lifecycle=False, before_fixture_load=None, created_save=None):')
    before="        stage = 'project_and_fixture'";assert cold.count(before)==1
    cold=cold.replace(before,"        if created_save is not None:\n            from created_save_load import bind_created_save\n            c=bind_created_save(c,m,spec,owner,proof,current,created_save)\n"+before)
    before='crash_evidence=None, absence_evidence=None, before_fixture_load=None):';assert cold.count(before)==1
    cold=cold.replace(before,'crash_evidence=None, absence_evidence=None, before_fixture_load=None, created_save=None):')
    before='load_timeout=load_timeout, return_lifecycle=True, before_fixture_load=before_fixture_load)';assert cold.count(before)==1
    cold=cold.replace(before,'load_timeout=load_timeout, return_lifecycle=True, before_fixture_load=before_fixture_load, created_save=created_save)')
    (out/'isolated_cold_prepare.py').write_text(cold)
    for p in out.glob('*.py'):compile(p.read_text(),str(p),'exec')
    report={'sourceBaseline':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()for name in ('lifecycle.py','isolated_relaunch.py','isolated_cold_prepare.py','isolated_persistence.py')},'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(out.glob('*.py'))},'sharedSourceEdited':False,'nativeExecuted':False}
    (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return out
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);print(compose(parser.parse_args().output))

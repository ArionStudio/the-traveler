"""New native diagnostics variant; never alter a prior package or invariants."""
from pathlib import Path
import hashlib,json,argparse
HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/witcher-audit/branch-plans58-snapshot-native-20261009-v1/source/traveler_isolated_persistence.ws')
def build(source):
    helper=(HERE/'diagnostics.ws.inc').read_text()
    edits=[('    if (listed.Size() > 256) return "native_list_bound";', '    TravelerPersistenceObserveRows("native_manual_request", travelerPersistenceToken, listed);\n    if (listed.Size() > 256) return "native_list_bound";'),
      ('        if (reason == "") reason = TravelerPersistenceReadManual(saves);', '        if (reason == "") reason = TravelerPersistenceReadManual(saves);\n        TravelerPersistenceObserveRows("arm_manual", token, saves);'),
      ('    if (reason == "" && !TravelerPersistenceBaselineCurrent(saves)) reason = "created_save_delta";', '    TravelerPersistenceObserveDelta(token, saves);\n    if (token != travelerPersistenceToken || travelerPersistencePhase != 8 || started != travelerPersistenceListStarted) return;\n    if (reason == "" && !TravelerPersistenceListContextCurrent(token, started)) reason = "native_context_changed";\n    if (reason == "" && !TravelerPersistenceBaselineCurrent(saves)) reason = "created_save_delta";')]
    for old,new in edits:
        assert source.count(old)==1,old;source=source.replace(old,new)
    return source+ '\n'+helper
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    source=BASE.read_text(encoding='utf-8-sig');new=build(source);(a.output/'traveler_isolated_persistence.ws').write_text(new)
    (a.output/'manifest.json').write_text(json.dumps({'baseline':str(BASE),'baselineSHA256':hashlib.sha256(BASE.read_bytes()).hexdigest(),'candidateSHA256':hashlib.sha256(new.encode()).hexdigest(),'saveRetryAdded':False,'invariantsChanged':False,'diagnosticsOnly':True,'nativeCompiled':False},indent=2)+'\n')

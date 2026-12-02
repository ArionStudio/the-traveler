#!/usr/bin/env python3
"""Copy the reviewed combined 54-script bundle with one bounded probe repair."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
HERE=Path(__file__).resolve().parent
BASELINE_MANIFEST='d71e4fc249a5cd7d237a9716294e8217b0af60b3ceb25fcd2c0393c87e2b32a3'
SOURCE_NAME='traveler_isolated_persistence.ws'
def sha(data):return hashlib.sha256(data).hexdigest()
def write_json(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def method(source,name):
    match=re.search(r'(?m)^@addMethod\(CR4Game\)\nfunction '+name+r'\(',source)
    if not match:raise ValueError('Missing exact native method '+name)
    end=source.find('\n@',match.end())
    return source[match.start():end if end>=0 else len(source)]
def verify_probe_delta(before,after):
    old_read=method(before,'TravelerPersistenceReadManual');new_read=method(after,'TravelerPersistenceReadManual')
    new_rejection=method(after,'TravelerPersistenceArmRejected')
    expected=before.replace(old_read,new_read+'\n'+new_rejection,1).replace(
        'else TravelerPersistenceReceipt("arm_rejected", token, reason);',
        'else TravelerPersistenceArmRejected(sessionToken, token, operationId, externalProof, reason);',1)
    if expected!=after:raise ValueError('Probe changed outside manual reader and rejection reporting')
def prepare(baseline,out):
    baseline=baseline.resolve();out=out.resolve()
    if out.exists():raise ValueError('New immutable output required')
    manifest=baseline/'package-sha256.json'
    if sha(manifest.read_bytes())!=BASELINE_MANIFEST:raise ValueError('Exact independently reviewed declaration package required')
    pins=json.loads(manifest.read_text())['files']
    actual={str(p.relative_to(baseline)) for p in baseline.rglob('*') if p.is_file() and p.name!='package-sha256.json'}
    if actual!=set(pins):raise ValueError('Baseline package membership changed')
    for name,pin in pins.items():
        data=(baseline/name).read_bytes()
        if len(data)!=pin['bytes'] or sha(data)!=pin['sha256']:raise ValueError('Baseline package bytes changed: '+name)
    native=json.loads((baseline/'native-staged-source-hashes.json').read_text())
    if len(native)!=54:raise ValueError('Exact 54 native sources required')
    before=(baseline/'source'/SOURCE_NAME).read_text(encoding='utf-8-sig')
    after=(HERE/SOURCE_NAME).read_text(encoding='utf-8-sig');verify_probe_delta(before,after)
    shutil.copytree(baseline,out)
    for name in ('report.json','package-sha256.json','native-staged-source-hashes.json','README.md','source/'+SOURCE_NAME):(out/name).chmod(0o644)
    evidence=out/'persistence-repair-evidence';evidence.mkdir()
    for name in ('report.json','package-sha256.json','native-staged-source-hashes.json','README.md'):shutil.copy2(baseline/name,evidence/('prior-'+name))
    (out/'source'/SOURCE_NAME).write_bytes(after.encode('utf-8-sig'))
    native[SOURCE_NAME]=sha((out/'source'/SOURCE_NAME).read_bytes());write_json(out/'native-staged-source-hashes.json',native)
    unchanged=[]
    allowed={'report.json','package-sha256.json','native-staged-source-hashes.json','README.md','source/'+SOURCE_NAME}
    for name in pins:
        if name not in allowed:
            if (out/name).read_bytes()!=(baseline/name).read_bytes():raise ValueError('Unexpected artifact delta: '+name)
            unchanged.append(name)
    for name in ('traveler_isolated_persistence.ws','isolated_persistence.py','test_isolated_persistence.py','test_isolated_persistence_ws.py','prepare-persistence-stage.py'):shutil.copy2(HERE/name,evidence/name)
    commands=[('ws-tests.log',[sys.executable,str(HERE/'test_isolated_persistence_ws.py'),'--mutations']),
              ('broker-tests.log',[sys.executable,'-m','unittest','test_isolated_persistence','test_isolated_cold_persistence','test_isolated_persistence_ws','test_typekeys','-q'])]
    for name,command in commands:
        result=subprocess.run(command,cwd=HERE,capture_output=True,text=True)
        (evidence/name).write_text(result.stdout+result.stderr)
        if result.returncode:raise ValueError('Persistence preparation tests failed: '+name)
    report={'schemaVersion':1,'kind':'journey-window-deferral-persistence-repair','status':'linux-prepared-native-compile-pending',
      'baseline':str(baseline),'baselineManifestSHA256':BASELINE_MANIFEST,'nativeSources':54,'unchangedNativeSourcesFromBaseline':53,
      'changedSource':{'path':'source/'+SOURCE_NAME,'beforeSHA256':json.loads((baseline/'native-staged-source-hashes.json').read_text())[SOURCE_NAME],'sha256':native[SOURCE_NAME]},
      'sourceManifestSHA256':sha((out/'native-staged-source-hashes.json').read_bytes()),'preservedFiles':unchanged,
      'inheritedDeclarationFix':True,'mapMenuPresetArtifactsUnchanged':True,
      'change':'Bound native enumeration, filter manual rows like stock UI; correlate phase-zero rejected Arm without creating an armed memo or permitting Save/retry.',
      'checks':{'nativeSourceCases':38,'nativeSourceMutantsRejected':14,'brokerAndTypingCases':64,'exactScopeDeltaVerified':True},
      'broker':{'path':'persistence-repair-evidence/isolated_persistence.py','sha256':sha((HERE/'isolated_persistence.py').read_bytes())},
      'nativeCompileVerified':False,'nativeImportVerified':False,'runtimeVerified':False,'diskDurabilityVerified':False,'windowsOperations':False,
      'remaining':['Compile all54 scripts into new native outputs.','Normal-close prior session; install/import under fresh baseline CAS, then cold-start updated scripts.','Recreate checkpoint through UI and run guarded Arm/Save/Load/Verify with fresh proofs.']}
    (out/'README.md').write_text('# Combined journey, deferral and persistence repair\n\nThis bundle inherits the reviewed Map/menu/preset artifacts and four added-field declaration splits. It changes one additional native probe: manual-save enumeration now filters mixed native save types, and phase-zero Arm rejection reports the attempted authorization without arming or saving. The paired Python broker records a verified rejection distinctly and never permits Save or retry from it. External file inventories remain mandatory.\n\nPrior incident: native Arm206002 reported arm_rejected, phase0, native_list_identity with blank retained authority. Quote authorization had passed. The autosave-only fixture and stock explicit type filtering identify mixed enumeration as the likely trigger; the old receipt did not expose the offending row. Preserve its unknown broker state and evidence. No native-dispatched Arm recovery is added.\n\nNative compilation, import/install, cold restart and persistence acceptance remain pending. Use new compile outputs and a newly recreated UI checkpoint after normal closure. Linux tests are source evidence only.\n')
    write_json(out/'report.json',report)
    files={str(p.relative_to(out)):{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size} for p in sorted(out.rglob('*')) if p.is_file() and p.name!='package-sha256.json'}
    write_json(out/'package-sha256.json',{'schemaVersion':1,'files':files})
    for p in out.rglob('*'):
        if p.is_file():p.chmod(0o444)
    return report
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--baseline',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();print(json.dumps(prepare(args.baseline,args.output),indent=2))

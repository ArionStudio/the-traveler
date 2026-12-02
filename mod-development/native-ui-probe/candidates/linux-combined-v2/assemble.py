#!/usr/bin/env python3
"""Combine reviewed local artifacts. No device/network/installation operations."""
import argparse,datetime,hashlib,importlib.util,json,shutil,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
SNAP=ROOT/'mod-development/verification/checkpoint-snapshot-v4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def verify(root,manifest):
    pins=json.loads((root/manifest).read_text())
    for name,digest in pins.items():
        p=(root/name).resolve()
        if not p.is_relative_to(root.resolve())or not p.is_file()or sha(p)!=digest:raise ValueError('Hash mismatch: '+str(p))
    return sha(root/manifest)
def load(path):
    s=importlib.util.spec_from_file_location('snapshot_composer',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def assemble(choice,decision,compiler,output,reviews):
    sourcepins={'choice':verify(choice,'package-sha256.json'),'decision':verify(decision,'package-sha256.json'),'compiler':verify(compiler,'bundle-sha256.json')}
    if output.exists()or not output.resolve().is_relative_to(Path('/mnt/data/user/agent-state/the-traveler')):raise ValueError('Fresh owned durable archive required')
    for p in reviews:
        if not p.is_file():raise ValueError('Missing review '+str(p))
    choice_native=json.loads((choice/'native-staged-source-hashes.json').read_text());assert len(choice_native)==65
    for n,digest in choice_native.items():assert sha(choice/'source'/n)==digest,n
    baseline={p.name:sha(p)for p in sorted((decision/'source').glob('*.ws'))};assert len(baseline)==65
    diagnostic='planner_decision_diagnostic.ws';assert diagnostic not in choice_native
    assert sha(decision/'source'/diagnostic)==baseline[diagnostic]
    output.mkdir(parents=True,mode=0o700)
    shutil.copytree(choice,output/'choice-build');shutil.copytree(decision,output/'decision-diagnostic')
    shutil.copytree(SNAP,output/'snapshot-verification',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(__file__,output/'assemble.py')
    reviewdir=output/'reviews';reviewdir.mkdir()
    for i,p in enumerate(reviews):shutil.copy2(p,reviewdir/(str(i)+'-'+p.name))
    payload=output/'payload';payload.mkdir();shutil.copytree(choice/'source',payload/'source')
    for name in ['panel_worldmap.candidate.swf','panel_ingamemenu.candidate.swf','LocalEditorStringDataBaseW3_UTF8_mod.db']:shutil.copy2(choice/name,payload/name)
    shutil.copy2(decision/'source'/diagnostic,payload/'source'/diagnostic)
    exporter=payload/'source/traveler_checkpoint_snapshot.ws'
    exporter.write_text(load(SNAP/'compose-exporter.py').compose(exporter.read_text(encoding='utf-8-sig')),encoding='utf-8-sig')
    sources={p.name:sha(p)for p in sorted((payload/'source').glob('*.ws'))};assert len(sources)==66
    changed=[n for n,d in choice_native.items()if sources[n]!=d];assert changed==['traveler_checkpoint_snapshot.ws'],changed
    write(payload/'native-staged-source-hashes.json',sources)
    checks=output/'checks';checks.mkdir()
    for label,args in [('snapshot-parser',['python3',str(SNAP/'test-snapshots.py')]),('snapshot-exporter',['python3',str(SNAP/'test-exporter.py'),'--source',str(exporter)])]:
        result=subprocess.run(args,capture_output=True,text=True,timeout=60);(checks/(label+'.log')).write_text(result.stdout+result.stderr)
        if result.returncode:raise ValueError('Failed '+label)
    # Prepare, but never execute, the existing reviewed isolated WCC operation.
    old=json.loads((compiler/'preparation.json').read_text());bundle=output/'native-compile';bundle.mkdir()
    operation='combined66-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex
    remote='C:/WitcherMod/verification/'+operation
    shutil.copytree(payload/'source',bundle/'source');shutil.copy2(payload/'native-staged-source-hashes.json',bundle/'native-staged-source-hashes.json')
    runner=(compiler/'run-tool.ps1').read_text(encoding='utf-8-sig');assert old['windowsRoot']in runner
    runner=runner.replace(old['windowsRoot'],remote);(bundle/'run-tool.ps1').write_text(runner,encoding='utf-8-sig')
    script=(compiler/'compile.ps1').read_text(encoding='utf-8-sig')
    for before,after in [(old['windowsRoot'],remote),(old['runnerSHA256'],sha(bundle/'run-tool.ps1')),(old['sourceManifestSHA256'],sha(bundle/'native-staged-source-hashes.json')),('-ne 64','-ne 66'),('compile-combined64','compile-combined66')]:
        assert before in script,before
        script=script.replace(before,after)
    assert old['windowsRoot']not in runner+script and '-ne 64'not in script
    (bundle/'compile.ps1').write_text(script,encoding='utf-8-sig')
    write(bundle/'preparation.json',dict(schemaVersion=1,operation=operation,windowsRoot=remote,sourceCount=66,sourceManifestSHA256=sha(bundle/'native-staged-source-hashes.json'),runnerSHA256=sha(bundle/'run-tool.ps1'),compileScriptSHA256=sha(bundle/'compile.ps1'),nativeExecuted=False,remoteFilesCreated=False,WindowsOperationsPerformed=False,authorization='Linux only; Windows execution requires renewed authorization'))
    write(bundle/'bundle-sha256.json',{p.relative_to(bundle).as_posix():sha(p)for p in sorted(bundle.rglob('*'))if p.is_file()})
    verify(bundle,'bundle-sha256.json')
    report=dict(schemaVersion=1,kind='combined66_linux_reviewable_candidate',createdAtUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sourceManifestSHA256=sourcepins,nativeSourceCount=66,sourceChangeFromChoice65=dict(replaced=changed,added=[diagnostic]),payloadSHA256={p.relative_to(payload).as_posix():sha(p)for p in sorted(payload.rglob('*'))if p.is_file()},installed=False,nativeCompiled=False,nativeRuntimeVerified=False,WindowsOperationsPerformed=False,productionDecisionMappings=0,authorization='Linux only',previousInstalledVersion='scanner+insertion61',limitations=['Planned-choice controls have no production options until reviewed native mappings exist.','Decision diagnostic is opt-in and read-only; static graph evidence is not native history recovery.','Snapshot fixture tests do not prove native save serialization or disk durability.','Full accepted requirements remain incomplete.'])
    acceptance=dict(schemaVersion=1,kind='checklist_not_runner_commands',state='pending_windows_authorization',productionDecisionMappings=0,cases=[
        dict(id='official-compile',expect='Compile all66 exact scripts in the isolated official compiler and inspect diagnostics; read back both imported SWFs.'),
        dict(id='base-regression',expect='Repeat map/list/details/Back, onboarding, acquisition, questFocus migration, source QR and native save menu acceptance from combined64.'),
        dict(id='choices-closed',expect='No fabricated production decision or option; unavailable messaging preserves planner membership and tracked quest.'),
        dict(id='snapshot-v4',expect='Use bundled parser/runner for assigned and unassigned owned saves; capture12preferences and flat intent tail; compare before/after actual save and cold reload. Legacy11 remains distinguishable.'),
        dict(id='diagnostic',expect='Explicit read-only traveler_decision_diagnostic token on independently sourced opposite Lodge saves, before-choice and older save reload; no injected facts or absence inference.'),
        dict(id='safety',expect='Maintain original project and personal save hashes; no reserved map bindings; clean up only owned test sessions.')])
    write(output/'native-acceptance.json',acceptance)
    write(output/'report.json',report)
    write(output/'sha256-manifest.json',{p.relative_to(output).as_posix():sha(p)for p in sorted(output.rglob('*'))if p.is_file()})
    verify(output,'sha256-manifest.json')
    return dict(archive=str(output),filesVerified=len(json.loads((output/'sha256-manifest.json').read_text())),manifestSHA256=sha(output/'sha256-manifest.json'),nativeSourceCount=66)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['choice','decision','compiler','output']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--review',type=Path,action='append',default=[]);a=p.parse_args()
    print(json.dumps(assemble(a.choice,a.decision,a.compiler,a.output,a.review),indent=2))

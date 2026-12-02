#!/usr/bin/env python3
"""Compile the private region Map candidate and enforce native preservation."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    prep=json.loads((a.source/'preparation.json').read_text());base=Path(prep['mapBase'])
    source_pins=json.loads((a.source/'bundle-sha256.json').read_text())
    base_pins=json.loads((base/'package-sha256.json').read_text())
    if a.out.exists() or any(sha(a.source/name)!=value for name,value in source_pins.items()) or any(sha(base/name)!=value for name,value in base_pins.items()):
        raise ValueError('New output and exact pinned source/baseline required')
    expected={'cfActions','cfActivate','dfApply','dfDrawControls','dfEnsureControls','dfGuide','dfInfo','dfReceive','dfRecord','dfReset','ndDrawDetails','wmDraw','qaDraw','scDraw','piDraw','cpDraw'}
    if set(prep['changedMapMethods'])!=expected or prep['addedMapMethods']!=['dfRegionClick']:raise ValueError('Exact region edit scope required')
    a.out.mkdir();checks=a.out/'checks';checks.mkdir();gate=a.out/'gate';gate.mkdir()
    shutil.copytree(a.source/'scripts',a.out/'scripts');shutil.copyfile(a.source/'MapMenu.as',a.out/'MapMenu.as')
    for name in ['VerifyManagement.java','VerifyOwnedBytecode.java','VerifyAllMap.java','MutateInsertionArtifact.java']:shutil.copyfile(base/'gate'/name,gate/name)
    verifier=(base/'gate/VerifySmallUiAssets.java').read_text()
    verifier=verifier.replace('Set.of("ndRefreshCurrent","wjFrame")','Set.of('+','.join(json.dumps(s) for s in sorted(expected))+')')
    verifier=verifier.replace('Set<String> expected=Set.of();','Set<String> expected=Set.of("dfRegionClick");')
    if 'expected=Set.of("dfRegionClick")' not in verifier:raise ValueError('Exact preservation gate seam required')
    (gate/'VerifySmallUiAssets.java').write_text(verifier)
    jar=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar');cp=str(jar)+':'+str(gate)
    def run(name,command,reject=False):
        command=list(map(str,command));result=subprocess.run(command,capture_output=True,text=True,timeout=180)
        (checks/(name+'.command.json')).write_text(json.dumps(command,indent=2)+'\n');(checks/(name+'.stdout')).write_text(result.stdout);(checks/(name+'.stderr')).write_text(result.stderr)
        print(name,result.returncode,flush=True)
        if (result.returncode==0)==reject:raise ValueError(name+': '+result.stderr[-3000:])
        return result
    run('gates',['javac','-cp',jar,*sorted(gate.glob('*.java'))])
    original=base/'panel_worldmap.candidate.swf';candidate=a.out/'panel_worldmap.candidate.swf'
    run('compile',['java','-jar',jar,'-onerror','abort','-importScript',original,candidate,a.out/'scripts'])
    preservation=json.loads(run('preservation',['java','-cp',cp,'VerifySmallUiAssets',original,candidate]).stdout)
    structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMap',candidate]).stdout)
    for mode in ['opcode','maxstack']:
        mutant=a.out/(mode+'.mutant.swf');run('mutate-'+mode,['java','-cp',cp,'MutateInsertionArtifact',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'VerifySmallUiAssets',original,mutant],True)
    run('readback',['java','-jar',jar,'-onerror','abort','-selectclass','red.game.witcher3.menus.worldmap.MapMenu','-export','script',a.out/'readback',candidate])
    emitted=(a.out/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as').read_text()
    for symbol in ['dfRegionClick','regionProducerVerified','native_journal_area_observation','deferRegion','OnPlannerReadManualSelection','ccGuidance(projection)']:
        if symbol not in emitted:raise ValueError('Required emitted region/integration seam missing: '+symbol)
    report=dict(schemaVersion=1,source=str(a.source),base=str(base),sourceSHA256=sha(a.out/'MapMenu.as'),inputSWFSHA256=sha(original),candidateSHA256=sha(candidate),changedMethods=sorted(expected),addedMethods=['dfRegionClick'],preservation=preservation,structure=structure,compilerSHA256=sha(jar),nativeRuntimeVerified=False)
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.out/'package-sha256.json').write_text(json.dumps({p.relative_to(a.out).as_posix():sha(p) for p in sorted(a.out.rglob('*')) if p.is_file() and p.name!='package-sha256.json'},indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':main()

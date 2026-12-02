#!/usr/bin/env python3
"""Preserve the current Map artifact while fixing asynchronous Next refresh."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess
HERE=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--input-swf',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():raise ValueError('Fresh candidate directory required')
    pins=json.loads((a.base/'package-sha256.json').read_text())
    assert all(sha(a.base/name)==digest for name,digest in pins.items())
    a.out.mkdir();checks=a.out/'checks';checks.mkdir();gate=a.out/'gate';gate.mkdir()
    text=(a.base/'MapMenu.as').read_text()
    changes=[('wmPendingCommand.action!="read"','wmPendingCommand.event!=="OnPlannerReadManualSelection"'),('if(wmFrame(now)) return;','if(wmFrame(now) || wmPendingCommand!=null) return;')]
    for old,new in changes:
        assert text.count(old)==1,old;text=text.replace(old,new)
    target=a.out/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';target.parent.mkdir(parents=True);target.write_text(text);(a.out/'MapMenu.as').write_text(text)
    for name in ['VerifyManagement.java','VerifyOwnedBytecode.java','VerifyAllMap.java','MutateInsertionArtifact.java']:shutil.copyfile(a.base/'gate'/name,gate/name)
    verifier=(a.base/'gate/VerifySmallUiAssets.java').read_text().replace('Set.of("cfDraw","cpInfo")','Set.of("ndRefreshCurrent","wjFrame")')
    (gate/'VerifySmallUiAssets.java').write_text(verifier)
    jar=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar');cp=str(jar)+':'+str(gate)
    def run(name,cmd,reject=False):
        r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=180)
        (checks/(name+'.command.json')).write_text(json.dumps(list(map(str,cmd)),indent=2)+'\n');(checks/(name+'.stdout')).write_text(r.stdout);(checks/(name+'.stderr')).write_text(r.stderr)
        print(name,r.returncode,flush=True)
        if (r.returncode==0)==reject:raise ValueError(name+': '+r.stderr[-2500:])
        return r
    run('gates',['javac','-cp',jar,*sorted(gate.glob('*.java'))])
    candidate=a.out/'panel_worldmap.candidate.swf'
    run('compile',['java','-jar',jar,'-onerror','abort','-importScript',a.input_swf,candidate,a.out/'scripts'])
    preservation=json.loads(run('preservation',['java','-cp',cp,'VerifySmallUiAssets',a.input_swf,candidate]).stdout)
    structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMap',candidate]).stdout)
    for mode in ['opcode','maxstack']:
        mutant=a.out/(mode+'.mutant.swf');run('mutate-'+mode,['java','-cp',cp,'MutateInsertionArtifact',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'VerifySmallUiAssets',a.input_swf,mutant],True)
    run('readback',['java','-jar',jar,'-onerror','abort','-selectclass','red.game.witcher3.menus.worldmap.MapMenu','-export','script',a.out/'readback',candidate])
    emitted=(a.out/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as').read_text()
    assert 'wmPendingCommand.event !== "OnPlannerReadManualSelection"' in emitted
    assert 'wmFrame(now) || wmPendingCommand != null' in emitted
    report=dict(schemaVersion=1,base=str(a.base),inputSWFSHA256=sha(a.input_swf),sourceSHA256=sha(target),candidateSHA256=sha(candidate),changedMethods=['ndRefreshCurrent','wjFrame'],preservation=preservation,structure=structure,nativeRuntimeVerified=False)
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.out/'package-sha256.json').write_text(json.dumps({p.relative_to(a.out).as_posix():sha(p)for p in sorted(a.out.rglob('*'))if p.is_file() and p.name!='package-sha256.json'},indent=2)+'\n')
    print(json.dumps(report))
if __name__=='__main__':main()

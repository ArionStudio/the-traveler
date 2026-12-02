#!/usr/bin/env python3
"""Verify emitted owned AVM2 operand/scope/local/control-flow structure locally.
Requires the existing FFDec JAR plus java/javac; never downloads or executes SWF.
This is a structural gate, not AVM2 type verification or native runtime evidence.
"""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'VerifyOwnedBytecode.java'
DEFAULT_JAR=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
DEFAULT_CLASSES=('TravelerJournalBrowser','TravelerManualSelection')


def compile_gate(directory,jar=DEFAULT_JAR):
    if not jar.is_file():raise FileNotFoundError('Existing FFDec JAR required: '+str(jar))
    r=subprocess.run(['javac','-cp',str(jar),'-d',str(directory),str(SOURCE)],capture_output=True,text=True,timeout=30)
    if r.returncode:raise RuntimeError('Bytecode gate Java compilation failed: '+r.stderr[-3000:])


def run_gate(artifact,directory,jar=DEFAULT_JAR,classes=DEFAULT_CLASSES,map_prefixes=()):
    args=['java','-cp',str(jar)+':'+str(directory),'VerifyOwnedBytecode',str(artifact),','.join(classes)]
    if map_prefixes:args.append(','.join(map_prefixes))
    r=subprocess.run(args,capture_output=True,text=True,timeout=30)
    if r.returncode not in (0,1):raise RuntimeError('Gate execution failed: '+r.stderr[-2000:])
    try:report=json.loads(r.stdout)
    except json.JSONDecodeError as e:raise RuntimeError('Gate did not return a structural receipt: '+r.stderr[-2000:]) from e
    if report.get('valid') is not (r.returncode==0):raise RuntimeError('Gate result/exit mismatch')
    report.update(artifact=str(artifact.resolve()),artifactSHA256=hashlib.sha256(artifact.read_bytes()).hexdigest(),validatorSourceSHA256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),ffdecJarSHA256=hashlib.sha256(jar.read_bytes()).hexdigest(),ownedClasses=list(classes),ownedMapPrefixes=list(map_prefixes))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--artifact',type=Path,required=True);p.add_argument('--jar',type=Path,default=DEFAULT_JAR)
    p.add_argument('--class',dest='classes',action='append');p.add_argument('--map-prefix',action='append',default=[]);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='traveler-bytecode-gate-') as d:
        compile_gate(Path(d),a.jar);report=run_gate(a.artifact,Path(d),a.jar,a.classes or DEFAULT_CLASSES,a.map_prefix)
    print(json.dumps(report));raise SystemExit(0 if report['valid'] else 1)

if __name__=='__main__':main()

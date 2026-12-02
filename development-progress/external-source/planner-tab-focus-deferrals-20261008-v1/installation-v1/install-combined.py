#!/usr/bin/env python3
"""One-shot installation of frozen combined Planner into the verification project only.
No runtime/profile/launch/focus/Save/Load changes. Unknown outcomes never retry.
"""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
REPO=Path('/home/user/projects/private/the-traveler')
RUNNER=REPO/'mod-development/verification/desktop-runner'
sys.path.insert(0,str(RUNNER))
import deploy
from client import DesktopRunner
HERE=Path(__file__).resolve().parent
MANIFEST_SHA='5aba727b69e01725e8276b3565cbea663d833f96045cdd52ddb5fc16e1c7743d'
DEPENDENCIES_SHA='8bd360530e622f3542628c5b524ec20ad367f3511140ffeeecee7e386bde8fd6'

def pinned_json(name,expected):
 raw=(HERE/name).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Pinned installation plan changed')
 return json.loads(raw)

def check_dependencies(installer,dependencies,label):
 installer.editor_absent()
 result=[]
 for i,row in enumerate(dependencies):
  path=deploy.relative_path(row['path']);destination=deploy.CLONE_ROOT+'/'+path
  installer.check_parent(destination)
  digest,size=deploy.download(installer.runner.sftp,destination,installer.evidence/f'{i:02d}-{label}.ws',installer.guard)
  if digest!=row['expectedInstalledSHA256']:raise ValueError('Existing source dependency changed: '+path)
  result.append(dict(path=path,sha256=digest,bytes=size))
 installer.editor_absent()
 return result

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--not-after',required=True,type=deploy.parse_cutoff)
 parser.add_argument('--evidence-dir',type=Path,required=True)
 parser.add_argument('--host',default='windows-pc');parser.add_argument('--username',default='user')
 args=parser.parse_args(argv)
 manifest=pinned_json('manifest.json',MANIFEST_SHA)
 deps=pinned_json('source-dependencies.json',DEPENDENCIES_SHA)['dependencies']
 deploy.validate_manifest(manifest)
 if args.not_after<=deploy.utc_now():raise ValueError('Installation cutoff expired')
 args.evidence_dir.mkdir(parents=True,exist_ok=False)
 preflight=args.evidence_dir/'preflight';preflight.mkdir()
 state=dict(schemaVersion=1,scope='verification-project-only',phase='reserved',complete=False,cloneRoot=deploy.CLONE_ROOT,sourceDependencies=21,filesToInstall=5,noReplay=True,copiedRuntimeMutated=False,originalProjectMutated=False)
 deploy.durable_json(args.evidence_dir/'installation.json',state)
 try:
  with DesktopRunner(args.host,username=args.username)as runner:
   observe=deploy.Installer(runner,preflight,not_after=args.not_after)
   state['dependencyBefore']=check_dependencies(observe,deps,'before')
   state['phase']='dependencies_verified';deploy.durable_json(args.evidence_dir/'installation.json',state)
   receipt=deploy.Installer(runner,args.evidence_dir/'deployment',not_after=args.not_after).install(manifest)
   state['dependencyAfter']=check_dependencies(observe,deps,'after')
   if not receipt.get('complete'):raise ValueError('Incomplete installation outcome')
   state.update(phase='complete',complete=True,deploymentReceipt=str(args.evidence_dir/'deployment/receipt.json'),nativeUIRuntimeVerified=False)
   deploy.durable_json(args.evidence_dir/'installation.json',state)
 except Exception as error:
  state.update(phase='failed_or_unknown',errorType=type(error).__name__,error=str(error)[:500])
  deploy.durable_json(args.evidence_dir/'installation.json',state);raise
 print(json.dumps(state,indent=2))

if __name__=='__main__':main()

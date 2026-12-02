"""Offline manifest preparation only. Root operator owns observation and deployment."""
from pathlib import Path
import argparse,datetime,hashlib,importlib.util,json,re,sys
HERE=Path(__file__).resolve().parent
ARCHIVE=Path('/mnt/data/user/agent-state/the-traveler/combined66-choice-diagnostics-20261010-v1')
ARCHIVE_SHA='965f219a3eab5c05515607c9154d9da8ef4928999ded64e969022edfa063ad6d'
PRIOR_SHA='1324c7a8c22376b4564cfa0b8480389dbe875d23a12a84439bc8c3b08a77f191'
PRIOR_DB='899cb0f3554fff077e6607ef3dae6f8e153dbdedfe22c49d0ef7edf92aef38f2'
NATIVE_SHA='641900457c6a89bdc7eed1bd6ac7b4193f87c163d9399870075e5f267a9e91d6'
DB_SHA='cbe51bf942838a2534c0d67061b39e4fcf0ca5e3b59c278dd6aadc64d5c2b1b8'
CLONE='C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation'
ASSETS={'worldmap':'workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf','ingamemenu':'workspace/gameplay/gui_new/swf/mainmenu/panel_ingamemenu.redswf'}
NATIVE_DIRS=['workspace/scripts/local','workspace/scripts/local/witcherplanner','workspace/scripts/local/travelerprobes']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def require(value,message):
 if not value:raise ValueError(message)
def load(p):
 s=importlib.util.spec_from_file_location('import66_contract_'+p.parent.name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def validate_archive():
 require(sha(ARCHIVE/'sha256-manifest.json')==ARCHIVE_SHA,'Archived candidate manifest changed')
 for n,h in read(ARCHIVE/'sha256-manifest.json').items():require(sha(ARCHIVE/n)==h,'Archived file changed: '+n)
def validate_observation(observed,protected,prior):
 require(type(observed)is dict and set(observed)=={'native','assets'},'Exact clone observation shape required')
 current=observed['native'];require(type(current)is dict and set(current)==set(prior) and len(prior)==61,'Exact installed native61 set required')
 for name,h in prior.items():
  row=current[name];require(type(row)is dict and set(row)=={'path','sha256'} and row['sha256']==h,'Installed native baseline changed: '+name)
  require(row['path'] in [p+'/'+name for p in NATIVE_DIRS],'Native destination outside known local directories')
 require(set(observed['assets'])==set(ASSETS.values())|{'LocalEditorStringDataBaseW3_UTF8_mod.db'},'Exact clone asset set required')
 for rel in ASSETS.values():require(observed['assets'][rel]==protected[CLONE+'/'+rel],'Clone resource differs from protected-before snapshot')
 require(observed['assets']['LocalEditorStringDataBaseW3_UTF8_mod.db']==PRIOR_DB,'Installed database baseline changed')
def verify_import(kind,imports,protected,contracts):
 contract=contracts[kind];d=imports/kind;e=read(d/'native-import-evidence.json');resource=d/('panel_'+kind+'.redswf')
 require(e.get('operation')==contract.NAME and e.get('sourceSHA256')==contract.EXPECTED_SOURCE_SHA256,'Foreign import operation/source')
 require(e.get('source')==contract.SOURCE and e.get('output')==contract.OUTPUT,'Import path identity changed')
 require(e.get('expectedProtectedBefore')==protected and e.get('protectedOriginalHashes')==protected,'Import protected hashes differ')
 require(e.get('exitCode')==0 and e.get('protectedOriginalFilesUnchanged')is True and e.get('protectedCloneResourceUnchanged')is True,'Import protection/success missing')
 require(e.get('cloneInstalled')is False and e.get('localizationInstalled')is False and e.get('GUIInputRequested')is False,'Import is not an isolated uninstalled result')
 expected_args='import -depot=local -file='+contract.SOURCE+' -out='+contract.OUTPUT+' -agreetoterms -noninteractivecrash -forcedeterminism -uncookDir C:/WitcherMod/verification/g0-isolated/depot/ -workspaceDir '+contract.WORKSPACE
 require(e.get('arguments')==expected_args,'Import tool arguments differ from owned operation')
 receipt=read(d/(contract.NAME+'-receipt.json'))
 require(receipt.get('Name')==contract.NAME and receipt.get('Status')=='exited' and receipt.get('ExitCode')==0 and receipt.get('Arguments')==e.get('arguments') and receipt.get('GameLaunchRequested')is False,'Official import receipt mismatch')
 require(re.sub('/+','/',receipt.get('Executable','').replace('\\','/'))=='C:/WitcherMod/verification/g0-isolated/toolkit/bin/x64_RedKit/wcc_lite.exe','Unexpected import executable')
 require(resource.read_bytes()[:4]==b'CR2W' and sha(resource)==e.get('redswfSHA256'),'Imported resource bytes changed')
 return resource
def validate_compile(receipt,invocation,native_manifest_sha):
 prep=invocation.get('preparation',{});root=prep.get('windowsRoot');require(type(root)is str and root.startswith('C:/WitcherMod/verification/'),'Unknown compiler scope')
 require(prep.get('sourceCount')==66 and prep.get('sourceManifestSHA256')==native_manifest_sha,'Compile did not use selected native66 manifest')
 require(receipt.get('Status')=='exited' and receipt.get('ExitCode')==0 and receipt.get('GameLaunchRequested')is False,'Successful isolated compile receipt required')
 arguments=receipt.get('Arguments','').replace('\\','/');require('compilescripts ' in arguments and '-patch='+root+'/source ' in arguments,'Compile receipt belongs to another staged operation')
def build(observed,protected,native_stage,native_manifest_sha,imports,compile_receipt,compile_invocation):
 validate_archive();require(sha(HERE/'baselines/prior-native61-sha256.json')==PRIOR_SHA,'Prior native baseline pins changed');prior=read(HERE/'baselines/prior-native61-sha256.json')
 contracts={k:load(HERE/k/'import-candidate.py')for k in ASSETS}
 require(set(protected)==set(contracts['worldmap'].PROTECTED) and all(type(h)is str and re.fullmatch('[0-9a-f]{64}',h)for h in protected.values()),'Exact protected-five SHA256 snapshot required')
 validate_observation(observed,protected,prior);validate_compile(compile_receipt,compile_invocation,native_manifest_sha)
 require(sha(native_stage/'native-staged-source-hashes.json')==native_manifest_sha,'Selected native manifest changed');new=read(native_stage/'native-staged-source-hashes.json');original=read(ARCHIVE/'payload/native-staged-source-hashes.json')
 require(len(new)==66 and set(new)==set(original),'Exact combined66 native membership required');rows=[];current=observed['native']
 for name,h in sorted(new.items()):
  local=native_stage/'source'/name;require(sha(local)==h,'Native source bytes changed: '+name)
  installed=hashlib.sha256(local.read_bytes().decode('utf-8-sig').encode('utf-8-sig')).hexdigest();old=current.get(name)
  if old is None or installed!=old['sha256']:
   rows.append(dict(path=old['path']if old else NATIVE_DIRS[1]+'/'+name,source=str(local.resolve()),sourceSHA256=h,utf8BOM=True,expectNew=old is None,expectedBeforeSHA256=old['sha256']if old else None))
 for kind,rel in ASSETS.items():
  local=verify_import(kind,imports,protected,contracts);rows.append(dict(path=rel,source=str(local.resolve()),sourceSHA256=sha(local),utf8BOM=False,expectNew=False,expectedBeforeSHA256=observed['assets'][rel]))
 local=ARCHIVE/'payload/LocalEditorStringDataBaseW3_UTF8_mod.db';require(sha(local)==DB_SHA,'Combined66 database changed');rows.append(dict(path=local.name,source=str(local),sourceSHA256=DB_SHA,utf8BOM=False,expectNew=False,expectedBeforeSHA256=PRIOR_DB))
 require(sum(r['expectNew']for r in rows)==5,'Five new native modules required');require(1<=len(rows)<=32,'Existing installer manifest bound exceeded')
 return {'schemaVersion':1,'files':rows}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--observed',type=Path,required=True);p.add_argument('--protected-baseline',type=Path,required=True);p.add_argument('--compile-receipt',type=Path,required=True);p.add_argument('--compile-invocation',type=Path,required=True);p.add_argument('--native-stage',type=Path,required=True);p.add_argument('--native-manifest-sha256',required=True);p.add_argument('--imports',type=Path,default=HERE);p.add_argument('--out',type=Path,required=True);p.add_argument('--not-after',required=True);a=p.parse_args()
 deadline=datetime.datetime.fromisoformat(a.not_after.replace('Z','+00:00'));require(deadline.tzinfo is not None and deadline.utcoffset()==datetime.timedelta(0) and deadline>datetime.datetime.now(datetime.timezone.utc),'Future explicit UTC deadline required')
 manifest=build(read(a.observed),read(a.protected_baseline),a.native_stage.resolve(),a.native_manifest_sha256,a.imports.resolve(),read(a.compile_receipt),read(a.compile_invocation))
 sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner');import deploy
 prepared=deploy.validate_manifest(manifest);a.out.mkdir(parents=True,exist_ok=False);(a.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 report={'schemaVersion':1,'preparedOnly':True,'WindowsOperationsPerformed':False,'notAfterUtc':deadline.isoformat(),'nativeManifestSHA256':a.native_manifest_sha256,'files':len(prepared),'newNativeFiles':sum(r['expectNew']for r in prepared),'inputs':{str(v.resolve()):sha(v)for v in [a.observed,a.protected_baseline,a.compile_receipt,a.compile_invocation]},'installedHashes':{r['path']:r['installedSHA256']for r in prepared}}
 (a.out/'preparation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

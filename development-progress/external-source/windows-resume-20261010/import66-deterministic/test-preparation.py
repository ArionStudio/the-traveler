"""Linux-only fixtures. No remote transport or Windows process is invoked."""
from pathlib import Path
import copy,datetime,hashlib,importlib.util,json,sys,tempfile
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('deployment66',HERE/'prepare-deployment.py');D=importlib.util.module_from_spec(s);s.loader.exec_module(D)
contracts={k:D.load(HERE/k/'import-candidate.py')for k in D.ASSETS};count=0
def test(name,fn):
 global count
 fn();count+=1;print('PASS',name)
def rejected(fn):
 try:fn()
 except (ValueError,RuntimeError):return
 raise AssertionError('Expected rejection')
def baseline():return {p:hashlib.sha256(p.encode()).hexdigest()for p in contracts['worldmap'].PROTECTED}
def observation(protected):
 prior=D.read(HERE/'baselines/prior-native61-sha256.json');return {'native':{n:{'path':D.NATIVE_DIRS[1]+'/'+n,'sha256':h}for n,h in prior.items()},'assets':{**{rel:protected[D.CLONE+'/'+rel]for rel in D.ASSETS.values()},'LocalEditorStringDataBaseW3_UTF8_mod.db':D.PRIOR_DB}}
def import_fixture(root,protected):
 for kind,c in contracts.items():
  d=root/kind;d.mkdir();resource=d/('panel_'+kind+'.redswf');resource.write_bytes(b'CR2Wsynthetic offline receipt fixture');args='import -depot=local -file='+c.SOURCE+' -out='+c.OUTPUT+' -agreetoterms -noninteractivecrash -forcedeterminism -uncookDir C:/WitcherMod/verification/g0-isolated/depot/ -workspaceDir '+c.WORKSPACE
  e=dict(operation=c.NAME,sourceSHA256=c.EXPECTED_SOURCE_SHA256,source=c.SOURCE,output=c.OUTPUT,expectedProtectedBefore=protected,protectedOriginalHashes=protected,exitCode=0,protectedOriginalFilesUnchanged=True,protectedCloneResourceUnchanged=True,cloneInstalled=False,localizationInstalled=False,GUIInputRequested=False,arguments=args,redswfSHA256=D.sha(resource))
  (d/'native-import-evidence.json').write_text(json.dumps(e));(d/(c.NAME+'-receipt.json')).write_text(json.dumps(dict(Name=c.NAME,Status='exited',ExitCode=0,Arguments=args,GameLaunchRequested=False,Executable='C:/WitcherMod/verification/g0-isolated/toolkit/bin/x64_RedKit/wcc_lite.exe')))
def run():
 with tempfile.TemporaryDirectory(prefix='traveler-import66-offline-')as tmp:
  root=Path(tmp);protected=baseline();base=root/'protected.json';base.write_text(json.dumps(protected));obs=observation(protected);prior=D.read(HERE/'baselines/prior-native61-sha256.json')
  test('unique fixed import identities and pinned source SWFs',lambda: [(__import__('builtins').exec("assert len({c.NAME for c in contracts.values()})==2")),*[(__import__('builtins').exec('assert D.sha(c.BUILD / ("panel_"+kind+".candidate.swf"))==c.EXPECTED_SOURCE_SHA256'))for kind,c in contracts.items()]])
  test('exact original and clone baseline accepted offline',lambda:[c.protected_baseline(base)for c in contracts.values()])
  bad=root/'bad.json';bad.write_text(json.dumps({**protected,'unexpected':'0'*64}));test('extra protected path rejected',lambda:[rejected(lambda:c.protected_baseline(bad))for c in contracts.values()])
  bad.write_text(json.dumps({p:'x'for p in protected}));test('malformed protected hash rejected',lambda:[rejected(lambda:c.protected_baseline(bad))for c in contracts.values()])
  test('expired deadline rejects before any remote transport or plan creation',lambda:[rejected(lambda:c.main(['--not-after','2000-01-01T00:00:00Z','--protected-baseline',str(base)]))for c in contracts.values()])
  near=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=30)).isoformat();test('30 seconds remaining rejects the60 second operation before remote binding',lambda:[rejected(lambda:c.main(['--not-after',near,'--protected-baseline',str(base)]))for c in contracts.values()])
  test('installed native61 observation matches fixed original pins',lambda:D.validate_observation(obs,protected,prior))
  changed=copy.deepcopy(obs);next(iter(changed['native'].values()))['sha256']='0'*64;test('changed installed native source rejected',lambda:rejected(lambda:D.validate_observation(changed,protected,prior)))
  changed=copy.deepcopy(obs);next(iter(changed['native'].values()))['path']='workspace/scripts/foreign.ws';test('foreign native destination rejected',lambda:rejected(lambda:D.validate_observation(changed,protected,prior)))
  changed=copy.deepcopy(obs);changed['assets']['LocalEditorStringDataBaseW3_UTF8_mod.db']='0'*64;test('changed installed database rejected',lambda:rejected(lambda:D.validate_observation(changed,protected,prior)))
  native=D.ARCHIVE/'payload';win='C:/WitcherMod/verification/offline-fixture';inv={'preparation':{'windowsRoot':win,'sourceCount':66,'sourceManifestSHA256':D.NATIVE_SHA}};receipt={'Status':'exited','ExitCode':0,'GameLaunchRequested':False,'Arguments':'compilescripts depot -patch='+win+'/source -out=fixture'}
  test('failed official compile rejects deployment preparation',lambda:rejected(lambda:D.validate_compile({**receipt,'ExitCode':1},inv,D.NATIVE_SHA)))
  test('foreign compiled native manifest rejected',lambda:rejected(lambda:D.validate_compile(receipt,inv,'0'*64)))
  imports=root/'imports';imports.mkdir();import_fixture(imports,protected)
  test('matching isolated import receipts and bytes accepted',lambda:[D.verify_import(k,imports,protected,contracts)for k in contracts])
  rpath=imports/'worldmap'/(contracts['worldmap'].NAME+'-receipt.json');good=D.read(rpath);rpath.write_text(json.dumps({**good,'Status':'timeout-owned-process-stopped','ExitCode':-1}));test('timed-out import is rejected even when evidence claims output success',lambda:rejected(lambda:D.verify_import('worldmap',imports,protected,contracts)));rpath.write_text(json.dumps(good))
  epath=imports/'worldmap/native-import-evidence.json';e=D.read(epath);epath.write_text(json.dumps({**e,'arguments':e['arguments'].replace(' -forcedeterminism','')}));test('receipt evidence without forcedeterminism rejected',lambda:rejected(lambda:D.verify_import('worldmap',imports,protected,contracts)));epath.write_text(json.dumps(e))
  epath=imports/'worldmap/native-import-evidence.json';e=D.read(epath);broken={**e,'sourceSHA256':'0'*64};epath.write_text(json.dumps(broken));test('foreign import source rejected',lambda:rejected(lambda:D.verify_import('worldmap',imports,protected,contracts)));epath.write_text(json.dumps(e))
  def build():
   m=D.build(obs,protected,native,D.NATIVE_SHA,imports,receipt,inv);assert len(m['files'])==17;assert sum(r['expectNew']for r in m['files'])==5;assert all(not r['path'].startswith('C:')for r in m['files']);assert sum(r['utf8BOM']for r in m['files'])==14
   sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner');import deploy;assert len(deploy.validate_manifest(m))==17
  test('offline full preparation emits17 clone rows including5 new native modules',build)
 print(str(count)+' offline preparation cases; Windows calls=0')
if __name__=='__main__':run()

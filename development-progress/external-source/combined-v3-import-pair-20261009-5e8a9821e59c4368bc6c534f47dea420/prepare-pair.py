"""Prepare immutable official import inputs locally; never contact Windows."""
from pathlib import Path
import hashlib,json,uuid,shutil,py_compile
BASE=Path('/mnt/data/user/agent-state/the-traveler')
SOURCE=Path('/tmp/witcher-audit/journey-ground-window-deferral-cache-declarations-20261009-v3')
TEMPLATE=Path('/tmp/witcher-audit/planner-tab-focus-deferrals-v2/import-candidate.py')
RECEIPT=BASE/'checkpoint-settings-focus-20261009-v1/deployment-after-worker-recovery/receipt.json'
EXPECTED={
 'worldmap':'e51669defab0eb5ee56589fae43f746d65d906a76e45665c73a48a000269593c',
 'ingamemenu':'1d5d3089db6e293f49ca3f7c9537298e42f47946d35f8ea5749d55212655e5ca',
}
ORIGINAL={
 'C:/WitcherMod/project/the_traveler/the_traveler.w3edit':'292da4a24c339d2c16fbb2aaae72206e5518a9a6ae451abc712e7b2c2107fcc1',
 'C:/WitcherMod/project/the_traveler/LocalEditorStringDataBaseW3_UTF8_mod.db':'a65a60009f8b0a1daba326e0e9ad5f3c5a795e8c255da102a539cc6c964dc7c9',
 'C:/WitcherMod/project/the_traveler/workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf':'001231609222a6451ace6a381f25a4adc29b6fb27416de902cea83686c44b1fd',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def main():
 pins=json.loads((SOURCE/'package-sha256.json').read_text())['files']
 for name,pin in pins.items():
  p=SOURCE/name
  if p.stat().st_size!=pin['bytes']or sha(p)!=pin['sha256']:raise ValueError('Combined package pin changed: '+name)
 receipt=json.loads(RECEIPT.read_text());assert receipt['complete']is True
 clone={row['destination']:row['installedSHA256']for row in receipt['files']}
 assert len(clone)==2 and clone['C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf']=='30f23fb2953fe2dadb8ccdf352c07ac24f279ce4e0bfd93b6257005e2ec5d4a1'
 protected={**ORIGINAL,**clone}
 pair=BASE/('combined-v3-import-pair-20261009-'+uuid.uuid4().hex);pair.mkdir()
 rows=[]
 for kind,expected in EXPECTED.items():
  source=SOURCE/('panel_'+kind+'.candidate.swf');assert sha(source)==expected
  name='import-traveler-combined-v3-'+kind+'-20261009-'+uuid.uuid4().hex
  out=BASE/name;out.mkdir()
  text=TEMPLATE.read_text().replace("NAME = 'import-traveler-tab-focus-deferrals-20261008-b1cf15c7-2912ab4c'",'NAME = '+repr(name)).replace('b1cf15c7def67e537e18b7d5bf848b3be90e7f6f783447ec623d7d49567956c7',expected)
  if kind!='worldmap':
   start=text.index('PROTECTED = [');end=text.index('def protected_baseline')
   block=text[start:end];text=text.replace('panel_worldmap','panel_ingamemenu')
   start=text.index('PROTECTED = [');end=text.index('def protected_baseline')
   text=text[:start]+block+text[end:]
  menu='C:/WitcherMod/verification/desktop-runner-v1/project/traveler_automation/workspace/gameplay/gui_new/swf/mainmenu/panel_ingamemenu.redswf'
  text=text.replace('PROTECTED.append(CLONE_RESOURCE)','PROTECTED.append(CLONE_RESOURCE)\nPROTECTED.append('+repr(menu)+')')
  text=text.replace("'originalProjectFiles': PROTECTED[:-1]","'originalProjectFiles': PROTECTED[:3]")
  text=text.replace("'protectedCloneResource': CLONE_RESOURCE,","'protectedCloneResource': CLONE_RESOURCE, 'protectedCloneResources': PROTECTED[3:],")
  text=text.replace('native.write_bytes(read(OUTPUT))',"subprocess.run(['scp','-o','BatchMode=yes','-o','ConnectTimeout=10',TARGET+':'+OUTPUT,str(native)],check=True,capture_output=True,timeout=90)")
  text=text.replace('gfx.write_bytes(read(gfx_remote))',"subprocess.run(['scp','-o','BatchMode=yes','-o','ConnectTimeout=10',TARGET+':'+normalized,str(gfx)],check=True,capture_output=True,timeout=90)")
  text=text.replace('Reviewed combined tab/controller/deferral candidate source hash changed','Reviewed combined v3 candidate source hash changed')
  (out/'import-candidate.py').write_text(text);py_compile.compile(str(out/'import-candidate.py'),doraise=True)
  write(out/'protected-baseline.json',protected);shutil.copyfile(source,out/source.name)
  rows.append({'kind':kind,'operation':name,'build':str(out),'candidateSHA256':expected,'candidateBytes':source.stat().st_size,'command':['python3',str(out/'import-candidate.py'),'--not-after','<explicit-future-UTC-cutoff>','--protected-baseline',str(out/'protected-baseline.json')],'remoteRoot':'C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/'+name,'nativeImportExecuted':False})
 shutil.copyfile(TEMPLATE,pair/'original-template.py');shutil.copyfile(Path(__file__),pair/'prepare-pair.py');shutil.copyfile(RECEIPT,pair/'clone-baseline-receipt.json')
 plan={'schemaVersion':1,'kind':'combined-v3-official-import-pair','sourcePackage':str(SOURCE),'sourcePackageManifestSHA256':sha(SOURCE/'package-sha256.json'),'sourcePinsVerified':len(pins),'templateSHA256':sha(TEMPLATE),'cloneReceiptSHA256':sha(RECEIPT),'protectedBaselines':protected,'imports':rows,'executionOrder':'worldmap then ingamemenu; do not run WCC concurrently','nativeImportExecuted':False,'cloneInstalled':False,'runtimeVerified':False,'unknownOutcomeReplayPermitted':False}
 write(pair/'import-pair-plan.json',plan)
 print(str(pair))
if __name__=='__main__':main()

"""Offline diagnostic clone manifest. Never an official import/deployment receipt."""
from pathlib import Path
import argparse,collections,hashlib,importlib.util,json,sqlite3,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OFFICIAL=ROOT/'import66-deterministic/prepare-deployment.py'
spec=importlib.util.spec_from_file_location('unchanged_official_checks',OFFICIAL);P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
STAGE=ROOT/'native66-v5'
NATIVE_SHA='4b531dc4ccc01a7923351d5cc8811d1b95f6bd5000bd111f9355405e86c32cad'
IMPORT=ROOT/'import66-v2/worldmap'
FORENSIC=IMPORT/'forensic-output'
REVIEW=Path('/mnt/data/user/agent-state/the-traveler/import-forensic-independent-review-20261010-v1')
REPORT_SHA='9bce1923e0ba9cacbe64a7582e6bbb5d24647c5396cd2ca210cdc2f5d75b076e'
VERIFIER_SHA='a19848aa845ec95fc801cae6741f489535a5cb021c8053cd7a960a442bc6eadb'
TOOL_RECEIPT=IMPORT/'import-traveler-combined66-v2-worldmap-20261010-e56768365ffd4d1d81cd2de20f521c07-receipt.json'
TOOL_RECEIPT_SHA='fdf1bfde7c3d3652514c01c35a90d831498f62c87d68ce5691e570ae77e0f97b'
RED_SHA='1122c1a55b90a6d1a9449f952faa0cdfb5b4f613044c0b1bbd09cc6c94c6a8cb'
GFX_SHA='41509f630d04202af448699c7a0c70a9d1e41f3f8356bd1fb12fa6d34d58ee2a'
SWF_SHA='befd4cd3f95e0be0f61215c211e1234032f0a0ff2052f26a378a3cff6ef63d64'
OLD_DB=Path('/tmp/witcher-audit/manual-insertion61-library-readability-20261009-v3/LocalEditorStringDataBaseW3_UTF8_mod.db')
require=P.require

def forensic(report):
 require(report.get('kind')=='forensic_integrity_only_not_successful_import','Wrong forensic review kind')
 for key in ['sourceSWFExact','crcAndBoundsPassed','generatedListMatchesEmbeddedTextures','gfxTextureReferencesComplete','frameHeaderExact','allEightABCTagsByteExact','compressionAndDeclaredMovieTagBoundsPassed','threeInMemoryCRCMutantsRejected']:
  require(report.get(key)is True,'Forensic integrity gate failed: '+key)
 require(report.get('redswfSHA256')==RED_SHA and report.get('gfxSHA256')==GFX_SHA and report.get('sourceSWFSHA256')==SWF_SHA,'Forensic source/artifact pins differ')
 require(report.get('deploymentEligible')is False and report.get('nativeRuntimeVerified')is False and report.get('timeoutReceiptStatus')=='timeout-owned-process-stopped','Forensic claim boundary changed')
 require(report.get('externalImports')==0 and report.get('externalBuffers')==0 and report.get('embeddedTextureCount')==5,'Forensic asset coverage differs')
 require(len(report.get('textures',[]))==5 and all(t.get('sameAsSuccessful61')is True for t in report['textures']),'Texture equivalence failed')

def compatible_database(new):
 require(P.sha(OLD_DB)==P.PRIOR_DB,'Previous installed database source changed')
 old=sqlite3.connect('file:'+str(OLD_DB)+'?mode=ro',uri=True);db=sqlite3.connect('file:'+str(new)+'?mode=ro',uri=True)
 result={}
 try:
  for table in ['LANGUAGES','STRING_INFO','STRINGS']:
   before=collections.Counter(old.execute('SELECT * FROM '+table));after=collections.Counter(db.execute('SELECT * FROM '+table));require(not(before-after),'Prior DB row multiplicities removed: '+table);result[table]={'oldRows':sum(before.values()),'newRows':sum(after.values()),'priorRowsRetained':True}
 finally:old.close();db.close()
 return result

def build():
 P.validate_archive();require(P.sha(HERE.parent/'import66-deterministic/baselines/prior-native61-sha256.json')==P.PRIOR_SHA,'Native61 pins changed')
 protected=P.read(ROOT/'protected-five-before.json');prior=P.read(ROOT/'import66-deterministic/baselines/prior-native61-sha256.json');observed=P.read(ROOT/'clone-before.json')
 contract=P.load(ROOT/'import66-deterministic/worldmap/import-candidate.py');require(contract.protected_baseline(ROOT/'protected-five-before.json')==protected,'Protected snapshot shape differs');P.validate_observation(observed,protected,prior)
 require(P.read(IMPORT/'protected-before.json')==protected and P.read(IMPORT/'protected-after.json')==protected,'Timed-out operation changed protected files')
 require(P.sha(STAGE/'native-staged-source-hashes.json')==NATIVE_SHA,'Native66v5 manifest changed')
 P.validate_compile(P.read(ROOT/'compile66-v5/logs/compile-combined66-receipt.json'),P.read(ROOT/'compile66-v5/invocation.json'),NATIVE_SHA)
 require(P.sha(REVIEW/'report.json')==REPORT_SHA and P.sha(REVIEW/'verify.py')==VERIFIER_SHA,'Independent verifier evidence changed')
 report=P.read(REVIEW/'report.json');forensic(report)
 require(P.sha(FORENSIC/'panel_worldmap.redswf')==RED_SHA and P.sha(FORENSIC/'panel_worldmap.gfx')==GFX_SHA and P.sha(IMPORT/'panel_worldmap.candidate.swf')==SWF_SHA,'Exact forensic bytes changed')
 require(P.sha(TOOL_RECEIPT)==TOOL_RECEIPT_SHA,'Timeout receipt changed');receipt=P.read(TOOL_RECEIPT);require(receipt.get('Status')=='timeout-owned-process-stopped' and receipt.get('ExitCode')==-1,'Original timeout state was altered')
 sources=P.read(STAGE/'native-staged-source-hashes.json');require(len(sources)==66 and set(sources)==set(P.read(P.ARCHIVE/'payload/native-staged-source-hashes.json')),'Native membership changed');rows=[]
 for name,sha in sorted(sources.items()):
  source=STAGE/'source'/name;require(P.sha(source)==sha,'Native source changed: '+name);installed=hashlib.sha256(source.read_bytes().decode('utf-8-sig').encode('utf-8-sig')).hexdigest();old=observed['native'].get(name)
  if old is None or installed!=old['sha256']:rows.append(dict(path=old['path']if old else P.NATIVE_DIRS[1]+'/'+name,source=str(source),sourceSHA256=sha,utf8BOM=True,expectNew=old is None,expectedBeforeSHA256=old['sha256']if old else None))
 rel=P.ASSETS['worldmap'];rows.append(dict(path=rel,source=str(FORENSIC/'panel_worldmap.redswf'),sourceSHA256=RED_SHA,utf8BOM=False,expectNew=False,expectedBeforeSHA256=observed['assets'][rel]))
 db=P.ARCHIVE/'payload/LocalEditorStringDataBaseW3_UTF8_mod.db';require(P.sha(db)==P.DB_SHA,'Combined DB changed');compatibility=compatible_database(db);rows.append(dict(path=db.name,source=str(db),sourceSHA256=P.DB_SHA,utf8BOM=False,expectNew=False,expectedBeforeSHA256=P.PRIOR_DB))
 require(len(rows)==16 and sum(r['expectNew']for r in rows)==5,'Expected14 native changes,Map,DB and5 new modules')
 require(not any(r['path']==P.ASSETS['ingamemenu']for r in rows),'Menu61 must be retained in this variant')
 manifest={'schemaVersion':1,'diagnosticOnly':True,'productionEligible':False,'officialImportSucceeded':False,'cloneRoot':P.CLONE,'purpose':'Reversible isolated native66v5+Map66 diagnostic with unchanged Menu61','forensicReportSHA256':REPORT_SHA,'timeoutReceiptSHA256':TOOL_RECEIPT_SHA,'timeoutReceiptStatus':receipt['Status'],'timeoutReceiptExitCode':receipt['ExitCode'],'files':rows}
 provenance={'diagnosticOnly':True,'productionEligible':False,'WindowsOperationsPerformedByPreparer':False,'nativeCompileExitCode':0,'nativeManifestSHA256':NATIVE_SHA,'forensicReport':str(REVIEW/'report.json'),'forensicReportSHA256':REPORT_SHA,'timeoutReceipt':str(TOOL_RECEIPT),'timeoutReceiptSHA256':TOOL_RECEIPT_SHA,'timeoutReceiptStatus':receipt['Status'],'timeoutReceiptExitCode':receipt['ExitCode'],'menu61RetainedSHA256':observed['assets'][P.ASSETS['ingamemenu']],'databaseCompatibility':compatibility,'limitations':['Official import did not exit successfully; its timeout receipt remains unchanged.','GFX suffix beyond declared movie length remains opaque, as documented by the independent forensic review.','Native runtime behavior remains unverified.','Menu61 remains installed; latest Menu66 controls cannot be tested in this variant.']}
 return manifest,provenance

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();manifest,report=build();sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner');import deploy
 prepared=deploy.validate_manifest(manifest);a.out.mkdir(parents=True,exist_ok=False);(a.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');report['files']=len(prepared);report['manifestSHA256']=P.sha(a.out/'manifest.json');report['installedHashes']={x['path']:x['installedSHA256']for x in prepared};(a.out/'provenance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

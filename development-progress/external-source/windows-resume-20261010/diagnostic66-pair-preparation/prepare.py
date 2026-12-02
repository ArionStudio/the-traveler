"""Offline full-pair diagnostic manifest. Official import receipts remain failed."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
base=ROOT/'diagnostic66-map-preparation/prepare.py'
if hashlib.sha256(base.read_bytes()).hexdigest()!='9bfe94c478e11da25595d67634ee4e012cbe97e99a6dfebcb664c6469c483771':raise ValueError('Map diagnostic producer changed')
s=importlib.util.spec_from_file_location('map_diagnostic',base);D=importlib.util.module_from_spec(s);s.loader.exec_module(D);P=D.P;require=P.require
MENU=ROOT/'import66-deterministic/ingamemenu';FILES=MENU/'forensic-output';REVIEW=ROOT/'forensic-resource-verifier'
REPORT_SHA='a9e48ea568d9ab6eef93fca37288e6e46cad4e8fb90aad6c75b01bf622725cc9';VERIFIER_SHA='ba424382bcb49aa3b4bccab72863cd3e42c262cd31ffc5e35b340d6a497647b4'
RED_SHA='a5e2e5bef37b1a25a679f42ffc0b894588a048f94a193129fd6f236403034ec6';GFX_SHA='19aa01062449e7acbe7e99dd9679b7430b7c00d6e0344083786b92facbf9a2f6';SWF_SHA='84dced395b28fa30efbc279b1f780396dad8e592b6e4b40bd4d9428ec010b83e';BEFORE_SHA='347a03f62622ffd3d4fbe242a24d527f44157f2797fe8b09eb161904bcc751ec'
RECEIPT=MENU/'import-traveler-combined66-deterministic-ingamemenu-20261010-81453f72701d4922b2dab7cab660e758-receipt.json';RECEIPT_SHA='9641c8d310b267d4104b60303ce41c9cd5f303b3ac0c3ef58775176521d38b87'
def forensic(r):
 require(r.get('kind')=='ingamemenu' and r.get('purpose')=='isolated_diagnostic_runtime_probe_only','Wrong menu review scope')
 for key in ['exactReviewedSourceEmbedded','allOrderedABCsExact','crcBoundsAndCompleteConsumptionPassed','texturePayloadsAndNonlinkagePropertiesExactPrior','resourceNonlinkagePropertiesExactPrior','textureReferencesComplete','threeCRCMutantsRejected','diagnosticProbeStructurallySupported']:
  require(r.get(key)is True,'Menu forensic gate failed: '+key)
 require(r.get('redswfSHA256')==RED_SHA and r.get('gfxSHA256')==GFX_SHA and r.get('sourceSWFSHA256')==SWF_SHA and r.get('priorNativeSHA256')==BEFORE_SHA,'Menu forensic byte pins differ')
 require(r.get('abcCount')==1 and r.get('embeddedTextureCount')==24 and len(r.get('textures',[]))==24 and r.get('externalImports')==0 and r.get('externalBuffers')==0,'Menu forensic coverage differs')
 require(r.get('failedImportReceiptSHA256')==RECEIPT_SHA and r.get('failedImportStatus')=='timeout-owned-process-stopped' and r.get('failedImportExitCode')==-1,'Menu timeout state differs')
 require(r.get('successfulOfficialImport')is False and r.get('productionEligible')is False and r.get('nativeRuntimeVerified')is False,'Menu forensic claim boundary changed')
def build():
 manifest,provenance=D.build();require(P.sha(REVIEW/'menu-report.json')==REPORT_SHA and P.sha(REVIEW/'verify.py')==VERIFIER_SHA,'Menu forensic verifier/report changed');r=P.read(REVIEW/'menu-report.json');forensic(r)
 for path,sha in [(FILES/'panel_ingamemenu.redswf',RED_SHA),(FILES/'panel_ingamemenu.gfx',GFX_SHA),(MENU/'panel_ingamemenu.candidate.swf',SWF_SHA),(RECEIPT,RECEIPT_SHA)]:require(P.sha(path)==sha,'Menu forensic or receipt bytes changed: '+str(path))
 receipt=P.read(RECEIPT);require(receipt['Status']=='timeout-owned-process-stopped' and receipt['ExitCode']==-1,'Menu failed receipt changed')
 protected=P.read(ROOT/'protected-five-before.json');require(P.read(MENU/'protected-before.json')==protected and P.read(MENU/'protected-after.json')==protected,'Menu import protected hashes changed')
 observed=P.read(ROOT/'clone-before.json');rel=P.ASSETS['ingamemenu'];require(observed['assets'][rel]==BEFORE_SHA,'Expected Menu61 baseline differs')
 manifest['files'].append(dict(path=rel,source=str(FILES/'panel_ingamemenu.redswf'),sourceSHA256=RED_SHA,utf8BOM=False,expectNew=False,expectedBeforeSHA256=BEFORE_SHA));require(len(manifest['files'])==17,'Full diagnostic pair must have17 files')
 manifest['purpose']='Reversible isolated native66v5+Map66+Menu66 diagnostic';manifest['menuForensicReportSHA256']=REPORT_SHA
 manifest['failedImportReceipts']=[{'asset':'worldmap','path':str(D.TOOL_RECEIPT),'sha256':D.TOOL_RECEIPT_SHA,'status':'timeout-owned-process-stopped','exitCode':-1},{'asset':'ingamemenu','path':str(RECEIPT),'sha256':RECEIPT_SHA,'status':'timeout-owned-process-stopped','exitCode':-1}]
 provenance.pop('menu61RetainedSHA256');provenance['menuBeforeSHA256']=BEFORE_SHA;provenance['menuAfterSHA256']=RED_SHA;provenance['menuForensicReport']=str(REVIEW/'menu-report.json');provenance['menuForensicReportSHA256']=REPORT_SHA;provenance['failedImportReceipts']=manifest['failedImportReceipts'];provenance['limitations']=['Both official import operations timed out; their original failed receipts remain unchanged.','Map and Menu GFX suffixes beyond declared movie length remain opaque, as documented in forensic reports.','Native loading, rendering and gameplay behavior remain unverified; this is an isolated diagnostic installation.']
 return manifest,provenance
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();manifest,report=build();sys.path.insert(0,'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner');import deploy
 prepared=deploy.validate_manifest(manifest);args.out.mkdir(parents=True,exist_ok=False);(args.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');report['files']=len(prepared);report['manifestSHA256']=P.sha(args.out/'manifest.json');report['installedHashes']={x['path']:x['installedSHA256']for x in prepared};(args.out/'provenance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'manifest':str(args.out/'manifest.json'),'sha256':report['manifestSHA256'],'files':len(prepared),'diagnosticOnly':True,'productionEligible':False}))
if __name__=='__main__':main()

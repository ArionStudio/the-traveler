#!/usr/bin/env python3
"""Freeze a Linux-only script65 candidate, leaving the reviewed64 base untouched."""
import hashlib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/witcher-audit/combined-focus-choice-qr64-linux-20261010-v2')
BASE_PIN='82f1574369cf694c56b3d3dae2cec22c45666b9a63db42793705bf8878330d1c'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 out=Path(sys.argv[1]);assert not out.exists(),'Fresh output required'
 assert sha(BASE/'package-sha256.json')==BASE_PIN
 manifest=json.loads((BASE/'package-sha256.json').read_text())
 for rel,pin in manifest.items():assert sha(BASE/rel)==pin,rel
 out.mkdir(parents=True);(out/'checks').mkdir();(out/'implementation').mkdir()
 for name in ['proof.py','diagnostic.py','test-diagnostic.py','planner_decision_diagnostic.ws','test-native.py','prepare.py']:
  shutil.copy2(HERE/name,out/'implementation'/name)
 spec=importlib.util.spec_from_file_location('proof',HERE/'proof.py');proof=importlib.util.module_from_spec(spec);spec.loader.exec_module(proof)
 evidence=proof.prepare(out/'evidence')
 reviewPath=Path('/tmp/witcher-audit/native-decision-independent-review-20261010-v2/review.json')
 review=json.loads(reviewPath.read_text())
 for name,pin in review['sourceHashes'].items():assert sha(HERE/name)==pin,name
 shutil.copy2(reviewPath,out/'independent-review.json')
 for rel in proof.PINS:
  dest=out/'evidence/primary'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(proof.CACHE/rel,dest)
 for name in ['source-manifest.json','version-identity-private.json']:
  shutil.copy2(proof.CACHE/name,out/'evidence'/name)
 for name in ['facts.ws','journal.ws']:
  shutil.copy2(Path('/tmp/witcher-feasibility-current/scripts/game')/name,out/'evidence'/name)
 shutil.copy2(Path('/tmp/witcher-read-phase.py'),out/'evidence/phase-reader.py')
 shutil.copy2(HERE.parents[1]/'prepare-world-trail-assets.py',out/'evidence/crc-reader.py')
 (out/'source').mkdir();files=list((BASE/'source').glob('*.ws'));assert len(files)==64
 for p in files:shutil.copy2(p,out/'source'/p.name);assert sha(p)==sha(out/'source'/p.name)
 native=(HERE/'planner_decision_diagnostic.ws').read_text()
 assert '@wrapMethod'not in native and '@addField'not in native and 'saved var'not in native
 assert 'FactsAdd'not in native and 'FactsSet'not in native and 'FactsRemove'not in native and 'Invoke'not in native
 assert native.count('FactsQuerySum(')==6
 (out/'source/planner_decision_diagnostic.ws').write_text(native,encoding='utf-8-sig')
 for name in ['test-diagnostic.py','test-native.py']:
  command=[sys.executable,str(HERE/name)];r=subprocess.run(command,text=True,capture_output=True)
  (out/'checks'/f'{name}.stdout').write_text(r.stdout);(out/'checks'/f'{name}.stderr').write_text(r.stderr)
  assert r.returncode==0,(name,r.stderr)
 report={'schemaVersion':1,'status':'reviewed_static_mapping_and_source_tested_opt_in_native_diagnostic','base':str(BASE),'baseManifestSHA256':BASE_PIN,'baseEntriesVerified':len(manifest),'preservedNativeScripts':64,'candidateNativeScripts':65,'newNativeScriptSHA256':sha(out/'source/planner_decision_diagnostic.ws'),'nativeCompileVerified':False,'runtimeVerified':False,'productionMappingValidated':False,'productionRows':0,'historyWrites':False,'nativeFactWrites':False,'autoRunHooks':False,'windowsOperations':False,'checks':{'offlineCases':12,'actualNativeSourceCases':10,'nativeBehaviorMutantsRejected':5,'rawProofMutantsRejected':6},'entryPoint':'traveler_decision_diagnostic(positive_integer_token)','entryUsage':'Explicit console call only after a separately authorized native compilation/install. No automatic activation. The current native quest and Lodge objective must be revealed.','futureAcceptance':['Validate exact installed cooked graph/build identity against these REDkit source pins.','Compile and load the script without introducing automatic hooks.','Observe independently grounded opposite real saved states for alone and together, plus before-choice, shared-completion-only, older save reload and different world/load.','Confirm raw QuerySum values and persistence/lifetime across real save/reload; generated fact injection is not accepted evidence.','Retain conflict/unknown on both-positive, missing branch fact, context drift and unestablished subject.','Only after separate per-option review consider a production predicate. Branch objective/route consequences need their own source evidence.'],'limitations':evidence['limitations']}
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 pins={str(p.relative_to(out)):sha(p)for p in sorted(out.rglob('*'))if p.is_file()}
 (out/'package-sha256.json').write_text(json.dumps(pins,indent=2)+'\n')
 print(json.dumps({'output':str(out),'manifestSha256':sha(out/'package-sha256.json'),'reportSha256':sha(out/'report.json'),'newScriptSHA256':report['newNativeScriptSHA256'],'entries':len(pins)},indent=2))
if __name__=='__main__':main()

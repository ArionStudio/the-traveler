#!/usr/bin/env python3
"""Compose reviewed choice and QR features over the frozen quest-focus artifact."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];JAR=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
CHOICE=Path('/tmp/witcher-audit/conditional-choice64-linux-20261010-v3');QR=Path('/tmp/witcher-audit/citation-qr64-linux-20261010-v4');OLD=Path('/tmp/witcher-audit/source-citation64-linux-20261010-v3')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def pins(base):
 for n,h in json.loads((base/'package-sha256.json').read_text()).items():
  if sha(base/n)!=h:raise ValueError('Reviewed package changed '+str(base/n))
def prepare(base,out):
 base=base.resolve();out=out.resolve()
 if out.exists() or not out.is_relative_to(Path('/tmp/witcher-audit')):raise ValueError('Fresh private output required')
 for p in [base,CHOICE,QR,OLD]:pins(p)
 out.mkdir(mode=0o700);checks=out/'checks';checks.mkdir();gate=out/'gate';gate.mkdir();frozen=out/'composition';frozen.mkdir()
 def run(name,cmd,reject=False):
  r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=300)
  (checks/(name+'.command.json')).write_text(json.dumps(list(map(str,cmd)),indent=2)+'\n');(checks/(name+'.stdout')).write_text(r.stdout);(checks/(name+'.stderr')).write_text(r.stderr);print(name,r.returncode,flush=True)
  if (r.returncode==0)==reject:raise ValueError(name+' failed '+r.stderr[-2500:])
  return r
 shutil.copyfile(ROOT/'compose-journal-browser.py',frozen/'compose-journal-browser.py')
 for directory,fragment in [('conditional-choice-v1','PlannerConditionalChoices.as.inc'),('source-citation-qr-v1','PlannerCitationQR.as.inc')]:
  d=frozen/'candidates'/directory;d.mkdir(parents=True)
  for name in ['compose.py',fragment]:shutil.copyfile(HERE.parent/directory/name,d/name)
 cc=load('combined_frozen_cc',frozen/'candidates/conditional-choice-v1/compose.py');qr=load('combined_frozen_qr',frozen/'candidates/source-citation-qr-v1/compose.py')
 shutil.copyfile(qr.MATRIX,frozen/'matrix.json');qr.MATRIX=frozen/'matrix.json'
 # Frozen composers must reproduce the independently reviewed standalone maps.
 assert cc.compose((OLD/'MapMenu.as').read_text())[0]==(CHOICE/'MapMenu.as').read_text()
 assert qr.compose((OLD/'MapMenu.as').read_text())[0]==(QR/'MapMenu.as').read_text()
 original=base/'panel_worldmap.candidate.swf';text=(base/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as').read_text()
 text,cc_changed=cc.compose(text);text,qr_changed=qr.compose(text);changed=sorted(set(cc_changed+qr_changed))
 p=out/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';p.parent.mkdir(parents=True);p.write_text(text);(out/'MapMenu.as').write_text(text)
 names=sorted(set(cc.J.methods((frozen/'candidates/conditional-choice-v1/PlannerConditionalChoices.as.inc').read_text(),r'\w+',None))|set(qr.J.methods(qr.fragment(),r'\w+',None)))
 for n in ['VerifyManagement.java','VerifyOwnedBytecode.java','VerifyAllMap.java','MutateInsertionArtifact.java']:shutil.copyfile(base/'gate'/n,gate/n)
 verify=(HERE.parent/'manual-insertion-v1/VerifyInsertionAssets.java').read_text().replace('VerifyInsertionAssets','VerifyCombinedAssets');quote=lambda a:','.join(json.dumps(v)for v in a)
 verify=verify.replace('||x.getABC().findClassByName("TravelerManualSelection")>=0','')
 verify=re.sub(r'Set<String> mapChanged=Set.of\([^;]+;','Set<String> mapChanged=Set.of('+quote(changed+['iinit'])+');',verify)
 verify=re.sub(r'Set<String> adapterChanged=Set.of\([^;]+;','Set<String> adapterChanged=Set.of();',verify)
 verify=re.sub(r'Set<String> expected=Set.of\([^;]+;','Set<String> expected=Set.of('+quote(names)+');',verify)
 verify=verify.replace('m.startsWith("pi")||k.startsWith("TravelerManualSelection/")&&(m.equals("insertionSuggestion")||m.equals("insert"))','expected.contains(m)')
 (gate/'VerifyCombinedAssets.java').write_text(verify)
 # Source behavior also executes the exact composed candidate.
 run('source-choice',[sys.executable,HERE.parent/'conditional-choice-v1/test-choice.py','--emitted',out/'MapMenu.as','--planner-source',base/'TravelerJourneyPlanner.as'])
 run('source-qr',[sys.executable,HERE.parent/'source-citation-qr-v1/test-qr.py','--emitted',out/'MapMenu.as'])
 run('source-combined-policy-journey',[sys.executable,HERE/'test-emitted.py','--artifact',base,'--combined','--map-source',out/'MapMenu.as'])
 run('compile-gates',['javac','-cp',JAR,*sorted(gate.glob('*.java'))]);candidate=out/'panel_worldmap.candidate.swf'
 run('compile-map',['java','-jar',JAR,'-onerror','abort','-importScript',original,candidate,out/'scripts']);cp=str(JAR)+':'+str(gate)
 preservation=json.loads(run('preservation',['java','-cp',cp,'VerifyCombinedAssets',original,candidate]).stdout);structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMap',candidate]).stdout)
 for mode in ['opcode','maxstack']:
  mutant=out/(mode+'.mutant.swf');run('emit-'+mode,['java','-cp',cp,'MutateInsertionArtifact',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'VerifyCombinedAssets',original,mutant],True)
 run('export',['java','-jar',JAR,'-onerror','abort','-export','script',out/'readback',candidate]);readback=out/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as'
 run('emitted-choice',[sys.executable,HERE.parent/'conditional-choice-v1/test-choice.py','--emitted',readback,'--planner-source',out/'readback/scripts/TravelerJourneyPlanner.as'])
 run('emitted-qr',[sys.executable,HERE.parent/'source-citation-qr-v1/test-qr.py','--emitted',readback])
 # Menu is copied unchanged only for the shared emitted preference/onboarding harness.
 shutil.copytree(base/'menu-readback',out/'menu-readback');shutil.copyfile(base/'panel_ingamemenu.candidate.swf',out/'panel_ingamemenu.candidate.swf')
 run('emitted-focus-settings-journey',[sys.executable,HERE/'test-emitted.py','--artifact',out,'--combined'])
 shutil.copytree(base/'source',out/'source')
 for name in ['native-staged-source-hashes.json','LocalEditorStringDataBaseW3_UTF8_mod.db','TravelerJourneyPlanner.as']:shutil.copyfile(base/name,out/name)
 report=dict(schemaVersion=1,kind='quest_focus_choice_qr_linux_combined_map',baseline=str(base),baselineMapSHA256=sha(original),candidateMapSHA256=sha(candidate),menuUnchangedSHA256=sha(base/'panel_ingamemenu.candidate.swf'),changedMapMethods=changed,addedMapMethods=names,preservation=preservation,structure=structure,emittedChoiceCases=19,emittedQRCases=9,emittedFocusCases=18,emittedSettingsCases=25,emittedOnboardingCases=23,emittedJourneyRegressionCases=23,emittedJourneyGlueCases=9,artifactMutantsRejected=2,nativeSourcesUnchanged=True,nativeSourceCount=64,localizationUnchanged=True,nativeSequenceProducerAvailable=False,nativeChoiceProducerAvailable=False,nativeRuntimeVerified=False,WindowsOperationsPerformed=False,installedFilesChanged=False)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');(out/'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():sha(p)for p in sorted(out.rglob('*'))if p.is_file()and p.name!='package-sha256.json'},indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();prepare(a.base,a.out)

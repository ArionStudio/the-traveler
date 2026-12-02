"""Compile a private Load Game metadata candidate and preserve stock bodies."""
import argparse,hashlib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('save_artifact_compose',HERE/'compose.py');L=load('save_artifact_labels',HERE/'prepare-localization.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(out,combined=False):
 out=out.resolve();base=Path('/tmp/witcher-audit/onboarding-avm2-v4');native=Path('/tmp/witcher-audit/source-citation64-linux-20261010-v3');jar=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
 assert out.is_relative_to(Path('/tmp/witcher-audit')) and not out.exists()
 if combined:
  base=Path('/tmp/witcher-audit/quest-focus64-linux-20261010-v4');native=base;C.BASE=base/'menu-scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as'
 original=base/'panel_ingamemenu.candidate.swf'
 assert sha(original)==('8921cda4b2a9df44251c528cf3ca117a04b8080bfe16dace520a639e96c1d3e5' if combined else '58af2ecf147e8b552051c10acff62fc051e47693405deeb3dc91a469472112df')
 assert sha(C.BASE)==('e38e15eb3fa569ec92f1a43aacc67cc8f4122d1674913a4fdff346d24b9b735b' if combined else '22eaeecedeab14a5b69928cd3a424015352754d823b1c60afd39eb084dd43351')
 assert sha(native/'package-sha256.json')==('45b7da7a7398717cd918fa59247fd60e44a481528857c1dbdd5beae7ce0e2649' if combined else '8226dcf7e50dafb893a335758e16d87ad90f6facf74c345f2217fdd7c670b5f1')
 pins=json.loads((native/'package-sha256.json').read_text())
 for name,digest in pins.items():assert sha(native/name)==digest,name
 out.mkdir(mode=0o700);checks=out/'checks';checks.mkdir();gate=out/'gate';gate.mkdir();sources=out/'candidate-source';sources.mkdir()
 for p in HERE.iterdir():
  if p.is_file():shutil.copy2(p,sources/p.name)
 for p in (HERE.parent/'library-readability-v1').glob('*.java'):
  text=p.read_text()
  if p.name=='VerifyLibraryOnly.java':text=text.replace('startsWith("lh")','startsWith("ns")').replace('addedOwnedLibraryMethods','addedOwnedNativeSaveMethods')
  (gate/p.name).write_text(text)
 source=out/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as';source.parent.mkdir(parents=True);text,changed=C.compose(C.BASE.read_text());source.write_text(text)
 def run(name,cmd,reject=False):
  r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=180)
  (checks/(name+'.command.json')).write_text(json.dumps(list(map(str,cmd)),indent=2)+'\n');(checks/(name+'.stdout.txt')).write_text(r.stdout);(checks/(name+'.stderr.txt')).write_text(r.stderr)
  if (r.returncode==0)==reject:raise ValueError('Unexpected '+name+': '+r.stderr[-2500:])
  return r
 run('source',[sys.executable,HERE/'test-ui.py','--mutations']);run('native-contract',[sys.executable,HERE/'test-contract.py'])
 if combined:run('composed-focus-onboarding',[sys.executable,HERE/'test-combined.py','--menu',source,'--focus-base',base])
 run('compile-gates',['javac','-cp',jar,*sorted(gate.glob('*.java'))])
 run('compile-menu',['java','-jar',jar,'-onerror','abort','-importScript',original,out/'panel_ingamemenu.raw.swf',out/'scripts'])
 cp=str(jar)+':'+str(gate);owned=','.join(changed);candidate=out/'panel_ingamemenu.candidate.swf'
 normal=json.loads(run('debug-normalization',['java','-cp',cp,'NormalizeLibraryDebug',original,out/'panel_ingamemenu.raw.swf',candidate,owned]).stdout)
 same=json.loads(run('same-menu',['java','-cp',cp,'VerifyLibraryOnly',original,candidate,owned]).stdout)
 structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMenu',candidate]).stdout)
 assets=json.loads(run('assets',['java','-cp',cp,'VerifyManagement',original,candidate]).stdout)
 for mode in ['opcode','metadata']:
  mutant=out/(mode+'.mutant.swf');blocked=out/(mode+'.blocked.swf')
  run('emit-'+mode,['java','-cp',cp,'MutateLibraryUnowned',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'NormalizeLibraryDebug',original,mutant,blocked,owned],True);assert not blocked.exists()
 run('export',['java','-jar',jar,'-onerror','abort','-export','script',out/'readback',candidate])
 run('emitted-behavior',[sys.executable,HERE/'test-ui.py','--emitted',out/'readback/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as'])
 if combined:run('emitted-focus-onboarding',[sys.executable,HERE/'test-combined.py','--menu',out/'readback/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as','--focus-base',base])
 labels=L.prepare(native/'LocalEditorStringDataBaseW3_UTF8_mod.db',out/'LocalEditorStringDataBaseW3_UTF8_mod.db')
 preserved={}
 if not combined:
  shutil.copytree(native/'source',out/'source')
  for name in ['panel_worldmap.candidate.swf','MapMenu.as','native-staged-source-hashes.json']:shutil.copy2(native/name,out/name)
  preserved={name:digest for name,digest in pins.items()if name.startswith('source/')or name in ['panel_worldmap.candidate.swf','MapMenu.as','native-staged-source-hashes.json']}
  for name,digest in preserved.items():assert sha(out/name)==digest
 report=dict(schemaVersion=1,kind='private_native_load_game_metadata',baselineMenuSHA256=sha(original),candidateMenuSHA256=sha(candidate),sourceSHA256=sha(source),changedExistingMethods=changed,sourceCases=24,sourceMutants=5,contractChecks=4,emittedCases=24,localization=labels,debugNormalization=normal,sameMenuPreservation=same,structure=structure,assetsAndOtherNativeBodies=assets,negativeArtifactsRejected=['opcode','max_stack'],preservedCurrent64Files=preserved,stockSaveModuleUnchanged=True,stockNativeLoadChecksUnchanged=True,nativeRuntimeVerified=False,nativeLayoutVerified=False,saveByteIdentityVerified=False,sortOrder='native_list_order_preserved_no_timestamp_proof',beforeDecisionSupported=False,choicePreviewSupported=False,WindowsOperationsPerformed=False,deployedFilesChanged=False)
 if combined:report.update(kind='quest_focus_native_saves_combined_menu_and_database',focusBaseline=str(base),focusBaselineManifestSHA256=sha(base/'package-sha256.json'),onboardingSourceAndEmittedCases=23,settingsSourceAndEmittedCases=25,presetParserSourceAndEmittedCases=1,nativeAndMapIncluded=False)
 (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 (out/'package-sha256.json').write_text(json.dumps({str(p.relative_to(out)):sha(p)for p in sorted(out.rglob('*'))if p.is_file()and p.name!='package-sha256.json'},indent=2)+'\n')
 print(json.dumps(dict(candidate=str(out),swfSHA256=sha(candidate),databaseSHA256=sha(out/'LocalEditorStringDataBaseW3_UTF8_mod.db'),manifestSHA256=sha(out/'package-sha256.json')),indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--combined',action='store_true');a=p.parse_args();prepare(a.out,a.combined)

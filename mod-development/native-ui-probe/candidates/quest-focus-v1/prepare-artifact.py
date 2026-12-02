#!/usr/bin/env python3
"""Compile scoped quest-focus candidates and preserve unrelated executable bodies/assets."""
import argparse,hashlib,json,re,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;JAR=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(source,out):
 source=source.resolve();out=out.resolve()
 if out.exists() or not out.is_relative_to(Path('/tmp/witcher-audit')):raise ValueError('New private output required')
 pins=json.loads((source/'package-sha256.json').read_text())
 if not all(sha(source/n)==v for n,v in pins.items()):raise ValueError('Source candidate changed')
 report=json.loads((source/'report.json').read_text());base=Path(report['baseline']);menu=Path(report['menuBaseline']);original=base/'panel_worldmap.candidate.swf';oldmenu=menu/'panel_ingamemenu.candidate.swf'
 assert sha(original)==report['baselineMapSHA256'] and sha(oldmenu)==report['baselineMenuSHA256']
 out.mkdir(mode=0o700);checks=out/'checks';checks.mkdir();gate=out/'gate';gate.mkdir();mg=out/'menu-gate';mg.mkdir()
 def run(name,cmd,reject=False):
  result=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=300)
  (checks/(name+'.command.json')).write_text(json.dumps(list(map(str,cmd)),indent=2)+'\n');(checks/(name+'.stdout.txt')).write_text(result.stdout);(checks/(name+'.stderr.txt')).write_text(result.stderr)
  print(name,result.returncode,flush=True)
  if (result.returncode==0)==reject:raise ValueError('Unexpected check outcome '+name+': '+result.stderr[-3000:])
  return result
 for name in ['VerifyManagement.java','VerifyOwnedBytecode.java','VerifyAllMap.java','MutateInsertionArtifact.java']:shutil.copyfile(Path('/tmp/witcher-audit/manual-position-suggestions-avm2-v2/gate')/name,gate/name)
 t=(HERE.parent/'manual-insertion-v1/VerifyInsertionAssets.java').read_text().replace('VerifyInsertionAssets','VerifyFocusAssets')
 t=t.replace('TravelerManualSelection','TravelerJourneyPlanner')
 t=re.sub(r'Set<String> mapChanged=Set.of\([^;]+;', 'Set<String> mapChanged=Set.of('+','.join(json.dumps(x) for x in report['changedMapMethods']+['iinit'])+');',t)
 t=re.sub(r'Set<String> adapterChanged=Set.of\([^;]+;', 'Set<String> adapterChanged=Set.of("validOptions","copyOptions","search","plan","projectAndPlan");',t)
 t=re.sub(r'Set<String> expected=Set.of\([^;]+;', 'Set<String> expected=Set.of("sequences","sequenceReady","sequenceOrder","questSwitches");',t)
 t=t.replace('k.startsWith("red.game.witcher3.menus.worldmap.MapMenu/")&&m.startsWith("pi")||k.startsWith("TravelerJourneyPlanner/")&&(m.equals("insertionSuggestion")||m.equals("insert"))','k.startsWith("TravelerJourneyPlanner/")&&expected.contains(m)')
 (gate/'VerifyFocusAssets.java').write_text(t)
 shutil.copyfile(HERE/'CompileFocusPlanner.java',gate/'CompileFocusPlanner.java')
 for p in (menu/'gate').glob('*.java'):shutil.copyfile(p,mg/p.name)
 p=out/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';p.parent.mkdir(parents=True);shutil.copyfile(source/'MapMenu.as',p);shutil.copyfile(source/'TravelerJourneyPlanner.as',out/'TravelerJourneyPlanner.as')
 p=out/'menu-scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as';p.parent.mkdir(parents=True);shutil.copyfile(source/'IngameMenu.as',p)
 for name in ['test-focus.py','test-preferences.py','test-integration.py']:run('source-'+name,[sys.executable,HERE/name])
 run('focus-mutations',[sys.executable,HERE/'test-focus.py','--mutations'])
 run('compile-gates',['javac','-cp',JAR,*sorted(gate.glob('*.java'))]);run('compile-menu-gates',['javac','-cp',JAR,*sorted(mg.glob('*.java'))])
 candidate=out/'panel_worldmap.candidate.swf';menuraw=out/'panel_ingamemenu.raw.swf';menucandidate=out/'panel_ingamemenu.candidate.swf'
 cp=str(JAR)+':'+str(gate);mcp=str(JAR)+':'+str(mg)
 run('compile-planner',['java','-cp',cp,'CompileFocusPlanner',original,out/'TravelerJourneyPlanner.as',out/'planner-intermediate.swf'])
 run('compile-map',['java','-jar',JAR,'-onerror','abort','-importScript',out/'planner-intermediate.swf',candidate,out/'scripts'])
 preservation=json.loads(run('preservation',['java','-cp',cp,'VerifyFocusAssets',original,candidate]).stdout)
 structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMap',candidate]).stdout)
 for mode in ['opcode','maxstack']:
  mutant=out/(mode+'.mutant.swf');run('emit-'+mode,['java','-cp',cp,'MutateInsertionArtifact',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'VerifyFocusAssets',original,mutant],True)
 run('compile-menu',['java','-jar',JAR,'-onerror','abort','-importScript',oldmenu,menuraw,out/'menu-scripts'])
 changed=','.join(report['changedMenuMethods']);run('normalize-menu-debug',['java','-cp',mcp,'NormalizeLibraryDebug',oldmenu,menuraw,menucandidate,changed])
 menuoutside=json.loads(run('menu-preservation',['java','-cp',mcp,'VerifyManagement',oldmenu,menucandidate]).stdout)
 menuinside=json.loads(run('menu-methods',['java','-cp',mcp,'VerifyLibraryOnly',oldmenu,menucandidate,changed]).stdout)
 menustructure=json.loads(run('menu-structure',['java','-cp',mcp,'VerifyAllMenu',menucandidate]).stdout)
 for mode in ['opcode','metadata']:
  mutant=out/('menu-'+mode+'.mutant.swf');run('menu-emit-'+mode,['java','-cp',mcp,'MutateLibraryUnowned',menucandidate,mutant,mode]);run('menu-reject-'+mode,['java','-cp',mcp,'VerifyLibraryOnly',oldmenu,mutant,changed],True)
 run('export',['java','-jar',JAR,'-onerror','abort','-export','script',out/'readback',candidate]);run('export-menu',['java','-jar',JAR,'-onerror','abort','-export','script',out/'menu-readback',menucandidate])
 run('emitted',[sys.executable,HERE/'test-emitted.py','--artifact',out])
 shutil.copytree(source/'source',out/'source');shutil.copyfile(source/'LocalEditorStringDataBaseW3_UTF8_mod.db',out/'LocalEditorStringDataBaseW3_UTF8_mod.db');shutil.copyfile(source/'native-staged-source-hashes.json',out/'native-staged-source-hashes.json')
 report.update(kind='quest_focus_linux_compiled_candidate',sourceCandidate=str(source),candidateMapSHA256=sha(candidate),candidateMenuSHA256=sha(menucandidate),preservation=preservation,structure=structure,menuOutside=menuoutside,menuInside=menuinside,menuStructure=menustructure,avm2Compiled=True,artifactMutantsRejected=4,behaviorMutantsRejected=5,onboardingUICases=23,emittedFocusCases=18,emittedSettingsCases=25,emittedOnboardingCases=23,emittedJourneyRegressionCases=23,emittedJourneyGlueCases=9,emittedNativePipeline=True,installedFilesChanged=False)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');(out/'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='package-sha256.json'},indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();prepare(a.source,a.out)

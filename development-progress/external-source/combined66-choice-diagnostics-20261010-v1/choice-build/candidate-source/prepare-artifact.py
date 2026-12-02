"""Build a separate Linux candidate. Never touch an installed game or Windows."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];BASE=Path('/tmp/witcher-audit/combined-focus-choice-qr64-linux-20261010-v2');MENU=Path('/tmp/witcher-audit/native-save-quest-focus-menu-linux-20261010-v1');JAR=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def prepare(out):
 if out.exists() or not out.resolve().is_relative_to(Path('/tmp/witcher-audit')):raise ValueError('Fresh private output required')
 for base in [BASE,MENU]:
  for n,h in json.loads((base/'package-sha256.json').read_text()).items():assert sha(base/n)==h,(base,n)
 out.mkdir(mode=0o700);checks=out/'checks';checks.mkdir();gate=out/'gate';gate.mkdir();frozen=out/'candidate-source';frozen.mkdir()
 for p in sorted(HERE.glob('*')):
  if p.is_file():shutil.copyfile(p,frozen/p.name)
 def run(name,cmd,reject=False):
  r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=300);(checks/(name+'.command.json')).write_text(json.dumps(list(map(str,cmd)),indent=2)+'\n');(checks/(name+'.stdout')).write_text(r.stdout);(checks/(name+'.stderr')).write_text(r.stderr);print(name,r.returncode,flush=True)
  if (r.returncode==0)==reject:raise ValueError(name+' failed '+r.stderr[-3000:])
  return r
 C=load('prepare_planned_map',HERE/'compose.py');N=load('prepare_planned_native',HERE/'compose-native.py');L=load('prepare_planned_locale',HERE/'prepare-localization.py')
 original=BASE/'panel_worldmap.candidate.swf';text,changed=C.compose((BASE/'MapMenu.as').read_text());mapfile=out/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';mapfile.parent.mkdir(parents=True);mapfile.write_text(text);(out/'MapMenu.as').write_text(text)
 names=sorted(C.J.methods((HERE/'PlannerChoicePlans.as.inc').read_text(),r'\w+',None))
 native=N.compose(BASE/'source');(out/'source').mkdir()
 for n,s in native.items():(out/'source'/n).write_text(s)
 nativeChanged=[n for n in native if not (BASE/'source'/n).exists() or sha(out/'source'/n)!=sha(BASE/'source'/n)]
 assert nativeChanged==sorted(nativeChanged) or set(nativeChanged)=={'planner_checkpoint_state.ws','planner_branch_plans.ws','planner_route_policy.ws','traveler_isolated_persistence.ws','planner_choice_intents.ws'}
 (out/'native-staged-source-hashes.json').write_text(json.dumps({n:sha(out/'source'/n)for n in sorted(native)},indent=2)+'\n')
 locale=L.prepare(MENU/'LocalEditorStringDataBaseW3_UTF8_mod.db',out/'LocalEditorStringDataBaseW3_UTF8_mod.db')
 for n in ['VerifyManagement.java','VerifyOwnedBytecode.java','VerifyAllMap.java','MutateInsertionArtifact.java']:shutil.copyfile(BASE/'gate'/n,gate/n)
 verify=(HERE.parent/'manual-insertion-v1/VerifyInsertionAssets.java').read_text().replace('VerifyInsertionAssets','VerifyChoicePlansAssets');quote=lambda a:','.join(json.dumps(v)for v in a)
 verify=verify.replace('||x.getABC().findClassByName("TravelerManualSelection")>=0','');verify=re.sub(r'Set<String> mapChanged=Set.of\([^;]+;','Set<String> mapChanged=Set.of('+quote(changed+['iinit'])+');',verify);verify=re.sub(r'Set<String> adapterChanged=Set.of\([^;]+;','Set<String> adapterChanged=Set.of();',verify);verify=re.sub(r'Set<String> expected=Set.of\([^;]+;','Set<String> expected=Set.of('+quote(names)+');',verify);verify=verify.replace('m.startsWith("pi")||k.startsWith("TravelerManualSelection/")&&(m.equals("insertionSuggestion")||m.equals("insert"))','expected.contains(m)');(gate/'VerifyChoicePlansAssets.java').write_text(verify)
 for n in ['ui','controls','policy','native']:run('source-'+n,[sys.executable,HERE/('test-'+n+'.py')])
 run('source-existing-choices',[sys.executable,HERE.parent/'conditional-choice-v1/test-choice.py','--emitted',mapfile,'--planner-source',BASE/'TravelerJourneyPlanner.as'])
 run('compile-gates',['javac','-cp',JAR,*sorted(gate.glob('*.java'))]);candidate=out/'panel_worldmap.candidate.swf'
 run('compile-map',['java','-jar',JAR,'-onerror','abort','-importScript',original,candidate,out/'scripts']);cp=str(JAR)+':'+str(gate)
 preservation=json.loads(run('preservation',['java','-cp',cp,'VerifyChoicePlansAssets',original,candidate]).stdout);structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMap',candidate]).stdout)
 for mode in ['opcode','maxstack']:
  mutant=out/(mode+'.mutant.swf');run('emit-'+mode,['java','-cp',cp,'MutateInsertionArtifact',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'VerifyChoicePlansAssets',original,mutant],True)
 run('export',['java','-jar',JAR,'-onerror','abort','-export','script',out/'readback',candidate]);readback=out/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as'
 for n in ['ui','controls','policy']:run('emitted-'+n,[sys.executable,HERE/('test-'+n+'.py'),'--emitted',readback])
 run('emitted-existing-choices',[sys.executable,HERE.parent/'conditional-choice-v1/test-choice.py','--emitted',readback,'--planner-source',out/'readback/scripts/TravelerJourneyPlanner.as'])
 run('emitted-qr',[sys.executable,HERE.parent/'source-citation-qr-v1/test-qr.py','--emitted',readback])
 shutil.copytree(MENU/'readback',out/'menu-readback');shutil.copyfile(MENU/'panel_ingamemenu.candidate.swf',out/'panel_ingamemenu.candidate.swf');shutil.copyfile(BASE/'TravelerJourneyPlanner.as',out/'TravelerJourneyPlanner.as')
 run('emitted-focus-settings-onboarding-journey',[sys.executable,HERE/'test-regressions.py','--artifact',out])
 for p in sorted(frozen.iterdir()):assert sha(p)==sha(HERE/p.name),p.name
 report=dict(schemaVersion=1,baseline=str(BASE),mapSHA256=sha(candidate),databaseSHA256=sha(out/'LocalEditorStringDataBaseW3_UTF8_mod.db'),menuSHA256=sha(out/'panel_ingamemenu.candidate.swf'),changedMapMethods=changed,addedMapMethods=names,nativeSourceCount=len(native),nativeChanged=nativeChanged,locale=locale,preservation=preservation,structure=structure,productionChoiceMappings=0,productionApplyGate=False,nativeRuntimeVerified=False,nativeSaveReloadVerified=False,WindowsOperationsPerformed=False,installedFilesChanged=False)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');(out/'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():sha(p)for p in sorted(out.rglob('*'))if p.is_file()and p.name!='package-sha256.json'},indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();prepare(a.out.resolve())

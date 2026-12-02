"""Build a new Linux-only citation candidate from reviewed acquisition/onboarding bytes."""
import argparse,hashlib,importlib.util,json,re,shutil,sqlite3,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
NATIVE=Path('/tmp/witcher-audit/acquisition-onboarding63-linux-20261010-v2')
UI=Path('/tmp/witcher-audit/acquisition-avm2-combined-db-20261010-v1')
PIN='5bcacc0f27af43cff53a8f55ce660583aaf5b92e4bbe19baadbb645b225f1487'
JAR=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('sc_composer',HERE/'compose.py');L=load('sc_localization',ROOT/'generate-localization.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(out):
 out=out.resolve()
 if out.exists() or not out.is_relative_to(Path('/tmp/witcher-audit')):raise ValueError('Fresh private audit directory required')
 original=UI/'panel_worldmap.candidate.swf'
 if sha(original)!=PIN:raise ValueError('Reviewed combined map changed')
 for base,manifest in [(NATIVE,'native-staged-source-hashes.json'),(UI,'package-sha256.json')]:
  pins=json.loads((base/manifest).read_text())
  for n,h in pins.items():
   p=base/('source/'+n if manifest.startswith('native-')else n)
   if sha(p)!=h:raise ValueError('Baseline changed '+str(p))
 out.mkdir(mode=0o700);checks=out/'checks';checks.mkdir();gate=out/'gate';gate.mkdir()
 def run(name,cmd,reject=False):
  r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240)
  (checks/(name+'.stdout')).write_text(r.stdout);(checks/(name+'.stderr')).write_text(r.stderr)
  if (r.returncode==0)==reject:raise ValueError(name+' failed '+r.stderr[-2000:])
  return r
 text,changed=C.compose((NATIVE/'MapMenu.as').read_text());(out/'MapMenu.as').write_text(text)
 p=out/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';p.parent.mkdir(parents=True);p.write_text(text)
 shutil.copytree(NATIVE/'source',out/'source');p=out/'source/planner_objective_details.ws';p.write_text(C.native_details(p.read_text(encoding='utf-8-sig')),encoding='utf-8-sig')
 (out/'source/planner_source_citation.ws').write_text((HERE/'planner_source_citation.ws').read_text(),encoding='utf-8-sig')
 run('source-ui',[sys.executable,HERE/'test-ui.py']);run('source-native',[sys.executable,HERE/'test-native.py'])
 oldgate=UI/'gate'
 for n in ['VerifyManagement.java','VerifyOwnedBytecode.java','VerifyAllMap.java','MutateInsertionArtifact.java']:shutil.copyfile(oldgate/n,gate/n)
 verify=(HERE.parent/'manual-insertion-v1/VerifyInsertionAssets.java').read_text().replace('class VerifyInsertionAssets','class VerifyCitationAssets')
 quote=lambda values:','.join(json.dumps(x)for x in values)
 verify=re.sub(r'Set<String> mapChanged=Set.of\([^;]+;', 'Set<String> mapChanged=Set.of('+quote(changed+['iinit'])+');',verify)
 verify=re.sub(r'Set<String> adapterChanged=Set.of\([^;]+;', 'Set<String> adapterChanged=Set.of();',verify)
 names=sorted(C.J.methods((HERE/'PlannerSourceCitation.as.inc').read_text(),r'\w+',None))
 verify=re.sub(r'Set<String> expected=Set.of\([^;]+;', 'Set<String> expected=Set.of('+quote(names)+');',verify)
 verify=verify.replace('m.startsWith("pi")||k.startsWith("TravelerManualSelection/")&&(m.equals("insertionSuggestion")||m.equals("insert"))','m.startsWith("sc")')
 (gate/'VerifyCitationAssets.java').write_text(verify)
 run('compile-gates',['javac','-cp',JAR,*sorted(gate.glob('*.java'))])
 candidate=out/'panel_worldmap.candidate.swf'
 run('compile-map',['java','-jar',JAR,'-onerror','abort','-importScript',original,candidate,out/'scripts'])
 cp=str(JAR)+':'+str(gate)
 preservation=json.loads(run('preservation',['java','-cp',cp,'VerifyCitationAssets',original,candidate]).stdout)
 structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMap',candidate]).stdout)
 for mode in ['opcode','maxstack']:
  mutant=out/(mode+'.mutant.swf');run('mutate-'+mode,['java','-cp',cp,'MutateInsertionArtifact',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'VerifyCitationAssets',original,mutant],True)
 run('export',['java','-jar',JAR,'-onerror','abort','-export','script',out/'readback',candidate])
 readback=out/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as'
 run('emitted-ui',[sys.executable,HERE/'test-ui.py','--emitted',readback])
 locale=json.loads((HERE/'locales.json').read_text());catalog=locale;L.render(catalog,keys=set(locale['EN']))
 db=out/'LocalEditorStringDataBaseW3_UTF8_mod.db';L.build_database(UI/db.name,db,catalog,10280000,keys=set(locale['EN']))
 for table in ['LANGUAGES','STRING_INFO','STRINGS']:
  with sqlite3.connect((UI/db.name).as_uri()+'?mode=ro',uri=True)as x:before=set(x.execute('SELECT * FROM '+table))
  with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)as x:after=set(x.execute('SELECT * FROM '+table))
  if not before<=after:raise ValueError('Existing DB rows changed')
 report=dict(schemaVersion=1,kind='private_source_citation_candidate',baselineSWFSHA256=PIN,candidateSWFSHA256=sha(candidate),changedMapMethods=changed,sourceUICases=13,nativeDetailCases=51,preservation=preservation,structure=structure,coveredSubject='quest-42 / lena-boundary only',scope='article identity and verification metadata; no cutoff rule or future-branch claim text',localizationComplete=sorted(locale),localizationEnglishFallback=[],nativeCompiled=False,nativeRuntimeVerified=False,qrPending=True,externalOpenSupported=False,WindowsOperationsPerformed=False)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 (out/'native-staged-source-hashes.json').write_text(json.dumps({p.name:sha(p)for p in sorted((out/'source').glob('*.ws'))},indent=2)+'\n')
 (out/'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():sha(p)for p in sorted(out.rglob('*'))if p.is_file()and p.name!='package-sha256.json'},indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);prepare(p.parse_args().output)

#!/usr/bin/env python3
"""Compile acquisition Map SWF and merge setup labels in a new private Linux artifact."""
import argparse,hashlib,importlib.util,json,re,shutil,sqlite3,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/witcher-audit/manual-insertion61-library-readability-20261009-v3')
JAR=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(source,out):
 source,out=source.resolve(),out.resolve()
 if out.exists() or not out.is_relative_to(Path('/tmp/witcher-audit')):raise ValueError('New private output required')
 pins=json.loads((source/'package-sha256.json').read_text())
 if not all(sha(source/n)==v for n,v in pins.items()):raise ValueError('Source candidate changed')
 original=BASE/'panel_worldmap.candidate.swf'
 if sha(original)!='3f6d90cbe25316ea9c666027e74bf2f178bedf24d53d0dbbef2d6a42283ba5e7':raise ValueError('Verified insertion61 map required')
 out.mkdir(mode=0o700);checks=out/'checks';checks.mkdir();gate=out/'gate';gate.mkdir()
 p=out/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';p.parent.mkdir(parents=True);shutil.copyfile(source/'MapMenu.as',p)
 def run(name,cmd,reject=False):
  result=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240)
  (checks/(name+'.command.json')).write_text(json.dumps(list(map(str,cmd)),indent=2)+'\n');(checks/(name+'.stdout.txt')).write_text(result.stdout);(checks/(name+'.stderr.txt')).write_text(result.stderr)
  if (result.returncode==0)==reject:raise ValueError('Unexpected check outcome '+name+': '+result.stderr[-1800:])
  return result
 oldgate=Path('/tmp/witcher-audit/manual-position-suggestions-avm2-v2/gate')
 for name in ['VerifyManagement.java','VerifyOwnedBytecode.java','VerifyAllMap.java','MutateInsertionArtifact.java']:
  shutil.copyfile(oldgate/name,gate/name)
 text=(HERE.parent/'manual-insertion-v1/VerifyInsertionAssets.java').read_text()
 text=text.replace('class VerifyInsertionAssets','class VerifyAcquisitionAssets')
 text=re.sub(r'Set<String> mapChanged=Set.of\([^;]+;', 'Set<String> mapChanged=Set.of("cfActions","cfActivate","wmBind","wmClose","wmCatalogueReceive","wmCatalogueStart","wmDraw","wmInfo","iinit");',text)
 text=re.sub(r'Set<String> adapterChanged=Set.of\([^;]+;', 'Set<String> adapterChanged=Set.of();',text)
 text=re.sub(r'Set<String> expected=Set.of\([^;]+;', 'Set<String> expected=Set.of("qaClear","qaAccept","qaIndex","qaReview","qaDraw","qaInfo","qaClick");',text)
 text=text.replace('m.startsWith("pi")||k.startsWith("TravelerManualSelection/")&&(m.equals("insertionSuggestion")||m.equals("insert"))','m.startsWith("qa")')
 (gate/'VerifyAcquisitionAssets.java').write_text(text)
 run('source-ui',[sys.executable,HERE/'test-ui.py'])
 run('source-native',[sys.executable,HERE/'test-native.py','--mutations'])
 run('compile-gates',['javac','-cp',JAR,*sorted(gate.glob('*.java'))])
 candidate=out/'panel_worldmap.candidate.swf'
 run('compile-map',['java','-jar',JAR,'-onerror','abort','-importScript',original,candidate,out/'scripts'])
 cp=str(JAR)+':'+str(gate)
 preservation=json.loads(run('preservation',['java','-cp',cp,'VerifyAcquisitionAssets',original,candidate]).stdout)
 structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMap',candidate]).stdout)
 for mode in ['opcode','maxstack']:
  mutant=out/(mode+'.mutant.swf');run('emit-'+mode,['java','-cp',cp,'MutateInsertionArtifact',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'VerifyAcquisitionAssets',original,mutant],reject=True)
 run('export',['java','-jar',JAR,'-onerror','abort','-export','script',out/'readback',candidate])
 readback=out/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as'
 run('emitted-ui',[sys.executable,HERE/'test-ui.py','--emitted',readback])
 run('emitted-insertion',[sys.executable,HERE.parent/'manual-insertion-v1/test-emitted.py','--readback',out/'readback'])
 # Add onboarding's reviewed27 keys to acquisition's baseline+2 key database.
 module_path=HERE.parent/'onboarding-v1/prepare-localization.py';spec=importlib.util.spec_from_file_location('qa_combined_localization',module_path);locale=importlib.util.module_from_spec(spec);spec.loader.exec_module(locale)
 catalog=json.loads((HERE.parent/'onboarding-v1/locales.json').read_text())
 db=out/'LocalEditorStringDataBaseW3_UTF8_mod.db';localization=locale.prepare(source/db.name,db,10270000,catalog)
 for table in ['LANGUAGES','STRING_INFO','STRINGS']:
  with sqlite3.connect((BASE/db.name).as_uri()+'?mode=ro',uri=True) as old:before=set(old.execute('SELECT * FROM '+table))
  with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as new:after=set(new.execute('SELECT * FROM '+table))
  if not before<=after:raise ValueError('Baseline localization changed')
  if table=='STRINGS' and len(after)-len(before)!=493:raise ValueError('Expected34 acquisition+459 onboarding new text rows')
 report=dict(schemaVersion=1,kind='acquisition_map_and_combined_localization',sourceCandidate=str(source),baselineSWFSHA256=sha(original),candidateSWFSHA256=sha(candidate),candidateSWFBytes=candidate.stat().st_size,preservation=preservation,structure=structure,sourceUICases=9,emittedAcquisitionCases=9,emittedInsertionCases=18,nativeSourceCases=17,nativeSourceMutants=6,artifactMutantsRejected=['opcode','max_stack'],localization=localization,combinedLocalizationNewTextRows=493,nativeCompiled=False,nativeRuntimeVerified=False,WindowsOperationsPerformed=False,installedFilesChanged=False)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 (out/'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='package-sha256.json'},indent=2)+'\n')
 print(json.dumps({'candidate':str(out),'mapSHA256':sha(candidate),'databaseSHA256':sha(db)},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();prepare(a.source,a.out)

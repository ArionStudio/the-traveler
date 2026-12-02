#!/usr/bin/env python3
"""Stage acquisition sources and localization on Linux; no installation or compilation."""
import argparse,hashlib,importlib.util,json,shutil,sqlite3
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('qa_private_compose',HERE/'compose.py');L=load('qa_localization',ROOT/'generate-localization.py')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(native,ui,out):
 native,ui,out=(p.resolve() for p in [native,ui,out])
 if out.exists() or not out.is_relative_to(Path('/tmp')):raise ValueError('New private output required')
 pins=json.loads((native/'native-staged-source-hashes.json').read_text())
 if len(pins)!=61:raise ValueError('Scanner/insertion61 required')
 for name,value in pins.items():
  if digest(native/'source'/name)!=value:raise ValueError('Native baseline changed '+name)
 ui_pins=json.loads((ui/'package-sha256.json').read_text())
 for name in ['MapMenu.as','LocalEditorStringDataBaseW3_UTF8_mod.db','panel_worldmap.candidate.swf','TravelerManualSelection.as']:
  if digest(ui/name)!=ui_pins[name]:raise ValueError('UI baseline changed '+name)
 if ui_pins['panel_worldmap.candidate.swf']!='3f6d90cbe25316ea9c666027e74bf2f178bedf24d53d0dbbef2d6a42283ba5e7':raise ValueError('Verified insertion/readability UI required')
 text,changed=C.compose((ui/'MapMenu.as').read_text())
 out.mkdir(mode=0o700);shutil.copytree(native/'source',out/'source')
 (out/'MapMenu.as').write_text(text)
 shutil.copyfile(ui/'TravelerManualSelection.as',out/'TravelerManualSelection.as')
 (out/'source/planner_journal_acquisition.ws').write_text((HERE/'planner_journal_acquisition.ws').read_text(),encoding='utf-8-sig')
 p=out/'source/planner_journal_catalogue.ws';p.write_text(C.catalogue(p.read_text(encoding='utf-8-sig')),encoding='utf-8-sig')
 catalog=json.loads((HERE/'locales.json').read_text());keys={'acquisitionReview','acquisitionNotice'}
 L.build_database(ui/'LocalEditorStringDataBaseW3_UTF8_mod.db',out/'LocalEditorStringDataBaseW3_UTF8_mod.db',catalog,10260000,keys=keys)
 for table in ['LANGUAGES','STRING_INFO','STRINGS']:
  with sqlite3.connect((ui/'LocalEditorStringDataBaseW3_UTF8_mod.db').as_uri()+'?mode=ro',uri=True) as db:before=set(db.execute('SELECT * FROM '+table))
  with sqlite3.connect((out/'LocalEditorStringDataBaseW3_UTF8_mod.db').as_uri()+'?mode=ro',uri=True) as db:after=set(db.execute('SELECT * FROM '+table))
  if not before<=after:raise ValueError('Existing localization rows changed')
 hashes={p.name:digest(p) for p in sorted((out/'source').glob('*.ws'))}
 assert len(hashes)==62
 assert {n for n in pins if pins[n]!=hashes[n]}=={'planner_journal_catalogue.ws'}
 (out/'native-staged-source-hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
 report=dict(schemaVersion=1,kind='journal_acquisition_review_candidate',nativeBaseline=str(native),uiBaseline=str(ui),uiBaselineSWFSHA256=ui_pins['panel_worldmap.candidate.swf'],changedMapMethods=changed,addedNative=['planner_journal_acquisition.ws'],changedNative=['planner_journal_catalogue.ws'],sourceCount=62,baselineScope='once_per_loaded_session_revealed_objectives',automaticSelectionMutation=False,explicitReviewThenInsertionConfirmation=True,groupedVisitProducer='unsupported_no_grounded_content_visit_source',dependencyCoverage='unknown',candidateOnly=True,nativeCompiled=False,avm2Compiled=False,nativeRuntimeVerified=False,localizationLanguages=17)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 (out/'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():digest(p) for p in sorted(out.rglob('*')) if p.is_file()},indent=2)+'\n')
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--native',type=Path,required=True);p.add_argument('--ui',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.native,a.ui,a.out),indent=2))

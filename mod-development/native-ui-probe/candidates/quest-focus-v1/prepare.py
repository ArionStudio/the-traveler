#!/usr/bin/env python3
"""Prepare current64 plus quest-focus sources and translations without installation."""
import argparse,hashlib,importlib.util,json,shutil,sqlite3
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('focus_prepare_compose',HERE/'compose.py');L=load('focus_locales',ROOT/'generate-localization.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(base,menu,out):
 base,menu,out=(p.resolve() for p in [base,menu,out])
 if out.exists() or not out.is_relative_to(Path('/tmp')):raise ValueError('New private output required')
 pins=json.loads((base/'package-sha256.json').read_text())
 if not all(sha(base/n)==v for n,v in pins.items()):raise ValueError('Current64 baseline changed')
 native=json.loads((base/'native-staged-source-hashes.json').read_text())
 if len(native)!=64:raise ValueError('Expected current64')
 out.mkdir(mode=0o700);shutil.copytree(base/'source',out/'source')
 for name in C.NATIVE:(out/'source'/name).write_text(C.native(name,(base/'source'/name).read_text(encoding='utf-8-sig')),encoding='utf-8-sig')
 text,changed=C.map_ui((base/'MapMenu.as').read_text());(out/'MapMenu.as').write_text(text)
 menu_source=menu/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as'
 text,menu_changed=C.menu_ui(menu_source.read_text());(out/'IngameMenu.as').write_text(text)
 shutil.copyfile(HERE/'TravelerJourneyPlanner.as',out/'TravelerJourneyPlanner.as')
 db=out/'LocalEditorStringDataBaseW3_UTF8_mod.db';keys={'runSettingquestFocusMode','questFocusNearby','questFocusTogether','questFocusHelp'}
 L.build_database(base/db.name,db,json.loads((HERE/'locales.json').read_text()),10290000,keys=keys)
 for table in ['LANGUAGES','STRING_INFO','STRINGS']:
  with sqlite3.connect((base/db.name).as_uri()+'?mode=ro',uri=True) as d:old=set(d.execute('SELECT * FROM '+table))
  with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as d:new=set(d.execute('SELECT * FROM '+table))
  assert old<=new
  if table=='STRINGS':assert len(new)-len(old)==68
 hashes={p.name:sha(p) for p in sorted((out/'source').glob('*.ws'))};assert len(hashes)==64
 assert {n for n in native if native[n]!=hashes[n]}==set(C.NATIVE)
 (out/'native-staged-source-hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
 report=dict(schemaVersion=1,kind='quest_focus_source_candidate',baseline=str(base),menuBaseline=str(menu),baselineMapSHA256=sha(base/'panel_worldmap.candidate.swf'),baselineMenuSHA256=sha(menu/'panel_ingamemenu.candidate.swf'),changedMapMethods=changed,changedMenuMethods=menu_changed,changedNative=C.NATIVE,unchangedNativeCount=58,nativeSourceCount=64,runPreference='questFocusMode:0 nearby(default),1 together',runPreferencePayload='append-only12; legacy11 normalizes0',nativeSavedField='TravelerPlannerRunPreferences.questFocusMode:int; native save migration unverified',nativeSequenceProducerAvailable=False,manualOrderPreserved=True,maxExactActivities=8,maxActivities=64,maxChains=64,sequenceCoverage='explicit verified complete/partial; null remains unknown',sourceCases=18,preferenceNativeCases=20,preferenceUICases=25,glueCases=9,regressionJourneyCases=23,nativeCompiled=False,avm2Compiled=False,nativeRuntimeVerified=False,WindowsOperationsPerformed=False)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 (out/'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='package-sha256.json'},indent=2)+'\n');return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--menu',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.base,a.menu,a.out),indent=2))

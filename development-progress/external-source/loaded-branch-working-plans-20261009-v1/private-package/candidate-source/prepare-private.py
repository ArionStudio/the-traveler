#!/usr/bin/env python3
"""Prepare and verify a new private 55-script route-change UI package. Linux only."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil,subprocess
HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/witcher-audit/journey-ground-window-deferral-persistence-20261009-v1')
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('changes_private_compose',HERE/'compose.py');L=load('changes_private_locales',HERE/'prepare-localization.py')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--java-home',type=Path,default=Path('/opt/jdk-23.0.2+7'));ap.add_argument('--ffdec',type=Path,default=Path('/tmp/witcher-audit/ffdec/ffdec.jar'));args=ap.parse_args();p=args.out.resolve()
 if not p.is_relative_to(Path('/tmp')) or p.exists():raise ValueError('New private /tmp directory required')
 if sha(BASE/'MapMenu.as')!='a42f4786df8dca9411c421a0da1542ddda0f1873a8f8c8e45f1fd9e205b58e3b':raise ValueError('Exact reviewed baseline Map required')
 baseline=json.loads((BASE/'native-staged-source-hashes.json').read_text());assert len(baseline)==54
 for n,h in baseline.items():assert sha(BASE/'source'/n)==h,n
 text,changed=C.compose((BASE/'MapMenu.as').read_text());p.mkdir();(p/'gate').mkdir();(p/'checks').mkdir();(p/'source').mkdir()
 (p/'MapMenu.as').write_text(text);target=p/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';target.parent.mkdir(parents=True);target.write_text(text)
 shutil.copytree(HERE,p/'candidate-source',ignore=shutil.ignore_patterns('__pycache__'))
 for n in baseline:shutil.copyfile(BASE/'source'/n,p/'source'/n)
 name='planner_route_changes.ws';assert name not in baseline;(p/'source'/name).write_bytes(b'\xef\xbb\xbf'+(HERE/name).read_bytes().removeprefix(b'\xef\xbb\xbf'))
 dump(p/'native-staged-source-hashes.json',{f.name:sha(f)for f in sorted((p/'source').iterdir())})
 shutil.copytree(BASE/'presets-integration',p/'presets-integration');shutil.copyfile(BASE/'panel_ingamemenu.candidate.swf',p/'panel_ingamemenu.candidate.swf')
 db=p/'LocalEditorStringDataBaseW3_UTF8_mod.db';receipt=L.prepare(BASE/'presets-integration/localization'/db.name,db,10110000,json.loads((HERE/'locales.json').read_text()));dump(p/'localization-receipt.json',receipt)
 for n in ['VerifyManagement.java','VerifyOwnedBytecode.java','VerifyAllMap.java','VerifyEditorClosures.java']:shutil.copyfile(BASE/'gate'/n,p/'gate'/n)
 for n in ['AddRouteChanges.java','VerifyRouteChangesAssets.java','VerifyChangesModel.java']:shutil.copyfile(HERE/n,p/'gate'/n)
 def run(name,cmd):
  r=subprocess.run([str(x)for x in cmd],capture_output=True,text=True);(p/'checks'/f'{name}.stdout').write_text(r.stdout);(p/'checks'/f'{name}.stderr').write_text(r.stderr);dump(p/'checks'/f'{name}.command.json',[str(x)for x in cmd]);assert r.returncode==0,(name,r.stdout,r.stderr)
 run('compile-gates',[args.java_home/'bin/javac','-cp',args.ffdec,'-d',p/'gate',*sorted((p/'gate').glob('*.java'))])
 java=[args.java_home/'bin/java','-cp',str(args.ffdec)+':'+str(p/'gate')]
 run('compile-support',java+['AddRouteChanges',BASE/'panel_worldmap.candidate.swf',HERE/'TravelerRouteChanges.as',p/'panel_worldmap.support.swf'])
 run('compile-map',[args.java_home/'bin/java','-jar',args.ffdec,'-onerror','abort','-importScript',p/'panel_worldmap.support.swf',p/'panel_worldmap.candidate.swf',p/'scripts'])
 run('structure',java+['VerifyAllMap',p/'panel_worldmap.candidate.swf']);run('model',java+['VerifyChangesModel',p/'panel_worldmap.candidate.swf'])
 run('closures',java+['VerifyEditorClosures',p/'panel_worldmap.candidate.swf','MapMenu','coKeyboard'])
 run('preservation',java+['VerifyRouteChangesAssets',BASE/'panel_worldmap.candidate.swf',p/'panel_worldmap.candidate.swf'])
 run('ui-tests',['python3',HERE/'test-ui.py','--mutations']);run('localization-tests',['python3',HERE/'test-localization.py'])
 dump(p/'composition.json',{'base':str(BASE/'MapMenu.as'),'baseSHA256':sha(BASE/'MapMenu.as'),'changedExistingMethods':changed,'allOtherExistingMethodsSourceExact':True,'inputKeyMappingsSourceExact':True})
 report={'kind':'private-route-changes-map-ui-v1','status':'linux-compiled-native-acceptance-pending','baseline':str(BASE),'nativeSources':55,'baseline54Preserved':True,'nativeAdded':name,'MapSHA256':sha(p/'MapMenu.as'),'SWFSHA256':sha(p/'panel_worldmap.candidate.swf'),'DBSHA256':sha(db),'menuSHA256':sha(p/'panel_ingamemenu.candidate.swf'),'changedExistingMethods':changed,'tests':{'nativeAsRenderer':27,'uiMutants':5,'localization':4},'localization':{'keys':19,'languages':17,'textVersions':323,'humanTranslationReview':False},'nativeCompileVerified':False,'nativeImported':False,'nativeInstalled':False,'runtimeVerified':False,'acceptedRouteChangeRequirementComplete':False,'limitations':['Latest observed selected-guidance event only; explicit refresh within unchanged checkpoint scope','No notice-board, arbitrary out-of-order quest, actual/planned choice-change or verified-cutoff cause integration','Session-only ring, not persisted route history','Native language layout, keyboard/controller traversal and story spoiler review pending']}
 for name in ['structure','model','closures','preservation']:report[name]=json.loads((p/'checks'/f'{name}.stdout').read_text())
 dump(p/'report.json',report);dump(p/'package-sha256.json',{str(f.relative_to(p)):sha(f)for f in sorted(p.rglob('*'))if f.is_file()});print(str(p));print(json.dumps(report,indent=2))
if __name__=='__main__':main()

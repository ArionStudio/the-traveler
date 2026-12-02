#!/usr/bin/env python3
"""Stage new private source candidate and native DB, never modify an installed package."""
import argparse,hashlib,importlib.util,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('insertion_private_compose',HERE/'compose.py');L=load('insertion_private_locale',HERE/'prepare-localization.py')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(base,out):
 base=base.resolve();out=out.resolve()
 if out.exists() or not out.is_relative_to(Path('/tmp')):raise ValueError('New private candidate required')
 pins=json.loads((base/'package-sha256.json').read_text())
 for relative,sha256 in pins.items():
  path=base/relative
  if digest(path)!=sha256:raise ValueError('Pinned baseline changed '+str(path))
 map_source,changed=C.compose((base/'MapMenu.as').read_text())
 # No native classes or annotation grammar inferred from a JavaScript boundary.
 core=(HERE/'planner_manual_insertion.ws').read_text();bridge=(HERE/'planner_manual_selection_bridge.ws').read_text()
 if '@addMethod(CR4GuiManager)\nprivate function' in core or '@addField(CR4MapMenu)\nprivate var travelerManualInsertionCatalogueRequest,' in bridge:raise ValueError('Unsupported annotation declaration')
 out.mkdir(mode=0o700);(out/'MapMenu.as').write_text(map_source)
 for name in ['TravelerManualSelection.as','planner_manual_insertion.ws','planner_manual_selection_bridge.ws','PlannerInsertion.as.inc','locales.json']:
  shutil.copyfile(HERE/name,out/name)
 locale=L.prepare(base/'LocalEditorStringDataBaseW3_UTF8_mod.db',out/'LocalEditorStringDataBaseW3_UTF8_mod.db',10250000,json.loads((HERE/'locales.json').read_text()))
 report={'schemaVersion':1,'kind':'private_manual_position_suggestions_v1','baselinePackageSHA256':digest(base/'package-sha256.json'),'baseline':str(base),'candidate':str(out),'changedMapMethods':changed,'manualAdapterReplaced':True,'nativeBridgeReplaced':True,'nativeAdded':['planner_manual_insertion.ws'],'existingSavedSchemaChanged':False,'ordinaryAddAppendUnchanged':True,'automaticInsertOrReorder':False,'dependencyCoverage':'unknown','routeCostVerified':False,'acquisitionTriggerImplemented':False,'acquisitionTimeVerified':False,'nativeCompiled':False,'avm2Compiled':False,'nativeUIVerified':False,'diskDurabilityVerified':False,'localization':locale}
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 files=[dict(path=str(p.relative_to(out)),sha256=digest(p),bytes=p.stat().st_size) for p in sorted(out.rglob('*')) if p.is_file()]
 (out/'package-sha256.json').write_text(json.dumps({'schemaVersion':1,'files':files},indent=2)+'\n');return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.base,a.out),indent=2))

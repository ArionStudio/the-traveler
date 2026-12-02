#!/usr/bin/env python3
"""Stage preset composition, script, registration and native labels.
Creates only a new /tmp directory. Does not compile WS, contact Windows or install.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, shutil
ROOT=Path(__file__).resolve().parent

def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def stage(base,out,localization=None,id_space=10000000,localization_observation=None):
    base=Path(base);out=Path(out).resolve()
    if not out.is_relative_to(Path('/tmp')) or out.exists():raise ValueError('New private /tmp directory required')
    if localization is None or localization_observation is None:
        raise ValueError('A local installed-clone localization snapshot and its pinned readback observation are required')
    localization=Path(localization);observation=Path(localization_observation)
    baseline_hash=hashlib.sha256(localization.read_bytes()).hexdigest()
    observed=json.loads(observation.read_text())
    rows=[r for r in observed.get('rows',[]) if r.get('scope')=='project_clone' and r.get('path')=='LocalEditorStringDataBaseW3_UTF8_mod.db']
    if observed.get('complete') is not True or len(rows)!=1 or rows[0].get('present') is not True or rows[0].get('sha256')!=baseline_hash:
        raise ValueError('Localization snapshot does not match the complete installed-clone readback observation')
    lineage={'snapshot':str(localization.resolve()),'snapshotSHA256':baseline_hash,
        'installedDestination':rows[0]['destination'],'observation':str(observation.resolve()),
        'observationSHA256':hashlib.sha256(observation.read_bytes()).hexdigest(),'observedAtUtc':observed.get('observedAtUtc'),
        'freshWindowsObservationPerformed':False}
    compose=module('preset_composition',ROOT/'compose-settings-presets.py')
    text,changed=compose.compose(base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerSettingsPresets.as.inc').read_text())
    out.mkdir(parents=True)
    target=out/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as';target.parent.mkdir(parents=True);target.write_text(text)
    (out/'witcherscript').mkdir();shutil.copyfile(ROOT/'source/planner_settings_presets.ws',out/'witcherscript/planner_settings_presets.ws')
    shutil.copytree(ROOT/'config/settings-presets/bin',out/'bin')
    result={'schemaVersion':1,'changedMethods':changed,'baseSource':str(base.resolve()),'baseSourceSHA256':hashlib.sha256(base.read_bytes()).hexdigest(),
        'requiredExistingSources':['planner_shared_preferences.ws','planner_checkpoint_state.ws','planner_run_preferences_bridge.ws','planner_checkpoint_library.ws','planner_management.ws','planner_text_scope.ws'],
        'registration':'Register the_traveler_presets.xml using the observed native config discovery mechanism; preserve existing filelists.',
        'sourceRunCopyAvailable':False,'newRunProjection':'TravelerPresetNewRun returns copied run fields only; onboarding integration remains separate.',
        'nativeWSCompiled':False,'nativeImported':False,'nativeRuntimeVerified':False,'nativeDurabilityVerified':False,'installed':False,
        'localizationBaselineLineage':lineage}
    labels=module('preset_label_staging',ROOT/'prepare-presets-localization.py')
    result['localization']=labels.prepare(localization,out/'localization/LocalEditorStringDataBaseW3_UTF8_mod.db',id_space)
    result['files']=[{'path':str(p.relative_to(out)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(out.rglob('*')) if p.is_file()]
    (out/'manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--localization-db',type=Path,required=True);p.add_argument('--localization-observation',type=Path,required=True);p.add_argument('--id-space',type=int,default=10000000);a=p.parse_args()
    print(json.dumps(stage(a.base,a.out,a.localization_db,a.id_space,a.localization_observation),ensure_ascii=False,indent=2))
if __name__=='__main__':main()

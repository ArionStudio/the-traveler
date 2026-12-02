#!/usr/bin/env python3
"""Preserve composed menu methods and actual SQLite localization records."""
from pathlib import Path
import configparser, importlib.util, json, tempfile, xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('preset_staging',ROOT/'prepare-settings-presets.py');P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
BASE=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-text-editor-hold-20261009-v1/menu/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as')
DB=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-library-20261009-v1/LocalEditorStringDataBaseW3_UTF8_mod.db')
OBSERVATION=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-library-registration-native-20261009-v1/all54-after-install.json')

def main():
    with tempfile.TemporaryDirectory(prefix='traveler-presets-integration-') as d:
        out=Path(d)/'candidate';result=P.stage(BASE,out,DB,localization_observation=OBSERVATION)
        assert result['changedMethods']==['handleEntrySelected','mgCancel','mgHome','mgInit']
        C=P.module('preset_test_composer',ROOT/'compose-settings-presets.py')
        before=C.R.methods(BASE.read_text());after=C.R.methods((out/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as').read_text())
        for name,value in before.items():
            if name not in result['changedMethods']:assert after[name]==value,name
        for name in ['teOpen','teKeyboard','teHandle','teClose','handleNavigateBack']:
            assert before[name]==after[name],name
        assert 'if(psSelect(param1))return true;' in after['handleEntrySelected']
        assert 'psCancel();' in after['mgCancel']
        assert 'psInit();' in after['mgInit']
        assert 'psEntry' in after['mgHome']
        print('PASS exact four integration seams; all editor/library/native input methods preserved')
        L=P.module('preset_test_labels',ROOT/'prepare-presets-localization.py')
        previous=L.H.read_rows(DB);new=L.H.read_rows(out/'localization/LocalEditorStringDataBaseW3_UTF8_mod.db')
        for table,rows in previous.items():assert set(rows).issubset(set(new[table]))
        assert previous['LANGUAGES']==new['LANGUAGES']
        assert len(new['STRING_INFO'])-len(previous['STRING_INFO'])==25
        assert len(new['STRINGS'])-len(previous['STRINGS'])==425
        assert result['localization']['translatedLanguages']==['EN','PL']
        assert len(result['localization']['englishFallbackLanguages'])==15
        assert result['localizationBaselineLineage']['snapshotSHA256']=='db442a2a36d696a7c3f7d9ef46cb5ad718f18c71be58b4ca92f4ee9103ec6ec1'
        assert result['localizationBaselineLineage']['observation']==str(OBSERVATION)
        print('PASS 25 native keys/425 text rows, prior IDs/versions preserved, explicit fallback status')
        cfg=configparser.ConfigParser();cfg.read(out/'bin/config/base/the_traveler_presets.ini')
        assert cfg.sections()==['the_traveler_presets']
        assert set(cfg['the_traveler_presets'])=={'head','ready0','ready1'}|{f'bank{b}_{i}'for b in range(2)for i in range(32)}
        group=ET.parse(out/'bin/config/r4game/user_config_matrix/pc/the_traveler_presets.xml').getroot().find('Group')
        assert group.attrib['id']=='the_traveler_presets' and len(group.find('VisibleVars'))==0
        print('PASS isolated bounded preset registration with no native keybindings')
        try:P.stage(BASE,out)
        except ValueError:pass
        else:raise AssertionError('Existing output accepted')
        try:C.compose((out/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as').read_text(),(ROOT/'source/PlannerSettingsPresets.as.inc').read_text())
        except ValueError:pass
        else:raise AssertionError('Duplicate composition accepted')
        assert not result['installed'] and not result['nativeWSCompiled'] and not result['nativeDurabilityVerified'] and not result['sourceRunCopyAvailable']
        print('PASS staging cannot overwrite candidate or pretend native acceptance/run-source copy')
        bad=Path(d)/'bad-observation.json';data=json.loads(OBSERVATION.read_text())
        for row in data['rows']:
            if row.get('path')=='LocalEditorStringDataBaseW3_UTF8_mod.db':row['sha256']='0'*64
        bad.write_text(json.dumps(data))
        for name,observation in [('missing',None),('mismatch',bad)]:
            output=Path(d)/name
            try:P.stage(BASE,output,DB,localization_observation=observation)
            except ValueError:pass
            else:raise AssertionError('Unverified localization baseline accepted')
            assert not output.exists()
        print('PASS missing/mismatched clone localization lineage rejects before staging')
    print('5 preset composition/localization/registration cases passed')
if __name__=='__main__':main()

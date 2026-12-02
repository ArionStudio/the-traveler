#!/usr/bin/env python3
"""Join pinned private insertion61 and readability assets, without remote operations."""
import argparse,hashlib,json,shutil
from pathlib import Path
PINS={
'compile':('/tmp/witcher-audit/manual-insertion61-native-v1','bundle-sha256.json','evidence'),
'map':('/tmp/witcher-audit/manual-position-suggestions-avm2-v2','artifact-sha256.json','evidence'),
'menu':('/tmp/witcher-audit/library-readability-avm2-v3','package-sha256.json','evidence'),
'map-source':('/tmp/witcher-audit/manual-position-suggestions-v2','package-sha256.json','evidence')}
MANIFEST_HASHES={'compile':'4d6ce3908b0e1786048de6829740b3ab159f7c301c9adaa5b0562cbc703f95bb','map':'f90c1d0791e97930725c29384b8e98af0a7f95966481cff90c640f4180ffd2a6','menu':'e15ed0b63ea5edd2a720b0e7c96c87cf860a1cd05f2b367f1bf730a033843737','map-source':'6909b28013eb92d7279596e4cbce7aea5bf5f3d5566935ef2cd00faeeea588d6'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(out):
    out=out.resolve()
    if out.exists() or not out.is_relative_to(Path('/tmp/witcher-audit')):raise ValueError('New private combined output required')
    paths={k:Path(v[0])for k,v in PINS.items()}
    for kind,root in paths.items():
        manifest=root/PINS[kind][1]
        if sha(manifest)!=MANIFEST_HASHES[kind]:raise ValueError('Input manifest changed '+kind)
        records=json.loads(manifest.read_text())
        if kind=='map-source':
            if records.get('schemaVersion')!=1:raise ValueError('Unexpected source manifest')
            records={row['path']:row['sha256']for row in records['files']}
        if kind=='map':
            # Map artifact manifest uses exact path→hash records.
            if not isinstance(records,dict):raise ValueError('Unexpected Map pin schema')
        for relative,expected in records.items():
            p=root/relative
            if not p.is_file()or sha(p)!=expected:raise ValueError('Private input changed '+kind+':'+relative)
    native=json.loads((paths['compile']/'native-staged-source-hashes.json').read_text());prep=json.loads((paths['compile']/'preparation.json').read_text())
    if len(native)!=61 or prep['sourceCount']!=61 or prep['priorLocalBundle']!='/tmp/witcher-audit/native-storage-controls60-20261009-v2':raise ValueError('Installed controls60v2 baseline required')
    if sha(paths['map']/'panel_worldmap.candidate.swf')!='3f6d90cbe25316ea9c666027e74bf2f178bedf24d53d0dbbef2d6a42283ba5e7' or sha(paths['menu']/'panel_ingamemenu.candidate.swf')!='3e12eca3df166c4adc25863592734ef4f673afef71bf9cd8ca0cb26c2199887f':raise ValueError('Reviewed private asset freeze required')
    out.mkdir(mode=0o700)
    for name in ['source','compile.ps1','run-tool.ps1','preparation.json','native-staged-source-hashes.json']:
        src=paths['compile']/name
        if src.is_dir():shutil.copytree(src,out/name)
        else:shutil.copy2(src,out/name)
    shutil.copy2(paths['map']/'panel_worldmap.candidate.swf',out/'panel_worldmap.candidate.swf')
    for name in ['panel_ingamemenu.candidate.swf','LocalEditorStringDataBaseW3_UTF8_mod.db','LocalEditorStringDataBaseW3_UTF8_mod.receipt.json']:shutil.copy2(paths['menu']/name,out/name)
    src=out/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as';src.parent.mkdir(parents=True);shutil.copy2(paths['menu']/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as',src)
    shutil.copy2(paths['map-source']/'MapMenu.as',out/'MapMenu.as');shutil.copy2(paths['map-source']/'TravelerManualSelection.as',out/'TravelerManualSelection.as')
    evidence=out/'evidence';evidence.mkdir()
    for kind,root in paths.items():
        for name in ['report.json',PINS[kind][1]]:
            if(root/name).exists():shutil.copy2(root/name,evidence/(kind+'-'+name))
    report={'schemaVersion':1,'kind':'private_insertion61_library_readability_join','nativeSourceCount':61,'nativeBaseline':'installed_controls60v2','unchangedInstalledNativeSources':59,'nativeAdded':['planner_manual_insertion.ws'],'nativeReplaced':['planner_manual_selection_bridge.ws'],'compilePreparation':prep,'MapSWFSHA256':sha(out/'panel_worldmap.candidate.swf'),'MenuSWFSHA256':sha(out/'panel_ingamemenu.candidate.swf'),'databaseSHA256':sha(out/'LocalEditorStringDataBaseW3_UTF8_mod.db'),'newNativeTextVersions':255,'newTextLanguages':17,'requiresOfficialWCC':True,'requiresOfficialMapAndMenuImport':True,'requiresActualImportedABCGates':True,'requiresNativeInputLayoutReview':True,'nativeCompiled':False,'nativeImported':False,'nativeRuntimeVerified':False,'liveInstalled':False,'acquisitionDetectionImplemented':False,'prerequisiteOrWholeJourneyCostVerified':False,'codecRepairIncluded':False,'warning':'A future native codec substitution requires a distinct source-pin/compile package. This package matches only the named installed controls60v2 freeze.'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');(out/'package-sha256.json').write_text(json.dumps({str(p.relative_to(out)):sha(p)for p in sorted(out.rglob('*'))if p.is_file()and p.name!='package-sha256.json'},indent=2)+'\n')
    print(json.dumps({'package':str(out),'manifestSHA256':sha(out/'package-sha256.json')},indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);prepare(parser.parse_args().out)

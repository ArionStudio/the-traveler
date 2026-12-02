#!/usr/bin/env python3
"""Prepare a pinned source bundle and narrowly update the current Map UI."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil,uuid

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('region_methods',HERE/'compose-route-candidates.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,indent=2)+'\n')

def compose_map(base):
    original=R.methods(base);text=base;changed=set()
    def edit(name,old,new):
        nonlocal text
        body=R.methods(text)[name];updated=R.J.once(body,old,new)
        text=R.J.once(text,body,updated);changed.add(name)
    fragment=R.methods((HERE/'source/PlannerDeferrals.as.inc').read_text())
    # Apply only region seams. The installed methods also contain newer cache,
    # choice, route-change and journey hooks absent from the original fragment.
    edit('dfReset','dfLevelButton.visible=dfRestoreButton.visible','dfLevelButton.visible=dfRegionButton.visible=dfRestoreButton.visible')
    edit('dfApply','action!="next_level" && action!="restore"','action!="next_level" && action!="next_region_visit" && action!="restore"')
    edit('dfApply','var view:Object=wmAdapter.getView();','if(action=="next_region_visit" && dfSnapshot.regionProducerVerified!==true) return false;\n            var view:Object=wmAdapter.getView();')
    edit('dfReceive','var playerLevel:Object=data.playerLevel;var levelSource:Object=data.levelSource;','var playerLevel:Object=data.playerLevel;var levelSource:Object=data.levelSource;\n            var regionVerified:Object=data.regionProducerVerified;')
    edit('dfReceive','levelSource!=="native_player_level"))','levelSource!=="native_player_level" || typeof regionVerified!="boolean"))')
    edit('dfReceive','playerLevel:playerLevel,owner:','playerLevel:playerLevel,regionProducerVerified:regionVerified,owner:')
    edit('dfReceive','dfReceipt(success?"accepted":"failed",reason);','if(!success && intent.action=="next_region_visit" && reason=="verified_region_visit_required") dfMessage="deferralRegionUnavailable";\n            dfReceipt(success?"accepted":"failed",reason);')
    edit('dfGuide','var refreshed:Object=core.refresh(', 'var visits:Array=[];\n            if(dfSnapshot.regionProducerVerified===true)\n                for(var i:int=0;i<dfSnapshot.visitHistory.length;i++) visits.push({regionId:dfSnapshot.visitHistory[i].regionId,visitSerial:dfSnapshot.visitHistory[i].visitSerial,sourceReference:"native_journal_area_observation"});\n            var refreshed:Object=core.refresh(')
    edit('dfGuide','regionVisits:[]','regionVisits:visits')
    # These methods have no added integration hooks in the exact baseline.
    for name in ['dfRecord','dfInfo','dfEnsureControls']:
        text=R.J.once(text,original[name],fragment[name]);changed.add(name)
    edit('dfDrawControls','var view:Object=wmAdapter.getView();','ndSetAction(dfRegionButton,"deferralRegion");\n            var view:Object=wmAdapter.getView();')
    edit('dfDrawControls','dfRestoreButton.visible=writable && record!=null;','dfRegionButton.visible=dfManualButton.visible && dfSnapshot.regionProducerVerified===true;\n            dfRestoreButton.visible=writable && record!=null;')
    text=R.J.once(text,'private var dfLevelButton:MovieClip;','private var dfLevelButton:MovieClip;\n        private var dfRegionButton:MovieClip;')
    body=R.methods(text)['dfLevelClick'];text=R.J.once(text,body,body+'\n'+fragment['dfRegionClick'])
    for name in ['wmDraw','ndDrawDetails']:
        edit(name,'dfManualButton,dfLevelButton,dfRestoreButton','dfManualButton,dfLevelButton,dfRegionButton,dfRestoreButton')
        edit(name,'dfLevelButton.visible || dfRestoreButton.visible','dfLevelButton.visible || dfRegionButton.visible || dfRestoreButton.visible')
    # Later draws replace the row layout or hide siblings for exclusive panes.
    for name in ['qaDraw','scDraw','piDraw','cpDraw']:
        body=R.methods(text)[name]
        updated=body.replace('dfManualButton,dfLevelButton,dfRestoreButton','dfManualButton,dfLevelButton,dfRegionButton,dfRestoreButton')
        updated=updated.replace('dfLevelButton.visible=dfRestoreButton.visible','dfLevelButton.visible=dfRegionButton.visible=dfRestoreButton.visible')
        if updated==body:raise ValueError('Expected action row seam missing: '+name)
        text=R.J.once(text,body,updated);changed.add(name)
    edit('cfActions','{key:"deferLevel",button:dfLevelButton,label:"deferralLevel"},','{key:"deferLevel",button:dfLevelButton,label:"deferralLevel"},{key:"deferRegion",button:dfRegionButton,label:"deferralRegion"},')
    edit('cfActivate','else if(key=="deferLevel") dfApply("next_level");','else if(key=="deferLevel") dfApply("next_level");\n            else if(key=="deferRegion") dfApply("next_region_visit");')
    current=R.methods(text)
    if set(current)-set(original)!={'dfRegionClick'}:raise ValueError('Unexpected added Map methods')
    for name,body in original.items():
        if name not in changed and current[name]!=body:raise ValueError('Unowned Map method changed: '+name)
    # Retain the two previous asynchronous refresh repairs.
    if 'wmPendingCommand.event!=="OnPlannerReadManualSelection"' not in current['ndRefreshCurrent'] or 'wmFrame(now) || wmPendingCommand!=null' not in current['wjFrame']:
        raise ValueError('Destination refresh repair missing')
    return text,sorted(changed)

def prepare(native_base,map_base,output):
    if output.exists():raise ValueError('Fresh output directory required')
    old=json.loads((native_base/'native-staged-source-hashes.json').read_text())
    if {p.name for p in (native_base/'source').glob('*.ws')}!=set(old) or any(sha(native_base/'source'/name)!=digest for name,digest in old.items()):
        raise ValueError('Pinned native source baseline changed')
    prior=json.loads((native_base/'preparation.json').read_text())
    for filename,key in [('run-tool.ps1','runnerSHA256'),('compile.ps1','compileScriptSHA256')]:
        if sha(native_base/filename)!=prior[key]:raise ValueError('Pinned native tool plan changed')
    map_pins=json.loads((map_base/'package-sha256.json').read_text())
    if any(sha(map_base/name)!=digest for name,digest in map_pins.items()):raise ValueError('Pinned Map baseline changed')
    text,changes=compose_map((map_base/'MapMenu.as').read_text())
    output.mkdir(parents=True);shutil.copytree(native_base/'source',output/'source')
    replacements={
        'planner_deferred_checkpoint.ws':HERE/'source/planner_deferred_checkpoint.ws',
        'planner_deferral_bridge.ws':HERE/'source/planner_deferral_bridge.ws',
        'planner_region_visits.ws':HERE/'source/planner_region_visits.ws',
        'planner_ground_selected_origin.ws':HERE/'candidates/ground-selected-origin-v1/planner_ground_selected_origin.ws',
        'planner_ground_successor.ws':HERE/'candidates/ground-successor-v1/planner_ground_successor.ws',
        'planner_ground_lookahead.ws':HERE/'candidates/ground-lookahead-v1/planner_ground_lookahead.ws'}
    for name,path in replacements.items():(output/'source'/name).write_text(path.read_text(encoding='utf-8-sig'),encoding='utf-8-sig')
    current={p.name:sha(p) for p in sorted((output/'source').glob('*.ws'))}
    if set(current)-set(old)!={'planner_region_visits.ws'} or {n for n in old if old[n]!=current[n]}!=set(replacements)-{'planner_region_visits.ws'}:
        raise ValueError('Unexpected native membership or changed source')
    write(output/'native-staged-source-hashes.json',current)
    operation='combined70-region-visits-'+uuid.uuid4().hex;remote='C:/WitcherMod/verification/'+operation
    runner=(native_base/'run-tool.ps1').read_bytes().replace(prior['windowsRoot'].encode(),remote.encode());(output/'run-tool.ps1').write_bytes(runner)
    script=(native_base/'compile.ps1').read_bytes()
    for old_text,new_text in [(prior['windowsRoot'],remote),(prior['runnerSHA256'],sha(output/'run-tool.ps1')),(prior['sourceManifestSHA256'],sha(output/'native-staged-source-hashes.json')),("-Name 'compile-combined69'","-Name 'compile-combined70'"),("-ne 67","-ne 68")]:
        if old_text.encode() not in script:raise ValueError('Exact native plan seam missing: '+old_text)
        script=script.replace(old_text.encode(),new_text.encode())
    (output/'compile.ps1').write_bytes(script)
    (output/'MapMenu.as').write_text(text)
    target=output/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as';target.parent.mkdir(parents=True);target.write_text(text)
    report=dict(schemaVersion=1,operation=operation,windowsRoot=remote,base=str(native_base),mapBase=str(map_base),candidateVersion=70,sourceCount=len(current),sourceManifestSHA256=sha(output/'native-staged-source-hashes.json'),runnerSHA256=sha(output/'run-tool.ps1'),compileScriptSHA256=sha(output/'compile.ps1'),wccPath=prior['wccPath'],wccSHA256=prior['wccSHA256'],changedSource=list(replacements),preservedSourceFiles=len(old)-5,changedMapMethods=changes,addedMapMethods=['dfRegionClick'],nativeExecuted=False)
    write(output/'preparation.json',report)
    write(output/'invocation.json',dict(command='powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File '+remote+'/compile.ps1',preparation=report,desktopInput=False))
    write(output/'bundle-sha256.json',{p.relative_to(output).as_posix():sha(p) for p in sorted(output.rglob('*')) if p.is_file()})
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('--native-base',type=Path,required=True);p.add_argument('--map-base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    print(json.dumps(prepare(a.native_base,a.map_base,a.out),indent=2))

if __name__=='__main__':main()

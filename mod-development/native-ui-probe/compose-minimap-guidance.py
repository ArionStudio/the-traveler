#!/usr/bin/env python3
"""Compose a separate minimap/route-bridge candidate; no installed file edits."""
import argparse,hashlib,importlib.util,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('minimap_methods',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(s);s.loader.exec_module(R)
def methods(source):
    found={}
    for match in re.finditer(r'(?:private|public|protected)\s+function\s+(?:/\*[^*]*\*/\s*)?(\w+)\s*\(',source):
        opening=source.index('{',match.end());depth=1;end=opening+1
        while depth:
            if end>=len(source):raise ValueError('Unbalanced method '+match[1])
            depth+=(source[end]=='{')-(source[end]=='}');end+=1
        if match[1] in found:raise ValueError('Duplicate method '+match[1])
        found[match[1]]=source[match.start():end]
    return found
def compose(source):
    before=methods(source)
    for key in ['SetMapSettings','NotifyPlayerEnteredInterior','NotifyPlayerExitedInterior','EnableMask']:
        if key not in before:raise ValueError('Exact native minimap seam missing: '+key)
    if 'tmmConfigure' in before:raise ValueError('Already composed')
    fragment=(ROOT/'source/PlannerMinimapGuidance.as.inc').read_text()
    source=R.J.once(source,'public class HudModuleMinimap2 extends HudModuleBase','public class HudModuleMinimap2 extends HudModuleBase')
    opening=source.index('{',source.index('public class HudModuleMinimap2'))
    source=source[:opening+1]+'\n'+fragment+'\n'+source[opening+1:]
    for key in ['NotifyPlayerEnteredInterior','NotifyPlayerExitedInterior','EnableMask']:
        old=before[key];n=old.index('{');source=R.J.once(source,old,old[:n+1]+'\n            tmmClear();'+old[n+1:])
    old=before['SetMapSettings'];n=old.rfind('}');source=R.J.once(source,old,old[:n]+'            tmmConfigure();\n'+old[n:])
    imports=['flash.geom.Rectangle','flash.geom.Point','flash.display.Sprite','flash.events.Event','flash.utils.getDefinitionByName']
    for qualified in imports:
        if 'import '+qualified+';' not in source:
            packageOpen=source.index('{')+1
            source=source[:packageOpen]+'\n    import '+qualified+';\n'+source[packageOpen:]
    after=methods(source)
    changes={'SetMapSettings','NotifyPlayerEnteredInterior','NotifyPlayerExitedInterior','EnableMask'}
    if any(after[k]!=v for k,v in before.items() if k not in changes):raise ValueError('Stock method drift')
    return source
def common_map(source):
    before=methods(source)
    if 'TravelerReadHighlightedQuest' in before:raise ValueError('Already composed CommonMap')
    opening=source.index('{',source.index('public class CommonMap'))
    result=source[:opening+1]+'\n'+(ROOT/'source/PlannerMinimapNativeQuest.as.inc').read_text()+'\n'+source[opening+1:]
    after=methods(result)
    if any(after[k]!=v for k,v in before.items()):raise ValueError('Stock CommonMap method drift')
    return result
def bridge(source):
    start='''    if (status == "ok")
    {
        corridorRequest ='''
    source=R.J.once(source,start,'''    if (status == "ok")
    {
        traveler_minimap_publish_local(this, token, generation, imagePath, worldPath, dx, dy, result, true);
        corridorRequest =''')
    end='''    GetMenuFlashValueStorage().SetFlashObject("map.traveler.route.probe", response);'''
    return R.J.once(source,end,'''    traveler_minimap_publish_local(this, token, generation, imagePath, worldPath, dx, dy, result, status != "ok");
'''+end)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--common-map',type=Path,required=True);p.add_argument('--bridge',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists() or not a.out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private /tmp output required')
    a.out.mkdir(parents=True)
    files={'scripts/red/game/witcher3/hud/modules/HudModuleMinimap2.as':compose(a.baseline.read_text(encoding='utf-8-sig')),'scripts/red/game/witcher3/hud/modules/minimap2/CommonMap.as':common_map(a.common_map.read_text(encoding='utf-8-sig')),'support/TravelerMinimapRoute.as':(ROOT/'source/TravelerMinimapRoute.as').read_text(),'native/traveler_map_route_bridge.ws':bridge(a.bridge.read_text()),'native/planner_minimap_guidance.ws':(ROOT/'source/planner_minimap_guidance.ws').read_text()}
    hashes={}
    for name,text in files.items():
        path=a.out/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text);hashes[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps({'schemaVersion':1,'files':hashes,'nativeRuntimeVerified':False,'globalRouteAvailable':False},indent=2))
if __name__=='__main__':main()

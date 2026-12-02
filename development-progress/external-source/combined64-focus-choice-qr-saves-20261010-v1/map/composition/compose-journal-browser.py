#!/usr/bin/env python3
"""Compose the owned full-journal browse candidate into a PRIVATE native MapMenu.
No game source, live SWF, tracked quest or runtime is changed by this composer.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


ROUTE_METHODS = r'(?:trp|trd)\w+|(?:Get|Set|Clear|Request)TravelerRouteProbe(?:Generation|Status)?'


def methods(source, name_pattern=r'wp\w+', expected_count=35):
    found = {}
    for match in re.finditer(r'(?:private|public)\s+function\s+(' + name_pattern + r')\s*\(', source):
        opening = source.index('{', match.end())
        depth, end = 1, opening + 1
        while depth:
            if end >= len(source):
                raise ValueError('Unbalanced Planner method ' + match[1])
            depth += (source[end] == '{') - (source[end] == '}')
            end += 1
        found[match[1]] = source[match.start():end]
    if expected_count is not None and len(found) != expected_count:
        raise ValueError('Expected the verified 35-method Planner baseline')
    return found


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Missing/ambiguous native seam: ' + old.strip())
    return source.replace(old, new, 1)


def compose(base, fragment):
    before = methods(base)
    if 'ConfigureTravelerJournalBrowser' in base or 'private var wjBrowser:' in base:
        raise ValueError('Already composed; use a verified baseline')
    for name in ('flash.events.Event', 'flash.utils.getTimer'):
        if 'import ' + name + ';' not in base:
            raise ValueError('Missing native import ' + name)
    # Default-package helper is compiled into a preceding ABC. FFDec treats an
    # explicit default-package import as ambiguous; its global type resolves directly.
    if '\timport red.core.CoreMenu;' not in base:
        raise ValueError('Missing native CoreMenu import')
    result = base
    marker = '\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;'
    result = once(result, marker, fragment + '\n' + marker)
    changes = {}

    def body(name, text):
        original = before[name]
        replacement = original[:original.index('{')+1] + '\n' + text + '\n        }'
        changes[name] = replacement

    body('wpNativeQuestChanged', '            wjJournalChanged();')
    body('wpRequestData', '            RefreshTravelerJournalBrowser(wjOwner,wjGeneration);')
    body('wpRequestTick', '            // Whole-journal reads require opening or explicit refresh.')
    body('wpReceiveSnapshot', '            // Tracked-only snapshots are not subscribed by this candidate.')
    body('wpRebuildData', '            // Native notifications invalidate data; they do not poll the catalogue.')
    body('wpFocusSelected', '            wjRequestSelected();')
    body('wpDrawDetailContext', '            return wjDetailBody(selected);')
    changes['wpInit'] = once(before['wpInit'], 'dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.snapshot",[wpReceiveSnapshot]));', 'wjInit();')
    changes['wpShow'] = once(before['wpShow'], '            wpEnsurePanel();', '            wjPrepareOpen();\n            wpEnsurePanel();')
    changes['wpClose'] = once(before['wpClose'], '            if(!wpOpen) return;', '            if(!wpOpen) return;\n            wjClose();')
    draw = once(before['wpDraw'], '            if(!wpBackHint) return;', '            wjSelectCurrent();\n            if(!wpBackHint) return;')
    draw = once(draw, 'wpText(wpHasSnapshot ? "noRevealedObjectives" : "readingJournal")', 'wpText(wpHasSnapshot ? "noKnownObjectives" : "readingJournal")')
    draw = once(draw, '            if(wpHasSnapshot && wpQuestTag==0) info = wpText("noTrackedQuest");\n', '')
    draw = once(draw, 'wpText("scriptUnavailable")', 'wpText("dataUnavailable")')
    draw = once(draw, '                    info = wpDrawDetailContext(selected);\n                }', '                    info = wpDrawDetailContext(selected);\n                }\n                info += "<br><br>"+wpText("incompleteMission");')
    changes['wpDraw'] = draw
    changes['wpDrawDetailHeaders'] = once(before['wpDrawDetailHeaders'], 'wpText("scriptUnavailable")', 'wpText("dataUnavailable")')
    for name, replacement in changes.items():
        result = once(result, before[name], replacement)
    # Reject stale owned pin envelopes BEFORE the stock function can center the map.
    stock = 'public function tryShowingAPinFromList(data:Object)\n\t\t{'
    guard = stock + '\n            if(data && data.hasOwnProperty("travelerDetailRequestId") && !wjOwnFocusCurrent(data))\n            {\n                wjReceipt("focus_rejected","stale_or_invalid",-1,wjInteger(data.travelerDetailRequestId,1) ? int(data.travelerDetailRequestId) : 0);\n                return;\n            }'
    result = once(result, stock, guard)
    result = once(result, '            wpFocusResult(data,pinArray.length>0);', '            wpFocusResult(data,pinArray.length>0);\n            wjFocusResult(data,pinArray.length>0);')
    for native, reason in (('\t\t\tmcHubMap.ReinitializeMap();', 'map_reinitialize'), ('\t\t\tmcHubMap.setCurrentAreaId( areaId );', 'map_area')):
        result = once(result, native, '            wjInvalidate("'+reason+'");\n' + native)
    settings = '\t\t\tmcHubMap.SetMapSettings( mapSize, tileCount, textureSize, minLod, maxLod, imagePath, mcVisibleArea, previewAvailable, previewMode );'
    result = once(result, settings, '            wjInvalidate("map_settings");\n' + settings)
    close = '            removeEventListener(Event.ENTER_FRAME,wpUpdatePlacement);'
    result = once(result, close, '            wjDestroy();\n' + close)
    after = methods(result)
    unchanged = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in before.items() if name not in changes}
    for name in unchanged:
        if before[name] != after[name]:
            raise ValueError('Unexpected Planner method change ' + name)
    if before['wpSetText'] != after['wpSetText']:
        raise ValueError('Native typography/formatter changed')
    if methods(base, ROUTE_METHODS, None) != methods(result, ROUTE_METHODS, None):
        raise ValueError('Existing native route display/request methods changed')
    return result, unchanged, sorted(changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    destination = args.out.resolve()
    if not destination.is_relative_to(Path('/tmp')) or destination == args.base.resolve():
        raise ValueError('Candidate must be a new private /tmp file')
    support = destination.parent/'TravelerJournalBrowser.as'
    if support.resolve() in (args.base.resolve(), destination):
        raise ValueError('Support source cannot overwrite the baseline or candidate')
    fragment = (ROOT/'source/PlannerJournalBrowser.as.inc').read_text()
    base = args.base.read_bytes().decode('utf-8-sig')
    candidate, unchanged, changed = compose(base, fragment)
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    destination.write_text(candidate)
    destination.chmod(0o600)
    # The standalone class must be compiled into the candidate ABC first. A normal
    # importScript of an absent class is not sufficient to introduce its definition.
    support.write_bytes((ROOT/'source/TravelerJournalBrowser.as').read_bytes())
    support.chmod(0o600)
    print(json.dumps({'kind':'private-journal-browser-candidate-v1','baseline':str(args.base),'baselineSHA256':hashlib.sha256(args.base.read_bytes()).hexdigest(),
                     'output':str(destination),'outputSHA256':hashlib.sha256(destination.read_bytes()).hexdigest(),
                     'supportSource':str(support),'supportSHA256':hashlib.sha256(support.read_bytes()).hexdigest(),
                     'unchangedPlannerMethodHashes':unchanged,'changedPlannerMethods':changed,
                     'unchangedRouteMethodHashes':{name:hashlib.sha256(text.encode()).hexdigest() for name,text in methods(base,ROUTE_METHODS,None).items()},
                     'requiredLocalizationKeys':['noKnownObjectives','incompleteMission','dataUnavailable'],
                     'nativeRuntimeVerified':False,'liveFilesChanged':False,'itineraryChanged':False},indent=2))


if __name__ == '__main__':
    main()

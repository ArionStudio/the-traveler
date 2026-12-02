#!/usr/bin/env python3
"""Layer owned membership UI into a PRIVATE full-journal MapMenu candidate only.
No original native source/resource or Windows files are modified.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('journal_composer',ROOT/'compose-journal-browser.py')
JOURNAL=importlib.util.module_from_spec(spec);spec.loader.exec_module(JOURNAL)
REQUIRED_KEYS=['manualKnown','manualSelected','manualAdd','manualRemove','manualMoveUp','manualMoveDown','manualNewList','manualDiscardConfirm','manualOrderUnverified','manualDependenciesUnknown','manualRouteUnavailable','manualEmptySelection','manualUnresolved','manualDiscard','manualPending','manualKnownSummary','manualListRange','manualStartHelp','manualAddHelp','manualSelectedHelp','manualKnownHelp']
REQUIRED_KEYS+=['manualMove','manualMoveTarget']


def compose(base,fragment):
    if 'private var wmAdapter:' in base:raise ValueError('Already composed manual selection candidate')
    before=JOURNAL.methods(base,r'(?:wj|wp)\w+|ConfigureTravelerJournalBrowser|RefreshTravelerJournalBrowser',None)
    if 'wjInit' not in before:raise ValueError('Expected verified full-journal browser candidate baseline')
    changed={}
    def edit(name,old,new):
        changed[name]=JOURNAL.once(changed.get(name,before[name]),old,new)
    edit('wjInit','            wjLive = true;','            wjLive = true;\n            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.manual.selection",[wmReceive]));')
    edit('ConfigureTravelerJournalBrowser','            wjOwner = String(sourceOwner);','            wmBind(sourceOwner,bindingGeneration);\n            wjOwner = String(sourceOwner);')
    edit('wjClose','            wjCancelDetail();','            wmClose();\n            wjCancelDetail();')
    edit('wjReceiveCatalogue','            var result:Object = wjBrowser.acceptSnapshot(envelope);','            var result:Object = wjBrowser.acceptSnapshot(envelope);\n            wmCatalogueReceive(envelope);')
    edit('wjFrame','            wjLastTick = now;','            wjLastTick = now;\n            if(wmFrame(now) || wmPendingCommand!=null) return;')
    edit('wjFrame','                var request:Object = wjBrowser.beginRefresh(nonce);','                if(!wmCatalogueStart(nonce)) { wjRefreshWanted=false;return; }\n                var request:Object = wjBrowser.beginRefresh(nonce);')
    edit('wjPublishRows','            if(wpPanel) wpDrawPreservingScroll();','            wmPublishRows();')
    edit('wjSelectCurrent','            var item:Object = wpData[wpIndex];','            var item:Object = wpData[wpIndex];\n            if(!wmSelectAllowed(item))\n            {\n                wjCancelDetail();wjDetailWanted=wjWantFocus=false;\n                wjSelectedQuest=wjSelectedObjective="";\n                wpQuest={questName:"",description:"",objectives:[]};\n                wpFocusMessage="";wjRendering=false;return;\n            }')
    edit('wjRequestSelected','            var item:Object = wpData[wpIndex];','            var item:Object = wpData[wpIndex];\n            if(!wmSelectAllowed(item)){wjCancelDetail();wjDetailWanted=wjWantFocus=false;return;}')
    edit('wjRequestSelected','            wjWantFocus = item.available === true && item.hasPin === true;','            wjWantFocus = wmFocusAllowed() && item.available === true && item.hasPin === true;')
    edit('wjOwnFocusCurrent','            var view:Object = wjBrowser.getView();','            if(!wmFocusAllowed()) return false;\n            var view:Object = wjBrowser.getView();')
    edit('wpInit','wpMakeHint(mcQTButtons,NavigationCode.GAMEPAD_R1,KeyCode.P,','wpMakeHint(mcQTButtons,NavigationCode.GAMEPAD_A,KeyCode.LEFT_MOUSE,')
    for entry_method in ('wpInit','wpLayoutHints'):
        current=changed.get(entry_method,before[entry_method])
        if 'wpEntry.updateDataFromStage();' not in current:raise ValueError('Expected native Planner entry hint refresh seam')
        changed[entry_method]=current.replace('wpEntry.updateDataFromStage();','wmRefreshPlannerEntry();')
    edit('wpHandleInput',"""            if(d.code==KeyCode.P || d.code==KeyCode.PAD_RIGHT_SHOULDER)
            {
                if(down){if(wpOpen) wpClose(); else wpShow();}
                event.handled=true;
                event.stopImmediatePropagation();
                return true;
            }
""",'')
    edit('wpHandleInput','            if(!wpOpen) return false;','            if(!wpOpen) return false;\n            if(wmNativeReservedInput(d.code)){wpClose();return false;}\n            if(wmHandleInput(event)) return true;')
    edit('wpHandleInput','else if(d.code==KeyCode.ENTER || d.code==KeyCode.E || d.code==KeyCode.PAD_A_CROSS)','else if(d.code==KeyCode.ENTER || d.code==KeyCode.PAD_A_CROSS)')
    edit('wpHandleInput','else if(d.code==KeyCode.UP || d.code==KeyCode.W || d.code==KeyCode.PAD_DIGIT_UP)','else if(d.code==KeyCode.UP || d.code==KeyCode.PAD_DIGIT_UP)')
    edit('wpHandleInput','else if(d.code==KeyCode.DOWN || d.code==KeyCode.S || d.code==KeyCode.PAD_DIGIT_DOWN)','else if(d.code==KeyCode.DOWN || d.code==KeyCode.PAD_DIGIT_DOWN)')
    edit('wpHandleInput','            // Panel owns controller input until Back. Prevent accidental native fast travel/quest changes.','            else return false;\n            // Only explicit focused navigation is owned. Native/global input propagates.')
    edit('wpRowOver','            if(wpDetails) return;','            if(wpDetails || wmRowOverHandled()) return;')
    edit('wpRowClick','            if(wpDetails) return;','            if(wpDetails || wmRowClickHandled()) return;')
    edit('wpOpenDetailsClick','            if(wpOpen && !wpDetails) wpConfirm();','            if(wmMove!=null){wmCommitMove();return;}\n            if(wpOpen && !wpDetails) wpConfirm();')
    edit('wpDraw','            wpSetText(wpInfo,info,false,true);','            info=wmInfo(info);\n            wpSetText(wpInfo,info,false,true,420,0,-1,wmInfoHeight());')
    edit('wpDraw','                    wpSetText(row,title,index==wpIndex);','                    wmSetListRow(row,title,item,index==wpIndex);')
    edit('wpDraw','            wpLayoutHints(true);','            wpLayoutHints(true);\n            wmDraw();')
    edit('wpStatus','            if(item.state=="completed")','            if(item.state=="unrevealed") return wpText("manualUnresolved");\n            if(item.state=="completed")')
    edit('wpLayoutHints','            if(!wpBackHint)','            wmRefreshHints();\n            if(!wpBackHint)')
    edit('wpLayoutHints','            wpConfirmHint.label = wpText("details");','            wpConfirmHint.label = wpText(wmMove!=null ? "manualMove" : "details");')
    edit('wpLayoutHints','            wpBackHint.label = wpText(wpDetails ? "list" : "map");','            wpBackHint.label = wpText(wpDetails || wmDiscardConfirm || wmMove!=null ? "list" : "map");')
    edit('wpBackClick','            if(!wpOpen) return;','            if(!wpOpen) return;\n            if(wmMove!=null){wmCancelMove(true);return;}\n            if(wmDiscardConfirm){wmDiscardConfirm=false;wpDrawPreservingScroll();return;}')
    result=base
    for name,text in changed.items():result=JOURNAL.once(result,before[name],text)
    marker='\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;'
    result=JOURNAL.once(result,marker,fragment+'\n'+marker)
    after=JOURNAL.methods(result,r'(?:wj|wp)\w+|ConfigureTravelerJournalBrowser|RefreshTravelerJournalBrowser',None)
    for name,text in before.items():
        if name not in changed and after[name]!=text:raise ValueError('Unexpected method change '+name)
    if before['wpSetText']!=after['wpSetText']:raise ValueError('Native formatter changed')
    if JOURNAL.methods(base,JOURNAL.ROUTE_METHODS,None)!=JOURNAL.methods(result,JOURNAL.ROUTE_METHODS,None):raise ValueError('Route protocol changed')
    return result,sorted(changed)



def refresh_input_policy(base,fragment):
    """Narrow input-policy update on a previously composed full native candidate.

    Keep downstream destination/settings/route hooks and the formatter intact.
    This does not rebuild or mutate an original native resource.
    """
    before=JOURNAL.methods(base,r'(?:wm|wp)\w+',None)
    if 'wmHandleInput' not in before or 'wmNativeReservedInput' in before:
        raise ValueError('Expected old manual candidate without the input reservation policy')
    changed={}
    def edit(name,old,new):
        changed[name]=JOURNAL.once(changed.get(name,before[name]),old,new)
    edit('wpInit','wpMakeHint(mcQTButtons,NavigationCode.GAMEPAD_R1,KeyCode.P,','wpMakeHint(mcQTButtons,NavigationCode.GAMEPAD_A,KeyCode.LEFT_MOUSE,')
    for name in ('wpInit','wpLayoutHints'):
        current=changed.get(name,before[name])
        if 'wpEntry.updateDataFromStage();' not in current:raise ValueError('Missing native entry refresh')
        changed[name]=current.replace('wpEntry.updateDataFromStage();','wmRefreshPlannerEntry();')
    edit('wpHandleInput',"""            if(d.code==KeyCode.P || d.code==KeyCode.PAD_RIGHT_SHOULDER)
            {
                if(down){if(wpOpen) wpClose(); else wpShow();}
                event.handled=true;
                event.stopImmediatePropagation();
                return true;
            }
""",'')
    edit('wpHandleInput','            if(!wpOpen) return false;','            if(!wpOpen) return false;\n            if(wmNativeReservedInput(d.code)){wpClose();return false;}')
    for name in ('wpHandleInput','wmHandleInput'):
        for old,new in [('d.code==KeyCode.ENTER || d.code==KeyCode.E ||','d.code==KeyCode.ENTER ||'),
                        ('d.code==KeyCode.UP || d.code==KeyCode.W ||','d.code==KeyCode.UP ||'),
                        ('d.code==KeyCode.DOWN || d.code==KeyCode.S ||','d.code==KeyCode.DOWN ||')]:
            edit(name,old,new)
    edit('wpHandleInput','            // Panel owns controller input until Back. Prevent accidental native fast travel/quest changes.','            else return false;\n            // Only explicit focused navigation is owned. Native/global input propagates.')
    edit('wmHandleInput','            var d:InputDetails=event.details;','            var d:InputDetails=event.details;\n            if(wmNativeReservedInput(d.code)) return false;')
    edit('wmHandleInput','d.code==KeyCode.COMMA || d.code==KeyCode.PAD_LEFT_THUMB','d.code==KeyCode.COMMA')
    edit('wmHandleInput','d.code==KeyCode.PERIOD || d.code==KeyCode.PAD_RIGHT_THUMB','d.code==KeyCode.PERIOD')
    edit('wmHandleInput','                event.handled=true;event.stopImmediatePropagation();return true;','                else return false;\n                event.handled=true;event.stopImmediatePropagation();return true;')
    edit('wmHandleInput','                else if(wmDiscardConfirm) owned=true;\n','')
    edit('wmLayout','                hint.updateDataFromStage();','                hint.updateDataFromStage();\n                if((hint==wmUpButton || hint==wmDownButton) && InputManager.getInstance().isGamepad()) wmHideShortcut(hint);')
    edit('wmRefreshHints','            for(var slot:int=0;slot<wmDetailButtons.length;slot++) wmFitDetails','            if(input.isGamepad()){wmHideShortcut(wmUpButton);wmHideShortcut(wmDownButton); }\n            for(var slot:int=0;slot<wmDetailButtons.length;slot++) wmFitDetails')
    result=base
    for name,text in changed.items():result=JOURNAL.once(result,before[name],text)
    helpers=JOURNAL.methods(fragment,r'wm(?:NativeReservedInput|HideShortcut|RefreshPlannerEntry)',None)
    if len(helpers)!=3:raise ValueError('All three reviewed native input helpers required')
    marker=changed['wmHandleInput']
    result=JOURNAL.once(result,marker,'\n'.join(helpers.values())+'\n'+marker)
    after=JOURNAL.methods(result,r'(?:wm|wp)\w+',None)
    for name,text in before.items():
        if name not in changed and text!=after[name]:raise ValueError('Unexpected input-policy method change '+name)
    if before['wpSetText']!=after['wpSetText']:raise ValueError('Formatter changed')
    if JOURNAL.methods(base,JOURNAL.ROUTE_METHODS,None)!=JOURNAL.methods(result,JOURNAL.ROUTE_METHODS,None):raise ValueError('Route protocol changed')
    return result,sorted(changed)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    dest=args.out.resolve()
    if not dest.is_relative_to(Path('/tmp')) or dest==args.base.resolve():raise ValueError('Output must be new PRIVATE /tmp candidate')
    if dest.exists():raise ValueError('Refusing overwrite of an existing candidate')
    supports=[dest.parent/name for name in ['TravelerJournalBrowser.as','TravelerManualSelection.as']]
    for support in supports:
        if support.resolve() in (dest,args.base.resolve()) or support.exists():raise ValueError('Refusing existing/colliding support overwrite')
    base=args.base.read_bytes().decode('utf-8-sig')
    fragment=(ROOT/'source/PlannerManualSelection.as.inc').read_text()
    candidate,changed=compose(base,fragment)
    dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    dest.write_text(candidate);dest.chmod(0o600)
    sources=[]
    for support in supports:
        support.write_bytes((ROOT/'source'/support.name).read_bytes());support.chmod(0o600)
        sources.append({'path':str(support),'sha256':hashlib.sha256(support.read_bytes()).hexdigest()})
    print(json.dumps({'kind':'private-manual-selection-candidate-v1','baseline':str(args.base),'baselineSHA256':hashlib.sha256(args.base.read_bytes()).hexdigest(),'output':str(dest),'outputSHA256':hashlib.sha256(dest.read_bytes()).hexdigest(),'sourceCompileOrder':sources,'changedMethods':changed,'requiredNativeKeys':REQUIRED_KEYS,'formatterUnchanged':True,'routeMethodsUnchanged':True,'nativeRuntimeVerified':False,'liveFilesChanged':False},indent=2))


if __name__=='__main__':main()

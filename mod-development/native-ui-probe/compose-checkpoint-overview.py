#!/usr/bin/env python3
"""Loaded-checkpoint metadata pane over a full controller/native-tab Planner."""
import argparse, hashlib, importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('checkpoint_seams',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
def compose(base,fragment):
    if 'private var coActive:' in base:raise ValueError('Overview already composed')
    before=R.methods(base);out=base;changed=set()
    required=['ndInit','wmDraw','rsLayoutTabs','wmHandleInput','cfCapture','cfCurrent','cfActions','cfActivate','cfHandleInput','ndCapture']
    if not all(key in before for key in required):raise ValueError('Complete controller+settings baseline required')
    def edit(name,a,b):
        nonlocal out
        body=R.methods(out)[name];out=R.J.once(out,body,R.J.once(body,a,b));changed.add(name)
    def first(name,call):
        body=R.methods(out)[name];at=body.index('{')+1;edit(name,body,body[:at]+'\n            '+call+body[at:])
    first('ndInit','coInit();')
    for name in ['wjClose','wmBind','wmClose','setCurrentArea','SetMapSettings']:first(name,'coClose();')
    first('ndCapture','if(coActive) return null;')
    first('wmDraw','coEnsure();')
    edit('wmDraw','rsDraw();','rsDraw();\n            coDraw();')
    first('ndDrawDetails','if(coEntry!=null) coEntry.visible=false;')
    first('rsLayoutTabs','coEnsure();\n            if(coEntry!=null) {ndSetAction(coEntry,"plannerMetadataTitle");coEntry.visible=wpOpen && !wpDetails && !rsActive && !coActive;}')
    edit('rsLayoutTabs','[wmKnownButton,wmSelectedButton,rsEntry]','[wmKnownButton,wmSelectedButton,rsEntry,coEntry]')
    first('OpenTravelerRunPreferences','if(coActive) coClose();')
    # Native global reservation remains ahead of either pane. CF owns standard
    # action focus; metadata row directions/confirm follow its action handling.
    first('wmHandleInput','if(coHandleInput(event)) return true;')
    edit('cfCapture','settings:rsActive,','metadata:coActive,metadataSerial:coSerial,metadataRead:coRead,metadataLoad:coLoad,metadataRevision:coRevision,metadataIndex:coIndex,settings:rsActive,')
    edit('cfCurrent','"settings","settingsSerial"','"metadata","metadataSerial","metadataRead","metadataLoad","metadataRevision","metadataIndex","settings","settingsSerial"')
    edit('cfActions','if(rsActive)','if(coActive)\n            {\n                if(!coCurrent() || coPending!=null) return all;\n                all=[{key:"metadataEdit",button:coEditButton,label:"plannerMetadataEdit"},{key:"metadataClear",button:coClearButton,label:coIndex<2?"plannerMetadataUnassign":"plannerMetadataClear"},{key:"metadataApply",button:coApplyButton,label:"runSettingsApply"},{key:"metadataBack",button:coBackButton,label:"runSettingsCancel"}];\n            }\n            else if(rsActive)')
    edit('cfActions','{key:"settings",button:rsEntry,label:"runSettingsTitle"}', '{key:"settings",button:rsEntry,label:"runSettingsTitle"},{key:"metadata",button:coEntry,label:"plannerMetadataTitle"}')
    edit('cfActivate','else if(key=="settings")','else if(key=="metadata") OpenTravelerCheckpointOverview();\n            else if(key=="metadataEdit") coQueue("text");\n            else if(key=="metadataClear") coClear();\n            else if(key=="metadataApply") coQueue("apply");\n            else if(key=="metadataBack") coClose();\n            else if(key=="settings")')
    edit('cfHandleInput','if(up && rsHeld[held]===true)', 'if(up && coHeld[held]===true)\n            {delete coHeld[held];event.handled=true;event.stopImmediatePropagation();return true;}\n            if(up && rsHeld[held]===true)')
    # Right/Left enters action focus while row Up/Down stays metadata-owned.
    first('cfReset','if(coConfirmHint!=null) coConfirmHint.visible=false;')
    edit('cfAdjustHints','cfZone!="actions" || rsActive ||', 'cfZone!="actions" || coActive || rsActive ||')
    edit('cfDraw','if(!rsActive)\n            {', '''if(coActive)
            {
                for(var metadataRow:int=0;metadataRow<coRows.length;metadataRow++) (coRows[metadataRow] as MovieClip).selected=false;
                if(coConfirmHint==null) coConfirmHint=wpMakeHint(coFooter,NavigationCode.GAMEPAD_A,KeyCode.ENTER,wpText(action.label));
                coConfirmHint.visible=true;coConfirmHint.label=wpText(action.label);
                coConfirmHint.clickable=coConfirmHint.mouseEnabled=coConfirmHint.mouseChildren=false;
                ndLayoutActions([coEditButton,coClearButton,coApplyButton,coBackButton,coConfirmHint],coFooter);
            }
            else if(!rsActive)
            {''')
    out=R.J.once(out,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
    after=R.methods(out)
    for key,body in before.items():
        if key not in changed and after[key]!=body:raise ValueError('Unexpected change '+key)
    if R.J.methods(base,r'wp\w+',None)!=R.J.methods(out,r'wp\w+',None):raise ValueError('Native formatter altered')
    if R.J.methods(base,R.J.ROUTE_METHODS,None)!=R.J.methods(out,R.J.ROUTE_METHODS,None):raise ValueError('Native route altered')
    spec=importlib.util.spec_from_file_location('overview_text_editor',ROOT/'compose-text-editor.py');editor=importlib.util.module_from_spec(spec);spec.loader.exec_module(editor)
    out,text_changes=editor.compose(out,'map');changed.update(text_changes)
    return out,sorted(changed)
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if not a.out.resolve().is_relative_to(Path('/tmp')) or a.out.exists():raise ValueError('New private output required')
    out,changes=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerCheckpointOverview.as.inc').read_text());a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(out)
    print(json.dumps(dict(sourceSHA256=hashlib.sha256(a.out.read_bytes()).hexdigest(),baselineSHA256=hashlib.sha256(a.base.read_bytes()).hexdigest(),changedMethods=changes,nativeRuntimeVerified=False),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Compose the read-only route-change pane into an explicit private Map source."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
s=importlib.util.spec_from_file_location('changes_window_composer',HERE.parent/'journey-ground-window-v1/compose.py');W=importlib.util.module_from_spec(s);s.loader.exec_module(W)
def compose(base):
 if 'private var rcModel:' in base:raise ValueError('Already composed')
 before=W.J.R.methods(base);result=base
 changed=['dfInit','dfReset','dfDispose','dfDrawControls','wmInfo','wmDraw','ndDrawDetails','cfActions','cfActivate','cfCapture','cfCurrent','wmInfoHeight']
 if not all(name in before for name in changed):raise ValueError('Current assembled Map baseline required')
 for name,call in [('dfInit','rcInit();'),('dfReset','rcReset();'),('dfDispose','rcDispose();'),('dfDrawControls','rcDraw();')]:
  old=before[name];at=old.index('{')+1;result=W.J.R.J.once(result,old,old[:at]+'\n            '+call+old[at:])
 old=before['wmInfoHeight'];at=old.index('{')+1;result=W.J.R.J.once(result,old,old[:at]+'\n            if(rcExpanded && wmTab=="selected" && !rsActive && !coActive)return 320;'+old[at:])
 result=W.J.R.J.once(result,'return dfInfo(ndInfo(info));','return rcInfo(dfInfo(ndInfo(info)));')
 for name in ['wmDraw','ndDrawDetails']:
  old=before[name];new=old.replace('dfRestoreButton,dfRefreshButton]','dfRestoreButton,dfRefreshButton,rcRefreshButton,rcExpandButton]').replace('|| dfRefreshButton.visible;','|| dfRefreshButton.visible || rcRefreshButton.visible || rcExpandButton.visible;')
  if old==new:raise ValueError('Missing action layout '+name)
  result=W.J.R.J.once(result,old,new)
 result=W.J.R.J.once(result,'{key:"refreshDeferrals",button:dfRefreshButton,label:"deferralRefresh"}', '{key:"refreshDeferrals",button:dfRefreshButton,label:"deferralRefresh"},{key:"refreshChanges",button:rcRefreshButton,label:"changesRefresh"},{key:"expandChanges",button:rcExpandButton,label:rcExpanded?"changesHide":"changesShow"}')
 result=W.J.R.J.once(result,'else if(key=="refreshDeferrals") dfRequestRead();','else if(key=="refreshDeferrals") dfRequestRead();\n            else if(key=="refreshChanges") RequestTravelerRouteChanges();\n            else if(key=="expandChanges") rcToggle();')
 result=W.J.R.J.once(result,'metadata:coActive,metadataSerial:coSerial','changesEpoch:rcEpoch,changesPending:rcPending!=null?rcPending.requestId:0,metadata:coActive,metadataSerial:coSerial')
 result=W.J.R.J.once(result,'"metadata","metadataSerial","metadataRead"','"changesEpoch","changesPending","metadata","metadataSerial","metadataRead"')
 anchor='\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;'
 result=W.J.R.J.once(result,anchor,(HERE/'PlannerRouteChanges.as.inc').read_text()+'\n'+anchor)
 after=W.J.R.methods(result)
 for name,method in before.items():
  if name not in changed and after[name]!=method:raise ValueError('Unexpected change '+name)
 return result,changed
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();out=a.out_dir.resolve()
 if not out.is_relative_to(Path('/tmp')) or out.exists():raise ValueError('New private /tmp directory required')
 text,changed=compose(a.base.read_text(encoding='utf-8-sig'));out.mkdir(parents=True);(out/'MapMenu.as').write_text(text)
 for n in ['TravelerRouteChanges.as','planner_route_changes.ws']:(out/n).write_bytes((HERE/n).read_bytes())
 (out/'composition.json').write_text(json.dumps({'base':str(a.base.resolve()),'baseSHA256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'changedExistingMethods':changed,'otherExistingMethodsSourceExact':True,'inputHandlersSourceExact':True,'nativeCompileVerified':False,'runtimeVerified':False},indent=2)+'\n')
 print(out)
if __name__=='__main__':main()

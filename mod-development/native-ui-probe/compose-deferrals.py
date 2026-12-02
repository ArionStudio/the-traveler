#!/usr/bin/env python3
"""Private deferral integration over a complete native Planner candidate."""
import argparse, hashlib, importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('deferral_composer',ROOT/'compose-route-candidates.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)

def compose(base,fragment):
    if 'private var dfPending:' in base:raise ValueError('Deferrals already composed')
    before=R.methods(base)
    required=['ndInit','ndFrame','ndCancel','ndReset','wmDraw','wmSetListRow','wmInfo','ndDrawDetails','closeMenu']
    if not all(n in before for n in required):raise ValueError('Current full Planner/Next baseline required')
    result=base;changed=set()
    def edit(name,old,new):
        nonlocal result
        body=R.methods(result)[name];replacement=R.J.once(body,old,new)
        result=R.J.once(result,body,replacement);changed.add(name)
    def first(name,call):
        body=R.methods(result)[name];opening=body.index('{')+1
        edit(name,body,body[:opening]+'\n            '+call+body[opening:])
    first('ndInit','dfInit();')
    first('ndCancel','dfAbortNext();')
    first('ndReset','dfReset();')
    first('closeMenu','dfDispose();')
    first('wmSetListRow','title=dfRowTitle(title,item);')
    edit('wmInfo','return ndInfo(info);','return dfInfo(ndInfo(info));')
    edit('wmDraw','ndEnsureControls();','ndEnsureControls();\n            dfDrawControls();')
    edit('wmDraw','[wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,ndNextButton,ndFollowButton]',
         '[wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRegionButton,dfRestoreButton,dfRefreshButton]')
    edit('wmDraw','ndNextButton.visible || ndFollowButton.visible;',
         'ndNextButton.visible || ndFollowButton.visible || dfManualButton.visible || dfLevelButton.visible || dfRegionButton.visible || dfRestoreButton.visible || dfRefreshButton.visible;')
    first('ndDrawDetails','dfDrawControls();')
    edit('ndDrawDetails','[ndNextButton,ndFollowButton]','[ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRegionButton,dfRestoreButton,dfRefreshButton]')
    edit('ndDrawDetails','ndNextButton.visible || ndFollowButton.visible;',
         'ndNextButton.visible || ndFollowButton.visible || dfManualButton.visible || dfLevelButton.visible || dfRegionButton.visible || dfRestoreButton.visible || dfRefreshButton.visible;')
    # Next cannot silently ignore unavailable/stale metadata. Native reads are
    # deferred and must match the exact policy checkpoint before choosing.
    edit('ndFrame','var chosen:Object=ndSelector.select(rpProjection);', '''if(intent.deferralToken==null)
                {
                    var deferralToken:int=ndNonce();intent.deferralToken=deferralToken;
                    if(deferralToken<=0 || !dfRequestRead("next",intent,deferralToken)) ndEnd(intent,"destinationBlocked","deferral_read_unavailable");
                    return;
                }
                if(dfPending!=null && dfPending.token===intent.deferralToken) return;
                var chosen:Object=dfGuide(rpProjection,int(intent.deferralToken));''')
    if 'cfActions' in before:
        edit('cfActions','{key:"follow",button:ndFollowButton,label:"destinationFollow"}',
             '{key:"follow",button:ndFollowButton,label:"destinationFollow"},{key:"deferManual",button:dfManualButton,label:"deferralManual"},{key:"deferLevel",button:dfLevelButton,label:"deferralLevel"},{key:"deferRegion",button:dfRegionButton,label:"deferralRegion"},{key:"restore",button:dfRestoreButton,label:"deferralRestore"},{key:"refreshDeferrals",button:dfRefreshButton,label:"deferralRefresh"}')
        edit('cfCapture','settingsIndex:rsIndex};',
             'settingsIndex:rsIndex,deferralSerial:dfSerial,deferralRead:dfSnapshot!=null?dfSnapshot.readRequest:0,deferralLoad:dfSnapshot!=null?dfSnapshot.loadSerial:0,deferralCheckpoint:dfSnapshot!=null?dfSnapshot.checkpointRevision:0,deferralComponent:dfSnapshot!=null?dfSnapshot.deferralRevision:0};')
        edit('cfCurrent','"settingsModule","settingsIndex"];',
             '"settingsModule","settingsIndex","deferralSerial","deferralRead","deferralLoad","deferralCheckpoint","deferralComponent"];')
        edit('cfActivate','else if(key=="settingsApply")',
             'else if(key=="deferManual") dfApply("manual");\n            else if(key=="deferLevel") dfApply("next_level");\n            else if(key=="deferRegion") dfApply("next_region_visit");\n            else if(key=="restore") dfApply("restore");\n            else if(key=="refreshDeferrals") dfRequestRead();\n            else if(key=="settingsApply")')
    result=R.J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
    after=R.methods(result)
    for name,body in before.items():
        if name not in changed and after[name]!=body:raise ValueError('Unexpected existing method change '+name)
    if R.J.methods(base,r'wp\w+',None)!=R.J.methods(result,r'wp\w+',None):raise ValueError('Stock Planner formatter changed')
    if R.J.methods(base,R.J.ROUTE_METHODS,None)!=R.J.methods(result,R.J.ROUTE_METHODS,None):raise ValueError('Route drawing/protocol changed')
    return result,sorted(changed)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve()
    if not out.is_relative_to(Path('/tmp')) or out.exists() or out==a.base.resolve():raise ValueError('New private output required')
    candidate,changes=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerDeferrals.as.inc').read_text())
    out.parent.mkdir(parents=True,exist_ok=True,mode=0o700);out.write_text(candidate);out.chmod(0o600)
    print(json.dumps(dict(kind='private-planner-deferrals',baseline=str(a.base),baselineSHA256=hashlib.sha256(a.base.read_bytes()).hexdigest(),
        output=str(out),outputSHA256=hashlib.sha256(out.read_bytes()).hexdigest(),changedMethods=changes,allWpMethodsUnchanged=True,
        routeDrawingUnchanged=True,nativeRuntimeVerified=False,diskDurabilityVerified=False,liveFilesChanged=False),indent=2))
if __name__=='__main__':main()

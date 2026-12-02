#!/usr/bin/env python3
"""New private product-action candidate after the endpoint composer; no live edits."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('destination_seams',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
def compose(base,fragment):
 if 'private var ndFlow:' in base:raise ValueError('Already composed destination actions')
 before=R.methods(base)
 if not all(n in before for n in ['epInit','wmDraw','wmHandleInput']):raise ValueError('Endpoint/manual candidate required')
 result=base;changed={}
 def edit(name,old,new):
  nonlocal result
  method=R.methods(result)[name];replacement=R.J.once(method,old,new);result=R.J.once(result,method,replacement);changed[name]=replacement
 def first(name,call):
  body=R.methods(result)[name];at=body.index('{')+1;resultbody=body[:at]+'\n            '+call+body[at:]
  edit(name,body,resultbody)
 first('epInit','ndInit();')
 for name in ['wjClose','wmBind','wmClose','setCurrentArea','SetMapSettings']:first(name,'ndReset();')
 edit('wmDraw','            wmEnsureControls();','            wmEnsureControls();\n            ndEnsureControls();')
 edit('wmDraw','                return;\n            }','                ndDrawDetails();\n                return;\n            }')
 edit('wmDraw','            wmLayout([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton],wmActions);','            ndDrawControls();\n            ndLayoutActions([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,ndNextButton,ndFollowButton],wmActions);')
 edit('wmDraw','wmMemberButton.visible || wmBeginButton.visible || wmUpButton.visible || wmDownButton.visible;','wmMemberButton.visible || wmBeginButton.visible || wmUpButton.visible || wmDownButton.visible || ndNextButton.visible || ndFollowButton.visible;')
 first('wmHandleInput','if(ndHandleInput(event)) return true;')
 edit('wmInfo','            return info;','            return ndInfo(info);')
 first('wmRefreshHints','ndRefreshHints();')
 for name in ['wmRowDown','wmRowWheel','wmRowDetailsClick']:first(name,'ndPointerCancel(event);')
 result=R.J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
 after=R.methods(result)
 for name,body in before.items():
  if name not in changed and after[name]!=body:raise ValueError('Unexpected method change '+name)
 if R.J.methods(base,r'wp\w+',None)!=R.J.methods(result,r'wp\w+',None):raise ValueError('Existing native planner methods changed')
 if R.J.methods(base,R.J.ROUTE_METHODS,None)!=R.J.methods(result,R.J.ROUTE_METHODS,None):raise ValueError('Native route draw/protocol changed')
 return result,sorted(changed)
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 if not out.is_relative_to(Path('/tmp')) or out.exists() or out==a.base.resolve():raise ValueError('New private /tmp path required')
 candidate,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerDestination.as.inc').read_text());out.parent.mkdir(parents=True,exist_ok=True,mode=0o700);out.write_text(candidate);out.chmod(0o600)
 print(json.dumps({'kind':'private-native-planner-destination-actions','baseline':str(a.base),'baselineSHA256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'output':str(out),'outputSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'changedMethods':changed,'allWpMethodsUnchanged':True,'nativeRouteMethodsUnchanged':True,'nativeRuntimeVerified':False,'liveFilesChanged':False},indent=2))
if __name__=='__main__':main()

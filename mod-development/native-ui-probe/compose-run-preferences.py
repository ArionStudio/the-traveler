#!/usr/bin/env python3
"""Append explicit run-settings UI to a new private destination candidate only."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('run_preferences_seams',ROOT/'compose-route-candidates.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)

def compose(base,fragment):
 if 'private var rsActive:' in base:raise ValueError('Already composed run settings')
 before=R.methods(base)
 if not all(n in before for n in ['ndInit','wmDraw','wmHandleInput','wmRefreshHints','wjClose']):raise ValueError('Destination/manual candidate required')
 result=base;changed={}
 def edit(name,old,new):
  nonlocal result
  body=R.methods(result)[name];newbody=R.J.once(body,old,new);result=R.J.once(result,body,newbody);changed[name]=newbody
 def first(name,call):
  body=R.methods(result)[name];at=body.index('{')+1;replacement=body[:at]+'\n            '+call+body[at:]
  edit(name,body,replacement)
 def last(name,call):
  body=R.methods(result)[name];at=body.rfind('}');replacement=body[:at]+'            '+call+'\n        '+body[at:]
  edit(name,body,replacement)
 first('ndInit','rsInit();')
 first('wmHandleInput','if(rsHandleInput(event)) return true;')
 first('ndCapture','if(rsActive) return null;')
 for name in ['wjClose','wmBind','wmClose','setCurrentArea','SetMapSettings']:first(name,'rsClose(false);')
 edit('wmDraw','wmLayout([wmKnownButton,wmSelectedButton],wmTabs);','rsLayoutTabs();')
 last('wmDraw','rsDraw();')
 # Settings can only open in list mode. Details still hides its entry on
 # earlier return; native row typography and every wp* method remain intact.
 first('ndDrawDetails','if(rsEntry!=null) rsEntry.visible=false;')
 first('wmRefreshHints','if(rsEntry!=null) ndSetAction(rsEntry,"runSettingsTitle");')
 result=R.J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
 after=R.methods(result)
 for name,body in before.items():
  if name not in changed and after[name]!=body:raise ValueError('Unexpected native method change '+name)
 if R.J.methods(base,r'wp\w+',None)!=R.J.methods(result,r'wp\w+',None):raise ValueError('Native planner formatter changed')
 if R.J.methods(base,R.J.ROUTE_METHODS,None)!=R.J.methods(result,R.J.ROUTE_METHODS,None):raise ValueError('Native route draw/protocol changed')
 return result,sorted(changed)

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 if not out.is_relative_to(Path('/tmp')) or out.exists() or out==a.base.resolve():raise ValueError('New private /tmp output required')
 candidate,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerRunPreferences.as.inc').read_text())
 out.parent.mkdir(parents=True,exist_ok=True,mode=0o700);out.write_text(candidate);out.chmod(0o600)
 print(json.dumps({'kind':'private-native-run-settings','baselineSHA256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'output':str(out),'outputSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'changedMethods':changed,'allWpMethodsUnchanged':True,'nativeRouteMethodsUnchanged':True,'nativeRuntimeVerified':False,'liveFilesChanged':False},indent=2))
if __name__=='__main__':main()

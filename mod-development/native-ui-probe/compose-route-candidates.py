#!/usr/bin/env python3
"""Private explicit route-policy candidate after manual UI composer, no live writes."""
import argparse,hashlib,importlib.util,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('route_policy_seams',ROOT/'compose-journal-browser.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
SUPPORTS=['TravelerJournalBrowser.as','TravelerManualSelection.as','TravelerRouteEligibility.as','TravelerRouteCandidateAdapter.as']
def methods(source):
 found={}
 for match in re.finditer(r'(?:private|public|protected)\s+function\s+(\w+)\s*\(',source):
  opening=source.index('{',match.end());depth=1;end=opening+1
  while depth:
   if end>=len(source):raise ValueError('Unbalanced method '+match[1])
   depth+=(source[end]=='{')-(source[end]=='}');end+=1
  found[match[1]]=source[match.start():end]
 return found
def compose(base,fragment):
 if 'private var rpAdapter:' in base:raise ValueError('Already composed')
 before=methods(base)
 if not all(x in before for x in ['wjInit','wjClose','wmBind','wmClose','setCurrentArea','SetMapSettings']):raise ValueError('Full browser/manual/native area baseline required')
 changed={}
 for method,call in [('wjInit','rpInit();'),('wjClose','rpCancel();'),('wmBind','rpCancel();'),('wmClose','rpCancel();'),('setCurrentArea','rpCancel();'),('SetMapSettings','rpCancel();')]:
  old=before[method];index=old.index('{')+1;new=old[:index]+'\n            '+call+old[index:];changed[method]=new
 result=base
 for name,new in changed.items():result=J.once(result,before[name],new)
 result=J.once(result,'\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',fragment+'\n\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;')
 after=methods(result)
 for name,body in before.items():
  if name not in changed and after[name]!=body:raise ValueError('Unexpected method change '+name)
 if J.methods(base,r'wp\w+',None)!=J.methods(result,r'wp\w+',None):raise ValueError('Planner formatter/renderer changed')
 if J.methods(base,J.ROUTE_METHODS,None)!=J.methods(result,J.ROUTE_METHODS,None):raise ValueError('Existing route protocol changed')
 return result,sorted(changed)
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 if not out.is_relative_to(Path('/tmp')) or out.exists() or out==a.base.resolve():raise ValueError('New private /tmp output required')
 targets=[out]+[out.parent/x for x in SUPPORTS]
 if any(x.exists() for x in targets):raise ValueError('Refusing support overwrite')
 candidate,changed=compose(a.base.read_text(encoding='utf-8-sig'),(ROOT/'source/PlannerRouteCandidates.as.inc').read_text());out.parent.mkdir(parents=True,exist_ok=True,mode=0o700);out.write_text(candidate);out.chmod(0o600)
 for name in SUPPORTS:(out.parent/name).write_bytes((ROOT/'source'/name).read_bytes());(out.parent/name).chmod(0o600)
 print(json.dumps({'kind':'private-explicit-route-policy-candidate','baseline':str(a.base),'baselineSHA256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'output':str(out),'outputSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'sourceCompileOrder':SUPPORTS,'changedMethods':changed,'allWpMethodsUnchanged':True,'existingRouteMethodsUnchanged':True,'nativeRuntimeVerified':False,'liveFilesChanged':False},indent=2))
if __name__=='__main__':main()

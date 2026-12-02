#!/usr/bin/env python3
"""Private source composition only. Every unrelated method remains exact."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('insertion_journal',ROOT/'compose-journal-browser.py');J=importlib.util.module_from_spec(spec);spec.loader.exec_module(J)
def once(t,a,b):
 if t.count(a)!=1:raise ValueError('One exact insertion seam required '+a[:70])
 return t.replace(a,b)
def compose(base):
 if 'piPreview' in base:raise ValueError('Insertion already composed')
 before=J.methods(base,r'\w+',None);new={}
 def edit(n,a,b):new[n]=once(new.get(n,before[n]),a,b)
 edit('wmClose','\n        {','\n        {\n            piCancel();')
 edit('wmBind','\n        {','\n        {\n            piCancel();')
 edit('wmFrame','            if(!wjUsable()) return false;','            if(!wjUsable()) return false;\n            if(piPreview!=null && !piCurrent(piPreview))piCancel();')
 edit('wmFrame','            var nonce:int = wjNextNonce();','            if(queued.insertionFence!=null && (!piCurrent(queued.insertionFence) || piSerial!==queued.insertionSerial)){wmReceipt("insert_cancelled","selection_changed");wjRenderWanted=true;return false;}\n            var nonce:int = wjNextNonce();')
 edit('wmFrame','            if(nonce==0) return false;','            if(nonce==0) return false;\n            if(queued.insertionFence!=null && piSerial!==queued.insertionSerial)return false;')
 edit('wmFrame','            else if(queued.action=="add") command=wmAdapter.add(nonce,queued.questId,queued.id);','            else if(queued.action=="add") command=wmAdapter.add(nonce,queued.questId,queued.id);\n            else if(queued.action=="insert")command=wmAdapter.insert(nonce,queued.questId,queued.id,queued.target);')
 edit('wmQueue','            if(!wjUsable() ||','            if(piPreview!=null)return;\n            if(!wjUsable() ||')
 edit('wmSwitch','            if(!wjUsable() ||','            piCancel();\n            if(!wjUsable() ||')
 edit('wpHandleInput','            if(cfHandleInput(event)) return true;','            if(piHandleInput(event))return true;\n            if(cfHandleInput(event)) return true;')
 edit('wpBackClick','            if(!wpOpen) return;','            if(!wpOpen) return;\n            if(piPreview!=null){piCancel();wjRenderWanted=true;return;}')
 edit('wmRowOverHandled','\n        {','\n        {\n            if(piPreview!=null)return true;')
 edit('wmRowClickHandled','\n        {','\n        {\n            if(piPreview!=null)return true;')
 edit('wmRowDetailsClick','            event.stopImmediatePropagation();','            event.stopImmediatePropagation();\n            if(piPreview!=null)return;')
 edit('wmMemberClick','wmQueue(wmTab','if(piPreview!=null){piCommit();return;}wmQueue(wmTab')
 edit('wmBeginClick','if(wmAdapter.getView()','if(piPreview!=null){piCancel();wjRenderWanted=true;return;}if(wmAdapter.getView()')
 edit('wmUpClick','wmQueue("up");','if(piPreview!=null){piTarget(-1);return;}wmQueue("up");')
 edit('wmDownClick','wmQueue("down");','if(piPreview!=null){piTarget(1);return;}wmQueue("down");')
 edit('wmInfo','            return rcInfo(dfInfo(ndInfo(info)));','            return piInfo(rcInfo(dfInfo(ndInfo(info))));')
 # Draw only after the existing strip layout finishes, retaining all module actions.
 edit('wmDraw','            coDraw();','            coDraw();\n            piDraw();')
 edit('cfActions','            if(!wjUsable() ||','            if(piPreview!=null)return [];\n            if(!wjUsable() ||')
 edit('cfActions','{key:"member",button:wmMemberButton','{key:"insertion",button:piButton,label:"insertionOffer"},{key:"member",button:wmMemberButton')
 edit('cfActivate','            else if(key=="member")','            else if(key=="insertion")piStart();\n            else if(key=="member")')
 result=base
 for n,t in new.items():result=once(result,before[n],t)
 result=once(result,'        private var wmAdapter:',(HERE/'PlannerInsertion.as.inc').read_text()+'\n        private var wmAdapter:')
 after=J.methods(result,r'\w+',None)
 for n,t in before.items():
  if n not in new and after[n]!=t:raise ValueError('Unrelated method changed '+n)
 return result,sorted(new)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if a.out.exists() or not a.out.resolve().is_relative_to(Path('/tmp')):raise ValueError('New private output only')
 s,n=compose(a.base.read_text());a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(s);print(json.dumps({'changedMethods':n,'sha256':hashlib.sha256(a.out.read_bytes()).hexdigest()}))

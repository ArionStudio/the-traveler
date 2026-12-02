"""Private additive native-menu setup compositor, no frozen package writes."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
s=importlib.util.spec_from_file_location('setup_methods',ROOT/'compose-route-candidates.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
BASE=Path('/tmp/witcher-audit/library-readability-avm2-v3/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as')
def compose(text):
 methods=J.methods(text);original=dict(methods);changed=[]
 def edit(name,old,new):
  nonlocal text
  body=methods[name]
  if body.count(old)!=1:raise ValueError('Exact setup seam '+name)
  replacement=body.replace(old,new);text=text.replace(body,replacement,1);methods[name]=replacement;changed.append(name)
 edit('mgInit','{','{boInit();')
 edit('mgAppend','rows.push(mgEntry);return rows;','rows.push(mgEntry);boQueryWanted=true;return rows;')
 edit('mgCancel','{','{boCancel();')
 # The actual event handler retains its original native fallback.
 name='handleEntrySelected'
 body=methods[name];needle='if(mgSelect('
 at=body.find(needle)
 if at<0:raise ValueError('Native management selection seam unavailable')
 text=text.replace(body,body[:at]+'if(boSelect(param1))return true;'+body[at:],1);changed.append(name)
 marker='   }\n}\n'
 if text.count(marker)!=1:raise ValueError('Native menu class closing seam')
 text=text.replace(marker,(HERE/'PlannerOnboarding.as.inc').read_text()+'\n'+marker,1)
 for name,body in original.items():
  if name not in changed and J.methods(text)[name]!=body:raise ValueError('Unexpected method change '+name)
 return text,changed
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();text,changed=compose(BASE.read_text());a.output.parent.mkdir(parents=True,exist_ok=True)
 with a.output.open('x')as f:f.write(text)
 print(json.dumps({'path':str(a.output),'sha256':hashlib.sha256(text.encode()).hexdigest(),'changedMethods':changed}))

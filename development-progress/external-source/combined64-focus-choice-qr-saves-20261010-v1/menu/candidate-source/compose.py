"""Add save metadata inspection to the existing Load Game view only."""
import argparse,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
s=importlib.util.spec_from_file_location('save_methods',ROOT/'compose-route-candidates.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
BASE=Path('/tmp/witcher-audit/onboarding-avm2-v4/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as')
def compose(text):
 original=J.methods(text);changed=[]
 def edit(name,old,new):
  nonlocal text
  body=J.methods(text)[name]
  if old!='{' and body.count(old)!=1:raise ValueError('Exact native save seam '+name)
  text=text.replace(body,body.replace(old,new,1),1);changed.append(name)
 edit('mgInit','{boInit();','{nsInit();boInit();')
 edit('mgCancel','{boCancel();','{nsClose();boCancel();')
 edit('lbReceive','{','{nsReceive(data);')
 edit('handleRecievedLoadSlots','this.mcSaveSlotListModule.showWithData(param1,SaveSlotListModule.SLOT_MODE_LOAD);','this.mcSaveSlotListModule.showWithData(param1,SaveSlotListModule.SLOT_MODE_LOAD);nsBegin(param1);')
 edit('onSaveSlotSelected','{','{nsPreview();')
 edit('onSaveScreenshotLoaded','this.mcSaveSlotListModule.onLoadingScreenshotComplete();','this.mcSaveSlotListModule.onLoadingScreenshotComplete();nsMaskPreview();')
 edit('onSetModioBorderVisibility','this.mcSaveSlotListModule.onSetModioBorderVisibility(param1);','this.mcSaveSlotListModule.onSetModioBorderVisibility(param1);nsMaskPreview();')
 edit('handleNavigateBack','{','{if(nsBack())return true;nsClose();')
 edit('handleInputNavigate','this.mcSaveSlotListModule.handleInputNavigate(param1);','if(nsInput(param1))return;this.mcSaveSlotListModule.handleInputNavigate(param1);')
 marker='   }\n}\n'
 if text.count(marker)!=1:raise ValueError('Native menu class closing seam')
 text=text.replace(marker,(HERE/'PlannerNativeSaves.as.inc').read_text()+'\n'+marker,1)
 after=J.methods(text)
 for name,body in original.items():
  if name not in changed and after[name]!=body:raise ValueError('Unowned method changed '+name)
 return text,changed
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();text,changed=compose(BASE.read_text());a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text);print(json.dumps(changed))

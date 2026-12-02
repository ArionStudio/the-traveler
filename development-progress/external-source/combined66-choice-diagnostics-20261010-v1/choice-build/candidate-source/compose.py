"""Compose planned-choice controls over the frozen combined Map."""
from pathlib import Path
import importlib.util
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('plan_choice_methods',HERE.parents[1]/'compose-journal-browser.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
def compose(base):
 if 'private var cpView:' in base:raise ValueError('Already composed')
 before=J.methods(base,r'\w+',None);edits={}
 def edit(name,old,new):
  body=edits.get(name,before[name]);assert body.count(old)==1,(name,old);edits[name]=body.replace(old,new,1)
 for name in ['wmBind','wmClose']:
  body=before[name];at=body.index('{');edits[name]=body[:at+1]+'cpClose(false);'+body[at+1:]
 edit('rpReceive','            var savedRevision:int=int(data.checkpointRevision);','            var savedRevision:int=int(data.checkpointRevision);\n            var savedChoices:Array=cpParse(data.choiceIntentPayload);')
 edit('rpReceive','            jpConsumeProjection(projection,data);','            if(savedChoices!=null && ccState!=null && ccState.live===projection && ccCurrent(ccState))cpRestore(savedChoices,ccState);\n            jpConsumeProjection(projection,data);')
 edit('rpInit','            epInit();','            epInit();cpInit();')
 edit('wpDraw','info=scInfo(wmInfo(info));','info=cpInfo(scInfo(wmInfo(info)));')
 edit('wpDraw','            cfDraw();','            cpDraw();\n            cfDraw();')
 edit('wpBackClick','            if(scBack())return;','            if(cpView!=null){cpActivate("choiceBack");return;}\n            if(scBack())return;')
 edit('wpHandleInput','            if(scHandleInput(event))return true;','            if(cpHandleInput(event))return true;\n            if(scHandleInput(event))return true;')
 edit('cfActions','            var all:Array=[];','            var all:Array=[];\n            if(cpView!=null)return cpActions();')
 edit('cfActions','            var visible:Array=[];','            if(cpEntry!=null && cpEntry.visible)all.push({key:"choicePlans",button:cpEntry,label:"list",labelText:cpText("title")});\n            var visible:Array=[];')
 edit('cfAdjustHints','wpConfirmHint.label=wpText(action.label);','wpConfirmHint.label=typeof action.labelText=="string"?action.labelText:wpText(action.label);')
 edit('cfActivate','            if(key=="source")','            if(key.indexOf("choice")==0)cpActivate(key);\n            else if(key=="source")')
 edit('cfCapture','                changesEpoch:rcEpoch,','                choiceView:cpView,choiceIndex:cpView!=null?cpView.index:0,choiceRevision:cpView!=null?cpView.revision:0,choicePending:cpPending!=null?cpPending.token:0,\n                changesEpoch:rcEpoch,')
 edit('cfCurrent','                "changesEpoch",','                "choiceView","choiceIndex","choiceRevision","choicePending","changesEpoch",')
 result=base
 for name,body in edits.items():result=result.replace(before[name],body,1)
 at=result.index('\n\t}\n}\n\nimport red.game.witcher3.menus.worldmap.MapMenu;');assert at>0
 result=result[:at]+'\n'+(HERE/'PlannerChoicePlans.as.inc').read_text()+result[at:]
 after=J.methods(result,r'\w+',None)
 assert all(after[n]==v for n,v in before.items() if n not in edits)
 return result,sorted(edits)

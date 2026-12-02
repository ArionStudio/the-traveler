#!/usr/bin/env python3
"""Compose quest-focus preference into existing checkpoint, settings, and menu paths."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('focus_methods',ROOT/'compose-journal-browser.py');J=importlib.util.module_from_spec(spec);spec.loader.exec_module(J)
def once(t,a,b):
 if t.count(a)!=1:raise ValueError('One exact focus seam required '+a[:90])
 return t.replace(a,b)
def native(name,text):
 if name=='planner_checkpoint_state.ws':
  text=once(text,'    saved var manualOrdering : bool;','    saved var manualOrdering : bool;\n    saved var questFocusMode : int; // 0 nearby, 1 keep mission stages together.')
  text=once(text,'    value.manualOrdering = false;','    value.manualOrdering = false;\n    value.questFocusMode = 0;')
  text=once(text,'return value.levelMargin >= 0','return value.questFocusMode >= 0 && value.questFocusMode <= 1 && value.levelMargin >= 0')
 elif name=='planner_run_preferences_bridge.ws':
  text=once(text,'values.Size() >= 11','values.Size() >= 12')
  text=once(text,'    if (values.Size() != 11) return result;','    if (values.Size() == 11) values.PushBack(0); // Legacy preference payloads keep the accepted nearby default.\n    if (values.Size() != 12 || values[11] > 1) return result;')
  text=once(text,'    result.preferences.manualOrdering = values[10] == 1;','    result.preferences.manualOrdering = values[10] == 1;\n    result.preferences.questFocusMode = values[11];')
  text=once(text,'        envelope.SetMemberFlashBool("manualOrdering", checkpoint.preferences.manualOrdering);','        envelope.SetMemberFlashBool("manualOrdering", checkpoint.preferences.manualOrdering);\n        envelope.SetMemberFlashInt("questFocusMode", checkpoint.preferences.questFocusMode);')
 elif name=='planner_route_policy.ws':
  text=once(text,'        envelope.SetMemberFlashBool("allowBoatShortcuts", checkpoint.preferences.allowBoatShortcuts);','        envelope.SetMemberFlashBool("allowBoatShortcuts", checkpoint.preferences.allowBoatShortcuts);\n        envelope.SetMemberFlashInt("questFocusMode", checkpoint.preferences.questFocusMode);')
 elif name=='planner_settings_presets.ws':
  text=once(text,'    if (value.manualOrdering) result += "|1"; else result += "|0";','    if (value.manualOrdering) result += "|1"; else result += "|0";\n    result += "|" + IntToString(value.questFocusMode);')
 elif name=='planner_branch_plans.ws':
  text=once(text,'+ "|" + TravelerBranchBool(value.manualOrdering);','+ "|" + TravelerBranchBool(value.manualOrdering) + "|" + IntToString(value.questFocusMode);')
 elif name=='traveler_isolated_persistence.ws':
  text=once(text,'a.manualOrdering == b.manualOrdering;', 'a.manualOrdering == b.manualOrdering && a.questFocusMode == b.questFocusMode;')
 return text
NATIVE=['planner_checkpoint_state.ws','planner_run_preferences_bridge.ws','planner_route_policy.ws','planner_settings_presets.ws','planner_branch_plans.ws','traveler_isolated_persistence.ws']
def map_ui(base):
 before=J.methods(base,r'\w+',None);changed={}
 def edit(n,a,b):changed[n]=once(changed.get(n,before[n]),a,b)
 edit('rsInit','"manualOrdering"];','"manualOrdering","questFocusMode"];')
 edit('rsInit','rsModules=[[0,1,9,8,10,6]','rsModules=[[0,1,9,8,10,6,11]')
 edit('rsValues','i==4 || i==9','i==4 || i==9 || i==11')
 edit('rsValues','(i==9?1:2)','(i==9 || i==11?1:2)')
 edit('rsAdjust','(fieldIndex==9?1:2)','(fieldIndex==9 || fieldIndex==11?1:2)')
 edit('rsLabels','            return String(value);','            if(field==11)return wpText(value==0?"questFocusNearby":"questFocusTogether");\n            return String(value);')
 edit('rsDraw','            if(rsModule>=0) help+=','            if(rsModule==0 && rsIndex>=0 && rsIndex<rsModules[0].length && int(rsModules[0][rsIndex])==11)help+="<br><br>"+wpText("questFocusHelp");\n            if(rsModule>=0) help+=')
 edit('jpConsumeProjection','allowBoatShortcuts:data.allowBoatShortcuts,','questFocusMode:data.questFocusMode,allowBoatShortcuts:data.allowBoatShortcuts,')
 edit('jpConsumeProjection','jpPlanner.plan(projection,null,null,options)','jpPlanner.plan(projection,null,null,options,null)')
 edit('GetTravelerJourneyPlan','result.nativeTraversalProducerAvailable=false;','result.nativeTraversalProducerAvailable=false;\n            result.nativeSequenceProducerAvailable=false;')
 out=base
 for n,t in changed.items():out=once(out,before[n],t)
 after=J.methods(out,r'\w+',None);assert all(after[n]==t for n,t in before.items() if n not in changed)
 return out,sorted(changed)
def menu_ui(base):
 before=J.methods(base,r'\w+',None);changed={}
 def edit(n,a,b):changed[n]=once(changed.get(n,before[n]),a,b)
 edit('psRun','if(values.length!=11)return null;','if(values.length==11)values.push("0");if(values.length!=12)return null;')
 edit('psRun','[1,100,2,1000000,3,1,1,1,1,1,1]','[1,100,2,1000000,3,1,1,1,1,1,1,1]')
 edit('psRun','i<11','i<12')
 edit('psPreview','"manualOrdering"]','"manualOrdering","questFocusMode"]')
 edit('psPreview','                    else if(i==9)','                    else if(i==11)value=CommonUtils.getLocalization("the_traveler_planner_"+["questFocusNearby","questFocusTogether"][int(value)]);\n                    else if(i==9)')
 edit('boSelect','boDraft.run=["1","5","0","0","0","1","1","1","0","0","0"];','boDraft.run=["1","5","0","0","0","1","1","1","0","0","0","0"];')
 edit('boValue','            if(index==1 || index==3)return value;','            if(index==1 || index==3)return value;\n            if(index==11)return CommonUtils.getLocalization("the_traveler_planner_"+["questFocusNearby","questFocusTogether"][int(value)]);')
 edit('boModule','"manualOrdering"];','"manualOrdering","questFocusMode"];')
 edit('boModule','groups:Array=[[0,1,8,9,10]','groups:Array=[[0,1,8,9,10,11]')
 out=base
 for n,t in changed.items():out=once(out,before[n],t)
 after=J.methods(out,r'\w+',None);assert all(after[n]==t for n,t in before.items() if n not in changed)
 return out,sorted(changed)
